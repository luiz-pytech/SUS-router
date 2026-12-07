"""Configuração central: caminhos, filtro de vias do OSM, velocidades padrão e parâmetros.

Todo valor "mágico" do projeto mora aqui, para ser citado no README e alterado num lugar só.
"""

from __future__ import annotations

from pathlib import Path

# --- caminhos -------------------------------------------------------------------------------
RAIZ = Path(__file__).resolve().parents[2]
DADOS = RAIZ / "data"
DADOS_BRUTOS = DADOS / "raw"
DADOS_EXTERNOS = DADOS / "external" / "rn-flow-sus"
DADOS_PROCESSADOS = DADOS / "processed"
PAGINA = RAIZ / "docs"
PAGINA_DADOS = PAGINA / "data"

ARQ_MALHA_BRUTA = DADOS_BRUTOS / "malha_rn.graphml"
ARQ_MALHA_COMPLEMENTO = DADOS_BRUTOS / "malha_rn_complemento.graphml"

# --- malha viária ---------------------------------------------------------------------------
# Retângulo que contém o RN com folga (oeste, sul, leste, norte), em graus. A folga inclui
# trechos de rodovias que passam pela PB e pelo CE e encurtam rotas entre municípios do RN.
BBOX_RN = (-38.70, -7.10, -34.85, -4.75)

# Tipos de via mantidos. Ruas locais ficam de fora: o grafo do estado inteiro ficaria grande
# demais para o navegador, e a distância entre municípios é dominada pelas rodovias.
TIPOS_DE_VIA = (
    "motorway",
    "motorway_link",
    "trunk",
    "trunk_link",
    "primary",
    "primary_link",
    "secondary",
    "secondary_link",
    "tertiary",
    "tertiary_link",
)
FILTRO_OSM = f'["highway"~"{"|".join(TIPOS_DE_VIA)}"]'

# Velocidade (km/h) usada quando a via não tem `maxspeed` no OSM. Valores conservadores para
# rodovias do interior do Nordeste; a validação contra o OSRM mede o efeito desta escolha.
VELOCIDADES_PADRAO_KMH: dict[str, float] = {
    "motorway": 100,
    "trunk": 80,
    "primary": 80,
    "secondary": 60,
    "tertiary": 50,
    "motorway_link": 50,
    "trunk_link": 40,
    "primary_link": 40,
    "secondary_link": 40,
    "tertiary_link": 30,
}
VELOCIDADE_FALLBACK_KMH = 50.0

# Vias locais usadas só no entorno das sedes que ficaram longe da malha principal (complemento).
TIPOS_DE_VIA_LOCAL = ("unclassified", "road", "residential", "living_street")
FILTRO_OSM_LOCAL = f'["highway"~"^({"|".join(TIPOS_DE_VIA_LOCAL)})$"]'
VELOCIDADES_PADRAO_KMH_LOCAL: dict[str, float] = {
    "unclassified": 40,
    "road": 30,
    "residential": 30,
    "living_street": 20,
}
# Raio extra (m) além da distância de ligação ao baixar o complemento de uma sede.
FOLGA_COMPLEMENTO_M = 3_000.0

# Sede a mais de esta distância do nó mais próximo é sinal de buraco na malha filtrada.
DIST_MAX_LIGACAO_M = 2_000.0

# Trecho de acesso da sede até o nó mais próximo: não há via mapeada no grafo, então o tempo é
# estimado como distância em linha reta × sinuosidade ÷ velocidade. Sem este trecho, sedes longe
# da malha "teletransportam" até ela e os tempos ficam subestimados.
SINUOSIDADE_ACESSO = 1.3
VELOCIDADE_ACESSO_KMH = 30.0

# --- dados do SUS ---------------------------------------------------------------------------
CAMADA_URGENCIA = "urgencia"
IDENT_CONTINUACAO = "5"  # AIH de continuação: não é uma internação nova
PREFIXO_UF_RN = "24"

# Limiar padrão de elegibilidade: internações de urgência realizadas no município em 2024.
# 365 ≈ uma por dia. A página deixa o visitante mudar este valor.
LIMIAR_ELEGIBILIDADE_PADRAO = 365

# --- reprodutibilidade ----------------------------------------------------------------------
SEMENTE = 2026
N_PARES_VALIDACAO = 200
