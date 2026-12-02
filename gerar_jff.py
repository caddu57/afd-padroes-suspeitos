"""T09: gera o AFD pequeno em formato JFLAP (.jff) e os casos de teste para conferir.

Uso:  python gerar_jff.py
Cria em docs/jflap/:
  afd_pequeno.jff          AFD detector (aceita se a entrada TERMINA em um padrao)
  afd_pequeno_contem.jff   AFD de linguagem (aceita se a entrada CONTEM algum padrao)
  casos_de_teste.md        entradas, resultado esperado e caminho de estados (do codigo)

O alfabeto e {h,e,s,i,r,x}; 'x' representa "qualquer outro simbolo" (ex.: a letra u).
Padroes: he, she, his, hers.
"""
import os
import xml.etree.ElementTree as ET

from afd.dfa import DFA

PADROES = ["he", "she", "his", "hers"]
ALFABETO = ["h", "e", "s", "i", "r", "x"]   # x = qualquer outro simbolo
SAIDA = os.path.join("docs", "jflap")

CASOS = ["", "x", "h", "he", "hi", "his", "she", "hers", "xshers", "hershe", "hish",
         "shes", "xxxx", "hisxhe", "hhhers"]


def passo(dfa: DFA, q: int, simbolo: str) -> int:
    b = ord("x") if simbolo == "x" else ord(simbolo)   # 'x' nao aparece em nenhum padrao
    return dfa.delta[q][b]


def construir(dfa: DFA, contem: bool):
    """Devolve (n_estados, finais, transicoes[(origem, destino, simbolo)], profundidade)."""
    n = dfa.num_states
    finais = {q for q in range(n) if dfa.out[q]}
    trans = []
    if not contem:
        for q in range(n):
            for a in ALFABETO:
                trans.append((q, passo(dfa, q, a), a))
        return n, finais, trans, list(dfa.depth)
    # linguagem "contem": todo destino final vira o sorvedouro de aceitacao F (absorvente)
    F = n
    for q in range(n):
        for a in ALFABETO:
            t = passo(dfa, q, a)
            trans.append((q, F if t in finais else t, a))
    for a in ALFABETO:
        trans.append((F, F, a))
    return n + 1, {F}, trans, list(dfa.depth) + [max(dfa.depth) + 1]


def escrever_jff(caminho: str, n, finais, trans, prof) -> None:
    raiz = ET.Element("structure")
    ET.SubElement(raiz, "type").text = "fa"
    auto = ET.SubElement(raiz, "automaton")
    contagem = {}
    for q in range(n):
        d = prof[q]
        i = contagem.get(d, 0)
        contagem[d] = i + 1
        st = ET.SubElement(auto, "state", id=str(q), name=f"q{q}")
        ET.SubElement(st, "x").text = str(90 + 150 * d)
        ET.SubElement(st, "y").text = str(90 + 110 * i)
        if q == 0:
            ET.SubElement(st, "initial")
        if q in finais:
            ET.SubElement(st, "final")
    for o, d, a in trans:
        t = ET.SubElement(auto, "transition")
        ET.SubElement(t, "from").text = str(o)
        ET.SubElement(t, "to").text = str(d)
        ET.SubElement(t, "read").text = a
    ET.indent(raiz)
    xml = ET.tostring(raiz, encoding="unicode")
    with open(caminho, "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="UTF-8" standalone="no"?>\n'
                "<!--Gerado pelo projeto AFD (compativel com JFLAP 7)-->\n" + xml + "\n")


def simular_jff(caminho: str, entrada: str):
    """Le o .jff de volta e simula, como o JFLAP faria (confere o arquivo gerado)."""
    auto = ET.parse(caminho).getroot().find("automaton")
    ini = int(next(s.get("id") for s in auto.findall("state") if s.find("initial") is not None))
    fin = {int(s.get("id")) for s in auto.findall("state") if s.find("final") is not None}
    d = {(int(t.find("from").text), t.find("read").text): int(t.find("to").text)
         for t in auto.findall("transition")}
    q, caminho_q = ini, [ini]
    for c in entrada:
        q = d[(q, c)]
        caminho_q.append(q)
    return q in fin, caminho_q


def main() -> None:
    os.makedirs(SAIDA, exist_ok=True)
    dfa = DFA({p: p.encode() for p in PADROES})
    arqs = {"detector": os.path.join(SAIDA, "afd_pequeno.jff"),
            "contem": os.path.join(SAIDA, "afd_pequeno_contem.jff")}
    modelos = {}
    for nome, contem in (("detector", False), ("contem", True)):
        n, fin, trans, prof = construir(dfa, contem)
        escrever_jff(arqs[nome], n, fin, trans, prof)
        modelos[nome] = n
        print(f"gerado: {arqs[nome]} ({n} estados)")

    linhas = ["# Casos de teste para a T09 (JFLAP)", "",
              f"Padroes: {', '.join(PADROES)}. Alfabeto: h, e, s, i, r, x (x = qualquer outro simbolo).", "",
              "No JFLAP: abra o `.jff`, va em **Input → Multiple Run**, cole as entradas da coluna "
              "*Entrada* e compare *Accept/Reject* e o caminho de estados com as colunas abaixo. "
              "Entrada vazia = deixe a linha em branco.", "",
              "## 1. `afd_pequeno.jff` (detector: aceita se a entrada TERMINA em um padrao)", "",
              "| Entrada | Esperado | Caminho de estados (do codigo) |", "|---|---|---|"]
    for e in CASOS:
        ok, cam = simular_jff(arqs["detector"], e)
        # confere com o AFD do codigo
        q = 0
        for c in e:
            q = passo(dfa, q, c)
        assert ok == bool(dfa.out[q]), e
        linhas.append(f"| `{e or '(vazia)'}` | {'Accept' if ok else 'Reject'} | "
                      + " → ".join(f"q{x}" for x in cam) + " |")
    linhas += ["", "## 2. `afd_pequeno_contem.jff` (linguagem: aceita se a entrada CONTEM um padrao)", "",
               "Os estados finais do detector viram um unico estado absorvente de aceitacao "
               f"(q{modelos['contem'] - 1}). Linguagem: L = Σ* (he | she | his | hers) Σ*.", "",
               "| Entrada | Esperado | Caminho de estados (do codigo) |", "|---|---|---|"]
    for e in CASOS:
        ok, cam = simular_jff(arqs["contem"], e)
        esperado = any(p in e for p in PADROES)
        assert ok == esperado, e
        linhas.append(f"| `{e or '(vazia)'}` | {'Accept' if ok else 'Reject'} | "
                      + " → ".join(f"q{x}" for x in cam) + " |")
    caminho_md = os.path.join(SAIDA, "casos_de_teste.md")
    with open(caminho_md, "w", encoding="utf-8") as f:
        f.write("\n".join(linhas) + "\n")
    print(f"gerado: {caminho_md}")


if __name__ == "__main__":
    main()
