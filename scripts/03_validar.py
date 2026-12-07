"""Passo 3: valida os algoritmos próprios na malha real e compara os tempos com o OSRM.

    python scripts/03_validar.py [--sintetica]

1. Em pares aleatórios (semente fixa), Dijkstra e A* (heurística admissível) precisam dar o mesmo
   tempo que o NetworkX. Se algum par divergir, o script termina com erro.
2. Os tempos sede → sede são comparados com a matriz OSRM da Unidade 1 (correlação e erro).
   Não é critério de aprovação: o OSRM usa outro modelo de velocidade. É um número a reportar.
3. Mede nós visitados e tempo de execução de Dijkstra × A*, inclusive com heurísticas não
   admissíveis (experimento de admissibilidade).

Grava data/processed/validacao.json (só com a malha real).
"""

from __future__ import annotations

import argparse
import json
import math
import random
import time

import networkx as nx
import numpy as np
import pandas as pd

from susrouter import config, dados_sus
from susrouter.algoritmos import Grafo, a_estrela, dijkstra, heuristica_tempo
from susrouter.malha import (
    carregar_malha,
    conectar_sedes,
    malha_sintetica,
    para_grafo,
    preparar_malha,
    velocidade_maxima_kmh,
)
from susrouter.metricas import matriz_tempos_sedes


def para_networkx(grafo: Grafo) -> nx.DiGraph:
    gx = nx.DiGraph()
    gx.add_nodes_from(range(grafo.n_nos))
    gx.add_weighted_edges_from(grafo.arestas(), weight="w")
    return gx


def comparar_com_networkx(grafo: Grafo, vel_max: float, pares: list[tuple[int, int]]) -> int:
    gx = para_networkx(grafo)
    erros = 0
    for s, t in pares:
        esperado = nx.dijkstra_path_length(gx, s, t, weight="w")
        d = dijkstra(grafo, s, t).dist[t]
        a = a_estrela(grafo, s, t, heuristica_tempo(grafo, t, vel_max)).dist[t]
        iguais = math.isclose(d, esperado, rel_tol=1e-9) and math.isclose(a, esperado, rel_tol=1e-9)
        if not iguais:
            erros += 1
            print(f"  DIVERGÊNCIA {s}->{t}: nx={esperado:.1f} dijkstra={d:.1f} a*={a:.1f}")
    return erros


def experimento_astar(
    grafo: Grafo, vel_max: float, pares: list[tuple[int, int]], velocidades: list[float]
) -> list[dict]:
    """Para cada velocidade da heurística: nós visitados, tempo e quantas rotas saem subótimas."""
    otimos, visit_d, seg_d = [], 0, 0.0
    for s, t in pares:
        t0 = time.perf_counter()
        r = dijkstra(grafo, s, t)
        seg_d += time.perf_counter() - t0
        otimos.append(r.dist[t])
        visit_d += r.visitados
    linhas = [
        {
            "algoritmo": "Dijkstra",
            "velocidade_h_kmh": None,
            "admissivel": True,
            "visitados_medio": visit_d / len(pares),
            "ms_medio": 1000 * seg_d / len(pares),
            "rotas_subotimas": 0,
            "excesso_medio_pct": 0.0,
        }
    ]
    for v in velocidades:
        visit, seg, sub, exc = 0, 0.0, 0, []
        for (s, t), otimo in zip(pares, otimos, strict=True):
            t0 = time.perf_counter()
            r = a_estrela(grafo, s, t, heuristica_tempo(grafo, t, v))
            seg += time.perf_counter() - t0
            visit += r.visitados
            if r.dist[t] > otimo * (1 + 1e-9):
                sub += 1
            exc.append(100 * (r.dist[t] - otimo) / otimo if otimo > 0 else 0.0)
        linhas.append(
            {
                "algoritmo": "A*",
                "velocidade_h_kmh": round(v, 1),
                "admissivel": v >= vel_max,
                "visitados_medio": visit / len(pares),
                "ms_medio": 1000 * seg / len(pares),
                "rotas_subotimas": sub,
                "excesso_medio_pct": float(np.mean(exc)),
            }
        )
    return linhas


def comparar_com_osrm(cods: list[str], tempos: list[list[float]]) -> dict:
    osrm = pd.read_csv(
        config.DADOS_EXTERNOS / "distancias_rn.csv", dtype={"origem": str, "destino": str}
    )
    idx = {c: i for i, c in enumerate(cods)}
    pares = zip(osrm["origem"], osrm["destino"], strict=True)
    osrm["nosso_h"] = [tempos[idx[o]][idx[d]] / 3600 for o, d in pares]
    osrm = osrm[osrm["origem"] != osrm["destino"]]
    dif = osrm["nosso_h"] - osrm["horas"]
    piores = osrm.assign(dif_h=dif).reindex(dif.abs().sort_values(ascending=False).index).head(10)
    return {
        "pares": len(osrm),
        "pearson": float(np.corrcoef(osrm["nosso_h"], osrm["horas"])[0, 1]),
        "erro_medio_h": float(dif.mean()),
        "erro_absoluto_medio_h": float(dif.abs().mean()),
        "razao_mediana": float((osrm["nosso_h"] / osrm["horas"]).median()),
        "piores_pares": piores[["origem", "destino", "horas", "nosso_h", "dif_h"]]
        .round(2)
        .to_dict("records"),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--sintetica", action="store_true")
    args = parser.parse_args()

    mun = dados_sus.carregar_municipios()
    if args.sintetica:
        grafo, vel_max = malha_sintetica(list(mun["lat"]), list(mun["lon"]))
    else:
        g = preparar_malha(carregar_malha())
        vel_max = velocidade_maxima_kmh(g)
        grafo, _ = para_grafo(g)
    grafo, nos, _ = conectar_sedes(grafo, list(mun["lat"]), list(mun["lon"]))

    rng = random.Random(config.SEMENTE)
    n = grafo.n_nos
    pares = [(rng.randrange(n), rng.randrange(n)) for _ in range(config.N_PARES_VALIDACAO)]

    print(f"1. Dijkstra e A* contra o NetworkX em {len(pares)} pares ...")
    erros = comparar_com_networkx(grafo, vel_max, pares)
    print(f"   {len(pares) - erros}/{len(pares)} iguais")

    print("2. Experimento de admissibilidade do A* ...")
    velocidades = sorted({vel_max, 80.0, 60.0, 40.0}, reverse=True)
    exp = experimento_astar(grafo, vel_max, pares, velocidades)
    print(pd.DataFrame(exp).round(2).to_string(index=False))

    print("3. Tempos entre sedes contra o OSRM ...")
    cods = list(mun["cod6"])
    osrm = comparar_com_osrm(cods, matriz_tempos_sedes(grafo, nos))
    print({k: v for k, v in osrm.items() if k != "piores_pares"})

    if not args.sintetica:
        saida = {"pares_networkx": len(pares), "divergencias": erros, "astar": exp, "osrm": osrm}
        (config.DADOS_PROCESSADOS / "validacao.json").write_text(
            json.dumps(saida, indent=2, ensure_ascii=False), encoding="utf-8"
        )
    if erros:
        raise SystemExit(f"{erros} pares divergiram do NetworkX")


if __name__ == "__main__":
    main()
