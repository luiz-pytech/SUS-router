"""Motions extras (N01..N15), sincronizados com as falas gravadas em 08/12.

Os tempos de entrada de cada elemento (cues) vêm da transcrição de cada gravação.
python motions/m_extra.py [n01 n02 ...]
"""
import sys

import numpy as np
from matplotlib.collections import LineCollection
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Rectangle

from comum import (
    BOIA, CASCO, CASCO_2, CASCO_3, ESCALA, NEVOA, VELA, VELA_2, W, H, Grafo, Projecao, Video, cabecalho,
    ease, ease_out, fase, fmt, malha, municipios, polilinhas, proj_rn, rodape, texto,
)


def s_pt(px):
    return (px * 0.72 * ESCALA) ** 2


def surge(arts, t, t0, dy=24):
    """Fade + leve subida a partir de t0."""
    a = ease_out(fase(t, t0, t0 + 0.6))
    for x in arts:
        x.set_alpha(a)
        if hasattr(x, "_y0"):
            x.set_y(x._y0 + dy * (1 - a))


def T(ax, x, y, s, **kw):
    kw.setdefault("alpha", 0)
    o = texto(ax, x, y, s, **kw)
    o._y0 = y
    return o


def caixa(ax, x, y, w, h, fc=CASCO_2, ec=CASCO_3, lw=1.5, z=1):
    p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=14", fc=fc, ec=ec, lw=lw * ESCALA,
                       zorder=z, alpha=0)
    ax.add_patch(p)
    return p


# ------------------------------------------------------------ N01 divisão do trabalho + roteiro
def n01():
    v = Video("N01_trabalho_e_roteiro")
    ax = v.ax
    cab = cabecalho(ax, "1", "Apresentação", "Trabalho individual")
    b1 = caixa(ax, 80, 230, 760, 200)
    t1 = [T(ax, 120, 300, "Luiz Felipe", tam=34, peso="bold"),
          T(ax, 120, 350, "modelagem, código, página web e vídeo", tam=22, cor=VELA_2),
          T(ax, 120, 392, "responsável por todo o conteúdo", tam=18, cor=NEVOA)]
    b2 = caixa(ax, 80, 460, 760, 200)
    t2 = [T(ax, 120, 530, "IA generativa (Claude)", tam=34, peso="bold", cor=BOIA),
          T(ax, 120, 580, "planejamento, edição do vídeo e partes do código", tam=22, cor=VELA_2),
          T(ax, 120, 622, "tudo revisado e testado; detalhes no README", tam=18, cor=NEVOA)]
    t_ag = T(ax, 980, 270, "NOS PRÓXIMOS MINUTOS", tam=20, peso="bold", cor=BOIA)
    itens = ["O problema", "A modelagem em grafo", "Os algoritmos", "A página web funcionando"]
    its = []
    for i, s in enumerate(itens):
        y = 350 + i * 100
        n = T(ax, 980, y, f"{i + 1}", tam=44, peso="bold", cor=BOIA)
        tx = T(ax, 1050, y, s, tam=34, peso="bold")
        its.append((n, tx))
    cues = [11.3, 12.5, 14.9, 17.0]

    def q(t):
        for c in cab:
            c.set_alpha(fase(t, 0, 0.5))
        b1.set_alpha(ease_out(fase(t, 0, 0.6)))
        surge(t1, t, 0.1)
        b2.set_alpha(ease_out(fase(t, 1.6, 2.2)))
        surge(t2, t, 1.7)
        surge([t_ag], t, 9.3)
        for (n, tx), c in zip(its, cues):
            surge([n, tx], t, c)

    v.rodar(25, q)


# ------------------------------------------------------------ N02 Unidade 1 x Unidade 3
def n02():
    v = Video("N02_unidade1_unidade3")
    ax = v.ax
    cabecalho(ax, "2", "O problema", "A pergunta mudou, o grafo também")
    cols = [
        (80, "UNIDADE 1", "Para onde o paciente vai?", ["nó = município", "aresta = fluxo de pacientes", "peso = número de internações"]),
        (980, "UNIDADE 3", "Quanto tempo de estrada?", ["nó = interseção da malha viária", "aresta = trecho de via (dirigida)", "peso = tempo de viagem"]),
    ]
    grupos = []
    for x, k, tit, lin in cols:
        b = caixa(ax, x, 250, 840, 420)
        a = [T(ax, x + 40, 320, k, tam=20, peso="bold", cor=BOIA), T(ax, x + 40, 390, tit, tam=38, peso="bold")]
        a += [T(ax, x + 40, 470 + i * 56, "· " + s, tam=24, cor=VELA_2) for i, s in enumerate(lin)]
        grupos.append((b, a))
    seta = T(ax, 950, 470, "→", tam=60, peso="bold", cor=BOIA, ha="center")
    fim = T(ax, 80, 760, "Mesmos dados do SIH/SUS 2024, nova pergunta, novo grafo.", tam=30, peso="bold")

    def q(t):
        for i, (b, a) in enumerate(grupos):
            t0 = [0, 1.4][i]
            b.set_alpha(ease_out(fase(t, t0, t0 + 0.6)))
            surge(a, t, t0 + 0.1)
        surge([seta], t, 1.2)
        surge([fim], t, 3.9)

    v.rodar(12, q)


# ------------------------------------------------------------ N03 excesso com o exemplo de Umarizal
def n03():
    v = Video("N03_excesso_exemplo")
    ax = v.ax
    cabecalho(ax, "3", "O resultado principal", "Excesso de deslocamento")
    t0 = T(ax, 80, 260, "Exemplo: Umarizal (391 urgências em 2024)", tam=26, cor=VELA_2)
    X0, L = 520, 1000
    escala = L / 70  # px por minuto
    linhas = [
        ("onde foi internado", "tempo médio real · 44% em Mossoró", 68.2, VELA_2, 6.4),
        ("polo mais próximo", "Apodi (limiar de 365)", 47.6, BOIA, 9.8),
    ]
    barras = []
    for i, (a, b, mins, cor, cue) in enumerate(linhas):
        y = 340 + i * 150
        r1 = T(ax, 80, y + 30, a, tam=28, peso="bold")
        r2 = T(ax, 80, y + 68, b, tam=18, cor=NEVOA)
        ax.add_patch(Rectangle((X0, y), L, 60, color=CASCO_2))
        rect = ax.add_patch(Rectangle((X0, y), 0, 60, color=cor))
        val = T(ax, X0, y + 30, "", tam=26, peso="bold", va="center", cor=CASCO)
        barras.append((r1, r2, rect, val, mins, cue, y))
    # diferença
    (dif,) = ax.plot([], [], color=BOIA, lw=3 * ESCALA)
    tdif = T(ax, 0, 0, "+21 min por internação", tam=24, peso="bold", cor=BOIA)
    form_box = caixa(ax, 80, 700, 1300, 150)
    f1 = T(ax, 120, 760, "excesso = (tempo real − tempo até o polo mais próximo) × internações", tam=26)
    f2 = T(ax, 120, 816, "Umarizal: 134 pacientes-hora por ano · RN inteiro: 42.952", tam=24, peso="bold", cor=BOIA)

    def q(t):
        surge([t0], t, 0)
        for r1, r2, rect, val, mins, cue, y in barras:
            surge([r1, r2], t, cue)
            a = ease_out(fase(t, cue + 0.2, cue + 1.4))
            w = mins * escala * a
            rect.set_width(w)
            m = int(round(mins * a))
            val.set_text(f"{m // 60} h {m % 60:02d}" if m >= 60 else f"{m} min")
            val.set_x(X0 + 20)
            val.set_alpha(a)
        a = ease_out(fase(t, 12.0, 12.8))
        x1, x2 = X0 + 47.6 * escala, X0 + 68.2 * escala
        y = 340 + 150 + 30
        dif.set_data([x1, x1 + (x2 - x1) * a], [y, y])
        tdif.set_position((x1 + 20, y + 64))
        tdif.set_alpha(a)
        form_box.set_alpha(ease_out(fase(t, 12.8, 13.4)))
        surge([f1], t, 12.9)
        surge([f2], t, 14.0)

    v.rodar(21, q)


# ------------------------------------------------------------ N04a da OSM ao grafo no navegador
def n04a():
    v = Video("N04a_pipeline_osm")
    ax = v.ax
    cabecalho(ax, "4", "Modelagem", "Do OpenStreetMap ao navegador")
    etapas = [
        ("OpenStreetMap", "malha viária do RN", 2.6),
        ("OSMnx", "filtro: rodovias e vias principais", 6.2),
        ("grafo compacto", "25.703 nós · 60.581 arestas", 8.9),
        ("navegador", "grafo.json de 1,2 MB", 12.3),
    ]
    arts = []
    for i, (a, b, cue) in enumerate(etapas):
        x = 80 + i * 450
        bx = caixa(ax, x, 380, 380, 220, fc=CASCO_2, ec=BOIA if i == 3 else CASCO_3)
        t1 = T(ax, x + 30, 470, a, tam=32, peso="bold", cor=BOIA if i == 3 else VELA)
        t2 = T(ax, x + 30, 530, b, tam=19, cor=VELA_2)
        seta = T(ax, x + 415, 500, "→", tam=44, peso="bold", cor=NEVOA, ha="center") if i < 3 else None
        arts.append((bx, t1, t2, seta, cue))
    nota = T(ax, 80, 740, "Sem o filtro, a malha completa ficaria grande demais para rodar no navegador.", tam=26,
             peso="bold")

    def q(t):
        for bx, t1, t2, seta, cue in arts:
            bx.set_alpha(ease_out(fase(t, cue, cue + 0.6)))
            surge([t1, t2], t, cue + 0.1)
            if seta is not None:
                surge([seta], t, cue + 0.5, dy=0)
        surge([nota], t, 9.6)

    v.rodar(22, q)


# ------------------------------------------------------------ N04b sedes ligadas à malha
def n04b():
    g = Grafo()
    linhas, _ = polilinhas(g)
    mun = municipios()
    v = Video("N04b_sedes_ligacao")
    ax = v.ax
    cabecalho(ax, "4", "Modelagem", "Cada sede vira um nó ligado à malha")
    pr = proj_rn((80, 220, 1340, 980))
    lc = malha(ax, pr, linhas, cor=CASCO_3, lw=0.6)
    segs, sedes, cor_seg = [], [], []
    for m in mun:
        no = m["no"]
        viz = int(g.destino[g.inicio[no]])
        a = pr(m["lon"], m["lat"])
        b = pr(g.lon[viz], g.lat[viz])
        segs.append([a, b])
        sedes.append(a)
    sedes = np.array(sedes)
    lig = LineCollection(segs, colors=[BOIA], linewidths=1.6 * ESCALA, zorder=3, alpha=0)
    ax.add_collection(lig)
    sc = ax.scatter(sedes[:, 0], sedes[:, 1], s=s_pt(7), color=VELA, zorder=4, alpha=0)
    destaque = []
    for nome, dx, dy in (("Galinhos", -30, -40), ("São Bento do Norte", 30, -40)):
        m = next(x for x in mun if x["nome"] == nome)
        x, y = pr(m["lon"], m["lat"])
        c = ax.scatter([x], [y], s=s_pt(30), facecolors="none", edgecolors=BOIA, linewidths=2.5 * ESCALA, zorder=5,
                       alpha=0)
        tx = T(ax, x + dx, y + dy, f"{nome}: {fmt(m['dist_ligacao_m'] / 1000, 1)} km", tam=20, peso="bold", cor=BOIA,
               ha="right" if dx < 0 else "left", zorder=6, bbox=dict(boxstyle="round,pad=0.25", fc=CASCO, ec="none"))
        destaque.append((c, tx))
    X = 1400
    p = [T(ax, X, 330, "167 sedes", tam=44, peso="bold"),
         T(ax, X, 370, "cada uma é um nó próprio", tam=19, cor=VELA_2),
         T(ax, X, 460, "trecho de acesso", tam=26, peso="bold", cor=BOIA),
         T(ax, X, 496, "distância × 1,3 ÷ 30 km/h", tam=19, cor=VELA_2),
         T(ax, X, 590, "casos especiais", tam=26, peso="bold"),
         T(ax, X, 626, "Galinhos: acesso também", tam=19, cor=VELA_2),
         T(ax, X, 652, "por barco; ligação de 4,8 km", tam=19, cor=VELA_2)]

    def q(t):
        sc.set_alpha(ease_out(fase(t, 0.2, 1.0)))
        lig.set_alpha(ease_out(fase(t, 2.0, 3.0)))
        surge(p[:2], t, 0.3)
        surge(p[2:4], t, 2.2)
        for c, tx in destaque:
            a = ease_out(fase(t, 4.5, 5.3))
            c.set_alpha(a)
            c.set_sizes([s_pt(30 + 10 * np.sin(max(0, t - 4.5) * 3))])
            tx.set_alpha(a)
        surge(p[4:], t, 5.0)

    v.rodar(23, q)


# ------------------------------------------------------------ N05a CSR
def n05a():
    v = Video("N05a_csr")
    ax = v.ax
    cabecalho(ax, "5", "Estrutura de dados", "Grafo compacto (CSR) no navegador")
    # grafo pequeno à esquerda
    pos = {0: (220, 420), 1: (480, 320), 2: (480, 560), 3: (740, 440)}
    arestas = [(0, 1, 4), (0, 2, 2), (1, 3, 5), (2, 1, 1), (2, 3, 8)]
    arts_g = []
    for u, w_, p in arestas:
        a = FancyArrowPatch(pos[u], pos[w_], arrowstyle="-|>", mutation_scale=22 * ESCALA, color=VELA_2,
                            lw=2 * ESCALA, shrinkA=30 * ESCALA, shrinkB=30 * ESCALA, alpha=0, zorder=2)
        ax.add_patch(a)
        mx, my = (pos[u][0] + pos[w_][0]) / 2, (pos[u][1] + pos[w_][1]) / 2
        tl = T(ax, mx, my - 12, str(p), tam=20, peso="bold", cor=BOIA, ha="center",
               bbox=dict(boxstyle="round,pad=0.2", fc=CASCO, ec="none"))
        arts_g += [a, tl]
    for k, (x, y) in pos.items():
        c = Circle((x, y), 30, fc=CASCO_2, ec=VELA, lw=2.5 * ESCALA, zorder=3, alpha=0)
        ax.add_patch(c)
        arts_g.append(c)
        arts_g.append(T(ax, x, y + 10, str(k), tam=24, peso="bold", ha="center", zorder=4))
    # vetores
    X0 = 920
    vet = [("inicio", [0, 2, 3, 5, 5]), ("destino", [1, 2, 3, 1, 3]), ("peso", [4, 2, 5, 1, 8])]
    linhas_v = []
    for i, (nome, vals) in enumerate(vet):
        y = 340 + i * 130
        tn = T(ax, X0, y + 40, nome, tam=24, peso="bold", cor=VELA_2)
        cel = []
        for j, val in enumerate(vals):
            x = X0 + 170 + j * 110
            r = Rectangle((x, y), 96, 64, fc=CASCO_2, ec=CASCO_3, lw=1.5 * ESCALA, alpha=0)
            ax.add_patch(r)
            tv = T(ax, x + 48, y + 44, str(val), tam=26, peso="bold", ha="center")
            cel.append((r, tv))
        linhas_v.append((tn, cel))
    nota = [T(ax, X0, 790, "vizinhos de u: destino[inicio[u] … inicio[u+1] − 1]", tam=22, cor=VELA_2),
            T(ax, 80, 900, "Três vetores contínuos: leve para baixar e rápido para percorrer.", tam=28, peso="bold")]

    def q(t):
        for x in arts_g:
            x.set_alpha(ease_out(fase(t, 0.2, 1.0)))
        for i, (tn, cel) in enumerate(linhas_v):
            c0 = 1.5 + i * 1.2
            surge([tn], t, c0)
            for j, (r, tv) in enumerate(cel):
                a = ease_out(fase(t, c0 + 0.1 * j, c0 + 0.1 * j + 0.5))
                r.set_alpha(a)
                tv.set_alpha(a)
        surge(nota[:1], t, 5.5)
        surge(nota[1:], t, 6.5)

    v.rodar(13, q)


# ------------------------------------------------------------ N05b heap mínimo
def n05b():
    v = Video("N05b_heap_minimo")
    ax = v.ax
    cabecalho(ax, "5", "Heap binário mínimo", "O menor tempo sempre no topo")
    vals0 = [3, 7, 5, 12, 9, 8, 15]
    pos = [(560, 300), (360, 470), (760, 470), (260, 640), (460, 640), (660, 640), (860, 640)]
    # sequência: remover 3 -> último (15) sobe -> desce trocando com 5 -> com 8
    estados = [
        (vals0, None, "heap com os tempos acumulados (minutos)"),
        ([None, 7, 5, 12, 9, 8, 15], 0, "remover_mínimo: sai o 3, o menor"),
        ([15, 7, 5, 12, 9, 8, None], None, "o último sobe para o topo"),
        ([5, 7, 15, 12, 9, 8, None], None, "desce trocando com o menor filho"),
        ([5, 7, 8, 12, 9, 15, None], None, "pronto: o 5 é o novo mínimo, O(log n) trocas"),
    ]
    cues = [0, 2.0, 4.0, 5.6, 7.2]
    arestas = [(0, 1), (0, 2), (1, 3), (1, 4), (2, 5), (2, 6)]
    for a, b in arestas:
        ax.plot([pos[a][0], pos[b][0]], [pos[a][1], pos[b][1]], color=CASCO_3, lw=2.5 * ESCALA, zorder=1)
    circ, txts = [], []
    for x, y in pos:
        c = Circle((x, y), 44, fc=CASCO_2, ec=VELA_2, lw=2.5 * ESCALA, zorder=2)
        ax.add_patch(c)
        circ.append(c)
        txts.append(texto(ax, x, y + 12, "", tam=30, peso="bold", ha="center", zorder=3))
    leg = texto(ax, 80, 830, "", tam=28, peso="bold", cor=BOIA)
    saiu = texto(ax, 1000, 300, "", tam=30, peso="bold", cor=BOIA)
    X = 1050
    lat = [T(ax, X, 470, "Dijkstra pega o menor", tam=26, peso="bold"),
           T(ax, X, 510, "tempo em O(log n),", tam=26, peso="bold"),
           T(ax, X, 550, "sem varrer todos os nós", tam=26, peso="bold"),
           T(ax, X, 610, "implementado em Python e JS,", tam=19, cor=VELA_2),
           T(ax, X, 640, "sem biblioteca", tam=19, cor=VELA_2)]

    def q(t):
        k = max(i for i, c in enumerate(cues) if t >= c)
        vals, removido, s = estados[k]
        for i, (c, tx) in enumerate(zip(circ, txts)):
            vv = vals[i]
            tx.set_text("" if vv is None else str(vv))
            c.set_alpha(0.25 if vv is None else 1)
            c.set_edgecolor(BOIA if (i == 0 and vv is not None) else VELA_2)
        leg.set_text(s)
        saiu.set_text("saiu: 3" if k >= 1 else "")
        surge(lat, t, 8.5)

    v.rodar(16, q)


# ------------------------------------------------------------ N07 superfonte + grafo reverso
def n07():
    v = Video("N07_superfonte_reverso")
    ax = v.ax
    cabecalho(ax, "7", "Múltiplas origens", "Superfonte e grafo reverso")
    S = (230, 520)
    polos = {"A": (560, 330), "B": (560, 710)}
    nos = {"m1": (900, 300), "m2": (900, 520), "m3": (900, 740), "x": (1200, 520)}
    ares = [("A", "m1"), ("A", "m2"), ("B", "m2"), ("B", "m3"), ("m2", "x"), ("m1", "x")]
    pts = {**polos, **nos}
    # arestas de peso zero
    z = []
    for p in polos.values():
        a = FancyArrowPatch(S, p, arrowstyle="-|>", mutation_scale=20 * ESCALA, color=NEVOA, lw=2 * ESCALA,
                            linestyle=(0, (4, 3)), shrinkA=40 * ESCALA, shrinkB=34 * ESCALA, alpha=0)
        ax.add_patch(a)
        z.append(a)
    z_t = [T(ax, 360, 400, "peso 0", tam=20, peso="bold", cor=VELA_2), T(ax, 360, 670, "peso 0", tam=20, peso="bold", cor=VELA_2)]
    setas = []
    for u, w_ in ares:
        a = FancyArrowPatch(pts[u], pts[w_], arrowstyle="-|>", mutation_scale=20 * ESCALA, color=VELA_2, lw=2 * ESCALA,
                            shrinkA=32 * ESCALA, shrinkB=32 * ESCALA, alpha=0)
        ax.add_patch(a)
        setas.append((a, u, w_))
    cs = Circle(S, 44, fc=VELA, ec=CASCO, lw=2 * ESCALA, zorder=3, alpha=0)
    ax.add_patch(cs)
    ts = T(ax, S[0], S[1] + 90, "superfonte", tam=22, peso="bold", ha="center")
    circ = {}
    lab_polos = []
    for k, (x, y) in pts.items():
        polo = k in polos
        c = Circle((x, y), 34, fc=CASCO_2, ec=BOIA if polo else VELA_2, lw=2.5 * ESCALA, zorder=3, alpha=0)
        ax.add_patch(c)
        circ[k] = c
        if polo:
            lab_polos.append(T(ax, x, y - 50, f"polo {k}", tam=20, peso="bold", ha="center", cor=BOIA, zorder=4))
    rot = {k: T(ax, x, y + 10, "", tam=18, peso="bold", ha="center", zorder=4) for k, (x, y) in nos.items()}
    txt = [T(ax, 1340, 360, "o primeiro polo que chega", tam=26, peso="bold"),
           T(ax, 1340, 398, "a um nó é o mais próximo", tam=26, peso="bold"),
           T(ax, 1340, 520, "mas a pergunta é o tempo", tam=26, peso="bold", cor=BOIA),
           T(ax, 1340, 558, "ATÉ o polo, não a partir dele", tam=26, peso="bold", cor=BOIA),
           T(ax, 1340, 640, "com mão única isso muda:", tam=20, cor=VELA_2),
           T(ax, 1340, 668, "inverto todas as arestas", tam=20, cor=VELA_2)]
    dono = {"m1": "A", "m2": "A", "m3": "B", "x": "A"}
    ordem = {"m1": 1.2, "m2": 1.6, "m3": 1.9, "x": 2.6}
    C_FLIP = 14.0

    def q(t):
        cs.set_alpha(ease_out(fase(t, 0, 0.5)))
        surge([ts], t, 0)
        for a in z:
            a.set_alpha(ease_out(fase(t, 0.3, 0.9)))
        surge(z_t, t, 0.5)
        for c in circ.values():
            c.set_alpha(ease_out(fase(t, 0.2, 0.8)))
        flip = ease(fase(t, C_FLIP, C_FLIP + 1.2))
        for a, u, w_ in setas:
            a.set_alpha(ease_out(fase(t, 0.4, 1.0)))
            if flip > 0.5:
                a.set_positions(pts[w_], pts[u])
                a.set_color(BOIA)
            else:
                a.set_positions(pts[u], pts[w_])
                a.set_color(VELA_2)
        for k, c0 in ordem.items():
            on = t >= c0
            circ[k].set_facecolor(VELA if (on and dono[k] == "A") else (NEVOA if on else CASCO_2))
            rot[k].set_text(dono[k] if on else "")
            rot[k].set_color(CASCO)
            rot[k].set_alpha(1 if on else 0)
        surge(lab_polos, t, 0.3)
        surge(txt[:2], t, 1.0)
        surge(txt[2:4], t, 5.5)
        surge(txt[4:], t, C_FLIP)

    v.rodar(19, q)


# ------------------------------------------------------------ N08 desempenho no navegador
def n08():
    v = Video("N08_navegador")
    ax = v.ax
    cabecalho(ax, "7", "Desempenho", "Tudo roda no navegador")
    cards = [("1,2 MB", "malha inteira em JSON", 0.3), ("CSR", "vetores tipados, sem objetos por nó", 4.4),
             ("~6 ms", "Dijkstra de múltiplas origens\nsobre os 25.703 nós", 10.0)]
    arts = []
    for i, (a, b, cue) in enumerate(cards):
        x = 80 + i * 590
        bx = caixa(ax, x, 300, 540, 340, ec=BOIA if i == 2 else CASCO_3)
        t1 = T(ax, x + 40, 440, a, tam=72, peso="bold", cor=BOIA if i == 2 else VELA)
        t2 = [T(ax, x + 40, 510 + j * 34, l, tam=21, cor=VELA_2) for j, l in enumerate(b.split("\n"))]
        arts.append((bx, [t1] + t2, cue))
    nota = T(ax, 80, 760, "Sem a modelagem compacta, a página não daria conta de recalcular o estado na hora.", tam=26,
             peso="bold")

    def q(t):
        for bx, a, cue in arts:
            bx.set_alpha(ease_out(fase(t, cue, cue + 0.6)))
            surge(a, t, cue + 0.1)
        surge([nota], t, 17.4)

    v.rodar(23, q)


# ------------------------------------------------------------ N13 o caso de Assú
def n13():
    g = Grafo()
    linhas, _ = polilinhas(g)
    mun = {m["nome"]: m for m in municipios()}
    v = Video("N13_caso_assu")
    ax = v.ax
    cabecalho(ax, "9", "Resultados", "O caso de Assú")
    pr = Projecao(-37.8, -36.3, -6.0, -4.9, (80, 220, 1300, 1000))
    malha(ax, pr, linhas, cor=CASCO_3, lw=0.8)
    a = pr(mun["Assú"]["lon"], mun["Assú"]["lat"])
    m = pr(mun["Mossoró"]["lon"], mun["Mossoró"]["lat"])
    ca = ax.scatter([a[0]], [a[1]], s=s_pt(26), color=BOIA, edgecolors=CASCO, linewidths=2 * ESCALA, zorder=5, alpha=0)
    cm = ax.scatter([m[0]], [m[1]], s=s_pt(40), color=VELA, edgecolors=CASCO, linewidths=2 * ESCALA, zorder=5, alpha=0)
    ta = T(ax, a[0] + 26, a[1] + 8, "Assú (é polo)", tam=24, peso="bold", cor=BOIA, zorder=6,
           bbox=dict(boxstyle="round,pad=0.25", fc=CASCO, ec="none"))
    tm = T(ax, m[0] - 26, m[1] - 20, "Mossoró", tam=24, peso="bold", ha="right", zorder=6,
           bbox=dict(boxstyle="round,pad=0.25", fc=CASCO, ec="none"))
    seta = FancyArrowPatch(a, m, connectionstyle="arc3,rad=0.25", arrowstyle="-|>", mutation_scale=30 * ESCALA,
                           color=VELA, lw=4 * ESCALA, shrinkA=20 * ESCALA, shrinkB=24 * ESCALA, alpha=0, zorder=4)
    ax.add_patch(seta)
    X = 1380
    p = [T(ax, X, 330, "1.957", tam=56, peso="bold"), T(ax, X, 368, "urgências de moradores de Assú", tam=19, cor=VELA_2),
         T(ax, X, 470, "70%", tam=56, peso="bold", cor=BOIA), T(ax, X, 508, "internados em Mossoró", tam=19, cor=VELA_2),
         T(ax, X, 610, "23%", tam=56, peso="bold"), T(ax, X, 648, "internados no próprio município", tam=19, cor=VELA_2),
         T(ax, 80, 1040, "Sem dados de especialidade e de leitos, isso é pergunta a investigar, não conclusão.", tam=24,
           peso="bold")]

    def q(t):
        ca.set_alpha(ease_out(fase(t, 0, 0.6)))
        surge([ta], t, 0.1)
        surge(p[:2], t, 0.4)
        cm.set_alpha(ease_out(fase(t, 4.5, 5.0)))
        surge([tm], t, 4.5)
        seta.set_alpha(ease_out(fase(t, 4.8, 5.6)))
        surge(p[2:4], t, 5.0)
        surge(p[4:6], t, 6.0)
        surge(p[6:], t, 9.2)

    v.rodar(22, q)


# ------------------------------------------------------------ N15 limitações e links
def n15():
    v = Video("N15_limitacoes_links")
    ax = v.ax
    cabecalho(ax, "11", "Limitações", "O que o SUS-Router não sabe")
    itens = [("leitos disponíveis", 2.2), ("especialidade de cada cidade", 6.0), ("como a regulação decide", 9.0)]
    arts = []
    for i, (s, cue) in enumerate(itens):
        y = 300 + i * 100
        x_ = T(ax, 80, y, "×", tam=44, peso="bold", cor=BOIA)
        tx = T(ax, 150, y, s, tam=36, peso="bold")
        arts.append(([x_, tx], cue))
    bx = caixa(ax, 80, 590, 1300, 150, ec=BOIA)
    f = [T(ax, 120, 652, "Não serve para decisão clínica.", tam=30, peso="bold"),
         T(ax, 120, 702, "Serve para levantar perguntas e apontar onde investigar.", tam=24, cor=VELA_2)]
    links = [T(ax, 80, 840, "github.com/luiz-pytech/SUS-router", tam=30, peso="bold", cor=BOIA),
             T(ax, 80, 890, "luiz-pytech.github.io/SUS-router", tam=30, peso="bold"),
             T(ax, 80, 930, "código, dados e página interativa", tam=19, cor=VELA_2)]

    def q(t):
        for a, cue in arts:
            surge(a, t, cue)
        bx.set_alpha(ease_out(fase(t, 12.7, 13.3)))
        surge(f, t, 12.8)
        surge(links, t, 34.8)

    v.rodar(46, q)


CENAS = {"n01": n01, "n02": n02, "n03": n03, "n04a": n04a, "n04b": n04b, "n05a": n05a, "n05b": n05b, "n07": n07,
         "n08": n08, "n13": n13, "n15": n15}

if __name__ == "__main__":
    alvo = [a for a in sys.argv[1:] if not a.startswith("--")] or list(CENAS)
    for n in alvo:
        CENAS[n]()
