# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Cara Core Informática - Christian Vladimir Uhdre Mulato

"""Retrocompatibilidade: o app 1.74 continua falando com a ponte e com a barra 2.0.

O celular de mentira aqui e o aplicativo antigo: guarda **uma** chave para a loja
inteira, nao conhece ``PareamentoPorOrigem`` e le do comando so os campos que a
1.74 conhece. Tudo roda em 127.0.0.1 com cifra real; nenhum SMS sai, nenhum chip
e tocado e nenhuma rede externa e aberta.
"""

from __future__ import annotations

import base64
import json
import socket
import struct
import tempfile
import threading
import unittest
from pathlib import Path

from gaspar.messaging.config import MessagingConfig
from gaspar.messaging.model import (
    ORIGENS_CONHECIDAS,
    Message,
    origem_somente_leitura,
    validar_origem,
)
from gaspar.messaging.transports.android_lan import AndroidLanTransportDriver, LanSettings
from gaspar.sms import crypto, e2e, protocol
from gaspar.sms.audit import AuditLog
from gaspar.sms.bridge import SmsBridge
from gaspar.sms.client import PhoneClient
from gaspar.sms.config import load_config
from gaspar.sms.store import SmsStore

NUMERO = "11988887777"
TEXTO = "Retire sua encomenda"
#: a chave unica que o app 1.7/1.74 guarda para a loja inteira
CHAVE_DA_LOJA = base64.b64encode(b"u" * 32).decode("ascii")
#: os campos que o aplicativo 1.74 realmente le do JSON
CAMPOS_DO_APP_174 = {"action", "number", "message", "id", "ts", "base", "envelope", "seq"}


def pedido(**campo) -> Message:
    dados = {
        "id": "m-1",
        "origem": "PDV",
        "external_id": "pdv-100",
        "idempotency_key": "k-1",
        "recipient": NUMERO,
        "text": TEXTO,
        "created_at": 1000.0,
    }
    dados.update(campo)
    return Message(**dados)


class ParDoAparelho:
    def __init__(self) -> None:
        self.privada, publica = e2e.generate_keypair()
        self.publica = base64.b64encode(publica).decode("ascii")


class Celular174:
    """Aplicativo legado: uma chave, campos antigos e nenhuma nocao de origem."""

    def __init__(self, segredo_b64: str, privada: bytes) -> None:
        self.chave = crypto.key_from_base64(segredo_b64)
        self.privada = privada
        self.comandos: list[dict] = []
        self.conteudos: list[dict] = []
        self.campos_ignorados: list[list[str]] = []
        self.origens_declaradas: list[str] = []
        self.eros: list[Exception] = []
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._sock.bind(("127.0.0.1", 0))
        self._sock.listen(4)
        self.port = self._sock.getsockname()[1]
        self._parar = threading.Event()
        self._linha = threading.Thread(target=self._servir, daemon=True)
        self._linha.start()

    def _servir(self) -> None:
        self._sock.settimeout(0.2)
        while not self._parar.is_set():
            try:
                cliente, _ = self._sock.accept()
            except (socket.timeout, TimeoutError):
                continue
            except OSError:
                break
            try:
                self._tratar(cliente)
            except Exception as exc:
                self.eros.append(exc)
            finally:
                cliente.close()

    def _tratar(self, cliente: socket.socket) -> None:
        cabecalho = self._exato(cliente, 4)
        corpo = self._exato(cliente, struct.unpack(">I", cabecalho)[0])
        comando = json.loads(crypto.decrypt(self.chave, corpo).decode("utf-8"))
        self.comandos.append(comando)
        # O 1.74 nao le ``origem``: o campo novo passa sem quebrar o comando.
        self.campos_ignorados.append(sorted(set(comando) - CAMPOS_DO_APP_174))
        self.origens_declaradas.append(str(comando.get("origem") or ""))
        envelope = comando.get("envelope")
        if envelope:
            etiqueta = str(comando.get("id") or "").encode("ascii")
            self.conteudos.append(
                json.loads(e2e.open_sealed(self.privada, envelope, etiqueta).decode("utf-8"))
            )
        else:
            self.conteudos.append(
                {
                    "number": comando.get("number", ""),
                    "message": comando.get("message", ""),
                    "origem": comando.get("origem", ""),
                    "id_externo": "",
                }
            )
        ack = {"ok": True, "id": comando.get("id", ""), "status": "aceito"}
        cliente.sendall(protocol.frame(crypto.encrypt(self.chave, json.dumps(ack).encode("utf-8"))))

    @staticmethod
    def _exato(sock: socket.socket, tamanho: int) -> bytes:
        pedacos = bytearray()
        while len(pedacos) < tamanho:
            parte = sock.recv(tamanho - len(pedacos))
            if not parte:
                break
            pedacos.extend(parte)
        return bytes(pedacos)

    def fechar(self) -> None:
        self._parar.set()
        self._linha.join(timeout=6.0)
        try:
            self._sock.close()
        except OSError:  # pragma: no cover
            pass


class Barra20ComCelular174Teste(unittest.TestCase):
    def setUp(self) -> None:
        self.aparelho = ParDoAparelho()
        self.celular = Celular174(CHAVE_DA_LOJA, self.aparelho.privada)
        self.addCleanup(self.celular.fechar)

    def motorista(self, **campo) -> AndroidLanTransportDriver:
        dados = {
            "ligada": True,
            "host": "127.0.0.1",
            "porta": self.celular.port,
            "segredo": CHAVE_DA_LOJA,
            "chave_celular": self.aparelho.publica,
            "base_url": "",
        }
        dados.update(campo)
        return AndroidLanTransportDriver(LanSettings(**dados), descoberta=lambda: [])

    def test_pdv_e_hub_passam_pelo_segredo_unico_do_app_1_74(self):
        motorista = self.motorista()
        resultados = [
            motorista.submit(pedido(origem="PDV", id="m-pdv")),
            motorista.submit(pedido(origem="HUB", id="m-hub", external_id="hub-9")),
        ]
        self.assertEqual([item.outcome for item in resultados], ["aceito", "aceito"])
        # A origem vai declarada, mas quem manda no app antigo e a chave unica.
        self.assertEqual(self.celular.origens_declaradas, ["PDV", "HUB"])
        self.assertEqual(self.celular.campos_ignorados, [["origem"], ["origem"]])
        self.assertEqual([item["number"] for item in self.celular.conteudos], [NUMERO, NUMERO])
        self.assertEqual([item["message"] for item in self.celular.conteudos], [TEXTO, TEXTO])
        self.assertEqual(self.celular.eros, [])

    def test_sem_chave_do_celular_o_modo_antigo_ainda_entrega(self):
        motorista = self.motorista(chave_celular="", exigir_e2e=False)
        resultado = motorista.submit(pedido(origem="PDV", id="m-antigo"))
        self.assertEqual(resultado.outcome, "aceito")
        comando = self.celular.comandos[0]
        self.assertNotIn("envelope", comando)
        self.assertEqual(comando["number"], NUMERO)
        self.assertEqual(comando["message"], TEXTO)
        self.assertEqual(self.celular.eros, [])


class Ponte17ComCliente174Teste(unittest.TestCase):
    def test_o_cliente_da_ponte_manda_o_comando_antigo_sem_origem(self):
        aparelho = ParDoAparelho()
        celular = Celular174(CHAVE_DA_LOJA, aparelho.privada)
        self.addCleanup(celular.fechar)
        resultado = PhoneClient(
            "127.0.0.1",
            celular.port,
            crypto.key_from_base64(CHAVE_DA_LOJA),
            timeout=2,
            ack_timeout=1,
        ).send(msg_id="legado-1", number=NUMERO, message=TEXTO)
        self.assertTrue(resultado.acknowledged)
        self.assertTrue(resultado.ack["ok"])
        comando = celular.comandos[0]
        self.assertNotIn("origem", comando)
        self.assertEqual(set(comando) - {"action", "number", "message", "id"}, set())
        self.assertEqual(celular.conteudos[0]["number"], NUMERO)
        self.assertEqual(celular.conteudos[0]["message"], TEXTO)


class DescobertaDoHostSalvoTeste(unittest.TestCase):
    def test_procurar_o_celular_sai_do_loopback_e_entrega_o_host_salvo(self):
        class DescobertaFalsa:
            def __init__(self) -> None:
                self.chamadas: list[tuple[float, tuple[str, ...]]] = []

            def __call__(self, timeout, hosts=()):
                self.chamadas.append((timeout, tuple(hosts)))
                return [("192.168.15.22", 49998)]

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        raiz = Path(tmp.name)
        config = load_config(raiz / "sms.json")
        config.phone_host = "127.0.0.1"
        config.save()
        store = SmsStore(raiz / "sms_state.json", AuditLog(raiz / "sms_audit.jsonl"))
        descoberta = DescobertaFalsa()
        bridge = SmsBridge(config, store, discovery_fn=descoberta)
        resultado = bridge.refresh_phone()
        self.assertTrue(resultado["found"])
        self.assertEqual((resultado["host"], resultado["port"]), ("192.168.15.22", 49998))
        # O host salvo vai junto (unicast), mesmo quando era o loopback errado;
        # o achado da rede substitui o 127.0.0.1 gravado.
        self.assertEqual(descoberta.chamadas, [(bridge.discovery_timeout, ("127.0.0.1",))])
        self.assertEqual(config.phone_host, "192.168.15.22")


class ContratoSomenteLeituraTeste(unittest.TestCase):
    def test_o_contrato_ainda_conhece_ink_e_cso_mas_a_politica_os_bloqueia(self):
        for origem in ("INK", "CSO"):
            self.assertIn(origem, ORIGENS_CONHECIDAS)
            self.assertEqual(validar_origem(origem), origem)
            self.assertTrue(origem_somente_leitura(origem))
        self.assertFalse(origem_somente_leitura("PDV"))
        self.assertFalse(origem_somente_leitura("HUB"))
        config = MessagingConfig()
        with self.assertRaises(ValueError):
            config.set_transport("INK", "android_lan")
        with self.assertRaises(ValueError):
            config.set_transport("CSO", "smtp_email")
        config.set_transport("HUB", "android_lan")
        self.assertEqual(config.transport_for("HUB"), "android_lan")
