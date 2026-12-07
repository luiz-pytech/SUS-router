"""Testes dos algoritmos próprios contra o NetworkX, que serve de gabarito."""

from __future__ import annotations

import math
import random

import networkx as nx
import pytest

from susrouter.algoritmos import (
    Grafo,
    a_estrela,
    custo_caminho,
    dijkstra,
    dijkstra_multiorigem,
    haversine_m,
    heuristica_tempo,
    reconstruir_caminho,
)
from susrouter.heap import HeapMinimo

VEL_MAX_KMH = 100.0


def grafo_aleatorio(n: int, semente: int) -> tuple[Grafo, nx.DiGraph]:
    """Grafo geográfico aleatório com pesos de tempo coerentes com a heurística admissível.

    Cada aresta tem peso = distância em linha reta / velocidade, com velocidade entre 40 e
    100 km/h, então a heurística com 100 km/h é admissível por construção.
    """
    rng = random.Random(semente)
    lat = [rng.uniform(-6.9, -4.9) for _ in range(n)]
    lon = [rng.uniform(-38.5, -35.0) for _ in range(n)]
    arestas = []
    for u in range(n):
        for v in rng.sample(range(n), k=min(4, n - 1)):
            if v == u:
                continue
            vel = rng.uniform(40, VEL_MAX_KMH) / 3.6
            arestas.append((u, v, haversine_m(lat[u], lon[u], lat[v], lon[v]) / vel))
    g = Grafo.de_arestas(lat, lon, arestas)
    gx = nx.DiGraph()
    gx.add_nodes_from(range(n))
    for u, v, w in arestas:  # sem arestas paralelas no DiGraph: fica a mais barata
        if not gx.has_edge(u, v) or gx[u][v]["w"] > w:
            gx.add_edge(u, v, w=w)
    return g, gx


@pytest.fixture(scope="module")
def grafos() -> list[tuple[Grafo, nx.DiGraph]]:
    return [grafo_aleatorio(n, s) for n, s in [(30, 1), (120, 2), (400, 3)]]


def test_heap_ordena_como_sorted() -> None:
    rng = random.Random(0)
    valores = [rng.random() for _ in range(500)]
    heap: HeapMinimo[int] = HeapMinimo()
    for i, v in enumerate(valores):
        heap.inserir(v, i)
    saida = [heap.remover_minimo()[0] for _ in range(len(valores))]
    assert saida == sorted(valores)
    with pytest.raises(IndexError):
        heap.remover_minimo()


def test_grafo_rejeita_peso_negativo() -> None:
    with pytest.raises(ValueError):
        Grafo.de_arestas([0, 0], [0, 0], [(0, 1, -1.0)])


def test_dijkstra_igual_networkx(grafos) -> None:
    rng = random.Random(10)
    for g, gx in grafos:
        for _ in range(20):
            s = rng.randrange(g.n_nos)
            res = dijkstra(g, s)
            esperado = nx.single_source_dijkstra_path_length(gx, s, weight="w")
            for v in range(g.n_nos):
                assert res.dist[v] == pytest.approx(esperado.get(v, math.inf))


def test_dijkstra_com_destino_para_cedo_e_acerta(grafos) -> None:
    rng = random.Random(11)
    for g, gx in grafos:
        for _ in range(20):
            s, t = rng.randrange(g.n_nos), rng.randrange(g.n_nos)
            if not nx.has_path(gx, s, t):
                continue
            res = dijkstra(g, s, t)
            assert res.dist[t] == pytest.approx(nx.dijkstra_path_length(gx, s, t, weight="w"))
            caminho = reconstruir_caminho(res.anterior, t)
            assert caminho[0] == s and caminho[-1] == t
            assert custo_caminho(g, caminho) == pytest.approx(res.dist[t])
            assert res.visitados <= dijkstra(g, s).visitados


def test_multiorigem_igual_networkx(grafos) -> None:
    rng = random.Random(12)
    for g, gx in grafos:
        origens = rng.sample(range(g.n_nos), k=5)
        res = dijkstra_multiorigem(g, origens)
        esperado = nx.multi_source_dijkstra_path_length(gx, set(origens), weight="w")
        for v in range(g.n_nos):
            assert res.dist[v] == pytest.approx(esperado.get(v, math.inf))
            if v in esperado:
                # a origem registrada é de fato uma das mais próximas
                d_da_origem = dijkstra(g, res.origem[v]).dist[v]
                assert d_da_origem == pytest.approx(res.dist[v])


def test_multiorigem_no_reverso_da_tempo_ate_o_polo(grafos) -> None:
    """Buscar a partir dos polos no grafo reverso dá o tempo de cada nó ATÉ o polo mais próximo."""
    g, gx = grafos[1]
    polos = [0, 7, 42]
    res = dijkstra_multiorigem(g.reverso(), polos)
    for u in range(g.n_nos):
        tempos = [
            nx.dijkstra_path_length(gx, u, p, weight="w") for p in polos if nx.has_path(gx, u, p)
        ]
        assert res.dist[u] == pytest.approx(min(tempos, default=math.inf))


def test_a_estrela_admissivel_e_otimo_e_visita_menos(grafos) -> None:
    rng = random.Random(13)
    total_a, total_d = 0, 0
    for g, gx in grafos:
        for _ in range(20):
            s, t = rng.randrange(g.n_nos), rng.randrange(g.n_nos)
            if not nx.has_path(gx, s, t):
                continue
            res_a = a_estrela(g, s, t, heuristica_tempo(g, t, VEL_MAX_KMH))
            res_d = dijkstra(g, s, t)
            assert res_a.dist[t] == pytest.approx(res_d.dist[t])
            total_a += res_a.visitados
            total_d += res_d.visitados
    assert total_a < total_d


def test_a_estrela_inadmissivel_pode_errar() -> None:
    """Exemplo mínimo: a heurística superestima e o A* aceita um caminho pior.

    0 -> 1 -> 3 custa 2 (rota boa); 0 -> 2 -> 3 custa 3. Com h(1) = 10 (superestimada), o A*
    expande 2 e chega ao destino antes de considerar 1.
    """
    g = Grafo.de_arestas([0] * 4, [0] * 4, [(0, 1, 1), (1, 3, 1), (0, 2, 1), (2, 3, 2)])
    h = {0: 0, 1: 10, 2: 0, 3: 0}
    res = a_estrela(g, 0, 3, h.__getitem__)
    assert res.dist[3] == 3
    assert dijkstra(g, 0, 3).dist[3] == 2


def test_no_inalcancavel() -> None:
    g = Grafo.de_arestas([0] * 3, [0] * 3, [(0, 1, 1.0)])
    res = dijkstra(g, 0, 2)
    assert res.dist[2] == math.inf
    assert reconstruir_caminho(res.anterior, 2) == [2]
    with pytest.raises(IndexError):
        dijkstra(g, 5)


def test_haversine_natal_mossoro() -> None:
    # Natal (-5.79, -35.21) a Mossoró (-5.19, -37.34): ~245 km em linha reta
    assert haversine_m(-5.79, -35.21, -5.19, -37.34) == pytest.approx(245_000, rel=0.02)
