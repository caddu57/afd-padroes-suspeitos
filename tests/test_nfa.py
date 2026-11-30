from afd import DFA
from afd.nfa import NFA


def test_exemplo_classico():
    nfa = NFA({"he": b"he", "she": b"she", "his": b"his", "hers": b"hers"})
    nomes = sorted(n for n, _ in nfa.scan_bytes(b"ushers"))
    assert nomes == ["he", "hers", "she"]


def test_sobreposicao():
    assert len(NFA({"aa": b"aa"}).scan_bytes(b"aaaa")) == 3


def test_offset():
    assert NFA({"abc": b"abc"}).scan_bytes(b"xxabc") == [("abc", 4)]


def test_nao_determinismo():
    # ao ler 'a' o AFN fica em q0 E avanca na cadeia: conjunto com 2 estados
    nfa = NFA({"ab": b"ab"})
    assert len(nfa.step({nfa.start}, ord("a"))) == 2


def test_ignore_case():
    nfa = NFA({"p": b"PowerShell"}, ignore_case=True)
    assert nfa.scan_bytes(b"POWERSHELL") and nfa.scan_bytes(b"powershell")


def test_padrao_atravessa_chunks():
    assert NFA({"abc": b"abc"}).scan_chunks([b"xa", b"bc"]) == [("abc", 3)]


def test_sem_ocorrencia():
    assert NFA({"abc": b"abc"}).scan_bytes(b"ababab") == []


def test_padrao_vazio():
    import pytest
    with pytest.raises(ValueError):
        NFA({"x": b""})


def test_num_estados():
    # q0 + 1 estado por byte de cada padrao (sem compartilhar prefixos)
    assert NFA({"ab": b"ab", "ac": b"ac"}).num_states == 1 + 2 + 2


def test_equivale_ao_afd():
    pats = {"he": b"he", "she": b"she", "his": b"his", "hers": b"hers", "aa": b"aa"}
    nfa, dfa = NFA(pats), DFA(pats)
    for data in [b"ushers", b"aaaa", b"hishers", b"", b"xyz", b"shehishers aaa"]:
        assert nfa.scan_bytes(data) == dfa.scan_bytes(data)
