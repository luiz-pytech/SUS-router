// Testes dos algoritmos JS contra as respostas geradas pelo Python.
// Rodar na raiz do repositório:  node --test docs/tests/

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import {
  aEstrela,
  dijkstra,
  dijkstraMultiorigem,
  grafoDeJson,
  heuristicaTempo,
  reconstruirCaminho,
  reverso,
} from "../js/algoritmos.js";
import { HeapMinimo } from "../js/heap.js";

const lerJson = (nome) =>
  JSON.parse(readFileSync(new URL(`../data/${nome}`, import.meta.url), "utf-8"));

const grafo = grafoDeJson(lerJson("grafo.json"));
const fixtures = lerJson("fixtures_algoritmos.json");
// Os tempos no JSON têm 0,1 s de precisão; a soma de muitos arredondamentos pede tolerância.
const perto = (a, b) => Math.abs(a - b) <= 1 + 1e-6 * Math.abs(b);

test("heap devolve em ordem crescente", () => {
  const h = new HeapMinimo();
  const valores = Array.from({ length: 300 }, (_, i) => Math.sin(i) * 100);
  valores.forEach((v, i) => h.inserir(v, i));
  const saida = valores.map(() => h.removerMinimo()[0]);
  assert.deepEqual(saida, [...valores].sort((a, b) => a - b));
  assert.throws(() => h.removerMinimo(), RangeError);
});

test("dijkstra bate com o Python em todos os pares", () => {
  for (const { origem, destino, tempo_s } of fixtures.pares) {
    const r = dijkstra(grafo, origem, destino);
    assert.ok(perto(r.dist[destino], tempo_s), `${origem}->${destino}: ${r.dist[destino]} vs ${tempo_s}`);
    const caminho = reconstruirCaminho(r.anterior, destino);
    assert.equal(caminho[0], origem);
    assert.equal(caminho.at(-1), destino);
  }
});

test("A* com heurística admissível dá o mesmo tempo e visita no máximo o mesmo", () => {
  for (const { origem, destino, tempo_s } of fixtures.pares) {
    const h = heuristicaTempo(grafo, destino, grafo.velocidadeMaxKmh);
    const a = aEstrela(grafo, origem, destino, h);
    const d = dijkstra(grafo, origem, destino);
    assert.ok(perto(a.dist[destino], tempo_s));
    assert.ok(a.visitados <= d.visitados);
  }
});

test("multi-origem bate com o Python", () => {
  const { origens, nos, tempo_s } = fixtures.multiorigem;
  const r = dijkstraMultiorigem(grafo, origens);
  nos.forEach((u, i) => assert.ok(perto(r.dist[u], tempo_s[i])));
  for (const s of origens) assert.equal(r.origem[s], s);
});

test("reverso inverte as arestas e preserva os pesos", () => {
  const g = {
    n: 3,
    lat: new Float64Array(3),
    lon: new Float64Array(3),
    inicio: Int32Array.from([0, 1, 2, 2]),
    destino: Int32Array.from([1, 2]),
    peso: Float64Array.from([5, 7]),
  };
  const r = reverso(g);
  assert.deepEqual([...r.inicio], [0, 0, 1, 2]);
  assert.deepEqual([...r.destino], [0, 1]);
  assert.deepEqual([...r.peso], [5, 7]);
  // ida e volta reconstrói o original
  const rr = reverso(r);
  assert.deepEqual([...rr.destino], [...g.destino]);
});

test("A* com heurística superestimada pode devolver rota pior", () => {
  // 0->1->3 custa 2; 0->2->3 custa 3; h(1)=10 empurra o A* pelo caminho pior
  const g = {
    n: 4,
    lat: new Float64Array(4),
    lon: new Float64Array(4),
    inicio: Int32Array.from([0, 2, 3, 4, 4]),
    destino: Int32Array.from([1, 2, 3, 3]),
    peso: Float64Array.from([1, 1, 1, 2]),
  };
  const h = (u) => [0, 10, 0, 0][u];
  assert.equal(aEstrela(g, 0, 3, h).dist[3], 3);
  assert.equal(dijkstra(g, 0, 3).dist[3], 2);
});
