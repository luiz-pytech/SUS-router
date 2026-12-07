"""Testes das métricas num caso pequeno calculado à mão."""

from __future__ import annotations

import pandas as pd
import pytest

from susrouter import dados_sus, metricas
from susrouter.algoritmos import Grafo

# Três municípios: A (polo pequeno), B (polo grande), C (sem hospital).
# Tempos em segundos: A-B 2 h, A-C 1 h, B-C 1,5 h (simétricos).
CODS = ["A", "B", "C"]
H = 3600
TEMPOS = [
    [0, 2 * H, 1 * H],
    [2 * H, 0, 1.5 * H],
    [1 * H, 1.5 * H, 0],
]
FLUXOS = pd.DataFrame(
    [
        ("A", "A", 10),
        ("A", "B", 10),
        ("B", "B", 100),
        ("C", "B", 30),  # C vai para B (1,5 h) mesmo com A mais perto (1 h)
        ("C", "A", 10),
    ],
    columns=["residencia", "internacao", "internacoes"],
)


def test_elegibilidade_por_realizadas() -> None:
    # realizadas: A = 20, B = 140
    assert dados_sus.municipios_elegiveis(FLUXOS, 20) == ["A", "B"]
    assert dados_sus.municipios_elegiveis(FLUXOS, 21) == ["B"]
    with pytest.raises(ValueError):
        dados_sus.municipios_elegiveis(FLUXOS, 0)


def test_tabela_por_municipio() -> None:
    tab = metricas.tabela_por_municipio(CODS, TEMPOS, FLUXOS, ["A", "B"]).set_index("cod6")
    c = tab.loc["C"]
    assert c["polo_mais_proximo"] == "A"
    assert c["horas_ate_mais_proximo"] == pytest.approx(1.0)
    assert c["horas_historico_medio"] == pytest.approx((30 * 1.5 + 10 * 1) / 40)
    assert c["pacientes_hora_excesso"] == pytest.approx(30 * 0.5)
    a = tab.loc["A"]  # A é polo: tempo até o mais próximo é zero
    assert a["horas_ate_mais_proximo"] == 0
    assert a["pacientes_hora_excesso"] == pytest.approx(10 * 2)


def test_custo_cenario_desligando_polo() -> None:
    base = metricas.custo_cenario(CODS, TEMPOS, FLUXOS, ["A", "B"], [])
    assert base == pytest.approx(10 * 2 + 30 * 1.5 + 10 * 1)
    # Sem B: os 100 de B vão para A (2 h), os 10 de A ficam em A, os 30 de C vão para A (1 h)
    sem_b = metricas.custo_cenario(CODS, TEMPOS, FLUXOS, ["A", "B"], ["B"])
    assert sem_b == pytest.approx(10 * 0 + 100 * 2 + 30 * 1 + 10 * 1)
    imp = metricas.impacto_por_polo(CODS, TEMPOS, FLUXOS, ["A", "B"])
    assert list(imp["cod6"]) == ["B", "A"]


def test_tempo_ate_mais_proximo_usa_grafo_reverso() -> None:
    # Mão única: 0 -> 1 custa 1, 1 -> 0 custa 5. Polo no nó 1.
    g = Grafo.de_arestas([0, 0], [0, 0], [(0, 1, 1.0), (1, 0, 5.0)])
    tempos, polo = metricas.tempo_ate_mais_proximo(g.reverso(), [0, 1], [1])
    assert tempos == [1.0, 0.0]  # de 0 ATÉ o polo é 1, não 5
    assert polo == [1, 1]


def test_codificar_polilinha_exemplo_do_google() -> None:
    from susrouter.exportar import codificar_polilinha

    pts = [(38.5, -120.2), (40.7, -120.95), (43.252, -126.453)]
    assert codificar_polilinha(pts) == "_p~iF~ps|U_ulLnnqC_mqNvxq`@"
