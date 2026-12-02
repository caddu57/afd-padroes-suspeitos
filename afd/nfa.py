"""AFN (Automato Finito Nao Deterministico) para busca de padroes.

Definicao formal:  N = (Q, Sigma, delta, q0, F)
  Q      = estados: q0 (inicial) + um estado por posicao de cada padrao
  Sigma  = {0..255} (bytes)
  delta  = Q x Sigma -> P(Q)   (conjunto de estados possiveis)
  q0     = 0, com laco em todos os simbolos (le qualquer coisa antes do padrao)
  F      = estados em que um padrao termina

Construcao: para cada padrao p = p1 p2 ... pk, cria-se uma cadeia
    q0 --p1--> s1 --p2--> s2 ... --pk--> sk   (sk em F)
O nao determinismo vem do laco de q0: ao ler p1, o AFN vai para q0 E para s1.

Este AFN nao usa transicoes-epsilon. A estrutura (delta como dict de conjuntos)
foi pensada para a construcao de subconjuntos da T04 (AFN -> AFD).
"""
from typing import Dict, Iterable, List, Set, Tuple

ALPHABET = 256


def _fold_table(ignore_case: bool) -> bytes:
    if not ignore_case:
        return bytes(range(256))
    return bytes(b + 32 if 65 <= b <= 90 else b for b in range(256))


class NFA:
    def __init__(self, patterns: Dict[str, bytes], ignore_case: bool = False):
        self.ignore_case = ignore_case
        self._fold = _fold_table(ignore_case)
        self.start = 0
        # delta[q][simbolo] = conjunto de destinos (so guarda transicoes existentes)
        self.delta: List[Dict[int, Set[int]]] = [{}]
        self.accepting: Dict[int, Set[str]] = {}  # estado final -> nomes dos padroes
        self._build(patterns)

    def _new_state(self) -> int:
        self.delta.append({})
        return len(self.delta) - 1

    def _add(self, q: int, sym: int, dest: int) -> None:
        self.delta[q].setdefault(sym, set()).add(dest)

    def _build(self, patterns: Dict[str, bytes]) -> None:
        # laco do estado inicial: le qualquer byte e continua em q0
        for sym in range(ALPHABET):
            self._add(self.start, sym, self.start)
        for name, pat in patterns.items():
            if not pat:
                raise ValueError(f"padrao vazio: {name}")
            q = self.start
            for sym in pat.translate(self._fold):
                nxt = self._new_state()
                self._add(q, sym, nxt)
                q = nxt
            self.accepting.setdefault(q, set()).add(name)

    # ---- execucao ---------------------------------------------------
    def step(self, states: Set[int], sym: int) -> Set[int]:
        """delta estendido a um conjunto de estados."""
        nxt: Set[int] = set()
        for q in states:
            nxt |= self.delta[q].get(sym, set())
        return nxt

    def scan_chunks(self, chunks: Iterable[bytes]) -> List[Tuple[str, int]]:
        """Simula o AFN mantendo o conjunto de estados ativos.
        Retorna (nome, offset_do_ultimo_byte), como o DFA."""
        matches: List[Tuple[str, int]] = []
        states: Set[int] = {self.start}
        pos = 0
        for chunk in chunks:
            for sym in chunk.translate(self._fold):
                states = self.step(states, sym)
                for q in states:
                    for name in self.accepting.get(q, ()):
                        matches.append((name, pos))
                pos += 1
        matches.sort(key=lambda m: (m[1], m[0]))
        return matches

    def scan_bytes(self, data: bytes) -> List[Tuple[str, int]]:
        return self.scan_chunks([data])

    @property
    def num_states(self) -> int:
        return len(self.delta)
