// Geometria das rotas para desenho: decodifica as polilinhas de docs/data/geometria.json e
// monta a linha de um caminho seguindo a curva das estradas. Não participa dos algoritmos.

/** Decodifica uma polilinha no formato do Google em [[lat, lon], ...]. */
export function decodificarPolilinha(texto, precisao = 5) {
  const fator = 10 ** precisao;
  const pontos = [];
  let i = 0;
  let lat = 0;
  let lon = 0;
  while (i < texto.length) {
    for (const eixo of [0, 1]) {
      let resultado = 0;
      let deslocamento = 0;
      let byte;
      do {
        byte = texto.charCodeAt(i++) - 63;
        resultado |= (byte & 0x1f) << deslocamento;
        deslocamento += 5;
      } while (byte >= 0x20);
      const delta = resultado & 1 ? ~(resultado >> 1) : resultado >> 1;
      if (eixo === 0) lat += delta;
      else lon += delta;
    }
    pontos.push([lat / fator, lon / fator]);
  }
  return pontos;
}

/** Índice da aresta u -> v no CSR (a mais barata, se houver paralelas); -1 se não existir. */
export function indiceAresta(grafo, u, v) {
  let melhor = -1;
  for (let k = grafo.inicio[u]; k < grafo.inicio[u + 1]; k++) {
    if (grafo.destino[k] === v && (melhor < 0 || grafo.peso[k] < grafo.peso[melhor])) melhor = k;
  }
  return melhor;
}

/**
 * Pontos [lat, lon] de um caminho (lista de nós no grafo original), com as curvas das estradas.
 * @param geometria array alinhado às arestas do CSR, com a polilinha de cada uma ("" se reta),
 *                  ou null para desenhar em linha reta entre os nós.
 */
export function pontosDoCaminho(grafo, geometria, caminho) {
  const pontos = [];
  for (let i = 0; i < caminho.length; i++) {
    const u = caminho[i];
    pontos.push([grafo.lat[u], grafo.lon[u]]);
    if (!geometria || i === caminho.length - 1) continue;
    const k = indiceAresta(grafo, u, caminho[i + 1]);
    if (k >= 0 && geometria[k]) pontos.push(...decodificarPolilinha(geometria[k]));
  }
  return pontos;
}
