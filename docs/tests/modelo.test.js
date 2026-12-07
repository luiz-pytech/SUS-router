// Testes do modelo da página com o mesmo caso feito à mão de tests/test_metricas.py.
// Rodar na raiz do repositório:  node --test "docs/tests/*.test.js"

import assert from "node:assert/strict";
import { test } from "node:test";

import { reverso } from "../js/algoritmos.js";
import { calcularCenario, caminhoAtePolo, criarModelo, elegiveis } from "../js/modelo.js";

// Três sedes, cada uma num nó: A=0, B=1, C=2. Tempos (s): A-B 2 h, A-C 1 h, B-C 1,5 h.
const H = 3600;
const grafo = {
  n: 3,
  lat: new Float64Array(3),
  lon: new Float64Array(3),
  inicio: Int32Array.from([0, 2, 4, 6]),
  destino: Int32Array.from([1, 2, 0, 2, 0, 1]),
  peso: Float64Array.from([2 * H, 1 * H, 2 * H, 1.5 * H, 1 * H, 1.5 * H]),
};
const modelo = criarModelo({
  grafo,
  grafoReverso: reverso(grafo),
  municipios: [
    { cod6: "A", nome: "A", no: 0, realizadas: 20 },
    { cod6: "B", nome: "B", no: 1, realizadas: 140 },
    { cod6: "C", nome: "C", no: 2, realizadas: 0 },
  ],
  fluxos: {
    A: [["A", 10], ["B", 10]],
    B: [["B", 100]],
    C: [["B", 30], ["A", 10]],
  },
  tempos: {
    cods: ["A", "B", "C"],
    segundos: [
      [0, 2 * H, 1 * H],
      [2 * H, 0, 1.5 * H],
      [1 * H, 1.5 * H, 0],
    ],
  },
});

const perto = (a, b) => Math.abs(a - b) < 1e-9;

test("elegibilidade pelo limiar, do maior para o menor", () => {
  assert.deepEqual(elegiveis(modelo, 20), ["B", "A"]);
  assert.deepEqual(elegiveis(modelo, 21), ["B"]);
});

test("cenário base igual ao Python", () => {
  const c = calcularCenario(modelo, ["B", "A"]);
  const mc = c.porMunicipio.get("C");
  assert.equal(mc.poloMaisProximo, "A");
  assert.ok(perto(mc.horasAteMaisProximo, 1));
  assert.ok(perto(mc.horasHistorico, (30 * 1.5 + 10 * 1) / 40));
  assert.ok(perto(mc.pacientesHoraExcesso, 30 * 0.5));
  assert.ok(perto(c.porMunicipio.get("A").pacientesHoraExcesso, 10 * 2));
  assert.ok(perto(c.pacientesHoraHistorico, 10 * 2 + 30 * 1.5 + 10 * 1));
  assert.ok(perto(c.pacientesHoraCenario, c.pacientesHoraHistorico));
});

test("desligar B redireciona para o polo ativo mais próximo", () => {
  const c = calcularCenario(modelo, ["B", "A"], new Set(["B"]));
  assert.ok(perto(c.pacientesHoraCenario, 100 * 2 + 30 * 1 + 10 * 1));
  assert.equal(c.internacoesRedirecionadas, 10 + 100 + 30);
  assert.equal(c.porMunicipio.get("B").poloMaisProximo, "A");
});

test("sem polos ativos não há cenário", () => {
  assert.equal(calcularCenario(modelo, ["A"], new Set(["A"])), null);
});

test("caminho até o polo segue a árvore no sentido certo", () => {
  const c = calcularCenario(modelo, ["A"]);
  assert.deepEqual(caminhoAtePolo(c.busca, 2), [2, 0]);
  assert.deepEqual(caminhoAtePolo(c.busca, 0), [0]);
});
