"""Congela o lote da onda «Liga fora de alcance»: sha256 + mtime de cada arquivo do lote.

O denominador e a lista medida em `git status --porcelain -uall`, nao um glob.
Ficam de fora o que o repo ja ignora (.auditoria, __pycache__, .pyc, .log).
"""

import hashlib
import subprocess
import sys
import tempfile
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
PASTA = Path(__file__).parent
SAIDA = PASTA / "congelado-29-11b.txt"
REGUA = Path(tempfile.gettempdir()) / "cc-bancada" / "gate-emoji-29-11.log"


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


def linhas():
    regua = REGUA.stat().st_mtime if REGUA.exists() else 0
    saida = []
    for alvo in status():
        arq = RAIZ / alvo
        dados = arq.read_bytes()
        mtime = arq.stat().st_mtime
        selo = "DEPOIS-DO-GATE" if mtime > regua else "antes"
        saida.append(f"{hashlib.sha256(dados).hexdigest()}  {alvo}  # mtime {time.strftime('%H:%M:%S', time.localtime(mtime))} {selo}")
    return saida


if __name__ == "__main__":
    if "-c" in sys.argv:
        texto = SAIDA.read_text(encoding="utf-8")
        verificadas = [l.split("  ")[1] for l in texto.strip().splitlines() if "  " in l]
        hashes = ("\n".join(f"{l.split('  ')[0]}  {p}" for l, p in zip(texto.strip().splitlines(), verificadas)) + "\n")
        processo = subprocess.run(
            ["sha256sum", "-c", "--quiet"],
            cwd=str(RAIZ),
            # bytes puros: com text=True o Windows converte \n em \r\n e o caminho chega sujo
            input=hashes.encode("utf-8"),
            capture_output=True,
        )
        saida = (processo.stdout or b"").decode("utf-8", "replace").strip()
        print(f"conferidos: {len(verificadas)} | linhas de reclamação: {saida.count(chr(10)) + 1 if saida else 0}")
        print(saida or "TODOS OK")
        print(f"EXITCODE={processo.returncode}")
    else:
        linhas_gravadas = linhas()
        SAIDA.write_text("\n".join(linhas_gravadas) + "\n", encoding="utf-8", newline="\n")
        print(f"congelados {len(linhas_gravadas)} arquivos em {SAIDA.name}")
        for l in linhas_gravadas:
            if "DEPOIS-DO-GATE" in l:
                print("  depois do gate:", l.split("  ")[1])
