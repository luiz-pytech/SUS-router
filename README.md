# SUS-Router: distância real até a internação de urgência no RN

Projeto final da Unidade 3 de **Algoritmos e Estruturas de Dados II** (DCA3702, UFRN), prof. Ivanovitch Silva, 2026.2.

> **Status (09/12/2026, entrega):** pipeline rodado na malha real do OpenStreetMap (25,7 mil nós e 60,6 mil arestas, com as vias locais em volta das sedes). Dijkstra e A\* conferem com o NetworkX em 200 de 200 pares, e os tempos entre sedes têm correlação de 0,988 com o OSRM.

## Integrantes

- **LUIZ FELIPE DE SOUZA SILVA** 

## Links

- Página interativa (GitHub Pages): https://luiz-pytech.github.io/SUS-router/
- Vídeo (até 15 min): https://youtu.be/KbONBIthWNo
- Projeto da Unidade 1, de onde vêm os dados de internação: [luiz-pytech/rn-flow-SUS](https://github.com/luiz-pytech/rn-flow-SUS)

## Problema

Na Unidade 1 vimos **para onde** os pacientes do SUS no RN vão quando precisam de internação de urgência: 83 dos 167 municípios não internaram nenhuma urgência no próprio município em 2024, e quase tudo converge para cinco polos (Natal, Mossoró, Pau dos Ferros, Caicó e Santa Cruz).

A Unidade 1 mediu esses fluxos como uma rede de "quem manda paciente para quem", sem a estrada. A pergunta desta unidade é sobre a estrada:

> **Quanto tempo de estrada o paciente de cada município percorre até a internação de urgência, comparado com o polo mais próximo que poderia atendê-lo? E quanto esse tempo piora se um polo deixar de atender?**

O resultado principal é o **excesso de deslocamento**: a diferença entre o tempo até o destino histórico (para onde os moradores de fato foram internados em 2024) e o tempo até o polo elegível mais próximo pela malha viária, ponderada pelo número de internações (pacientes-hora por ano).

**Aviso.** O SUS-Router não é ferramenta de decisão clínica. Ele não sabe quantos leitos estão livres nem como a regulação estadual decide o destino de cada paciente. Um excesso alto é um **achado a investigar** (pode ser regulação, falta de leito ou de especialidade), e não um erro do sistema de saúde.

## Modelagem como grafo

| elemento | escolha |
|---|---|
| Grafo | malha viária do RN (OpenStreetMap, via OSMnx), filtrada para rodovias e vias principais |
| Nó | interseção da malha |
| Aresta | trecho de via, dirigida (respeita mão única) |
| Peso | tempo de viagem = comprimento ÷ velocidade da via |
| Origem | sede de cada município, como nó próprio ligado ao nó mais próximo da malha por um trecho de acesso (distância × 1,3 ÷ 30 km/h) |
| Destino elegível | município onde foram realizadas pelo menos N internações de urgência em 2024, de qualquer residência (elegibilidade **observada**, não capacidade) |


## Algoritmos da unidade

| algoritmo | papel no projeto |
|---|---|
| **Dijkstra** | rota de um município até o destino histórico e até o polo mais próximo |
| **Dijkstra de múltiplas origens** (superfonte) | em uma única execução, o polo mais próximo e o tempo de cada um dos 167 municípios; é o que permite recalcular tudo quando o visitante desliga um polo |
| **A\*** | mesma rota com heurística "distância em linha reta ÷ velocidade máxima"; comparação de nós visitados com o Dijkstra e experimento de admissibilidade |

Os três algoritmos são implementados (Python e JavaScript) e validados contra o NetworkX.

Kruskal não entra porque o problema é de caminho mínimo: uma árvore geradora mínima conecta todos os nós com o menor custo total, mas não diz quanto tempo um paciente leva até o polo.

## Como executar

Python 3.12 e Node.js 18 ou mais novo (só para os testes do JavaScript). Na raiz do repositório:

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
pip install -e .
```

**Pipeline** (em ordem):

```bash
python scripts/01_baixar_malha.py   # baixa a malha do OSM (internet; alguns minutos na 1ª vez)
python scripts/02_processar.py      # grafo, sedes, métricas e JSON da página em docs/data/
python scripts/03_validar.py        # NetworkX, OSRM e experimento do A*; grava data/processed/validacao.json
```

Sem a malha real, `python scripts/02_processar.py --sintetica` gera um grafo **falso** entre as sedes, só para desenvolver a página (ela mostra um aviso).

**Testes:**

```bash
python -m pytest                       # algoritmos e métricas em Python, contra o NetworkX
node --test "docs/tests/*.test.js"     # algoritmos e modelo em JS, contra as respostas do Python
ruff check . && ruff format --check .  # estilo
```

## Estrutura do repositório

```
README.md               este arquivo
src/susrouter/          pacote Python: malha, dados, algoritmos, métricas, exportação
scripts/                pontos de entrada do pipeline (rodar em ordem)
tests/                  testes do pacote Python (pytest)
data/raw/               downloads brutos (fora do git)
data/processed/         dados derivados versionados (pequenos)
data/external/          dados herdados do rn-flow-SUS (com o commit de origem)
docs/                   página do GitHub Pages (HTML, CSS e JS puros, sem build)
docs/data/              JSON exportados pelo pipeline e lidos pela página
docs/js/                heap, algoritmos e modelo (testáveis) + app.js (interface)
docs/tests/             testes do JS (node --test)
docs/vendor/            Leaflet 1.9.4 (licença BSD-2), servido localmente para a demo não depender de CDN
```

## Resultados

**Excesso de deslocamento** (limiar de 365 urgências/ano, 21 polos, 134.160 internações de urgência em 2024):

- Somando os 167 municípios, o excesso é de **42.952 pacientes-hora de estrada por ano** em relação ao polo elegível mais próximo.
- Os maiores totais são de Caicó (1.702 pacientes-hora), Assú (1.685), Touros (1.359), Currais Novos (1.352) e João Câmara (1.283).
- Assú é polo pelo próprio critério, mas cerca de 70% das suas urgências foram internadas em Mossoró; o tempo médio de estrada até a internação dos seus moradores é de 52 minutos.
- Exemplo usado na demonstração: de Umarizal, o destino histórico fica a 68 minutos e o polo mais próximo a 48, cerca de 21 minutos a mais por internação.

**Validação** (`scripts/03_validar.py`, `data/processed/validacao.json`):

| verificação | resultado |
|---|---|
| Dijkstra e A\* próprios × NetworkX, 200 pares aleatórios | 200 iguais, 0 divergências |
| Tempos sede → sede × OSRM (27.722 pares) | Pearson 0,988; razão mediana 0,90; erro médio −0,28 h |
| Sedes a mais de 2 km da malha | 2 de 167 (Galinhos, 4,8 km; São Bento do Norte, 2,2 km) |

Os tempos ficam cerca de 10% abaixo dos do OSRM porque o OSRM penaliza conversões, semáforos e travessias urbanas, e este modelo não. A diferença é reportada, e as velocidades não foram ajustadas para "bater".

**A\* e admissibilidade** (média de 200 pares):

| heurística (distância em linha reta ÷ v) | admissível | nós visitados | rotas subótimas | excesso médio |
|---|---|---|---|---|
| Dijkstra (sem heurística) | — | 12.404 | 0 | 0% |
| A\*, v = 110 km/h (velocidade máxima do grafo) | sim | 7.688 | 0 | 0% |
| A\*, v = 80 km/h | não | 5.361 | 0 | 0% |
| A\*, v = 60 km/h | não | 2.296 | 41 | 0,4% |
| A\*, v = 40 km/h | não | 727 | 162 | 6,0% |

Com 80 km/h a heurística já não é admissível em teoria, mas nenhuma das 200 rotas piorou: vias acima de 80 km/h são raras na malha. Abaixo disso, o A\* troca qualidade por velocidade.

**Se um polo parar** (limiar de 365 urgências/ano, 21 polos): desligar Mossoró acrescenta cerca de 3.770 pacientes-hora de estrada por ano, e desligar Caicó acrescenta cerca de 2.180.

## Limitações

- A origem é a sede do município; moradores da zona rural percorrem mais do que o calculado.
- O trecho entre a sede e a malha é estimado (distância em linha reta × 1,3 ÷ 30 km/h), e não roteado. Na média, ele tem 0,5 km. Só Galinhos (4,8 km; a sede fica numa península) e São Bento do Norte (2,2 km) passam de 2 km.
- O modelo não tem penalidade de conversão, semáforo nem trânsito; por isso fica ~10% mais rápido que o OSRM.
- O destino é o município que interna, localizado na sede, e não o hospital.
- Elegibilidade observada não é capacidade: um município que interna partos conta como elegível para toda urgência. O limiar N é ajustável na página justamente para expor essa sensibilidade.
- Velocidades do OSM são aproximadas por tipo de via; a validação contra o OSRM mede esse erro.

## Declaração de uso de IA

Fiz o trabalho sozinho, com auxílio de IA generativa, principalmente o Claude (Anthropic, via Claude Code), como digo na abertura do vídeo. O uso foi em três frentes: planejamento, partes do código e edição do vídeo.

| etapa | ferramenta | uso | revisão |
|---|---|---|---|
| Ideação e planejamento | Claude (Anthropic), via Claude Code | geração e crítica de ideias, plano de escopo, estrutura do repositório e destes documentos | revisei a partir dos resultados obtidos no trabalho anterior, além de como o algoritmo se comportava no github pages |
| Código | Claude (Anthropic), via Claude Code | escrita de partes do pacote `src/susrouter`, dos scripts de processamento, da página em `docs/` e dos testes | rodei o pipeline com a malha real no meu computador, conferi a validação contra o NetworkX e o OSRM, testei a página publicada e corrigi o que encontrei |
| Documentação | Claude (Anthropic), via Claude Code | redação e revisão deste README | revisei o texto e ajustei as conclusões |
| Vídeo | Claude (Anthropic), via Claude Code | roteiro, animações (`motions/`), transcrição automática para localizar os cortes e edição final | gravei todas as falas e a demonstração, assisti à edição e pedi as correções de corte e de posição da câmera |

As decisões de modelagem (o que é nó, aresta e peso, o limiar de elegibilidade e o recorte do problema) e todos os números apresentados foram conferidos por mim nos resultados gerados pelos scripts.
