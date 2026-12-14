# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Cara Core Informatica - Christian Vladimir Uhdre Mulato

"""Testes do canal Wi-Fi: o computador do balcao falando com o celular pareado.

Nenhum deles toca na rede da loja: o soquete e a descoberta entram por fabrica e
o teste decifra o mesmo quadro que o aplicativo Android recebe. O que se prova
aqui e o contrato do canal: o pedido sai fechado, a sequencia cresce, a recusa do
celular vira ``recusado`` e a conversa que morre no meio vira ``incerto``.
"""

from __future__ import annotations

import base64
import json
import socket
import struct
import unittest

from gaspar.messaging.model import Message
from gaspar.messaging.transports.android_lan import (
    ACAO_ENVIO,
    AndroidLanTransportDriver,
    LanSettings,
)
from gaspar.sms import crypto, e2e, protocol

NUMERO = "11988887777"
TEXTO = "Retire sua encomenda"
#: segredo do pareamento: 32 bytes contados, nao escritos
CHAVE_BRUTA = bytes(range(32))
CHAVE = base64.b64encode(CHAVE_BRUTA).decode("ascii")
HOST = "192.168.0.40"
PORTA = 49998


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


def ack_quadro(dados: dict, chave: bytes = CHAVE_BRUTA) -> bytes:
    """O quadro de resposta como o aplicativo escreve: tamanho + AES-GCM."""
    return protocol.frame(crypto.encrypt(chave, json.dumps(dados).encode("utf-8")))


def decifrar(soquete, chave: bytes = CHAVE_BRUTA) -> dict:
    bruto = bytes(soquete.enviado)
    tamanho = struct.unpack(">I", bruto[:4])[0]
    return json.loads(crypto.decrypt(chave, bruto[4:]).decode("utf-8"))


class Soquete:
    """Soquete de mentirinha: anota o que saiu e devolve a resposta ensaiada."""

    def __init__(self, ack: bytes | None = None, erro_envio: Exception | None = None):
        self.ack = ack
        self.erro_envio = erro_envio
        self.enviado = bytearray()
        self.timeouts: list[float] = []
        self.fechado = False
        self.shutdown_feito = False

    def sendall(self, dados):
        if self.erro_envio is not None:
            raise self.erro_envio
        self.enviado.extend(dados)

    def shutdown(self, how):
        self.shutdown_feito = True

    def settimeout(self, valor):
        self.timeouts.append(valor)

    def recv(self, tamanho):
        if not self.ack:
            raise socket.timeout("sem resposta")
        parte, self.ack = self.ack[:tamanho], self.ack[tamanho:]
        return parte

    def close(self):
        self.fechado = True


class BaseLan(unittest.TestCase):
    def ajustes(self, **campo) -> LanSettings:
        dados = {
            "ligada": True,
            "host": HOST,
            "porta": PORTA,
            "descobrir": False,
            "segredo": CHAVE,
            "exigir_e2e": False,
            "timeout": 0.5,
            "espera_ack": 0.2,
        }
        dados.update(campo)
        return LanSettings(**dados)

    def motorista(
        self,
        ajustes: LanSettings | None = None,
        *,
        ack: dict | bytes | None = None,
        erro_conexao: Exception | None = None,
        erro_envio: Exception | None = None,
        falhas_de_conexao: int = 0,
        descoberta=None,
        sequencia=None,
    ) -> AndroidLanTransportDriver:
        self.soquetes: list[Soquete] = []
        self.conexoes: list[tuple[str, int]] = []
        self.descobertas = 0
        if isinstance(ack, dict):
            ack = ack_quadro(ack)
        if descoberta is not None:
            original = descoberta

            def contar_descoberta():
                self.descobertas += 1
                return original()

            descoberta = contar_descoberta

        def fabrica(endereco, timeout=None):
            self.conexoes.append(endereco)
            if erro_conexao is not None and (
                falhas_de_conexao == 0 or len(self.conexoes) <= falhas_de_conexao
            ):
                raise erro_conexao
            soquete = Soquete(ack, erro_envio)
            self.soquetes.append(soquete)
            return soquete

        return AndroidLanTransportDriver(
            ajustes if ajustes is not None else self.ajustes(),
            soquete_factory=fabrica,
            descoberta=descoberta,
            sequencia=sequencia,
        )


class AjustesTeste(unittest.TestCase):
    def test_o_padrao_nasce_desligado_e_e2e_ligado(self):
        ajustes = LanSettings()
        self.assertFalse(ajustes.ligada)
        self.assertTrue(ajustes.descobrir)
        self.assertTrue(ajustes.exigir_e2e)
        self.assertEqual(ajustes.porta, PORTA)
        self.assertEqual(ajustes.timeout, 5.0)

    def test_valores_fora_do_mundo_caem_no_padrao(self):
        self.assertEqual(LanSettings(porta="0").porta, PORTA)
        self.assertEqual(LanSettings(porta="99999999").porta, PORTA)
        self.assertEqual(LanSettings(timeout="inventado").timeout, 5.0)
        self.assertEqual(LanSettings(timeout="999").timeout, 120.0)
        self.assertEqual(LanSettings(espera_ack="inventado").espera_ack, 0.8)
        self.assertEqual(LanSettings(timeout_descoberta="inventado").timeout_descoberta, 1.6)

    def test_a_tela_mostra_presenca_e_nunca_o_segredo(self):
        _, publica = e2e.generate_keypair()
        posse = base64.b64encode(publica).decode("ascii")
        ajustes = LanSettings(ligada=True, segredo=CHAVE, chave_celular=posse)
        dados = ajustes.to_dict()
        self.assertTrue(dados["pareado"])
        self.assertEqual(dados["celular"], e2e.fingerprint_b64(posse))
        self.assertNotIn(CHAVE, json.dumps(dados))
        self.assertNotIn("segredo", dados)

    def test_leitura_tolera_campo_de_outra_versao(self):
        ajustes = LanSettings.from_dict(
            {"ligada": "sim", "segredo": CHAVE, "segredos_por_origem": {"PDV": "x"}, "base_url": "http://y"}
        )
        self.assertTrue(ajustes.ligada)
        self.assertEqual(ajustes.segredo, CHAVE)
        self.assertFalse(hasattr(ajustes, "segredos_por_origem"))
        self.assertFalse(hasattr(ajustes, "base_url"))
        self.assertFalse(LanSettings.from_dict("lixo").ligada)


class SaudeTeste(BaseLan):
    def test_desligada_diz_o_motivo_e_nao_conecta(self):
        motorista = self.motorista(self.ajustes(ligada=False))
        self.assertFalse(motorista.health().available)
        self.assertIn("desligado", motorista.health().reason)
        self.assertEqual(motorista.submit(pedido()).outcome, "indisponivel")
        self.assertEqual(self.conexoes, [])

    def test_sem_pareamento_nao_ha_o_que_enviar(self):
        motorista = self.motorista(self.ajustes(segredo=""))
        self.assertIn("sem segredo de pareamento", motorista.health().reason)
        self.assertEqual(motorista.submit(pedido()).outcome, "indisponivel")

    def test_sem_endereco_ninguem_e_procurado(self):
        motorista = self.motorista(self.ajustes(host="", descobrir=False))
        self.assertIn("nenhum endereco", motorista.health().reason)

    def test_sem_chave_do_celular_o_e2e_recusa_a_ponte(self):
        motorista = self.motorista(self.ajustes(chave_celular="", exigir_e2e=True))
        self.assertIn("sem chave de criptografia", motorista.health().reason)

    def test_completa_esta_pronta_sem_abrir_conexao(self):
        motorista = self.motorista()
        saude = motorista.health()
        self.assertTrue(saude.available)
        self.assertEqual(saude.detail, "android-lan")
        self.assertEqual(self.conexoes, [], "health nao pode tocar na rede")

    def test_a_sonda_entra_e_sai_sem_mandar_quadro(self):
        motorista = self.motorista()
        checagem = motorista.testar_acesso()
        self.assertTrue(checagem.available)
        self.assertEqual(checagem.detail, f"{HOST}:{PORTA}")
        self.assertEqual(self.conexoes, [(HOST, PORTA)])
        self.assertEqual(self.soquetes[0].enviado, b"")
        self.assertTrue(self.soquetes[0].fechado)

    def test_a_sonda_diz_quando_o_celular_nao_atende(self):
        motorista = self.motorista(erro_conexao=OSError("sem rota"), falhas_de_conexao=1)
        checagem = motorista.testar_acesso()
        self.assertFalse(checagem.available)
        self.assertIn(f"nao atendeu em {HOST}:{PORTA}", checagem.reason)
        self.assertIn("sem rota", checagem.reason)

    def test_a_sonda_sem_endereco_avisa_que_o_celular_nao_apareceu(self):
        motorista = self.motorista(
            self.ajustes(host="", descobrir=True), descoberta=lambda: []
        )
        checagem = motorista.testar_acesso()
        self.assertFalse(checagem.available)
        self.assertIn("nao apareceu na rede", checagem.reason)


class EnvioTeste(BaseLan):
    def test_cliente_invalido_e_recusado_antes_de_conectar(self):
        motorista = self.motorista()
        self.assertEqual(motorista.submit(pedido(cliente="")).outcome, "recusado")
        self.assertEqual(motorista.submit(pedido(cliente="balcao da loja")).outcome, "recusado")
        self.assertEqual(self.conexoes, [])

    def test_segredo_que_nao_e_base64_e_indisponivel(self):
        motorista = self.motorista(self.ajustes(segredo="nao-e-base64!!!"))
        resultado = motorista.submit(pedido())
        self.assertEqual(resultado.outcome, "indisponivel")
        self.assertIn("invalido", resultado.reason)
        self.assertEqual(self.conexoes, [])

    def test_pedido_aceito_leva_o_cliente_e_o_quadro_certo(self):
        motorista = self.motorista(ack={"ok": True, "id": "m-1"})
        resultado = motorista.submit(pedido())
        self.assertEqual(resultado.outcome, "aceito")
        self.assertEqual(resultado.reference, "m-1")
        self.assertEqual(self.conexoes, [(HOST, PORTA)])
        self.assertTrue(self.soquetes[0].shutdown_feito)
        self.assertTrue(self.soquetes[0].fechado)
        comando = decifrar(self.soquetes[0])
        self.assertEqual(comando["action"], ACAO_ENVIO)
        self.assertEqual(comando["origem"], "PDV")
        self.assertEqual(comando["id"], "m-1")
        self.assertEqual(comando["seq"], 1)
        self.assertEqual(comando["ts"], 1000)
        self.assertEqual(comando["number"], NUMERO)
        self.assertEqual(comando["message"], TEXTO)
        self.assertNotIn("envelope", comando)

    def test_a_sequencia_cresce_a_cada_pedido(self):
        motorista = self.motorista(ack={"ok": True})
        motorista.submit(pedido())
        motorista.submit(pedido(id="m-2"))
        self.assertEqual(decifrar(self.soquetes[0])["seq"], 1)
        self.assertEqual(decifrar(self.soquetes[1])["seq"], 2)

    def test_a_sequencia_do_pareamento_manda_quando_existe(self):
        motorista = self.motorista(ack={"ok": True}, sequencia=lambda: 41)
        motorista.submit(pedido())
        self.assertEqual(decifrar(self.soquetes[0])["seq"], 41)

    def test_sequencia_externa_torta_cai_no_contador_local(self):
        motorista = self.motorista(ack={"ok": True}, sequencia=lambda: "x")
        motorista.submit(pedido())
        self.assertEqual(decifrar(self.soquetes[0])["seq"], 1)

    def test_o_celular_dizendo_repetido_ainda_e_aceito(self):
        motorista = self.motorista(ack={"ok": True, "status": "repetido", "id": "m-1"})
        resultado = motorista.submit(pedido())
        self.assertEqual(resultado.outcome, "aceito")
        self.assertEqual(resultado.reference, "m-1")
        self.assertIn("ja tinha recebido", resultado.reason)

    def test_sequencia_atrasada_e_recusa_e_nao_reenvio(self):
        motorista = self.motorista(ack={"ok": False, "error": "pedido repetido no aparelho"})
        resultado = motorista.submit(pedido())
        self.assertEqual(resultado.outcome, "recusado")
        self.assertIn("sequencia", resultado.reason)
        self.assertEqual(len(self.soquetes), 1, "recusa nao pode tentar de novo")

    def test_outra_recusa_do_celular_chega_com_o_texto_dele(self):
        motorista = self.motorista(ack={"ok": False, "error": "sem espaco para SMS"})
        resultado = motorista.submit(pedido())
        self.assertEqual(resultado.outcome, "recusado")
        self.assertIn("sem espaco", resultado.reason)

    def test_recusa_sem_texto_ganha_frase_propria(self):
        motorista = self.motorista(ack={"ok": False})
        resultado = motorista.submit(pedido())
        self.assertEqual(resultado.outcome, "recusado")
        self.assertIn("recusou o pedido", resultado.reason)

    def test_aceite_sem_id_fica_sem_referencia(self):
        motorista = self.motorista(ack={"ok": True})
        resultado = motorista.submit(pedido())
        self.assertEqual(resultado.outcome, "aceito")
        self.assertEqual(resultado.reference, "")

    def test_silencio_do_celular_e_incerto_e_nao_reenvia(self):
        motorista = self.motorista(ack=None)
        resultado = motorista.submit(pedido())
        self.assertEqual(resultado.outcome, "incerto")
        self.assertIn("nao respondeu", resultado.reason)
        self.assertEqual(len(self.soquetes), 1)

    def test_resposta_que_nao_abre_e_incerto(self):
        lixo = protocol.frame(b"\x00" * 20)
        motorista = self.motorista(ack=lixo)
        self.assertEqual(motorista.submit(pedido()).outcome, "incerto")

    def test_rede_que_cai_no_meio_do_envio_e_incerto(self):
        motorista = self.motorista(erro_envio=BrokenPipeError("rede caiu"))
        resultado = motorista.submit(pedido())
        self.assertEqual(resultado.outcome, "incerto")
        self.assertIn("rede caiu", resultado.reason)

    def test_celular_fora_do_ar_e_recusa_dizendo_o_endereco(self):
        motorista = self.motorista(erro_conexao=OSError("sem rota"))
        resultado = motorista.submit(pedido())
        self.assertEqual(resultado.outcome, "recusado")
        self.assertTrue(resultado.reason.startswith(f"celular sem resposta em {HOST}:{PORTA}"))

    def test_se_o_primeiro_endereco_falha_o_segundo_e_tentado(self):
        motorista = self.motorista(
            self.ajustes(host="", descobrir=True),
            ack={"ok": True},
            erro_conexao=OSError("sem rota"),
            falhas_de_conexao=1,
            descoberta=lambda: [("192.168.0.41", PORTA), ("192.168.0.42", PORTA)],
        )
        resultado = motorista.submit(pedido())
        self.assertEqual(resultado.outcome, "aceito")
        self.assertEqual(
            self.conexoes, [("192.168.0.41", PORTA), ("192.168.0.42", PORTA)]
        )

    def test_sem_celular_na_rede_o_pedido_e_recusado_sem_tentar(self):
        motorista = self.motorista(
            self.ajustes(host="", descobrir=True), descoberta=lambda: []
        )
        resultado = motorista.submit(pedido())
        self.assertEqual(resultado.outcome, "recusado")
        self.assertIn("nao encontrado na rede", resultado.reason)
        self.assertEqual(self.conexoes, [])

    def test_descoberta_so_usa_ate_tres_enderecos(self):
        motorista = self.motorista(
            self.ajustes(host="", descobrir=True),
            erro_conexao=OSError("sem rota"),
            descoberta=lambda: [
                ("192.168.0.41", PORTA),
                ("192.168.0.42", PORTA),
                ("192.168.0.43", PORTA),
                ("192.168.0.44", PORTA),
                ("192.168.0.45", PORTA),
            ],
        )
        self.assertEqual(motorista.submit(pedido()).outcome, "recusado")
        self.assertEqual(len(self.conexoes), 3)
        self.assertEqual(self.conexoes[0], ("192.168.0.41", PORTA))

    def test_endereco_torto_da_descoberta_nao_derruba_o_envio(self):
        motorista = self.motorista(
            self.ajustes(host="", descobrir=True),
            ack={"ok": True},
            descoberta=lambda: [("", PORTA), (HOST, "abc"), ("192.168.0.42", PORTA)],
        )
        self.assertEqual(motorista.submit(pedido()).outcome, "aceito")
        self.assertEqual(self.conexoes, [("192.168.0.42", PORTA)])

    def test_endereco_fixo_nao_dispara_descoberta(self):
        motorista = self.motorista(ack={"ok": True}, descoberta=lambda: [(HOST, PORTA)])
        motorista.submit(pedido())
        self.assertEqual(self.descobertas, 0)

    def test_texto_com_sobrogate_e_recusado_antes_de_conectar(self):
        motorista = self.motorista()
        resultado = motorista.submit(pedido(text="metade \ud83d"))
        self.assertEqual(resultado.outcome, "recusado")
        self.assertIn("caracteres", resultado.reason)
        self.assertEqual(self.conexoes, [])

    def test_describe_mostra_o_estado_sem_vazar_segredo(self):
        descricao = self.motorista().describe()
        self.assertEqual(descricao["nome"], "android_lan")
        self.assertTrue(descricao["ligada"])
        self.assertTrue(descricao["pareado"])
        self.assertNotIn(CHAVE, json.dumps(descricao))


class EnvelopeTeste(BaseLan):
    def setUp(self):
        self.privada, publica = e2e.generate_keypair()
        self.posse = base64.b64encode(publica).decode("ascii")

    def motorista_e2e(self, **campo) -> AndroidLanTransportDriver:
        dados = {"chave_celular": self.posse, "exigir_e2e": True}
        dados.update(campo)
        return self.motorista(self.ajustes(**dados), ack={"ok": True, "id": "m-1"})

    def test_numero_e_texto_viajam_so_dentro_do_envelope(self):
        motorista = self.motorista_e2e()
        self.assertEqual(motorista.submit(pedido()).outcome, "aceito")
        comando = decifrar(self.soquetes[0])
        self.assertIn("envelope", comando)
        self.assertNotIn("number", comando)
        self.assertNotIn("message", comando)
        bruto = bytes(self.soquetes[0].enviado)
        self.assertNotIn(NUMERO.encode(), bruto)
        self.assertNotIn(TEXTO.encode(), bruto)

    def test_o_celular_abre_o_envelope_com_a_chave_privada(self):
        self.motorista_e2e().submit(pedido())
        comando = decifrar(self.soquetes[0])
        aberto = json.loads(
            e2e.open_sealed(self.privada, comando["envelope"], b"m-1").decode("utf-8")
        )
        self.assertEqual(aberto["number"], NUMERO)
        self.assertEqual(aberto["message"], TEXTO)
        self.assertEqual(aberto["origem"], "PDV")
        self.assertEqual(aberto["id_externo"], "pdv-100")

    def test_envelope_de_outro_pedido_nao_abre_com_o_id_errado(self):
        self.motorista_e2e().submit(pedido())
        comando = decifrar(self.soquetes[0])
        with self.assertRaises(e2e.E2EError):
            e2e.open_sealed(self.privada, comando["envelope"], b"m-2")

    def test_sem_chave_do_celular_o_pedido_e_recusado(self):
        motorista = self.motorista(self.ajustes(chave_celular="", exigir_e2e=True))
        resultado = motorista.submit(pedido())
        self.assertEqual(resultado.outcome, "recusado")
        self.assertIn("sem chave de criptografia", resultado.reason)
        self.assertEqual(self.conexoes, [])

    def test_chave_do_celular_invalida_e_recusa_clara(self):
        motorista = self.motorista(
            self.ajustes(chave_celular="AAAA", exigir_e2e=True), ack={"ok": True}
        )
        resultado = motorista.submit(pedido())
        self.assertEqual(resultado.outcome, "recusado")
        self.assertIn("chave publica", resultado.reason)
        self.assertEqual(self.conexoes, [])

    def test_texto_com_sobrogate_morre_antes_de_fechar_o_envelope(self):
        motorista = self.motorista_e2e()
        resultado = motorista.submit(pedido(text="metade \ud83d"))
        self.assertEqual(resultado.outcome, "recusado")
        self.assertIn("caracteres", resultado.reason)
        self.assertEqual(self.conexoes, [])


if __name__ == "__main__":
    unittest.main()
