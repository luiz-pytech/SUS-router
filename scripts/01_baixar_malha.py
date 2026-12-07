"""Passo 1: baixa a malha viária do RN pelo OpenStreetMap (Overpass) e salva em data/raw/.

Depois da malha principal, baixa o complemento de vias locais em volta das sedes que ficaram a
mais de 2 km dela (ver ``baixar_complemento``).

Precisa de internet e leva alguns minutos na primeira vez; depois usa o cache.

    python scripts/01_baixar_malha.py
"""

from __future__ import annotations

import time

from susrouter import config, dados_sus
from susrouter.malha import (
    baixar_complemento,
    baixar_malha,
    ligar_sedes,
    para_grafo,
    preparar_malha,
)


def main() -> None:
    inicio = time.perf_counter()
    print(f"Baixando vias {config.TIPOS_DE_VIA} no retângulo {config.BBOX_RN} ...")
    g = baixar_malha()
    print(
        f"Malha salva em {config.ARQ_MALHA_BRUTA.relative_to(config.RAIZ)}: "
        f"{g.number_of_nodes():,} nós, {g.number_of_edges():,} arestas "
        f"({time.perf_counter() - inicio:.0f} s)"
    )

    mun = dados_sus.carregar_municipios()
    grafo, _ = para_grafo(preparar_malha(g))
    _, dists = ligar_sedes(grafo, list(mun["lat"]), list(mun["lon"]))
    longe = sum(d > config.DIST_MAX_LIGACAO_M for d in dists)
    print(f"{longe} sedes a mais de {config.DIST_MAX_LIGACAO_M:.0f} m; baixando vias locais ...")
    comp = baixar_complemento(list(mun["lat"]), list(mun["lon"]), dists)
    if comp is not None:
        print(
            f"Complemento salvo em {config.ARQ_MALHA_COMPLEMENTO.relative_to(config.RAIZ)}: "
            f"{comp.number_of_nodes():,} nós ({time.perf_counter() - inicio:.0f} s)"
        )


if __name__ == "__main__":
    main()
