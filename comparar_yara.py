"""Compara o AFD do projeto com o YARA, usado como referencia (issue #11, T11).

Uso (na raiz do projeto, com o venv ativo):
    pip install yara-python
    python comparar_yara.py --nome seunome

Compara, sobre os mesmos dados:
  - deteccoes: cada par (assinatura, offset do ultimo byte) e o veredito
  - tempo de varredura em memoria

Gera resultados/yara/<nome>.json. Fica em subpasta para nao ser lido pelo
comparar.py e pelo graficos.py, que carregam resultados/*.json.
"""
import argparse
import json
import os
import random
import sys
from datetime import datetime

try:
    import yara
except ImportError:
    sys.exit("yara-python nao instalado. Rode: pip install yara-python")

from afd.scanner import Scanner
from afd.signatures import SIGNATURES, WEAK_THRESHOLD
from bench import EICAR, SEED, TAMANHOS_MB, info_maquina, mediana


def literal_yara(padrao: bytes) -> str:
    """Escreve os bytes como uma string de texto do YARA."""
    partes = []
    for b in padrao:
        if 32 <= b < 127 and chr(b) not in '"\\':
            partes.append(chr(b))
        else:
            partes.append(f"\\x{b:02x}")
    return '"' + "".join(partes) + '"'


def gerar_regras() -> str:
    """Uma regra por assinatura. O nome da regra (s0, s1...) indica o indice."""
    regras = []
    for i, s in enumerate(SIGNATURES):
        nocase = " nocase" if s.nocase else ""
        regras.append(f"rule s{i} {{\n  strings:\n    $a = {literal_yara(s.pattern)}{nocase}\n"
                      "  condition:\n    $a\n}")
    return "\n\n".join(regras)


def deteccoes_yara(regras, dados: bytes) -> set:
    achados = set()
    for m in regras.match(data=dados):
        s = SIGNATURES[int(m.rule[1:])]
        for texto in m.strings:
            for inst in texto.instances:
                # YARA informa o inicio; o AFD informa o ultimo byte
                achados.add((s.name, inst.offset + len(s.pattern) - 1))
    return achados


def veredito(achados: set) -> bool:
    fortes = {s.name for s in SIGNATURES if s.strong}
    nomes = {n for n, _ in achados}
    return bool(nomes & fortes) or len(nomes - fortes) >= WEAK_THRESHOLD


def casos_de_deteccao() -> dict:
    """Entradas para conferir as deteccoes (inclui as amostras, se existirem)."""
    todas = b" | ".join(s.pattern for s in SIGNATURES)
    casos = {
        "todas_as_assinaturas": todas,
        "maiusculas_e_minusculas": todas.swapcase(),
        "repetidas": (todas + b"\n") * 3,
        "limpo": b"echo ola mundo\r\npause\r\n",
    }
    if os.path.isdir("samples"):
        for nome in sorted(os.listdir("samples")):
            if nome.endswith((".bat", ".vbs", ".exe", ".bin")):
                with open(os.path.join("samples", nome), "rb") as f:
                    casos[f"samples/{nome}"] = f.read()
    return casos


def dados_de_tempo(mb: int) -> bytes:
    """Mesmos dados do bench.py: bytes aleatorios com um EICAR no meio."""
    dados = bytearray(random.Random(SEED).randbytes(mb * 1024 * 1024))
    meio = len(dados) // 2
    dados[meio:meio + len(EICAR)] = EICAR
    return bytes(dados)


def comparar(scanner, regras, nome: str, dados: bytes) -> dict:
    rel = scanner.scan_bytes(dados)
    afd = {(n, p) for n, p in rel.matches}
    ref = deteccoes_yara(regras, dados)
    return {"caso": nome, "deteccoes_afd": len(afd), "deteccoes_yara": len(ref),
            "suspeito_afd": rel.suspicious, "suspeito_yara": veredito(ref),
            "iguais": afd == ref and rel.suspicious == veredito(ref),
            "so_afd": sorted(afd - ref), "so_yara": sorted(ref - afd)}


def main() -> int:
    ap = argparse.ArgumentParser(description="Compara o AFD com o YARA.")
    ap.add_argument("--nome", required=True, help="identificador de quem roda")
    ap.add_argument("--repeticoes", type=int, default=5, help="repeticoes por medicao (mediana)")
    ap.add_argument("--tamanhos", type=int, nargs="+", default=TAMANHOS_MB, help="tamanhos em MB")
    args = ap.parse_args()

    fonte = gerar_regras()
    regras = yara.compile(source=fonte)
    scanner = Scanner()

    res = {"nome": args.nome, "data": datetime.now().isoformat(timespec="seconds"),
           "semente": SEED, "repeticoes": args.repeticoes, "maquina": info_maquina(),
           "yara": yara.__version__,
           "construcao_s": {"afd": mediana(Scanner, args.repeticoes),
                            "yara": mediana(lambda: yara.compile(source=fonte), args.repeticoes)},
           "deteccoes": [comparar(scanner, regras, n, d) for n, d in casos_de_deteccao().items()],
           "tempo_x_tamanho": []}

    print(f"== AFD x YARA {yara.__version__} ({args.nome}) ==\n")
    print("Deteccoes:")
    for r in res["deteccoes"]:
        print(f"  {r['caso']:<32} AFD={r['deteccoes_afd']:>3} YARA={r['deteccoes_yara']:>3} "
              f"{'iguais' if r['iguais'] else 'DIVERGEM'}")

    print("\n| MB | AFD (s) | YARA (s) | AFD (MB/s) | YARA (MB/s) | AFD/YARA | iguais |")
    print("|---:|---:|---:|---:|---:|---:|:---:|")
    for mb in args.tamanhos:
        dados = dados_de_tempo(mb)
        conf = comparar(scanner, regras, f"{mb} MB", dados)
        t_afd = mediana(lambda: scanner.scan_bytes(dados), args.repeticoes)
        t_yara = mediana(lambda: regras.match(data=dados), args.repeticoes)
        res["tempo_x_tamanho"].append({"tamanho_mb": mb, "afd_s": t_afd, "yara_s": t_yara,
                                       "iguais": conf["iguais"]})
        print(f"| {mb} | {t_afd:.4f} | {t_yara:.4f} | {mb / t_afd:.1f} | {mb / t_yara:.1f} "
              f"| {t_afd / t_yara:.1f}x | {'sim' if conf['iguais'] else 'NAO'} |")

    os.makedirs(os.path.join("resultados", "yara"), exist_ok=True)
    caminho = os.path.join("resultados", "yara", f"{args.nome}.json")
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump(res, f, indent=2, ensure_ascii=False)
    print(f"\nResultado salvo em {caminho}")

    ok = all(r["iguais"] for r in res["deteccoes"] + res["tempo_x_tamanho"])
    print("Conclusao:", "AFD e YARA concordam." if ok else "ATENCAO: ha divergencias.")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())