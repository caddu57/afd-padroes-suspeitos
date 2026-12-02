"""KMP (Knuth-Morris-Pratt) para UM padrao, e sua ligacao com o AFD.

Resultado teorico (usado no artigo):
  a tabela de falha do KMP e exatamente o que gera as TRANSICOES DE RETORNO
  do AFD de um unico padrao. O KMP "calcula o retorno na hora" (um laco while a
  cada byte), enquanto o AFD o "pre-calcula" na tabela delta. Mesma linguagem,
  mesma complexidade O(n); o AFD faz 1 transicao por byte, sem laco interno.

  `kmp_automaton` constroi o AFD a partir da tabela de falha, e os testes
  confirmam que ele e identico ao AFD do `dfa.py` para um padrao.
"""
import sys
import time
from typing import List

from .dfa import ALPHABET, DFA


def failure_table(p: bytes) -> List[int]:
    """pi[i] = tamanho do maior prefixo proprio de p[:i+1] que tambem e sufixo."""
    pi = [0] * len(p)
    k = 0
    for i in range(1, len(p)):
        while k > 0 and p[i] != p[k]:
            k = pi[k - 1]
        if p[i] == p[k]:
            k += 1
        pi[i] = k
    return pi


def kmp_search(p: bytes, data: bytes) -> List[int]:
    """Offsets do ULTIMO byte de cada ocorrencia (mesma convencao do scanner)."""
    if not p:
        raise ValueError("padrao vazio")
    pi = failure_table(p)
    out: List[int] = []
    k = 0
    for i, b in enumerate(data):
        while k > 0 and b != p[k]:
            k = pi[k - 1]          # <- o "retorno" que o AFD pre-calcula
        if b == p[k]:
            k += 1
        if k == len(p):
            out.append(i)
            k = pi[k - 1]
    return out


def kmp_automaton(p: bytes) -> List[List[int]]:
    """AFD do padrao construido a partir da tabela de falha: delta[estado][byte]."""
    m = len(p)
    pi = failure_table(p)
    delta = [[0] * ALPHABET for _ in range(m + 1)]
    for s in range(m + 1):
        for c in range(ALPHABET):
            if s < m and p[s] == c:
                delta[s][c] = s + 1
            elif s == 0:
                delta[s][c] = 0
            else:
                delta[s][c] = delta[pi[s - 1]][c]   # retorno via tabela de falha
    return delta


def compare(p: bytes, size: int = 2_000_000) -> None:
    """Compara KMP x AFD (mesmo padrao, mesmo texto): resultado e tempo."""
    data = (b"abcab" * (size // 5))[:size] + p + b"xyz"
    dfa = DFA({"p": p})

    t = time.perf_counter(); r_kmp = kmp_search(p, data); t_kmp = time.perf_counter() - t
    t = time.perf_counter(); r_dfa = [pos for _, pos in dfa.scan_bytes(data)]; t_dfa = time.perf_counter() - t

    print(f"padrao={p!r} texto={len(data):,} bytes")
    print(f"KMP: {len(r_kmp)} ocorrencias em {t_kmp:.3f}s | AFD: {len(r_dfa)} ocorrencias em {t_dfa:.3f}s")
    print(f"mesmo resultado: {r_kmp == r_dfa}  |  estados do AFD: {dfa.num_states} (= tamanho do padrao + 1)")


if __name__ == "__main__":
    compare(sys.argv[1].encode() if len(sys.argv) > 1 else b"abcabd")
