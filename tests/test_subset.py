import random

from afd import DFA
from afd.nfa import NFA
from afd.subset import subset_construction

PATS = {"he": b"he", "she": b"she", "his": b"his", "hers": b"hers"}


def test_exemplo_classico():
    d = subset_construction(NFA(PATS))
    assert sorted(n for n, _ in d.scan_bytes(b"ushers")) == ["he", "hers", "she"]


def test_estado_inicial_e_q0():
    d = subset_construction(NFA(PATS))
    assert d.subsets[0] == frozenset({0})


def test_afd_total():
    d = subset_construction(NFA(PATS))
    n = d.num_states
    assert all(0 <= t < n for row in d.delta for t in row)


def test_estados_finais():
    d = subset_construction(NFA(PATS))
    # o estado alcancado depois de "she" contem o final de 'she' e o de 'he' (sufixo)
    q = 0
    for b in b"she":
        q = d.delta[q][b]
    assert d.out[q] == {"she", "he"}


def test_so_conjuntos_alcancaveis():
    nfa = NFA(PATS)
    d = subset_construction(nfa)
    assert d.num_states < 2 ** nfa.num_states  # nao gera os 2^|Q| subconjuntos


def test_mesmo_numero_de_estados_que_a_construcao_direta():
    """Resultado importante para o artigo: subconjuntos e Aho-Corasick geram o mesmo AFD."""
    for pats in [PATS, {"aa": b"aa"}, {"a": b"a", "ab": b"ab", "abc": b"abc"},
                 {"x": b"powershell", "y": b"shell"}]:
        assert subset_construction(NFA(pats)).num_states == DFA(pats).num_states


def test_equivalencia_aleatoria():
    rng = random.Random(42)
    for _ in range(200):
        pats = {f"p{i}": bytes(rng.choice(b"abc") for _ in range(rng.randint(1, 4)))
                for i in range(rng.randint(1, 5))}
        nfa, dfa, sub = NFA(pats), DFA(pats), None
        sub = subset_construction(nfa)
        for _ in range(5):
            data = bytes(rng.choice(b"abcx") for _ in range(rng.randint(0, 30)))
            esperado = dfa.scan_bytes(data)
            assert sub.scan_bytes(data) == esperado
            assert nfa.scan_bytes(data) == esperado


def test_ignore_case():
    d = subset_construction(NFA({"p": b"PowerShell"}, ignore_case=True))
    assert d.scan_bytes(b"POWERSHELL") and d.scan_bytes(b"powershell")


def test_chunks():
    d = subset_construction(NFA({"abc": b"abc"}))
    assert d.scan_chunks([b"xa", b"bc"]) == [("abc", 3)]


def test_table_legivel():
    t = subset_construction(NFA({"ab": b"ab"})).table()
    assert "D0" in t and "{q0}" in t
