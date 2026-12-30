"""Instrumento de bancada (#178) - emissor de pedidos para a fila 2.0.

Sobe o motor 2.0 num GASPAR_HOME de passagem, com o motorista de referencia
(loopback), e mede pelo contrato HTTP real o que a suITE ja cobre por dentro:
credencial, assinatura HMAC, anti-repeticao, fila, volta da resposta e cleanup.
Nenhum aparelho, nenhuma caixa de e-mail, nenhuma conexao de saida.
"""

import json
import os
import secrets
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
HOME = Path(tempfile.mkdtemp(prefix="gaspar-emissor-"))
os.environ["GASPAR_HOME"] = str(HOME)
sys.path.insert(0, str(REPO))

REAL = Path(os.environ.get("APPDATA", "")) / "CaraCore" / "Gaspar"
import hashlib  # noqa: E402


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()[:12] if p.exists() else "AUSENTE"


def listening(port):
    out = subprocess.run(["netstat", "-ano", "-p", "tcp"], capture_output=True, text=True).stdout
    return [ln.strip() for ln in out.splitlines() if (":%d " % port) in ln and "LISTENING" in ln.upper()]


print("HOME de passagem:", HOME)
print("base real antes :", " ".join("%s=%s" % (n, sha(REAL / n)) for n in
                                    ("cycle_log.txt", "sms_config.json", "update.json")))

(HOME / "messaging.json").write_text(
    json.dumps({"enabled": True, "transports": {"PDV": "loopback", "HUB": "loopback"}}),
    encoding="utf-8")

from gaspar.messaging.service import MessagingService  # noqa: E402
from gaspar.sms import signing  # noqa: E402

svc = MessagingService.from_config()
print("start(start_round=False) =", svc.start(start_round=False))
st = svc.status()
PORT = st["porta"]
print("porta do contrato:", PORT, "| ouvindo:", bool(listening(PORT)),
      "| meios montados:", {o: m["meio"] for o, m in st["meios"].items()})

cred = svc.issue_credential("PDV")
print("credencial PDV: token com %d chars, secret com %d chars (valores nao impressos)"
      % (len(cred.token), len(cred.secret)))


def call(method, path, body=b"", token=None, secret=None, nonce=None, ts=None, sign=True):
    hdrs = {"Content-Type": "application/json"}
    if token:
        hdrs["X-Api-Token"] = token
    if sign and secret:
        hdrs[signing.TIMESTAMP_HEADER] = str(ts if ts is not None else int(time.time()))
        hdrs[signing.NONCE_HEADER] = nonce or secrets.token_urlsafe(12)
        hdrs[signing.SIGNATURE_HEADER] = signing.sign_request(
            secret.encode(), method, path, body,
            int(hdrs[signing.TIMESTAMP_HEADER]), hdrs[signing.NONCE_HEADER])
    req = urllib.request.Request("http://127.0.0.1:%d%s" % (PORT, path),
                                 data=body or None, headers=hdrs, method=method)
    try:
        with urllib.request.urlopen(req, timeout=4) as r:
            return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw.decode())
        except Exception:
            return e.code, {"bruto": raw[:120].decode("utf-8", "replace")}


def pedido(**over):
    body = {"origem": "PDV", "id_externo": "bancada-" + secrets.token_hex(3),
            "destino": "5551999990001", "mensagem": "Teste de bancada: sua venda esta separada."}
    body.update(over)
    return json.dumps(body).encode()


print()
print("== contrato 2.0 pelo HTTP ==")
code, out = call("GET", "/v2/health")
print("health sem credencial          ->", code, out.get("erro") or out.get("motivo") or out)

body = pedido()
code, out = call("POST", "/v2/messages", body, sign=False)
print("POST sem assinatura            ->", code, out.get("erro", ""))

code, out = call("POST", "/v2/messages", body, token=cred.token, secret=cred.secret)
print("POST assinado                  ->", code, "criado=", out.get("criado"),
      "id=", (out.get("pedido") or {}).get("id"), "status=", (out.get("pedido") or {}).get("status"),
      "|", out.get("aviso", out.get("erro", "")))
mid = ((out.get("pedido") or {}).get("id") or "")
ext = json.loads(body.decode())["id_externo"]

nonce = secrets.token_urlsafe(12)
ts = int(time.time())
c1, o1 = call("POST", "/v2/messages", body, token=cred.token, secret=cred.secret, nonce=nonce, ts=ts)
c2, o2 = call("POST", "/v2/messages", body, token=cred.token, secret=cred.secret, nonce=nonce, ts=ts)
print("mesmo nonce repetido           ->", c1, "depois", c2, o2.get("erro", ""))

code, out = call("POST", "/v2/messages", pedido(origem="HUB"), token=cred.token, secret=cred.secret)
print("credencial PDV declarando HUB  ->", code, out.get("erro", "") or out.get("codigo", ""))

code, out = call("POST", "/v2/messages", pedido(), token="inexistente", secret=cred.secret)
print("token invalido                 ->", code, out.get("erro", ""))

print()
print("== bomba da fila ==")
print("run_once() tratou:", svc.dispatcher.run_once())
code, out = call("GET", "/v2/messages?origem=PDV&id_externo=" + ext, token=cred.token)
msgs = out.get("mensagens") or out.get("pedidos") or out
print("pedido depois da ronda        ->", code, json.dumps(msgs, ensure_ascii=False)[:220])
print("loopback recebeu:", len(svc.registry.driver_for("PDV").submitted), "pedido(s)")

drv = svc.registry.driver_for("PDV")
drv.receive("5551999990001", "OK", reference=mid)
print("drain_inbound() recolheu:", svc.dispatcher.drain_inbound())
code, out = call("GET", "/v2/replies?origem=PDV", token=cred.token)
print("GET /v2/replies               ->", code, json.dumps(out, ensure_ascii=False)[:200])

code, out = call("GET", "/v2/events?origem=PDV", token=cred.token)
print("GET /v2/events                ->", code, json.dumps(out, ensure_ascii=False)[:260])

print()
print("== status e limpeza ==")
print("fila:", json.dumps(svc.status()["fila"]["por_origem"], ensure_ascii=False)[:260])
print("ouvindo antes de stop():", bool(listening(PORT)))
svc.stop()
svc.close()
print("ouvindo depois de close():", bool(listening(PORT)))
print("arquivos na pasta de passagem:", sorted(p.name for p in HOME.iterdir()))
print("base real depois:", " ".join("%s=%s" % (n, sha(REAL / n)) for n in
                                    ("cycle_log.txt", "sms_config.json", "update.json")))
