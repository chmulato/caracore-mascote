# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Cara Core Informática - Christian Vladimir Uhdre Mulato

"""O formato de conversa com o aplicativo, sem abrir porta nem tocar a rede.

Sao as pecas que o motorista do Wi-Fi usa: o quadro de quatro bytes, o comando
em JSON e a resposta de descoberta. O quadro e o comando sao contrato de fio
com o aplicativo; a descoberta e o que faz o celular aparecer sozinho na rede.
"""

from __future__ import annotations

import json
import unittest

from gaspar.sms import protocol


class QuadroTeste(unittest.TestCase):
    def test_o_prefixo_diz_o_tamanho_do_corpo(self):
        self.assertEqual(b"\x00\x00\x00\x02oi", protocol.frame(b"oi"))

    def test_quadro_no_limite_passa_e_um_byte_acima_recusa(self):
        no_limite = protocol.frame(b"x" * protocol.MAX_FRAME)
        self.assertEqual(protocol.MAX_FRAME + 4, len(no_limite))
        with self.assertRaises(ValueError):
            protocol.frame(b"x" * (protocol.MAX_FRAME + 1))


class ComandoTeste(unittest.TestCase):
    def test_o_envelope_fechado_nao_leva_numero_nem_texto(self):
        corpo = json.loads(
            protocol.build_command(envelope="sobre", number="11999999999", message="oi")
        )
        self.assertEqual("send_sms", corpo["action"])
        self.assertEqual("sobre", corpo["envelope"])
        self.assertNotIn("number", corpo)
        self.assertNotIn("message", corpo)

    def test_o_modo_antigo_leva_numero_e_texto(self):
        corpo = json.loads(protocol.build_command(number="11999999999", message="bom dia"))
        self.assertEqual("11999999999", corpo["number"])
        self.assertEqual("bom dia", corpo["message"])
        self.assertNotIn("envelope", corpo)

    def test_sem_envelope_e_sem_numero_so_vai_a_acao(self):
        self.assertEqual({"action": "send_sms"}, json.loads(protocol.build_command()))

    def test_cada_campo_opcional_so_entra_quando_tem_valor(self):
        corpo = json.loads(
            protocol.build_command(
                envelope="sobre",
                msg_id="m-1",
                timestamp=10.9,
                base_url="http://127.0.0.1:8766",
                sequence=3,
            )
        )
        self.assertEqual("m-1", corpo["id"])
        self.assertEqual(10, corpo["ts"])
        self.assertEqual("http://127.0.0.1:8766", corpo["base"])
        self.assertEqual(3, corpo["seq"])
        vazio = json.loads(protocol.build_command(envelope="sobre", sequence=0))
        self.assertNotIn("seq", vazio)
        self.assertNotIn("ts", vazio)
        self.assertNotIn("base", vazio)


class DescobertaTeste(unittest.TestCase):
    def test_le_endereco_e_porta_do_aplicativo(self):
        self.assertEqual(
            ("192.168.0.9", 49998),
            protocol.parse_discovery(b"CARACORE-APK|192.168.0.9|49998"),
        )

    def test_prefixo_estranho_ou_incompleto_nao_vale(self):
        for dado in (
            b"",
            b"OUTRA-COISA|192.168.0.9|49998",
            b"CARACORE-APK",
            b"CARACORE-APK|192.168.0.9",
        ):
            self.assertIsNone(protocol.parse_discovery(dado), dado)

    def test_endereco_vazio_ou_porta_fora_da_faixa_nao_vale(self):
        for dado in (
            b"CARACORE-APK||49998",
            b"CARACORE-APK|192.168.0.9|0",
            b"CARACORE-APK|192.168.0.9|65536",
            b"CARACORE-APK|192.168.0.9|abc",
        ):
            self.assertIsNone(protocol.parse_discovery(dado), dado)

    def test_espaco_em_volta_do_texto_e_tolerado(self):
        self.assertEqual(
            ("10.0.0.2", 49998),
            protocol.parse_discovery(b"  CARACORE-APK| 10.0.0.2 | 49998 \n"),
        )


class ConstantesDoFioTeste(unittest.TestCase):
    def test_as_portas_sao_as_que_o_aplicativo_procura(self):
        self.assertEqual(49998, protocol.COMMAND_PORT)
        self.assertEqual(49999, protocol.DISCOVERY_PORT)


class IdentificadorTeste(unittest.TestCase):
    def test_o_identificador_novo_e_hexadecimal_e_nao_se_repete(self):
        primeiro = protocol.new_message_id()
        self.assertEqual(16, len(primeiro))
        int(primeiro, 16)
        self.assertNotEqual(primeiro, protocol.new_message_id())


if __name__ == "__main__":
    unittest.main()
