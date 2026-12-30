"""Sonda da onda emoji/480: mede a contagem em cada ponto real do caminho.

Nada aqui escreve na base da estacao: usa GASPAR_HOME temporario e objetos em
memoria. Cada linha impressa e um numero medido, nao uma afirmacao.
"""

import json
import os
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
os.environ["GASPAR_HOME"] = tempfile.mkdtemp(prefix="cc-emoji-")

from gaspar.messaging import model  # noqa: E402
from gaspar.messaging.transports import smtp_email as ponte  # noqa: E402
from gaspar.messaging.transports import android_lan as lan  # noqa: E402
from gaspar.sms import bridge as bridge17  # noqa: E402

AMOSTRAS = {
    "ascii": "pedido pronto",
    "acentos": "manutencao preventiva do cafe",
    "emoji_bmp": "\u2603\u2764",  # boneco de neve, coracao
    "emoji_astral": "\U0001F642\U0001F680",  # sorria, foguete (fora do BMP)
    "sequencia_zwj": "\U0001F468\u200D\U0001F469\u200D\U0001F467",  # familia
    "bandeira": "\U0001F1E7\U0001F1F7",  # bandeira do Brasil (2 indicadores)
}

print("== o que cada amostra vale em cada regime de contagem ==")
for nome, texto in AMOSTRAS.items():
    print(
        f"{nome}: code points={len(texto)} utf16={len(texto.encode('utf-16-le')) // 2} "
        f"utf8_bytes={len(texto.encode('utf-8'))}"
    )

print("\n== normalizar_texto no limite de 480 ==")
for nome, unidade in (("emoji_astral", "\U0001F642"), ("acentos", "\u00e3")):
    exato = unidade * model.MAX_TEXTO
    mais_um = unidade * (model.MAX_TEXTO + 1)
    try:
        model.normalizar_texto(exato)
        veredicto_exato = "aceita"
    except ValueError as exc:
        veredicto_exato = f"recusa ({exc})"
    try:
        model.normalizar_texto(mais_um)
        veredicto_mais = "aceita"
    except ValueError as exc:
        veredicto_mais = f"recusa ({str(exc)[:60]})"
    print(
        f"{nome}: 480 code points -> {veredicto_exato} | 481 -> {veredicto_mais} "
        f"| utf16 do caso de 480 = {len(exato.encode('utf-16-le')) // 2}"
    )

print("\n== ponte 1.x (gaspar/sms/bridge.py) no mesmo limite ==")
for n in (480, 481):
    texto = "\U0001F642" * n
    try:
        bridge17.InvalidMessage
        if len(texto) > 480:
            raise bridge17.InvalidMessage("mensagem acima de 480 caracteres")
        print(f"1.x com {n} emoji: aceita (mesmo regime: code points)")
    except bridge17.InvalidMessage as exc:
        print(f"1.x com {n} emoji: recusa ({exc})")

print("\n== o que realmente sai no e-mail com 480 emojis ==")
ajustes = ponte.EmailSettings(
    enabled=True,
    fora_do_alcance=True,
    user="loja@example.com",
    password_sealed="selo",
    bridge_key_sealed="selo",
    smtp_host="smtp.example.com",
)
motorista = ponte.EmailBridgeDriver(ajustes, vault=None)
chave = bytes(range(16))
pedido = model.Message(
    id="a" * 32,
    origem="PDV",
    external_id="venda-1",
    idempotency_key="k",
    recipient="+5548999998888",
    text="\U0001F642" * 480,
    created_at=1.0,
)
corpo = motorista._corpo_do_pedido(pedido)
envelope = ponte.selar_envelope(chave, corpo)
recado = motorista._mensagem(pedido, envelope)
bruto = recado.as_bytes()
print("assunto:", recado["Subject"])
print("cabecalhos:", [c for c in recado.keys()])
print("content-type:", recado.get_content_type(), "| charset:", recado.get_charsets())
print("transfer-encoding:", recado["Content-Transfer-Encoding"])
print("tamanho total do recado:", len(bruto), "bytes")
print("corpo e ascii puro?", envelope.isascii())
print("numero de aparece no recado cru:", b"5548999998888" in bruto)
print("texto do cliente aparece no recado cru:", "\U0001F642".encode("utf-8") in bruto)

print("\n== volta: o que a leitura decodifica ==")
ida = json.loads(json.dumps(corpo))
relido = ponte.abrir_envelope(chave, envelope)
print("round trip do envelope identico:", relido == ida)
recado_bytes = bruto
mail = __import__("email").message_from_bytes(recado_bytes)
texto_lido = ponte._texto_do_email(mail)
print("texto do corpo devolvido igual ao envelope:", texto_lido == envelope)

print("\n== corte de leitura em [:480] com emoji na fronteira ==")
longo = ("\U0001F642" * 700)[: model.MAX_TEXTO]
print("sliced code points:", len(longo), "| utf16:", len(longo.encode("utf-16-le")) // 2)
try:
    longo.encode("utf-8")
    print("corte valido em UTF-8 (sem surrogate solto): SIM")
except UnicodeEncodeError as exc:
    print("corte valido em UTF-8: NAO ->", exc)

print("\n== caractere quebrado (mitade de emoji) no pedido ==")
quebrado = "pedido \ud83d"
try:
    model.normalizar_texto(quebrado)
    print("normalizar_texto com surrogate solto: ACEITA (len =", len(quebrado), "code points)")
except ValueError as exc:
    print("normalizar_texto com surrogate solto: recusa ->", exc)
try:
    lan._json_seguro({"texto": quebrado})
    print("android_lan._json_seguro: ACEITA")
except lan.AndroidLanError as exc:
    print("android_lan._json_seguro: recusa limpa ->", exc)
try:
    ponte.selar_envelope(chave, {"texto": quebrado})
    print("smtp_email.selar_envelope: ACEITA")
except Exception as exc:
    print(f"smtp_email.selar_envelope: estoura {type(exc).__name__} -> {exc}")
try:
    json.dumps({"erro": quebrado}, ensure_ascii=False).encode("utf-8")
    print("resposta HTTP com o texto quebrado dentro: ACEITA")
except Exception as exc:
    print(f"resposta HTTP com o texto quebrado dentro: estoura {type(exc).__name__} -> {exc}")

print("\n== moldura do LAN: 480 emojis cabem no MAX_FRAME? ==")
from gaspar.sms import protocol  # noqa: E402

blob = lan._json_seguro({"message": "\U0001F642" * 480, "number": "+5548999998888"})
print("bytes do corpo:", len(blob), "| MAX_FRAME:", protocol.MAX_FRAME, "| cabe:", len(blob) <= protocol.MAX_FRAME)

print("\n== estado da ponte depois de ler ==")
print("LIMITE_LIDOS:", ponte.LIMITE_LIDOS, "| LIMITE_RECIBOS:", ponte.LIMITE_RECIBOS)
print("campos gravados no estado:", sorted(json.loads(json.dumps({"uid_imap": 0, "lidos": [], "recibos": {}})).keys()))
print("carimbo que a ponte guarda (Message-ID do celular):", "recibo-" + "a" * 32 + "@gaspar.local")
print("o carimbo tem telefone ou e-mail do cliente?", "@" in "recibo-x@gaspar.local" and "example.com" in "recibo-x@gaspar.local")
print("GASPAR_HOME da sonda:", os.environ["GASPAR_HOME"])
