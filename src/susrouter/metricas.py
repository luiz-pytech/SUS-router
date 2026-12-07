"""Métricas de deslocamento por município e cenários de polos desligados.

Notação: ``t(r, d)`` é o tempo de estrada da sede de ``r`` até a sede de ``d`` (``t(r, r) = 0``)
e ``n(r, d)`` o número de internações de urgência de residentes de ``r`` realizadas em ``d``.

- **Tempo histórico médio** de ``r``: média de ``t(r, d)`` ponderada por ``n(r, d)``.
- **Tempo até o mais próximo** de ``r``: ``min t(r, p)`` sobre os polos elegíveis ativos
  (zero se o próprio ``r`` é polo).
- **Excesso** de ``r``: tempo histórico médio menos tempo até o mais próximo. Pode ser negativo
  quando parte dos pacientes é internada em municípios abaixo do limiar de elegibilidade.
- **Pacientes-hora em excesso** de ``r``: ``Σ_d n(r, d) · (t(r, d) − t_mais_próximo(r)) / 3600``.
- **Cenário com polos desligados**: quem era internado num polo desligado passa a ir ao polo
  ativo mais próximo da sua residência; quem ia a outro lugar não muda. O custo do cenário é o
  total de pacientes-hora de estrada, comparado com o histórico.

As mesmas contas são refeitas no navegador (``docs/js/app.js``) a partir dos JSON exportados.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping, Sequence

import pandas as pd

from susrouter.algoritmos import Grafo, dijkstra, dijkstra_multiorigem


def matriz_tempos_sedes(grafo: Grafo, nos_sedes: Sequence[int]) -> list[list[float]]:
    """Tempo (s) de cada sede a cada sede pela malha: um Dijkstra por sede de origem."""
    matriz = []
    for s in nos_sedes:
        dist = dijkstra(grafo, s).dist
        matriz.append([dist[t] for t in nos_sedes])
    return matriz


def tempo_ate_mais_proximo(
    grafo_reverso: Grafo,
    nos_sedes: Sequence[int],
    nos_polos: Iterable[int],
) -> tuple[list[float], list[int]]:
    """Tempo (s) de cada sede até o polo mais próximo e o nó desse polo.

    Uma única execução do Dijkstra de múltiplas origens no grafo **reverso**, partindo dos polos.
    """
    res = dijkstra_multiorigem(grafo_reverso, nos_polos)
    assert res.origem is not None
    return [res.dist[s] for s in nos_sedes], [res.origem[s] for s in nos_sedes]


def tabela_por_municipio(
    cods: Sequence[str],
    tempos: Sequence[Sequence[float]],
    fluxos: pd.DataFrame,
    polos_ativos: Iterable[str],
) -> pd.DataFrame:
    """Métricas por município de residência, usando a matriz de tempos entre sedes.

    Args:
        cods: código de cada linha/coluna da matriz ``tempos``.
        tempos: ``tempos[i][j]`` = segundos da sede ``cods[i]`` à sede ``cods[j]``.
        fluxos: saída de :func:`susrouter.dados_sus.fluxos_urgencia`.
        polos_ativos: códigos dos polos elegíveis e ligados.
    """
    idx = {c: i for i, c in enumerate(cods)}
    polos = [idx[p] for p in polos_ativos]
    if not polos:
        raise ValueError("nenhum polo ativo")

    linhas = []
    for r, grupo in fluxos.groupby("residencia"):
        i = idx[r]
        j_prox = min(polos, key=lambda j: tempos[i][j])
        t_prox = tempos[i][j_prox]
        n_total = int(grupo["internacoes"].sum())
        soma_t = sum(
            n * tempos[i][idx[d]]
            for d, n in zip(grupo["internacao"], grupo["internacoes"], strict=True)
        )
        linhas.append(
            {
                "cod6": r,
                "internacoes": n_total,
                "destino_principal": grupo.iloc[0]["internacao"],
                "polo_mais_proximo": cods[j_prox],
                "horas_historico_medio": soma_t / n_total / 3600,
                "horas_ate_mais_proximo": t_prox / 3600,
                "pacientes_hora_excesso": (soma_t - n_total * t_prox) / 3600,
            }
        )
    tab = pd.DataFrame(linhas)
    tab["horas_excesso"] = tab["horas_historico_medio"] - tab["horas_ate_mais_proximo"]
    return tab


def custo_cenario(
    cods: Sequence[str],
    tempos: Sequence[Sequence[float]],
    fluxos: pd.DataFrame,
    polos: Iterable[str],
    desligados: Iterable[str],
) -> float:
    """Total de pacientes-hora de estrada no ano com ``desligados`` fora de operação.

    Internações num polo desligado são redirecionadas ao polo ativo mais próximo da residência.
    Com ``desligados`` vazio, é o custo histórico.
    """
    idx = {c: i for i, c in enumerate(cods)}
    fora = set(desligados)
    ativos = [idx[p] for p in polos if p not in fora]
    if not ativos:
        return math.inf
    total = 0.0
    for r, d, n in fluxos[["residencia", "internacao", "internacoes"]].itertuples(index=False):
        i = idx[r]
        if d in fora:
            total += n * min(tempos[i][j] for j in ativos)
        else:
            total += n * tempos[i][idx[d]]
    return total / 3600


def impacto_por_polo(
    cods: Sequence[str],
    tempos: Sequence[Sequence[float]],
    fluxos: pd.DataFrame,
    polos: Sequence[str],
    nomes: Mapping[str, str] | None = None,
) -> pd.DataFrame:
    """Aumento de pacientes-hora ao desligar cada polo isoladamente, do maior para o menor."""
    base = custo_cenario(cods, tempos, fluxos, polos, [])
    linhas = [
        {
            "cod6": p,
            "nome": (nomes or {}).get(p, p),
            "pacientes_hora_a_mais": custo_cenario(cods, tempos, fluxos, polos, [p]) - base,
        }
        for p in polos
    ]
    return pd.DataFrame(linhas).sort_values(
        "pacientes_hora_a_mais", ascending=False, ignore_index=True
    )
