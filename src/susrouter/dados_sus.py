"""Dados herdados do rn-flow-SUS: municípios, fluxos de urgência de 2024 e elegibilidade.

Unidade de análise: o **município** (código IBGE de 6 dígitos, ``cod6``), localizado na sede.

- *Fluxo* ``(r, d)``: internações de urgência de residentes de ``r`` realizadas em ``d``
  (inclui ``r == d``, internação no próprio município).
- *Elegibilidade observada*: ``d`` é elegível com limiar ``N`` se realizou pelo menos ``N``
  internações de urgência em 2024 (de qualquer residência). É um indicador de que o município
  **interna urgência**, não de capacidade ou de especialidade.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from susrouter import config


def carregar_municipios(pasta: Path = config.DADOS_EXTERNOS) -> pd.DataFrame:
    """Tabela dos 167 municípios: ``cod6``, ``nome``, ``lat``, ``lon``, ordenada por ``cod6``."""
    nomes = pd.read_csv(pasta / "municipios_rn.csv", dtype={"cod6": str})
    coords = pd.read_csv(pasta / "coordenadas_rn.csv", dtype={"cod6": str})
    mun = nomes.merge(coords, on="cod6", how="inner", validate="one_to_one")
    mun = mun.rename(columns={"latitude": "lat", "longitude": "lon"})
    if len(mun) != len(nomes):
        raise ValueError("há municípios sem coordenadas")
    return mun.sort_values("cod6", ignore_index=True)


def carregar_internacoes_urgencia(pasta: Path = config.DADOS_EXTERNOS) -> pd.DataFrame:
    """AIHs de urgência de residentes do RN em 2024, sem AIHs de continuação.

    Aplica a mesma limpeza da Unidade 1 (214.034 internações no total, 134.160 de urgência).
    """
    rd = pd.read_parquet(
        pasta / "rd_rn_2024.parquet", columns=["MUNIC_RES", "MUNIC_MOV", "IDENT", "CAMADA"]
    )
    filtro = (
        (rd["IDENT"] != config.IDENT_CONTINUACAO)
        & rd["MUNIC_RES"].str.startswith(config.PREFIXO_UF_RN)
        & (rd["CAMADA"] == config.CAMADA_URGENCIA)
    )
    return rd.loc[filtro, ["MUNIC_RES", "MUNIC_MOV"]].rename(
        columns={"MUNIC_RES": "residencia", "MUNIC_MOV": "internacao"}
    )


def fluxos_urgencia(internacoes: pd.DataFrame) -> pd.DataFrame:
    """Fluxos ``residencia`` → ``internacao`` com a contagem em ``internacoes``."""
    return (
        internacoes.groupby(["residencia", "internacao"])
        .size()
        .rename("internacoes")
        .reset_index()
        .sort_values(["residencia", "internacoes"], ascending=[True, False], ignore_index=True)
    )


def internacoes_realizadas(fluxos: pd.DataFrame) -> pd.Series:
    """Internações de urgência realizadas em cada município (de qualquer residência)."""
    return fluxos.groupby("internacao")["internacoes"].sum().rename("realizadas")


def municipios_elegiveis(fluxos: pd.DataFrame, limiar: int) -> list[str]:
    """Códigos dos municípios com pelo menos ``limiar`` internações de urgência realizadas."""
    if limiar < 1:
        raise ValueError("o limiar precisa ser pelo menos 1")
    realizadas = internacoes_realizadas(fluxos)
    return sorted(realizadas.index[realizadas >= limiar])
