"""Prova de mordida: cada mutacao nomedo o comportamento que a janela deve ter.

Aplica uma unica mudanca em gaspar/app.py, roda so a classe AcessoDeProgramaTests,
restaura o arquivo e registra quais testes ficaram vermelhos. O arquivo volta
byte a byte (conferido por sha256) antes da proxima mutacao.
"""

import hashlib
import re
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
ALVO = RAIZ / "gaspar" / "app.py"
ORIGINAL = ALVO.read_bytes()
SOMA_ORIGINAL = hashlib.sha256(ORIGINAL).hexdigest()
TEXTO = ORIGINAL.decode("utf-8").replace("\r\n", "\n")

MUTACOES = [
    (
        "M1 girar nao pede confirmacao",
        "        if self._com_credenciais(lambda cofre: cofre.exists(origem)):",
        "        if False:",
    ),
    (
        "M2 revogar nao pede confirmacao",
        '            "Revogar agora?",\n            parent=self._acesso_window or self.root,\n        ):',
        '            "Revogar agora?",\n            parent=self._acesso_window or self.root,\n        ) and False:',
    ),
    (
        "M3 disco recusado deixa o programa na memoria",
        "            config.transports.pop(origem, None)",
        "            pass",
    ),
    (
        "M4 aceita qualquer codigo digitado",
        "            origem = validar_origem(bruto)",
        '            origem = str(bruto).strip().upper() or "X"',
    ),
    (
        "M5 emitir ignora a caixa de confirmacao",
        '        if campos is not None and not campos["confirmar"].get():',
        "        if False:",
    ),
    (
        "M6 o registro do evento grava o token",
        '        self.log_event(f"Acesso criado para {_rotulo_origem(origem)}. As chaves aparecem so nesta janela.")',
        '        self.log_event(f"Acesso criado para {_rotulo_origem(origem)}: {credencial.token}")',
    ),
    (
        "M7 a janela volta a listar so a constante do codigo",
        "        citadas = set(_origens_da_barra(self.messaging_config, self._msg_sondas.keys()))",
        "        citadas = set(ORIGENS_CONHECIDAS)",
    ),
    (
        "M8 fechar a janela nao esquece as chaves",
        "        self._acesso_pares = {}\n        self._acesso_linhas = {}",
        "        self._acesso_linhas = {}",
    ),
    (
        "M9 remontar a janela esconde a chave ja criada",
        '            texto = tk.StringVar(value=str(par.get(chave) or ""))',
        '            texto = tk.StringVar(value="")',
    ),
    (
        "M10 com a barra desligada nada e emitido",
        "            store = MessageStore(data_dir() / MESSAGING_DB_FILENAME, vault)",
        "            return None if vault is not None else None",
    ),
]


def rodar():
    processo = subprocess.run(
        [sys.executable, "-m", "unittest", "tests.test_app.AcessoDeProgramaTests"],
        cwd=str(RAIZ),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    saida = (processo.stdout or "") + (processo.stderr or "")
    falhas = sorted(set(re.findall(r"^(?:FAIL|ERROR): (\w+)", saida, re.MULTILINE)))
    total = re.search(r"^Ran (\d+) test", saida, re.MULTILINE)
    return falhas, (total.group(1) if total else "?"), "OK" if re.search(r"^OK", saida, re.MULTILINE) else "VERMELHO"


FILTRO = sys.argv[1:]
linhas = []
for nome, velho, novo in MUTACOES:
    if FILTRO and not any(nome.startswith(f) for f in FILTRO):
        continue
    if TEXTO.count(velho) != 1:
        linhas.append(f"{nome}: PADRAO AMBIGUO ({TEXTO.count(velho)} ocorrencias) - mutacao nao aplicada")
        continue
    mutado = TEXTO.replace(velho, novo).replace("\n", "\r\n").encode("utf-8")
    ALVO.write_bytes(mutado)
    try:
        falhas, total, veredito = rodar()
    finally:
        ALVO.write_bytes(ORIGINAL)
    restaurado = hashlib.sha256(ALVO.read_bytes()).hexdigest() == SOMA_ORIGINAL
    linhas.append(
        f"{nome}: {veredito} ({total} testes) vermelhos: {', '.join(falhas) if falhas else 'NENHUM'}"
        f" | arquivo restaurado: {'SIM' if restaurado else 'NAO'}"
    )

assert hashlib.sha256(ALVO.read_bytes()).hexdigest() == SOMA_ORIGINAL, "app.py nao voltou ao original"
relatorio = "\n".join(linhas)
print(relatorio)
saida_txt = "mordida-m9.txt" if FILTRO else "mordida.txt"
(Path(__file__).parent / saida_txt).write_text(relatorio + "\n", encoding="utf-8", newline="\n")
