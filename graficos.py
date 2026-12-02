"""Gera os graficos do artigo a partir de resultados/*.json (um arquivo por maquina).

Uso:  python graficos.py            ->  docs/graficos/*.png
Requer: pip install matplotlib
"""
import glob
import json
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

SAIDA = os.path.join("docs", "graficos")
CORES = ["#2a6fdb", "#e0701b", "#2a9d8f", "#9b5de5", "#c1121f", "#6c757d"]
plt.rcParams.update({
    "figure.figsize": (7, 4.2), "figure.dpi": 150, "axes.spines.top": False,
    "axes.spines.right": False, "axes.grid": True, "grid.alpha": 0.25,
    "axes.titlesize": 12, "axes.titleweight": "bold", "font.size": 10,
})


def carregar():
    return [json.load(open(a, encoding="utf-8")) for a in sorted(glob.glob("resultados/*.json"))]


def rotulo(r):
    return f"{r['nome']} (Py {r['maquina']['python']})"


def salvar(fig, nome):
    os.makedirs(SAIDA, exist_ok=True)
    caminho = os.path.join(SAIDA, nome)
    fig.tight_layout()
    fig.savefig(caminho)
    plt.close(fig)
    print("gerado:", caminho)


def estados_x_padroes(rs):
    d = rs[0]["estados_x_assinaturas"]["padroes_sinteticos_8_bytes"]
    x = [p["padroes"] for p in d]
    fig, ax = plt.subplots()
    ax.plot(x, [p["estados"] for p in d], "o-", color=CORES[0], label="estados do AFD")
    ax.plot(x, [8 * n + 1 for n in x], "--", color=CORES[5], label="limite: 8·N + 1 (sem prefixos comuns)")
    ax.set(xlabel="número de padrões (8 bytes cada)", ylabel="estados do AFD",
           title="Estados × número de padrões")
    ax.legend(frameon=False)
    salvar(fig, "estados_x_padroes.png")


def estados_x_assinaturas(rs):
    d = rs[0]["estados_x_assinaturas"]["assinaturas_reais"]
    fig, ax = plt.subplots()
    ax.plot([p["assinaturas"] for p in d], [p["estados"] for p in d], "o-", color=CORES[0])
    ax.set(xlabel="número de assinaturas reais", ylabel="estados do AFD",
           title="Estados × assinaturas do projeto")
    salvar(fig, "estados_x_assinaturas.png")


def tempo_x_tamanho(rs):
    fig, ax = plt.subplots()
    for i, r in enumerate(rs):
        d = r["tempo_x_tamanho"]
        ax.plot([p["tamanho_mb"] for p in d], [p["tempo_s"] for p in d], "o-",
                color=CORES[i % len(CORES)], label=rotulo(r))
    ax.set(xlabel="tamanho do arquivo (MB)", ylabel="tempo de varredura (s)",
           title="Tempo × tamanho do arquivo")
    ax.set_ylim(bottom=0)
    ax.legend(frameon=False)
    salvar(fig, "tempo_x_tamanho.png")


def vazao(rs):
    tamanhos = [p["tamanho_mb"] for p in rs[0]["tempo_x_tamanho"]]
    n = len(rs)
    larg = 0.8 / n
    fig, ax = plt.subplots()
    for i, r in enumerate(rs):
        v = [p["mb_por_s"] for p in r["tempo_x_tamanho"]]
        pos = [j + (i - (n - 1) / 2) * larg for j in range(len(tamanhos))]
        ax.bar(pos, v, larg, color=CORES[i % len(CORES)], label=rotulo(r))
    ax.set_xticks(range(len(tamanhos)), [f"{t} MB" for t in tamanhos])
    ax.set(ylabel="vazão (MB/s)", title="Vazão da varredura (constante = O(n))")
    ax.legend(frameon=False)
    salvar(fig, "vazao.png")


def tempo_construcao(rs):
    fig, ax = plt.subplots()
    for i, r in enumerate(rs):
        d = r["estados_x_assinaturas"]["padroes_sinteticos_8_bytes"]
        ax.plot([p["padroes"] for p in d], [p["tempo_construcao_s"] for p in d], "o-",
                color=CORES[i % len(CORES)], label=rotulo(r))
    ax.set(xlabel="número de padrões (8 bytes cada)", ylabel="tempo de construção (s)",
           title="Tempo de construção do AFD × número de padrões", xscale="log", yscale="log")
    ax.legend(frameon=False)
    salvar(fig, "tempo_construcao.png")


def afn_x_afd(rs):
    d = rs[0]["afn_x_afd"]
    x = range(len(d))
    larg = 0.27
    fig, ax = plt.subplots()
    ax.bar([i - larg for i in x], [p["estados_afn"] for p in d], larg, color=CORES[1], label="AFN")
    ax.bar(list(x), [p["estados_afd_subconjuntos"] for p in d], larg, color=CORES[0],
           label="AFD (subconjuntos)")
    ax.bar([i + larg for i in x], [p["estados_afd_direto"] for p in d], larg, color=CORES[2],
           label="AFD (direto)")
    ax.set_xticks(list(x), [str(p["padroes"]) for p in d])
    ax.set(xlabel="número de padrões", ylabel="estados", title="AFN × AFD: número de estados")
    ax.legend(frameon=False)
    salvar(fig, "afn_x_afd.png")


def main() -> int:
    rs = carregar()
    if not rs:
        print("Nenhum arquivo em resultados/. Rode antes: python bench.py --nome seunome")
        return 2
    estados_x_padroes(rs)
    estados_x_assinaturas(rs)
    tempo_x_tamanho(rs)
    vazao(rs)
    tempo_construcao(rs)
    afn_x_afd(rs)
    return 0


if __name__ == "__main__":
    sys.exit(main())
