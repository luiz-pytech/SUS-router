import assert from "node:assert/strict";
import { test } from "node:test";

import { decodificarPolilinha, indiceAresta, pontosDoCaminho } from "../js/geometria.js";

test("decodifica o exemplo do Google (o mesmo do teste em Python)", () => {
  assert.deepEqual(decodificarPolilinha("_p~iF~ps|U_ulLnnqC_mqNvxq`@"), [
    [38.5, -120.2],
    [40.7, -120.95],
    [43.252, -126.453],
  ]);
});

test("monta o caminho com os pontos intermediários de cada aresta", () => {
  // 0 -> 1 com um ponto intermediário; 1 -> 2 reta
  const grafo = {
    n: 3,
    lat: Float64Array.from([0, 1, 2]),
    lon: Float64Array.from([0, 0, 0]),
    inicio: Int32Array.from([0, 1, 2, 2]),
    destino: Int32Array.from([1, 2]),
    peso: Float64Array.from([1, 1]),
  };
  const meio = "_t`B_t`B"; // (0.5, 0.5), gerado por codificar_polilinha em Python
  assert.deepEqual(decodificarPolilinha(meio), [[0.5, 0.5]]);
  assert.equal(indiceAresta(grafo, 0, 1), 0);
  assert.equal(indiceAresta(grafo, 1, 0), -1);
  assert.deepEqual(pontosDoCaminho(grafo, [meio, ""], [0, 1, 2]), [
    [0, 0],
    [0.5, 0.5],
    [1, 0],
    [2, 0],
  ]);
  assert.deepEqual(pontosDoCaminho(grafo, null, [0, 1]), [
    [0, 0],
    [1, 0],
  ]);
});
