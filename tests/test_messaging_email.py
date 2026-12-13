# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Cara Core Informática - Christian Vladimir Uhdre Mulato

"""Testes do e-mail de reserva: ponta que so escreve.

Nenhum deles depende da internet: a conexao entra por fabrica e os enderecos usam
dominio reservado para documentacao. A ponte escreve o pedido cifrado na caixa
postal da loja; nao ha leitura de resposta nem comprovante para esperar.
"""

from __future__ import annotations

import base64
import smtplib
import tempfile
import unittest
from email import message_from_bytes
from pathlib import Path

from cryptography.exceptions import InvalidTag

from gaspar.messaging.model import Message
from gaspar.messaging.transports.smtp_email import (
    ASSUNTO_PREFIXO,
    TIPO_PEDIDO,
    EmailBridgeDriver,
    EmailSettings,
    abrir_envelope,
    selar_envelope,
)
from gaspar.messaging.vault import Vault

NUMERO = "11988887777"
TEXTO = "Retire sua encomenda"
#: a chave da ponte e a de um estranho: as duas com os 32 bytes contados, nao escritos
CHAVE_BRUTA = bytes(range(32))
CHAVE_ALHEIA = bytes(range(32, 64))
CHAVE = base64.b64encode(CHAVE_BRUTA).decode("ascii")
SENHA = "senha-de-app-de-mentirinha"


def pedido(**campo) -> Message:
    dados = {
        "id": "m-1",
        "cliente": "PDV",
        "external_id": "pdv-100",
        "idempotency_key": "k-1",
        "recipient": NUMERO,
        "text": TEXTO,
        "created_at": 1000.0,
    }
    dados.update(campo)
    return Message(**dados)


class ServidorSMTP:
    """Servidor de saida de mentirinha: anota o que recebeu e pode cair de proposito."""

    def __init__(self, erro_login: Exception | None = None, erro_envio: Exception | None = None):
        self.erro_login = erro_login
        self.erro_envio = erro_envio
        self.enviados: list = []
        self.logins: list[tuple[str, str]] = []
        self.starttls_chamado = 0
        self.fechado = False

    def starttls(self):
        self.starttls_chamado += 1

    def login(self, usuario, senha):
        if self.erro_login is not None:
            raise self.erro_login
        self.logins.append((usuario, senha))

    def send_message(self, mail):
        if self.erro_envio is not None:
            raise self.erro_envio
        self.enviados.append(mail)

    def quit(self):
        self.fechado = True


class BaseEmail(unittest.TestCase):
    _SEM_VAULT = object()

    def setUp(self):
        casa = tempfile.TemporaryDirectory()
        self.addCleanup(casa.cleanup)
        self.base = Path(casa.name)
        self.vault = Vault.load_or_create(self.base / "vault.key")
        self.servidor = ServidorSMTP()
        self.conexoes: list[tuple[str, int]] = []

    def ajustes(self, **campo) -> EmailSettings:
        dados = {
            "enabled": True,
            "user": "loja@example.invalid",
            "password_sealed": self.vault.seal(SENHA),
            "bridge_key_sealed": self.vault.seal(CHAVE),
            "smtp_host": "smtp.example.invalid",
            "imap_host": "imap.example.invalid",
        }
        dados.update(campo)
        return EmailSettings(**dados)

    def fabrica(self, host, porta):
        self.conexoes.append((host, porta))
        return self.servidor

    def motorista(self, ajustes: EmailSettings | None = None, *, vault=_SEM_VAULT) -> EmailBridgeDriver:
        return EmailBridgeDriver(
            ajustes if ajustes is not None else self.ajustes(),
            vault=self.vault if vault is BaseEmail._SEM_VAULT else vault,
            smtp_factory=self.fabrica,
            clock=lambda: 2000.0,
        )

    def corpo_de(self, mail) -> dict:
        """Abre pelo caminho do teste: implementacao independente do motorista."""
        bruto = message_from_bytes(bytes(mail))
        texto = str(bruto.get_payload(decode=True) or b"", "utf-8")
        return abrir_envelope(CHAVE_BRUTA, texto)


class EmailSettingsTeste(unittest.TestCase):
    def test_o_padrao_nasce_desligado(self):
        self.assertFalse(EmailSettings().enabled)
        self.assertFalse(EmailSettings.from_dict({}).enabled)
        self.assertTrue(EmailSettings.from_dict({"enabled": "sim"}).enabled)

    def test_escrever_e_ler_batem_com_segredo_selado(self):
        original = EmailSettings(
            enabled=True,
            user="loja@example.invalid",
            password_sealed="selado-1",
            bridge_key_sealed="selado-2",
            smtp_host="smtp.example.invalid",
        )
        relida = EmailSettings.from_dict(original.to_dict())
        self.assertTrue(relida.enabled)
        self.assertEqual(relida.password_sealed, "selado-1")
        self.assertEqual(relida.bridge_key_sealed, "selado-2")
        self.assertEqual(relida.smtp_host, "smtp.example.invalid")

    def test_porta_e_seguranca_fora_do_mundo_sao_ajustadas(self):
        self.assertEqual(EmailSettings(smtp_port="99999999").smtp_port, 465)
        self.assertEqual(EmailSettings(smtp_port="0").smtp_port, 465)
        self.assertEqual(EmailSettings(smtp_port="587").smtp_port, 587)
        self.assertEqual(EmailSettings(smtp_security="inventada").smtp_security, "ssl")
        self.assertEqual(EmailSettings(imap_port="0").imap_port, 993)

    def test_o_que_falta_e_dito_pelo_nome_do_campo(self):
        self.assertEqual(
            EmailSettings().faltando(),
            ["conta", "senha selada", "chave da ponte selada", "servidor de saida"],
        )
        completo = EmailSettings(
            user="loja@example.invalid",
            password_sealed="x",
            bridge_key_sealed="y",
            smtp_host="smtp.example.invalid",
        )
        self.assertEqual(completo.faltando(), [])

    def test_remetente_e_fila_caem_na_propria_conta(self):
        ajustes = EmailSettings(user="loja@example.invalid")
        self.assertEqual(ajustes.endereco_remetente, "loja@example.invalid")
        self.assertEqual(ajustes.endereco_fila, "loja@example.invalid")
        outro = EmailSettings(user="a@b.c", from_address="x@y.z", queue_address="f@y.z")
        self.assertEqual(outro.endereco_remetente, "x@y.z")
        self.assertEqual(outro.endereco_fila, "f@y.z")


class EnvelopeTeste(unittest.TestCase):
    def _corpo(self) -> dict:
        return {"v": 1, "tipo": TIPO_PEDIDO, "referencia": "m-1", "para": NUMERO, "texto": TEXTO}

    def test_selar_e_abrir_batem(self):
        selado = selar_envelope(CHAVE_BRUTA, self._corpo())
        self.assertEqual(abrir_envelope(CHAVE_BRUTA, selado), self._corpo())

    def test_duas_selagens_do_mesmo_corpo_sao_diferentes(self):
        primeiro = selar_envelope(CHAVE_BRUTA, self._corpo())
        segundo = selar_envelope(CHAVE_BRUTA, self._corpo())
        self.assertNotEqual(primeiro, segundo)

    def test_chave_de_fora_nao_abre(self):
        selado = selar_envelope(CHAVE_BRUTA, self._corpo())
        with self.assertRaises(InvalidTag):
            abrir_envelope(CHAVE_ALHEIA, selado)

    def test_corpo_torto_vira_erro_claro(self):
        for texto in ("", "   ", "nao-e-base64!!!"):
            with self.assertRaises(ValueError):
                abrir_envelope(CHAVE_BRUTA, texto)

    def test_versao_ou_tipo_desconhecido_nao_passa(self):
        for corpo in (
            {"v": 9, "tipo": TIPO_PEDIDO},
            {"v": 1, "tipo": "resposta"},
            {"v": 1},
        ):
            with self.assertRaises(ValueError):
                abrir_envelope(CHAVE_BRUTA, selar_envelope(CHAVE_BRUTA, corpo))

    def test_sem_chave_nao_sela(self):
        with self.assertRaises(Exception):
            selar_envelope(b"", self._corpo())


class SaudeEAcessoTeste(BaseEmail):
    def test_desligada_diz_o_motivo_e_nao_conecta(self):
        motorista = self.motorista(self.ajustes(enabled=False))
        saude = motorista.health()
        self.assertFalse(saude.available)
        self.assertIn("desligada", saude.reason)
        self.assertFalse(motorista.testar_acesso().available)
        self.assertEqual(self.conexoes, [])

    def test_incompleta_lista_o_que_falta(self):
        motorista = self.motorista(EmailSettings(enabled=True, user="loja@example.invalid"))
        saude = motorista.health()
        self.assertFalse(saude.available)
        self.assertIn("senha selada", saude.reason)
        self.assertIn("chave da ponte selada", saude.reason)

    def test_completa_esta_pronta_sem_abrir_conexao(self):
        motorista = self.motorista()
        saude = motorista.health()
        self.assertTrue(saude.available)
        self.assertEqual(saude.detail, "email:loja@example.invalid")
        self.assertEqual(self.conexoes, [], "health nao pode abrir conexao")

    def test_a_sonda_entra_e_sai_sem_escrever(self):
        motorista = self.motorista()
        checagem = motorista.testar_acesso()
        self.assertTrue(checagem.available)
        self.assertEqual(self.conexoes, [("smtp.example.invalid", 465)])
        self.assertEqual(self.servidor.logins, [("loja@example.invalid", SENHA)])
        self.assertEqual(self.servidor.enviados, [])
        self.assertTrue(self.servidor.fechado)

    def test_a_sonda_nao_vaza_a_senha_na_recusa(self):
        self.servidor.erro_login = smtplib.SMTPAuthenticationError(535, SENHA.encode("ascii"))
        motorista = self.motorista()
        checagem = motorista.testar_acesso()
        self.assertFalse(checagem.available)
        self.assertNotIn(SENHA, checagem.reason)
        self.assertIn("***", checagem.reason)

    def test_starttls_sobe_antes_do_login(self):
        motorista = self.motorista(self.ajustes(smtp_security="starttls", smtp_port=587))
        self.assertTrue(motorista.testar_acesso().available)
        self.assertEqual(self.servidor.starttls_chamado, 1)
        self.assertEqual(self.conexoes, [("smtp.example.invalid", 587)])


class EnvioTeste(BaseEmail):
    def test_desligada_recusa_como_indisponivel(self):
        resultado = self.motorista(self.ajustes(enabled=False)).submit(pedido())
        self.assertEqual(resultado.outcome, "indisponivel")
        self.assertEqual(self.servidor.enviados, [])

    def test_pedido_valido_e_escrito_cifrado_na_caixa(self):
        motorista = self.motorista()
        resultado = motorista.submit(pedido())
        self.assertEqual(resultado.outcome, "aceito")
        self.assertEqual(resultado.reference, "m-1")
        self.assertEqual(len(self.servidor.enviados), 1)
        mail = self.servidor.enviados[0]
        self.assertEqual(mail["Subject"], f"{ASSUNTO_PREFIXO} PDV m-1")
        self.assertEqual(mail["From"], "loja@example.invalid")
        self.assertEqual(mail["To"], "loja@example.invalid")
        self.assertEqual(mail["Message-ID"], "<m-1@gaspar.local>")
        corpo = self.corpo_de(mail)
        self.assertEqual(corpo["v"], 1)
        self.assertEqual(corpo["tipo"], TIPO_PEDIDO)
        self.assertEqual(corpo["referencia"], "m-1")
        self.assertEqual(corpo["origem"], "PDV")
        self.assertEqual(corpo["id_externo"], "pdv-100")
        self.assertEqual(corpo["para"], NUMERO)
        self.assertEqual(corpo["texto"], TEXTO)
        self.assertEqual(corpo["quando"], 1000.0)

    def test_o_disco_e_a_rede_nao_veem_numero_nem_texto_em_claro(self):
        motorista = self.motorista()
        motorista.submit(pedido())
        bruto = bytes(self.servidor.enviados[0])
        self.assertNotIn(NUMERO.encode(), bruto)
        self.assertNotIn(TEXTO.encode(), bruto)

    def test_o_assunto_leva_o_programa_de_quem_pediu(self):
        self.motorista().submit(pedido(cliente="INK"))
        self.assertEqual(self.servidor.enviados[0]["Subject"], f"{ASSUNTO_PREFIXO} INK m-1")

    def test_queda_antes_do_login_e_recusa_sem_duplicar(self):
        motorista = EmailBridgeDriver(
            self.ajustes(),
            vault=self.vault,
            smtp_factory=lambda host, porta: (_ for _ in ()).throw(OSError("sem rota")),
        )
        resultado = motorista.submit(pedido())
        self.assertEqual(resultado.outcome, "recusado")
        self.assertIn("sem rota", resultado.reason)

    def test_login_recusado_vira_recusa_sem_vazar_a_senha(self):
        self.servidor.erro_login = smtplib.SMTPAuthenticationError(535, SENHA.encode("ascii"))
        resultado = self.motorista().submit(pedido())
        self.assertEqual(resultado.outcome, "recusado")
        self.assertNotIn(SENHA, resultado.reason)
        self.assertEqual(self.servidor.enviados, [])

    def test_servidor_recusando_o_conteudo_e_recusa(self):
        self.servidor.erro_envio = smtplib.SMTPDataError(554, b"conteudo recusado")
        resultado = self.motorista().submit(pedido())
        self.assertEqual(resultado.outcome, "recusado")
        self.assertIn("recusou", resultado.reason)

    def test_queda_depois_de_empurrar_o_pedido_e_duvida(self):
        self.servidor.erro_envio = ConnectionResetError("conexao caiu no meio")
        resultado = self.motorista().submit(pedido())
        self.assertEqual(resultado.outcome, "incerto")

    def test_pedido_sem_cliente_valido_e_recusado_antes_de_conectar(self):
        motorista = self.motorista()
        self.assertEqual(motorista.submit(pedido(cliente="")).outcome, "recusado")
        self.assertEqual(motorista.submit(pedido(cliente="balcao da loja")).outcome, "recusado")
        self.assertEqual(self.conexoes, [])

    def test_texto_que_nao_vira_utf8_e_recusado(self):
        resultado = self.motorista().submit(pedido(text="metade \ud83d"))
        self.assertEqual(resultado.outcome, "recusado")
        self.assertIn("caracteres", resultado.reason)

    def test_sem_o_cofre_a_ponte_nao_abre_o_segredo(self):
        motorista = self.motorista(vault=None)
        self.assertTrue(motorista.health().available, "a saude local nao depende do cofre")
        resultado = motorista.submit(pedido())
        self.assertEqual(resultado.outcome, "recusado")
        self.assertIn("cofre", resultado.reason)

    def test_describe_conta_o_estado_da_ponte_sem_segredo(self):
        descricao = self.motorista().describe()
        self.assertEqual(descricao["nome"], "smtp_email")
        self.assertTrue(descricao["ligada"])
        self.assertEqual(descricao["conta"], "loja@example.invalid")
        self.assertNotIn(SENHA, str(descricao))
        self.assertNotIn(CHAVE, str(descricao))


if __name__ == "__main__":
    unittest.main()
