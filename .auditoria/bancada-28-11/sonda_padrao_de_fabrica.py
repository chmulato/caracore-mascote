"""Sonda de bancada (#171) - linha "Padrao de fabrica" e consulta de reserva.

Tudo roda com GASPAR_HOME em pasta de passagem. Nada aqui le ou escreve a base
real, e nada abre conexao de rede de saida. A sonda imita a sequencia de boot do
painel: carregar a configuracao, montar o servico e perguntar o que ele monta.
"""

import hashlib
import json
import os
import socket
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
HOME = Path(tempfile.mkdtemp(prefix="gaspar-bancada-"))
os.environ["GASPAR_HOME"] = str(HOME)
sys.path.insert(0, str(REPO))

PORTS = (49998, 49999, 8766, 8767)
REAL = Path(os.environ.get("APPDATA", "")) / "CaraCore" / "Gaspar"
REAL_FILES = ("cycle_log.txt", "sms_config.json", "update.json")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()[:12] if path.exists() else "AUSENTE"


def tcp(port):
    s = socket.socket()
    s.settimeout(0.6)
    try:
        s.connect(("127.0.0.1", port))
        return "ABRIU"
    except ConnectionRefusedError:
        return "recusada"
    except socket.timeout:
        return "timeout"
    except OSError as exc:
        return "erro %s" % exc.errno
    finally:
        s.close()


def census(titulo):
    print("-- portas (%s): %s" % (titulo, " ".join("%d=%s" % (p, tcp(p)) for p in PORTS)))


def listing():
    return sorted(p.name for p in HOME.iterdir())


print("HOME de passagem:", HOME)
print("base real antes:", " ".join("%s=%s" % (n, sha(REAL / n)) for n in REAL_FILES))
census("antes de qualquer import")

from gaspar.messaging.config import load_config, default_config_path  # noqa: E402
from gaspar.messaging.service import MessagingService  # noqa: E402
from gaspar.messaging import convivencia  # noqa: E402

cfg = load_config()
print("messaging.json esperado em:", default_config_path())
print("existe?", default_config_path().exists())
print("enabled =", cfg.enabled, "| host =", cfg.host, "| porta =", cfg.port)
print("meios por origem:", json.dumps(cfg.transports, ensure_ascii=False, sort_keys=True))
print("arquivos apos carregar a config:", listing())

service = MessagingService.from_config()
meios = service.montar_meios()
print("montar_meios() devolveu:", meios)
print("arquivos apos montar o servico:", listing())
census("com o servico montado, motor desligado")
st = service.status()
print("status: ativo=%s rodando=%s porta=%s credenciais=%s fila=%s"
      % (st["ativo"], st["rodando"], st["porta"], st["credenciais"], st["fila"]))
service.close()
census("depois de close()")

# ---------------------------------------------------------------- reserva 2.0
print()
print("== consulta de reserva (regra da 49998), so configuracao ==")
print("motor desligado  -> celular_reservado =", convivencia.celular_reservado(cfg))
ligado = load_config()
ligado.enabled = True
ligado.transports = {origem: "android_lan" for origem in ("pdv", "hub")}
print("motor ligado com android_lan -> celular_reservado =",
      convivencia.celular_reservado(ligado))
print("motivo:", convivencia.motivo_celular_reservado(ligado))
ligado2 = load_config()
ligado2.enabled = True
ligado2.transports = {"pdv": "email"}
print("motor ligado so com e-mail -> celular_reservado =",
      convivencia.celular_reservado(ligado2), "| origens com celular =",
      convivencia.origens_com_celular(ligado2))

print()
print("arquivos na pasta de passagem no fim:", listing())
print("base real depois:", " ".join("%s=%s" % (n, sha(REAL / n)) for n in REAL_FILES))
census("no fim da sonda")
