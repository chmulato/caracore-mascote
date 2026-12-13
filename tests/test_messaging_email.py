# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Cara Core Informática - Christian Vladimir Uhdre Mulato

"""Testes da ponte de e-mail.

Nenhum deles depende da internet: as tres conexoes entram por fabrica e os
enderecos usados sao de dominio reservado para documentacao. O grupo principal
amarra um gravador no SMTP, no IMAP, no POP3 e na resolucao de nome e prova que
a ponte desligada nao chega a esbarar nele - e que o gravador enche quando a
ponte esta ligada, porque senao o teste seria verde por enfeite.
"""

from __future__ import annotations

import base64
import imaplib
import json
import poplib
import shutil
import smtplib
import socket
import tempfile
import unittest
from email import message_from_bytes
from email.message import EmailMessage
from pathlib import Path
from unittest import mock

from gaspar.messaging.dispatcher import Dispatcher
from gaspar.messaging.model import MAX_TEXTO, Message, MessageBrief, STATUS_FILA, normalizar_texto
from gaspar.messaging.store import MessageStore
from gaspar.messaging.transports import TransportRegistry
from gaspar.messaging.transports import android_lan
from gaspar.messaging.transports.loopback import LoopbackTransportDriver
from gaspar.messaging.transports.smtp_email import (
    ASSUNTO_PREFIXO,
    ESTADO_ENTREGUE,
    ESTADO_FALHOU,
    LIMITE_LIDOS,
    LIMITE_RECIBOS,
    TIPO_COMPROVANTE,
    TIPO_PEDIDO,
    TIPO_RESPOSTA,
    BridgeState,
    EmailBridgeDriver,
    EmailSettings,
    abrir_envelope,
    origem_no_assunto,
    selar_envelope,
)
from gaspar.messaging.transport import InboundReply
from gaspar.messaging.vault import Vault

NUMERO = "11988887777"
#: a chave da ponte e a de um estranho: as duas com os 32 bytes contados, nao escritos
CHAVE_BRUTA = bytes(range(32))
CHAVE_ALHEIA = bytes(range(32, 64))
#: as chaves de dois pareamentos segregados, no mesmo tamanho das de cima
CHAVE_PDV = bytes(range(64, 96))
CHAVE_HUB = bytes(range(96, 128))
CHAVE = base64.b64encode(CHAVE_BRUTA).decode("ascii")
SENHA = "senha-de-app-de-mentirinha"


def pedido(**campo) -> Message:
    dados = {
        "id": "m-1",
        "origem": "PDV",
        "external_id": "pdv-100",
        "idempotency_key": "k-1",
        "recipient": NUMERO,
        "text": "Retire sua encomenda",
        "created_at": 1000.0,
    }
    dados.update(campo)
    return Message(**dados)


def breve(id_mensagem: str, origem: str = "PDV") -> MessageBrief:
    return MessageBrief(
        id=id_mensagem, origem=origem, external_id="pdv-100", created_at=1000.0, status=STATUS_FILA
    )


def montar_mail(assunto: str, corpo: str, message_id: str = "") -> bytes:
    mail = EmailMessage()
    mail["Subject"] = assunto
    mail["From"] = "celular@loja.test.invalid"
    mail["To"] = "loja@loja.test.invalid"
    if message_id:
        mail["Message-ID"] = message_id
    mail.set_content(corpo)
    return bytes(mail)


def recado(tipo: str, *, chave: bytes | None = None, message_id: str = "", origem: str = "PDV", **campo) -> bytes:
    """Um e-mail como o celular escreve na caixa postal da loja."""
    corpo = {"v": 1, "tipo": tipo, "quando": 2000.0, "dispositivo": "celular-loja"}
    corpo.update(campo)
    envelope = selar_envelope(chave or base64.b64decode(CHAVE), corpo)
    assunto = f"{ASSUNTO_PREFIXO} {origem} {corpo.get('referencia', 'sem-referencia')}"
    return montar_mail(assunto, envelope, message_id)


def corpo_do_mail(bruto) -> dict:
    """Descifra pelo caminho do teste: implementacao independente do motorista."""
    if bruto.is_multipart():
        texto = ""
        for parte in bruto.walk():
            if parte.get_content_maintype() == "text":
                texto = str(parte.get_payload(decode=True) or b"", "utf-8")
                break
    else:
        texto = str(bruto.get_payload(decode=True) or b"", "utf-8")
    return abrir_envelope(base64.b64decode(CHAVE), texto)


# ------------------------------------------------------------------ dubles


class ServidorSMTP:
    """Servidor de saida de mentirinha: anota o que recebeu e pode cair de propositos."""

    def __init__(self, excecao_envio: Exception | None = None, erro_login: Exception | None = None):
        self.excecao_envio = excecao_envio
        self.erro_login = erro_login
        self.enviados: list = []
        self.logins: list[tuple[str, str]] = []
        self.fechado = False

    def login(self, usuario, senha):
        if self.erro_login is not None:
            raise self.erro_login
        self.logins.append((usuario, senha))
        return (235, b"ok")

    def send_message(self, mail):
        if self.excecao_envio is not None:
            raise self.excecao_envio
        self.enviados.append(mail)
        return {}

    def quit(self):
        self.fechado = True


class ServidorQueCaiNoMeio(ServidorSMTP):
    def send_message(self, mail):
        raise OSError("soquete fechado sem resposta")


class ServidorIMAP:
    """Caixa postal que obedece ao cursor: so entrega o UID pedido pela busca.

    Os verbos que mudariam a caixa nao existem aqui. Se a ponte passar a usa-los,
    o erro nomeia o verbo em vez de estourar com AttributeError no meio da ronda.
    """

    #: o que a ponte tem direito de pedir por UID
    VERBOS_DE_LEITURA = ("SEARCH", "FETCH")
    #: verbos que marcam, movem, copiam ou apagam; a ponte nao tem nenhum
    VERBOS_QUE_MEXEM = (
        "store",
        "setflag",
        "addflag",
        "clearflags",
        "expunge",
        "delete",
        "delete_sequence",
        "copy",
        "copy_sequence",
        "move",
        "append",
        "create",
        "rename",
        "subscribe",
        "dele",
    )

    def __init__(self, brutos: list[bytes], resposta_busca: str = "OK", erro_login: Exception | None = None):
        self.brutos = brutos
        self.resposta_busca = resposta_busca
        self.erro_login = erro_login
        self.chamadas: list[str] = []
        self.senhas: list[str] = []
        self.busca = ""
        #: o item pedido no FETCH: BODY.PEEK[] e o que deixa a caixa como estava
        self.itens_buscados: list[str] = []
        #: todo verbo que marca, move, copia ou apaga; a ponte nao tem nenhum
        self.mutacoes: list[str] = []

    def __getattr__(self, nome):
        if nome in self.VERBOS_QUE_MEXEM:
            self.mutacoes.append(nome)
            raise AssertionError(f"a ponte usou um verbo IMAP que mexe na caixa: {nome}")
        raise AttributeError(nome)

    def login(self, usuario, senha):
        self.senhas.append(senha)
        if self.erro_login is not None:
            self.chamadas.append("login:recusado")
            raise self.erro_login
        self.chamadas.append(f"login:{usuario}")
        return ("OK", [b""])

    def select(self, caixa):
        self.chamadas.append(f"select:{caixa}")
        return ("OK", [str(len(self.brutos)).encode("ascii")])

    def uid(self, comando, *args):
        if comando not in self.VERBOS_DE_LEITURA:
            self.mutacoes.append(str(comando))
            raise AssertionError(f"a ponte usou um verbo IMAP que mexe na caixa: {comando}")
        if comando == "SEARCH":
            alvo = str(args[-1])
            self.busca = alvo
            self.chamadas.append(f"search:{alvo}")
            if self.resposta_busca != "OK":
                return ("NO", [b""])
            inicio = int(alvo.split(":")[0])
            nomes = [str(uido) for uido in range(inicio, len(self.brutos) + 1) if uido >= inicio]
            return ("OK", [" ".join(nomes).encode("ascii")])
        self.chamadas.append(f"fetch:{args[0]}")
        if len(args) > 1:
            self.itens_buscados.append(str(args[1]))
        bruto = self.brutos[int(args[0]) - 1]
        return ("OK", [(b"1 (BODY[] {%d}" % len(bruto), bruto), b")"])

    def logout(self):
        self.chamadas.append("logout")
        return ("BYE", [b""])


class ServidorPOP3:
    def __init__(self, brutos: list[bytes]):
        self.brutos = brutos
        self.chamadas: list[str] = []

    def dele(self, numero):
        raise AssertionError("a ponte apagou um recado da caixa postal")

    def user(self, usuario):
        self.chamadas.append(f"user:{usuario}")

    def pass_(self, senha):
        self.chamadas.append("pass")

    def stat(self):
        return (len(self.brutos), 1000)

    def retr(self, numero):
        return (b"+OK", self.brutos[numero - 1].split(b"\r\n"), b"")

    def quit(self):
        self.chamadas.append("quit")


# ------------------------------------------------------------------ base


class PonteDeEmail(unittest.TestCase):
    def setUp(self):
        self.base = Path(tempfile.mkdtemp(prefix="gaspar-ponte-"))
        self.vault = Vault.load_or_create(self.base / "gaspar.key")
        self.arquivo_de_estado = str(self.base / "estado.json")

    def tearDown(self):
        shutil.rmtree(self.base, ignore_errors=True)

    def ajustes(self, **campo) -> EmailSettings:
        base = {
            "enabled": True,
            # a chave do operador fica ligada aqui: estes casos estudam a ponte, nao a trava
            "fora_do_alcance": True,
            "user": "loja@loja.test.invalid",
            "password_sealed": self.vault.seal(SENHA),
            "bridge_key_sealed": self.vault.seal(CHAVE),
            "smtp_host": "smtp.test.invalid",
            "imap_host": "imap.test.invalid",
            "state_path": self.arquivo_de_estado,
        }
        base.update(campo)
        return EmailSettings(**base)

    def motorista(self, settings: EmailSettings | None = None, **fabrica) -> EmailBridgeDriver:
        """Motorista com cofre de verdade e fabrica so onde o teste pede."""
        fabricas = {nome: valor for nome, valor in fabrica.items() if valor is not None}
        return EmailBridgeDriver(settings or self.ajustes(), vault=self.vault, **fabricas)


# ---------------------------------------------------------------- envelope


class EnvelopeTeste(PonteDeEmail):
    def test_o_envelope_abre_com_a_mesma_chave(self):
        corpo = {"v": 1, "tipo": TIPO_RESPOSTA, "de": NUMERO, "texto": "quero sim"}
        selado = selar_envelope(base64.b64decode(CHAVE), corpo)
        self.assertTrue(selado.isascii(), "o corpo precisa caber num e-mail de texto")
        self.assertEqual(abrir_envelope(base64.b64decode(CHAVE), selado), corpo)

    def test_chave_diferente_nao_abre_o_envelope(self):
        selado = selar_envelope(CHAVE_BRUTA, {"v": 1, "tipo": TIPO_RESPOSTA})
        with self.assertRaises(Exception):
            abrir_envelope(CHAVE_ALHEIA, selado)

    def test_envelope_adulterado_nao_abre(self):
        chave = base64.b64decode(CHAVE)
        selado = bytearray(selar_envelope(chave, {"v": 1, "tipo": TIPO_RESPOSTA}).encode("ascii"))
        selado[24] = ord("A") if selado[24] != ord("A") else ord("B")
        with self.assertRaises(Exception):
            abrir_envelope(chave, selado.decode("ascii"))

    def test_versao_e_tipo_desconhecidos_sem_envelope(self):
        chave = base64.b64decode(CHAVE)
        for corpo in ({"v": 2, "tipo": TIPO_RESPOSTA}, {"v": 1, "tipo": "qualquer"}, {"tipo": TIPO_RESPOSTA}):
            with self.assertRaises(ValueError):
                abrir_envelope(chave, selar_envelope(chave, corpo))

    def test_texto_de_cliente_com_acento_nao_aparece_no_cabecalho(self):
        chave = base64.b64decode(CHAVE)
        selado = selar_envelope(chave, {"v": 1, "tipo": TIPO_PEDIDO, "texto": "Caf\u00e9 com leite \u00e7 \u00e3o"})
        bruto = montar_mail(f"{ASSUNTO_PREFIXO} PDV m-1", selado)
        self.assertTrue(bruto.decode("ascii").isascii(), "o recado inteiro tem de ser ASCII")
        self.assertEqual(corpo_do_mail(message_from_bytes(bruto))["texto"], "Caf\u00e9 com leite \u00e7 \u00e3o")

    def test_a_ruptura_de_linha_do_servidor_nao_quebra_a_leitura(self):
        """Corpo base64 pode chegar quebrado pelo transporte: a leitura junta os pedacos."""
        corpo = {"v": 1, "tipo": TIPO_RESPOSTA, "de": NUMERO, "texto": "quero sim", "referencia": "m-1"}
        selado = selar_envelope(base64.b64decode(CHAVE), corpo)
        quebrado = "\r\n".join(selado[i : i + 40] for i in range(0, len(selado), 40))
        bruto = montar_mail(f"{ASSUNTO_PREFIXO} PDV m-1", quebrado)
        motorista = self.motorista(imap_factory=lambda *a: ServidorIMAP([bruto]))
        self.assertEqual([reply.text for reply in motorista.poll_inbound()], ["quero sim"])


class ConfiguracaoTeste(PonteDeEmail):
    def test_desligada_e_a_escolha_por_padrao(self):
        self.assertIs(EmailSettings().enabled, False)
        self.assertIn("conta", EmailSettings().faltando())

    def test_ajustes_gravados_sao_os_mesmos_lidos(self):
        original = self.ajustes(pop3_host="pop3.test.invalid", smtp_security="starttls")
        relida = EmailSettings.from_dict(original.to_dict())
        self.assertEqual(relida.to_dict(), original.to_dict())

    def test_o_arquivo_da_ponte_nunca_tem_senha_nem_chave_em_texto_claro(self):
        bruto = json.dumps(self.ajustes().to_dict())
        self.assertNotIn(SENHA, bruto)
        self.assertNotIn(CHAVE, bruto)
        self.assertIn('"password_sealed"', bruto)
        self.assertIn('"bridge_key_sealed"', bruto)
        # o segredo so aparece aberto, na mao de quem ja tem o cofre da fila
        self.assertEqual(self.vault.open(self.ajustes().bridge_key_sealed), CHAVE)

    def test_campo_futuro_nao_derruba_a_leitura(self):
        relida = EmailSettings.from_dict({"user": "loja@test.invalid", "futuro": 1})
        self.assertEqual(relida.user, "loja@test.invalid")

    def test_porta_fora_de_faixa_volta_ao_padrao(self):
        ajustes = EmailSettings(smtp_port=99999, imap_port=0, smtp_security="criativo", max_poll_messages=-5)
        self.assertEqual(ajustes.smtp_port, 465)
        self.assertEqual(ajustes.imap_port, 993)
        self.assertEqual(ajustes.smtp_security, "ssl")
        self.assertEqual(ajustes.max_poll_messages, 1)

    def test_imap_e_a_leitura_preferida_e_pop3_a_reserva(self):
        self.assertEqual(self.ajustes().protocolo_de_leitura, "imap")
        self.assertEqual(self.ajustes(imap_host="", pop3_host="pop3.test.invalid").protocolo_de_leitura, "pop3")
        self.assertEqual(self.ajustes(imap_host="", pop3_host="").protocolo_de_leitura, "")

    def test_sem_endereco_escolhido_a_conta_faz_os_dois_papeis(self):
        ajustes = self.ajustes(queue_address="", from_address="")
        self.assertEqual(ajustes.endereco_fila, "loja@loja.test.invalid")
        self.assertEqual(ajustes.endereco_remetente, "loja@loja.test.invalid")

    def test_o_registro_conhece_a_ponte_pelo_nome(self):
        registro = TransportRegistry()
        motorista = self.motorista()
        registro.register(motorista)
        registro.bind("PDV", "smtp_email")
        self.assertIs(registro.driver_for("PDV"), motorista)
        # registrar nao e vincular: o vizinho continua sem meio
        self.assertIsNone(registro.driver_for("HUB"))


# ------------------------------------------------------------ zero conexao


class ZeroConexaoTeste(PonteDeEmail):
    """O gravador: qualquer tentativa de saida de rede fica registrada aqui."""

    def alarmes(self, rede: list[str]):
        def alarme(nome):
            def disparar(*args, **kwargs):
                rede.append(f"{nome} {args[:2]}")
                raise OSError(f"rede proibida neste teste: {nome}")

            return disparar

        return [
            mock.patch.object(smtplib, "SMTP", alarme("smtplib.SMTP")),
            mock.patch.object(smtplib, "SMTP_SSL", alarme("smtplib.SMTP_SSL")),
            mock.patch.object(imaplib, "IMAP4", alarme("imaplib.IMAP4")),
            mock.patch.object(imaplib, "IMAP4_SSL", alarme("imaplib.IMAP4_SSL")),
            mock.patch.object(poplib, "POP3", alarme("poplib.POP3")),
            mock.patch.object(poplib, "POP3_SSL", alarme("poplib.POP3_SSL")),
            mock.patch.object(socket, "create_connection", alarme("socket.create_connection")),
            mock.patch.object(socket, "getaddrinfo", alarme("socket.getaddrinfo")),
        ]

    def sob_alarme(self, acao, rede: list[str]):
        alvos = self.alarmes(rede)
        for alvo in alvos:
            alvo.start()
        try:
            acao()
        finally:
            for alvo in alvos:
                alvo.stop()
        return rede

    def test_a_ponte_desligada_nao_toca_na_rede(self):
        settings = self.ajustes(enabled=False, pop3_host="pop3.test.invalid")
        # sem fabrica nenhuma: aqui sao os caminhos reais de saida do modulo que estao na mira
        motorista = self.motorista(settings)

        def mexer_na_ponte():
            self.assertIs(motorista.health().available, False)
            self.assertEqual(motorista.submit(pedido()).outcome, "indisponivel")
            self.assertEqual(motorista.poll_inbound(), [])
            self.assertIsNone(motorista.resolve_uncertain(pedido()))
            motorista.shutdown()

        self.assertEqual(self.sob_alarme(mexer_na_ponte, []), [])

    def test_o_alarme_enche_quando_a_ponte_esta_ligada(self):
        """Contra-prova do teste acima: sem ela o verde seria por enfeite."""
        envio = self.motorista()
        rede = self.sob_alarme(lambda: envio.submit(pedido()), [])
        self.assertEqual(len(rede), 1, rede)
        self.assertIn("smtplib.SMTP_SSL", rede[0])
        self.assertIn("smtp.test.invalid", rede[0])

        leitura = self.motorista(self.ajustes(imap_host="imap.test.invalid", pop3_host=""))
        rede = self.sob_alarme(lambda: leitura.poll_inbound(), [])
        self.assertEqual(len(rede), 1, rede)
        self.assertIn("imaplib.IMAP4_SSL", rede[0])
        self.assertIn("imap.test.invalid", rede[0])

    def test_meio_desligado_nao_aparece_vivo_para_a_origem(self):
        registro = TransportRegistry()
        registro.register(self.motorista(self.ajustes(enabled=False)))
        registro.bind("PDV", "smtp_email")

        def checar():
            self.assertIs(registro.health()["PDV"].available, False)

        self.assertEqual(self.sob_alarme(checar, []), [])

    def test_a_ponte_desligada_nao_chama_nem_a_fabrica_de_saida(self):
        chamada: list[tuple] = []
        motorista = self.motorista(self.ajustes(enabled=False), smtp_factory=lambda *a: chamada.append(a))
        self.assertEqual(motorista.submit(pedido()).outcome, "indisponivel")
        self.assertEqual(motorista.poll_inbound(), [])
        self.assertEqual(chamada, [])

    def test_a_chave_desligada_segura_a_rede_mesmo_com_a_caixa_ligada(self):
        """Fora de alcance fechado e a caixa aberta: a ponte continua sem tocar em nada."""
        motorista = self.motorista(self.ajustes(fora_do_alcance=False))

        def mexer_na_ponte():
            self.assertIs(motorista.health().available, False)
            self.assertEqual(motorista.submit(pedido()).outcome, "indisponivel")
            self.assertEqual(motorista.poll_inbound(), [])
            self.assertIsNone(motorista.resolve_uncertain(pedido()))
            self.assertIs(motorista.ligada, False)

        self.assertEqual(self.sob_alarme(mexer_na_ponte, []), [])

    def test_a_chave_ligada_e_o_que_deixa_a_mensagem_sair(self):
        """Contra-prova do caso acima: armada a mesma conta, o alarme enche uma vez."""
        motorista = self.motorista(self.ajustes(fora_do_alcance=True))
        rede = self.sob_alarme(lambda: motorista.submit(pedido()), [])
        self.assertEqual(len(rede), 1, rede)
        self.assertIn("smtplib.SMTP_SSL", rede[0])

    def test_a_ponte_ligada_sem_cofre_bate_na_porta_do_cofre(self):
        motorista = EmailBridgeDriver(self.ajustes(), vault=None)

        def mexer_na_ponte():
            self.assertIs(motorista.health().available, True, "ligada na configuracao e o que ela sabe")
            self.assertEqual(motorista.submit(pedido()).outcome, "recusado")
            self.assertEqual(motorista.poll_inbound(), [])

        self.assertEqual(self.sob_alarme(mexer_na_ponte, []), [])
        self.assertIn("cofre", motorista.ultimo_erro)


# ------------------------------------------------------- a chave fora de alcance


class ForaDeAlcanceTeste(PonteDeEmail):
    """A caixa ligada nao basta: quem decide sair da rede da loja e o operador.

    Os dois casos que mexem na rede vivem em ZeroConexaoTeste, dono do alarme.
    """

    def test_ligar_a_caixa_por_si_so_nao_arma_a_saida(self):
        self.assertIs(EmailSettings(enabled=True).fora_do_alcance, False, "nada se arma sozinho")
        self.assertIs(EmailSettings.from_dict({"enabled": True}).fora_do_alcance, False)
        self.assertIs(EmailSettings.from_dict({"enabled": "sim"}).fora_do_alcance, False)

    def test_o_motivo_na_tela_cita_a_chave_e_nao_cita_segredo(self):
        motorista = self.motorista(self.ajustes(fora_do_alcance=False))
        saude = motorista.health()
        self.assertIn("Autoriza e-mail quando o celular nao responder no Wi-Fi da loja", saude.reason)
        self.assertNotIn("Liga fora de alcance", saude.reason, "o motivo cita o nome que o lojista ve")
        for segredo in (SENHA, CHAVE):
            self.assertNotIn(segredo, saude.reason)
            self.assertNotIn(segredo, str(motorista.describe()))

    def test_o_arquivo_antigo_sem_a_chave_continua_lido_e_desligado(self):
        """Um messaging.json de antes da chave e lido, e a saida para a rua vem fechada."""
        de_antes = {
            "enabled": True,
            "user": "loja@loja.test.invalid",
            "password_sealed": self.vault.seal(SENHA),
            "bridge_key_sealed": self.vault.seal(CHAVE),
            "smtp_host": "smtp.test.invalid",
            "imap_host": "imap.test.invalid",
            "state_path": self.arquivo_de_estado,
        }
        settings = EmailSettings.from_dict(de_antes)
        self.assertIs(settings.enabled, True)
        self.assertIs(settings.fora_do_alcance, False)
        self.assertIn("fora_do_alcance", settings.to_dict(), "a chave passa a acompanhar o bloco")
        gravado = settings.to_dict()
        self.assertIs(EmailSettings.from_dict(gravado).fora_do_alcance, False, "ler o que gravou nao arma")

    def test_a_descricao_diz_a_chave_como_o_celular_diz_a_dele(self):
        desligada = self.motorista(self.ajustes(fora_do_alcance=False)).describe()
        self.assertIs(desligada["fora_do_alcance"], False)
        self.assertIs(desligada["ligada"], False, "ligada na tela e poder enviar, nao querer")
        armada = self.motorista(self.ajustes(fora_do_alcance=True)).describe()
        self.assertIs(armada["fora_do_alcance"], True)
        self.assertIs(armada["ligada"], True)

    def test_a_chave_desligada_para_mas_nao_realoca_a_origem(self):
        """Parada e parada: o pedido nao migra para o canal vizinho por conta propria."""
        caixa = self.motorista(self.ajustes(fora_do_alcance=False))
        reserva = LoopbackTransportDriver(device_id="ensaio", available=True)
        registro = TransportRegistry()
        registro.register(caixa)
        registro.register(reserva)
        registro.bind("PDV", "smtp_email")
        self.assertIs(registro.driver_for("PDV"), caixa, "a origem fica na caixa que o lojista escolheu")
        self.assertEqual(caixa.submit(pedido()).outcome, "indisponivel")
        self.assertEqual({"PDV": "smtp_email"}, registro.bindings(), "nada apontou para a reserva")


class SondaDeAcessoTeste(PonteDeEmail):
    """O botao "Testar acesso" do painel (Onda B6-6) na caixa postal da loja.

    A sonda entra, se apresenta e sai. Ela nunca le recado, nunca marca nada como
    lido e nunca escreve: um teste de acesso que mexe na caixa derruba a fila por
    tras - o celular responde, a resposta desaparece e o lojista nao sabe por que.
    """

    def test_a_ponte_desligada_nao_abre_conexao_nenhuma(self):
        chamada: list[str] = []
        motorista = self.motorista(
            self.ajustes(enabled=False),
            smtp_factory=lambda *a: chamada.append("smtp"),
            imap_factory=lambda *a: chamada.append("imap"),
        )
        checagem = motorista.testar_acesso()
        self.assertFalse(checagem.available)
        self.assertIn("desligada", checagem.reason)
        self.assertEqual(chamada, [])

    def test_a_saida_confere_e_nenhum_recado_sai_para_a_rua(self):
        servidor = ServidorSMTP()
        motorista = self.motorista(self.ajustes(imap_host=""), smtp_factory=lambda *a: servidor)
        checagem = motorista.testar_acesso()
        self.assertTrue(checagem.available, checagem.reason)
        self.assertEqual(servidor.logins, [("loja@loja.test.invalid", SENHA)])
        self.assertEqual(servidor.enviados, [])
        self.assertTrue(servidor.fechado, "a conexao de prova tem de ser fechada")
        self.assertIn("leitura esta desligada", checagem.reason)
        self.assertEqual(checagem.detail, motorista.device_id)

    def test_a_sonda_de_imap_e_so_entrar_e_sair(self):
        caixa = ServidorIMAP([])
        motorista = self.motorista(
            smtp_factory=lambda *a: ServidorSMTP(), imap_factory=lambda *a: caixa
        )
        checagem = motorista.testar_acesso()
        self.assertTrue(checagem.available, checagem.reason)
        self.assertEqual(checagem.reason, "")
        self.assertEqual(caixa.chamadas, ["login:loja@loja.test.invalid", "logout"])
        self.assertEqual(caixa.senhas, [SENHA])

    def test_a_sonda_de_pop3_sai_pelo_verbo_do_pop3(self):
        caixa = ServidorPOP3([])
        motorista = self.motorista(
            self.ajustes(imap_host="", pop3_host="pop3.test.invalid"),
            smtp_factory=lambda *a: ServidorSMTP(),
            pop3_factory=lambda *a: caixa,
        )
        checagem = motorista.testar_acesso()
        self.assertTrue(checagem.available, checagem.reason)
        self.assertEqual(caixa.chamadas, ["user:loja@loja.test.invalid", "pass", "quit"])

    def test_saida_boa_com_leitura_recusada_ainda_diz_que_da_para_enviar(self):
        def caixa_que_recusa(host, porta):
            raise imaplib.IMAP4.error("credencial recusada")

        motorista = self.motorista(
            smtp_factory=lambda *a: ServidorSMTP(), imap_factory=caixa_que_recusa
        )
        checagem = motorista.testar_acesso()
        self.assertTrue(checagem.available)
        self.assertIn("a saida confere", checagem.reason)
        self.assertIn("leitura falhou", checagem.reason)
        self.assertIn("IMAP: credencial recusada", checagem.reason)

    def test_a_caixa_que_fala_metade_tambem_vira_texto_e_nao_estouro(self):
        caixa = ServidorIMAP([])

        def login_troncado(usuario, senha):
            raise OSError("mao fechada no meio do aperto")

        caixa.login = login_troncado
        motorista = self.motorista(
            smtp_factory=lambda *a: ServidorSMTP(), imap_factory=lambda *a: caixa
        )
        self.assertIn("leitura falhou", motorista.testar_acesso().reason)

    def test_a_saida_recusada_derruba_o_acesso_e_fecha_a_conexao(self):
        recusa = smtplib.SMTPAuthenticationError(535, b"senha errada")
        servidor = ServidorSMTP(erro_login=recusa)
        motorista = self.motorista(smtp_factory=lambda *a: servidor)
        checagem = motorista.testar_acesso()
        self.assertFalse(checagem.available)
        self.assertIn("recusou a credencial", checagem.reason)
        self.assertTrue(servidor.fechado)

    def test_a_saida_que_nao_responde_devolve_o_motivo_do_sistema(self):
        def sem_resposta(host, porta):
            raise OSError("tempo esgotado")

        checagem = self.motorista(smtp_factory=sem_resposta).testar_acesso()
        self.assertFalse(checagem.available)
        self.assertIn("nao deu para falar com o servidor de saida", checagem.reason)
        self.assertIn("tempo esgotado", checagem.reason)

    def test_sem_cofre_a_sonda_reclama_antes_de_bater_na_porta(self):
        chamada: list[str] = []
        motorista = EmailBridgeDriver(
            self.ajustes(),
            vault=None,
            smtp_factory=lambda *a: chamada.append("smtp"),
            imap_factory=lambda *a: chamada.append("imap"),
        )
        checagem = motorista.testar_acesso()
        self.assertFalse(checagem.available)
        self.assertIn("cofre", checagem.reason)
        self.assertEqual(chamada, [])

    def test_a_sonda_nunca_usa_o_caminho_de_ida_e_volta(self):
        """Se a sonda chamasse ``submit`` ou ``poll_inbound``, mexeria na caixa do cliente."""

        def proibido(*_a, **_kw):
            raise AssertionError("a sonda usou o caminho de ida e volta")

        motorista = self.motorista(smtp_factory=lambda *a: ServidorSMTP())
        with mock.patch.object(motorista, "submit", proibido), mock.patch.object(
            motorista, "poll_inbound", proibido
        ):
            self.assertTrue(motorista.testar_acesso().available)


# ------------------------------------------------------------------ envio


class EnvioTeste(PonteDeEmail):
    def test_o_pedido_entra_na_caixa_cifrado(self):
        servidor = ServidorSMTP()
        motorista = self.motorista(smtp_factory=lambda *a: servidor)
        resultado = motorista.submit(pedido())
        self.assertEqual(resultado.outcome, "aceito")
        self.assertEqual(resultado.reference, "m-1")
        self.assertEqual(servidor.logins, [("loja@loja.test.invalid", SENHA)])
        self.assertTrue(servidor.fechado, "a conexao de saida precisa ser fechada")
        corpo = corpo_do_mail(servidor.enviados[0])
        self.assertEqual(corpo["tipo"], TIPO_PEDIDO)
        self.assertEqual(corpo["para"], NUMERO)
        self.assertEqual(corpo["texto"], "Retire sua encomenda")
        self.assertEqual(corpo["origem"], "PDV")
        self.assertEqual(corpo["referencia"], "m-1")
        self.assertEqual(corpo["id_externo"], "pdv-100")
        self.assertEqual(corpo["quando"], 1000.0)

    def test_o_cabecalho_do_pedido_nao_entrega_o_cliente(self):
        servidor = ServidorSMTP()
        motorista = self.motorista(smtp_factory=lambda *a: servidor)
        motorista.submit(pedido())
        mail = servidor.enviados[0]
        self.assertNotIn(NUMERO, str(mail["Subject"]))
        self.assertNotIn(NUMERO, str(mail["Message-ID"]))
        self.assertNotIn(NUMERO, str(mail["To"]))
        self.assertNotIn(NUMERO, str(mail["From"]))
        # o recado inteiro, cabecalho e corpo, nao contem o numero em claro
        self.assertNotIn(NUMERO.encode("ascii"), bytes(mail))

    def test_a_saida_usa_o_endereco_escolhido_para_a_fila(self):
        servidor = ServidorSMTP()
        motorista = self.motorista(
            self.ajustes(from_address="balcao@loja.test.invalid", queue_address="fila@loja.test.invalid"),
            smtp_factory=lambda *a: servidor,
        )
        motorista.submit(pedido())
        mail = servidor.enviados[0]
        self.assertEqual(str(mail["From"]), "balcao@loja.test.invalid")
        self.assertEqual(str(mail["To"]), "fila@loja.test.invalid")
        self.assertTrue(str(mail["Message-ID"]).endswith("@gaspar.local>"))

    def test_sem_endereco_escolhido_a_saida_sai_da_conta(self):
        servidor = ServidorSMTP()
        motorista = self.motorista(
            self.ajustes(from_address="", queue_address=""),
            smtp_factory=lambda *a: servidor,
        )
        motorista.submit(pedido())
        mail = servidor.enviados[0]
        self.assertEqual(str(mail["From"]), "loja@loja.test.invalid")
        self.assertEqual(str(mail["To"]), "loja@loja.test.invalid")

    def test_pedido_sem_origem_valida_e_recusado(self):
        servidor = ServidorSMTP()
        motorista = self.motorista(smtp_factory=lambda *a: servidor)
        self.assertEqual(motorista.submit(pedido(origem="")).outcome, "recusado")
        self.assertEqual(motorista.submit(pedido(origem="balcao da loja")).outcome, "recusado")
        self.assertEqual(servidor.enviados, [])

    def test_codigo_novo_da_familia_sai_pela_mesma_caixa(self):
        servidor = ServidorSMTP()
        motorista = self.motorista(smtp_factory=lambda *a: servidor)
        resultado = motorista.submit(pedido(origem="INK"))
        self.assertEqual(resultado.outcome, "aceito")
        self.assertEqual(corpo_do_mail(servidor.enviados[0])["origem"], "INK")

    def test_pedido_sem_numero_valido_e_recusado_antes_de_sair(self):
        servidor = ServidorSMTP()
        motorista = self.motorista(smtp_factory=lambda *a: servidor)
        for destino in ("abc", "", None):
            self.assertEqual(motorista.submit(pedido(recipient=destino)).outcome, "recusado", destino)
        self.assertEqual(servidor.enviados, [])

    def test_o_servidor_que_recusa_a_credencial_devolve_recusado(self):
        recusa = smtplib.SMTPAuthenticationError(535, b"senha errada")
        servidor = ServidorSMTP(erro_login=recusa)
        motorista = self.motorista(smtp_factory=lambda *a: servidor)
        resultado = motorista.submit(pedido())
        self.assertEqual(resultado.outcome, "recusado")
        self.assertIn("credencial", resultado.reason)
        self.assertEqual(servidor.enviados, [])

    def test_a_saida_que_nao_abre_e_recusada(self):
        motorista = self.motorista(smtp_factory=_explodir)
        resultado = motorista.submit(pedido())
        self.assertEqual(resultado.outcome, "recusado")
        self.assertIn("servidor de saida", resultado.reason)

    def test_queda_no_meio_da_entrega_e_incerta_e_nao_reenvia(self):
        servidor = ServidorQueCaiNoMeio()
        motorista = self.motorista(smtp_factory=lambda *a: servidor)
        resultado = motorista.submit(pedido())
        self.assertEqual(resultado.outcome, "incerto")
        self.assertIn("confirmar", resultado.reason)
        self.assertEqual(servidor.enviados, [], "o pedido nao pode ser empurrado duas vezes")

    def test_o_servidor_que_devolve_codigo_de_recusa_e_recusado(self):
        recusa = smtplib.SMTPRecipientsRefused({"loja@loja.test.invalid": (550, b"caixa cheia")})
        servidor = ServidorSMTP(excecao_envio=recusa)
        motorista = self.motorista(smtp_factory=lambda *a: servidor)
        self.assertEqual(motorista.submit(pedido()).outcome, "recusado")

    def test_a_ajustes_incompleto_devolve_indisponivel(self):
        motorista = self.motorista(self.ajustes(smtp_host=""))
        resultado = motorista.submit(pedido())
        self.assertEqual(resultado.outcome, "indisponivel")
        self.assertIn("servidor de saida", resultado.reason)

    def test_a_senha_do_cofre_errada_devolve_recusado_sem_sair(self):
        settings = self.ajustes(password_sealed=self.vault.seal(SENHA + "!"), bridge_key_sealed="fora-do-cofre")
        servidor = ServidorSMTP()
        cofre_de_outra_maquina = Vault(bytes(range(64)))
        motorista = EmailBridgeDriver(settings, vault=cofre_de_outra_maquina, smtp_factory=lambda *a: servidor)
        self.assertEqual(motorista.submit(pedido()).outcome, "recusado")
        self.assertEqual(servidor.enviados, [])
        self.assertEqual(servidor.logins, [])

    def test_o_starttls_e_usado_quando_a_saida_pedir(self):
        class ComTLS(ServidorSMTP):
            def __init__(self):
                super().__init__()
                self.tls = False

            def starttls(self):
                self.tls = True

        servidor = ComTLS()
        motorista = self.motorista(self.ajustes(smtp_security="starttls"), smtp_factory=lambda *a: servidor)
        self.assertEqual(motorista.submit(pedido()).outcome, "aceito")
        self.assertTrue(servidor.tls)

    def test_a_saida_plana_existe_para_tubo_de_teste_local(self):
        servidor = ServidorSMTP()
        motorista = self.motorista(self.ajustes(smtp_security="plano"), smtp_factory=lambda *a: servidor)
        self.assertEqual(motorista.submit(pedido()).outcome, "aceito")


def _explodir(*args, **kwargs):
    raise OSError("sem saida")


# --------------------------------------------------------------- recepcao


class LeituraTeste(PonteDeEmail):
    def test_a_resposta_do_cliente_sai_da_caixa_imap(self):
        bruto = recado(TIPO_RESPOSTA, de=NUMERO, texto="quero sim", referencia="m-1")
        caixa = ServidorIMAP([bruto])
        motorista = self.motorista(imap_factory=lambda *a: caixa)
        replies = motorista.poll_inbound()
        self.assertEqual(len(replies), 1)
        self.assertEqual(replies[0].sender, NUMERO)
        self.assertEqual(replies[0].text, "quero sim")
        self.assertEqual(replies[0].reference, "m-1")
        self.assertEqual(replies[0].device_id, "celular-loja")
        self.assertEqual(replies[0].received_at, 2000.0)
        self.assertEqual(caixa.senhas, [SENHA])
        self.assertEqual(caixa.chamadas[0], "login:loja@loja.test.invalid")
        self.assertIn("logout", caixa.chamadas)

    def test_o_cursor_da_caixa_nao_deixa_relr_o_mesmo_recado(self):
        bruto = recado(TIPO_RESPOSTA, de=NUMERO, texto="quero sim", referencia="m-1")
        motorista = self.motorista(imap_factory=lambda *a: ServidorIMAP([bruto]))
        self.assertEqual(len(motorista.poll_inbound()), 1)
        self.assertEqual(motorista.poll_inbound(), [], "a segunda leitura nao pode repetir a resposta")
        # e o que foi lido fica gravado no arquivo de estado
        relido = BridgeState(Path(self.arquivo_de_estado))
        self.assertEqual(relido.uid_imap, 1)
        self.assertEqual(len(relido.lidos), 1, "o recado lido fica anotado no estado")

    def test_recado_sem_carimbo_nao_se_repete_na_pop3(self):
        bruto = recado(TIPO_RESPOSTA, de=NUMERO, texto="quero sim")
        servidor = ServidorPOP3([bruto])
        settings = self.ajustes(imap_host="", pop3_host="pop3.test.invalid")
        motorista = self.motorista(settings, pop3_factory=lambda *a: servidor)
        self.assertEqual(len(motorista.poll_inbound()), 1)
        self.assertEqual(motorista.poll_inbound(), [], "sem cursor, o carimbo do recado tem de bastar")

    def test_a_leitura_por_pop3_usa_a_reserva(self):
        bruto = recado(TIPO_RESPOSTA, de=NUMERO, texto="quero sim", referencia="m-1")
        servidor = ServidorPOP3([bruto])
        settings = self.ajustes(imap_host="", pop3_host="pop3.test.invalid")
        motorista = self.motorista(settings, pop3_factory=lambda *a: servidor)
        replies = motorista.poll_inbound()
        self.assertEqual([reply.text for reply in replies], ["quero sim"])
        self.assertEqual(servidor.chamadas, ["user:loja@loja.test.invalid", "pass", "quit"])

    def test_o_comprovante_guarda_o_que_o_celular_viu(self):
        bruto = recado(TIPO_COMPROVANTE, para=NUMERO, estado=ESTADO_ENTREGUE, referencia="m-1")
        motorista = self.motorista(imap_factory=lambda *a: ServidorIMAP([bruto]))
        replies = motorista.poll_inbound()
        self.assertEqual(replies[0].text, ESTADO_ENTREGUE)
        self.assertEqual(replies[0].sender, NUMERO)
        self.assertEqual(replies[0].reference, "m-1")
        self.assertEqual(motorista.estado.recibo_de("m-1"), ESTADO_ENTREGUE)

    def test_comprovante_aprendido_desfaz_o_incerto_sem_reenviar(self):
        bruto = recado(TIPO_COMPROVANTE, para=NUMERO, estado=ESTADO_ENTREGUE, referencia="m-1")
        motorista = self.motorista(imap_factory=lambda *a: ServidorIMAP([bruto]))
        self.assertIsNone(motorista.resolve_uncertain(pedido()))
        motorista.poll_inbound()
        resultado = motorista.resolve_uncertain(pedido())
        self.assertEqual(resultado.outcome, "aceito")
        self.assertEqual(resultado.reference, "m-1")
        falho = recado(TIPO_COMPROVANTE, para=NUMERO, estado=ESTADO_FALHOU, referencia="m-2")
        outra = self.motorista(
            self.ajustes(state_path=str(self.base / "outra-caixa.json")),
            imap_factory=lambda *a: ServidorIMAP([falho]),
        )
        outra.poll_inbound()
        self.assertEqual(outra.resolve_uncertain(pedido(id="m-2")).outcome, "recusado")

    def test_o_estado_da_caixa_sobrevive_ao_reinico(self):
        bruto = recado(TIPO_COMPROVANTE, para=NUMERO, estado=ESTADO_ENTREGUE, referencia="m-9")
        self.motorista(imap_factory=lambda *a: ServidorIMAP([bruto])).poll_inbound()
        relido = BridgeState(Path(self.arquivo_de_estado))
        self.assertEqual(relido.recibo_de("m-9"), ESTADO_ENTREGUE)
        self.assertEqual(relido.uid_imap, 1)
        # motorista novo, arquivo na mao: a caixa nao e lida de novo
        servidor = ServidorIMAP([bruto])
        novo = self.motorista(imap_factory=lambda *a: servidor)
        self.assertEqual(novo.poll_inbound(), [])
        self.assertEqual(servidor.busca, "2:*")
        self.assertEqual(novo.resolve_uncertain(pedido(id="m-9")).outcome, "aceito")

    def test_a_resposta_forjada_nao_entra_na_fila(self):
        bruto = recado(TIPO_RESPOSTA, chave=CHAVE_ALHEIA, de="11911112222", texto="sim")
        motorista = self.motorista(imap_factory=lambda *a: ServidorIMAP([bruto]))
        self.assertEqual(motorista.poll_inbound(), [])
        self.assertEqual(motorista.recados_da_ponte, 1, "a marca estava no assunto")
        self.assertEqual(motorista.corpos_sem_abertura, 1, "e o corpo nao abriu")
        self.assertEqual(Path(self.arquivo_de_estado).exists(), True)

    def test_a_correspondencia_de_fora_da_ponte_e_ignorada(self):
        bruto = montar_mail("Nota fiscal da semana", "segue em anexo")
        motorista = self.motorista(imap_factory=lambda *a: ServidorIMAP([bruto]))
        self.assertEqual(motorista.poll_inbound(), [])
        self.assertEqual(motorista.recados_da_ponte, 0)

    def test_o_pedido_que_nos_mesmos_escrevemos_nao_vira_resposta(self):
        servidor = ServidorSMTP()
        self.motorista(smtp_factory=lambda *a: servidor).submit(pedido())
        bruto = bytes(servidor.enviados[0])
        leitor = self.motorista(imap_factory=lambda *a: ServidorIMAP([bruto]))
        self.assertEqual(leitor.poll_inbound(), [])
        self.assertEqual(leitor.recados_da_ponte, 1)

    def test_resposta_sem_prova_bastante_fica_na_caixa(self):
        casos = [
            recado(TIPO_RESPOSTA, de="", texto="sem remetente"),
            recado(TIPO_RESPOSTA, de="11", texto="numero curto demais"),
            recado(TIPO_RESPOSTA, de=NUMERO, texto="   "),
            recado(TIPO_COMPROVANTE, para=NUMERO, estado="esquisito"),
            recado(TIPO_COMPROVANTE, para="", estado=ESTADO_ENTREGUE),
        ]
        for bruto in casos:
            motorista = self.motorista(imap_factory=lambda *a: ServidorIMAP([bruto]))
            self.assertEqual(motorista.poll_inbound(), [], bruto[:48])
            self.assertEqual(motorista.estado.recibos, {})

    def test_resposta_longa_demais_entra_truncada_em_vez_de_jogada_fora(self):
        bruto = recado(TIPO_RESPOSTA, de=NUMERO, texto="y" * (MAX_TEXTO + 200), referencia="m-1")
        motorista = self.motorista(imap_factory=lambda *a: ServidorIMAP([bruto]))
        replies = motorista.poll_inbound()
        self.assertEqual(len(replies[0].text), MAX_TEXTO)

    def test_a_caixa_que_nao_responde_a_busca_nao_derruba_a_ronda(self):
        caixa = ServidorIMAP([], resposta_busca="NO")
        motorista = self.motorista(imap_factory=lambda *a: caixa)
        self.assertEqual(motorista.poll_inbound(), [])
        self.assertIn("busca", motorista.ultimo_erro)
        saude = motorista.health()
        self.assertTrue(saude.available, "meio ligado com leitura ruim ainda e ligado")
        self.assertIn("caixa postal", saude.reason)

    def test_a_caixa_que_explode_nao_derruba_a_ronda(self):
        motorista = self.motorista(imap_factory=_explodir)
        self.assertEqual(motorista.poll_inbound(), [])
        self.assertIn("IMAP", motorista.ultimo_erro)

    def test_a_leitura_sem_servidor_de_leitura_nao_sai(self):
        motorista = self.motorista(self.ajustes(imap_host="", pop3_host=""))
        self.assertEqual(motorista.poll_inbound(), [])

    def test_o_que_a_ponte_diz_para_o_painel_nao_tem_segredo(self):
        motorista = self.motorista(imap_factory=lambda *a: ServidorIMAP([]))
        motorista.poll_inbound()
        descricao = motorista.describe()
        self.assertEqual(descricao["nome"], "smtp_email")
        self.assertEqual(descricao["leitura"], "imap")
        self.assertEqual(descricao["ligada"], True)
        self.assertNotIn(SENHA, json.dumps(descricao))
        self.assertNotIn(CHAVE, json.dumps(descricao))
        self.assertNotIn(motorista.settings.password_sealed, json.dumps(descricao))


# ------------------------------------------------------------- correlacao


class CorrelacaoTeste(PonteDeEmail):
    def test_a_referencia_cifrada_escolhe_o_dono(self):
        motorista = self.motorista()
        dois = [breve("m-1"), breve("m-2")]
        reply = InboundReply("celular-loja", NUMERO, "quero sim", 2000.0, "m-2")
        self.assertEqual(motorista.correlate(reply, dois).id, "m-2")

    def test_referencia_fora_dos_candidatos_nao_escolhe_nada(self):
        motorista = self.motorista()
        reply = InboundReply("celular-loja", NUMERO, "quero sim", 2000.0, "m-99")
        self.assertIsNone(motorista.correlate(reply, [breve("m-1"), breve("m-2")]))

    def test_sem_referencia_nao_ha_prova(self):
        motorista = self.motorista()
        self.assertIsNone(motorista.correlate(InboundReply("cel", NUMERO, "sim", 1.0, ""), [breve("m-1")]))
        self.assertIsNone(motorista.correlate(InboundReply("cel", NUMERO, "sim", 1.0, "m-1"), []))

    def test_a_resposta_lida_prova_o_dono_diante_de_dois_candidatos(self):
        bruto = recado(TIPO_RESPOSTA, de=NUMERO, texto="quero sim", referencia="m-2")
        motorista = self.motorista(imap_factory=lambda *a: ServidorIMAP([bruto]))
        replies = motorista.poll_inbound()
        escolhidos = [motorista.correlate(reply, [breve("m-1"), breve("m-2")]) for reply in replies]
        self.assertEqual([escolhido.id for escolhido in escolhidos if escolhido], ["m-2"])


# ------------------------------------------------------- emoji, payload e registro


class EmojiEProtecaoTeste(PonteDeEmail):
    """A barra dos 480, o que sai na caixa e o que pode ficar no registro.

    Os emojis entram por escape porque a casa nao aceita caractere fora do ASCII
    nos .py do repositorio: \\U0001F600 e o mesmo sorriso que o lojista digita.
    """

    #: 1 caractere, 2 unidades UTF-16, 4 bytes UTF-8
    EMOJI = chr(0x1F600)
    #: pai + mae + filha amarrados por ZWJ: 5 caracteres, 8 unidades UTF-16, 18 bytes
    ZWJ = chr(0x200D)
    FAMILIA = chr(0x1F468) + ZWJ + chr(0x1F469) + ZWJ + chr(0x1F467)

    # ------------------------------------------------------------ a barra dos 480

    def test_a_barra_dos_480_conta_caractere_de_verdade_nao_unidade_utf16(self):
        texto = self.EMOJI * MAX_TEXTO
        self.assertEqual(len(texto), MAX_TEXTO, "o contrato conta caracteres, nao bytes")
        self.assertEqual(len(texto.encode("utf-16-le")) // 2, MAX_TEXTO * 2)
        self.assertEqual(len(texto.encode("utf-8")), MAX_TEXTO * 4)
        # quem medisse UTF-16 recusaria um pedido que o Gaspar aceita
        self.assertEqual(normalizar_texto(texto), texto)

    def test_480_emojis_passam_e_o_481_e_recusado_na_saida(self):
        servidor = ServidorSMTP()
        motorista = self.motorista(smtp_factory=lambda *a: servidor)
        cheio = motorista.submit(pedido(text=self.EMOJI * MAX_TEXTO))
        self.assertEqual(cheio.outcome, "aceito", cheio.reason)
        self.assertEqual(corpo_do_mail(servidor.enviados[0])["texto"], self.EMOJI * MAX_TEXTO)
        passou = motorista.submit(pedido(id="m-2", text=self.EMOJI * (MAX_TEXTO + 1)))
        self.assertEqual(passou.outcome, "recusado")
        self.assertIn("480", passou.reason)
        self.assertEqual(len(servidor.enviados), 1, "o que passou da barra nao sai")

    def test_a_familia_de_emojis_conta_por_peca_e_o_corte_nao_estoura(self):
        servidor = ServidorSMTP()
        motorista = self.motorista(smtp_factory=lambda *a: servidor)
        texto = self.FAMILIA * (MAX_TEXTO // len(self.FAMILIA))
        self.assertEqual(len(texto), 480, "96 familias de 5 caracteres")
        resultado = motorista.submit(pedido(text=texto))
        self.assertEqual(resultado.outcome, "aceito", resultado.reason)
        self.assertEqual(corpo_do_mail(servidor.enviados[0])["texto"], texto)

    def test_o_corte_da_leitura_devolve_480_caracteres_que_ainda_sao_utf8(self):
        bruto = recado(TIPO_RESPOSTA, de=NUMERO, texto=self.EMOJI * 700, referencia="m-1")
        motorista = self.motorista(imap_factory=lambda *a: ServidorIMAP([bruto]))
        replies = motorista.poll_inbound()
        self.assertEqual(len(replies), 1)
        texto = replies[0].text
        self.assertEqual(texto, self.EMOJI * MAX_TEXTO)
        self.assertEqual(len(texto), MAX_TEXTO)
        texto.encode("utf-8")  # corte por caractere nunca deixa sobrogate solto

    def test_o_corte_no_meio_de_uma_familia_vira_texto_valido(self):
        """Barra caindo dentro de uma familia: vira glifo incompleto, nunca estouro."""
        bruto = recado(
            TIPO_RESPOSTA, de=NUMERO, texto="a" + self.FAMILIA * 100, referencia="m-1"
        )
        motorista = self.motorista(imap_factory=lambda *a: ServidorIMAP([bruto]))
        texto = motorista.poll_inbound()[0].text
        self.assertEqual(len(texto), MAX_TEXTO)
        self.assertEqual(texto, ("a" + self.FAMILIA * 100)[:MAX_TEXTO])
        texto.encode("utf-8")

    def test_a_barra_da_porta_e_a_mesma_do_canal(self):
        """A porta e o canal usam a mesma regua: mesmo numero, mesmo veredito."""
        self.assertEqual(len(normalizar_texto(self.EMOJI * MAX_TEXTO)), MAX_TEXTO)
        with self.assertRaises(ValueError):
            normalizar_texto(self.EMOJI * (MAX_TEXTO + 1))

    # --------------------------------------------------------- payload enxuto

    def test_o_recado_de_saida_com_emoji_e_ascii_puro_na_fita(self):
        servidor = ServidorSMTP()
        motorista = self.motorista(smtp_factory=lambda *a: servidor)
        texto = "Obrigado pela preferencia " + self.EMOJI * 30
        resultado = motorista.submit(pedido(text=texto))
        self.assertEqual(resultado.outcome, "aceito", resultado.reason)
        bruto = bytes(servidor.enviados[0])
        self.assertTrue(bruto.decode("ascii").isascii(), "o recado inteiro tem de caber em ASCII")
        self.assertNotIn(NUMERO.encode("ascii"), bruto, "o numero do cliente nao vai na fita")
        self.assertNotIn(self.EMOJI.encode("utf-8"), bruto, "o emoji nao vai cru para a internet")
        self.assertNotIn(b"Obrigado", bruto, "o texto do cliente nao vai na fita")
        self.assertTrue(str(servidor.enviados[0]["Subject"]).isascii())
        self.assertEqual(corpo_do_mail(servidor.enviados[0])["texto"], texto)

    def test_o_payload_do_pedido_so_tem_os_oito_porteiros(self):
        servidor = ServidorSMTP()
        motorista = self.motorista(smtp_factory=lambda *a: servidor)
        motorista.submit(pedido(text=self.EMOJI * 10))
        corpo = corpo_do_mail(servidor.enviados[0])
        self.assertEqual(
            set(corpo),
            {"v", "tipo", "referencia", "origem", "id_externo", "para", "texto", "quando"},
            "nada alem dos porteiros do contrato sai na caixa",
        )
        self.assertNotIn("nome", corpo)
        self.assertNotIn("email", corpo)

    # ------------------------------------------- meio emoji: recusa, nao maquiagem

    def test_meio_emoji_partido_e_recusado_sem_deixar_rastro_no_motivo(self):
        servidor = ServidorSMTP()
        motorista = self.motorista(smtp_factory=lambda *a: servidor)
        resultado = motorista.submit(pedido(text="ok " + "\ud83d"))
        self.assertEqual(resultado.outcome, "recusado")
        self.assertEqual(resultado.reason, "a mensagem tem caracteres que o celular nao aceita")
        self.assertTrue(resultado.reason.isascii(), "o motivo tem de poder ser gravado em UTF-8")
        self.assertNotIn("\ud83d", resultado.reason)
        self.assertEqual(servidor.enviados, [], "meio emoji nao vira mensagem maquiada")

    def test_a_mesma_recusa_vale_para_o_canal_do_celular(self):
        """Paridade de protocolo: os dois canais recusam com a mesma frase."""
        com = self.motorista(smtp_factory=lambda *a: ServidorSMTP())
        motivo_email = com.submit(pedido(text="\ud83d")).reason
        with self.assertRaises(android_lan.AndroidLanError) as caixa:
            android_lan._json_seguro({"texto": "\ud83d"})
        self.assertEqual(motivo_email, str(caixa.exception))

    # ---------------------------------------------------- segredo fora do registro

    def test_o_servidor_que_ecoa_a_senha_na_saida_nao_deixa_a_senha_no_motivo(self):
        em_base64 = base64.b64encode(SENHA.encode("utf-8")).decode("ascii")
        servidor = ServidorSMTP(erro_login=RuntimeError(f"auth recusada: {SENHA} / {em_base64}"))
        motorista = self.motorista(smtp_factory=lambda *a: servidor)
        resultado = motorista.submit(pedido())
        self.assertEqual(resultado.outcome, "recusado")
        self.assertIn("credencial", resultado.reason)
        self.assertNotIn(SENHA, resultado.reason)
        self.assertNotIn(em_base64, resultado.reason)
        self.assertNotIn(motorista.settings.password_sealed, resultado.reason)

    def test_toda_saida_que_ecoa_a_senha_devolve_motivo_limpo(self):
        """Recusa e duvida passam pela mesma faxina: o motivo pode ir para a tela."""
        em_base64 = base64.b64encode(SENHA.encode("utf-8")).decode("ascii")
        eco = " " + SENHA + " " + em_base64

        class CaiNoMeio(ServidorSMTP):
            def send_message(self, mail):
                raise OSError("soquete fechado depois de" + eco)

        casos = [
            ("recusado", ServidorSMTP(excecao_envio=smtplib.SMTPDataError(500, ("corpo rejeitado:" + eco).encode()))),
            ("incerto", CaiNoMeio()),
        ]
        for veredito, servidor in casos:
            motorista = self.motorista(smtp_factory=lambda *a: servidor)
            resultado = motorista.submit(pedido())
            self.assertEqual(resultado.outcome, veredito, resultado.reason)
            self.assertNotIn(SENHA, resultado.reason, veredito)
            self.assertNotIn(em_base64, resultado.reason, veredito)
            self.assertIn("***", resultado.reason, veredito)

    def test_a_caixa_que_ecoa_a_senha_na_leitura_limpa_o_registro(self):
        """Servidor que devolve o que recebeu na autenticacao nao manda a senha para o log."""
        em_base64 = base64.b64encode(SENHA.encode("utf-8")).decode("ascii")
        caixa = ServidorIMAP([], erro_login=imaplib.IMAP4.abort("login falhou " + SENHA + " " + em_base64))
        motorista = self.motorista(imap_factory=lambda *a: caixa, smtp_factory=lambda *a: ServidorSMTP())
        self.assertEqual(motorista.poll_inbound(), [])
        self.assertIn("IMAP", motorista.ultimo_erro)
        self.assertNotIn(SENHA, motorista.ultimo_erro)
        self.assertNotIn(em_base64, motorista.ultimo_erro)
        saude = motorista.health()
        self.assertTrue(saude.available, "leitura ruim nao desliga a saida")
        self.assertNotIn(SENHA, saude.reason)
        painel = json.dumps(motorista.describe())
        self.assertNotIn(SENHA, painel)
        self.assertNotIn(motorista.settings.bridge_key_sealed, painel)
        sonda = motorista.testar_acesso()
        self.assertNotIn(SENHA, sonda.reason)
        self.assertIn("IMAP:", sonda.reason)
        self.assertIn("***", sonda.reason)

    # --------------------------------------------- a caixa postal fica como estava

    def test_a_ponte_nao_marca_nao_move_nao_apaga_nada_na_caixa(self):
        brutos = [
            recado(TIPO_RESPOSTA, de=NUMERO, texto="quero sim", referencia="m-1"),
            recado(TIPO_COMPROVANTE, para=NUMERO, estado=ESTADO_ENTREGUE, referencia="m-1"),
        ]
        caixa = ServidorIMAP(brutos)
        motorista = self.motorista(imap_factory=lambda *a: caixa)
        self.assertEqual(len(motorista.poll_inbound()), 2)
        self.assertEqual(
            sorted({chamada.split(":")[0] for chamada in caixa.chamadas}),
            ["fetch", "login", "logout", "search", "select"],
            "fora ler e sair, a ponte nao tem verbo na caixa",
        )
        self.assertEqual(caixa.mutacoes, [])
        self.assertEqual(caixa.itens_buscados, ["(BODY.PEEK[])", "(BODY.PEEK[])"])

    def test_o_estado_da_caixa_so_guarda_carimbo_opaco(self):
        bruto = recado(
            TIPO_RESPOSTA,
            de=NUMERO,
            texto="quero sim",
            referencia="m-1",
            message_id="<carimbo-1@gaspar.local>",
        )
        motorista = self.motorista(imap_factory=lambda *a: ServidorIMAP([bruto]))
        motorista.poll_inbound()
        self.assertEqual(motorista.estado.lidos, ["<carimbo-1@gaspar.local>"])
        gravado = Path(self.arquivo_de_estado).read_text(encoding="utf-8")
        self.assertNotIn(NUMERO, gravado, "o numero do cliente nao fica no estado da ponte")
        self.assertNotIn("celular@", gravado, "o endereco do celular nao fica no estado")
        self.assertNotIn("loja.test.invalid", gravado)
        self.assertIn("carimbo-1", gravado)

    def test_a_lista_de_lidos_e_o_rollo_dos_recibos_tem_teto(self):
        """O teto e o orcamento publicado: 400 carimbos lidos, 200 comprovantes."""
        self.assertEqual((LIMITE_LIDOS, LIMITE_RECIBOS), (400, 200))
        estado = BridgeState(self.base / "teto.json")
        for numero in range(LIMITE_LIDOS + 40):
            estado.marcar_lido(f"c-{numero}")
        self.assertEqual(len(estado.lidos), 400)
        self.assertFalse(estado.ja_lido("c-0"))
        self.assertTrue(estado.ja_lido("c-40"))
        self.assertTrue(estado.ja_lido(f"c-{LIMITE_LIDOS + 39}"))
        for numero in range(LIMITE_RECIBOS + 40):
            estado.registrar_recibo(f"m-{numero}", ESTADO_ENTREGUE)
        self.assertEqual(len(estado.recibos), 200)
        self.assertEqual(estado.recibo_de("m-0"), "")
        estado.gravar()
        self.assertTrue((self.base / "teto.json").exists())


class FilaNaoGuardaSegredoTeste(PonteDeEmail):
    """O que sobra gravado quando o servidor devolve o proprio segredo no erro.

    O grupo de cima confere o motorista sozinho. Aqui o pedido entra pela fila de
    verdade e sai pelo motor de verdade: a linha do pedido, o rastro que o painel
    percorre e a frase da barra sao exatamente o que a loja vai ler amanha.
    """

    EMOJI = chr(0x1F600)

    def setUp(self):
        super().setUp()
        self.loja = MessageStore(self.base / "messaging.db", self.vault)
        self.addCleanup(lambda: self.loja.close())
        self.registro = TransportRegistry()
        self.barra: list[str] = []

    def despachar(self, servidor, **fabrica) -> tuple:
        """Um pedido real na fila real, tratado por uma unica ronda do motor."""
        motorista = self.motorista(smtp_factory=lambda *a: servidor, **fabrica)
        self.registro.register(motorista)
        self.registro.bind("PDV", motorista.name)
        pedido_, _ = self.loja.enqueue(
            origem="PDV",
            external_id="pdv-100",
            recipient=NUMERO,
            text="Retire sua encomenda " + self.EMOJI,
            idempotency_key="k-sonda",
        )
        Dispatcher(self.loja, self.registro, max_attempts=1, on_log=self.barra.append).run_once()
        return motorista, pedido_

    def segredos(self, motorista) -> list[str]:
        em_base64 = base64.b64encode(SENHA.encode("utf-8")).decode("ascii")
        return [
            SENHA,
            em_base64,
            motorista.settings.password_sealed,
            motorista.settings.bridge_key_sealed,
        ]

    def test_a_recusa_que_ecoa_a_senha_grava_motivo_limpo_na_fila(self):
        servidor = ServidorSMTP(erro_login=RuntimeError("auth recusada: " + SENHA))
        motorista, pedido_ = self.despachar(servidor)
        atual = self.loja.get("PDV", pedido_.id)
        self.assertEqual(atual.status, "falhou", "sem tentativa sobra, o pedido fecha")
        self.assertIn("credencial", atual.motivo, "o motivo tem de dizer o que fazer")
        trilha = " | ".join(item.motivo for item in self.loja.events_since("PDV"))
        visto = atual.motivo + " | " + trilha + " | " + " | ".join(self.barra)
        for segredo in self.segredos(motorista):
            self.assertNotIn(segredo, visto)

    def test_a_duvida_no_meio_tambem_grava_motivo_limpo_na_fila(self):
        class EcoaNaEntrega(ServidorSMTP):
            def send_message(self, mail):
                raise OSError("a conexao caiu logo apos " + SENHA)

        motorista, pedido_ = self.despachar(EcoaNaEntrega())
        atual = self.loja.get("PDV", pedido_.id)
        self.assertEqual(atual.status, "incerto", "o que pode ter saido espera humano")
        trilha = " | ".join(item.motivo for item in self.loja.events_since("PDV"))
        visto = atual.motivo + " | " + trilha + " | " + " | ".join(self.barra)
        for segredo in self.segredos(motorista):
            self.assertNotIn(segredo, visto)

    def test_o_arquivo_da_fila_nao_tem_senha_numero_nem_texto(self):
        servidor = ServidorSMTP(erro_login=RuntimeError("auth recusada: " + SENHA))
        motorista, pedido_ = self.despachar(servidor)
        disco = b""
        for sufixo in ("", "-wal", "-shm"):
            caminho = Path(str(self.base / "messaging.db") + sufixo)
            if caminho.exists():
                disco += caminho.read_bytes()
        for segredo in self.segredos(motorista):
            self.assertNotIn(segredo.encode("utf-8"), disco)
        self.assertNotIn(NUMERO.encode("utf-8"), disco, "o numero do cliente fica selado")
        self.assertNotIn("Retire sua encomenda".encode("utf-8"), disco)
        self.assertIn("credencial".encode("utf-8"), disco, "o diagnostico continua no disco")

    def test_o_recado_com_emoji_volta_inteiro_da_fila(self):
        """O mesmo texto que o PDV escreve passa selo, cofre, fila e motorista."""
        servidor = ServidorSMTP()
        motorista, pedido_ = self.despachar(servidor)
        atual = self.loja.get("PDV", pedido_.id)
        self.assertEqual(atual.text, "Retire sua encomenda " + self.EMOJI)
        self.assertEqual(atual.recipient, NUMERO)
        self.assertEqual(atual.status, "enviado")
        self.assertEqual(corpo_do_mail(servidor.enviados[0])["texto"], atual.text)


class ChavePorOrigemTeste(PonteDeEmail):
    """PDV e HUB pareados com chaves distintas na mesma caixa postal da loja.

    O espelho e o aplicativo 2.0: ``EmailBridge.cifrarDe`` escolhe a chave pela origem
    lida no assunto e nao deixa um envelope de uma origem entrar na fila da outra
    (``EmailBridge.tratar``). Aqui e o mesmo do lado do computador, sem internet: as
    fabricas de sempre devolvem a caixa de mentirinha e o cofre e o real.
    """

    def setUp(self):
        super().setUp()
        self.chave_pdv = base64.b64encode(CHAVE_PDV).decode("ascii")
        self.chave_hub = base64.b64encode(CHAVE_HUB).decode("ascii")
        self.selos = {"PDV": self.vault.seal(self.chave_pdv), "HUB": self.vault.seal(self.chave_hub)}
        #: segregado de verdade: nenhuma chave unica atras das duas
        self.segradas = self.ajustes(bridge_key_sealed="", bridge_keys_sealed=dict(self.selos))

    def leitor(self, *brutos) -> EmailBridgeDriver:
        return self.motorista(self.segradas, imap_factory=lambda *a: ServidorIMAP(list(brutos)))

    # ------------------------------------------------------------------ escrever

    def test_cada_origem_sai_cifrada_pela_sua_propria_chave(self):
        servidor = ServidorSMTP()
        motorista = self.motorista(self.segradas, smtp_factory=lambda *a: servidor)
        self.assertEqual(motorista.submit(pedido(origem="PDV", id="m-pdv")).outcome, "aceito")
        self.assertEqual(motorista.submit(pedido(origem="HUB", id="m-hub")).outcome, "aceito")
        corpo_pdv = abrir_envelope(CHAVE_PDV, servidor.enviados[0].get_content())
        corpo_hub = abrir_envelope(CHAVE_HUB, servidor.enviados[1].get_content())
        self.assertEqual((corpo_pdv["origem"], corpo_hub["origem"]), ("PDV", "HUB"))
        self.assertEqual(corpo_pdv["referencia"], "m-pdv")
        self.assertEqual(corpo_hub["referencia"], "m-hub")

    def test_a_chave_de_uma_origem_nao_abre_o_envelope_da_outra(self):
        """Independencia entre filas: AES-GCM recusa, e quem so tem uma chave nao le a outra."""
        servidor = ServidorSMTP()
        motorista = self.motorista(self.segradas, smtp_factory=lambda *a: servidor)
        motorista.submit(pedido(origem="PDV", id="m-pdv"))
        selado = servidor.enviados[0].get_content()
        with self.assertRaises(Exception):
            abrir_envelope(CHAVE_HUB, selado)
        with self.assertRaises(Exception):
            abrir_envelope(CHAVE_BRUTA, selado)

    def test_assunto_e_envelope_dizem_a_mesma_origem_canonica(self):
        """O app escolhe a chave pelo assunto: escrito minusculo, os dois tem de concordar."""
        servidor = ServidorSMTP()
        motorista = self.motorista(self.segradas, smtp_factory=lambda *a: servidor)
        self.assertEqual(motorista.submit(pedido(origem="hub", id="m-hub")).outcome, "aceito")
        mail = servidor.enviados[0]
        corpo = abrir_envelope(CHAVE_HUB, mail.get_content())
        self.assertEqual(corpo["origem"], "HUB")
        self.assertEqual(origem_no_assunto(str(mail["Subject"])), corpo["origem"], "sem isto o celular descarta")

    def test_sem_segregacao_a_chave_unica_continua_servindo_as_duas_origens(self):
        """Prova de que o fallback nao e so teoria: o bloco de hoje nao muda de comportamento."""
        servidor = ServidorSMTP()
        motorista = self.motorista(smtp_factory=lambda *a: servidor)
        motorista.submit(pedido(origem="PDV", id="m-a"))
        motorista.submit(pedido(origem="HUB", id="m-b"))
        self.assertEqual(
            [abrir_envelope(CHAVE_BRUTA, mail.get_content())["origem"] for mail in servidor.enviados],
            ["PDV", "HUB"],
        )

    def test_segorar_s6_o_hub_deixa_o_pdv_na_chave_unica(self):
        """Regra espelhada do Wi-Fi: segregar uma origem nao desliga as outras."""
        settings = self.ajustes(bridge_keys_sealed={"HUB": self.selos["HUB"]})
        servidor = ServidorSMTP()
        motorista = self.motorista(settings, smtp_factory=lambda *a: servidor)
        motorista.submit(pedido(origem="HUB", id="m-h"))
        motorista.submit(pedido(origem="PDV", id="m-p"))
        self.assertEqual(abrir_envelope(CHAVE_HUB, servidor.enviados[0].get_content())["origem"], "HUB")
        self.assertEqual(abrir_envelope(CHAVE_BRUTA, servidor.enviados[1].get_content())["origem"], "PDV")

    # ------------------------------------------------------------------- ler

    def test_o_recado_de_cada_origem_abre_pela_chave_dele(self):
        do_hub = recado(
            TIPO_RESPOSTA, chave=CHAVE_HUB, origem="HUB", de=NUMERO, texto="quero sim", referencia="m-hub"
        )
        do_pdv = recado(
            TIPO_RESPOSTA, chave=CHAVE_PDV, origem="PDV", de=NUMERO, texto="retona amanha", referencia="m-pdv"
        )
        replies = self.leitor(do_hub, do_pdv).poll_inbound()
        self.assertEqual(sorted(reply.text for reply in replies), ["quero sim", "retona amanha"])
        self.assertEqual(sorted(reply.reference for reply in replies), ["m-hub", "m-pdv"])

    def test_recado_do_hub_cifrado_com_a_chave_errada_nao_entra_na_fila_do_pdv(self):
        """Assunto diz PDV, corpo esta selado com a chave do Hub: nada entra, e fica contado."""
        bruto = recado(TIPO_RESPOSTA, chave=CHAVE_HUB, origem="PDV", de=NUMERO, texto="nao e meu", referencia="m-x")
        motorista = self.leitor(bruto)
        self.assertEqual(motorista.poll_inbound(), [])
        self.assertEqual(motorista.corpos_sem_abertura, 1)
        self.assertEqual(motorista.origens_sem_pareamento, 0, "a origem tinha chave, o corpo e que nao era dela")

    def test_envelope_que_se_anuncia_de_outra_origem_fica_na_caixa(self):
        """Abriu pela chave do PDV mas se anuncia HUB dentro: e a troca de fila que o app recusa."""
        corpo = {
            "v": 1,
            "tipo": TIPO_RESPOSTA,
            "quando": 2000.0,
            "dispositivo": "celular-loja",
            "de": NUMERO,
            "texto": "trocado",
            "referencia": "m-1",
            "origem": "HUB",
        }
        bruto = montar_mail(f"{ASSUNTO_PREFIXO} PDV m-1", selar_envelope(CHAVE_PDV, corpo))
        motorista = self.leitor(bruto)
        self.assertEqual(motorista.poll_inbound(), [])
        self.assertEqual(motorista.envelopes_de_origem_trocada, 1)
        self.assertEqual(motorista.recados_da_ponte, 1)

    def test_origem_sem_chave_propria_fica_contada_e_fora_da_lista_do_painel(self):
        """A caixa tem um recado INK e o bloco so segrega PDV e HUB, sem chave atras.

        A conversa com a caixa nao falhou, entao ``ultimo_erro`` continua vazio (e a
        casa): o que o operador ve e o contador e a lista de quem tem chave.
        """
        bruto = recado(
            TIPO_RESPOSTA, chave=CHAVE_HUB, origem="INK", de=NUMERO, texto="de outro", referencia="m-ink"
        )
        motorista = self.leitor(bruto)
        self.assertEqual(motorista.poll_inbound(), [])
        self.assertEqual(motorista.recados_da_ponte, 1)
        self.assertEqual(motorista.origens_sem_pareamento, 1)
        self.assertEqual(motorista.corpos_sem_abertura, 0, "nem foi preciso tentar abrir")
        painel = motorista.describe()
        self.assertEqual(painel["origens_com_chave"], ["HUB", "PDV"], "INK nao esta entre os pareados")
        self.assertEqual(painel["origens_sem_pareamento"], 1)
        self.assertEqual(motorista.ultimo_erro, "")
        sem_vazamento = json.dumps(painel)
        for segredo in (self.chave_hub, self.selos["HUB"], SENHA):
            self.assertNotIn(segredo, sem_vazamento)

    def test_um_recado_sem_chave_nao_interrompe_os_outros(self):
        bom = recado(TIPO_RESPOSTA, chave=CHAVE_PDV, origem="PDV", de=NUMERO, texto="quero sim", referencia="m-1")
        solto = recado(TIPO_RESPOSTA, chave=CHAVE_HUB, origem="INK", de=NUMERO, texto="perdido", referencia="m-2")
        motorista = self.leitor(solto, bom)
        self.assertEqual([reply.text for reply in motorista.poll_inbound()], ["quero sim"])
        self.assertEqual(motorista.origens_sem_pareamento, 1)

    def test_assunto_antigo_sem_origem_cai_na_chave_unica(self):
        """Um recado escrito no formato de antes continua abrindo enquanto houver chave unica."""
        bruto = montar_mail(
            f"{ASSUNTO_PREFIXO} m-1",
            selar_envelope(
                CHAVE_BRUTA,
                {"v": 1, "tipo": TIPO_RESPOSTA, "quando": 2000.0, "de": NUMERO, "texto": "antigo", "referencia": "m-1"},
            ),
        )
        motorista = self.motorista(imap_factory=lambda *a: ServidorIMAP([bruto]))
        self.assertEqual([reply.text for reply in motorista.poll_inbound()], ["antigo"])

    def test_a_leitura_sem_cofre_montado_nao_toca_na_caixa(self):
        """Mesmo com chaves por origem, sem cofre a ponte avisa o cofre antes de bater na porta."""
        chamada: list[str] = []
        motorista = EmailBridgeDriver(
            self.segradas,
            vault=None,
            imap_factory=lambda *a: chamada.append("imap") or ServidorIMAP([]),
        )
        self.assertEqual(motorista.poll_inbound(), [])
        self.assertEqual(chamada, [], "sem cofre nao ha por que abrir a caixa")
        self.assertIn("cofre", motorista.ultimo_erro)

    # ------------------------------------------------------------- ajuste e painel

    def test_o_mapa_por_origem_grava_e_rele_sem_claro(self):
        gravado = self.segradas.to_dict()
        bruto = json.dumps(gravado)
        for claro in (self.chave_pdv, self.chave_hub, CHAVE):
            self.assertNotIn(claro, bruto, "no arquivo so entra selo")
        self.assertEqual(gravado["bridge_keys_sealed"], {"HUB": self.selos["HUB"], "PDV": self.selos["PDV"]})
        self.assertEqual(EmailSettings.from_dict(gravado).to_dict(), gravado)
        self.assertEqual(EmailSettings.from_dict(gravado).chave_selada_para("HUB"), self.selos["HUB"])

    def test_origem_fora_do_contrato_e_selo_vazio_ficam_de_fora(self):
        settings = self.ajustes(
            bridge_keys_sealed={
                "": self.selos["PDV"],
                "nao existe": self.selos["PDV"],
                "1pdv": self.selos["PDV"],
                "INK": "   ",
                "HUB": self.selos["HUB"],
            }
        )
        self.assertEqual(sorted(settings.bridge_keys_sealed), ["HUB"])

    def test_o_mapa_satisaz_a_exigencia_de_chave_da_ponte(self):
        self.assertNotIn("chave da ponte selada", self.segradas.faltando())
        vazio = self.ajustes(bridge_key_sealed="", bridge_keys_sealed={})
        self.assertIn("chave da ponte selada", vazio.faltando())
        self.assertIs(self.motorista(vazio).ligada, False)

    def test_a_descricao_diz_quem_tem_chave_sem_escrever_chave_alguma(self):
        painel = json.dumps(self.motorista(self.segradas).describe())
        self.assertEqual(self.motorista(self.segradas).describe()["origens_com_chave"], ["HUB", "PDV"])
        self.assertIs(self.motorista(self.segradas).describe()["chave_unica"], False)
        for segredo in (self.chave_pdv, self.chave_hub, self.selos["PDV"], self.selos["HUB"], SENHA):
            self.assertNotIn(segredo, painel)

    def test_a_chave_aberta_nao_aparece_no_motivo_que_o_servidor_ecoa(self):
        """Servidor que devolve a chave no proprio erro: a tela e o log ficam com ***."""
        ecoa = ServidorSMTP(erro_login=RuntimeError("auth recusada: " + self.chave_pdv + " " + SENHA))
        motorista = self.motorista(self.segradas, smtp_factory=lambda *a: ecoa)
        resultado = motorista.submit(pedido(origem="PDV", id="m-pdv"))
        self.assertEqual(resultado.outcome, "recusado")
        self.assertIn("***", resultado.reason)
        for segredo in (self.chave_pdv, self.chave_hub, self.selos["PDV"], self.selos["HUB"], SENHA):
            self.assertNotIn(segredo, resultado.reason)
        self.assertNotIn(segredo, json.dumps(motorista.describe()))


if __name__ == "__main__":
    unittest.main()
