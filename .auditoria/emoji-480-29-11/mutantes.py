"""Prova de mordida: cada mutacao quebra a cartilha nova pelo motivo certo.

O script troca um trecho, roda so o modulo da ponte de e-mail, restaura o arquivo
pelos bytes originais e imprime o veredito. Nada aqui entra no pacote.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

RAIZ = Path(r"D:\onedrive\dev\caracore-mascote")
NL = chr(13) + chr(10)
EMAIL = "gaspar/messaging/transports/smtp_email.py"
MODEL = "gaspar/messaging/model.py"

MUTACOES = [
    (
        "M1 a faxina do motivo nao tira a senha",
        EMAIL,
        '                limpo = limpo.replace(segredo, "***")',
        "                limpo = limpo.replace(segredo, segredo)",
    ),
    (
        "M2 o meio emoji estoura em vez de recusar",
        EMAIL,
        '            return rejected("a mensagem tem caracteres que o celular nao aceita")',
        '            raise EmailBridgeError("o emoji nao coube")',
    ),
    (
        "M3 o corte da leitura passa da barra",
        EMAIL,
        'texto = normalizar_texto(str(corpo.get("texto") or "").strip()[:MAX_TEXTO])',
        'texto = normalizar_texto(str(corpo.get("texto") or "").strip()[: MAX_TEXTO + 40])',
    ),
    (
        "M4 o assunto carrega o texto do cliente",
        EMAIL,
        '        mail["Subject"] = f"{ASSUNTO_PREFIXO} {message.origem} {message.id}"',
        '        mail["Subject"] = f"{ASSUNTO_PREFIXO} {message.origem} {message.id} {message.text}"',
    ),
    (
        "M5 o payload ganha um porteiro de dado pessoal",
        EMAIL,
        '            "quando": float(message.created_at or self._clock()),',
        '            "apelido": destino,' + NL + '            "quando": float(message.created_at or self._clock()),',
    ),
    (
        "M6 a lista de lidos deixa de ter teto",
        EMAIL,
        "LIMITE_LIDOS = 400",
        "LIMITE_LIDOS = 100_000",
    ),
    (
        "M7 a ponte passa a mexer na caixa",
        EMAIL,
        "            cliente.select(self.settings.mailbox)  # type: ignore[attr-defined]",
        "            cliente.select(self.settings.mailbox)  # type: ignore[attr-defined]"
        + NL
        + "            cliente.expunge()  # type: ignore[attr-defined]",
    ),
    (
        "M8 a barra da porta vira 481",
        MODEL,
        "MAX_TEXTO = 480",
        "MAX_TEXTO = 481",
    ),
]


def rodar() -> tuple[str, list[str]]:
    processo = subprocess.run(
        [sys.executable, "-m", "unittest", "tests.test_messaging_email"],
        cwd=str(RAIZ),
        capture_output=True,
        encoding="utf-8",
        errors="replace",
    )
    saida = (processo.stdout or "") + (processo.stderr or "")
    marcados = [
        linha.split(".")[-1].split(" ")[0]
        for linha in saida.splitlines()
        if linha.startswith(("FAIL: ", "ERROR: "))
    ]
    total = [linha for linha in saida.splitlines() if linha.startswith("Ran ")]
    return (total[0] if total else "sem placar"), marcados


print("== linha de base sem mutacao ==")
placar, marcados = rodar()
print(placar, "| vermelhos:", len(marcados))

for nome, arquivo, velho, novo in MUTACOES:
    caminho = RAIZ / arquivo
    original = caminho.read_bytes()
    alvo = velho.encode("utf-8")
    if original.count(alvo) != 1:
        print(f"{nome}: ANCORA UNICA NAO ENCONTRADA ({original.count(alvo)})")
        continue
    caminho.write_bytes(original.replace(alvo, novo.encode("utf-8"), 1))
    try:
        placar, marcados = rodar()
    finally:
        caminho.write_bytes(original)
    if caminho.read_bytes() != original:
        print(f"{nome}: RESTAURO FALHOU")
    print(f"{nome}: {placar} | mordidas: {sorted(set(marcados))}")
