"""Prova de mordida da chave "Liga fora de alcance" (onda e-mail, 29/11/2026).

Cada mutacao aplica uma unica mudanca de comportamento em um dos dois arquivos, roda o
recorte de testes que deveria notar, restaura o arquivo byte a byte (conferido por
sha256) e registra o veredito lido na saida do unittest. Duas mutacoes que a casa ja
trava em outro lugar estao aqui de proposito: se alguma der VERDE, o relatorio diz.

A = gaspar/messaging/transports/smtp_email.py (a ponte)
B = gaspar/app.py (o painel)
"""

import hashlib
import re
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
Ponte = "gaspar/messaging/transports/smtp_email.py"
Painel = "gaspar/app.py"
RECORTE_PONTE = "tests.test_messaging_email tests.test_messaging_factory"
RECORTE_PAINEL = "tests.test_app.ForaDoAlcancePainelTests"

# (nome, arquivo, texto a trocar, texto no lugar, recorte de testes)
MUTACOES = [
    (
        "A1 o padrao da chave passa a ser ligado",
        Ponte,
        "    fora_do_alcance: bool = False",
        "    fora_do_alcance: bool = True",
        RECORTE_PONTE,
    ),
    (
        "A2 a chave nao volta para o arquivo",
        Ponte,
        '            "fora_do_alcance": self.fora_do_alcance,\n',
        "",
        RECORTE_PONTE,
    ),
    (
        "A3 a ponte ignora a chave ao checar saude",
        Ponte,
        "        if not self.settings.fora_do_alcance:",
        "        if False:",
        RECORTE_PONTE,
    ),
    (
        "A4 a caixa ligada basta para enviar",
        Ponte,
        "            and bool(self.settings.fora_do_alcance)\n",
        "",
        RECORTE_PONTE,
    ),
    (
        "A5 a descricao mente sobre a chave",
        Ponte,
        '                "fora_do_alcance": self.settings.fora_do_alcance,',
        '                "fora_do_alcance": False,',
        RECORTE_PONTE,
    ),
    (
        "B1 ligar a chave nao pede o sim",
        Painel,
        "        if desejado and not messagebox.askyesno(",
        "        if False and not messagebox.askyesno(",
        RECORTE_PAINEL,
    ),
    (
        "B2 o disco recusado deixa a chave na memoria",
        Painel,
        "        config.set_settings(CANAL_EMAIL, antes)\n        return False",
        "        return False",
        RECORTE_PAINEL,
    ),
    (
        "B3 escolher a caixa nao oferece a chave",
        Painel,
        "        if nome == CANAL_EMAIL and not self._fora_do_alcance_ligado():",
        "        if False:",
        RECORTE_PAINEL,
    ),
    (
        "B4 a linha da tela deixa de dizer o nome",
        Painel,
        '        nomes = ", ".join(_rotulo_origem(origem) for origem in escolhendo)',
        '        nomes = "Algum programa"',
        RECORTE_PAINEL,
    ),
    (
        "B5 a janela de ajustes ignora o arquivo",
        Painel,
        "            variavel = tk.BooleanVar(value=bool(guardados.get(chave, padrao)))",
        "            variavel = tk.BooleanVar(value=bool(padrao))",
        RECORTE_PAINEL,
    ),
    (
        "B6 o registro nao distingue ligar de desligar",
        Painel,
        '"Fora de alcance LIGADO: a caixa de e-mail da loja pode levar mensagens para fora."',
        '"Fora de alcance ligado."',
        RECORTE_PAINEL,
    ),
]


def rodar(recorte: str):
    processo = subprocess.run(
        [sys.executable, "-m", "unittest"] + recorte.split(),
        cwd=str(RAIZ),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    saida = (processo.stdout or "") + (processo.stderr or "")
    falhas = sorted(set(re.findall(r"^(?:FAIL|ERROR): (\S+)", saida, re.MULTILINE)))
    total = re.search(r"^Ran (\d+) test", saida, re.MULTILINE)
    veredito = "VERMELHO" if re.search(r"^(FAILED|ERROR)", saida, re.MULTILINE) else "VERDE"
    return falhas, (total.group(1) if total else "?"), veredito


FILTRO = sys.argv[1:]
linhas = []
for nome, alvo, velho, novo, recorte in MUTACOES:
    if FILTRO and not any(nome.startswith(f) for f in FILTRO):
        continue
    arquivo = RAIZ / alvo
    original = arquivo.read_bytes()
    soma = hashlib.sha256(original).hexdigest()
    texto = original.decode("utf-8").replace("\r\n", "\n")
    if texto.count(velho) != 1:
        linhas.append(f"{nome}: PADRAO AMBIGUO ({texto.count(velho)} ocorrencias) - mutacao nao aplicada")
        continue
    arquivo.write_bytes(texto.replace(velho, novo).replace("\n", "\r\n").encode("utf-8"))
    try:
        falhas, total, veredito = rodar(recorte)
    finally:
        arquivo.write_bytes(original)
    restaurado = hashlib.sha256(arquivo.read_bytes()).hexdigest() == soma
    citadas = ", ".join(f.split(".")[-1] for f in falhas[:4])
    linhas.append(
        f"{nome}: {veredito} ({total} testes no recorte, {len(falhas)} vermelhos"
        + (f": {citadas}{' ...' if len(falhas) > 4 else ''}" if falhas else "")
        + f") | arquivo restaurado: {'SIM' if restaurado else 'NAO'}"
    )

relatorio = "\n".join(linhas)
print(relatorio)
(Path(__file__).parent / ("mordida.txt" if not FILTRO else "mordida-filtro.txt")).write_text(
    relatorio + "\n", encoding="utf-8", newline="\n"
)
