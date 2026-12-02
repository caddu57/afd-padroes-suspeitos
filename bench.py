"""Testes e medicoes REPRODUTIVEIS: cada pessoa roda na sua maquina e depois cruzamos.

Uso (na raiz do projeto, com o venv ativo):
    python bench.py --nome ediene --com-testes
    python bench.py --nome cadu   --com-testes

Gera resultados/<nome>.json com:
  - dados da maquina (SO, CPU, RAM, versao do Python)
  - resultado da suite pytest (--com-testes)
  - estados x assinaturas        (deterministico: tem que ser IGUAL em todas as maquinas)
  - AFN x AFD (subconjuntos)     (deterministico)
  - tempo x tamanho do arquivo   (varia com a maquina; os MATCHES tem que ser iguais)

Entradas sao geradas com semente fixa (SEED), entao todo mundo mede exatamente o mesmo.
Depois: python comparar.py
"""
import argparse
import hashlib
import json
import os
import platform
import random
import re
import statistics
import subprocess
import sys
import time
from datetime import datetime

from afd.dfa import DFA
from afd.nfa import NFA
from afd.scanner import Scanner
from afd.signatures import SIGNATURES
from afd.subset import subset_construction

SEED = 2026
TAMANHOS_MB = [1, 2, 4, 8]
N_SINTETICOS = [10, 50, 100, 500, 1000]
N_AFN_AFD = [5, 10, 20, 50]
EICAR = (b"X5O!P%@AP[4\\PZX54(P^)7CC)7}$" + b"EICAR-STANDARD-" + b"ANTIVIRUS-TEST-FILE!$H+H*")


def info_maquina() -> dict:
    cpu = platform.processor() or platform.machine()
    ram_gb = None
    try:
        with open("/proc/cpuinfo", encoding="utf-8") as f:
            for linha in f:
                if linha.startswith("model name"):
                    cpu = linha.split(":", 1)[1].strip()
                    break
        with open("/proc/meminfo", encoding="utf-8") as f:
            ram_gb = round(int(f.readline().split()[1]) / 1024 / 1024, 1)
    except OSError:
        pass
    return {
        "so": platform.platform(),
        "cpu": cpu,
        "nucleos": os.cpu_count(),
        "ram_gb": ram_gb,
        "python": platform.python_version(),
        "implementacao": platform.python_implementation(),
    }


def mediana(fn, repeticoes: int) -> float:
    tempos = []
    for _ in range(repeticoes):
        t = time.perf_counter()
        fn()
        tempos.append(time.perf_counter() - t)
    return statistics.median(tempos)


def padroes_aleatorios(n: int, tamanho: int = 8) -> dict:
    rng = random.Random(SEED + n)
    return {f"p{i}": bytes(rng.randrange(256) for _ in range(tamanho)) for i in range(n)}


def rodar_testes() -> dict:
    p = subprocess.run([sys.executable, "-m", "pytest", "-q", "--tb=short"],
                       capture_output=True, text=True)
    linhas = [l for l in p.stdout.strip().splitlines() if l.strip()]
    resumo = linhas[-1] if linhas else ""
    passou = re.search(r"(\d+) passed", resumo)
    falhou = re.search(r"(\d+) failed", resumo)
    return {"codigo_saida": p.returncode, "resumo": resumo,
            "passaram": int(passou.group(1)) if passou else 0,
            "falharam": int(falhou.group(1)) if falhou else 0}


def estados_x_assinaturas(rep: int) -> dict:
    reais = []
    for k in range(1, len(SIGNATURES) + 1):
        pats = {s.name: s.pattern for s in SIGNATURES[:k]}
        dfa = DFA(pats, ignore_case=True)
        t = mediana(lambda: DFA(pats, ignore_case=True), rep)
        reais.append({"assinaturas": k, "estados": dfa.num_states, "tempo_construcao_s": t})
    sinteticas = []
    for n in N_SINTETICOS:
        pats = padroes_aleatorios(n)
        dfa = DFA(pats)
        t = mediana(lambda: DFA(pats), max(1, rep // 2))
        sinteticas.append({"padroes": n, "estados": dfa.num_states, "tempo_construcao_s": t})
    return {"assinaturas_reais": reais, "padroes_sinteticos_8_bytes": sinteticas}


def afn_x_afd() -> list:
    out = []
    for n in N_AFN_AFD:
        pats = padroes_aleatorios(n)
        nfa = NFA(pats)
        sub = subset_construction(nfa)
        direto = DFA(pats)
        out.append({"padroes": n, "estados_afn": nfa.num_states,
                    "estados_afd_subconjuntos": sub.num_states,
                    "estados_afd_direto": direto.num_states,
                    "iguais": sub.num_states == direto.num_states})
    return out


def tempo_x_tamanho(rep: int) -> list:
    scanner = Scanner()
    out = []
    for mb in TAMANHOS_MB:
        rng = random.Random(SEED)
        dados = bytearray(rng.randbytes(mb * 1024 * 1024))
        meio = len(dados) // 2
        dados[meio:meio + len(EICAR)] = EICAR        # 1 ocorrencia conhecida
        dados = bytes(dados)
        rel = scanner.scan_bytes(dados)
        t = mediana(lambda: scanner.scan_bytes(dados), rep)
        matches = [[n, p] for n, p in rel.matches]
        out.append({"tamanho_mb": mb, "tempo_s": t, "mb_por_s": round(mb / t, 2),
                    "suspeito": rel.suspicious, "matches": matches,
                    "checksum_matches": hashlib.sha256(
                        json.dumps(matches).encode()).hexdigest()[:16]})
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="Testes e medicoes reprodutiveis do projeto AFD.")
    ap.add_argument("--nome", default=platform.node() or "maquina",
                    help="identificador de quem roda (ex.: ediene, cadu)")
    ap.add_argument("--com-testes", action="store_true", help="roda tambem a suite pytest")
    ap.add_argument("--repeticoes", type=int, default=5, help="repeticoes por medicao (mediana)")
    args = ap.parse_args()

    print(f"== AFD: testes e medicoes ({args.nome}) ==")
    res = {"nome": args.nome, "data": datetime.now().isoformat(timespec="seconds"),
           "semente": SEED, "repeticoes": args.repeticoes, "maquina": info_maquina()}
    print(f"Maquina: {res['maquina']['cpu']} | {res['maquina']['nucleos']} nucleos | "
          f"Python {res['maquina']['python']}")

    if args.com_testes:
        print("Rodando pytest...")
        res["testes"] = rodar_testes()
        print("  ->", res["testes"]["resumo"])
    print("Medindo estados x assinaturas...")
    res["estados_x_assinaturas"] = estados_x_assinaturas(args.repeticoes)
    print("Medindo AFN x AFD...")
    res["afn_x_afd"] = afn_x_afd()
    print("Medindo tempo x tamanho do arquivo...")
    res["tempo_x_tamanho"] = tempo_x_tamanho(args.repeticoes)

    os.makedirs("resultados", exist_ok=True)
    caminho = os.path.join("resultados", f"{args.nome}.json")
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump(res, f, indent=2, ensure_ascii=False)

    print("\nTempo x tamanho:")
    for r in res["tempo_x_tamanho"]:
        print(f"  {r['tamanho_mb']:>2} MB: {r['tempo_s']:.3f} s ({r['mb_por_s']} MB/s) "
              f"suspeito={r['suspeito']} checksum={r['checksum_matches']}")
    print("\nEstados (padroes sinteticos):")
    for r in res["estados_x_assinaturas"]["padroes_sinteticos_8_bytes"]:
        print(f"  {r['padroes']:>4} padroes -> {r['estados']} estados")
    print(f"\nResultado salvo em {caminho}")
    if args.com_testes and res["testes"]["codigo_saida"] != 0:
        print("ATENCAO: ha testes falhando.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
