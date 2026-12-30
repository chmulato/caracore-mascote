"""Sonda independente da Fase Alpha: nao usa os testes do repo.

Cada checagem imprime LINHA/RECUSO. Roda em pasta temporaria; nada do usuario e
tocado.
"""

from __future__ import annotations

import json
import os
import pathlib
import secrets
import shutil
import sqlite3
import sys
import tempfile
import time
from http.client import HTTPConnection

WORKTREE = sys.argv[1]
sys.path.insert(0, WORKTREE)

from gaspar.sms import signing  # noqa: E402
from gaspar.messaging.config import MessagingConfig, is_loopback_host  # noqa: E402
from gaspar.messaging.local_api import MessagingApi  # noqa: E402
from gaspar.messaging.model import STATUS_FILA, STATUS_INCERTO  # noqa: E402
from gaspar.messaging.service import MessagingService  # noqa: E402
from gaspar.messaging.transport import Health, SmsTransportDriver, accepted, rejected, unknown  # noqa: E402
from gaspar.messaging.transports import TransportRegistry  # noqa: E402

NUMERO = "11988887777"
OUTRO = "21977776666"
CONTEUDO = "CONTEUDO-DA-SONDA-INDEPENDENTE"
HOME = tempfile.mkdtemp(prefix="sonda-alpha-")
os.environ["GASPAR_HOME"] = HOME

resultado = []


def checa(nome, ok, detalhe=""):
    resultado.append((nome, bool(ok), detalhe))
    print(f"{'LINHA ' if ok else 'RECUSO'} | {nome}" + (f" | {detalhe}" if detalhe else ""))


class Motor(SmsTransportDriver):
    """Meio de ensaio: devolve o que estiver combinado para aquele pedido."""

    def __init__(self, nome, plano=None, pronto=True):
        self.name = nome
        self.device_id = nome + "-dev"
        self.pronto = pronto
        self.plano = dict(plano or {})
        self.enviados = []

    def health(self):
        if not self.pronto:
            return Health(False, "aparelho fora do ar")
        return Health(True)

    def submit(self, message):
        self.enviados.append(message.id)
        fila = self.plano.get(message.id)
        if fila:
            return fila.pop(0)
        return accepted("fora do plano")

    def vezes(self, message_id):
        return self.enviados.count(message_id)


def chamador(port, token, secret):
    def chamar(metodo, caminho, corpo=None, *, assinar=True, nonce=None, momento=None, assinatura=None):
        bruto = None if corpo is None else json.dumps(corpo).encode("utf-8")
        cab = {"Content-Type": "application/json"} if bruto is not None else {}
        if token:
            cab["X-Api-Token"] = token
        if assinar and metodo == "POST":
            valor_nonce = nonce or secrets.token_hex(8)
            instante = int(time.time()) if momento is None else momento
            valor = assinatura or signing.sign_request(
                secret.encode("utf-8"), metodo, caminho, bruto or b"", instante, valor_nonce
            )
            cab[signing.TIMESTAMP_HEADER] = str(instante)
            cab[signing.NONCE_HEADER] = valor_nonce
            cab[signing.SIGNATURE_HEADER] = valor
        conexao = HTTPConnection("127.0.0.1", port, timeout=5)
        conexao.request(metodo, caminho, body=bruto, headers=cab)
        resposta = conexao.getresponse()
        texto = resposta.read().decode("utf-8")
        conexao.close()
        try:
            return resposta.status, json.loads(texto)
        except ValueError:
            return resposta.status, {"_bruto": texto}

    return chamar


def novo_pedido(chamar, externo, numero=NUMERO, texto=CONTEUDO):
    codigo, corpo = chamar("POST", "/v2/messages", {"id_externo": externo, "destino": numero, "mensagem": texto})
    assert codigo == 202, (codigo, corpo)
    return corpo["pedido"]["id_mensagem"]


# 1) Padrao desligado ------------------------------------------------------
padrao = MessagingConfig()
checa("config nasce com a barra desligada", padrao.enabled is False)
checa("host padrao e loopback e 0.0.0.0 e recusado", padrao.host == "127.0.0.1" and is_loopback_host("0.0.0.0") is False)
checa("host fora de loopback volta para 127.0.0.1", MessagingConfig(host="0.0.0.0").host == "127.0.0.1")
checa("assinatura e obrigatoria por padrao", padrao.require_signed_requests is True)

fora = MessagingService(MessagingConfig(), home=pathlib.Path(HOME) / "off")
checa("start() desligado nao abre porta nem roda ronda", fora.start() is False and fora.api is None)
fora.close()

# 2) Servico ligado com um meio por origem --------------------------------
motor_pdv = Motor("sonda_pdv")
motor_hub = Motor("sonda_hub")
reg = TransportRegistry()
reg.register(motor_pdv)
reg.register(motor_hub)
config = MessagingConfig(
    enabled=True,
    transports={"PDV": "sonda_pdv", "HUB": "sonda_hub"},
    daily_limit_per_origin=300,
    max_attempts=2,
)
servico = MessagingService(config, home=pathlib.Path(HOME) / "on", registry=reg)
amarrado = servico.bind_transports()
checa("a configuracao amarra um meio por origem", amarrado == {"PDV": "sonda_pdv", "HUB": "sonda_hub"}, str(amarrado))
desconhecido = MessagingService(MessagingConfig(enabled=True, transports={"PDV": "nao_existe"}), home=pathlib.Path(HOME) / "off")
checa("meio inexistente deixa a origem desligada sem estourar", desconhecido.bind_transports() == {"PDV": "", "HUB": ""})
desconhecido.close()

servico.start(open_port=False, start_round=False)
api = MessagingApi(servico, port=0)
api.start()
porta = api.port
cred_pdv = servico.issue_credential("PDV")
cred_hub = servico.issue_credential("HUB")
pdv = chamador(porta, cred_pdv.token, cred_pdv.secret)
hub = chamador(porta, cred_hub.token, cred_hub.secret)

codigo, corpo = pdv("GET", "/v2/health")
checa("health nao vaza numero, texto nem credencial", codigo == 200 and all(
    termo not in json.dumps(corpo, ensure_ascii=False)
    for termo in (NUMERO, CONTEUDO, cred_pdv.token, cred_pdv.secret, cred_hub.token)
))

# 3) Isolamento por origem -------------------------------------------------
id_pdv = novo_pedido(pdv, "VENDA-1")
codigo, pedido = pdv("GET", f"/v2/messages/{id_pdv}")
checa("202 e leitura mostram o pedido mascarado", codigo == 200 and pedido["pedido"]["destino"].endswith("7777") and CONTEUDO not in json.dumps(pedido, ensure_ascii=False))
codigo, _ = hub("GET", f"/v2/messages/{id_pdv}")
checa("HUB nao enxerga pedido do PDV pelo id", codigo == 404, str(codigo))
codigo, _ = hub("GET", "/v2/messages?id_externo=VENDA-1")
checa("HUB nao enxerga pedido do PDV pelo id_externo", codigo == 404, str(codigo))
codigo, eventos_hub = hub("GET", "/v2/events")
checa("trilha de eventos do HUB continua vazia", codigo == 200 and eventos_hub["eventos"] == [])
codigo, eventos_pdv = pdv("GET", "/v2/events")
checa("PDV ve o proprio evento com o id_externo dele", codigo == 200 and [e["id_externo"] for e in eventos_pdv["eventos"]] == ["VENDA-1"])
codigo, na_moeda = chamador(porta, "", "")("GET", "/v2/events")
checa("sem token nao ha leitura nenhuma", codigo == 401, str(codigo))

# 4) Origem no corpo nao manda nada ---------------------------------------
antes = servico.store.day_count("PDV")
codigo, recusado = pdv("POST", "/v2/messages", {"origem": "HUB", "id_externo": "VENDA-2", "destino": NUMERO, "mensagem": CONTEUDO})
checa("origem trocada no corpo da 403", codigo == 403 and recusado.get("codigo") == "origem_diferente", str(codigo))
checa("o 403 nao gasta cota nem entra na fila", servico.store.day_count("PDV") == antes)

# 5) Assinatura e repeticao ------------------------------------------------
codigo, _ = pdv("POST", "/v2/messages", {"id_externo": "X", "destino": NUMERO, "mensagem": CONTEUDO}, assinar=False)
checa("POST sem assinatura da 401", codigo == 401, str(codigo))
codigo, _ = pdv("POST", "/v2/messages", {"id_externo": "X", "destino": NUMERO, "mensagem": CONTEUDO}, assinatura="0" * 64)
checa("assinatura errada da 401", codigo == 401, str(codigo))
codigo, _ = pdv("POST", "/v2/messages", {"id_externo": "X", "destino": NUMERO, "mensagem": CONTEUDO}, momento=int(time.time()) - 3600)
checa("assinatura velha da 401", codigo == 401, str(codigo))
nonce_unico = secrets.token_hex(8)
pdv("POST", "/v2/messages", {"id_externo": "REPETE-1", "destino": NUMERO, "mensagem": CONTEUDO}, nonce=nonce_unico)
codigo, replay = pdv("POST", "/v2/messages", {"id_externo": "REPETE-2", "destino": OUTRO, "mensagem": CONTEUDO}, nonce=nonce_unico)
checa("repeticao de nonce da 401 e nao entra na fila", codigo == 401 and "repetido" in str(replay.get("error", "")), str(codigo))
codigo, _ = chamador(porta, cred_pdv.token, "segredo-de-outro")("POST", "/v2/messages", {"id_externo": "X", "destino": NUMERO, "mensagem": CONTEUDO})
checa("token valido com segredo errado da 401", codigo == 401, str(codigo))
lista = json.dumps(["nao", "sou", "objeto"]).encode("utf-8")
momento = int(time.time())
valor_nonce = secrets.token_hex(8)
assinatura_lista = signing.sign_request(cred_pdv.secret.encode("utf-8"), "POST", "/v2/messages", lista, momento, valor_nonce)
conexao = HTTPConnection("127.0.0.1", porta, timeout=5)
conexao.request(
    "POST",
    "/v2/messages",
    body=lista,
    headers={
        "Content-Type": "application/json",
        "X-Api-Token": cred_pdv.token,
        signing.TIMESTAMP_HEADER: str(momento),
        signing.NONCE_HEADER: valor_nonce,
        signing.SIGNATURE_HEADER: assinatura_lista,
    },
)
resposta = conexao.getresponse()
codigo_lista = resposta.status
resposta.read()
conexao.close()
codigo_vazio = pdv("POST", "/v2/messages", None)[0]
checa("corpo assinado que nao e objeto da 400", codigo_lista == 400, str(codigo_lista))
checa("POST sem corpo da 400 antes de gastar assinatura", codigo_vazio == 400, str(codigo_vazio))

# 6) As quatro saidas e a unica chance automatica -------------------------
motor_pdv.plano[id_pdv] = [accepted("aceito pelo aparelho")]
servico.dispatcher.run_once()
checa("o pedido vai ao meio da origem dele uma vez", motor_pdv.vezes(id_pdv) == 1)
checa("'aceito' vira 'enviado'", servico.store.get("PDV", id_pdv).status == "enviado")

id_duvida = novo_pedido(pdv, "VENDA-DUVIDA")
motor_pdv.plano[id_duvida] = [unknown("sem confirmacao")]
for _ in range(6):  # a ronda trata um pedido por origem; esvazia o que ficou de antes
    if servico.store.get("PDV", id_duvida).status != STATUS_FILA:
        break
    servico.dispatcher.run_once()
checa("'incerto' vira duvida na fila", servico.store.get("PDV", id_duvida).status == STATUS_INCERTO)
servico.dispatcher.run_once()
servico.dispatcher.run_once()
checa("'incerto' nunca reenvia sozinho", motor_pdv.vezes(id_duvida) == 1, f"vezes={motor_pdv.vezes(id_duvida)}")
checa("'incerto' nunca troca de meio sozinho", motor_hub.enviados == [] and servico.store.get("PDV", id_duvida).status == STATUS_INCERTO)

codigo, _ = hub("POST", f"/v2/messages/{id_duvida}/confirm", {"status": "entregue"})
checa("o outro produto nao confirma pedido alheio", codigo == 404, str(codigo))
codigo, _ = pdv("POST", f"/v2/messages/{id_duvida}/confirm", {"status": "talvez"})
checa("confirmar com status que nao existe da 400", codigo == 400, str(codigo))
codigo, _ = pdv("POST", f"/v2/messages/{id_pdv}/confirm", {"status": "entregue"})
checa("confirmar o que nao esta em duvida da 409", codigo == 409, str(codigo))
codigo, confirmado = pdv("POST", f"/v2/messages/{id_duvida}/confirm", {"status": "entregue", "motivo": "visto no aparelho"})
checa("conferencia humana fecha como entregue", codigo == 200 and servico.store.get("PDV", id_duvida).status == "entregue")
checa("depois de fechado nao se mexe mais", pdv("POST", f"/v2/messages/{id_duvida}/confirm", {"status": "falhou"})[0] == 409)

id_recusa = novo_pedido(pdv, "VENDA-RECUSA")
motor_pdv.plano[id_recusa] = [rejected("aparelho recusou"), rejected("aparelho recusou")]
servico.dispatcher.run_once()
checa("'recusado' volta para a fila", servico.store.get("PDV", id_recusa).status == STATUS_FILA)
servico.dispatcher.run_once()
checa("sem tentativas restantes fecha como falhou", servico.store.get("PDV", id_recusa).status == "falhou")
checa("meio recusado e enviado no maximo max_attempts vezes", motor_pdv.vezes(id_recusa) == 2, f"vezes={motor_pdv.vezes(id_recusa)}")

id_erro = novo_pedido(pdv, "VENDA-ERRO")


class MotorQueEstoura(Motor):
    def submit(self, message):
        self.enviados.append(message.id)
        raise RuntimeError("explode depois de entregar ao modem")


estoura = MotorQueEstoura("sonda_estoura")
reg.register(estoura)
reg.bind("HUB", "sonda_estoura")
id_hub = novo_pedido(hub, "VENDA-HUB")
servico.dispatcher.run_once()
checa("excecao no meio vira duvida, nunca reenvio", servico.store.get("HUB", id_hub).status == STATUS_INCERTO and estoura.vezes(id_hub) == 1)

# 7) Meio indisponivel nao gasta o pedido ---------------------------------
motor_pdv.pronto = False
id_off = novo_pedido(pdv, "VENDA-OFF")
servico.dispatcher.run_once()
checa("meio fora do ar devolve o pedido para a fila", servico.store.get("PDV", id_off).status == STATUS_FILA)
checa("meio fora do ar nao entrega ao aparelho", motor_pdv.vezes(id_off) == 0)
motor_pdv.pronto = True

# 8) Volta de um corte de energia -----------------------------------------
api.stop()
servico.close()
id_enviando = None
caindo = None


def reabrir(plano=None):
    m = Motor("sonda_pdv", plano)
    r = TransportRegistry()
    r.register(m)
    r.register(Motor("sonda_hub"))
    return m, MessagingService(
        MessagingConfig(enabled=True, transports={"PDV": "sonda_pdv", "HUB": "sonda_hub"}),
        home=pathlib.Path(HOME) / "on",
        registry=r,
    )


motor_volta, caindo = reabrir()
travado = caindo.store.claim_next("PDV")
id_travado = travado.id if travado else ""
checa("o pedido sai da fila como 'enviando'", id_travado and caindo.store.get("PDV", id_travado).status == "enviando", str(id_travado))
caindo.close()  # o pedido fica gravado como 'enviando', igual a uma queda de energia

motor_volta2, de_volta = reabrir({id_travado: [accepted("se reenviasse, apareceria aqui")]})
parados = de_volta.store.reconcile_after_restart()
checa("o que estava 'enviando' volta como duvida", parados >= 1 and de_volta.store.get("PDV", id_travado).status == STATUS_INCERTO, f"parados={parados}")
checa("reconciliar de novo nao mexe em nada", de_volta.store.reconcile_after_restart() == 0)
de_volta.start(open_port=False, start_round=False)
de_volta.dispatcher.run_once()
de_volta.dispatcher.run_once()
checa("na volta nada e reenviado ao meio", motor_volta2.vezes(id_travado) == 0 and motor_volta2.enviados == [], str(motor_volta2.enviados))

# 9) Cota por origem ------------------------------------------------------
motor_cota = Motor("sonda_pdv")
reg_cota = TransportRegistry()
reg_cota.register(motor_cota)
limitada = MessagingService(
    MessagingConfig(enabled=True, daily_limit_per_origin=1, transports={"PDV": "sonda_pdv"}),
    home=pathlib.Path(HOME) / "cota",
    registry=reg_cota,
)
limitada.start(open_port=False, start_round=False)
api_cota = MessagingApi(limitada, port=0)
api_cota.start()
cref_c = limitada.issue_credential("PDV")
cref_h = limitada.issue_credential("HUB")
c = chamador(api_cota.port, cref_c.token, cref_c.secret)
h = chamador(api_cota.port, cref_h.token, cref_h.secret)
codigo1 = c("POST", "/v2/messages", {"id_externo": "C1", "destino": NUMERO, "mensagem": CONTEUDO})[0]
codigo2 = c("POST", "/v2/messages", {"id_externo": "C2", "destino": NUMERO, "mensagem": CONTEUDO})[0]
codigo3 = h("POST", "/v2/messages", {"id_externo": "C3", "destino": NUMERO, "mensagem": CONTEUDO})[0]
checa("cota diaria estoura so para a origem que esgotou", (codigo1, codigo2, codigo3) == (202, 429, 202), f"{codigo1}/{codigo2}/{codigo3}")
api_cota.stop()
limitada.close()
de_volta.close()

# 10) Nada em claro no disco ------------------------------------------------
caminhos = sorted(p for p in pathlib.Path(HOME).rglob("*") if p.is_file())
proibidos = [NUMERO, OUTRO, CONTEUDO, cred_pdv.token, cred_pdv.secret, cred_hub.token, cred_hub.secret, "VENDA-1", "REPETE-1"]
vazamentos = [f"{caminho.name}:{termo}" for caminho in caminhos for termo in proibidos if termo.encode("utf-8") in caminho.read_bytes()]
checa(f"nenhum dado sensivel em claro nos {len(caminhos)} arquivos gravados", not vazamentos, ",".join(vazamentos))

con = sqlite3.connect(pathlib.Path(HOME) / "on" / "messaging.db")
tabelas = sorted(r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'"))
colunas = [r[1] for r in con.execute("PRAGMA table_info(messages)")]
amostra = con.execute("SELECT external_id_enc, recipient_enc, text_enc FROM messages LIMIT 1").fetchone()
con.close()
checa("fila grava numero, texto e id_externo cifrados", "recipient_enc" in colunas and "text_enc" in colunas and all(amostra) and all(NUMERO not in str(v) and CONTEUDO not in str(v) for v in amostra), ",".join(tabelas))

shutil.rmtree(HOME, ignore_errors=True)
linhas = sum(1 for _, ok, _ in resultado if ok)
print(f"\nTOTAL: {linhas}/{len(resultado)} checagens em claro")
sys.exit(0 if linhas == len(resultado) else 1)
