// Heap binário mínimo: fila de prioridade usada por Dijkstra e A*.
// Mesma estrutura de src/susrouter/heap.py. Filhos de i em 2i+1 e 2i+2; pai em (i-1)>>1.
// Os algoritmos usam remoção preguiçosa: inserem de novo em vez de diminuir a chave.

export class HeapMinimo {
  constructor() {
    this.prioridades = [];
    this.itens = [];
  }

  get tamanho() {
    return this.prioridades.length;
  }

  vazio() {
    return this.prioridades.length === 0;
  }

  inserir(prioridade, item) {
    this.prioridades.push(prioridade);
    this.itens.push(item);
    this.#subir(this.prioridades.length - 1);
  }

  /** Remove e devolve [prioridade, item] de menor prioridade. */
  removerMinimo() {
    const p = this.prioridades;
    const it = this.itens;
    if (p.length === 0) throw new RangeError("heap vazio");
    const resultado = [p[0], it[0]];
    const pUlt = p.pop();
    const iUlt = it.pop();
    if (p.length > 0) {
      p[0] = pUlt;
      it[0] = iUlt;
      this.#descer(0);
    }
    return resultado;
  }

  #trocar(a, b) {
    const p = this.prioridades;
    const it = this.itens;
    [p[a], p[b]] = [p[b], p[a]];
    [it[a], it[b]] = [it[b], it[a]];
  }

  #subir(i) {
    const p = this.prioridades;
    while (i > 0) {
      const pai = (i - 1) >> 1;
      if (p[i] >= p[pai]) break;
      this.#trocar(i, pai);
      i = pai;
    }
  }

  #descer(i) {
    const p = this.prioridades;
    const n = p.length;
    for (;;) {
      const esq = 2 * i + 1;
      const dir = esq + 1;
      let menor = i;
      if (esq < n && p[esq] < p[menor]) menor = esq;
      if (dir < n && p[dir] < p[menor]) menor = dir;
      if (menor === i) return;
      this.#trocar(i, menor);
      i = menor;
    }
  }
}
