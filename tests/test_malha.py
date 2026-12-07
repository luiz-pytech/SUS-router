"""Testes da costura entre a malha principal e o complemento de vias locais."""

from __future__ import annotations

import networkx as nx
import pytest
from shapely.geometry import LineString

from susrouter.malha import costurar


def _grafo(nos: dict[int, tuple[float, float]], arestas: list[tuple[int, int, float]]):
    g = nx.MultiDiGraph(crs="epsg:4326")
    for n, (x, y) in nos.items():
        g.add_node(n, x=x, y=y)
    for u, v, comp in arestas:
        geom = LineString([(nos[u][0], nos[u][1]), (nos[v][0], nos[v][1])])
        g.add_edge(u, v, length=comp, geometry=geom, highway="primary")
    return g


def test_costura_liga_ilha_que_encosta_no_meio_da_rodovia() -> None:
    # Rodovia 1 -> 2 (simplificada, sem o nó do meio). A vicinal 10 -> 11 começa em cima dela.
    principal = _grafo({1: (0.0, 0.0), 2: (1.0, 0.0)}, [(1, 2, 1000.0), (2, 1, 1000.0)])
    comp = _grafo({10: (0.25, 0.0), 11: (0.25, 0.5)}, [(10, 11, 50.0), (11, 10, 50.0)])
    assert not nx.has_path(nx.compose(principal, comp), 1, 11)

    g = nx.compose(costurar(principal, comp), comp)
    assert nx.has_path(g, 1, 11) and nx.has_path(g, 11, 2)
    assert g.edges[1, 10, 0]["length"] == pytest.approx(250.0)
    assert g.edges[10, 2, 0]["length"] == pytest.approx(750.0)
    assert g.edges[2, 10, 0]["length"] == pytest.approx(750.0)
    assert not g.has_edge(1, 2)


def test_costura_nao_mexe_quando_nao_encosta() -> None:
    principal = _grafo({1: (0.0, 0.0), 2: (1.0, 0.0)}, [(1, 2, 1000.0)])
    comp = _grafo({10: (0.25, 0.01), 11: (0.25, 0.5)}, [(10, 11, 50.0)])  # ~1,1 km ao lado
    g = costurar(principal, comp)
    assert list(g.edges()) == [(1, 2)]
