"""Construcao de subconjuntos: converte o AFN (nfa.py) em AFD.

Ideia: cada estado do AFD e um CONJUNTO de estados do AFN.
  - estado inicial do AFD  = {q0}
  - delta_D(S, a)          = uniao de delta_N(q, a) para todo q em S
  - estado final do AFD    = qualquer S que contenha um estado final do AFN

So sao criados os conjuntos ALCANCAVEIS a partir de {q0} (construcao "preguicosa"),
o que evita gerar os 2^|Q| subconjuntos possiveis.

Otimizacao: um simbolo que nao aparece em nenhum padrao leva qualquer S a {q0}
(so o laco de q0 le esse simbolo). Por isso so calculamos as transicoes dos simbolos
"relevantes" e deixamos o resto apontando para o estado 0.
"""
from collections import deque
from typing import Dict, FrozenSet, Iterable, List, Set, Tuple

from .nfa import ALPHABET, NFA


class SubsetDFA:
    """AFD obtido do AFN. Mesma interface de execucao do afd.DFA."""

    def __init__(self, nfa: NFA):
        self.ignore_case = nfa.ignore_case
        self._fold = nfa._fold
        self.subsets: List[FrozenSet[int]] = []   # id do estado -> conjunto de estados do AFN
        self.delta: List[List[int]] = []
        self.out: List[Set[str]] = []
        self.relevant: List[int] = []             # simbolos que aparecem em algum padrao
        self._build(nfa)

    def _build(self, nfa: NFA) -> None:
        loop = {nfa.start}
        self.relevant = sorted({
            sym for q in range(nfa.num_states)
            for sym, dests in nfa.delta[q].items() if dests != loop
        })

        ids: Dict[FrozenSet[int], int] = {}

        def get_id(s: FrozenSet[int], queue: deque) -> int:
            if s not in ids:
                ids[s] = len(self.subsets)
                self.subsets.append(s)
                self.delta.append([0] * ALPHABET)  # padrao: volta ao estado inicial
                self.out.append(set().union(*(nfa.accepting.get(q, set()) for q in s)))
                queue.append(s)
            return ids[s]

        queue: deque = deque()
        get_id(frozenset({nfa.start}), queue)
        while queue:
            s = queue.popleft()
            sid = ids[s]
            for sym in self.relevant:
                t = frozenset(nfa.step(set(s), sym))
                self.delta[sid][sym] = get_id(t, queue)

    # ---- execucao ---------------------------------------------------
    def scan_chunks(self, chunks: Iterable[bytes]) -> List[Tuple[str, int]]:
        matches: List[Tuple[str, int]] = []
        delta, out, fold = self.delta, self.out, self._fold
        q = 0
        pos = 0
        for chunk in chunks:
            for b in chunk.translate(fold):
                q = delta[q][b]
                if out[q]:
                    for name in sorted(out[q]):
                        matches.append((name, pos))
                pos += 1
        return matches

    def scan_bytes(self, data: bytes) -> List[Tuple[str, int]]:
        return self.scan_chunks([data])

    @property
    def num_states(self) -> int:
        return len(self.delta)

    # ---- apoio ao artigo --------------------------------------------
    def table(self) -> str:
        """Tabela de transicoes legivel (so simbolos relevantes; o resto vai a {0})."""
        def sym(b: int) -> str:
            return chr(b) if chr(b).isprintable() and chr(b) != " " else f"0x{b:02X}"

        head = ["estado", "conjunto do AFN", "final?"] + [sym(b) for b in self.relevant]
        rows = [head]
        for i, s in enumerate(self.subsets):
            rows.append([f"D{i}", "{" + ",".join(f"q{q}" for q in sorted(s)) + "}",
                         ",".join(sorted(self.out[i])) or "-"]
                        + [f"D{self.delta[i][b]}" for b in self.relevant])
        widths = [max(len(r[c]) for r in rows) for c in range(len(head))]
        return "\n".join("  ".join(v.ljust(w) for v, w in zip(r, widths)) for r in rows)


def subset_construction(nfa: NFA) -> SubsetDFA:
    return SubsetDFA(nfa)
