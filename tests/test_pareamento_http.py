# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Cara Core Informatica - Christian Vladimir Uhdre Mulato

"""O lado HTTP do pareamento: o QR vira chave no cofre e o e-mail vai junto.

Um so fluxo, como no Gaspar 2.0: o aplicativo chega com o token do QR, entrega a
chave publica e recebe o preset da casa. O aviso de recibo que o 2.0 nao usa
volta 202 e e descartado, para o aplicativo nao ficar preso a um erro.

Nada aqui abre porta fora de 127.0.0.1: o servidor nasce em porta efemera com
configuracao e arquivo dentro da pasta temporaria do teste.
"""

from __future__ import annotations

import base64
import json
import tempfile
import unittest
from http.client import HTTPConnection
from pathlib import Path

from gaspar.sms import crypto, e2e
from gaspar.sms.config import SmsConfig
from gaspar.sms.server import EMAIL_PRESET, SmsHttpServer, endereco_local

OUTRA_CHAVE = base64.b64encode(bytes(range(32))).decode("ascii")


class BasePareamento(unittest.TestCase):
    def setUp(self):
        casa = tempfile.TemporaryDirectory()
        self.addCleanup(casa.cleanup)
        self.base = Path(casa.name)
        self.config = SmsConfig(path=str(self.base / "sms_config.json"))
        self.config.license_token = "licenca-de-mentirinha"
        self.config.ensure_secrets()
        self.config.save()
        self.pareamentos: list[dict] = []
        self.logs: list[str] = []
        self.servidor = SmsHttpServer(
            self.config,
            host="127.0.0.1",
            port=0,
            on_log=self.logs.append,
            on_pairing=self.pareamentos.append,
        )
        self.servidor.start()
        self.addCleanup(self.servidor.stop)
        _, publica = e2e.generate_keypair()
        self.chave = base64.b64encode(publica).decode("ascii")

    def pedir(self, path: str, payload: dict | None = None):
        connection = HTTPConnection("127.0.0.1", self.servidor.port, timeout=10)
        try:
            if payload is None:
                connection.request("GET", path)
            else:
                body = json.dumps(payload).encode("utf-8")
                connection.request(
                    "POST", path, body=body, headers={"Content-Type": "application/json"}
                )
            resposta = connection.getresponse()
            return resposta.status, json.loads(resposta.read().decode("utf-8"))
        finally:
            connection.close()

    def diagnosticar(self, chave: str | None = None, token: str | None = None):
        return self.pedir(
            "/api/mobile/diagnostic",
            {
                "token": token if token is not None else self.config.setup_token,
                "phone_public_key": self.chave if chave is None else chave,
                "sms_ok": True,
                "battery_ok": True,
                "message": "celular pronto",
            },
        )

    def selar_a_chave(self, chave: str, segredo_b64: str | None = None) -> str:
        segredo = segredo_b64 if segredo_b64 is not None else self.config.shared_secret_b64
        claro = json.dumps({"phone_public_key": chave}).encode("utf-8")
        return base64.b64encode(crypto.encrypt(crypto.key_from_base64(segredo), claro)).decode(
            "ascii"
        )


class QrEDiagnosticoTeste(BasePareamento):
    def test_o_qr_do_painel_leva_segredo_token_e_licenca(self):
        self.config.http_port = 8788
        partes = self.config.setup_payload("192.168.0.10").split("|")
        self.assertEqual(len(partes), 6)
        self.assertEqual(partes[0], "CARACORE-SETUP")
        self.assertEqual(partes[1], "192.168.0.10")
        self.assertEqual(partes[2], "8788")
        self.assertEqual(partes[3], self.config.shared_secret_b64)
        self.assertTrue(self.config.setup_token_valid(partes[4]))
        self.assertEqual(partes[5], "licenca-de-mentirinha")

    def test_diagnostico_com_o_token_grava_a_chave_e_responde_o_email_da_casa(self):
        self.config.new_setup_token()
        codigo, corpo = self.diagnosticar()
        self.assertEqual(codigo, 200)
        self.assertTrue(corpo["paired"])
        self.assertEqual(corpo["email"], EMAIL_PRESET)
        self.assertEqual(corpo["email"]["smtp_host"], "smtps.uhserver.com")
        self.assertEqual(corpo["email"]["smtp_port"], 465)
        self.assertTrue(self.config.has_phone_key())
        self.assertEqual(self.config.phone_public_key(), self.chave)
        self.assertEqual(self.config.setup_token, "", "o token do QR morre no primeiro uso")
        self.assertTrue(self.config.last_diagnostic_sms_ok)
        self.assertEqual(len(self.pareamentos), 1)
        info = self.pareamentos[0]
        self.assertEqual(info["phone_host"], "127.0.0.1")
        self.assertEqual(info["phone_port"], self.config.phone_port)
        self.assertEqual(info["phone_public_key_b64"], self.chave)
        self.assertEqual(info["shared_secret_b64"], self.config.shared_secret_b64)
        self.assertTrue(any("pareamento concluido" in linha for linha in self.logs))

    def test_token_errado_nao_registra_chave_nem_avisa_o_painel(self):
        self.config.new_setup_token()
        codigo, corpo = self.diagnosticar(token="token-de-estranho")
        self.assertEqual(codigo, 403)
        self.assertFalse(corpo["ok"])
        self.assertFalse(self.config.has_phone_key())
        self.assertEqual(self.pareamentos, [])

    def test_sem_chave_num_pareamento_que_exige_e2e_o_celular_e_recusado(self):
        self.config.new_setup_token()
        codigo, corpo = self.diagnosticar(chave="")
        self.assertEqual(codigo, 400)
        self.assertIn("atualize o Gasparzinho", corpo["error"])
        self.assertFalse(self.config.has_phone_key())

    def test_chave_invalida_nao_entra(self):
        self.config.new_setup_token()
        codigo, corpo = self.diagnosticar(chave="AAAA")
        self.assertEqual(codigo, 400)
        self.assertIn("invalida", corpo["error"])

    def test_a_janela_do_celular_le_o_pareamento_pelo_health(self):
        codigo, corpo = self.pedir("/api/health")
        self.assertEqual(codigo, 200)
        self.assertFalse(corpo["paired"])
        self.assertEqual(corpo["fingerprint"], "")

        self.config.new_setup_token()
        self.diagnosticar()

        codigo, corpo = self.pedir("/api/health")
        self.assertEqual(codigo, 200)
        self.assertTrue(corpo["paired"])
        self.assertEqual(corpo["fingerprint"], self.config.phone_key_fingerprint())
        self.assertEqual(corpo["porta"], self.servidor.port)

    def test_corpo_que_nao_e_json_nao_pareia(self):
        self.config.new_setup_token()
        connection = HTTPConnection("127.0.0.1", self.servidor.port, timeout=10)
        try:
            connection.request(
                "POST",
                "/api/mobile/diagnostic",
                body=b"isto nao e json",
                headers={"Content-Type": "application/json"},
            )
            resposta = connection.getresponse()
            self.assertEqual(resposta.status, 400)
            resposta.read()
        finally:
            connection.close()
        self.assertFalse(self.config.has_phone_key())

    def test_rota_desconhecida_responde_404_nos_dois_verbos(self):
        self.assertEqual(self.pedir("/api/mobile/ping", {})[0], 404)
        self.assertEqual(self.pedir("/api/portal")[0], 404)


class AvisoDescartadoTeste(BasePareamento):
    def test_recibo_e_confirmacao_voltam_202_e_nao_mexem_em_nada(self):
        for rota in ("/api/mobile/receipt", "/api/mobile/confirmacao"):
            codigo, corpo = self.pedir(rota, {"id": "m-1", "status": "entregue"})
            self.assertEqual(codigo, 202)
            self.assertTrue(corpo["ignorado"])
        self.assertFalse(self.config.has_phone_key())
        self.assertEqual(self.pareamentos, [])


class ChaveEmEnvelopeTeste(BasePareamento):
    def test_o_envelope_do_segredo_fecha_o_pareamento(self):
        codigo, corpo = self.pedir(
            "/api/mobile/key", {"blob": self.selar_a_chave(self.chave)}
        )
        self.assertEqual(codigo, 200)
        self.assertEqual(corpo["fingerprint"], self.config.phone_key_fingerprint())
        self.assertEqual(self.config.phone_public_key(), self.chave)
        self.assertEqual(len(self.pareamentos), 1)
        self.assertTrue(any("Chave de criptografia" in linha for linha in self.logs))

    def test_envelope_de_outra_chave_nao_registra(self):
        alheio = self.selar_a_chave(self.chave, segredo_b64=OUTRA_CHAVE)
        codigo, _ = self.pedir("/api/mobile/key", {"blob": alheio})
        self.assertEqual(codigo, 400)
        self.assertFalse(self.config.has_phone_key())

    def test_segunda_chave_sem_pareamento_novo_e_recusada(self):
        self.pedir("/api/mobile/key", {"blob": self.selar_a_chave(self.chave)})
        _, outra_publica = e2e.generate_keypair()
        outra = base64.b64encode(outra_publica).decode("ascii")
        codigo, corpo = self.pedir("/api/mobile/key", {"blob": self.selar_a_chave(outra)})
        self.assertEqual(codigo, 409)
        self.assertIn("ja registrada", corpo["error"])
        self.assertEqual(self.config.phone_public_key(), self.chave)

    def test_blob_ausente_ou_torto_bate_400(self):
        for payload in ({}, {"blob": ""}, {"blob": "nao-e-base64!!!"}):
            self.assertEqual(self.pedir("/api/mobile/key", payload)[0], 400)

    def test_corpo_vazio_do_envelope_bate_400(self):
        connection = HTTPConnection("127.0.0.1", self.servidor.port, timeout=10)
        try:
            connection.request(
                "POST", "/api/mobile/key", body=b"", headers={"Content-Type": "application/json"}
            )
            resposta = connection.getresponse()
            self.assertEqual(resposta.status, 400)
            resposta.read()
        finally:
            connection.close()


class SaudeSoNoComputadorTeste(unittest.TestCase):
    def test_o_proprio_computador_e_reconhecido_nos_dois_formatos(self):
        for endereco in ("127.0.0.1", "127.8.9.10", "::1", "::ffff:127.0.0.1"):
            self.assertTrue(endereco_local(endereco), endereco)

    def test_endereco_de_fora_ou_texto_torto_nao_serve(self):
        for endereco in ("192.168.0.9", "10.0.0.1", "8.8.8.8", "", "nao-e-ip", None):
            self.assertFalse(endereco_local(endereco), endereco)


if __name__ == "__main__":
    unittest.main()
