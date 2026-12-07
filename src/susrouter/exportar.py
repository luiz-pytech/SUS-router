"""Exportação dos JSON lidos pela página (``docs/data/``).

O formato é o contrato entre Python e JavaScript: arrays paralelos (CSR) em vez de objetos por nó.
Qualquer mudança de formato precisa incrementar :data:`VERSAO_FORMATO`, que a página confere.
"""

from __future__ import annotations

import json
import math
import random
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import pandas as pd

from susrouter.algoritmos import Grafo, dijkstra, dijkstra_multiorigem

VERSAO_FORMATO = 1


def _salvar(caminho: Path, obj: Any) -> int:
    """Grava JSON compacto e devolve o tamanho em bytes."""
    caminho.parent.mkdir(parents=True, exist_ok=True)
    texto = json.dumps(obj, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    caminho.write_text(texto, encoding="utf-8")
    return len(texto.encode("utf-8"))


def exportar_grafo(
    caminho: Path, grafo: Grafo, velocidade_max_kmh: float, *, sintetica: bool
) -> int:
    """``grafo.json``: CSR + coordenadas. Coordenadas com 5 casas (~1 m) e tempos com 0,1 s."""
    return _salvar(
        caminho,
        {
            "versao": VERSAO_FORMATO,
            "sintetica": sintetica,
            "n_nos": grafo.n_nos,
            "velocidade_max_kmh": round(velocidade_max_kmh, 2),
            "lat": [round(x, 5) for x in grafo.lat],
            "lon": [round(x, 5) for x in grafo.lon],
            "adj_inicio": list(grafo.adj_inicio),
            "adj_destino": list(grafo.adj_destino),
            "adj_tempo_s": [round(w, 1) for w in grafo.adj_peso],
        },
    )


def codificar_polilinha(pontos: Sequence[tuple[float, float]], precisao: int = 5) -> str:
    """Codifica ``(lat, lon)`` no formato *encoded polyline* do Google (decodificado no JS)."""
    fator = 10**precisao
    saida = []
    ant_lat = ant_lon = 0
    for lat, lon in pontos:
        ilat, ilon = round(lat * fator), round(lon * fator)
        for delta in (ilat - ant_lat, ilon - ant_lon):
            valor = ~(delta << 1) if delta < 0 else delta << 1
            while valor >= 0x20:
                saida.append(chr((0x20 | (valor & 0x1F)) + 63))
                valor >>= 5
            saida.append(chr(valor + 63))
        ant_lat, ant_lon = ilat, ilon
    return "".join(saida)


def exportar_geometria(
    caminho: Path, grafo: Grafo, geometrias: Mapping[tuple[int, int], Sequence[tuple[float, float]]]
) -> int:
    """``geometria.json``: pontos intermediários de cada aresta, na ordem do CSR.

    ``arestas[k]`` é a polilinha codificada da aresta ``k`` (vazia quando a aresta é reta, como
    os trechos de acesso das sedes). Só a página usa este arquivo, para desenhar as rotas.
    """
    lista = []
    for u in range(grafo.n_nos):
        for k in range(grafo.adj_inicio[u], grafo.adj_inicio[u + 1]):
            pts = geometrias.get((u, grafo.adj_destino[k]))
            lista.append(codificar_polilinha(pts) if pts else "")
    return _salvar(caminho, {"versao": VERSAO_FORMATO, "arestas": lista})


def exportar_municipios(
    caminho: Path,
    municipios: pd.DataFrame,
    nos: Sequence[int],
    dist_ligacao_m: Sequence[float],
    realizadas: Mapping[str, int],
    residentes: Mapping[str, int],
) -> int:
    """``municipios.json``: um objeto por município, na ordem de ``municipios`` (por ``cod6``)."""
    lista = [
        {
            "cod6": linha.cod6,
            "nome": linha.nome,
            "lat": round(float(linha.lat), 5),
            "lon": round(float(linha.lon), 5),
            "no": int(no),
            "dist_ligacao_m": round(float(d)),
            "realizadas": int(realizadas.get(linha.cod6, 0)),
            "residentes": int(residentes.get(linha.cod6, 0)),
        }
        for linha, no, d in zip(
            municipios.itertuples(index=False), nos, dist_ligacao_m, strict=True
        )
    ]
    return _salvar(caminho, {"versao": VERSAO_FORMATO, "municipios": lista})


def exportar_fluxos(caminho: Path, fluxos: pd.DataFrame) -> int:
    """``fluxos.json``: por residência, ``[[destino, internações], ...]`` do maior ao menor."""
    por_res: dict[str, list[list[Any]]] = {}
    for r, d, n in fluxos[["residencia", "internacao", "internacoes"]].itertuples(index=False):
        por_res.setdefault(r, []).append([d, int(n)])
    return _salvar(caminho, {"versao": VERSAO_FORMATO, "fluxos": por_res})


def exportar_tempos_sedes(
    caminho: Path, cods: Sequence[str], tempos: Sequence[Sequence[float]]
) -> int:
    """``tempos_sedes.json``: matriz de segundos (inteiros) entre sedes, na ordem de ``cods``."""
    if any(math.isinf(t) for linha in tempos for t in linha):
        raise ValueError("há pares de sedes sem caminho: a malha não é fortemente conexa")
    return _salvar(
        caminho,
        {
            "versao": VERSAO_FORMATO,
            "cods": list(cods),
            "segundos": [[round(t) for t in linha] for linha in tempos],
        },
    )


def exportar_fixtures(
    caminho: Path, grafo: Grafo, n_pares: int = 30, n_origens: int = 8, semente: int = 0
) -> int:
    """``fixtures_algoritmos.json``: respostas esperadas para os testes dos algoritmos em JS.

    Os valores vêm do Dijkstra em Python, que é testado contra o NetworkX; assim JS e Python
    ficam amarrados ao mesmo gabarito.
    """
    rng = random.Random(semente)
    pares = []
    for _ in range(n_pares):
        s, t = rng.randrange(grafo.n_nos), rng.randrange(grafo.n_nos)
        pares.append({"origem": s, "destino": t, "tempo_s": dijkstra(grafo, s, t).dist[t]})
    origens = rng.sample(range(grafo.n_nos), k=min(n_origens, grafo.n_nos))
    multi = dijkstra_multiorigem(grafo, origens)
    amostra = rng.sample(range(grafo.n_nos), k=min(50, grafo.n_nos))
    return _salvar(
        caminho,
        {
            "versao": VERSAO_FORMATO,
            "pares": pares,
            "multiorigem": {
                "origens": origens,
                "nos": amostra,
                "tempo_s": [multi.dist[u] for u in amostra],
            },
        },
    )
