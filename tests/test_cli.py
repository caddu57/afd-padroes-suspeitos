"""Testes de integracao da CLI com os arquivos de samples/ (issue #6, T06).

Codigos de saida esperados: 0 = LIMPO, 1 = SUSPEITO.
"""
import runpy
import subprocess
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
SAMPLES = RAIZ / "samples"
GERADOR = SAMPLES / "gerar_samples.py"

SUSPEITOS = [
    "script_exemplo.bat",
    "script_exemplo.vbs",
    "exemplo_binario.exe",
    "eicar.bin",
]
LIMPOS = [
    "limpo.bat",
    "limpo.vbs",
    "limpo.bin",
]


@pytest.fixture(scope="session", autouse=True)
def criar_eicar():
    """Cria o eicar.bin, que nao vai para o Git, caso ele ainda nao exista."""
    destino = SAMPLES / "eicar.bin"
    if destino.exists():
        return
    # run_path carrega as constantes do gerador sem executar o main()
    eicar = runpy.run_path(str(GERADOR))["EICAR"]
    try:
        destino.write_bytes(eicar)
    except OSError:
        pass  # bloqueado pelo antivirus: o teste do EICAR sera pulado


def verificar(nome: str) -> subprocess.CompletedProcess:
    """Executa `python -m afd samples/<nome>` como um usuario faria."""
    arquivo = SAMPLES / nome
    if nome == "eicar.bin" and not arquivo.exists():
        pytest.skip("eicar.bin indisponivel (provavelmente removido pelo antivirus)")
    assert arquivo.is_file(), f"amostra ausente: {arquivo}"
    return subprocess.run(
        [sys.executable, "-m", "afd", str(arquivo), "-v"],
        cwd=RAIZ,
        capture_output=True,
        text=True,
        timeout=30,
    )


@pytest.mark.parametrize("nome", SUSPEITOS)
def test_arquivo_suspeito(nome):
    r = verificar(nome)
    assert r.returncode == 1, r.stdout + r.stderr
    assert ": SUSPEITO" in r.stdout


@pytest.mark.parametrize("nome", LIMPOS)
def test_arquivo_limpo_sem_falso_positivo(nome):
    r = verificar(nome)
    assert r.returncode == 0, f"possivel falso positivo:\n{r.stdout}{r.stderr}"
    assert ": LIMPO" in r.stdout