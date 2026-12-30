"""Congela o lote da onda G8: sha256 de todo arquivo que difere do HEAD.

O denominador e a lista medida em `git status`, nao um glob: arquivo novo entra,
arquivo ignorado (.auditoria, __pycache__) fica de fora.
"""

import hashlib
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
SAIDA = Path(__file__).parent / "congelado-29-11b.txt"


def status():
    bruto = subprocess.run(
        ["git", "status", "--porcelain", "-uall"],
        cwd=str(RAIZ),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    ).stdout
    caminhos = []
    for linha in bruto.splitlines():
        alvo = linha[3:].strip().strip('"')
        if alvo.startswith(".auditoria/") or "__pycache__" in alvo or alvo.endswith((".pyc", ".log")):
            continue
        caminhos.append(alvo)
    return sorted(set(caminhos))


def main(opcao):
    if opcao == "-c":
        processo = subprocess.run(
            ["sha256sum", "-c", "--quiet", SAIDA.name],
            cwd=str(RAIZ / ".auditoria" / "acesso-programa-29-11"),
            capture_output=True,
            text=True,
        )
        print(processo.stdout.strip() or "(tudo igual)")
        print(processo.stderr.strip())
        print(f"EXITCODE={processo.returncode}")
        return
    linhas = []
    for alvo in status():
        arquivo = RAIZ / alvo
        if not arquivo.exists():
            linhas.append(f"{alvo}  AUSENTE")
            continue
        linhas.append(f"{hashlib.sha256(arquivo.read_bytes()).hexdigest()}  {alvo}")
    SAIDA.write_text("\n".join(linhas) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(linhas)} arquivos congelados em {SAIDA.name}")
    print("\n".join(linhas))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
