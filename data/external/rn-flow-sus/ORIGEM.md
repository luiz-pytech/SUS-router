# Dados herdados do rn-flow-SUS (Unidade 1)

Copiados de [luiz-pytech/rn-flow-SUS](https://github.com/luiz-pytech/rn-flow-SUS), pasta `data/processed/`,
commit `783a7fb9581d3e5e92df0930520382f9b033c5f0` (14/10/2026). Não edite estes arquivos à mão: para
atualizar, rode o pipeline da Unidade 1 e copie de novo, anotando o commit aqui.

| arquivo | conteúdo | uso no SUS-Router |
|---|---|---|
| `rd_rn_2024.parquet` | 216.884 AIHs do RN em 2024 (residência, internação, CNES, CID, caráter, camada) | fluxos de urgência e elegibilidade |
| `municipios_rn.csv` | código IBGE de 6 dígitos e nome dos 167 municípios | nomes |
| `coordenadas_rn.csv` | latitude e longitude das sedes | ligação à malha |
| `distancias_rn.csv` | matriz OSRM 167×167 (km em reta, km de estrada, horas) | gabarito de validação |
| `nos_rn_2024_urgencia.csv` | métricas de rede da Unidade 1 por município | conferência (destino principal) |

Fontes originais: SIH/SUS (DATASUS), IBGE, kelvins/municipios-brasileiros e OSRM; detalhes no README do rn-flow-SUS.
