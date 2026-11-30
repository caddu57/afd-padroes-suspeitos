"""Gera os arquivos de teste simulados da pasta samples/ (issue #3, T03).

Uso (na raiz do projeto):  python samples/gerar_samples.py

Nenhum arquivo contem malware real. Os padroes suspeitos dos scripts ficam
somente em comentarios, e o .exe e um binario falso, nao executavel.
"""
from pathlib import Path

PASTA = Path(__file__).resolve().parent


def _linhas(*linhas: str) -> bytes:
    """Monta um script de texto com fim de linha do Windows."""
    return ("\r\n".join(linhas) + "\r\n").encode("ascii")


# String padrao de teste de antivirus, montada em partes para que este
# script nao seja confundido com o proprio arquivo de teste.
EICAR = (
    rb"X5O!P%@AP[4\PZX54(P^)7CC)7}$"
    + b"EICAR-STANDARD-" + b"ANTIVIRUS-TEST-FILE!"
    + b"$H+H*"
)

SUSPEITOS = {
    # Dois indicios fracos distintos (limite atual: 2)
    "script_exemplo.bat": _linhas(
        "@echo off",
        "REM Amostra simulada: os padroes abaixo estao apenas em comentarios.",
        "REM powershell -enc",
        "REM certutil -urlcache",
        "echo Amostra de teste.",
    ),
    "script_exemplo.vbs": _linhas(
        "' Amostra simulada: os padroes abaixo estao apenas em comentarios.",
        "' WScript.Shell",
        "' MSXML2.XMLHTTP",
        'WScript.Echo "Amostra de teste."',
    ),
    # Contem somente as duas strings de API, separadas por byte nulo
    "exemplo_binario.exe": b"WriteProcessMemory\x00CreateRemoteThread\x00",
    # Indicio forte
    "eicar.bin": EICAR,
}

LIMPOS = {
    "limpo.bat": _linhas(
        "@echo off",
        "REM Script limpo usado para medir falsos positivos.",
        "echo Ola, mundo.",
    ),
    "limpo.vbs": _linhas(
        "' Script limpo usado para medir falsos positivos.",
        'WScript.Echo "Ola, mundo."',
    ),
    "limpo.bin": bytes(range(256)) * 16,
}


def main() -> None:
    # eicar.bin nao deve ser versionado
    (PASTA / ".gitignore").write_bytes(b"eicar.bin\n")

    for nome, conteudo in {**SUSPEITOS, **LIMPOS}.items():
        try:
            (PASTA / nome).write_bytes(conteudo)
        except OSError as erro:
            # O antivirus pode bloquear o eicar.bin
            print(f"nao foi possivel criar {nome}: {erro}")
        else:
            print(f"criado: {nome} ({len(conteudo)} bytes)")


if __name__ == "__main__":
    main()