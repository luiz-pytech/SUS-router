"""Motions M01, M02, M03, M04, M07, M08, M09, M10, M11 e M12 do vídeo do SUS-Router.

python motions/m_cenas.py [m01 m02 ...] [--rapido]
Sem argumentos, grava todos. Números lidos de docs/data/ e data/processed/.
"""
import csv
import json
import sys
from collections import Counter, defaultdict

import numpy as np
from matplotlib.collections import LineCollection
from matplotlib.patches import FancyBboxPatch, Rectangle

from comum import (
    BOIA, CASCO, CASCO_2, CASCO_3, ESCALA, H, NEVOA, RAIZ, VELA, VELA_2, W, Grafo, Projecao, Video,
    busca, cabecalho, ease, ease_out, fase, fluxos, fmt, haversine, malha, mix, municipios,
    polilinhas, polos, proj_rn, rodape, tempos, texto,
)

_G = None
_L = None


def grafo():
    global _G, _L
    if _G is None:
        _G = Grafo()
        _L = polilinhas(_G)
    return _G, _L[0], _L[1]


def s_pt(px):
    """Área de marcador do scatter para um diâmetro em pixels."""
    return (px * 0.72 * ESCALA) ** 2


def bezier(p0, p1, curva=0.18, n=28):
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    meio = (p0 + p1) / 2
    d = p1 - p0
    normal = np.array([-d[1], d[0]])
    c = meio + normal * curva
    t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 2 * p0 + 2 * (1 - t) * t * c + t**2 * p1


# =================================================================== M01 abertura
def m01():
    g, linhas, ids = grafo()
    v = Video("M01_abertura")
    ax = v.ax
    pr = Projecao(-38.75, -34.8, -7.3, -4.5, (0, 0, W, H))
    natal = (-35.21, -5.79)
    dist = np.array([np.hypot(a[0, 0] - natal[0], a[0, 1] - natal[1]) for a in linhas])
    ordem = np.argsort(dist)
    lc = malha(ax, pr, [linhas[i] for i in ordem], cor=CASCO_3, lw=0.7)
    n = len(ordem)
    base = np.array(mix(CASCO, CASCO_3, 1.0) + (1.0,))
    cores = np.tile(base, (n, 1))
    t1 = texto(ax, W / 2, 520, "SUS-Router", tam=120, peso="bold", ha="center", alpha=0)
    barra = ax.add_patch(Rectangle((W / 2 - 60, 560), 120, 6, color=BOIA, alpha=0))
    t2 = texto(ax, W / 2, 640, "Para onde vai o paciente de urgência do SUS no Rio Grande do Norte",
               tam=32, ha="center", cor=VELA_2, alpha=0)
    t3 = texto(ax, W / 2, 980, "DCA3702 · Algoritmos e Estruturas de Dados II · UFRN · 2026.2", tam=20,
               ha="center", cor=NEVOA, alpha=0)

    def q(t):
        k = int(n * ease(fase(t, 0, 3.0)))
        c = cores.copy()
        c[:k, 3] = 1
        c[k:, 3] = 0
        lc.set_color(c)
        a = ease_out(fase(t, 1.2, 2.4))
        t1.set_alpha(a)
        t1.set_y(520 + 30 * (1 - a))
        barra.set_alpha(ease_out(fase(t, 2.0, 2.8)))
        t2.set_alpha(ease_out(fase(t, 2.2, 3.2)))
        t3.set_alpha(ease_out(fase(t, 2.6, 3.6)))

    v.rodar(7, q)


# =================================================================== M02 o problema
def m02():
    mun = municipios()
    por = {m["cod6"]: m for m in mun}
    fl = fluxos()
    v = Video("M02_problema_fluxos")
    ax = v.ax
    cabecalho(ax, "2", "O problema", "Para onde o paciente vai")
    pr = proj_rn((80, 220, 1360, 1000))
    xy = {c: pr(m["lon"], m["lat"]) for c, m in por.items()}
    recebido = Counter()
    arcos = []
    for o, lista in fl.items():
        for d, qtd in lista:
            if d != o:
                recebido[d] += qtd
                if qtd >= 5:
                    arcos.append((o, d, qtd))
    arcos.sort(key=lambda a: a[2])
    curvas = [bezier(xy[o], xy[d]) for o, d, _ in arcos]
    larg = np.array([0.4 + 3.2 * np.sqrt(q / 1400) for _, _, q in arcos]) * ESCALA
    lc = LineCollection([c[:1] for c in curvas], linewidths=larg, colors=[(*mix(CASCO, VELA, 1), 0.28)],
                        zorder=2, capstyle="round")
    ax.add_collection(lc)
    # partículas nos maiores fluxos
    grandes = [i for i, a in enumerate(arcos) if a[2] >= 80]
    fase_p = np.random.default_rng(3).random(len(grandes))
    sc_p = ax.scatter([], [], s=s_pt(3.5), color=VELA, linewidths=0, zorder=4, alpha=0.9)
    # sedes
    sem_local = {m["cod6"] for m in mun if not any(d == m["cod6"] for d, _ in fl.get(m["cod6"], []))}
    cods = list(por)
    pxy = np.array([xy[c] for c in cods])
    sc = ax.scatter(pxy[:, 0], pxy[:, 1], s=s_pt(5), color=VELA_2, linewidths=0, zorder=3)
    # destinos crescem
    top = [c for c, _ in recebido.most_common(6)]
    tam_final = np.array([0 if c not in top else 10 + 46 * np.sqrt(recebido[c] / recebido[top[0]])
                          for c in cods])
    sc_dest = ax.scatter(pxy[:, 0], pxy[:, 1], s=0, facecolors="none", edgecolors=BOIA,
                         linewidths=1.6 * ESCALA, zorder=5)
    rot = []
    desloc = {"Natal": (26, 6), "Mossoró": (-20, -30), "São José de Mipibu": (24, 22), "Pau dos Ferros": (0, 44),
              "Santa Cruz": (-10, 38), "Caicó": (-14, 40)}
    for c in top:
        nome = por[c]["nome"]
        dx, dy = desloc.get(nome, (20, 0))
        ha = "left" if dx > 0 else "right" if dx < -25 else "center"
        rot.append(texto(ax, xy[c][0] + dx, xy[c][1] + dy, nome, tam=18, peso="bold", cor=BOIA, ha=ha, alpha=0,
                         zorder=6))
    # anéis nos 83 sem internação local
    idx_sem = [i for i, c in enumerate(cods) if c in sem_local]
    sc_sem = ax.scatter(pxy[idx_sem, 0], pxy[idx_sem, 1], s=s_pt(13), facecolors="none", edgecolors=VELA,
                        linewidths=1.3 * ESCALA, zorder=5, alpha=0)
    # painel
    X = 1440
    p1 = texto(ax, X, 300, fmt(sum(q for l in fl.values() for _, q in l)), tam=58, peso="bold", alpha=0)
    p1b = texto(ax, X, 340, "urgências de moradores do RN em 2024", tam=18, cor=VELA_2, alpha=0)
    fora = sum(q for o, l in fl.items() for d, q in l if d != o)
    p2 = texto(ax, X, 420, "metade", tam=58, peso="bold", alpha=0)
    p2b = texto(ax, X, 460, f"foi internada fora do município ({fmt(fora)})", tam=18, cor=VELA_2, alpha=0)
    nm = sum(recebido[c] for c in top[:2])
    p3 = texto(ax, X, 540, f"{round(100 * nm / fora)}%", tam=58, peso="bold", cor=BOIA, alpha=0)
    p3b = texto(ax, X, 580, "dessas foram para Natal ou Mossoró", tam=18, cor=VELA_2, alpha=0)
    p4 = texto(ax, X, 660, f"{len(sem_local)} de 167", tam=58, peso="bold", alpha=0)
    p4b = texto(ax, X, 700, "municípios sem nenhuma urgência", tam=18, cor=VELA_2, alpha=0)
    p4c = texto(ax, X, 726, "internada no próprio município", tam=18, cor=VELA_2, alpha=0)
    perg = texto(ax, 80, 1040, "Quanto tempo de estrada isso custa?", tam=30, peso="bold", cor=BOIA, alpha=0)
    T_ARC0, T_ARC1 = 1.0, 7.0

    def q(t):
        a = ease(fase(t, T_ARC0, T_ARC1))
        k_total = len(curvas)
        segs = []
        for i, c in enumerate(curvas):
            # cada arco começa num momento diferente (os menores primeiro) e cresce em 1,2 s
            ini = (i / k_total) * 0.75
            f = np.clip((a - ini) / 0.25, 0, 1)
            m_ = max(2, int(round(f * len(c))))
            segs.append(c[:m_] if f > 0 else c[:1])
        lc.set_segments(segs)
        # partículas
        fp = fase(t, T_ARC1 - 0.5, T_ARC1 + 0.5)
        if fp > 0:
            pos = []
            for j, i in enumerate(grandes):
                u = (fase_p[j] + t * 0.35) % 1.0
                c = curvas[i]
                pos.append(c[int(u * (len(c) - 1))])
            sc_p.set_offsets(np.array(pos))
            sc_p.set_alpha(0.9 * fp)
        cresce = ease_out(fase(t, 3.0, 8.0))
        sc_dest.set_sizes(s_pt(tam_final * cresce))
        for r in rot:
            r.set_alpha(fase(t, 6.5, 7.5))
        for (a1, a2), (ti, tf) in zip(((p1, p1b), (p2, p2b), (p3, p3b)), ((1.0, 2.0), (4.0, 5.0), (8.0, 9.0))):
            a1.set_alpha(ease_out(fase(t, ti, tf)))
            a2.set_alpha(ease_out(fase(t, ti + 0.2, tf + 0.2)))
        f4 = ease_out(fase(t, 11.0, 12.0))
        for a_ in (p4, p4b, p4c):
            a_.set_alpha(f4)
        sc_sem.set_alpha(f4 * (0.65 + 0.35 * np.cos((t - 11) * 4)) if t > 11 else 0)
        perg.set_alpha(ease_out(fase(t, 15.0, 16.0)))

    v.rodar(20, q)


# =================================================================== M03 dados e polos
def m03():
    mun = municipios()
    v = Video("M03_dados_polos")
    ax = v.ax
    cabecalho(ax, "3", "Os dados", "O que conta como polo")
    pr = proj_rn((80, 220, 1300, 960))
    g, linhas, _ = grafo()
    malha(ax, pr, linhas, cor=CASCO_2, lw=0.6)
    xy = np.array([pr(m["lon"], m["lat"]) for m in mun])
    real = np.array([m["realizadas"] for m in mun])
    tam = 5 + 60 * np.sqrt(real / real.max())
    sc = ax.scatter(xy[:, 0], xy[:, 1], s=s_pt(tam), linewidths=1.2 * ESCALA, zorder=3)
    X = 1380
    tl = texto(ax, X, 300, "limiar N", tam=20, cor=VELA_2)
    tn = texto(ax, X, 372, "", tam=64, peso="bold")
    tnb = texto(ax, X, 412, "internações de urgência realizadas no ano", tam=18, cor=VELA_2)
    # trilho do controle deslizante
    trilho_x0, trilho_x1, ty = X, 1840, 470
    ax.plot([trilho_x0, trilho_x1], [ty, ty], color=CASCO_3, lw=6 * ESCALA, solid_capstyle="round", zorder=2)
    (cheio,) = ax.plot([], [], color=VELA, lw=6 * ESCALA, solid_capstyle="round", zorder=3)
    bola = ax.scatter([trilho_x0], [ty], s=s_pt(22), color=VELA, zorder=4, edgecolors=CASCO, linewidths=2 * ESCALA)
    tp = texto(ax, X, 590, "", tam=64, peso="bold", cor=BOIA)
    tpb = texto(ax, X, 630, "polos (municípios com pelo menos N)", tam=18, cor=VELA_2)
    aviso = [
        texto(ax, X, 720, "Elegibilidade observada, não capacidade.", tam=20, peso="bold", alpha=0),
        texto(ax, X, 752, "O SIH não diz quantos leitos existem", tam=18, cor=VELA_2, alpha=0),
        texto(ax, X, 778, "nem que especialidade a cidade tem.", tam=18, cor=VELA_2, alpha=0),
    ]
    caixa = FancyBboxPatch((80, 975), 1250, 80, boxstyle=f"round,pad=0,rounding_size={12}", fc=CASCO_2, ec=CASCO_3,
                           lw=1.2 * ESCALA, zorder=5, alpha=0)
    ax.add_patch(caixa)
    form = texto(ax, 110, 1026, "excesso = (tempo até onde foi internado − tempo até o polo mais próximo) × internações",
                 tam=21, zorder=6, alpha=0)
    form2 = texto(ax, 1300, 1026, "pacientes-hora/ano", tam=18, cor=BOIA, ha="right", zorder=6, alpha=0)
    lim_max = 365

    def n_de(t):
        f = ease(fase(t, 1.5, 8.5))
        return max(1, int(round(np.exp(np.log(1) + f * (np.log(lim_max) - np.log(1))))))

    def q(t):
        n = n_de(t)
        polo = real >= n
        fc = np.where(polo[:, None], np.array(mix(BOIA, BOIA, 0) + (0.9,)), np.array(mix(CASCO, NEVOA, 0.7) + (0.8,)))
        ec = np.where(polo[:, None], np.array(mix(CASCO, CASCO, 0) + (1.0,)), np.array(mix(CASCO, CASCO, 0) + (1.0,)))
        sc.set_facecolors(fc)
        sc.set_edgecolors(ec)
        tn.set_text(fmt(n))
        tp.set_text(str(int(polo.sum())))
        fr = np.log(n) / np.log(lim_max)
        xb = trilho_x0 + (trilho_x1 - trilho_x0) * fr
        cheio.set_data([trilho_x0, xb], [ty, ty])
        bola.set_offsets([[xb, ty]])
        for a_ in aviso:
            a_.set_alpha(ease_out(fase(t, 9.5, 10.5)))
        a = ease_out(fase(t, 12.0, 13.0))
        caixa.set_alpha(a)
        form.set_alpha(a)
        form2.set_alpha(a)

    v.rodar(18, q)


# =================================================================== M04 a malha vira grafo
def m04():
    g, linhas, ids = grafo()
    mun = {m["nome"]: m for m in municipios()}
    alvo = mun["Jucurutu"]
    v = Video("M04_malha_grafo")
    ax = v.ax
    cab = cabecalho(ax, "4", "Modelagem", "A malha viária vira um grafo")
    caixa = (80, 220, 1340, 1000)
    p_rn = proj_rn(caixa)
    # zoom: janela de ~7 km em volta da sede
    dlat = 0.075
    dlon = dlat * (caixa[2] - caixa[0]) / (caixa[3] - caixa[1]) / np.cos(np.radians(6))
    p_zoom = Projecao(alvo["lon"] - dlon, alvo["lon"] + dlon, alvo["lat"] - dlat, alvo["lat"] + dlat, caixa)
    # ordem de revelação: oeste -> leste
    x0s = np.array([a[:, 0].mean() for a in linhas])
    ordem = np.argsort(x0s)
    linhas_o = [linhas[i] for i in ordem]
    ids_o = [ids[i] for i in ordem]
    todos = np.vstack(linhas_o)
    cortes = np.cumsum([len(a) for a in linhas_o])[:-1]
    lc = LineCollection([], colors=[VELA_2], linewidths=0.7 * ESCALA, zorder=2)
    ax.add_collection(lc)
    # nós e arestas da janela do zoom
    perto = np.where(haversine(g.lat, g.lon, alvo["lat"], alvo["lon"]) < 15000)[0]
    perto_set = set(perto.tolist())
    sede = alvo["no"]
    sc_nos = ax.scatter([], [], s=s_pt(13), color=VELA, edgecolors=CASCO, linewidths=1.5 * ESCALA, zorder=5)
    # pares dirigidos para saber mão única
    pares = set(zip(g.origem_aresta.tolist(), g.destino.tolist()))
    mao_unica = [(u, v_) for (u, v_) in ids_o if u in perto_set and ((v_, u) not in pares or (u, v_) not in pares)]
    # rótulos de peso: arestas próximas à sede, de tamanho legível
    cand = []
    for k in range(len(g.destino)):
        u, v_ = int(g.origem_aresta[k]), int(g.destino[k])
        if u in perto_set and v_ in perto_set and u < v_ and u != sede and v_ != sede:
            d = haversine(g.lat[u], g.lon[u], alvo["lat"], alvo["lon"])
            cand.append((d, g.peso[k], u, v_))
    cand.sort()
    escolhidas, usados = [], set()
    for d, w, u, v_ in cand:
        if w < 25 or u in usados or v_ in usados:
            continue
        escolhidas.append((w, u, v_))
        usados |= {u, v_}
        if len(escolhidas) == 5:
            break
    rot_peso = [texto(ax, 0, 0, f"{fmt(w / 60, 1)} min", tam=16, peso="bold", cor=BOIA, ha="center", va="center",
                      zorder=7, alpha=0, bbox=dict(boxstyle="round,pad=0.25", fc=CASCO, ec="none")) for w, _, _ in escolhidas]
    # sede e ligação
    k_lig = [k for k in range(g.inicio[sede], g.inicio[sede + 1])]
    viz = int(g.destino[k_lig[0]])
    (lig,) = ax.plot([], [], color=BOIA, lw=2.4 * ESCALA, ls=(0, (3, 2)), zorder=4, alpha=0)
    sc_sede = ax.scatter([], [], s=s_pt(22), marker="s", color=BOIA, edgecolors=CASCO, linewidths=2 * ESCALA, zorder=6)
    t_sede = texto(ax, 0, 0, "sede de Jucurutu", tam=20, peso="bold", cor=BOIA, zorder=7, alpha=0)
    t_lig = texto(ax, 0, 0, f"ligação de {alvo['dist_ligacao_m']} m: distância × 1,3 ÷ 30 km/h", tam=16,
                  cor=VELA_2, zorder=7, alpha=0)
    # painel
    X = 1420
    c1 = texto(ax, X, 330, "", tam=58, peso="bold")
    c1b = texto(ax, X, 370, "nós (interseções)", tam=18, cor=VELA_2)
    c2 = texto(ax, X, 470, "", tam=58, peso="bold")
    c2b = texto(ax, X, 510, "arestas dirigidas (trechos de via)", tam=18, cor=VELA_2)
    leg = [
        texto(ax, X, 620, "peso da aresta", tam=20, peso="bold", alpha=0),
        texto(ax, X, 654, "= comprimento ÷ velocidade da via", tam=18, cor=VELA_2, alpha=0),
        texto(ax, X, 706, "dirigida", tam=20, peso="bold", alpha=0),
        texto(ax, X, 740, "porque existe mão única", tam=18, cor=VELA_2, alpha=0),
    ]
    fonte = rodape(ax, "Malha: OpenStreetMap via OSMnx, rodovias e vias principais do RN")
    T_DES, T_Z0, T_Z1 = 4.5, 6.5, 10.0

    def q(t):
        za = ease(fase(t, T_Z0, T_Z1))
        p = Projecao.interpolar(p_rn, p_zoom, za) if za > 0 else p_rn
        k = int(len(linhas_o) * ease(fase(t, 0.3, T_DES)))
        if k > 0:
            xs, ys = p(todos[:, 0], todos[:, 1])
            pts = np.column_stack([xs, ys])
            segs = np.split(pts, cortes)[:k]
            lc.set_segments(segs)
        lw = (0.7 + 1.6 * za) * ESCALA
        lc.set_linewidth(lw)
        lc.set_color(mix(VELA_2, NEVOA, 0.35 * (1 - za)) if za < 1 else NEVOA)
        c1.set_text(fmt(int(g.n * ease(fase(t, 0.3, T_DES)))))
        c2.set_text(fmt(int(len(g.destino) * ease(fase(t, 0.3, T_DES)))))
        # detalhes do zoom
        fz = fase(t, T_Z1 - 0.3, T_Z1 + 0.7)
        if fz > 0:
            nx, ny = p(g.lon[perto], g.lat[perto])
            msk = (nx > caixa[0]) & (nx < caixa[2]) & (ny > caixa[1]) & (ny < caixa[3]) & (perto != sede)
            sc_nos.set_offsets(np.column_stack([nx[msk], ny[msk]]))
            sc_nos.set_alpha(fz)
            sx, sy = p(g.lon[sede], g.lat[sede])
            vx, vy = p(g.lon[viz], g.lat[viz])
            fl = fase(t, T_Z1 + 1.0, T_Z1 + 1.8)
            sc_sede.set_offsets([[sx, sy]])
            sc_sede.set_alpha(fl)
            lig.set_data([sx, vx], [sy, vy])
            lig.set_alpha(fl)
            t_sede.set_position((sx + 22, sy - 18))
            t_sede.set_alpha(fl)
            t_lig.set_position((sx + 22, sy + 12))
            t_lig.set_alpha(fl)
            for i, (w, u, v_) in enumerate(escolhidas):
                ux, uy = p(g.lon[u], g.lat[u])
                vx2, vy2 = p(g.lon[v_], g.lat[v_])
                rot_peso[i].set_position(((ux + vx2) / 2, (uy + vy2) / 2))
                rot_peso[i].set_alpha(fase(t, T_Z1 + 2.2 + 0.3 * i, T_Z1 + 2.8 + 0.3 * i))
        else:
            sc_nos.set_offsets(np.empty((0, 2)))
        for i, l_ in enumerate(leg):
            l_.set_alpha(ease_out(fase(t, T_Z1 + 1.5 + 0.4 * (i // 2), T_Z1 + 2.3 + 0.4 * (i // 2))))

    # recorte para o zoom não invadir o painel
    lc.set_clip_path(Rectangle((caixa[0] - 40, caixa[1] - 30), caixa[2] - caixa[0] + 60, caixa[3] - caixa[1] + 10,
                               transform=ax.transData))
    v.rodar(18, q)


# =================================================================== M07 gráfico do A*
def m07():
    val = json.load(open(RAIZ / "data" / "processed" / "validacao.json"))
    linhas_ = []
    for a in val["astar"]:
        nome = "Dijkstra" if a["algoritmo"] == "Dijkstra" else f"A* {int(a['velocidade_h_kmh'])} km/h"
        linhas_.append((nome, a["visitados_medio"], a["rotas_subotimas"], a["excesso_medio_pct"], a["admissivel"]))
    n_pares = val["pares_networkx"]
    v = Video("M07_astar_velocidade_garantia")
    ax = v.ax
    cabecalho(ax, "6", "A* em 200 rotas", "Velocidade contra garantia")
    y0, dy = 340, 98
    X_NOME, X_B1, L_B1, X_B2, L_B2 = 80, 420, 640, 1180, 560
    texto(ax, X_B1, 300, "nós expandidos por rota (média)", tam=20, cor=VELA_2)
    texto(ax, X_B2, 300, f"rotas subótimas, de {n_pares}", tam=20, cor=VELA_2)
    vmax = max(l[1] for l in linhas_)
    barras = []
    for i, (nome, vis, sub, exc, adm) in enumerate(linhas_):
        y = y0 + i * dy
        texto(ax, X_NOME, y + 12, nome, tam=26, peso="bold", va="center")
        texto(ax, X_NOME, y + 46, ("sem heurística" if nome == "Dijkstra" else "admissível") if adm else "inadmissível", tam=17, cor=VELA_2 if adm else BOIA,
              va="center")
        ax.add_patch(Rectangle((X_B1, y - 6), L_B1, 36, color=CASCO_2, zorder=1))
        ax.add_patch(Rectangle((X_B2, y - 6), L_B2, 36, color=CASCO_2, zorder=1))
        b1 = ax.add_patch(Rectangle((X_B1, y - 6), 0, 36, color=VELA_2, zorder=2))
        b2 = ax.add_patch(Rectangle((X_B2, y - 6), 0, 36, color=BOIA, zorder=2))
        t1 = texto(ax, X_B1 + 10, y + 12, "", tam=20, peso="bold", va="center", zorder=3)
        t2 = texto(ax, X_B2 + 10, y + 12, "", tam=20, peso="bold", va="center", zorder=3)
        barras.append((b1, b2, t1, t2, vis, sub, exc))
    nota = texto(ax, 80, 900, "Abaixo de 110 km/h a heurística pode superestimar: o A* fica mais rápido e perde a garantia.",
                 tam=22, peso="bold", alpha=0)

    def q(t):
        for i, (b1, b2, t1, t2, vis, sub, exc) in enumerate(barras):
            a = ease_out(fase(t, 0.8 + 0.25 * i, 2.6 + 0.25 * i))
            w1 = L_B1 * vis / vmax * a
            b1.set_width(w1)
            t1.set_text(fmt(vis * a))
            t1.set_x(X_B1 + w1 + 12)
            a2 = ease_out(fase(t, 4.0 + 0.25 * i, 5.8 + 0.25 * i))
            w2 = L_B2 * sub / n_pares * a2
            b2.set_width(w2)
            txt = f"{int(round(sub * a2))}"
            if sub and a2 >= 1:
                txt += f"   (+{fmt(exc, 1)}% de tempo)"
            t2.set_text(txt if a2 > 0 else "")
            t2.set_x(X_B2 + w2 + 12)
        nota.set_alpha(ease_out(fase(t, 8.0, 9.0)))

    v.rodar(14, q)


# =================================================================== M08 múltiplas origens
def cores_territorio(dono, ids, lista_polos, fixo=None):
    """Colore territórios vizinhos com tons diferentes (coloração gulosa da adjacência)."""
    adj = defaultdict(set)
    for u, v_ in ids:
        a, b = dono[u], dono[v_]
        if a != b and a >= 0 and b >= 0:
            adj[a].add(b)
            adj[b].add(a)
    tons = ["#E9F1F5", "#4E6787", "#9CB1C7", "#2F4560", "#C9D6E2"]
    cor = dict(fixo or {})
    for p in sorted(lista_polos, key=lambda p: -len(adj[p])):
        if p in cor:
            continue
        usadas = {cor[q] for q in adj[p] if q in cor}
        cor[p] = next((t for t in tons if t not in usadas), tons[0])
    return cor


def m08():
    g, linhas, ids = grafo()
    rev = g.reverso()
    ps = polos()
    nos_polo = [p["no"] for p in ps]
    nome_no = {p["no"]: p["nome"] for p in ps}
    mos = next(p for p in ps if p["nome"] == "Mossoró")["no"]
    ordem1, dist1, _, dono1 = busca(rev, nos_polo)
    ordem2, dist2, _, dono2 = busca(rev, [n for n in nos_polo if n != mos])
    imp = {r["nome"]: float(r["pacientes_hora_a_mais"]) for r in csv.DictReader(open(RAIZ / "data/processed/impacto_polos.csv"))}
    v = Video("M08_multiorigem_falha_polo")
    ax = v.ax
    cabecalho(ax, "7", "Dijkstra de múltiplas origens", "Uma busca só para o estado inteiro")
    caixa = (80, 230, 1360, 1000)
    pr = proj_rn(caixa)
    lc = malha(ax, pr, linhas, cor=CASCO_3, lw=0.6, z=2)
    n_e = len(ids)
    U = np.array([u for u, _ in ids])
    V_ = np.array([b for _, b in ids])
    passo1 = np.full(g.n, np.inf)
    passo1[ordem1] = np.arange(len(ordem1))
    e_passo1 = np.maximum(passo1[U], passo1[V_])
    e_dono1 = np.where(passo1[U] >= passo1[V_], dono1[U], dono1[V_])
    passo2 = np.full(g.n, np.inf)
    passo2[ordem2] = np.arange(len(ordem2))
    e_dono2 = np.where(passo2[U] >= passo2[V_], dono2[U], dono2[V_])
    cor1 = cores_territorio(dono1, ids, nos_polo, fixo={mos: BOIA})
    cor2 = cores_territorio(dono2, ids, [n for n in nos_polo if n != mos], fixo={k: c for k, c in cor1.items() if k != mos})
    rgb = lambda c: np.array(mix(c, c, 0))  # noqa: E731
    c_e1 = np.array([rgb(cor1[d]) if d >= 0 else rgb(CASCO_3) for d in e_dono1])
    c_e2 = np.array([rgb(cor2[d]) if d >= 0 else rgb(CASCO_3) for d in e_dono2])
    mudou = (e_dono1 == mos)
    # ordem de recoloração da área de Mossoró, pela nova distância
    e_dist2 = np.maximum(dist2[U], dist2[V_])
    rank2 = np.full(n_e, np.inf)
    idx = np.where(mudou)[0]
    rank2[idx[np.argsort(e_dist2[idx])]] = np.arange(len(idx))
    base = np.array(mix(CASCO, CASCO_3, 0.85))
    # superfonte
    sx, sy = 760, 228
    pxy = np.array([pr(g.lon[n], g.lat[n]) for n in nos_polo])
    lc_s = LineCollection([[(sx, sy), tuple(p)] for p in pxy], colors=[VELA_2], linewidths=1.0 * ESCALA,
                          linestyles=(0, (3, 3)), zorder=3, alpha=0)
    ax.add_collection(lc_s)
    sc_s = ax.scatter([sx], [sy], s=s_pt(30), color=VELA, edgecolors=CASCO, linewidths=2 * ESCALA, zorder=6, alpha=0)
    t_s = texto(ax, sx + 26, sy + 8, "superfonte", tam=20, peso="bold", alpha=0, zorder=7)
    t_s2 = texto(ax, sx + 26, sy + 36, "aresta de peso 0 até cada polo", tam=16, cor=VELA_2, alpha=0, zorder=7)
    sc_p = ax.scatter(pxy[:, 0], pxy[:, 1], s=s_pt(14), color=CASCO, edgecolors=VELA, linewidths=2.2 * ESCALA, zorder=5)
    i_mos = nos_polo.index(mos)
    mx, my = pxy[i_mos]
    t_mos = texto(ax, mx - 18, my - 18, "Mossoró", tam=20, peso="bold", cor=BOIA, ha="right", zorder=7, alpha=0,
                  bbox=dict(boxstyle="round,pad=0.2", fc=CASCO, ec="none"))
    (x1,) = ax.plot([mx - 12, mx + 12], [my - 12, my + 12], color=BOIA, lw=4 * ESCALA, zorder=8, alpha=0)
    (x2,) = ax.plot([mx - 12, mx + 12], [my + 12, my - 12], color=BOIA, lw=4 * ESCALA, zorder=8, alpha=0)
    X = 1420
    pain = [
        (texto(ax, X, 330, f"{len(ps)} polos", tam=50, peso="bold", alpha=0), 0.5),
        (texto(ax, X, 368, "todos partem ao mesmo tempo", tam=18, cor=VELA_2, alpha=0), 0.7),
        (texto(ax, X, 440, "o primeiro polo a chegar", tam=22, peso="bold", alpha=0), 9.5),
        (texto(ax, X, 470, "a um nó é o mais próximo dele", tam=22, peso="bold", alpha=0), 9.5),
        (texto(ax, X, 520, "roda no grafo reverso: tempo ATÉ o polo", tam=17, cor=VELA_2, alpha=0), 10.5),
    ]
    t_off = texto(ax, X, 640, "E se Mossoró parar?", tam=30, peso="bold", cor=BOIA, alpha=0)
    t_imp = texto(ax, X, 730, "", tam=56, peso="bold", alpha=0)
    t_impb = texto(ax, X, 768, "pacientes-hora de estrada por ano", tam=18, cor=VELA_2, alpha=0)
    T_S0, T_W0, T_W1 = 0.6, 4.0, 9.5
    T_OFF, T_R0, T_R1 = 13.0, 15.0, 20.0

    def q(t):
        # superfonte
        fs = ease_out(fase(t, T_S0, T_S0 + 1.0)) * (1 - fase(t, T_W0 + 1.0, T_W0 + 2.0))
        lc_s.set_alpha(0.8 * fs)
        sc_s.set_alpha(fs)
        t_s.set_alpha(fs)
        t_s2.set_alpha(fs)
        # onda
        k = len(ordem1) * ease(fase(t, T_W0, T_W1))
        acesa = e_passo1 < k
        cores = np.tile(base, (n_e, 1))
        idade = np.clip((k - e_passo1[acesa]) / (0.04 * len(ordem1)), 0, 1)[:, None]
        cores[acesa] = c_e1[acesa] * (0.55 + 0.45 * idade) + np.array(mix(VELA, VELA, 0)) * 0.45 * (1 - idade)
        cores[acesa] = np.clip(cores[acesa], 0, 1)
        # Mossoró desliga
        if t >= T_R0:
            r = len(idx) * ease(fase(t, T_R0, T_R1))
            troca = rank2 < r
            cores[troca] = c_e2[troca]
            pend = mudou & ~troca
            cores[pend] = mix(CASCO, BOIA, 0.35)
        elif t >= T_OFF:
            f = fase(t, T_OFF, T_OFF + 1.5)
            cores[mudou] = c_e1[mudou] * (1 - f) + np.array(mix(CASCO, BOIA, 0.35)) * f
        lc.set_color(cores)
        lw = np.full(n_e, 0.6 * ESCALA)
        lw[acesa] = 1.5 * ESCALA
        lc.set_linewidth(lw)
        for a_, ti in pain:
            a_.set_alpha(ease_out(fase(t, ti, ti + 0.8)))
        t_mos.set_alpha(ease_out(fase(t, T_W1 - 1, T_W1)))
        fo = ease_out(fase(t, T_OFF, T_OFF + 0.6))
        x1.set_alpha(fo)
        x2.set_alpha(fo)
        t_off.set_alpha(fo)
        fi = fase(t, T_R1 - 1.0, T_R1 + 1.0)
        t_imp.set_alpha(ease_out(fi))
        t_impb.set_alpha(ease_out(fi))
        t_imp.set_text(f"+{fmt(imp['Mossoró'] * ease_out(fi))}")
        t_imp.set_color(BOIA)

    v.rodar(25, q)


# =================================================================== M09 resultados
def m09():
    met = list(csv.DictReader(open(RAIZ / "data/processed/metricas_municipios.csv")))
    imp = list(csv.DictReader(open(RAIZ / "data/processed/impacto_polos.csv")))
    total = sum(float(r["pacientes_hora_excesso"]) for r in met)
    met.sort(key=lambda r: -float(r["pacientes_hora_excesso"]))
    imp.sort(key=lambda r: -float(r["pacientes_hora_a_mais"]))
    top = met[:7]
    topi = imp[:5]
    v = Video("M09_resultados")
    ax = v.ax
    cabecalho(ax, "9", "Resultados", "Onde o paciente viaja além do necessário")
    big = texto(ax, 80, 330, "", tam=84, peso="bold", cor=BOIA)
    bigb = texto(ax, 80, 378, "pacientes-hora por ano além do polo mais próximo (limiar 365)", tam=20, cor=VELA_2)
    texto(ax, 80, 450, "municípios que mais pesam", tam=20, cor=VELA_2)
    vmax = float(top[0]["pacientes_hora_excesso"])
    b1 = []
    for i, r in enumerate(top):
        y = 488 + i * 62
        texto(ax, 80, y + 18, r["nome"], tam=22, peso="bold", va="center")
        rect = ax.add_patch(Rectangle((330, y), 0, 36, color=VELA_2))
        tv = texto(ax, 340, y + 18, "", tam=19, va="center")
        b1.append((rect, tv, float(r["pacientes_hora_excesso"])))
    X = 1060
    texto(ax, X, 450, "custo de desligar cada polo", tam=20, cor=VELA_2)
    vmi = float(topi[0]["pacientes_hora_a_mais"])
    b2 = []
    for i, r in enumerate(topi):
        y = 488 + i * 62
        texto(ax, X, y + 18, r["nome"], tam=22, peso="bold", va="center")
        rect = ax.add_patch(Rectangle((X + 250, y), 0, 36, color=BOIA if i == 0 else VELA_2))
        tv = texto(ax, X + 260, y + 18, "", tam=19, va="center")
        b2.append((rect, tv, float(r["pacientes_hora_a_mais"])))
    nota = texto(ax, 80, 1010, "Excesso alto é achado a investigar (regulação, leito, especialidade), não erro do SUS.",
                 tam=20, cor=VELA_2, alpha=0)

    def q(t):
        a = ease_out(fase(t, 0.5, 3.0))
        big.set_text(fmt(total * a))
        for i, (rect, tv, val) in enumerate(b1):
            f = ease_out(fase(t, 3.0 + 0.2 * i, 4.6 + 0.2 * i))
            w = 380 * val / vmax * f
            rect.set_width(w)
            tv.set_x(330 + w + 10)
            tv.set_text(fmt(val * f) if f > 0 else "")
        for i, (rect, tv, val) in enumerate(b2):
            f = ease_out(fase(t, 6.5 + 0.2 * i, 8.1 + 0.2 * i))
            w = 300 * val / vmi * f
            rect.set_width(w)
            tv.set_x(X + 250 + w + 10)
            tv.set_text(f"+{fmt(val * f)}" if f > 0 else "")
        nota.set_alpha(ease_out(fase(t, 10.5, 11.5)))

    v.rodar(16, q)


# =================================================================== M10 validação
def m10():
    val = json.load(open(RAIZ / "data/processed/validacao.json"))
    cods, seg = tempos()
    idx = {c: i for i, c in enumerate(cods)}
    xs, ys = [], []
    with open(RAIZ / "data/external/rn-flow-sus/distancias_rn.csv") as f:
        for r in csv.DictReader(f):
            o, d = r["origem"], r["destino"]
            if o in idx and d in idx and o != d and r["horas"]:
                xs.append(float(r["horas"]))
                ys.append(seg[idx[o], idx[d]] / 3600)
    xs, ys = np.array(xs), np.array(ys)
    r = np.corrcoef(xs, ys)[0, 1]
    v = Video("M10_validacao")
    ax = v.ax
    cabecalho(ax, "10", "Validação", "Conferido contra NetworkX e OSRM")
    # grade 200
    n = val["pares_networkx"]
    ok = n - val["divergencias"]
    cols, lado, gap = 20, 30, 8
    gx, gy = 80, 300
    quad = []
    for i in range(n):
        cx, cy = gx + (i % cols) * (lado + gap), gy + (i // cols) * (lado + gap)
        quad.append(ax.add_patch(Rectangle((cx, cy), lado, lado, color=CASCO_3)))
    t1 = texto(ax, gx, gy + 10 * (lado + gap) + 80, "", tam=56, peso="bold")
    t1b = texto(ax, gx, gy + 10 * (lado + gap) + 122, "pares sorteados com a mesma resposta do NetworkX", tam=19, cor=VELA_2)
    t1c = texto(ax, gx, gy + 10 * (lado + gap) + 150, "(Dijkstra e A* admissível; a versão JS passa nos mesmos casos)",
                tam=17, cor=NEVOA)
    # dispersão
    X0, Y0, X1, Y1 = 960, 300, 1460, 800
    lim = max(xs.max(), ys.max()) * 1.04
    px = lambda h: X0 + (X1 - X0) * h / lim  # noqa: E731
    py = lambda h: Y1 - (Y1 - Y0) * h / lim  # noqa: E731
    ax.plot([X0, X1], [Y1, Y1], color=NEVOA, lw=1.2 * ESCALA)
    ax.plot([X0, X0], [Y1, Y0], color=NEVOA, lw=1.2 * ESCALA)
    for h in range(0, int(lim) + 1, 2):
        texto(ax, px(h), Y1 + 30, f"{h} h", tam=15, cor=NEVOA, ha="center")
        texto(ax, X0 - 12, py(h) + 5, f"{h} h", tam=15, cor=NEVOA, ha="right")
    texto(ax, (X0 + X1) / 2, Y1 + 66, "tempo pelo OSRM (roteador de referência)", tam=17, cor=VELA_2, ha="center")
    texto(ax, X0, Y0 - 24, "tempo pelo SUS-Router", tam=17, cor=VELA_2)
    (diag,) = ax.plot([px(0), px(lim)], [py(0), py(lim)], color=BOIA, lw=1.6 * ESCALA, ls=(0, (4, 3)), alpha=0, zorder=4)
    t_diag = texto(ax, px(lim * 0.78), py(lim * 0.86), "y = x", tam=16, cor=BOIA, alpha=0)
    ordem = np.random.default_rng(1).permutation(len(xs))
    pts = np.column_stack([px(xs[ordem]), py(ys[ordem])])
    sc = ax.scatter([], [], s=s_pt(2.2), color=VELA, alpha=0.25, linewidths=0, zorder=3)
    XT = 1500
    tr = texto(ax, XT, 440, f"r = {fmt(r, 3)}", tam=48, peso="bold", cor=BOIA, alpha=0)
    trb = texto(ax, XT, 476, f"{fmt(len(xs))} pares de sedes", tam=18, cor=VELA_2, alpha=0)
    tq = texto(ax, XT, 560, f"razão mediana {fmt(val['osrm']['razao_mediana'], 2)}", tam=22, peso="bold", alpha=0)
    tqb = texto(ax, XT, 592, "nossos tempos ≈ 10% menores:", tam=17, cor=VELA_2, alpha=0)
    tqc = texto(ax, XT, 616, "sem trânsito nem semáforo", tam=17, cor=VELA_2, alpha=0)

    def q(t):
        k = int(ok * ease(fase(t, 0.6, 4.0)))
        for i, p in enumerate(quad):
            p.set_color(VELA if i < k else CASCO_3)
        t1.set_text(f"{k} de {n}")
        m_ = int(len(pts) * ease(fase(t, 4.5, 9.0)))
        sc.set_offsets(pts[:m_] if m_ else np.empty((0, 2)))
        fd = ease_out(fase(t, 8.5, 9.5))
        diag.set_alpha(fd)
        t_diag.set_alpha(fd)
        for a_ in (tr, trb):
            a_.set_alpha(ease_out(fase(t, 9.5, 10.5)))
        for a_ in (tq, tqb, tqc):
            a_.set_alpha(ease_out(fase(t, 11.0, 12.0)))

    v.rodar(16, q)


# =================================================================== M11 Kruskal (opcional)
def m11():
    ps = polos()
    cods, seg = tempos()
    idx = {c: i for i, c in enumerate(cods)}
    n = len(ps)
    arestas = []
    for i in range(n):
        for j in range(i + 1, n):
            a, b = idx[ps[i]["cod6"]], idx[ps[j]["cod6"]]
            arestas.append(((seg[a, b] + seg[b, a]) / 2, i, j))
    arestas.sort()
    pai = list(range(n))

    def achar(x):
        while pai[x] != x:
            pai[x] = pai[pai[x]]
            x = pai[x]
        return x

    eventos = []  # (i, j, aceita, peso)
    aceitas = 0
    for w, i, j in arestas:
        ri, rj = achar(i), achar(j)
        ok = ri != rj
        if ok:
            pai[ri] = rj
            aceitas += 1
        eventos.append((i, j, ok, w))
        if aceitas == n - 1:
            break
    v = Video("M11_kruskal_opcional")
    ax = v.ax
    cabecalho(ax, "Opcional", "Kruskal", "A menor rede que liga os 21 polos")
    pr = proj_rn((80, 230, 1360, 1000))
    g, linhas, _ = grafo()
    malha(ax, pr, linhas, cor=CASCO_2, lw=0.6)
    pxy = np.array([pr(p["lon"], p["lat"]) for p in ps])
    lc_ok = LineCollection([], colors=[BOIA], linewidths=3 * ESCALA, zorder=3)
    lc_teste = LineCollection([], colors=[VELA], linewidths=2 * ESCALA, zorder=4)
    ax.add_collection(lc_ok)
    ax.add_collection(lc_teste)
    ax.scatter(pxy[:, 0], pxy[:, 1], s=s_pt(14), color=VELA, edgecolors=CASCO, linewidths=2 * ESCALA, zorder=5)
    X = 1420
    c1 = texto(ax, X, 330, "", tam=50, peso="bold")
    texto(ax, X, 366, f"arestas testadas (de {len(arestas)}), da mais curta", tam=17, cor=VELA_2)
    c2 = texto(ax, X, 460, "", tam=50, peso="bold", cor=BOIA)
    texto(ax, X, 496, f"aceitas (uma árvore tem {n - 1})", tam=17, cor=VELA_2)
    c3 = texto(ax, X, 600, "", tam=26, peso="bold", alpha=0)
    texto(ax, X, 690, "rejeitada = fecharia um ciclo", tam=18, cor=VELA_2)
    texto(ax, X, 716, "teste de ciclo com union-find", tam=18, cor=VELA_2)
    rodape(ax, "Peso = tempo de estrada entre os polos calculado pelo Dijkstra; as linhas retas só representam a ligação.")
    T0, T1 = 1.0, 13.0
    ne = len(eventos)
    soma_final = sum(w for _, _, ok, w in eventos if ok) / 3600

    def q(t):
        # ritmo acelera: primeiras arestas devagar
        f = fase(t, T0, T1)
        pos = ne * (f ** 1.8)
        k = int(pos)
        ok_segs = [[pxy[i], pxy[j]] for i, j, ok, _ in eventos[:k] if ok]
        lc_ok.set_segments(ok_segs)
        if k < ne and f > 0:
            i, j, ok, _ = eventos[k]
            lc_teste.set_segments([[pxy[i], pxy[j]]])
            lc_teste.set_color(BOIA if ok else NEVOA)
            lc_teste.set_alpha(1.0 - (pos - k) * 0.7)
        else:
            lc_teste.set_segments([])
        c1.set_text(str(min(k, ne)))
        c2.set_text(str(len(ok_segs)))
        c3.set_text(f"soma: {fmt(soma_final, 1)} h de estrada")
        c3.set_alpha(ease_out(fase(t, T1 + 0.3, T1 + 1.2)))

    v.rodar(17, q)


# =================================================================== M12 encerramento
def m12():
    g, linhas, _ = grafo()
    v = Video("M12_encerramento")
    ax = v.ax
    pr = Projecao(-38.75, -34.8, -7.3, -4.5, (0, 0, W, H))
    lc = malha(ax, pr, linhas, cor=CASCO_2, lw=0.7)
    t1 = texto(ax, W / 2, 470, "Obrigado", tam=96, peso="bold", ha="center", alpha=0)
    b = ax.add_patch(Rectangle((W / 2 - 60, 510), 120, 6, color=BOIA, alpha=0))
    t2 = texto(ax, W / 2, 590, "SUS-Router · Luiz Felipe de Souza Silva", tam=30, ha="center", cor=VELA_2, alpha=0)
    t3 = texto(ax, W / 2, 640, "Código, dados e página interativa: link na descrição", tam=22, ha="center", cor=NEVOA, alpha=0)
    t4 = texto(ax, W / 2, 980, "DCA3702 · Algoritmos e Estruturas de Dados II · UFRN · 2026.2", tam=20, ha="center",
               cor=NEVOA, alpha=0)

    def q(t):
        lc.set_alpha(fase(t, 0, 1.0))
        a = ease_out(fase(t, 0.3, 1.3))
        t1.set_alpha(a)
        t1.set_y(470 + 24 * (1 - a))
        b.set_alpha(ease_out(fase(t, 0.9, 1.6)))
        t2.set_alpha(ease_out(fase(t, 1.2, 2.0)))
        t3.set_alpha(ease_out(fase(t, 1.5, 2.3)))
        t4.set_alpha(ease_out(fase(t, 1.8, 2.6)))

    v.rodar(7, q)


CENAS = {"m01": m01, "m02": m02, "m03": m03, "m04": m04, "m07": m07, "m08": m08, "m09": m09, "m10": m10,
         "m11": m11, "m12": m12}

if __name__ == "__main__":
    alvo = [a for a in sys.argv[1:] if not a.startswith("--")] or list(CENAS)
    for nome in alvo:
        CENAS[nome]()
