"""Complemento da bancada: atribuicao da volta pela referencia e campos reais."""

import json
import os
import secrets
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
HOME = Path(tempfile.mkdtemp(prefix="gaspar-ref-"))
os.environ["GASPAR_HOME"] = str(HOME)
sys.path.insert(0, str(REPO))
(HOME / "messaging.json").write_text(
    json.dumps({"enabled": True, "transports": {"PDV": "loopback", "HUB": "loopback"}}),
    encoding="utf-8")

from gaspar.messaging.service import MessagingService  # noqa: E402
from gaspar.sms import signing  # noqa: E402

svc = MessagingService.from_config()
svc.start(start_round=False)
PORT = svc.status()["porta"]
cred = svc.issue_credential("PDV")

body = json.dumps({"origem": "PDV", "id_externo": "bancada-ref",
                   "destino": "5551999990001",
                   "mensagem": "Teste de bancada com referencia."}).encode()
ts, nonce = int(time.time()), secrets.token_urlsafe(12)
hdrs = {"Content-Type": "application/json", "X-Api-Token": cred.token,
        signing.TIMESTAMP_HEADER: str(ts), signing.NONCE_HEADER: nonce,
        signing.SIGNATURE_HEADER: signing.sign_request(cred.secret.encode(), "POST", "/v2/messages", body, ts, nonce)}
req = urllib.request.Request("http://127.0.0.1:%d/v2/messages" % PORT, data=body, headers=hdrs, method="POST")
with urllib.request.urlopen(req, timeout=4) as r:
    criado = json.loads(r.read().decode())
ped = criado["pedido"]
mid, ext = ped["id_mensagem"], ped["id_externo"]
print("202 aceito -> campos do pedido:", sorted(ped.keys()))
print("id_mensagem =", mid, "| id_externo =", ext, "| status =", ped["status"])

print("run_once():", svc.dispatcher.run_once())
drv = svc.registry.driver_for("PDV")
drv.receive("5551999990001", "entendi", reference=mid)
print("drain_inbound():", svc.dispatcher.drain_inbound())
rep = svc.store.inbound_for("PDV", 5)
for r_ in rep:
    d = r_.to_public_dict()
    print("resposta: origem_atribuida =", d.get("origem"), "| mensagem =", d.get("message_id") or d.get("id_mensagem"),
          "| roteada_em =", bool(d.get("routed_at")))
st = svc.status()["fila"]["por_origem"]["PDV"]
print("fila PDV:", st)
print("duvidas_na_volta:", svc.status()["duvidas_na_volta"])
svc.close()
