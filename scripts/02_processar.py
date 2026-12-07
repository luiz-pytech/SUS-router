"""Passo 2: monta o grafo, liga as sedes, calcula as métricas e exporta os JSON da página.

    python scripts/02_processar.py              # usa a malha real (rode o passo 1 antes)
    python scripts/02_processar.py --sintetica  # grafo FALSO entre sedes, só para desenvolver

Saídas:
    docs/data/*.json                         dados da página
    data/processed/metricas_municipios.csv   métricas por município com o limiar padrão
    data/processed/impacto_polos.csv         pacientes-hora a mais ao desligar cada polo
    data/processed/resumo_malha.json         tamanho da malha e ligação das sedes
"""

from __future__ import annotations

import argparse
import json
import time

from susrouter import config, dados_sus, exportar, metricas
from susrouter.malha import (
    carregar_malha,
    conectar_sedes,
    geometrias_arestas,
    malha_sintetica,
    para_grafo,
    preparar_malha,
    velocidade_maxima_kmh,
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--sintetica", action="store_true", help="usa grafo falso entre sedes")
    parser.add_argument("--limiar", type=int, default=config.LIMIAR_ELEGIBILIDADE_PADRAO)
    args = parser.parse_args()
    t0 = time.perf_counter()

    mun = dados_sus.carregar_municipios()
    fluxos = dados_sus.fluxos_urgencia(dados_sus.carregar_internacoes_urgencia())
    cods = list(mun["cod6"])
    print(f"{len(mun)} municípios, {int(fluxos['internacoes'].sum()):,} internações de urgência")

    geometrias: dict = {}
    if args.sintetica:
        print("ATENÇÃO: grafo sintético. Não use estes resultados no relatório.")
        grafo, vel_max = malha_sintetica(list(mun["lat"]), list(mun["lon"]))
    else:
        if not config.ARQ_MALHA_BRUTA.exists():
            raise SystemExit("Malha não encontrada. Rode antes: python scripts/01_baixar_malha.py")
        g = preparar_malha(carregar_malha())
        vel_max = velocidade_maxima_kmh(g)
        grafo, osmids = para_grafo(g)
        geometrias = geometrias_arestas(g, osmids)
    grafo, nos, dists = conectar_sedes(grafo, list(mun["lat"]), list(mun["lon"]))
    print(f"Grafo: {grafo.n_nos:,} nós, {grafo.n_arestas:,} arestas, v_max {vel_max:.0f} km/h")
    limite = config.DIST_MAX_LIGACAO_M
    longe = [(c, round(d)) for c, d in zip(cods, dists, strict=True) if d > limite]
    if longe:
        print(f"AVISO: {len(longe)} sedes a mais de {limite:.0f} m da malha: {longe}")

    print("Calculando a matriz de tempos entre sedes (167 Dijkstras) ...")
    tempos = metricas.matriz_tempos_sedes(grafo, nos)

    realizadas = dados_sus.internacoes_realizadas(fluxos).to_dict()
    residentes = fluxos.groupby("residencia")["internacoes"].sum().to_dict()
    polos = dados_sus.municipios_elegiveis(fluxos, args.limiar)
    nomes = dict(zip(mun["cod6"], mun["nome"], strict=True))

    tab = metricas.tabela_por_municipio(cods, tempos, fluxos, polos)
    tab.insert(1, "nome", tab["cod6"].map(nomes))
    impacto = metricas.impacto_por_polo(cods, tempos, fluxos, polos, nomes)

    if not args.sintetica:
        config.DADOS_PROCESSADOS.mkdir(parents=True, exist_ok=True)
        tab.to_csv(config.DADOS_PROCESSADOS / "metricas_municipios.csv", index=False)
        impacto.to_csv(config.DADOS_PROCESSADOS / "impacto_polos.csv", index=False)
        (config.DADOS_PROCESSADOS / "resumo_malha.json").write_text(
            json.dumps(
                {
                    "n_nos": grafo.n_nos,
                    "n_arestas": grafo.n_arestas,
                    "velocidade_max_kmh": vel_max,
                    "ligacao_m_max": max(dists),
                    "ligacao_m_media": sum(dists) / len(dists),
                    "sedes_longe": longe,
                },
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

    d = config.PAGINA_DADOS
    tamanhos = {
        "grafo.json": exportar.exportar_grafo(
            d / "grafo.json", grafo, vel_max, sintetica=args.sintetica
        ),
        "municipios.json": exportar.exportar_municipios(
            d / "municipios.json", mun, nos, dists, realizadas, residentes
        ),
        "geometria.json": exportar.exportar_geometria(d / "geometria.json", grafo, geometrias),
        "fluxos.json": exportar.exportar_fluxos(d / "fluxos.json", fluxos),
        "tempos_sedes.json": exportar.exportar_tempos_sedes(d / "tempos_sedes.json", cods, tempos),
        "fixtures_algoritmos.json": exportar.exportar_fixtures(
            d / "fixtures_algoritmos.json", grafo, semente=config.SEMENTE
        ),
    }
    for nome, b in tamanhos.items():
        print(f"  docs/data/{nome}: {b / 1e6:.2f} MB")
    if tamanhos["grafo.json"] > 8e6:
        print("AVISO: grafo.json passou de 8 MB; ver risco R3 em planejamento/04_decisoes.md")

    print(f"\nLimiar {args.limiar}: {len(polos)} polos elegíveis")
    print(f"Pacientes-hora em excesso no ano: {tab['pacientes_hora_excesso'].sum():,.0f}")
    print("Polos cujo desligamento mais aumenta o deslocamento:")
    print(impacto.head(5).to_string(index=False))
    print(f"\nConcluído em {time.perf_counter() - t0:.0f} s")


if __name__ == "__main__":
    main()
