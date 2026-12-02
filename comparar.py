"""Cruza os resultados de resultados/*.json (um por maquina) gerados pelo bench.py.

Uso:  python comparar.py
Separa o que DEVE ser igual em todas as maquinas (estados, deteccoes) do que varia (tempo).
"""
import glob
import json
import sys


def carregar():
    arqs = sorted(glob.glob("resultados/*.json"))
    return [json.load(open(a, encoding="utf-8")) for a in arqs]


def linha(cols, larguras):
    return "  ".join(str(c).ljust(w) for c, w in zip(cols, larguras))


def tabela(cabecalho, linhas):
    todas = [cabecalho] + linhas
    larg = [max(len(str(r[i])) for r in todas) for i in range(len(cabecalho))]
    print(linha(cabecalho, larg))
    print(linha(["-" * w for w in larg], larg))
    for r in linhas:
        print(linha(r, larg))


def main() -> int:
    rs = carregar()
    if len(rs) < 2:
        print("Preciso de pelo menos 2 arquivos em resultados/ (um por maquina).")
        return 2
    nomes = [r["nome"] for r in rs]
    divergencias = 0

    print("== Maquinas ==")
    tabela(["nome", "CPU", "nucleos", "RAM(GB)", "Python", "SO"],
           [[r["nome"], r["maquina"]["cpu"], r["maquina"]["nucleos"], r["maquina"]["ram_gb"],
             r["maquina"]["python"], r["maquina"]["so"]] for r in rs])

    print("\n== Testes (pytest) ==")
    tabela(["nome", "passaram", "falharam", "resumo"],
           [[r["nome"], r.get("testes", {}).get("passaram", "-"),
             r.get("testes", {}).get("falharam", "-"), r.get("testes", {}).get("resumo", "nao rodou")]
            for r in rs])

    print("\n== Deve ser IGUAL em todas as maquinas ==")
    checks = {
        "estados (assinaturas reais)": [[(x["assinaturas"], x["estados"]) for x in
                                         r["estados_x_assinaturas"]["assinaturas_reais"]] for r in rs],
        "estados (padroes sinteticos)": [[(x["padroes"], x["estados"]) for x in
                                          r["estados_x_assinaturas"]["padroes_sinteticos_8_bytes"]]
                                         for r in rs],
        "AFN x AFD (estados)": [[(x["padroes"], x["estados_afn"], x["estados_afd_subconjuntos"],
                                  x["estados_afd_direto"]) for x in r["afn_x_afd"]] for r in rs],
        "deteccoes (matches por tamanho)": [[(x["tamanho_mb"], x["checksum_matches"], x["suspeito"])
                                             for x in r["tempo_x_tamanho"]] for r in rs],
    }
    for nome, vals in checks.items():
        ok = all(v == vals[0] for v in vals)
        divergencias += 0 if ok else 1
        print(f"  [{'OK ' if ok else 'DIVERGE'}] {nome}")

    print("\n== Varia com a maquina: tempo de varredura (s) ==")
    tamanhos = [x["tamanho_mb"] for x in rs[0]["tempo_x_tamanho"]]
    tabela(["MB"] + nomes,
           [[mb] + [f"{[x for x in r['tempo_x_tamanho'] if x['tamanho_mb'] == mb][0]['tempo_s']:.3f}"
                    for r in rs] for mb in tamanhos])

    print("\n== Varia com a maquina: vazao (MB/s) ==")
    tabela(["MB"] + nomes,
           [[mb] + [[x for x in r["tempo_x_tamanho"] if x["tamanho_mb"] == mb][0]["mb_por_s"]
                    for r in rs] for mb in tamanhos])

    print("\n== Estados x padroes sinteticos (igual em todas) ==")
    tabela(["padroes", "estados"],
           [[x["padroes"], x["estados"]] for x in
            rs[0]["estados_x_assinaturas"]["padroes_sinteticos_8_bytes"]])

    print("\n== AFN x AFD (igual em todas) ==")
    tabela(["padroes", "AFN", "AFD subconjuntos", "AFD direto"],
           [[x["padroes"], x["estados_afn"], x["estados_afd_subconjuntos"], x["estados_afd_direto"]]
            for x in rs[0]["afn_x_afd"]])

    print("\nConclusao:", "resultados deterministicos CONFEREM entre as maquinas."
          if divergencias == 0 else f"{divergencias} divergencia(s) - investigar.")
    return 0 if divergencias == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
