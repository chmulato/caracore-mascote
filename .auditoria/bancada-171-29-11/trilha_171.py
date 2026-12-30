"""Bancada #171 (29/11/2026) - trilha real do nucleo 2.0 na estacao do dono.

Sem o Motorola na USB e sem a senha de app digitada no painel, o que da para medir
de verdade, com soquete de verdade e sem duble:

  * o padrao de fabrica (nenhuma porta aberta, nenhum arquivo criado por engano);
  * a recusa da fabrica quando o segredo pede selo ou quando o meio nao tem codigo;
  * o contrato HTTP real na porta da fila;
  * o motorista do celular falando o formato do fio sobre TCP real na 49998, com um
    par do outro lado que usa a mesma cifra e o mesmo envelope ponta a ponta;
  * a volta do comprovante pelo servidor HTTP real da porta dos comprovantes;
  * a descoberta por broadcast na 49999 sem nenhum celular do outro lado;
  * o portao do motorista de e-mail antes de qualquer conexao e o alcance de rede do
    Gmail sem nenhuma tentativa de login.

Nada aqui substitui o aparelho nem a caixa real: SMS da operadora, QR na tela do
celular e IMAP de verdade continuam nao medidos. O par TCP e codigo da casa dos
dois lados (protocol + crypto + e2e); quem falta e o Android.
"""

import base64
import json
import os
import socket
import ssl
import struct
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
HOME = Path(tempfile.mkdtemp(prefix="gaspar-171-"))
os.environ["GASPAR_HOME"] = str(HOME)
sys.path.insert(0, str(REPO))

REAL = Path(os.environ.get("APPDATA", "")) / "CaraCore" / "Gaspar"
BASE_ARQUIVOS = ("cycle_log.txt", "sms_config.json", "update.json")
T0 = time.time()


def marca():
    return "[+%6.2fs]" % (time.time() - T0)


def sha(p):
    return p.read_bytes().hex()[:12] if p.exists() else "AUSENTE"


def base_real(rotulo):
    print("%s base real %s: %s" % (
        marca(), rotulo,
        " ".join("%s=%s" % (n, sha(REAL / n)) for n in BASE_ARQUIVOS)))


def ouvindo(porta, proto="tcp"):
    out = subprocess.run(["netstat", "-ano", "-p", proto], capture_output=True,
                         text=True).stdout
    alvo = ":%d " % porta
    chave = "LISTENING" if proto == "tcp" else "Listening"
    return [ln.strip() for ln in out.splitlines()
            if alvo in ln and chave.upper() in ln.upper()]


def mapa_portas():
    return {p: (ouvindo(p) or ["-"])[0].split()[1] if ouvindo(p) else "fechada"
            for p in (8766, 8767, 49998)}


print("=" * 74)
print("BANCADA #171 - trilha real do nucleo (sem aparelho, sem credencial)")
head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=str(REPO),
                      capture_output=True, text=True).stdout.strip()
print("repo %s | HEAD %s | python %s" % (REPO, head, sys.version.split()[0]))
print("HOME de passagem:", HOME)
print("=" * 74)

# ---------------------------------------------------------------- B0/B1 fabrica
print("\n== B1  padrao de fabrica: arquivo nenhum ==")
base_real("antes")
print("%s portas antes de qualquer chamada:" % marca(), mapa_portas())

from gaspar.messaging.config import load_config  # noqa: E402
from gaspar.messaging.transports import TransportRegistry  # noqa: E402
from gaspar.messaging.transports.factory import construir, montar_registry  # noqa: E402
from gaspar.messaging.vault import KEY_FILENAME, Vault  # noqa: E402

cfg = load_config()
print("%s enabled=%s host=%s porta=%s meios_citados=%s" % (
    marca(), cfg.enabled, cfg.host, cfg.port, cfg.meios_citados))
montados = montar_registry(TransportRegistry(), cfg)
print("%s montar_registry com arquivo ausente devolve:" % marca(), montados)
print("%s arquivos que a leitura solta criou:" % marca(),
      sorted(p.name for p in HOME.iterdir()) or "nenhum")
print("%s portas depois da leitura:" % marca(), mapa_portas())

# ------------------------------------------------------------------- B2 recusas
print("\n== B2  fabrica recusa com o motivo no nome ==")
for nome, corpo in (
    ("android_lan", {"ligada": True, "segredo": "YWJjZGVmZ2hpamtsbW5vcA=="}),
    ("smtp_email", {"enabled": True, "password": "senha-que-ja-caiu"}),
    ("usb_modem", {}),
    ("bluetooth", {}),
):
    try:
        drv = construir(nome, corpo)
        print("%-12s -> MONTOU (%s)  <<< inesperado" % (nome, type(drv).__name__))
    except Exception as exc:
        print("%-12s -> recusa: %s" % (nome, str(exc)[:120]))
print("%s portas depois das recusas:" % marca(), mapa_portas())

# ------------------------------------------------------------ B3 chave do pareamento
from gaspar.sms import crypto, e2e, protocol, signing  # noqa: E402

segredo = base64.b64encode(os.urandom(32)).decode("ascii")
privada, publica = e2e.generate_keypair()
chave_celular = base64.b64encode(publica).decode("ascii")

print("\n== B3  trilha com o meio real do celular (par TCP na 49998) ==")
vault = Vault.load_or_create(HOME / KEY_FILENAME)
porta_comprovantes = 8766
(HOME / "messaging.json").write_text(json.dumps({
    "enabled": True,
    "transports": {"PDV": "android_lan", "HUB": "loopback", "INK": "smtp_email"},
    "transport_settings": {
        "android_lan": {
            "ligada": True, "host": "127.0.0.1", "porta": protocol.COMMAND_PORT,
            "descobrir": False, "espera_ack": 1.5, "timeout": 2.0,
            "segredo_sealed": vault.seal(segredo),
            "chave_celular": chave_celular, "exigir_e2e": True,
            "base_url": "http://127.0.0.1:%d" % porta_comprovantes,
        },
        "smtp_email": {"enabled": False, "smtp_host": "smtp.gmail.com",
                       "imap_host": "imap.gmail.com"},
    },
}, ensure_ascii=False, indent=2), encoding="utf-8")
print("%s messaging.json gravado com o segredo selado (texto aberto nunca entrou)" % marca())

from gaspar.messaging.service import MessagingService  # noqa: E402

svc = MessagingService.from_config()
logs = []
svc._log = lambda m: logs.append(str(m))
print("%s start() ->" % marca(), svc.start(start_round=False))
st = svc.status()
PORT = st["porta"]
print("%s porta do contrato: %s | meios montados: %s | nomes: %s" % (
    marca(), PORT, {o: m["meio"] for o, m in st["meios"].items()}, svc.registry.names()))


# ---------------------------------------------------------------- o par do celular
class ParCelular(threading.Thread):
    """Um lado Android em Python: mesma cifra, mesmo envelope, mesmo formato de fio."""

    def __init__(self, porta, chave_b64, privada_der):
        super().__init__(daemon=True)
        self.chave = crypto.key_from_base64(chave_b64)
        self.privada = privada_der
        self.vistos = []
        self.pedidos = []
        self._sock = socket.socket()
        self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._sock.bind(("127.0.0.1", porta))
        self._sock.listen(4)
        self.parado = False

    def run(self):
        while not self.parado:
            try:
                con, _ = self._sock.accept()
            except OSError:
                return
            self._conversa(con)

    def _ler(self, con, n):
        con.settimeout(3.0)
        pedacos = []
        falta = n
        while falta > 0:
            parte = con.recv(falta)
            if not parte:
                break
            pedacos.append(parte)
            falta -= len(parte)
        return b"".join(pedacos)

    def _conversa(self, con):
        try:
            cab = self._ler(con, 4)
            corpo = self._ler(con, struct.unpack(">I", cab)[0])
            dados = json.loads(crypto.decrypt(self.chave, corpo).decode("utf-8"))
        except Exception as exc:
            self.vistos.append("quadro nao abriu: %s: %s" % (
                exc.__class__.__name__, str(exc)[:120]))
            return
        ack = {"ok": False, "error": "envelope ausente"}
        ref = str(dados.get("id") or "")
        aberto = {}
        if dados.get("envelope"):
            try:
                aberto = json.loads(e2e.open_sealed(
                    self.privada, dados["envelope"], ref.encode("ascii")).decode("utf-8"))
                ack = {"ok": True, "id": ref, "status": "aceito"}
            except Exception as exc:
                aberto = {"erro": exc.__class__.__name__}
        self.pedidos.append({"id": ref, "campos": sorted(dados), "aberto": sorted(aberto)})
        self.vistos.append("id=%s seq=%s origem=%s base=%s byte_do_quadro=%d" % (
            ref[:10], dados.get("seq"), dados.get("origem"),
            "sim" if dados.get("base") else "nao", len(corpo)))
        try:
            con.sendall(protocol.frame(crypto.encrypt(self.chave, json.dumps(ack).encode())))
        except OSError:
            pass
        finally:
            con.close()

    def parar(self):
        self.parado = True
        try:
            self._sock.close()
        except OSError:
            pass


par = ParCelular(protocol.COMMAND_PORT, segredo, privada)
par.start()
print("%s par do celular ouvindo em 127.0.0.1:%d -> netstat:" % (
    marca(), protocol.COMMAND_PORT), (ouvindo(protocol.COMMAND_PORT) or ["?"])[0])

from gaspar.sms.config import SmsConfig  # noqa: E402
from gaspar.sms.server import SmsHttpServer  # noqa: E402

sms_cfg = SmsConfig()
sms_cfg.http_port = porta_comprovantes
servidor = SmsHttpServer(None, sms_cfg, host="127.0.0.1",
                         on_receipt=svc.registrar_comprovante)
servidor.start()
print("%s porta dos comprovantes de pe em %d (igual ao painel)" % (
    marca(), servidor.port))

# ------------------------------------------------------------ o contrato pelo HTTP
cred = svc.issue_credential("PDV")


def call(method, path, body=b"", token=None, secret=None, nonce=None, ts=None, sign=True):
    hdrs = {"Content-Type": "application/json"}
    if token:
        hdrs["X-Api-Token"] = token
    if sign and secret:
        hdrs[signing.TIMESTAMP_HEADER] = str(ts if ts is not None else int(time.time()))
        hdrs[signing.NONCE_HEADER] = nonce or base64.urlsafe_b64encode(os.urandom(9)).decode()
        hdrs[signing.SIGNATURE_HEADER] = signing.sign_request(
            secret.encode(), method, path, body,
            int(hdrs[signing.TIMESTAMP_HEADER]), hdrs[signing.NONCE_HEADER])
    req = urllib.request.Request("http://127.0.0.1:%d%s" % (PORT, path),
                                 data=body or None, headers=hdrs, method=method)
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        bruto = e.read()
        try:
            return e.code, json.loads(bruto.decode())
        except Exception:
            return e.code, {"bruto": bruto[:120].decode("utf-8", "replace")}


TEXTO = "Sua venda esta separada no caixa. \U0001F604 Retire ate fechar."
ext = "171-" + os.urandom(3).hex()
body = json.dumps({"origem": "PDV", "id_externo": ext,
                   "destino": "5551999990001", "mensagem": TEXTO}).encode()
code, out = call("GET", "/v2/health")
print("%s GET /v2/health sem credencial   -> %s %s" % (
    marca(), code, out.get("erro") or out.get("motivo") or list(out)))

code, out = call("POST", "/v2/messages", body, sign=False)
print("%s POST sem assinatura             -> %s %s" % (marca(), code, out.get("erro", "")))

code, out = call("POST", "/v2/messages", body, token=cred.token, secret=cred.secret)
mid = (out.get("pedido") or {}).get("id_mensagem") or ""
print("%s POST assinado                   -> %s criado=%s id=%s status=%s" % (
    marca(), code, out.get("criado"), mid[:10], (out.get("pedido") or {}).get("status")))


def na_fila():
    c, o = call("GET", "/v2/messages?origem=PDV&id_externo=" + ext, token=cred.token)
    itens = o.get("pedidos") or o.get("mensagens") or o.get("mensagem") or o.get("pedido") or []
    if isinstance(itens, dict):
        itens = [itens]
    for m in itens if isinstance(itens, list) else []:
        if m.get("id_mensagem") == mid or m.get("id") == mid:
            return c, m.get("status"), m.get("motivo"), m.get("transporte"), m
    return c, "?", "-", "-", o


t = time.time()
n = svc.dispatcher.run_once()
print("%s run_once() tratou %d pedido(s) em %.2fs" % (marca(), n, time.time() - t))
print("%s o par recebeu: %s" % (marca(), par.vistos[-1] if par.vistos else "NADA"))
print("%s campos do quadro visto pelo par: %s" % (
    marca(), par.pedidos[-1]["campos"] if par.pedidos else "-"))
print("%s envelope abriu do lado do celular? campos: %s" % (
    marca(), par.pedidos[-1]["aberto"] if par.pedidos else "-"))

c, estado, motivo, transporte, bruto = na_fila()
print("%s status na fila depois do envio  -> HTTP %s | %s | motivo=%s | meio=%s" % (
    marca(), c, estado, (motivo or "-")[:60], transporte or "-"))
if estado == "?":
    print("   corpo cru da consulta:", json.dumps(bruto, ensure_ascii=False)[:420])

ref = par.pedidos[-1]["id"] if par.pedidos else mid
blob = base64.b64encode(crypto.encrypt(
    crypto.key_from_base64(segredo),
    json.dumps({"id": ref, "status": "delivered", "detail": "bancada 171"}).encode())).decode()
req = urllib.request.Request("http://127.0.0.1:%d/api/mobile/receipt" % servidor.port,
                             data=json.dumps({"blob": blob}).encode(),
                             headers={"Content-Type": "application/json"})
try:
    with urllib.request.urlopen(req, timeout=5) as r:
        print("%s POST /api/mobile/receipt        -> %s %s" % (
            marca(), r.status, json.loads(r.read().decode())))
except urllib.error.HTTPError as e:
    print("%s POST /api/mobile/receipt        -> %s %s" % (
        marca(), e.code, e.read()[:120].decode("utf-8", "replace")))

c, estado, motivo, transporte, bruto = na_fila()
print("%s status depois do comprovante    -> HTTP %s | %s | motivo=%s | meio=%s" % (
    marca(), c, estado, (motivo or "-")[:60], transporte or "-"))

code, out = call("GET", "/v2/events?origem=PDV", token=cred.token)
print("%s GET /v2/events (HTTP %s) - historia do pedido:" % (marca(), code))
for ev in out.get("eventos", []):
    print("    seq=%s %-9s status=%-8s meio=%-12s motivo=%s" % (
        ev.get("seq"), ev.get("evento"), ev.get("status"), ev.get("transporte") or "-",
        (ev.get("motivo") or "-")[:60]))
code, out = call("GET", "/v2/replies?origem=PDV", token=cred.token)
print("%s GET /v2/replies                 -> %s %s" % (
    marca(), code, json.dumps(out, ensure_ascii=False)[:160]))

# ------------------------------------------------- descoberta sem celular na rede
print("\n== B4  descoberta real na 49999 sem aparelho do outro lado ==")
from gaspar.messaging.transports.android_lan import AndroidLanTransportDriver, LanSettings  # noqa: E402

solto = AndroidLanTransportDriver(LanSettings(
    ligada=True, host="", descobrir=True, segredo=segredo,
    chave_celular=chave_celular, timeout=2.0, timeout_descoberta=1.6))
t = time.time()
h = solto.testar_acesso()
print("%s testar_acesso() em %.2fs -> disponivel=%s motivo=%s" % (
    marca(), time.time() - t, h.available, (h.reason or "-")[:120]))
t = time.time()
r = solto.submit(type("M", (), {"origem": "PDV", "recipient": "5551999990001",
                                "text": TEXTO, "id": "sem-fila", "external_id": "x",
                                "created_at": int(time.time())})())
print("%s submit() sem celular -> %s | %s | %.2fs" % (
    marca(), r.outcome, (r.reason or "-")[:110], time.time() - t))

# ------------------------------------------------------------------- B5 e-mail
print("\n== B5  portao do e-mail e alcance do Gmail (zero login) ==")
from gaspar.messaging.transports.smtp_email import EmailBridgeDriver, EmailSettings  # noqa: E402

for corpo, rotulo in (
    ({"enabled": True, "smtp_host": "smtp.gmail.com", "imap_host": "imap.gmail.com",
      "user": "conta@gmail.com"}, "ligada, chave fora de alcance desligada"),
    ({"enabled": True, "fora_do_alcance": True, "smtp_host": "smtp.gmail.com",
      "imap_host": "imap.gmail.com"}, "fora de alcance ligado, campos vazios"),
):
    drv = EmailBridgeDriver(EmailSettings.from_dict(corpo))
    h = drv.health()
    print("%-42s -> disponivel=%s | %s" % (rotulo, h.available, (h.reason or "-")[:120]))
conectados = []
for host, porta in (("smtp.gmail.com", 465), ("imap.gmail.com", 993)):
    t = time.time()
    try:
        contexto = ssl.create_default_context()
        with socket.create_connection((host, porta), timeout=6) as bruto:
            with contexto.wrap_socket(bruto, server_hostname=host) as tls:
                versao = tls.version()
                emitido = dict(x[0] for x in tls.getpeercert().get("issuer", ()))
        conectados.append("%s:%d TLS %s emitido por %s em %.2fs (zero tentativa de login)" % (
            host, porta, versao, emitido.get("organizationName") or "?", time.time() - t))
    except Exception as exc:
        conectados.append("%s:%d FALHOU %s: %s" % (host, porta, exc.__class__.__name__, str(exc)[:60]))
for linha in conectados:
    print("  alcance:", linha)

# ------------------------------------------------------------------- B6 limpeza
print("\n== B6  fechamento ==")
print("%s log interno da fila (ultimas 4):" % marca())
for ln in logs[-4:]:
    print("   ", ln[:160])
print("%s portas com tudo de pe:" % marca(), mapa_portas())
svc.stop()
svc.close()
servidor.stop()
par.parar()
time.sleep(0.4)
print("%s portas depois de stop/close:" % marca(), mapa_portas())
print("%s arquivos da pasta de passagem:" % marca(), sorted(p.name for p in HOME.iterdir()))
print("%s arquivo de config tem segredo aberto?" % marca(),
      "SIM" if segredo in (HOME / "messaging.json").read_text(encoding="utf-8") else "nao")
base_real("depois")
print("%s total da trilha: %.1fs" % (marca(), time.time() - T0))
