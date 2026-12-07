"""Heap binário mínimo usado como fila de prioridade pelos algoritmos de caminho mínimo.

O heap guarda pares ``(prioridade, item)`` num vetor, com a propriedade de que cada pai tem
prioridade menor ou igual à dos filhos. Para o nó na posição ``i``, os filhos ficam em
``2i + 1`` e ``2i + 2`` e o pai em ``(i - 1) // 2``.

Os algoritmos usam a estratégia de *remoção preguiçosa*: em vez de diminuir a chave de um item
que já está no heap (operação que exigiria um índice de posições), inserem uma nova entrada e
descartam a antiga quando ela sai do heap desatualizada. Isso mantém o heap simples e custa no
máximo uma entrada por aresta relaxada, ou seja, O(E log E) = O(E log V).

A mesma estrutura existe em ``docs/js/heap.js``.
"""

from __future__ import annotations


class HeapMinimo[T]:
    """Fila de prioridade mínima com ``inserir`` e ``remover_minimo`` em O(log n)."""

    __slots__ = ("_prioridades", "_itens")

    def __init__(self) -> None:
        self._prioridades: list[float] = []
        self._itens: list[T] = []

    def __len__(self) -> int:
        return len(self._prioridades)

    def __bool__(self) -> bool:
        return bool(self._prioridades)

    def inserir(self, prioridade: float, item: T) -> None:
        """Insere ``item`` com ``prioridade`` e restaura a propriedade de heap subindo."""
        self._prioridades.append(prioridade)
        self._itens.append(item)
        self._subir(len(self._prioridades) - 1)

    def ver_minimo(self) -> tuple[float, T]:
        """Devolve o par de menor prioridade sem removê-lo."""
        if not self._prioridades:
            raise IndexError("heap vazio")
        return self._prioridades[0], self._itens[0]

    def remover_minimo(self) -> tuple[float, T]:
        """Remove e devolve o par de menor prioridade."""
        if not self._prioridades:
            raise IndexError("heap vazio")
        p_min, i_min = self._prioridades[0], self._itens[0]
        p_ult, i_ult = self._prioridades.pop(), self._itens.pop()
        if self._prioridades:
            self._prioridades[0], self._itens[0] = p_ult, i_ult
            self._descer(0)
        return p_min, i_min

    def _trocar(self, a: int, b: int) -> None:
        p, it = self._prioridades, self._itens
        p[a], p[b] = p[b], p[a]
        it[a], it[b] = it[b], it[a]

    def _subir(self, i: int) -> None:
        p = self._prioridades
        while i > 0:
            pai = (i - 1) // 2
            if p[i] >= p[pai]:
                break
            self._trocar(i, pai)
            i = pai

    def _descer(self, i: int) -> None:
        p = self._prioridades
        n = len(p)
        while True:
            esq, dir_ = 2 * i + 1, 2 * i + 2
            menor = i
            if esq < n and p[esq] < p[menor]:
                menor = esq
            if dir_ < n and p[dir_] < p[menor]:
                menor = dir_
            if menor == i:
                return
            self._trocar(i, menor)
            i = menor
