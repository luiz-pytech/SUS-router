"""Base comum dos motions do vídeo do SUS-Router.

Tudo é desenhado em coordenadas de pixel (1920x1080, origem no canto superior esquerdo) e
mandado quadro a quadro para o ffmpeg, que grava MP4 H.264 a 30 fps.

Uso: python motions/mNN_*.py [--rapido]   (--rapido grava em 960x540 para conferir)
Os dados vêm de docs/data/ (os mesmos JSON da página).
"""
from __future__ import annotations

import heapq
import json
import math
import os
import subprocess
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.collections import LineCollection  # noqa: E402

# ---------------------------------------------------------------- identidade visual
CASCO = "#0E1A2B"  # 60%: fundo
VELA = "#E9F1F5"  # 30%: texto e linhas
BOIA = "#FFC83D"  # 10%: só destaque
# tons derivados do Casco e da Vela (misturas), para malha e elementos secundários
CASCO_2 = "#16263C"
CASCO_3 = "#22344D"
NEVOA = "#5B6F87"
VELA_2 = "#A9BACB"

W, H, FPS = 1920, 1080, 30
RAPIDO = "--rapido" in sys.argv
ESCALA = 0.5 if RAPIDO else 1.0

RAIZ = Path(os.environ.get("SUSROUTER", Path(__file__).resolve().parents[1]))
DADOS = RAIZ / "docs" / "data"
SAIDA = Path(os.environ.get("SAIDA_MOTIONS", Path(__file__).resolve().parent / "saida"))

plt.rcParams.update(
    {
        "font.family": "Inter",
        "text.color": VELA,
        "mathtext.fontset": "custom",
        "mathtext.rm": "Inter",
        "mathtext.it": "Inter:italic",
        "mathtext.bf": "Inter:bold",
    }
)

# Zona livre para a câmera do apresentador (canto inferior direito)
ZONA_CAMERA = (W - 480, H - 300, W, H)


# ---------------------------------------------------------------- tempo e easing
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease(t):
    """Ease in-out cúbico em [0, 1]."""
    t = clamp(t)
    return 4 * t * t * t if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2


def ease_out(t):
    t = clamp(t)
    return 1 - (1 - t) ** 3


def fase(t, ini, fim):
    """Progresso 0..1 de t no intervalo [ini, fim] (em segundos)."""
    return clamp((t - ini) / (fim - ini)) if fim > ini else float(t >= ini)


def mix(c1, c2, a):
    c1 = np.array(matplotlib.colors.to_rgb(c1))
    c2 = np.array(matplotlib.colors.to_rgb(c2))
    return tuple(c1 * (1 - a) + c2 * a)


def fmt(n, casas=0):
    """Número no padrão brasileiro: 42.952 / 0,988."""
    s = f"{n:,.{casas}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


# ---------------------------------------------------------------- vídeo
class Video:
    def __init__(self, nome: str):
        SAIDA.mkdir(parents=True, exist_ok=True)
        self.caminho = SAIDA / f"{nome}.mp4"
        self.w, self.h = int(W * ESCALA), int(H * ESCALA)
        self.fig = plt.figure(figsize=(self.w / 100, self.h / 100), dpi=100, facecolor=CASCO)
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set_xlim(0, W)
        self.ax.set_ylim(H, 0)
        self.ax.axis("off")
        self.ax.set_facecolor(CASCO)
        self.proc = subprocess.Popen(
            [
                "ffmpeg", "-y", "-loglevel", "error",
                "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{self.w}x{self.h}", "-r", str(FPS),
                "-i", "-",
                "-c:v", "libx264", "-preset", "medium", "-crf", "16",
                "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                str(self.caminho),
            ],
            stdin=subprocess.PIPE,
        )
        self.n = 0

    def quadro(self):
        self.fig.canvas.draw()
        buf = np.asarray(self.fig.canvas.buffer_rgba())[:, :, :3]
        self.proc.stdin.write(np.ascontiguousarray(buf).tobytes())
        self.n += 1

    def fechar(self):
        self.proc.stdin.close()
        self.proc.wait()
        plt.close(self.fig)
        print(f"{self.caminho.name}: {self.n} quadros, {self.n / FPS:.1f} s")

    def rodar(self, duracao: float, desenhar):
        """Chama desenhar(t) para cada quadro de 0 até duracao segundos."""
        total = int(round(duracao * FPS))
        previa = os.environ.get("PREVIA")  # ex.: PREVIA=2,8,14 grava só esses instantes em PNG
        if previa:
            instantes = sorted(float(x) for x in previa.split(","))
            j = 0
            for i in range(total):
                desenhar(i / FPS)
                if j < len(instantes) and i / FPS >= instantes[j]:
                    self.fig.savefig(SAIDA / f"{self.caminho.stem}_{instantes[j]:.1f}.png", facecolor=CASCO)
                    j += 1
                    if j == len(instantes):
                        break
            self.proc.stdin.close(); self.proc.wait(); plt.close(self.fig)
            return
        for i in range(total):
            desenhar(i / FPS)
            self.quadro()
        self.fechar()


def pt(v):
    """Tamanho em pontos tipográficos para pixels do quadro (a figura tem 100 dpi)."""
    return v * 0.72 * ESCALA


def texto(ax, x, y, s, tam=28, cor=VELA, peso="regular", ha="left", va="baseline", alpha=1.0, **kw):
    return ax.text(x, y, s, fontsize=pt(tam), color=cor, fontweight=peso, ha=ha, va=va, alpha=alpha, **kw)


def cabecalho(ax, numero: str, rotulo: str, titulo: str):
    """Selo amarelo pequeno + título grande, no canto superior esquerdo."""
    a = texto(ax, 80, 92, f"{numero} · {rotulo.upper()}", tam=22, cor=BOIA, peso="bold")
    b = texto(ax, 80, 152, titulo, tam=50, peso="bold")
    return [a, b]


def rodape(ax, s):
    return texto(ax, 80, H - 50, s, tam=17, cor=NEVOA)


def aparecer(artistas, a):
    for x in artistas:
        x.set_alpha(a)


# ---------------------------------------------------------------- dados
def _json(nome):
    with open(DADOS / nome, encoding="utf-8") as f:
        return json.load(f)


class Grafo:
    def __init__(self):
        g = _json("grafo.json")
        self.n = g["n_nos"]
        self.lat = np.array(g["lat"])
        self.lon = np.array(g["lon"])
        self.inicio = np.array(g["adj_inicio"], dtype=np.int64)
        self.destino = np.array(g["adj_destino"], dtype=np.int64)
        self.peso = np.array(g["adj_tempo_s"])
        self.vmax = g["velocidade_max_kmh"]
        self.origem_aresta = np.repeat(np.arange(self.n), np.diff(self.inicio))

    def reverso(self):
        r = Grafo.__new__(Grafo)
        r.n, r.lat, r.lon, r.vmax = self.n, self.lat, self.lon, self.vmax
        ordem = np.argsort(self.destino, kind="stable")
        r.destino = self.origem_aresta[ordem]
        r.peso = self.peso[ordem]
        cont = np.bincount(self.destino, minlength=self.n)
        r.inicio = np.concatenate([[0], np.cumsum(cont)])
        r.origem_aresta = self.destino[ordem]
        return r


def decodificar(texto_pl, precisao=5):
    pts, i, lat, lon, fator = [], 0, 0, 0, 10**precisao
    while i < len(texto_pl):
        for eixo in (0, 1):
            res, desl = 0, 0
            while True:
                b = ord(texto_pl[i]) - 63
                i += 1
                res |= (b & 0x1F) << desl
                desl += 5
                if b < 0x20:
                    break
            d = ~(res >> 1) if res & 1 else res >> 1
            if eixo == 0:
                lat += d
            else:
                lon += d
        pts.append((lat / fator, lon / fator))
    return pts


def polilinhas(g: Grafo, so_unicas=True):
    """Lista de arrays (k, 2) [lon, lat] com a forma de cada aresta (uma por par de nós)."""
    geo = _json("geometria.json")["arestas"]
    vistos, linhas, ids = set(), [], []
    for k in range(len(g.destino)):
        u, v = int(g.origem_aresta[k]), int(g.destino[k])
        if so_unicas:
            chave = (min(u, v), max(u, v))
            if chave in vistos:
                continue
            vistos.add(chave)
        if geo[k]:
            p = decodificar(geo[k])
            arr = np.array([[g.lon[u], g.lat[u]]] + [[b, a] for a, b in p] + [[g.lon[v], g.lat[v]]])
        else:
            arr = np.array([[g.lon[u], g.lat[u]], [g.lon[v], g.lat[v]]])
        linhas.append(arr)
        ids.append((u, v))
    return linhas, ids


def municipios():
    return _json("municipios.json")["municipios"]


def fluxos():
    return _json("fluxos.json")["fluxos"]


def tempos():
    t = _json("tempos_sedes.json")
    return t["cods"], np.array(t["segundos"], dtype=float)


def polos(limiar=365):
    return sorted([m for m in municipios() if m["realizadas"] >= limiar], key=lambda m: -m["realizadas"])


# ---------------------------------------------------------------- projeção
class Projecao:
    """lon/lat -> pixel, mantendo a proporção (cos da latitude média)."""

    def __init__(self, lon0, lon1, lat0, lat1, caixa):
        x0, y0, x1, y1 = caixa
        self.k = math.cos(math.radians((lat0 + lat1) / 2))
        larg_geo = (lon1 - lon0) * self.k
        alt_geo = lat1 - lat0
        s = min((x1 - x0) / larg_geo, (y1 - y0) / alt_geo)
        self.s = s
        self.cx_geo, self.cy_geo = (lon0 + lon1) / 2, (lat0 + lat1) / 2
        self.cx, self.cy = (x0 + x1) / 2, (y0 + y1) / 2

    def __call__(self, lon, lat):
        lon, lat = np.asarray(lon), np.asarray(lat)
        return (self.cx + (lon - self.cx_geo) * self.k * self.s, self.cy - (lat - self.cy_geo) * self.s)

    def xy(self, arr):
        x, y = self(arr[:, 0], arr[:, 1])
        return np.column_stack([x, y])

    @staticmethod
    def interpolar(p1: "Projecao", p2: "Projecao", a):
        p = Projecao.__new__(Projecao)
        p.k = p1.k
        p.s = p1.s * (p2.s / p1.s) ** a  # zoom geométrico fica natural
        # o centro anda de modo que o ponto central acompanhe o zoom
        p.cx_geo = p1.cx_geo + (p2.cx_geo - p1.cx_geo) * a
        p.cy_geo = p1.cy_geo + (p2.cy_geo - p1.cy_geo) * a
        p.cx = p1.cx + (p2.cx - p1.cx) * a
        p.cy = p1.cy + (p2.cy - p1.cy) * a
        return p


RN = (-38.62, -34.93, -6.99, -4.82)  # lon0, lon1, lat0, lat1


def proj_rn(caixa=(80, 200, 1440, 1000)):
    return Projecao(RN[0], RN[1], RN[2], RN[3], caixa)


def malha(ax, proj, linhas, cor=CASCO_3, lw=0.7, alpha=1.0, z=1):
    segs = [proj.xy(a) for a in linhas]
    lc = LineCollection(segs, colors=cor, linewidths=lw * ESCALA, alpha=alpha, zorder=z, capstyle="round")
    ax.add_collection(lc)
    return lc


# ---------------------------------------------------------------- algoritmos (para a visualização)
RAIO = 6371008.8


def haversine(lat1, lon1, lat2, lon2):
    p1, p2 = np.radians(lat1), np.radians(lat2)
    dp, dl = p2 - p1, np.radians(lon2 - lon1)
    a = np.sin(dp / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dl / 2) ** 2
    return 2 * RAIO * np.arcsin(np.sqrt(a))


def busca(g: Grafo, origens, destino=None, vel_h=None):
    """Dijkstra (vel_h=None) ou A* (vel_h em km/h). Devolve ordem de expansão, dist, anterior, dono."""
    n = g.n
    dist = np.full(n, np.inf)
    ant = np.full(n, -1, dtype=np.int64)
    dono = np.full(n, -1, dtype=np.int64)
    fechado = np.zeros(n, dtype=bool)
    if vel_h is not None:
        hv = haversine(g.lat, g.lon, g.lat[destino], g.lon[destino]) / (vel_h / 3.6)
    else:
        hv = np.zeros(n)
    heap = []
    for s in origens:
        dist[s] = 0
        dono[s] = s
        heapq.heappush(heap, (hv[s], s))
    ordem = []
    ini, dst, peso = g.inicio, g.destino, g.peso
    while heap:
        _, u = heapq.heappop(heap)
        if fechado[u]:
            continue
        fechado[u] = True
        ordem.append(u)
        if u == destino:
            break
        du = dist[u]
        for k in range(ini[u], ini[u + 1]):
            v = dst[k]
            nd = du + peso[k]
            if nd < dist[v]:
                dist[v] = nd
                ant[v] = u
                dono[v] = dono[u]
                heapq.heappush(heap, (nd + hv[v], v))
    return np.array(ordem), dist, ant, dono


def caminho(ant, t):
    c = [t]
    while ant[c[-1]] >= 0:
        c.append(int(ant[c[-1]]))
    return c[::-1]


def pontos_caminho(g, linhas_dir, cam):
    """Pontos lon/lat do caminho seguindo as curvas (linhas_dir: dict (u,v)->array)."""
    out = []
    for a, b in zip(cam[:-1], cam[1:]):
        seg = linhas_dir.get((a, b))
        if seg is None:
            seg = linhas_dir.get((b, a))
            seg = seg[::-1] if seg is not None else np.array([[g.lon[a], g.lat[a]], [g.lon[b], g.lat[b]]])
        out.append(seg if not out else seg[1:])
    return np.vstack(out)


def recorte_linha(xy, a):
    """Primeira fração a (0..1) do comprimento de uma polilinha em pixels."""
    if a >= 1:
        return xy
    if a <= 0:
        return xy[:1]
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(xy, axis=0).T))]
    alvo = d[-1] * a
    i = np.searchsorted(d, alvo)
    i = max(1, min(i, len(xy) - 1))
    f = (alvo - d[i - 1]) / max(d[i] - d[i - 1], 1e-9)
    return np.vstack([xy[:i], xy[i - 1] + (xy[i] - xy[i - 1]) * f])
