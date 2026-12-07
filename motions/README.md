# Motions do vídeo

Animações curtas (1920×1080, 30 fps, MP4 H.264) para os trechos do vídeo que a gravação de tela
não explica bem. Todas usam os dados reais de `docs/data/` e `data/processed/` e a paleta do
projeto (Azul Casco #0E1A2B, Branco Vela #E9F1F5, Amarelo Boia #FFC83D só para destaque).
O canto inferior direito (480×300 px) fica livre para a janela da câmera.

| arquivo | bloco do roteiro | duração |
|---|---|---|
| M01_abertura.mp4 | 1. Abertura | 7 s |
| M02_problema_fluxos.mp4 | 2. O problema | 20 s |
| M03_dados_polos.mp4 | 3. Os dados e o que é polo | 18 s |
| M04_malha_grafo.mp4 | 4. A malha vira grafo | 18 s |
| M05a_dijkstra.mp4 | 5. Dijkstra e o heap | 16 s |
| M05b_dijkstra_vs_astar.mp4 | 6. A* | 16,7 s |
| M06_heuristica_admissivel.mp4 | 6. A* e a heurística | 16,7 s |
| M07_astar_velocidade_garantia.mp4 | 6. A* e a heurística | 14 s |
| M08_multiorigem_falha_polo.mp4 | 7. Múltiplas origens | 25 s |
| M09_resultados.mp4 | 9. Resultados | 16 s |
| M10_validacao.mp4 | 10. Validação | 16 s |
| M11_kruskal_opcional.mp4 | opcional: Kruskal | 17 s |
| M12_encerramento.mp4 | 11. Fechamento | 7 s |

Cada motion termina num quadro parado: congele o último quadro no editor se a fala for mais longa.

## Como gerar de novo

Precisa de Python com `numpy` e `matplotlib`, do `ffmpeg` no PATH e da fonte Inter instalada.

```bash
python motions/m05_buscas.py            # M05a, M05b e M06
python motions/m_cenas.py               # os demais
python motions/m_cenas.py m08 --rapido  # só um, em 960x540, para conferir
PREVIA=3,12 python motions/m_cenas.py m08   # só dois quadros em PNG
```

Os vídeos vão para `motions/saida/`. Se os dados mudarem (outra malha, outro limiar), basta
rodar de novo: nenhum número está escrito à mão, exceto as legendas finais de M05b e M06
(rota de 3 h 42 min, 54% menos nós; +18% e 54 min), que valem para a malha de 05/12/2026.

Os algoritmos em `comum.py` (função `busca`) servem só para a visualização: registram a ordem
de expansão dos nós. Os algoritmos do projeto são os de `src/susrouter/` e `docs/js/`.
