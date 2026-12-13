# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Cara Core Informatica - Christian Vladimir Uhdre Mulato

"""O contrato local visto por quem pede: qualquer aplicacao atras do mesmo token.

Estes casos nao medem o motorista nem a fila por dentro. Medem as promessas que
um produto precisa ter antes de ligar para o Gaspar:

1. pedir nunca espera o meio fisico responder;
2. o pedido recusado volta para a fila e se esgota sozinho, sem o produto mexer;
3. um celular lento de um lado nao faz o pedido do outro lado desaparecer;
4. a identidade de quem pediu vem da credencial, nunca do corpo do pedido;
5. nenhuma dependencia de nuvem entra pelo pacote da mensageria.

Nada aqui abre rede para fora de 127.0.0.1 e nenhum endereco de verdade aparece.
"""

from __future__ import annotations

import json
import re
import tempfile
import threading
import time
import unittest
from http.client import HTTPConnection
from pathlib import Path

from gaspar.messaging.config import DEFAULT_HOST, MessagingConfig, is_loopback_host
from gaspar.messaging.model import STATUS_ENVIADO, STATUS_FALHOU, STATUS_FILA
from gaspar.messaging.service import MessagingService
from gaspar.messaging.transports.loopback import LoopbackTransportDriver

NUMERO = "11988887777"
OUTRO_NUMERO = "21977776666"
CONTEUDO = "TEXTO-UNICO-DA-MENSAGEM-DE-TESTE"
PACOTE = Path(__file__).resolve().parent.parent / "gaspar" / "messaging"


class MeioLento(LoopbackTransportDriver):
    """Um celular que demora a responder, como o aparelho longe do roteador."""

    name = "meio-lento"

    def __init__(self, delay=1.5, device_id="meio-lento"):
        super().__init__(device_id=device_id)
        self.delay = delay
        self.entrando = threading.Event()
        self.saiu = threading.Event()
        self.chamadas = 0

    def submit(self, message):
        self.chamadas += 1
        self.entrando.set()
        time.sleep(self.delay)
        resultado = super().submit(message)
        self.saiu.set()
        return resultado


class MeioRapido(LoopbackTransportDriver):
    """O outro produto, com um meio que atende na hora."""

    name = "meio-rapido"


class BaseIntegracao(unittest.TestCase):
    """Barra ligada, pasta temporaria, credenciais dos dois produtos emitidas."""

    round_thread = False

    def setUp(self):
        casa = tempfile.TemporaryDirectory()
        self.addCleanup(casa.cleanup)
        self.base = Path(casa.name)
        config = MessagingConfig(
            enabled=True,
            port=0,
            poll_interval_seconds=0.2,
            max_attempts=2,
        )
        self.service = MessagingService(config, home=self.base)
        self.addCleanup(self.service.close)
        self.pdv = self.service.issue_credential("PDV")
        self.hub = self.service.issue_credential("HUB")
        self.service.start(start_round=self.round_thread)

    # ------------------------------------------------------------------ ajuda

    def pedir(self, credencial, numero=NUMERO, externo="venda-1", path="/v2/mensagem"):
        """POST como o produto integrado. Devolve (codigo, corpo, segundos-da-chamada)."""
        body = json.dumps(
            {"id_externo": externo, "destino": numero, "mensagem": CONTEUDO}
        ).encode("utf-8")
        headers = {
            "Content-Type": "application/json",
            "X-Api-Token": credencial.token,
        }
        inicio = time.monotonic()
        connection = HTTPConnection("127.0.0.1", self.service.port, timeout=10)
        try:
            connection.request("POST", path, body=body, headers=headers)
            response = connection.getresponse()
            codigo = response.status
            texto = response.read().decode("utf-8")
        finally:
            connection.close()
        return codigo, json.loads(texto), time.monotonic() - inicio

    def estado(self, credencial, externo):
        codigo, dados = self._get(credencial, "/v2/status?id_externo=" + externo)
        return None if codigo != 200 else dados["pedido"]

    def _get(self, credencial, path):
        connection = HTTPConnection("127.0.0.1", self.service.port, timeout=10)
        try:
            connection.request("GET", path, headers={"X-Api-Token": credencial.token})
            response = connection.getresponse()
            texto = response.read().decode("utf-8")
            codigo = response.status
        finally:
            connection.close()
        return codigo, json.loads(texto)

    def esperar(self, predicate, limite):
        """Espera ate o predicate ser verdadeiro. Devolve os segundos, ou None no prazo."""
        inicio = time.monotonic()
        while time.monotonic() - inicio < limite:
            if predicate():
                return time.monotonic() - inicio
            time.sleep(0.05)
        return None

    def esperar_enviado(self, credencial, externo, limite=25.0):
        return self.esperar(
            lambda: (self.estado(credencial, externo) or {}).get("status") == STATUS_ENVIADO,
            limite,
        )


class PortaUnicaTeste(BaseIntegracao):
    """Uma porta, um token e o cliente preso a credencial, nunca ao corpo."""

    def test_as_duas_grafias_do_caminho_guardam_o_mesmo_pedido(self):
        codigo, corpo, _ = self.pedir(self.pdv, externo="venda-a")
        self.assertEqual(codigo, 202)
        self.assertTrue(corpo["ok"])
        self.assertTrue(corpo["criado"])
        self.assertEqual(corpo["pedido"]["cliente"], "PDV")
        self.assertEqual(corpo["pedido"]["status"], STATUS_FILA)

        codigo, corpo, _ = self.pedir(self.pdv, externo="venda-b", path="/v2/messages")
        self.assertEqual(codigo, 202)
        self.assertEqual(corpo["pedido"]["cliente"], "PDV")

    def test_sem_token_nao_entra(self):
        connection = HTTPConnection("127.0.0.1", self.service.port, timeout=10)
        body = json.dumps({"destino": NUMERO, "mensagem": CONTEUDO}).encode("utf-8")
        try:
            connection.request(
                "POST", "/v2/mensagem", body=body, headers={"Content-Type": "application/json"}
            )
            resposta = connection.getresponse()
            resposta.read()
            self.assertEqual(resposta.status, 401)
        finally:
            connection.close()

    def test_o_corpo_nao_escolhe_quem_assina(self):
        body = json.dumps(
            {
                "id_externo": "venda-t",
                "destino": NUMERO,
                "mensagem": CONTEUDO,
                "cliente": "HUB",
            }
        ).encode("utf-8")
        connection = HTTPConnection("127.0.0.1", self.service.port, timeout=10)
        try:
            connection.request(
                "POST",
                "/v2/mensagem",
                body=body,
                headers={"Content-Type": "application/json", "X-Api-Token": self.pdv.token},
            )
            resposta = connection.getresponse()
            dados = json.loads(resposta.read().decode("utf-8"))
        finally:
            connection.close()
        self.assertEqual(dados["pedido"]["cliente"], "PDV")

    def test_o_pedido_de_um_cliente_e_invisivel_para_o_outro(self):
        self.pedir(self.pdv, externo="venda-z")
        codigo, _ = self._get(self.hub, "/v2/status?id_externo=venda-z")
        self.assertEqual(codigo, 404)

    def test_a_resposta_publica_nao_leva_numero_nem_texto(self):
        _, corpo, _ = self.pedir(self.pdv, externo="venda-p")
        texto = json.dumps(corpo)
        self.assertNotIn(CONTEUDO, texto)
        self.assertNotIn(NUMERO, texto)


class PedidoNaoEsperaOMeio(BaseIntegracao):
    """O caixa nao pode parar de vender porque o celular esta demorando."""

    round_thread = True

    def test_post_devolve_antes_de_o_meio_ter_respondido(self):
        meio = MeioLento(delay=2.0)
        self.service.registry.register(meio)
        self.service.registry.bind("PDV", meio.name)
        # um pedido ja na fila ocupa a ronda dentro do submit por 2 s
        self.service.store.enqueue(
            cliente="PDV", external_id="ancora-1", recipient=NUMERO, text=CONTEUDO
        )
        self.assertTrue(meio.entrando.wait(5.0), "a ronda nao chegou ao meio")

        codigo, corpo, duracao = self.pedir(self.pdv, externo="venda-2")

        self.assertEqual(codigo, 202)
        self.assertTrue(corpo["ok"])
        self.assertEqual(corpo["pedido"]["status"], STATUS_FILA)
        # o meio ainda esta ocupado: o produto ja tem a resposta na mao
        self.assertFalse(meio.saiu.is_set(), "o meio ja tinha respondido: nada medido")
        self.assertLess(duracao, 1.0, "o pedido espera o meio fisico responder")

    def test_a_espera_do_meio_nao_deixa_pedido_perdido(self):
        meio = MeioLento(delay=0.4)
        self.service.registry.register(meio)
        self.service.registry.bind("PDV", meio.name)

        codigo, _, _ = self.pedir(self.pdv, externo="venda-3")
        self.assertEqual(codigo, 202)

        self.assertIsNotNone(self.esperar_enviado(self.pdv, "venda-3"), "o pedido nunca chegou ao meio")
        self.assertEqual(meio.chamadas, 1, "o pedido foi empurrado mais de uma vez")


class RecusaVoltaParaAFila(BaseIntegracao):
    """A ronda controlada no teste mostra o que o produto nao ve: o reenvio sozinho."""

    def test_meio_indisponivel_devolve_para_a_fila_sem_o_produto_mexer(self):
        meio = LoopbackTransportDriver(available=False)
        self.service.registry.register(meio)
        self.service.registry.bind("PDV", meio.name)

        codigo, corpo, _ = self.pedir(self.pdv, externo="recep-77")
        self.assertEqual(codigo, 202)
        self.assertEqual(corpo["pedido"]["status"], STATUS_FILA)

        self.assertEqual(self.service.dispatcher.run_once(), 1)
        pedido = self.estado(self.pdv, "recep-77")
        self.assertEqual(pedido["status"], STATUS_FILA)
        self.assertEqual(pedido["tentativas"], 1)
        self.assertNotIn(CONTEUDO, json.dumps(pedido))

        self.assertEqual(self.service.dispatcher.run_once(), 1)
        pedido = self.estado(self.pdv, "recep-77")
        self.assertEqual(pedido["status"], STATUS_FALHOU)
        self.assertEqual(pedido["tentativas"], 2)
        self.assertNotIn(CONTEUDO, json.dumps(pedido))

    def test_quando_o_meio_volta_o_pedido_pendente_sai_so_zinho(self):
        meio = LoopbackTransportDriver(available=False)
        self.service.registry.register(meio)
        self.service.registry.bind("HUB", meio.name)

        codigo, _, _ = self.pedir(self.hub, OUTRO_NUMERO, externo="retirada-5")
        self.assertEqual(codigo, 202)
        self.assertEqual(self.service.dispatcher.run_once(), 1)
        self.assertEqual(self.estado(self.hub, "retirada-5")["status"], STATUS_FILA)

        meio.available = True
        self.assertEqual(self.service.dispatcher.run_once(), 1)
        pedido = self.estado(self.hub, "retirada-5")
        self.assertEqual(pedido["status"], STATUS_ENVIADO)
        self.assertEqual(pedido["cliente"], "HUB")


class DoisProdutosNoMesmoBalcao(BaseIntegracao):
    """PDV e Hub na mesma maquina: o atraso de um nao apaga o pedido do outro."""

    round_thread = True

    def test_meio_lento_de_um_nao_faz_o_pedido_do_outro_desaparecer(self):
        lento = MeioLento(delay=1.2)
        rapido = MeioRapido()
        self.service.registry.register(lento)
        self.service.registry.register(rapido)
        self.service.registry.bind("PDV", lento.name)
        self.service.registry.bind("HUB", rapido.name)

        codigo_pdv, _, dur_pdv = self.pedir(self.pdv, externo="venda-9")
        codigo_hub, _, dur_hub = self.pedir(self.hub, OUTRO_NUMERO, externo="despacho-9")

        self.assertEqual((codigo_pdv, codigo_hub), (202, 202))
        self.assertLess(dur_pdv, 1.0)
        self.assertLess(dur_hub, 1.0)

        self.assertIsNotNone(
            self.esperar_enviado(self.hub, "despacho-9"),
            "o pedido do Hub sumiu enquanto o do PDV esperava",
        )
        self.assertIsNotNone(
            self.esperar_enviado(self.pdv, "venda-9"), "o pedido do PDV sumiu"
        )
        self.assertEqual(lento.chamadas, 1)
        self.assertEqual(len(rapido.submitted), 1)
        self.assertEqual(rapido.submitted[0].cliente, "HUB")


class NenhumHostExterno(unittest.TestCase):
    """A barra fala com programas do mesmo computador; o resto e meio, nao nuvem."""

    def _fontes(self):
        return sorted(PACOTE.rglob("*.py"))

    def test_o_pacote_e_lido_e_nao_esta_vazio(self):
        self.assertGreaterEqual(len(self._fontes()), 10)

    def test_nenhuma_url_de_fora_do_computador_no_pacote(self):
        url = re.compile(r"https?://[^\s\"'<>]+")
        acusacoes = []
        for fonte in self._fontes():
            for numero, linha in enumerate(
                fonte.read_text(encoding="utf-8").splitlines(), start=1
            ):
                for achado in url.findall(linha):
                    host = re.sub(r"^[a-z]+://", "", achado).split(":")[0].rstrip("/.")
                    if not is_loopback_host(host):
                        acusacoes.append(f"{fonte.name}:{numero}: {achado}")
        self.assertEqual(acusacoes, [], "endereco externo no pacote da mensageria")

    def test_o_padrao_do_contrato_e_o_proprio_computador(self):
        self.assertTrue(is_loopback_host(DEFAULT_HOST))
        self.assertFalse(is_loopback_host("api.caracore.com.br"))
        self.assertFalse(is_loopback_host("8.8.8.8"))
        self.assertFalse(is_loopback_host(""))

    def test_endereco_de_fora_no_arquivo_nao_abre_a_porta_publica(self):
        config = MessagingConfig(enabled=True, host="10.0.0.5", port=8767)
        self.assertEqual(config.host, DEFAULT_HOST)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
