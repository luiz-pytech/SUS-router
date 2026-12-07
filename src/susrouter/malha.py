"""Malha viária do RN: download via OSMnx, tempos de viagem, conversão para CSR e ligação das sedes.

Fluxo: :func:`baixar_malha` e :func:`baixar_complemento` (precisam de internet e do Overpass)
→ :func:`carregar_malha` → :func:`preparar_malha` → :func:`para_grafo` → :func:`conectar_sedes`.

:func:`malha_sintetica` gera um grafo **falso** entre as sedes, só para desenvolver e testar a
página sem a malha real. Nada calculado com ela entra nos resultados.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import TYPE_CHECKING

import numpy as np

from susrouter import config
from susrouter.algoritmos import RAIO_TERRA_M, Grafo, haversine_m

if TYPE_CHECKING:
    import networkx as nx


def baixar_malha(
    destino: Path = config.ARQ_MALHA_BRUTA,
    bbox: tuple[float, float, float, float] = config.BBOX_RN,
) -> nx.MultiDiGraph:
    """Baixa as vias principais do retângulo ``bbox`` pelo Overpass e salva em GraphML.

    Se ``destino`` já existe, apenas carrega o arquivo (o download leva alguns minutos).
    """
    import osmnx as ox

    if destino.exists():
        return ox.load_graphml(destino)
    _configurar_osmnx()
    g = ox.graph_from_bbox(
        bbox=bbox,
        network_type="drive",
        custom_filter=config.FILTRO_OSM,
        simplify=True,
        retain_all=False,
        truncate_by_edge=True,
    )
    destino.parent.mkdir(parents=True, exist_ok=True)
    ox.save_graphml(g, destino)
    return g


def baixar_complemento(
    lat: Sequence[float],
    lon: Sequence[float],
    dist_ligacao_m: Sequence[float],
    destino: Path = config.ARQ_MALHA_COMPLEMENTO,
) -> nx.MultiDiGraph | None:
    """Baixa vias locais em volta das sedes que ficaram longe da malha principal.

    A malha principal só tem vias de ``tertiary`` para cima. Alguns municípios só se ligam a ela
    por estradas ``unclassified`` (estradas vicinais). Para cada sede a mais de
    :data:`config.DIST_MAX_LIGACAO_M` do nó mais próximo, baixa as vias locais num raio igual à
    distância de ligação mais :data:`config.FOLGA_COMPLEMENTO_M`, e junta tudo num grafo só.
    """
    import networkx as nx
    import osmnx as ox

    if destino.exists():
        return ox.load_graphml(destino)
    _configurar_osmnx()
    partes = []
    for la, lo, d in zip(lat, lon, dist_ligacao_m, strict=True):
        if d <= config.DIST_MAX_LIGACAO_M:
            continue
        try:
            partes.append(
                ox.graph_from_point(
                    (la, lo),
                    dist=d + config.FOLGA_COMPLEMENTO_M,
                    network_type="drive",
                    custom_filter=config.FILTRO_OSM_LOCAL,
                    simplify=True,
                    retain_all=True,
                )
            )
        except ValueError:  # nenhuma via local no raio (osmnx levanta InsufficientResponseError)
            continue
    if not partes:
        return None
    g = nx.compose_all(partes)
    ox.save_graphml(g, destino)
    return g


def carregar_malha() -> nx.MultiDiGraph:
    """Malha principal, juntada ao complemento de vias locais se ele existir."""
    import networkx as nx
    import osmnx as ox

    g = ox.load_graphml(config.ARQ_MALHA_BRUTA)
    if config.ARQ_MALHA_COMPLEMENTO.exists():
        comp = ox.load_graphml(config.ARQ_MALHA_COMPLEMENTO)
        g = costurar(g, comp)
        g = nx.compose(g, comp)
    return g


def costurar(
    principal: nx.MultiDiGraph, complemento: nx.MultiDiGraph, tolerancia_m: float = 2.0
) -> nx.MultiDiGraph:
    """Divide arestas da malha principal onde uma via do complemento encosta nelas.

    As duas malhas são baixadas já simplificadas, e a simplificação apaga os nós que, na malha
    principal sozinha, eram só pontos de passagem (grau 2). Por isso o cruzamento entre uma
    estrada vicinal e a rodovia some da malha principal, e juntar os grafos pelo ``osmid`` não
    liga nada: a cidade vira uma ilha. Aqui, cada nó do complemento que está sobre a geometria
    de uma aresta da principal (a menos de ``tolerancia_m``) vira um nó dessa aresta, que é
    dividida em pedaços com o comprimento proporcional.

    Devolve uma cópia de ``principal`` com as arestas divididas.
    """
    from shapely.geometry import LineString, Point
    from shapely.ops import substring
    from shapely.strtree import STRtree

    g = principal.copy()
    arestas, geoms = [], []
    for u, v, k, d in g.edges(keys=True, data=True):
        geom = d.get("geometry") or LineString(
            [(g.nodes[u]["x"], g.nodes[u]["y"]), (g.nodes[v]["x"], g.nodes[v]["y"])]
        )
        arestas.append((u, v, k))
        geoms.append(geom)
    arvore = STRtree(geoms)
    tol_graus = tolerancia_m / 111_000

    # aresta -> lista de (posição ao longo da linha, nó do complemento)
    cortes: dict[tuple, list[tuple[float, int]]] = {}
    for n, dados in complemento.nodes(data=True):
        if n in g:
            continue  # já é nó comum às duas malhas
        p = Point(dados["x"], dados["y"])
        for i in arvore.query(p.buffer(tol_graus)):
            linha = geoms[i]
            if linha.distance(p) > tol_graus:
                continue
            pos = linha.project(p)
            if 0 < pos < linha.length:
                cortes.setdefault(arestas[i], []).append((pos, n))

    for (u, v, k), lista in cortes.items():
        dados = g.edges[u, v, k]
        linha = dados.get("geometry") or LineString(
            [(g.nodes[u]["x"], g.nodes[u]["y"]), (g.nodes[v]["x"], g.nodes[v]["y"])]
        )
        lista = sorted(set(lista))
        for _, n in lista:
            g.add_node(n, **complemento.nodes[n])
        pontos = [(0.0, u), *lista, (linha.length, v)]
        g.remove_edge(u, v, k)
        for (p0, a), (p1, b) in zip(pontos, pontos[1:], strict=False):
            if a == b or p1 <= p0:
                continue
            novo = dict(dados)
            novo["geometry"] = substring(linha, p0, p1)
            novo["length"] = float(dados["length"]) * (p1 - p0) / linha.length
            g.add_edge(a, b, **novo)
    return g


def _configurar_osmnx() -> None:
    import osmnx as ox

    ox.settings.use_cache = True
    ox.settings.cache_folder = str(config.DADOS_BRUTOS / "cache_osmnx")
    ox.settings.requests_timeout = 600


def preparar_malha(g: nx.MultiDiGraph) -> nx.MultiDiGraph:
    """Adiciona velocidade e tempo de viagem às arestas e mantém a maior componente forte.

    A velocidade vem do ``maxspeed`` do OSM quando existe; nos tipos de via sem nenhum
    ``maxspeed`` usa :data:`config.VELOCIDADES_PADRAO_KMH`. Manter só a maior componente
    fortemente conexa garante que toda sede alcança e é alcançada por toda outra.
    """
    import osmnx as ox

    velocidades = config.VELOCIDADES_PADRAO_KMH | config.VELOCIDADES_PADRAO_KMH_LOCAL
    g = ox.add_edge_speeds(g, hwy_speeds=velocidades, fallback=config.VELOCIDADE_FALLBACK_KMH)
    g = ox.add_edge_travel_times(g)
    return ox.truncate.largest_component(g, strongly=True)


def para_grafo(g: nx.MultiDiGraph, peso: str = "travel_time") -> tuple[Grafo, list[int]]:
    """Converte o ``MultiDiGraph`` do OSMnx para :class:`Grafo` (CSR, nós numerados de 0 a n-1).

    Arestas paralelas viram uma só, com o menor peso. Devolve também o ``osmid`` de cada nó,
    para rastrear de volta ao OpenStreetMap.
    """
    osmids = sorted(g.nodes)
    indice = {o: i for i, o in enumerate(osmids)}
    menor: dict[tuple[int, int], float] = {}
    for u, v, dados in g.edges(data=True):
        if u == v:
            continue
        chave = (indice[u], indice[v])
        w = float(dados[peso])
        if w < menor.get(chave, float("inf")):
            menor[chave] = w
    lat = [float(g.nodes[o]["y"]) for o in osmids]
    lon = [float(g.nodes[o]["x"]) for o in osmids]
    arestas = ((u, v, w) for (u, v), w in menor.items())
    return Grafo.de_arestas(lat, lon, arestas), osmids


def geometrias_arestas(
    g: nx.MultiDiGraph, osmids: Sequence[int], tolerancia_graus: float = 0.0003
) -> dict[tuple[int, int], list[tuple[float, float]]]:
    """Pontos intermediários ``(lat, lon)`` de cada aresta ``(i, j)`` do :class:`Grafo`.

    Só serve para **desenhar** a rota seguindo a curva da estrada: os algoritmos usam apenas os
    nós e os pesos. Entre arestas paralelas, usa a de menor tempo (a mesma de
    :func:`para_grafo`). A geometria é simplificada (Douglas-Peucker, ``tolerancia_graus``
    ≈ 33 m) para o arquivo da página ficar pequeno.
    """
    indice = {o: i for i, o in enumerate(osmids)}
    melhor: dict[tuple[int, int], tuple[float, list[tuple[float, float]]]] = {}
    for u, v, dados in g.edges(data=True):
        if u == v or "geometry" not in dados:
            continue
        chave = (indice[u], indice[v])
        w = float(dados["travel_time"])
        if w < melhor.get(chave, (float("inf"),))[0]:
            coords = dados["geometry"].simplify(tolerancia_graus).coords[1:-1]
            melhor[chave] = (w, [(y, x) for x, y in coords])
    return {k: pts for k, (_, pts) in melhor.items() if pts}


def velocidade_maxima_kmh(g: nx.MultiDiGraph) -> float:
    """Maior velocidade (km/h) entre as arestas: base da heurística admissível do A*."""
    return max(float(d["speed_kph"]) for _, _, d in g.edges(data=True))


def ligar_sedes(
    grafo: Grafo, lat: Sequence[float], lon: Sequence[float]
) -> tuple[list[int], list[float]]:
    """Para cada sede, o nó do grafo mais próximo em linha reta e a distância em metros."""
    glat = np.radians(np.asarray(grafo.lat))
    glon = np.radians(np.asarray(grafo.lon))
    nos, dists = [], []
    for la, lo in zip(lat, lon, strict=True):
        p, l_ = np.radians(la), np.radians(lo)
        a = np.sin((glat - p) / 2) ** 2 + np.cos(p) * np.cos(glat) * np.sin((glon - l_) / 2) ** 2
        d = 2 * RAIO_TERRA_M * np.arcsin(np.sqrt(np.clip(a, 0, 1)))
        k = int(np.argmin(d))
        nos.append(k)
        dists.append(float(d[k]))
    return nos, dists


def conectar_sedes(
    grafo: Grafo, lat: Sequence[float], lon: Sequence[float]
) -> tuple[Grafo, list[int], list[float]]:
    """Acrescenta um nó por sede, ligado nos dois sentidos ao nó mais próximo da malha.

    O peso do trecho de acesso é distância × :data:`config.SINUOSIDADE_ACESSO` ÷
    :data:`config.VELOCIDADE_ACESSO_KMH`. Como essa velocidade efetiva (≈ 23 km/h) é menor que a
    de qualquer via, a heurística do A* com a velocidade máxima continua admissível.

    Returns:
        O grafo novo (os nós originais mantêm o índice), o índice do nó de cada sede e a
        distância de ligação em metros.
    """
    nos_proximos, dists = ligar_sedes(grafo, lat, lon)
    v_ms = config.VELOCIDADE_ACESSO_KMH / 3.6
    n0 = grafo.n_nos
    arestas = list(grafo.arestas())
    for i, (k, d) in enumerate(zip(nos_proximos, dists, strict=True)):
        w = d * config.SINUOSIDADE_ACESSO / v_ms
        arestas += [(n0 + i, k, w), (k, n0 + i, w)]
    novo = Grafo.de_arestas(list(grafo.lat) + list(lat), list(grafo.lon) + list(lon), arestas)
    return novo, [n0 + i for i in range(len(lat))], dists


def malha_sintetica(
    lat: Sequence[float],
    lon: Sequence[float],
    vizinhos: int = 5,
    fator_sinuosidade: float = 1.3,
    velocidade_kmh: float = 70.0,
) -> tuple[Grafo, float]:
    """Grafo FALSO para desenvolvimento: cada sede ligada às ``vizinhos`` mais próximas.

    O peso é a distância em linha reta × ``fator_sinuosidade`` ÷ ``velocidade_kmh``. Devolve o
    grafo e a velocidade máxima equivalente (para a heurística do A* continuar admissível).
    """
    n = len(lat)
    arestas: set[tuple[int, int, float]] = set()
    v_ms = velocidade_kmh / 3.6
    for u in range(n):
        dists = sorted((haversine_m(lat[u], lon[u], lat[v], lon[v]), v) for v in range(n) if v != u)
        for d, v in dists[:vizinhos]:
            w = round(d * fator_sinuosidade / v_ms, 1)
            arestas.add((u, v, w))
            arestas.add((v, u, w))
    # Cada aresta custa (distância reta × fator) ÷ v, então distância reta ÷ (v ÷ fator) nunca
    # supera o custo real: v ÷ fator é a "velocidade máxima" que mantém h admissível.
    return Grafo.de_arestas(lat, lon, arestas), velocidade_kmh / fator_sinuosidade
