// Modelo da página: elegibilidade, cenário com polos desligados e métricas por município.
// Funções puras (sem DOM nem Leaflet), testadas em docs/tests/modelo.test.js.
// As definições são as mesmas de src/susrouter/metricas.py:
//   tempo médio = média dos tempos de estrada ponderada pelas internações;
//   quem ia a um polo desligado passa a ir ao polo ativo mais próximo da residência;
//   excesso = tempo médio no cenário − tempo até o polo ativo mais próximo.

import { dijkstraMultiorigem } from "./algoritmos.js";

/** Junta os JSON num objeto com índices prontos. */
export function criarModelo({ grafo, grafoReverso, municipios, fluxos, tempos }) {
  const indice = new Map(tempos.cods.map((c, i) => [c, i]));
  const porCod = new Map(municipios.map((m) => [m.cod6, m]));
  for (const m of municipios) {
    if (!indice.has(m.cod6)) throw new Error(`município ${m.cod6} fora da matriz de tempos`);
  }
  return { grafo, grafoReverso, municipios, porCod, fluxos, tempos: tempos.segundos, indice };
}

/** Polos elegíveis com limiar N: municípios com pelo menos N urgências realizadas. */
export function elegiveis(modelo, limiar) {
  return modelo.municipios
    .filter((m) => m.realizadas >= limiar)
    .sort((a, b) => b.realizadas - a.realizadas)
    .map((m) => m.cod6);
}

/**
 * Calcula o cenário.
 * @param polos      códigos dos polos elegíveis (com o limiar atual)
 * @param desligados conjunto de códigos de polos desligados pelo visitante
 */
export function calcularCenario(modelo, polos, desligados = new Set()) {
  const ativos = polos.filter((p) => !desligados.has(p));
  const poloDesligado = new Set(polos.filter((p) => desligados.has(p)));
  if (ativos.length === 0) return null;

  // Uma única busca de múltiplas origens no grafo reverso: tempo de cada nó ATÉ o polo mais
  // próximo, e a árvore de caminhos mínimos que leva cada sede até ele.
  const noParaPolo = new Map();
  for (const p of ativos) {
    const no = modelo.porCod.get(p).no;
    if (!noParaPolo.has(no)) noParaPolo.set(no, p);
  }
  const t0 = performance.now();
  const busca = dijkstraMultiorigem(modelo.grafoReverso, [...noParaPolo.keys()]);
  const msBusca = performance.now() - t0;

  const T = modelo.tempos;
  const porMunicipio = new Map();
  let custoCenario = 0;
  let custoHistorico = 0;
  let excessoTotal = 0;
  let afetadas = 0;

  for (const m of modelo.municipios) {
    const i = modelo.indice.get(m.cod6);
    const lista = modelo.fluxos[m.cod6] ?? [];
    const sedeEhPolo = noParaPolo.get(m.no) === m.cod6;
    const polo = sedeEhPolo ? m.cod6 : noParaPolo.get(busca.origem[m.no]);
    const tProx = sedeEhPolo ? 0 : T[i][modelo.indice.get(polo)];
    let n = 0;
    let somaHist = 0;
    let somaCen = 0;
    for (const [destino, qtd] of lista) {
      const tHist = T[i][modelo.indice.get(destino)];
      const tCen = poloDesligado.has(destino) ? tProx : tHist;
      if (poloDesligado.has(destino)) afetadas += qtd;
      n += qtd;
      somaHist += qtd * tHist;
      somaCen += qtd * tCen;
    }
    custoHistorico += somaHist;
    custoCenario += somaCen;
    excessoTotal += somaCen - n * tProx;
    porMunicipio.set(m.cod6, {
      internacoes: n,
      poloMaisProximo: polo,
      horasAteMaisProximo: tProx / 3600,
      horasHistorico: n ? somaHist / n / 3600 : 0,
      horasCenario: n ? somaCen / n / 3600 : 0,
      horasExcesso: n ? (somaCen / n - tProx) / 3600 : 0,
      pacientesHoraExcesso: (somaCen - n * tProx) / 3600,
    });
  }

  return {
    ativos,
    porMunicipio,
    busca,
    msBusca,
    pacientesHoraCenario: custoCenario / 3600,
    pacientesHoraHistorico: custoHistorico / 3600,
    pacientesHoraExcesso: excessoTotal / 3600,
    internacoesRedirecionadas: afetadas,
  };
}

/**
 * Caminho de uma sede até o polo mais próximo, lido da árvore da busca multi-origem.
 * No grafo reverso, anterior[v] = u significa a aresta v -> u no grafo original, então seguir
 * os predecessores a partir da sede já percorre a rota no sentido certo, até o polo.
 */
export function caminhoAtePolo(busca, noSede) {
  const caminho = [noSede];
  let u = noSede;
  while (busca.anterior[u] !== -1) {
    u = busca.anterior[u];
    caminho.push(u);
    if (caminho.length > busca.anterior.length) throw new Error("árvore com ciclo");
  }
  return caminho;
}

/** Destinos de urgência de um município, com a participação de cada um. */
export function destinosDe(modelo, cod6) {
  const lista = modelo.fluxos[cod6] ?? [];
  const total = lista.reduce((s, [, n]) => s + n, 0);
  return lista.map(([destino, n]) => ({ destino, internacoes: n, parcela: total ? n / total : 0 }));
}
