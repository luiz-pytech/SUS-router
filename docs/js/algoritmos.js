// Dijkstra, Dijkstra de múltiplas origens e A* sobre um grafo em formato CSR.
// Especificação idêntica a src/susrouter/algoritmos.py; testado contra as mesmas respostas
// (docs/data/fixtures_algoritmos.json, geradas pelo Python, que é testado contra o NetworkX).
//
// Grafo: { n, lat, lon, inicio, destino, peso }, onde os vizinhos de u ficam nas posições
// inicio[u] .. inicio[u+1]-1 de destino e peso. "visitados" conta os nós expandidos.

import { HeapMinimo } from "./heap.js";

export const SEM_ANTERIOR = -1;
const RAIO_TERRA_M = 6371008.8;
const RAD = Math.PI / 180;

/** Converte o JSON exportado pelo Python em arrays tipados. */
export function grafoDeJson(json) {
  return {
    n: json.n_nos,
    lat: Float64Array.from(json.lat),
    lon: Float64Array.from(json.lon),
    inicio: Int32Array.from(json.adj_inicio),
    destino: Int32Array.from(json.adj_destino),
    peso: Float64Array.from(json.adj_tempo_s),
    velocidadeMaxKmh: json.velocidade_max_kmh,
  };
}

/** Grafo com todas as arestas invertidas (para tempo ATÉ os polos em vias de mão única). */
export function reverso(g) {
  const grau = new Int32Array(g.n + 1);
  for (let k = 0; k < g.destino.length; k++) grau[g.destino[k] + 1]++;
  for (let u = 0; u < g.n; u++) grau[u + 1] += grau[u];
  const inicio = Int32Array.from(grau);
  const pos = Int32Array.from(grau);
  const destino = new Int32Array(g.destino.length);
  const peso = new Float64Array(g.peso.length);
  for (let u = 0; u < g.n; u++) {
    for (let k = g.inicio[u]; k < g.inicio[u + 1]; k++) {
      const v = g.destino[k];
      destino[pos[v]] = u;
      peso[pos[v]] = g.peso[k];
      pos[v]++;
    }
  }
  return { ...g, inicio, destino, peso };
}

function validar(g, ...nos) {
  for (const u of nos) {
    if (!Number.isInteger(u) || u < 0 || u >= g.n) throw new RangeError(`nó ${u} fora do grafo`);
  }
}

function dijkstraGenerico(g, origens, destino, registrarOrigem) {
  validar(g, ...origens);
  if (destino !== null) validar(g, destino);
  const dist = new Float64Array(g.n).fill(Infinity);
  const anterior = new Int32Array(g.n).fill(SEM_ANTERIOR);
  const dono = registrarOrigem ? new Int32Array(g.n).fill(SEM_ANTERIOR) : null;
  const heap = new HeapMinimo();
  for (const s of origens) {
    dist[s] = 0;
    if (dono) dono[s] = s;
    heap.inserir(0, s);
  }
  const { inicio, destino: dest, peso } = g;
  let visitados = 0;
  const ordem = []; // ordem de expansão, para animar a busca na página
  while (!heap.vazio()) {
    const [dU, u] = heap.removerMinimo();
    if (dU > dist[u]) continue; // entrada desatualizada
    visitados++;
    ordem.push(u);
    if (u === destino) break;
    for (let k = inicio[u]; k < inicio[u + 1]; k++) {
      const v = dest[k];
      const nova = dU + peso[k];
      if (nova < dist[v]) {
        dist[v] = nova;
        anterior[v] = u;
        if (dono) dono[v] = dono[u];
        heap.inserir(nova, v);
      }
    }
  }
  return { dist, anterior, visitados, ordem, origem: dono };
}

/** Dijkstra de origem; se destino for dado, para quando ele é expandido. */
export function dijkstra(g, origem, destino = null) {
  return dijkstraGenerico(g, [origem], destino, false);
}

/** Multi-origem: todas as origens entram no heap com distância 0 (superfonte implícita). */
export function dijkstraMultiorigem(g, origens) {
  return dijkstraGenerico(g, [...new Set(origens)], null, true);
}

/** A* com prioridade f = g + h(u). Ótimo se h for admissível. */
export function aEstrela(g, origem, destino, heuristica) {
  validar(g, origem, destino);
  const custo = new Float64Array(g.n).fill(Infinity);
  const anterior = new Int32Array(g.n).fill(SEM_ANTERIOR);
  custo[origem] = 0;
  const heap = new HeapMinimo();
  heap.inserir(heuristica(origem), [0, origem]);
  const { inicio, destino: dest, peso } = g;
  let visitados = 0;
  const ordem = [];
  while (!heap.vazio()) {
    const [, [gU, u]] = heap.removerMinimo();
    if (gU > custo[u]) continue;
    visitados++;
    ordem.push(u);
    if (u === destino) break;
    for (let k = inicio[u]; k < inicio[u + 1]; k++) {
      const v = dest[k];
      const novo = gU + peso[k];
      if (novo < custo[v]) {
        custo[v] = novo;
        anterior[v] = u;
        heap.inserir(novo + heuristica(v), [novo, v]);
      }
    }
  }
  return { dist: custo, anterior, visitados, ordem };
}

export function haversineM(lat1, lon1, lat2, lon2) {
  const p1 = lat1 * RAD;
  const p2 = lat2 * RAD;
  const a =
    Math.sin((p2 - p1) / 2) ** 2 +
    Math.cos(p1) * Math.cos(p2) * Math.sin(((lon2 - lon1) * RAD) / 2) ** 2;
  return 2 * RAIO_TERRA_M * Math.asin(Math.min(1, Math.sqrt(a)));
}

/** h(u) = distância em linha reta até o destino ÷ velocidade. Admissível com a velocidade máxima. */
export function heuristicaTempo(g, destino, velocidadeKmh) {
  if (!(velocidadeKmh > 0)) throw new RangeError("velocidade deve ser positiva");
  const vMs = velocidadeKmh / 3.6;
  const latD = g.lat[destino];
  const lonD = g.lon[destino];
  return (u) => haversineM(g.lat[u], g.lon[u], latD, lonD) / vMs;
}

export function reconstruirCaminho(anterior, destino) {
  const caminho = [destino];
  while (anterior[caminho[caminho.length - 1]] !== SEM_ANTERIOR) {
    caminho.push(anterior[caminho[caminho.length - 1]]);
    if (caminho.length > anterior.length) throw new Error("predecessores com ciclo");
  }
  return caminho.reverse();
}
