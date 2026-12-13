# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Cara Core Informática - Christian Vladimir Uhdre Mulato

"""Testes do contrato dos motoristas e do motor da fila.

Nenhum deles mexe em celular, modem ou caixa postal: o motorista de referencia e
um dos que estao no produto, e os outros sao improvisados aqui mesmo para provar
as situacoes que a fila precisa tratar.
"""

from __future__ import annotations

import tempfile
import time
import unittest
from pathlib import Path

from gaspar.messaging.dispatcher import (
    MOTIVO_EXCECAO,
    MOTIVO_MEIO_OFF,
    Dispatcher,
)
from gaspar.messaging.errors import MessagingError
from gaspar.messaging.model import (
    STATUS_ENVIADO,
    STATUS_FALHOU,
    STATUS_FILA,
    STATUS_INCERTO,
    Message,
)
from gaspar.messaging.store import MessageStore
from gaspar.messaging.transport import (
    OUTCOME_ACCEPTED,
    OUTCOME_REJECTED,
    OUTCOME_UNKNOWN,
    OUTCOME_UNAVAILABLE,
    Health,
    SmsTransportDriver,
    SubmitResult,
    accepted,
    rejected,
    unavailable,
    unknown,
)
from gaspar.messaging.transports import TransportRegistry, UnknownTransport
from gaspar.messaging.transports.android_lan import NOME_MOTORISTA as NOME_ANDROID_LAN
from gaspar.messaging.transports.loopback import LoopbackTransportDriver
from gaspar.messaging.transports.smtp_email import EmailBridgeDriver, EmailSettings
from gaspar.messaging.vault import Vault

NUMERO = "11988887777"


def _pedido(identificador="m-1", cliente="PDV") -> Message:
    return Message(
        id=identificador, cliente=cliente, external_id="e", idempotency_key="k",
        recipient=NUMERO, text="oi",
    )


class ContratoDoMotoristaTeste(unittest.TestCase):
    def test_classe_abstrata_exige_saude_e_envio(self):
        with self.assertRaises(TypeError):
            SmsTransportDriver()  # type: ignore[abstract]

    def test_metodos_opcionais_tem_padrao_seguro(self):
        class Minimo(SmsTransportDriver):
            name = "minimo"

            def health(self) -> Health:
                return Health(True)

            def submit(self, message: Message) -> SubmitResult:
                return accepted()

        driver = Minimo()
        self.assertIsNone(driver.shutdown())
        self.assertEqual(driver.describe()["nome"], "minimo")

    def test_a_sonda_de_acesso_sem_prova_propria_devolve_a_saude(self):
        """Um meio sem como conferir de fora nao inventa: o padrao e a configuracao.

        O contrario seria pior: para "provar" o acesso o painel acabaria mandando um
        SMS de teste ao cliente. Quem tem prova honesta reimplementa o metodo - os
        motoristas de celular e de e-mail tem os testes deles proprios.
        """

        class Minimo(SmsTransportDriver):
            name = "minimo"

            def __init__(self, saude: Health) -> None:
                self.saude = saude
                self.perguntas = 0

            def health(self) -> Health:
                self.perguntas += 1
                return self.saude

            def submit(self, message: Message) -> SubmitResult:
                raise AssertionError("a sonda nao pode enviar nada")

        driver = Minimo(Health(False, "sem aparelho"))
        checagem = driver.testar_acesso()
        self.assertFalse(checagem.available)
        self.assertEqual(checagem.reason, "sem aparelho")
        self.assertEqual(driver.perguntas, 1)

    def test_resultado_fora_dos_quatro_nao_existe(self):
        with self.assertRaises(ValueError):
            SubmitResult("quieta")

    def test_atalhos_devolvem_os_quatro_resultados(self):
        self.assertEqual(accepted("ok", "ref").outcome, OUTCOME_ACCEPTED)
        self.assertEqual(rejected("sem").outcome, OUTCOME_REJECTED)
        self.assertEqual(unknown().outcome, OUTCOME_UNKNOWN)
        self.assertEqual(unavailable("fora").outcome, OUTCOME_UNAVAILABLE)


class MotoristaDeReferenciaTeste(unittest.TestCase):
    def setUp(self):
        self.driver = LoopbackTransportDriver()

    def test_disponibilidade_por_configuracao(self):
        self.assertTrue(self.driver.health().available)
        desligado = LoopbackTransportDriver(available=False)
        self.assertFalse(desligado.health().available)

    def test_a_sonda_do_ensaio_confirma_so_o_que_o_arquivo_diz(self):
        """O ensaio de bancada nao tem rua do outro lado: conferir e ler o ajuste."""
        self.assertTrue(self.driver.testar_acesso().available)
        desligado = LoopbackTransportDriver(available=False)
        self.assertFalse(desligado.testar_acesso().available)
        self.assertEqual(desligado.submitted, [])

    def test_guarda_o_que_recebeu(self):
        message = _pedido()
        resultado = self.driver.submit(message)
        self.assertEqual(resultado.outcome, OUTCOME_ACCEPTED)
        self.assertEqual(self.driver.submitted, [message])

    def test_escala_os_quatro_resultados_por_nome(self):
        for nome, esperado in (
            ("aceito", OUTCOME_ACCEPTED),
            ("recusado", OUTCOME_REJECTED),
            ("incerto", OUTCOME_UNKNOWN),
            ("indisponivel", OUTCOME_UNAVAILABLE),
        ):
            driver = LoopbackTransportDriver()
            driver.script(nome)
            self.assertEqual(driver.submit(_pedido(f"m-{nome}")).outcome, esperado)

    def test_meio_desligado_recusa_sem_gravar(self):
        driver = LoopbackTransportDriver(available=False)
        self.assertEqual(driver.submit(_pedido()).outcome, OUTCOME_UNAVAILABLE)
        self.assertEqual(driver.submitted, [])


class RegistroTeste(unittest.TestCase):
    def setUp(self):
        self.registry = TransportRegistry()
        self.loop = LoopbackTransportDriver()

    def test_motorista_sem_nome_nao_entra(self):
        class SemNome(SmsTransportDriver):
            name = ""

            def health(self):
                return Health(True)

            def submit(self, message):
                return accepted()

        with self.assertRaises(MessagingError):
            self.registry.register(SemNome())

    def test_ligar_cliente_a_meio_inexistente_da_erro(self):
        with self.assertRaises(UnknownTransport):
            self.registry.bind("PDV", "nao-tem")
        self.assertEqual(self.registry.bindings(), {})

    def test_ligar_desligar_e_descobrir_por_cliente(self):
        self.registry.register(self.loop)
        self.registry.bind("PDV", "loopback")
        self.assertIs(self.registry.driver_for("PDV"), self.loop)
        self.assertIs(self.registry.driver_named("loopback"), self.loop)
        self.assertIsNone(self.registry.driver_for("HUB"))
        self.assertEqual(self.registry.bindings(), {"PDV": "loopback"})
        self.registry.bind("PDV", "")
        self.assertIsNone(self.registry.driver_for("PDV"))
        self.registry.unbind("HUB")

    def test_saude_so_lista_cliente_com_meio_ligado(self):
        self.assertEqual(self.registry.health(), {})
        self.registry.register(self.loop)
        self.registry.bind("PDV", "loopback")
        self.assertTrue(self.registry.health()["PDV"].available)
        self.assertEqual(self.registry.names(), ["loopback"])
        self.assertIn("loopback", self.registry.describe())

    def test_motorista_que_quebra_nao_derruba_a_checagem(self):
        class Quebrado(LoopbackTransportDriver):
            name = "quebrado"

            def health(self):
                raise RuntimeError("porta ocupada")

        self.registry.register(Quebrado())
        self.registry.bind("HUB", "quebrado")
        saude = self.registry.health()["HUB"]
        self.assertFalse(saude.available)
        self.assertIn("porta ocupada", saude.detail)

    def test_encerrar_chama_todos_e_ignora_quem_reclama(self):
        chamada = []

        class Entra(SmsTransportDriver):
            name = "entra"

            def health(self):
                return Health(True)

            def submit(self, message):
                return accepted()

            def shutdown(self):
                chamada.append("entra")

        class Rebela(SmsTransportDriver):
            name = "rebela"

            def health(self):
                return Health(True)

            def submit(self, message):
                return accepted()

            def shutdown(self):
                raise RuntimeError("na largo a porta")

        registro = TransportRegistry()
        registro.register(Entra())
        registro.register(Rebela())
        registro.shutdown()
        self.assertEqual(chamada, ["entra"])


class FilaBaseTeste(unittest.TestCase):
    def setUp(self):
        casa = tempfile.TemporaryDirectory()
        self.addCleanup(casa.cleanup)
        base = Path(casa.name)
        self.vault = Vault.load_or_create(base / "vault.key")
        self.store = MessageStore(base / "messaging.db", self.vault)
        self.addCleanup(lambda: self.store.close())
        self.registry = TransportRegistry()
        self.loop = LoopbackTransportDriver()
        self.registry.register(self.loop)
        self.eventos: list[str] = []
        self.dispatcher = Dispatcher(
            self.store, self.registry, max_attempts=2, on_log=self.eventos.append
        )

    def pedir(self, cliente="PDV", externo="venda-1", numero=NUMERO, chave=""):
        message, _ = self.store.enqueue(
            cliente=cliente, external_id=externo, recipient=numero, text="oi", idempotency_key=chave
        )
        return message

    def usar_motorista(self, driver, cliente="PDV"):
        self.registry.register(driver)
        self.registry.bind(cliente, driver.name)

    def test_sem_meio_ligado_nada_sai_e_nada_se_perde(self):
        message = self.pedir()
        self.assertEqual(self.dispatcher.run_once(), 0)
        self.assertEqual(self.store.get("PDV", message.id).status, STATUS_FILA)

    def test_aceito_vira_enviado_com_referencia_do_meio(self):
        self.usar_motorista(self.loop)
        message = self.pedir()
        self.assertEqual(self.dispatcher.run_once(), 1)
        atual = self.store.get("PDV", message.id)
        self.assertEqual(atual.status, STATUS_ENVIADO)
        self.assertEqual(atual.transport, "loopback")
        self.assertEqual(len(self.loop.submitted), 1)

    def test_recusa_volta_para_a_fila_ate_acabar_a_tentativa(self):
        driver = LoopbackTransportDriver(outcomes=["recusado", "recusado"])
        self.usar_motorista(driver)
        message = self.pedir()
        self.dispatcher.run_once()
        self.assertEqual(self.store.get("PDV", message.id).status, STATUS_FILA)
        self.dispatcher.run_once()
        falho = self.store.get("PDV", message.id)
        self.assertEqual(falho.status, STATUS_FALHOU)
        self.assertEqual(falho.attempts, 2)
        self.assertEqual(len(driver.submitted), 2)

    def test_meio_indisponivel_devolve_para_a_fila_sem_gastar_o_pedido(self):
        driver = LoopbackTransportDriver(available=False)
        self.usar_motorista(driver)
        message = self.pedir()
        self.dispatcher.run_once()
        volta = self.store.get("PDV", message.id)
        self.assertEqual(volta.status, STATUS_FILA)
        self.assertIn("desligado", volta.motivo)
        self.assertEqual(driver.submitted, [])

    def test_motivo_do_motorista_quando_ele_nao_sabe_explicar(self):
        class SemExplicacao(LoopbackTransportDriver):
            name = "semexplicacao"

            def health(self):
                return Health(False)

        driver = SemExplicacao()
        self.usar_motorista(driver)
        message = self.pedir()
        self.dispatcher.run_once()
        self.assertEqual(self.store.get("PDV", message.id).motivo, MOTIVO_MEIO_OFF)

    def test_incerto_espera_decisao_humana_e_jamais_reenvia_sozinho(self):
        driver = LoopbackTransportDriver(outcomes=["incerto"])
        self.usar_motorista(driver)
        message = self.pedir()
        self.dispatcher.run_once()
        duvida = self.store.get("PDV", message.id)
        self.assertEqual(duvida.status, STATUS_INCERTO)
        for _ in range(3):
            self.dispatcher.run_once()
        self.assertEqual(len(driver.submitted), 1)
        self.assertEqual(self.store.get("PDV", message.id).status, STATUS_INCERTO)

    def test_excecao_no_meio_vira_duvida_e_o_motor_para_de_puxar(self):
        class Explode(LoopbackTransportDriver):
            name = "explode"

            def submit(self, message):
                raise RuntimeError("modem caiu no meio")

        driver = Explode()
        self.usar_motorista(driver)
        message = self.pedir()
        self.dispatcher.run_once()
        atual = self.store.get("PDV", message.id)
        self.assertEqual(atual.status, STATUS_INCERTO)
        self.assertIn(MOTIVO_EXCECAO, atual.motivo)
        self.dispatcher.run_once()
        self.assertEqual(self.store.counts("PDV")[STATUS_INCERTO], 1)

    def test_meio_que_devolve_bobagem_vira_duvida(self):
        class Bobagem(LoopbackTransportDriver):
            name = "bobagem"

            def submit(self, message):
                return "acho que mandei"

        self.usar_motorista(Bobagem())
        message = self.pedir()
        self.dispatcher.run_once()
        self.assertEqual(self.store.get("PDV", message.id).status, STATUS_INCERTO)

    def test_uma_rodada_atende_as_duas_origens(self):
        driver = LoopbackTransportDriver()
        self.registry.register(driver)
        self.registry.bind("PDV", "loopback")
        self.registry.bind("HUB", "loopback")
        self.pedir(cliente="PDV", externo="p")
        self.pedir(cliente="HUB", externo="h")
        self.assertEqual(self.dispatcher.run_once(), 2)
        self.assertEqual(self.store.counts("PDV")[STATUS_ENVIADO], 1)
        self.assertEqual(self.store.counts("HUB")[STATUS_ENVIADO], 1)

    def test_uma_rodada_chega_na_origem_nova_da_familia(self):
        # a ronda le a fila do banco: codigo que so existe no arquivo de cliente
        # (INK, LAUDA) e bombeado na passada seguinte, sem tocar no codigo da casa
        driver = LoopbackTransportDriver()
        self.registry.register(driver)
        for cliente in ("PDV", "INK", "LAUDA"):
            self.registry.bind(cliente, "loopback")
        self.pedir(cliente="PDV", externo="p")
        self.pedir(cliente="INK", externo="i")
        self.pedir(cliente="LAUDA", externo="l")
        self.assertEqual(self.dispatcher.run_once(), 3)
        for cliente in ("PDV", "INK", "LAUDA"):
            self.assertEqual(self.store.counts(cliente)[STATUS_ENVIADO], 1, cliente)
        self.assertEqual(len(driver.submitted), 3)

    def test_pedido_nao_rouba_o_lugar_do_outro_na_fila(self):
        self.usar_motorista(self.loop)
        primeiro = self.pedir(externo="a", chave="a")
        self.pedir(externo="b", chave="b")
        self.dispatcher.run_once()
        self.assertEqual(self.store.get("PDV", primeiro.id).status, STATUS_ENVIADO)
        self.assertEqual(self.store.counts("PDV")[STATUS_FILA], 1)


class ChaveamentoWiFiEmailTests(FilaBaseTeste):
    class WiFi(LoopbackTransportDriver):
        name = NOME_ANDROID_LAN
        device_id = "celular-wifi"

        def __init__(self, resultados):
            super().__init__()
            self.resultados = list(resultados)

        def submit(self, message):
            self.submitted.append(message)
            return self.resultados.pop(0)

    def email(self, resultado):
        email = EmailBridgeDriver(
            EmailSettings(
                enabled=True,
                user="loja@example.invalid",
                password_sealed="selado",
                bridge_key_sealed="selado",
                smtp_host="smtp.example.invalid",
                imap_host="imap.example.invalid",
            )
        )
        email.tentativas = []

        def enviar(message):
            email.tentativas.append(message)
            return resultado

        email.submit = enviar
        self.registry.register(email)
        self.registry.bind("PDV", NOME_ANDROID_LAN)
        return email

    def test_perda_de_alcance_tenta_email_e_grava_o_meio_que_entregou(self):
        wifi = self.WiFi([rejected("celular sem resposta em 192.168.0.40:49998")])
        self.registry.register(wifi)
        email = self.email(accepted("pedido escrito na caixa"))
        message = self.pedir()

        self.assertEqual(1, self.dispatcher.run_once())

        atual = self.store.get("PDV", message.id)
        self.assertEqual(STATUS_ENVIADO, atual.status)
        self.assertEqual("smtp_email", atual.transport)
        self.assertEqual(email.device_id, atual.device_id)
        self.assertEqual(1, len(wifi.submitted))

    def test_resultado_incerto_nao_faz_fallback_que_poderia_duplicar_sms(self):
        wifi = self.WiFi([unknown("a conexao caiu depois do envio")])
        self.registry.register(wifi)
        email = self.email(accepted())
        message = self.pedir()

        self.dispatcher.run_once()

        self.assertEqual(STATUS_INCERTO, self.store.get("PDV", message.id).status)
        self.assertEqual("android_lan", self.store.get("PDV", message.id).transport)
        self.assertEqual([], email.tentativas)

    def test_recusa_de_negocio_nao_tenta_email(self):
        wifi = self.WiFi([rejected("numero invalido")])
        self.registry.register(wifi)
        email = self.email(accepted())
        message = self.pedir()

        self.dispatcher.run_once()

        self.assertEqual(STATUS_FILA, self.store.get("PDV", message.id).status)
        self.assertEqual([], email.tentativas)

    def test_pareamento_incompleto_nao_desvia_para_email(self):
        wifi = self.WiFi([rejected("nao deve chegar ao envio")])
        wifi.health = lambda: Health(False, "celular sem segredo de pareamento")
        self.registry.register(wifi)
        email = self.email(accepted())
        message = self.pedir()

        self.dispatcher.run_once()

        self.assertEqual(STATUS_FILA, self.store.get("PDV", message.id).status)
        self.assertEqual("android_lan", self.store.get("PDV", message.id).transport)
        self.assertEqual([], wifi.submitted)
        self.assertEqual([], email.tentativas)

    def test_novo_tentativa_volta_a_priorizar_wifi_depois_de_email_recusado(self):
        wifi = self.WiFi(
            [rejected("celular nao encontrado na rede"), accepted("Wi-Fi voltou")]
        )
        self.registry.register(wifi)
        email = self.email(rejected("servidor SMTP recusou"))
        message = self.pedir()

        self.dispatcher.run_once()
        self.assertEqual(STATUS_FILA, self.store.get("PDV", message.id).status)
        self.dispatcher.run_once()

        atual = self.store.get("PDV", message.id)
        self.assertEqual(STATUS_ENVIADO, atual.status)
        self.assertEqual("android_lan", atual.transport)
        self.assertEqual(2, len(wifi.submitted))


class RondaTeste(unittest.TestCase):
    def setUp(self):
        casa = tempfile.TemporaryDirectory()
        self.addCleanup(casa.cleanup)
        base = Path(casa.name)
        self.store = MessageStore(base / "messaging.db", Vault.load_or_create(base / "vault.key"))
        self.addCleanup(lambda: self.store.close())
        self.registry = TransportRegistry()
        self.registry.register(LoopbackTransportDriver())
        self.registry.bind("PDV", "loopback")

    def test_ronda_para_quando_mandam_parar(self):
        import threading

        dispatcher = Dispatcher(self.store, self.registry)
        parada = threading.Event()
        thread = threading.Thread(target=dispatcher.run_forever, args=(parada,), kwargs={"interval": 0.2})
        thread.start()
        self.store.enqueue(cliente="PDV", external_id="v", recipient=NUMERO, text="oi")
        limite = time.time() + 5
        while time.time() < limite and self.store.counts("PDV")[STATUS_ENVIADO] == 0:
            time.sleep(0.05)
        parada.set()
        thread.join(timeout=3)
        self.assertEqual(self.store.counts("PDV")[STATUS_ENVIADO], 1)
        self.assertFalse(thread.is_alive())

    def test_ronda_sobrevive_a_erro_do_motorista(self):
        import threading

        class Instavel(LoopbackTransportDriver):
            name = "instavel"
            detonou = False

            def submit(self, message):
                if not Instavel.detonou:
                    Instavel.detonou = True
                    raise RuntimeError("modem caiu no meio")
                return accepted()

        self.registry.register(Instavel())
        self.registry.bind("PDV", "instavel")
        dispatcher = Dispatcher(self.store, self.registry)
        parada = threading.Event()
        thread = threading.Thread(
            target=dispatcher.run_forever, args=(parada,), kwargs={"interval": 0.2}
        )
        thread.start()
        self.store.enqueue(cliente="PDV", external_id="quebrou", recipient=NUMERO, text="oi")
        limite = time.time() + 5
        while time.time() < limite and self.store.counts("PDV")[STATUS_INCERTO] == 0:
            time.sleep(0.05)
        self.store.enqueue(cliente="PDV", external_id="depois", recipient=NUMERO, text="oi")
        limite = time.time() + 5
        while time.time() < limite and self.store.counts("PDV")[STATUS_ENVIADO] == 0:
            time.sleep(0.05)
        parada.set()
        thread.join(timeout=3)
        self.assertEqual(self.store.counts("PDV")[STATUS_INCERTO], 1)
        self.assertEqual(self.store.counts("PDV")[STATUS_ENVIADO], 1)
        self.assertFalse(thread.is_alive())


if __name__ == "__main__":
    unittest.main()
