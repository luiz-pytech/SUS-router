// Interface da página: carrega os dados, liga os controles ao modelo e desenha no Leaflet.
// A lógica de cálculo fica em algoritmos.js, modelo.js e geometria.js (testados com node --test);
// aqui só há estado da interface e desenho.

/* global L */
import { aEstrela, dijkstra, grafoDeJson, heuristicaTempo, reconstruirCaminho, reverso } from "./algoritmos.js";
import { pontosDoCaminho } from "./geometria.js";
import { calcularCenario, caminhoAtePolo, criarModelo, destinosDe, elegiveis } from "./modelo.js";

const VERSAO_FORMATO = 1;
const LIMIARES = [1, 50, 100, 365, 1000, 3000, 10000];
// Paleta: azul casco (fundo), branco vela (o que se lê e o que se destaca no mapa) e amarelo
// boia, que fica reservado aos botões de ação, por isso não aparece no mapa.
const COR = {
  casco: "#0e1a2b",
  casco2: "#16263d",
  vela: "#e9f1f5",
  proximo: "#7f9bb8",
  visitado: "#6f8fb0",
  desligado: "#e07a5f",
};
// Faixas em horas (excesso, aumento ou tempo médio): quanto pior, mais claro sobre o fundo escuro.
const FAIXAS = [
  { ate: 0.25, cor: "#24384f", rotulo: "até 15 min" },
  { ate: 0.5, cor: "#3d5a7a", rotulo: "15–30 min" },
  { ate: 1, cor: "#6688ab", rotulo: "30 min–1 h" },
  { ate: 2, cor: "#a6c0d6", rotulo: "1–2 h" },
  { ate: Infinity, cor: "#e9f1f5", rotulo: "mais de 2 h" },
];
const MAX_VISITADOS = 8000; // acima disso, desenha uma amostra uniforme
const DURACAO_ANIMACAO_MS = 3500;

const $ = (id) => document.getElementById(id);
const fmtNum = new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 0 });
function fmtHoras(h) {
  if (!Number.isFinite(h)) return "–";
  const sinal = h < 0 ? "−" : "";
  const min = Math.round(Math.abs(h) * 60);
  if (min < 60) return `${sinal}${min} min`;
  return `${sinal}${Math.floor(min / 60)} h ${String(min % 60).padStart(2, "0")}`;
}
const corFaixa = (h) => FAIXAS.find((f) => h <= f.ate).cor;

const estado = {
  modelo: null,
  geometria: null,
  limiar: 365,
  polos: [],
  desligados: new Set(),
  cenario: null,
  origem: null,
  destino: null,
  resultados: null, // { dijkstra, astar } da rota origem -> destino
  explorar: "dijkstra",
  velHeuristica: 110,
  corPor: "horasExcesso",
  animacao: null,
};

let mapa;
const camadas = {};

// ---------------------------------------------------------------- carga

async function carregarJson(nome) {
  const resp = await fetch(`data/${nome}`);
  if (!resp.ok) throw new Error(`não foi possível carregar data/${nome} (${resp.status})`);
  const json = await resp.json();
  if (json.versao !== VERSAO_FORMATO) {
    throw new Error(`data/${nome} tem formato ${json.versao}; a página espera ${VERSAO_FORMATO}`);
  }
  return json;
}

async function iniciar() {
  const [g, mun, flu, tem] = await Promise.all(
    ["grafo.json", "municipios.json", "fluxos.json", "tempos_sedes.json"].map(carregarJson),
  );
  // A geometria só deixa o desenho mais bonito; sem ela, as rotas saem em linha reta.
  estado.geometria = await carregarJson("geometria.json")
    .then((j) => j.arestas)
    .catch(() => null);

  const grafo = grafoDeJson(g);
  estado.modelo = criarModelo({
    grafo,
    grafoReverso: reverso(grafo),
    municipios: mun.municipios,
    fluxos: flu.fluxos,
    tempos: tem,
  });
  estado.velHeuristica = Math.round(grafo.velocidadeMaxKmh);
  $("aviso-sintetico").hidden = !g.sintetica;

  iniciarMapa();
  iniciarControles();
  aplicarLimiar();
  $("carregando").hidden = true;
  // Ponto de entrada para testes automatizados da página (Playwright) e para depurar no console.
  window.susrouter = { estado, mapa, clicarMunicipio };
}

// ---------------------------------------------------------------- mapa

function iniciarMapa() {
  mapa = L.map("mapa", { zoomSnap: 0.25, zoomControl: true });
  // Azulejos padrão do OpenStreetMap: não pedem chave, funcionam em localhost
  // e no GitHub Pages. O tom escuro vem de um filtro CSS (.azulejos-base em
  // estilo.css), aplicado só aos azulejos, e não às rotas e pontos.
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19,
    className: "azulejos-base",
    attribution:
      '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
  }).addTo(mapa);

  const renderer = L.canvas({ padding: 0.5 });
  camadas.visitados = L.layerGroup().addTo(mapa);
  camadas.rotas = L.layerGroup().addTo(mapa);
  camadas.municipios = L.layerGroup().addTo(mapa);
  camadas.marcas = L.layerGroup().addTo(mapa);
  camadas.renderer = renderer;
  camadas.marcadores = new Map();

  const { municipios } = estado.modelo;
  for (const m of municipios) {
    const mk = L.circleMarker([m.lat, m.lon], { renderer, radius: 5, weight: 1, color: COR.casco, fillOpacity: 1 });
    mk.bindTooltip(m.nome, { direction: "top", offset: [0, -4] });
    mk.on("click", () => clicarMunicipio(m.cod6));
    mk.addTo(camadas.municipios);
    camadas.marcadores.set(m.cod6, mk);
  }
  enquadrar(L.latLngBounds(municipios.map((m) => [m.lat, m.lon])));
  desenharLegendaCores();
}

/** Enquadra deixando de fora a área coberta pelo painel. */
function enquadrar(limites) {
  const largo = window.innerWidth > 760;
  const painel = $("painel").hidden ? 0 : $("painel").offsetWidth + 24;
  mapa.fitBounds(limites, {
    paddingTopLeft: largo ? [painel + 16, 16] : [16, 16],
    paddingBottomRight: largo ? [16, 16] : [16, window.innerHeight * 0.55],
  });
}

function desenharLegendaCores() {
  $("legenda-cores").innerHTML =
    FAIXAS.map((f) => `<span><i style="background:${f.cor}"></i>${f.rotulo}</span>`).join("") +
    `<span><i style="background:${COR.casco};border:3px solid ${COR.vela}"></i>polo ativo</span>` +
    `<span><i style="background:${COR.casco};border:2px dashed ${COR.desligado}"></i>polo desligado</span>`;
}

function valorCor(r) {
  if (estado.corPor === "aumento") return r.horasCenario - r.horasHistorico;
  return r[estado.corPor];
}

function colorirMunicipios() {
  const { porMunicipio } = estado.cenario;
  const ativos = new Set(estado.cenario.ativos);
  for (const [cod, mk] of camadas.marcadores) {
    const ehPolo = ativos.has(cod);
    const desligado = estado.desligados.has(cod) && estado.polos.includes(cod);
    mk.setStyle({
      fillColor: ehPolo || desligado ? COR.casco : corFaixa(valorCor(porMunicipio.get(cod))),
      color: ehPolo ? COR.vela : desligado ? COR.desligado : COR.casco,
      weight: ehPolo ? 2.5 : desligado ? 2 : 1,
      dashArray: desligado ? "3 3" : null,
      radius: ehPolo ? 7 : 5,
    });
  }
}

// ---------------------------------------------------------------- controles

function iniciarControles() {
  $("ir-historico").addEventListener("click", () => definirDestino(destinoHistorico(estado.origem)));
  $("ir-proximo").addEventListener("click", () => {
    definirDestino(estado.cenario.porMunicipio.get(estado.origem).poloMaisProximo);
  });
  $("limpar-rota").addEventListener("click", limparRota);
  $("animar").addEventListener("click", animarBusca);
  for (const r of document.querySelectorAll('input[name="explorados"]')) {
    r.addEventListener("change", (e) => {
      estado.explorar = e.target.value;
      desenharRota();
    });
  }
  const vel = $("vel-h");
  vel.max = Math.max(120, estado.velHeuristica);
  vel.value = estado.velHeuristica;
  vel.addEventListener("input", (e) => {
    estado.velHeuristica = Number(e.target.value);
    calcularRota();
  });
  $("limiar").addEventListener("input", (e) => {
    estado.limiar = LIMIARES[Number(e.target.value)];
    estado.desligados.clear();
    aplicarLimiar();
  });
  $("ligar-todos").addEventListener("click", () => {
    estado.desligados.clear();
    aplicarLimiar();
  });
  $("cor-por").addEventListener("change", (e) => {
    estado.corPor = e.target.value;
    colorirMunicipios();
  });
  $("abrir-painel").addEventListener("click", () => {
    const painel = $("painel");
    painel.hidden = !painel.hidden;
    $("abrir-painel").setAttribute("aria-expanded", String(!painel.hidden));
  });
}

function aplicarLimiar() {
  $("limiar-valor").textContent = fmtNum.format(estado.limiar);
  estado.polos = elegiveis(estado.modelo, estado.limiar);
  $("polos-contagem").textContent = estado.polos.length;
  const { porCod } = estado.modelo;
  $("polos-lista").innerHTML = estado.polos
    .map((p) => {
      const m = porCod.get(p);
      const marcado = estado.desligados.has(p) ? "" : "checked";
      return `<label title="${m.nome}: ${fmtNum.format(m.realizadas)} urgências em 2024"><input type="checkbox" value="${p}" ${marcado}> ${m.nome} <small>${fmtNum.format(m.realizadas)}</small></label>`;
    })
    .join("");
  for (const cb of $("polos-lista").querySelectorAll("input")) {
    cb.addEventListener("change", (e) => {
      if (e.target.checked) estado.desligados.delete(e.target.value);
      else estado.desligados.add(e.target.value);
      // Com polo desligado, o que interessa é quanto cada município piorou: o excesso dos que
      // dependiam dele cai a zero (passam a ir ao mais próximo), o que pareceria melhora.
      estado.corPor = estado.desligados.size ? "aumento" : "horasExcesso";
      $("cor-por").value = estado.corPor;
      recalcularCenario();
    });
  }
  recalcularCenario();
}

function recalcularCenario() {
  const cenario = calcularCenario(estado.modelo, estado.polos, estado.desligados);
  if (!cenario) {
    $("r-cenario").textContent = "nenhum polo ativo";
    return;
  }
  estado.cenario = cenario;
  const variacao = cenario.pacientesHoraCenario - cenario.pacientesHoraHistorico;
  $("r-cenario").textContent = fmtNum.format(cenario.pacientesHoraCenario);
  $("r-variacao").textContent =
    `${variacao >= 0 ? "+" : "−"}${fmtNum.format(Math.abs(variacao))} ` +
    `(${((100 * variacao) / cenario.pacientesHoraHistorico).toFixed(1)}%)`;
  $("r-excesso").textContent = fmtNum.format(cenario.pacientesHoraExcesso);
  $("r-redirecionadas").textContent = fmtNum.format(cenario.internacoesRedirecionadas);
  $("r-busca").textContent =
    `Dijkstra de múltiplas origens a partir de ${cenario.ativos.length} polos: ` +
    `${fmtNum.format(cenario.busca.visitados)} nós em ${cenario.msBusca.toFixed(0)} ms.`;
  colorirMunicipios();
  atualizarMunicipio();
  desenharRota();
}

// ---------------------------------------------------------------- rota

function clicarMunicipio(cod6) {
  if (!estado.origem || estado.destino) {
    estado.origem = cod6;
    estado.destino = null;
    estado.resultados = null;
  } else if (cod6 !== estado.origem) {
    estado.destino = cod6;
  }
  calcularRota();
  atualizarMunicipio();
}

function definirDestino(cod6) {
  if (!estado.origem || cod6 === estado.origem) return;
  estado.destino = cod6;
  calcularRota();
}

/** Destino principal em 2024; se ele foi desligado, o polo ativo mais próximo. */
function destinoHistorico(cod6) {
  const principal = destinosDe(estado.modelo, cod6)[0]?.destino ?? cod6;
  const desligado = estado.desligados.has(principal) && estado.polos.includes(principal);
  return desligado ? estado.cenario.porMunicipio.get(cod6).poloMaisProximo : principal;
}

function executar(algoritmo, origem, destino) {
  const { grafo } = estado.modelo;
  const t0 = performance.now();
  const r =
    algoritmo === "astar"
      ? aEstrela(grafo, origem, destino, heuristicaTempo(grafo, destino, estado.velHeuristica))
      : dijkstra(grafo, origem, destino);
  return { ...r, ms: performance.now() - t0, tempo: r.dist[destino], caminho: reconstruirCaminho(r.anterior, destino) };
}

function calcularRota() {
  pararAnimacao();
  const { porCod } = estado.modelo;
  const o = estado.origem && porCod.get(estado.origem);
  const d = estado.destino && porCod.get(estado.destino);
  $("nome-origem").textContent = o ? o.nome : "não definida";
  $("nome-destino").textContent = d ? d.nome : "não definido";
  $("instrucao").textContent = !o
    ? "Clique em um município para definir a origem."
    : !d
      ? "Clique no destino, ou use um atalho abaixo."
      : "Clique em outro município para recomeçar.";
  $("atalhos").hidden = !o;
  if (o) {
    const ehPolo = estado.cenario.porMunicipio.get(o.cod6).horasAteMaisProximo === 0;
    $("ir-proximo").disabled = ehPolo;
    $("ir-proximo").title = ehPolo ? "A origem já é um polo" : "";
  }

  estado.resultados = o && d ? { dijkstra: executar("dijkstra", o.no, d.no), astar: executar("astar", o.no, d.no) } : null;
  const temRota = Boolean(estado.resultados);
  for (const id of ["tabela-rotas", "economia", "bloco-heuristica"]) $(id).hidden = !temRota;
  $("animar").disabled = !temRota;
  if (temRota) preencherTabela();
  desenharRota();
}

function preencherTabela() {
  const { dijkstra: rd, astar: ra } = estado.resultados;
  $("d-tempo").textContent = fmtHoras(rd.tempo / 3600);
  $("d-vis").textContent = fmtNum.format(rd.visitados);
  $("d-ms").textContent = rd.ms.toFixed(1);
  $("a-tempo").textContent = fmtHoras(ra.tempo / 3600);
  $("a-vis").textContent = fmtNum.format(ra.visitados);
  $("a-ms").textContent = ra.ms.toFixed(1);

  const menos = 100 * (1 - ra.visitados / rd.visitados);
  const perda = ra.tempo - rd.tempo;
  $("economia").textContent =
    `O A* visitou ${Math.abs(menos).toFixed(0)}% ${menos >= 0 ? "menos" : "mais"} nós que o Dijkstra` +
    (perda > 0.5
      ? `, mas a rota saiu ${fmtHoras(perda / 3600)} pior: com ${estado.velHeuristica} km/h a heurística superestima e deixa de ser admissível.`
      : ", com a mesma rota ótima.");

  const vmax = estado.modelo.grafo.velocidadeMaxKmh;
  $("vel-h-valor").textContent = estado.velHeuristica;
  $("vel-h-dica").textContent =
    estado.velHeuristica >= vmax
      ? `Admissível: a via mais rápida tem ${Math.round(vmax)} km/h, então h = distância em linha reta ÷ velocidade nunca superestima.`
      : `Não admissível: abaixo de ${Math.round(vmax)} km/h, h pode superestimar e o A* pode errar a rota (e visita menos nós).`;
}

function pontosVisitados(ordem) {
  const { lat, lon } = estado.modelo.grafo;
  const passo = Math.ceil(ordem.length / MAX_VISITADOS);
  const pts = [];
  for (let i = 0; i < ordem.length; i += passo) pts.push([lat[ordem[i]], lon[ordem[i]]]);
  return pts;
}

function marcarVisitado(latlng) {
  L.circleMarker(latlng, {
    renderer: camadas.renderer,
    radius: 1.6,
    stroke: false,
    fillColor: COR.visitado,
    fillOpacity: 0.55,
    interactive: false,
  }).addTo(camadas.visitados);
}

function desenharLinhaRota(caminho) {
  const pts = pontosDoCaminho(estado.modelo.grafo, estado.geometria, caminho);
  L.polyline(pts, { color: COR.casco, weight: 8, opacity: 0.9, interactive: false }).addTo(camadas.rotas);
  L.polyline(pts, { color: COR.vela, weight: 4, opacity: 1, interactive: false }).addTo(camadas.rotas);
  return pts;
}

function desenharRota(comVisitados = true) {
  camadas.rotas.clearLayers();
  camadas.visitados.clearLayers();
  camadas.marcas.clearLayers();
  $("legenda-rotas").hidden = !estado.origem;
  if (!estado.origem || !estado.cenario) return;

  const { modelo, cenario } = estado;
  const o = modelo.porCod.get(estado.origem);

  // Contexto: rota até o polo mais próximo, lida da árvore da busca de múltiplas origens.
  if (cenario.porMunicipio.get(o.cod6).horasAteMaisProximo > 0) {
    const pts = pontosDoCaminho(modelo.grafo, estado.geometria, caminhoAtePolo(cenario.busca, o.no));
    L.polyline(pts, { color: COR.proximo, weight: 3, opacity: 0.95, dashArray: "6 6", interactive: false }).addTo(
      camadas.rotas,
    );
  }

  if (estado.resultados) {
    const r = estado.resultados[estado.explorar];
    if (comVisitados) for (const p of pontosVisitados(r.ordem)) marcarVisitado(p);
    desenharLinhaRota(r.caminho);
    const d = modelo.porCod.get(estado.destino);
    L.circleMarker([d.lat, d.lon], { radius: 8, color: COR.casco, weight: 3, fillColor: COR.vela, fillOpacity: 1 })
      .bindTooltip(`Destino: ${d.nome}`)
      .addTo(camadas.marcas);
  }
  L.circleMarker([o.lat, o.lon], { radius: 8, color: COR.vela, weight: 3, fillColor: COR.casco, fillOpacity: 1 })
    .bindTooltip(`Origem: ${o.nome}`)
    .addTo(camadas.marcas);
}

/** Desenha os nós na ordem em que o algoritmo os expandiu e, no fim, a rota. */
function animarBusca() {
  if (!estado.resultados) return;
  pararAnimacao();
  desenharRota(false);
  camadas.rotas.clearLayers();
  const r = estado.resultados[estado.explorar];
  const pts = pontosVisitados(r.ordem);
  const inicio = performance.now();
  let feitos = 0;
  $("animar").textContent = "Parar";
  const quadro = (agora) => {
    const alvo = Math.min(pts.length, Math.ceil((pts.length * (agora - inicio)) / DURACAO_ANIMACAO_MS));
    for (; feitos < alvo; feitos++) marcarVisitado(pts[feitos]);
    if (feitos < pts.length) {
      estado.animacao = requestAnimationFrame(quadro);
    } else {
      estado.animacao = null;
      $("animar").textContent = "Animar a busca";
      desenharRota(true);
    }
  };
  estado.animacao = requestAnimationFrame(quadro);
}

function pararAnimacao() {
  if (estado.animacao) cancelAnimationFrame(estado.animacao);
  estado.animacao = null;
  $("animar").textContent = "Animar a busca";
}

function limparRota() {
  pararAnimacao();
  estado.origem = null;
  estado.destino = null;
  calcularRota();
  atualizarMunicipio();
}

// ---------------------------------------------------------------- município de origem

function atualizarMunicipio() {
  const cod6 = estado.origem;
  $("secao-municipio").hidden = !cod6;
  if (!cod6 || !estado.cenario) return;
  const { modelo } = estado;
  const r = estado.cenario.porMunicipio.get(cod6);
  $("m-nome").textContent = modelo.porCod.get(cod6).nome;
  $("m-int").textContent = fmtNum.format(r.internacoes);
  $("m-t-hist").textContent = fmtHoras(r.horasCenario);
  $("m-polo").textContent = modelo.porCod.get(r.poloMaisProximo).nome;
  $("m-t-prox").textContent = r.horasAteMaisProximo === 0 ? "é polo" : fmtHoras(r.horasAteMaisProximo);
  $("m-excesso").textContent = fmtHoras(r.horasExcesso);
  $("m-ph").textContent = fmtNum.format(r.pacientesHoraExcesso);
  $("m-destinos").innerHTML = destinosDe(modelo, cod6)
    .slice(0, 6)
    .map((d) => `<li>${modelo.porCod.get(d.destino).nome}: ${(100 * d.parcela).toFixed(0)}% (${fmtNum.format(d.internacoes)})</li>`)
    .join("");
}

iniciar().catch((erro) => {
  console.error(erro);
  $("carregando").textContent = `Erro ao carregar: ${erro.message}`;
});
