"""Sonda da #171: onde a porta dos comprovantes nasce e o que sobra do recado no disco.

Mesma linha de codigo do painel (gaspar/app.py:808), sem passar host de proposito,
para medir o endereco que o netstat mostra. Depois: varre a pasta de passagem atras
do numero e do texto do pedido, para dizer com numero o que fica gravado.
"""

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
from gaspar.sms.config import SmsConfig  # noqa: E402
from gaspar.sms.server import SmsHttpServer  # noqa: E402

NUMERO = "5551999990001"
TEXTO = "Sua venda esta separada no caixa."

print("== porta dos comprovantes montada como o painel monta (sem host) ==")
cfg = SmsConfig()
cfg.http_port = 0
srv = SmsHttpServer(None, cfg, on_receipt=lambda corpo: False)
print("   SmsHttpServer() sem argumento host -> bind padrao:",
     inspect_bind := getattr(srv._httpd, "server_address", None))
srv.start()
out = subprocess.run(["netstat", "-ano", "-p", "tcp"], capture_output=True, text=True).stdout
alvo = ":%d " % srv.port
linhas = [ln.strip() for ln in out.splitlines() if alvo in ln and "LISTENING" in ln.upper()]
print("   porta real:", srv.port, "| netstat:", linhas or "nenhuma linha")
try:
    import urllib.request
    with urllib.request.urlopen("http://127.0.0.1:%d/api/health" % srv.port, timeout=4) as r:
        print("   GET /api/health do loopback ->", r.status)
except Exception as exc:
    print("   GET /api/health do loopback -> falhou:", exc.__class__.__name__, str(exc)[:80])
srv.stop()

print("\n== o que sobra do recado no disco de uma trilha real ==")
casas = sorted(Path(tempfile.gettempdir()).glob("gaspar-171-*"), key=lambda p: p.stat().st_mtime)
casa = casas[-1]
print("   pasta:", casa)
for f in sorted(casa.iterdir()):
    bruto = f.read_bytes()
    achou_numero = NUMERO.encode() in bruto
    achou_texto = TEXTO.encode("utf-8") in bruto
    mascarado = bool(re.search(rb"55519\+|55519\*|\*\*\*\*90001", bruto))
    print("   %-24s %7d B | numero cru=%s | texto cru=%s | mascara vista=%s" % (
        f.name, len(bruto), achou_numero, achou_texto, mascarado))
db = casa / "messaging.db"
if db.exists():
    import sqlite3
    con = sqlite3.connect(str(db))
    tabelas = [r[0] for r in con.execute(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
    print("   tabelas:", tabelas)
    for tab in tabelas:
        colunas = [r[1] for r in con.execute("PRAGMA table_info(%s)" % tab)]
        sensiveis = [c for c in ("recipient", "telefone", "numero", "texto", "message")
                     if c in colunas]
        mostrar = [c for c in ("origem", "id_externo", "status", "motivo", "transport")
                   if c in colunas] + sensiveis
        total = len(list(con.execute("SELECT 1 FROM %s" % tab)))
        print("   %s: %d linha(s) | colunas=%s" % (tab, total, colunas))
        if not mostrar:
            continue
        for ln in con.execute("SELECT %s FROM %s LIMIT 3" % (",".join(mostrar), tab)):
            corpo = {}
            for c, v in zip(mostrar, ln):
                corpo[c] = (str(v)[:5] + "***") if (c in sensiveis and v) else (
                    str(v)[:44] if v is not None else None)
            print("     ", json.dumps(corpo, ensure_ascii=False))
    con.close()
audit = casa / "messaging_audit.jsonl"
if audit.exists():
    print("   linhas do audit:", len(audit.read_text(encoding="utf-8").splitlines()))
    for ln in audit.read_text(encoding="utf-8").splitlines()[:4]:
        print("     ", ln[:190])
