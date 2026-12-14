# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Cara Core Informática - Christian Vladimir Uhdre Mulato

"""A autodescoberta de e-mail: preset sem rede, autoconfig, DNS e o silencio do fracasso."""

import unittest
from unittest import mock
from urllib.error import URLError

from gaspar import email_auto

AUTOCONFIG_GMAIL = (
    b'<?xml version="1.0"?><clientConfig version="1.1">'
    b'<emailProvider id="acme.example"><displayName>Acme Mail</displayName>'
    b'<incomingServer type="imap"><hostname>imap.acme.example</hostname>'
    b'<port>993</port><socketType>SSL</socketType></incomingServer>'
    b'<outgoingServer type="smtp"><hostname>smtp.acme.example</hostname>'
    b'<port>465</port><socketType>SSL</socketType></outgoingServer>'
    b"</emailProvider></clientConfig>"
)


class DominioTests(unittest.TestCase):
    def test_endereco_torto_devolve_vazio(self):
        self.assertEqual("uol.com.br", email_auto.dominio_do_email("Loja@UOL.com.br "))
        self.assertEqual("", email_auto.dominio_do_email("sem-arroba"))
        self.assertEqual("", email_auto.dominio_do_email("a@b@c.com"))
        self.assertEqual("", email_auto.dominio_do_email(None))

    def test_subdominio_e_mapeado_e_o_desconhecido_devolve_vazio(self):
        self.assertEqual("Gmail (Google)", email_auto.provedor_por_dominio("gmail.com"))
        self.assertEqual("UOL Host", email_auto.provedor_por_dominio("mail.uol.com.br"))
        self.assertEqual("", email_auto.provedor_por_dominio("exemplo-dificil.test"))


class PresetTests(unittest.TestCase):
    def test_dominio_conhecido_nao_toca_a_rede(self):
        with mock.patch.object(email_auto, "urlopen", side_effect=AssertionError("rede")):
            resultado = email_auto.descobrir("loja@gmail.com")
        self.assertEqual("preset", resultado["origem"])
        self.assertEqual("Gmail (Google)", resultado["provedor"])
        self.assertEqual("smtp.gmail.com", resultado["campos"]["smtp_host"])
        self.assertEqual("465", resultado["campos"]["smtp_port"])

    def test_a_casa_vem_na_tabela(self):
        self.assertEqual("smtps.uhserver.com", email_auto.PRESETS["UOL Host"]["smtp_host"])
        self.assertEqual("993", email_auto.PRESETS["UOL Host"]["imap_port"])


class AutoconfigTests(unittest.TestCase):
    def test_xml_do_provedor_vira_os_campos_da_tela(self):
        achado = email_auto.parse_autoconfig(AUTOCONFIG_GMAIL)
        self.assertEqual("smtp.acme.example", achado["smtp_host"])
        self.assertEqual("465", achado["smtp_port"])
        self.assertEqual("ssl", achado["smtp_security"])
        self.assertEqual("imap.acme.example", achado["imap_host"])
        self.assertEqual("993", achado["imap_port"])
        self.assertEqual("Acme Mail", achado["provedor"])

    def test_xml_torto_devolve_vazio(self):
        self.assertEqual({}, email_auto.parse_autoconfig(b"<nao-fechado>"))
        self.assertEqual({}, email_auto.parse_autoconfig(b"<outra-coisa/>"))
        self.assertEqual(
            {},
            email_auto.parse_autoconfig(
                b'<clientConfig><emailProvider><incomingServer type="imap">'
                b"<hostname>imap.x</hostname></incomingServer></emailProvider></clientConfig>"
            ),
        )

    def test_autoconfig_em_rede_vira_origem_autoconfig(self):
        class Resposta:
            def __init__(self, corpo):
                self.corpo = corpo

            def read(self, _n):
                return self.corpo

            def __enter__(self):
                return self

            def __exit__(self, *_a):
                return False

        chamada = {"vezes": 0}

        def urlopen_fake(pedido, timeout=None):
            chamada["vezes"] += 1
            if chamada["vezes"] == 1:
                raise URLError("sem autoconfig")
            return Resposta(AUTOCONFIG_GMAIL)

        with mock.patch.object(email_auto, "urlopen", side_effect=urlopen_fake):
            resultado = email_auto.descobrir("loja@acme.example")
        self.assertEqual("autoconfig", resultado["origem"])
        self.assertEqual("Acme Mail", resultado["provedor"])
        self.assertEqual("imap.acme.example", resultado["campos"]["imap_host"])


class FracassoSilenciosoTests(unittest.TestCase):
    def test_tudo_falhando_a_descoberta_devolve_nenhuma(self):
        with mock.patch.object(email_auto, "urlopen", side_effect=OSError("fora do ar")), \
                mock.patch.object(email_auto, "_resolver_dns", return_value=None):
            resultado = email_auto.descobrir("loja@exemplo-dificil.test")
        self.assertEqual("nenhuma", resultado["origem"])
        self.assertEqual({}, resultado["campos"])

    def test_sem_dnspython_srv_e_mx_desistem_em_silencio(self):
        with mock.patch.object(email_auto, "_resolver_dns", return_value=None):
            self.assertEqual({}, email_auto.descobrir_srv("exemplo.test"))
            self.assertEqual({}, email_auto.descobrir_mx("exemplo.test"))

    def test_a_descoberta_nunca_carrega_senha(self):
        with mock.patch.object(email_auto, "urlopen", side_effect=OSError("fora do ar")), \
                mock.patch.object(email_auto, "_resolver_dns", return_value=None):
            resultado = email_auto.descobrir("loja@gmail.com")
        texto = repr(resultado)
        self.assertNotIn("senha", texto.lower())
        self.assertNotIn("password", texto.lower())

    def test_mx_de_provedor_conhecido_vira_preset(self):
        class Registro:
            def __init__(self, exchange, preference=10):
                self.exchange = exchange
                self.preference = preference

        class Resolver:
            def resolve(self, nome, tipo, lifetime=None):
                return [Registro("mx.uhserver.com.")]

        with mock.patch.object(email_auto, "_resolver_dns", return_value=Resolver()):
            achado = email_auto.descobrir_mx("caracore.com.br")
        self.assertEqual("UOL Host", achado["provedor"])
        self.assertEqual("smtps.uhserver.com", achado["smtp_host"])


if __name__ == "__main__":
    unittest.main()
