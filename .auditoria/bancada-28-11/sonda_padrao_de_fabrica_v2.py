"""Sonda de bancada v2 (#171) - linha "Padrao de fabrica" e regra da 49998.

Corrige dois erros da v1: o census de porta era por connect() (que nesta estacao
devolvia timeout em vez de recusa) e a reserva usava chaves de origem minusculas.
Agora o census sai do netstat, que e a lista autoritativa de sockets, e as origens
vem do proprio modelo. GASPAR_HOME em pasta de passagem; a base real so e lida para
hash de antes/depois.
"""

import hashlib
import os
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
HOME = Path(tempfile.mkdtemp(prefix="gaspar-bancada2-"))
os.environ["GASPAR_HOME"] = str(HOME)
sys.path.insert(0, str(REPO))

REAL = Path(os.environ.get("APPDATA", "")) / "CaraCore" / "Gaspar"
REAL_FILES = ("cycle_log.txt", "sms_config.json", "update.json")
PORTS = ("49998", "49999", "8766", "8767")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()[:12] if path.exists() else "AUSENTE"


def census(titulo):
    linhas = []
    for proto in ("-p tcp", "-p udp"):
        out = subprocess.run(["netstat", "-ano", *proto.split()], capture_output=True,
                             text=True, shell=False).stdout
        for ln in out.splitlines():
            if "LISTENING" in ln.upper() or proto == "-p udp":
                for p in PORTS:
                    if ":" + p in ln:
                        linhas.append(ln.strip())
    print("-- census de portas (%s): %s" % (titulo, "nenhuma das quatro na lista" if not linhas else linhas))


def listing(rotulo):
    print("   arquivos %-26s: %s" % (rotulo, sorted(p.name for p in HOME.iterdir()) or "pasta vazia"))


print("HOME de passagem:", HOME)
print("base real antes :", " ".join("%s=%s" % (n, sha(REAL / n)) for n in REAL_FILES))
census("antes de importar nada")

from gaspar.messaging import convivencia  # noqa: E402
from gaspar.messaging.config import load_config, default_config_path  # noqa: E402
from gaspar.messaging.model import ORIGENS  # noqa: E402
from gaspar.messaging.service import MessagingService  # noqa: E402

print("origens do modelo:", ORIGENS)
print("messaging.json existe antes de qualquer gravacao?", default_config_path().exists())
cfg = load_config()
print("enabled =", cfg.enabled, "| host =", cfg.host, "| porta =", cfg.port,
      "| transports =", cfg.transports, "| exige_assinatura =", cfg.require_signed_requests)
listing("apos load_config()")

service = MessagingService.from_config()
listing("apos from_config()")
print("montar_meios() devolveu:", service.montar_meios())
listing("apos montar_meios()")
census("com o servico montado e o motor desligado")
service.close()
census("depois de close()")

print()
print("== regra da 49998 so por configuracao (nenhuma conexao aberta) ==")
print("padrao de fabrica      -> reservado =", convivencia.celular_reservado(cfg),
      "| motivo =", repr(convivencia.motivo_celular_reservado(cfg)))

# config escrita em disco: o caminho real do painel, lido pelo loader
HOME.mkdir(parents=True, exist_ok=True)
(HOME / "messaging.json").write_text(
    '{"enabled": true, "transports": {"PDV": "android_lan", "HUB": "android_lan"}}',
    encoding="utf-8")
ligado = load_config()
print("arquivo com motor ligado -> enabled =", ligado.enabled,
      "| reservado =", convivencia.celular_reservado(ligado),
      "| origens =", convivencia.origens_com_celular(ligado))
print("motivo:", convivencia.motivo_celular_reservado(ligado))
(HOME / "messaging.json").write_text('{"enabled": true, "transports": {"PDV": "email"}}',
                                     encoding="utf-8")
so_email = load_config()
print("motor ligado so com e-mail -> reservado =", convivencia.celular_reservado(so_email),
      "| origens =", convivencia.origens_com_celular(so_email))
(HOME / "messaging.json").write_text('{"enabled": false, "transports": {"PDV": "android_lan"}}',
                                     encoding="utf-8")
desligado = load_config()
print("android_lan com motor desligado -> reservado =", convivencia.celular_reservado(desligado))

print()
print("== caixa de entrada do painel: o que o QR precisa ==")
print("porta local padrao do contrato 2.0:", cfg.port)
listing("no fim da sonda")
print("base real depois:", " ".join("%s=%s" % (n, sha(REAL / n)) for n in REAL_FILES))
census("no fim da sonda")
