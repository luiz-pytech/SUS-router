"""Implementação própria de Dijkstra, Dijkstra de múltiplas origens e A*.

O grafo é guardado em formato CSR (*compressed sparse row*): os vizinhos do nó ``u`` são as
posições ``adj_inicio[u]`` até ``adj_inicio[u + 1] - 1`` dos vetores ``adj_destino`` e
``adj_peso``. É o mesmo formato exportado para a página (``docs/data/grafo.json``) e lido por
``docs/js/algoritmos.js``, que segue esta mesma especificação.

Todos os algoritmos contam ``visitados``: quantos nós foram *expandidos* (retirados do heap com
a distância em vigor e tiveram as arestas relaxadas). É a medida usada para comparar Dijkstra e
A* na página e no vídeo.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass

from susrouter.heap import HeapMinimo

INF = math.inf
SEM_ANTERIOR = -1
RAIO_TERRA_M = 6_371_008.8


@dataclass(frozen=True)
class Grafo:
    """Grafo dirigido ponderado em formato CSR, com coordenadas de cada nó.

    Attributes:
        lat, lon: coordenadas do nó ``u`` em graus.
        adj_inicio: vetor de tamanho ``n + 1``; os vizinhos de ``u`` estão em
            ``adj_inicio[u]:adj_inicio[u + 1]``.
        adj_destino: nó de destino de cada aresta.
        adj_peso: peso de cada aresta (no projeto, tempo de viagem em segundos). Não negativo.
    """

    lat: Sequence[float]
    lon: Sequence[float]
    adj_inicio: Sequence[int]
    adj_destino: Sequence[int]
    adj_peso: Sequence[float]

    def __post_init__(self) -> None:
        n = len(self.lat)
        if len(self.lon) != n or len(self.adj_inicio) != n + 1:
            raise ValueError("lat, lon e adj_inicio têm tamanhos incompatíveis")
        if len(self.adj_destino) != len(self.adj_peso) or self.adj_inicio[-1] != len(
            self.adj_destino
        ):
            raise ValueError("adj_destino, adj_peso e adj_inicio têm tamanhos incompatíveis")
        if any(p < 0 for p in self.adj_peso):
            raise ValueError("Dijkstra e A* exigem pesos não negativos")

    @property
    def n_nos(self) -> int:
        return len(self.lat)

    @property
    def n_arestas(self) -> int:
        return len(self.adj_destino)

    @classmethod
    def de_arestas(
        cls,
        lat: Sequence[float],
        lon: Sequence[float],
        arestas: Iterable[tuple[int, int, float]],
    ) -> Grafo:
        """Monta o CSR a partir de uma lista ``(origem, destino, peso)``.

        Arestas paralelas são mantidas; os algoritmos lidam com elas naturalmente.
        """
        n = len(lat)
        lista = sorted(arestas)
        inicio = [0] * (n + 1)
        for u, _, _ in lista:
            inicio[u + 1] += 1
        for u in range(n):
            inicio[u + 1] += inicio[u]
        return cls(
            lat=list(lat),
            lon=list(lon),
            adj_inicio=inicio,
            adj_destino=[v for _, v, _ in lista],
            adj_peso=[float(w) for _, _, w in lista],
        )

    def arestas(self) -> Iterable[tuple[int, int, float]]:
        """Itera sobre todas as arestas como ``(origem, destino, peso)``."""
        for u in range(self.n_nos):
            for k in range(self.adj_inicio[u], self.adj_inicio[u + 1]):
                yield u, self.adj_destino[k], self.adj_peso[k]

    def reverso(self) -> Grafo:
        """Grafo com todas as arestas invertidas.

        Usado pela busca de múltiplas origens: para saber o tempo *de* cada nó *até* o polo mais
        próximo numa malha com mão única, basta buscar *a partir* dos polos no grafo reverso.
        """
        return Grafo.de_arestas(self.lat, self.lon, ((v, u, w) for u, v, w in self.arestas()))


@dataclass(frozen=True)
class ResultadoBusca:
    """Resultado de uma busca de caminho mínimo.

    Attributes:
        dist: menor custo conhecido da(s) origem(ns) até cada nó (``inf`` se não alcançado).
            Numa busca interrompida ao chegar ao destino, só os nós expandidos têm o valor
            final garantido.
        anterior: predecessor de cada nó no caminho mínimo (``-1`` para origens e não alcançados).
        visitados: número de nós expandidos.
        origem: só na busca de múltiplas origens, a origem mais próxima de cada nó (``-1`` se
            não alcançado).
    """

    dist: list[float]
    anterior: list[int]
    visitados: int
    origem: list[int] | None = None


def dijkstra(grafo: Grafo, origem: int, destino: int | None = None) -> ResultadoBusca:
    """Dijkstra a partir de ``origem``. Se ``destino`` for dado, para quando ele é expandido.

    Complexidade: O((V + E) log V) com heap binário e remoção preguiçosa.
    """
    return _dijkstra_generico(grafo, [origem], destino, registrar_origem=False)


def dijkstra_multiorigem(grafo: Grafo, origens: Iterable[int]) -> ResultadoBusca:
    """Dijkstra de múltiplas origens.

    Equivale a ligar uma superfonte a todas as ``origens`` com arestas de peso zero, mas sem
    alterar o grafo: todas as origens entram no heap com distância zero. Em uma única execução,
    ``dist[u]`` é a distância da origem mais próxima até ``u`` e ``origem[u]`` diz qual é ela.
    """
    return _dijkstra_generico(grafo, list(dict.fromkeys(origens)), None, registrar_origem=True)


def _dijkstra_generico(
    grafo: Grafo,
    origens: list[int],
    destino: int | None,
    *,
    registrar_origem: bool,
) -> ResultadoBusca:
    n = grafo.n_nos
    _validar_nos(n, *origens, *([] if destino is None else [destino]))
    dist = [INF] * n
    anterior = [SEM_ANTERIOR] * n
    dono = [SEM_ANTERIOR] * n if registrar_origem else None
    heap: HeapMinimo[int] = HeapMinimo()
    for s in origens:
        dist[s] = 0.0
        if dono is not None:
            dono[s] = s
        heap.inserir(0.0, s)

    inicio, destinos, pesos = grafo.adj_inicio, grafo.adj_destino, grafo.adj_peso
    visitados = 0
    while heap:
        d_u, u = heap.remover_minimo()
        if d_u > dist[u]:
            continue  # entrada desatualizada (remoção preguiçosa)
        visitados += 1
        if u == destino:
            break
        for k in range(inicio[u], inicio[u + 1]):
            v = destinos[k]
            nova = d_u + pesos[k]
            if nova < dist[v]:
                dist[v] = nova
                anterior[v] = u
                if dono is not None:
                    dono[v] = dono[u]
                heap.inserir(nova, v)
    return ResultadoBusca(dist=dist, anterior=anterior, visitados=visitados, origem=dono)


def a_estrela(
    grafo: Grafo,
    origem: int,
    destino: int,
    heuristica: Callable[[int], float],
) -> ResultadoBusca:
    """A* de ``origem`` até ``destino``, guiado por ``heuristica(u)`` ≈ custo de ``u`` ao destino.

    A prioridade de cada nó é ``f(u) = g(u) + h(u)``. Se ``h`` for **admissível** (nunca
    superestima o custo real), o caminho devolvido é ótimo. Se não for, o algoritmo continua
    terminando, mas o caminho pode sair mais caro: é o experimento de admissibilidade do projeto.

    Um nó pode ser expandido mais de uma vez se for alcançado depois por um caminho melhor
    (acontece quando ``h`` não é consistente); cada expansão conta em ``visitados``.
    """
    n = grafo.n_nos
    _validar_nos(n, origem, destino)
    g = [INF] * n
    anterior = [SEM_ANTERIOR] * n
    g[origem] = 0.0
    heap: HeapMinimo[tuple[float, int]] = HeapMinimo()
    heap.inserir(heuristica(origem), (0.0, origem))

    inicio, destinos, pesos = grafo.adj_inicio, grafo.adj_destino, grafo.adj_peso
    visitados = 0
    while heap:
        _, (g_u, u) = heap.remover_minimo()
        if g_u > g[u]:
            continue  # entrada desatualizada
        visitados += 1
        if u == destino:
            break
        for k in range(inicio[u], inicio[u + 1]):
            v = destinos[k]
            novo = g_u + pesos[k]
            if novo < g[v]:
                g[v] = novo
                anterior[v] = u
                heap.inserir(novo + heuristica(v), (novo, v))
    return ResultadoBusca(dist=g, anterior=anterior, visitados=visitados)


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Distância em metros sobre a esfera (grande círculo) entre dois pontos em graus."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = p2 - p1
    dlmb = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return 2 * RAIO_TERRA_M * math.asin(min(1.0, math.sqrt(a)))


def heuristica_tempo(grafo: Grafo, destino: int, velocidade_kmh: float) -> Callable[[int], float]:
    """Heurística de tempo: distância em linha reta até ``destino`` dividida por uma velocidade.

    Com ``velocidade_kmh`` igual à maior velocidade do grafo, ``h`` é admissível: nenhum trecho
    de estrada é mais curto que a linha reta nem percorrido mais rápido que a velocidade máxima.
    Com uma velocidade menor, ``h`` superestima em vias rápidas e deixa de ser admissível.
    """
    if velocidade_kmh <= 0:
        raise ValueError("velocidade deve ser positiva")
    v_ms = velocidade_kmh / 3.6
    lat_d, lon_d = grafo.lat[destino], grafo.lon[destino]
    lat, lon = grafo.lat, grafo.lon

    def h(u: int) -> float:
        return haversine_m(lat[u], lon[u], lat_d, lon_d) / v_ms

    return h


def reconstruir_caminho(anterior: Sequence[int], destino: int) -> list[int]:
    """Caminho da origem até ``destino`` seguindo ``anterior``; vazio se não alcançado."""
    caminho = [destino]
    while anterior[caminho[-1]] != SEM_ANTERIOR:
        caminho.append(anterior[caminho[-1]])
        if len(caminho) > len(anterior):
            raise ValueError("vetor de predecessores contém um ciclo")
    caminho.reverse()
    return caminho


def custo_caminho(grafo: Grafo, caminho: Sequence[int]) -> float:
    """Soma dos pesos ao longo de ``caminho`` (usa a aresta mais barata entre nós repetidos)."""
    total = 0.0
    for u, v in zip(caminho, caminho[1:], strict=False):
        pesos = [
            grafo.adj_peso[k]
            for k in range(grafo.adj_inicio[u], grafo.adj_inicio[u + 1])
            if grafo.adj_destino[k] == v
        ]
        if not pesos:
            raise ValueError(f"não existe aresta {u} -> {v}")
        total += min(pesos)
    return total


def _validar_nos(n: int, *nos: int) -> None:
    for u in nos:
        if not 0 <= u < n:
            raise IndexError(f"nó {u} fora do intervalo [0, {n})")
