import random

from afd import DFA
from afd.kmp import failure_table, kmp_automaton, kmp_search


def test_tabela_de_falha_classica():
    assert failure_table(b"ababaca") == [0, 0, 1, 2, 3, 0, 1]
    assert failure_table(b"aaaa") == [0, 1, 2, 3]
    assert failure_table(b"abcd") == [0, 0, 0, 0]


def test_busca_basica():
    assert kmp_search(b"abc", b"xxabc") == [4]


def test_sobreposicao():
    assert kmp_search(b"aa", b"aaaa") == [1, 2, 3]


def test_sem_ocorrencia():
    assert kmp_search(b"abc", b"ababab") == []


def test_padrao_vazio():
    import pytest
    with pytest.raises(ValueError):
        kmp_search(b"", b"abc")


def test_automaton_igual_ao_afd_de_um_padrao():
    """A tabela de falha gera exatamente as transicoes de retorno do AFD."""
    for p in [b"abab", b"aaaa", b"abcabd", b"ababaca", b"x"]:
        assert kmp_automaton(p) == DFA({"p": p}).delta


def test_estados_do_afd_de_um_padrao():
    assert DFA({"p": b"abcabd"}).num_states == len(b"abcabd") + 1


def test_equivalencia_aleatoria_com_o_afd():
    rng = random.Random(7)
    for _ in range(300):
        p = bytes(rng.choice(b"ab") for _ in range(rng.randint(1, 5)))
        data = bytes(rng.choice(b"abc") for _ in range(rng.randint(0, 40)))
        esperado = [pos for _, pos in DFA({"p": p}).scan_bytes(data)]
        assert kmp_search(p, data) == esperado
