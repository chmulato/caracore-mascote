"""Sonda de mutacao da Onda B3: sera que os testes mordem de verdade?

Copia o modulo e os testes para uma arvore descartavel, estraga uma propriedade
por vez e confere se o grupo correspondente fica vermelho. Roda fora do
repositorio de trabalho e nao grava nada aqui dentro alem da pasta .auditoria.
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

RAIZ = Path("D:/onedrive/dev/caracore-mascote")
ALVO = RAIZ / ".auditoria" / "b3mut"
MODULO = ALVO / "gaspar" / "messaging" / "transports" / "smtp_email.py"

MUTACOES = [
    (
        "A-guarda-de-leitura-removida",
        "        if not self.ligada or not self.settings.protocolo_de_leitura:\n            return []\n",
        "",
        "ZeroConexaoTeste",
    ),
    (
        "B-marca-do-assunto-ignorada",
        "        if not _assunto_de(mail).startswith(ASSUNTO_PREFIXO):\n            return None\n",
        "",
        "LeituraTeste",
    ),
    (
        "C-duvida-virando-recusa",
        "            if queda.etapa == ETAPA_ENTREGA:\n                return unknown(queda.motivo)\n",
        "            if False:\n                return unknown(queda.motivo)\n",
        "EnvioTeste",
    ),
    (
        "D-comprovante-desapercebido",
        "            self.estado.registrar_recibo(referencia, estado)\n",
        "",
        "LeituraTeste",
    ),
    (
        "E-recado-relido",
        "            self.estado.marcar_lido(carimbo)\n",
        "",
        "LeituraTeste",
    ),
    (
        "F-remetente-sem-reserva",
        '        mail["From"] = self.settings.endereco_remetente\n',
        '        mail["From"] = self.settings.from_address\n',
        "EnvioTeste",
    ),
    (
        "G-fila-sem-reserva",
        '        mail["To"] = self.settings.endereco_fila\n',
        '        mail["To"] = self.settings.queue_address\n',
        "EnvioTeste",
    ),
]


def montar_arvore():
    if ALVO.exists():
        shutil.rmtree(ALVO)
    (ALVO / "gaspar").parent.mkdir(parents=True)
    shutil.copytree(RAIZ / "gaspar", ALVO / "gaspar", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(RAIZ / "tests", ALVO / "tests", ignore=shutil.ignore_patterns("__pycache__"))


def testes(grupo: str) -> tuple[int, str]:
    ambiente = dict(os.environ, GASPAR_HOME=str(RAIZ / ".auditoria" / "home_b3"))
    processo = subprocess.run(
        [sys.executable, "-m", "unittest", "tests.test_messaging_email." + grupo],
        cwd=str(ALVO),
        capture_output=True,
        text=True,
        env=ambiente,
    )
    saida = (processo.stderr or "") + (processo.stdout or "")
    resumo = ""
    for linha in saida.splitlines():
        if linha.startswith(("Ran ", "OK", "FAILED")):
            resumo += linha.strip() + " | "
    return processo.returncode, resumo.strip()


pristino = None
linhas = []
montar_arvore()
codigo = MODULO.read_text(encoding="utf-8")
pristino = codigo

codigo = codigo.replace("\r\n", "\n")
pristino = codigo
base, resumo = testes("EnvelopeTeste")
print(f"copia intacta (EnvelopeTeste): rc={base} {resumo}")

for nome, velho, novo, grupo in MUTACOES:
    if velho not in pristino:
        print(f"{nome}: PADRAO NAO ENCONTRADO - sonda invalida")
        continue
    MODULO.write_text(pristino.replace(velho, novo, 1), encoding="utf-8", newline="\n")
    rc, resumo = testes(grupo)
    veredito = "VERMELHO (a sonda mordeu)" if rc != 0 else "VERDE (teste decorativo!)"
    linhas.append(f"{nome} -> {grupo}: {veredito} :: {resumo}")
    MODULO.write_text(pristino, encoding="utf-8", newline="\n")
    rc, resumo = testes(grupo)
    linhas.append(f"    restaurado -> {grupo}: {'OK' if rc == 0 else 'AINDA VERMELHO'} :: {resumo}")

for linha in linhas:
    print(linha)
(RAIZ / ".auditoria" / "b3_mutacoes.log").write_text("\n".join(linhas) + "\n", encoding="utf-8", newline="\r\n")
