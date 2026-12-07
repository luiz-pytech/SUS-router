"""M05a, M05b e M06: Dijkstra sozinho, Dijkstra contra A*, A* admissível contra inadmissível.

Rotas reais na malha do RN (docs/data/grafo.json). Os nós aparecem na ordem exata em que o
algoritmo os expande; os mais recentes brilham (a fronteira da busca).

python motions/m05_buscas.py [m05a|m05b|m06] [--rapido]
"""
import sys

import numpy as np

from comum import (
    BOIA, CASCO, CASCO_3, NEVOA, VELA, VELA_2, W, ESCALA, Grafo, Projecao, Video, busca, cabecalho,
    caminho, ease, fase, fmt, malha, mix, municipios, polilinhas, pontos_caminho, proj_rn,
    recorte_linha, rodape, texto, RN,
)

G = Grafo()
LINHAS, IDS = polilinhas(G)
LDIR = {uv: a for uv, a in zip(IDS, LINHAS)}
MUN = {m["nome"]: m for m in municipios()}

C_NOVO = np.array([233, 241, 245]) / 255  # Vela
C_VELHO = np.array(mix(CASCO, "#8FA3BA", 0.68))


def hm(seg):
    h, m = divmod(int(round(seg / 60)), 60)
    return f"{h} h {m:02d} min" if h else f"{m} min"


def cores_por_idade(n_vis, idade_max):
    idade = np.arange(n_vis)[::-1]  # o último expandido tem idade 0
    a = np.clip(idade / idade_max, 0, 1)[:, None]
    rgb = C_NOVO * (1 - a) + C_VELHO * a
    alpha = np.full((n_vis, 1), 1.0)
    return np.hstack([rgb, alpha])


class Painel:
    """Um mapa do RN com uma busca animada."""

    def __init__(self, ax, caixa, ordem, dist, ant, s, t, titulo, subtitulo, cor_rota=BOIA, tracejado=False):
        self.ax = ax
        self.proj = Projecao(*RN, caixa)
        self.ordem, self.dist, self.s, self.t = ordem, dist, s, t
        self.cam = caminho(ant, t)
        self.rota = self.proj.xy(pontos_caminho(G, LDIR, self.cam))
        self.malha = malha(ax, self.proj, LINHAS, cor=CASCO_3, lw=0.6)
        passo = np.full(G.n, np.inf)
        passo[ordem] = np.arange(len(ordem))
        self.passo_aresta = np.array([max(passo[u], passo[v]) for u, v in IDS])
        self.lw_base = np.full(len(IDS), 0.6 * ESCALA)
        self.cor_base = np.tile(np.array(mix(CASCO, CASCO_3, 0.85) + (1.0,)), (len(IDS), 1))
        (self.l_glow,) = ax.plot([], [], color=cor_rota, lw=9 * ESCALA, alpha=0.25, zorder=4, solid_capstyle="round")
        (self.l_rota,) = ax.plot([], [], color=cor_rota, lw=3.2 * ESCALA, zorder=5, solid_capstyle="round",
                                 linestyle=(0, (2, 1.4)) if tracejado else "-")
        sx, sy = self.proj(G.lon[s], G.lat[s])
        tx, ty = self.proj(G.lon[t], G.lat[t])
        ax.scatter([sx, tx], [sy, ty], s=(11 * 0.72 * ESCALA) ** 2, color=[VELA, BOIA], edgecolors=CASCO,
                   linewidths=2 * ESCALA, zorder=6)
        x0, y0, x1, y1 = caixa
        self.titulo = texto(ax, x0, y0 - 62, titulo, tam=30, peso="bold")
        self.sub = texto(ax, x0, y0 - 24, subtitulo, tam=19, cor=VELA_2)
        self.cont = texto(ax, x1, y0 - 62, "", tam=30, peso="bold", ha="right", cor=VELA)
        self.cont2 = texto(ax, x1, y0 - 24, "", tam=19, ha="right", cor=VELA_2)
        self.rotulos = [(sx, sy), (tx, ty)]

    def rotular(self, nome_s, nome_t, dx_s=(14, 6), dx_t=(14, 6)):
        (sx, sy), (tx, ty) = self.rotulos
        texto(self.ax, sx + dx_s[0], sy + dx_s[1], nome_s, tam=17, peso="bold", va="center", zorder=7)
        texto(self.ax, tx + dx_t[0], ty + dx_t[1], nome_t, tam=17, peso="bold", va="center", cor=BOIA, zorder=7)

    def atualizar(self, passos, a_rota, idade_max):
        k = int(min(passos, len(self.ordem)))
        acesa = self.passo_aresta < k
        cores = self.cor_base.copy()
        lw = self.lw_base.copy()
        if acesa.any():
            idade = (k - 1 - self.passo_aresta[acesa])
            a = np.clip(idade / idade_max, 0, 1)[:, None]
            cores[acesa, :3] = C_NOVO * (1 - a) + C_VELHO * a
            lw[acesa] = (1.0 + 1.2 * (1 - a[:, 0])) * ESCALA
        self.malha.set_color(cores)
        self.malha.set_linewidth(lw)
        self.cont.set_text(f"{fmt(k)} nós")
        if k > 0:
            self.cont2.set_text(f"tempo acumulado {hm(self.dist[self.ordem[k - 1]])}")
        seg = recorte_linha(self.rota, ease(a_rota)) if a_rota > 0 else np.empty((0, 2))
        self.l_rota.set_data(seg[:, 0], seg[:, 1]) if len(seg) else self.l_rota.set_data([], [])
        self.l_glow.set_data(*(seg.T if len(seg) else ([], [])))

    def terminou(self, passos):
        return passos >= len(self.ordem)


def m05a():
    s, t = MUN["Caicó"]["no"], MUN["Natal"]["no"]
    ordem, dist, ant, _ = busca(G, [s], t)
    v = Video("M05a_dijkstra")
    ax = v.ax
    cabecalho(ax, "5", "Dijkstra", "A busca cresce em círculo")
    p = Painel(ax, (80, 290, 1400, 990), ordem, dist, ant, s, t, "", "")
    p.titulo.set_text("")
    p.sub.set_text("")
    p.cont.set_position((1400, 230))
    p.cont2.set_position((1400, 268))
    p.rotular("Caicó", "Natal", dx_s=(-80, 22), dx_t=(16, -16))
    # pseudocódigo
    x0, y0 = 1470, 330
    linhas = [
        ("heap ← {(0, origem)}", VELA),
        ("enquanto heap não vazio:", VELA),
        ("   u ← remover_mínimo(heap)", BOIA),
        ("   se u é o destino: pare", VELA),
        ("   para cada vizinho v de u:", VELA),
        ("      se d[u] + w(u,v) < d[v]:", VELA),
        ("         d[v] ← d[u] + w(u,v)", VELA),
        ("         inserir(heap, (d[v], v))", VELA),
    ]
    cod = [texto(ax, x0, y0 + i * 38, s_, tam=17, cor=c, family="DejaVu Sans Mono") for i, (s_, c) in enumerate(linhas)]
    nota = [
        texto(ax, x0, y0 + 360, "heap binário próprio", tam=20, peso="bold"),
        texto(ax, x0, y0 + 394, "inserir e remover: O(log n)", tam=18, cor=VELA_2),
        texto(ax, x0, y0 + 426, "total: O((V + E) log V)", tam=18, cor=VELA_2),
    ]
    n = len(ordem)
    T_BUSCA0, T_BUSCA1, T_ROTA = 1.5, 11.0, 11.4

    def quadro(tt):
        for c in cod + nota:
            c.set_alpha(fase(tt, 0.6, 1.6))
        # velocidade crescente: a mancha cresce com área ~ passos, raio ~ sqrt
        f = fase(tt, T_BUSCA0, T_BUSCA1)
        passos = n * (f ** 1.6)
        p.atualizar(passos, fase(tt, T_ROTA, T_ROTA + 1.8), idade_max=max(400, n * 0.06))

    v.rodar(16, quadro)


def duelo(nome, cab, s_nome, t_nome, cfg_esq, cfg_dir, formula=None, legenda_final=None, rotulo_pos=None,
          comparar=False):
    s, t = MUN[s_nome]["no"], MUN[t_nome]["no"]
    res = [busca(G, [s], t, c["vel"]) for c in (cfg_esq, cfg_dir)]
    v = Video(nome)
    ax = v.ax
    cabecalho(ax, *cab)
    caixas = [(80, 330, 920, 860), (1000, 330, 1840, 860)]
    paineis = []
    for cx, (ordem, dist, ant, _), c in zip(caixas, res, (cfg_esq, cfg_dir)):
        p = Painel(ax, cx, ordem, dist, ant, s, t, c["titulo"], c["sub"], cor_rota=c.get("cor", BOIA),
                   tracejado=c.get("tracejado", False))
        p.rotular(s_nome, t_nome, *(rotulo_pos or ((14, 6), (14, 6))))
        paineis.append(p)
    if formula:
        texto(ax, W - 80, 152, formula, tam=26, ha="right", cor=VELA_2)
    comp = None
    if comparar:
        r = paineis[1].proj.xy(pontos_caminho(G, LDIR, paineis[0].cam))
        (comp,) = ax.plot(r[:, 0], r[:, 1], color=BOIA, lw=2.4 * ESCALA, alpha=0, zorder=4.5)
        comp_txt = texto(ax, 1000, 900, "amarelo: rota ótima  ·  branco: rota do A* com 40 km/h", tam=19,
                         cor=VELA_2, alpha=0)
    final = texto(ax, 80, 960, legenda_final or "", tam=26, peso="bold", cor=BOIA, alpha=0)
    n_max = max(len(r[0]) for r in res)
    taxa = n_max / 9.0  # nós por segundo: o mais lento termina em 9 s de busca
    T0 = 1.4
    fim_rota = {}

    def quadro(tt):
        passos = max(0.0, tt - T0) * taxa
        for i, p in enumerate(paineis):
            if p.terminou(passos) and i not in fim_rota:
                fim_rota[i] = tt
            a_rota = fase(tt, fim_rota[i] + 0.2, fim_rota[i] + 1.6) if i in fim_rota else 0
            p.atualizar(passos, a_rota, idade_max=max(250, n_max * 0.05))
            if i in fim_rota:
                p.cont2.set_text(f"rota: {hm(p.dist[p.t])}")
                p.cont2.set_color(BOIA if p.l_rota.get_color() == BOIA else VELA)
        fim = T0 + 9.0 + 1.8
        final.set_alpha(fase(tt, fim, fim + 0.8))
        if comp is not None:
            comp.set_alpha(0.85 * fase(tt, fim + 0.4, fim + 1.2))
            comp_txt.set_alpha(fase(tt, fim + 0.4, fim + 1.2))

    v.rodar(T0 + 9.0 + 1.8 + 4.5, quadro)


def m05b():
    duelo(
        "M05b_dijkstra_vs_astar",
        ("6", "Dijkstra contra A*", "Mesma rota, metade do trabalho"),
        "Caicó", "Natal",
        {"vel": None, "titulo": "Dijkstra", "sub": "ordena por d(n)"},
        {"vel": 110.0, "titulo": "A*", "sub": "ordena por d(n) + h(n)"},
        formula="h(n) = distância em linha reta até Natal ÷ 110 km/h",
        legenda_final="Mesma rota de 3 h 42 min. O A* expandiu 54% menos nós.",
        rotulo_pos=((-78, 22), (16, -16)),
    )


def m06():
    duelo(
        "M06_heuristica_admissivel",
        ("6", "Heurística", "Admissível contra inadmissível"),
        "Pau dos Ferros", "Natal",
        {"vel": 110.0, "titulo": "h com 110 km/h", "sub": "admissível: nunca superestima"},
        {"vel": 40.0, "titulo": "h com 40 km/h", "sub": "inadmissível: superestima", "cor": VELA,
         "tracejado": True},
        formula="admissível ⇔ h(n) ≤ custo real até o destino",
        legenda_final="Com 40 km/h: 95% menos nós, mas a rota sai 54 min mais longa (+18%).",
        rotulo_pos=((-150, 28), (16, -16)),
        comparar=True,
    )


if __name__ == "__main__":
    alvo = [a for a in sys.argv[1:] if not a.startswith("--")]
    for nome, f in (("m05a", m05a), ("m05b", m05b), ("m06", m06)):
        if not alvo or nome in alvo:
            f()
