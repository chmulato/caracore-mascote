# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Cara Core Informática - Christian Vladimir Uhdre Mulato

"""Painel do Gaspar: constroi a janela de verdade, escondida, com dados temporarios.

Os testes de tela pulam quando nao ha display (a esteira Linux roda sob xvfb).
Nada aqui abre porta fixa, toca no hosts real ou inicia a bandeja de verdade.
"""

from __future__ import annotations

import gc
import json
import os
import sys
import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from types import SimpleNamespace
from tkinter import ttk
from unittest import mock

from gaspar import app as app_module
from gaspar import updates
from gaspar.messaging.config import MessagingConfig
from gaspar.messaging.credentials import CredentialVault
from gaspar.messaging.model import ORIGENS_CONHECIDAS, origem_somente_leitura
from gaspar.messaging.service import DB_FILENAME as MESSAGING_DB_FILENAME
from gaspar.messaging.store import MessageStore
from gaspar.messaging.transport import Health
from gaspar.messaging.transports.android_lan import NOME_MOTORISTA as MEIO_CELULAR
from gaspar.messaging.transports.factory import construir
from gaspar.messaging.transports.smtp_email import EmailBridgeDriver
from gaspar.messaging.vault import KEY_FILENAME as MESSAGING_KEY_FILENAME, Vault
from gaspar.paths import data_dir
from gaspar.sms.config import SETUP_TTL_SECONDS

TEM_TELA = bool(os.environ.get("DISPLAY")) or sys.platform in ("win32", "darwin")


class FakeOverlay:
    instances: list["FakeOverlay"] = []

    def __init__(self, *args, **kwargs):
        self.args = args
        self.kwargs = kwargs
        self.visible = False
        self.panel_visible = None
        self.opacity = None
        self.pause_fullscreen = None
        self.destroyed = False
        FakeOverlay.instances.append(self)

    def show(self):
        self.visible = True

    def hide(self):
        self.visible = False

    def set_panel_visible(self, visible):
        self.panel_visible = visible

    def set_opacity(self, value):
        self.opacity = value

    def set_pause_fullscreen(self, value):
        self.pause_fullscreen = value

    def destroy(self):
        self.destroyed = True

    @property
    def is_visible(self):
        return self.visible


class FakeEngine:
    def __init__(self, running=False):
        self.is_running = running
        self.cycles = 0
        self.remaining = None
        self.started = 0
        self.stopped = 0

    def start(self):
        self.started += 1
        self.is_running = True

    def stop(self):
        self.stopped += 1
        self.is_running = False

    def seconds_remaining(self):
        return self.remaining


class FakeTray:
    def __init__(self):
        self.notifications = []
        self.menu_updates = 0
        self.stopped = 0

    def notify(self, message, title):
        self.notifications.append((message, title))

    def update_menu(self):
        self.menu_updates += 1

    def stop(self):
        self.stopped += 1


class FakeSmsConfig:
    def __init__(self, enabled=True):
        self.enabled = enabled
        self.api_token = "token-fake"
        self.http_port = 8788
        self.audit_retention_days = 90
        self.last_diagnostic_at = 0.0
        self.last_diagnostic_sms_ok = False
        self.last_diagnostic_battery_ok = False
        self.saved = 0
        self.rotated = 0

    def save(self):
        self.saved += 1

    def rotate_api_token(self):
        self.rotated += 1
        self.api_token = "token-rotacionado"

    def setup_payload(self, host):
        return f"gaspar://{host}"


class FakeStore:
    def __init__(self):
        self.jobs = []

    def recent(self, limit=10):
        return self.jobs[:limit]


class FakeBridge:
    def __init__(self):
        self.base_url = ""
        self.started = 0
        self.stopped = 0
        self.erased = 0
        self.phone_result = {"found": True, "host": "192.168.0.9"}
        self.enqueue_error = None
        self.enviados: list[tuple[str, str, bool]] = []
        self.phone_online = False
        self.phone_host = ""
        self.counts = {"fila": 1, "enviado": 2, "entregue": 3, "falhou": 0}
        self.e2e = {"required": False}
        self.store = FakeStore()

    def start(self):
        self.started += 1

    def stop(self):
        self.stopped += 1

    def refresh_phone(self):
        return self.phone_result

    def enqueue(self, number, message, manual=False):
        if self.enqueue_error is not None:
            raise self.enqueue_error
        self.enviados.append((number, message, manual))
        return SimpleNamespace(id="abcdef1234567890")

    def erase_history(self):
        self.erased += 1

    def stats(self):
        return {
            "phone": {"online": self.phone_online, "host": self.phone_host},
            "counts": self.counts,
            "e2e": self.e2e,
        }


def servidor_falso(erro: Exception | None = None):
    class Servidor:
        instancias: list["Servidor"] = []

        def __init__(
            self,
            bridge,
            config,
            on_diagnostic=None,
            on_log=None,
            on_receipt=None,
            send_blocker=None,
        ):
            self.port = 8788
            self.stopped = 0
            self.iniciado = 0
            self.on_diagnostic = on_diagnostic
            self.on_log = on_log
            self.on_receipt = on_receipt
            self.send_blocker = send_blocker
            Servidor.instancias.append(self)
            if erro is not None:
                raise erro

        def start(self):
            self.iniciado += 1

        def stop(self):
            self.stopped += 1

    return Servidor


class ServicoMensagensFalso:
    """Imita ``MessagingService`` sem fila e sem porta: so conta os passos.

    O cofre e o registro entram de mentira mas funcionando, porque a tela do lojista
    (Onda B6-6) pergunta a saude por origem, sela senha com o cofre e reusa o
    motorista vivo na hora de conferir o acesso.
    """

    criados: list["ServicoMensagensFalso"] = []

    def __init__(self, config=None):
        self.config = config if config is not None else MessagingConfig(enabled=True)
        self.iniciado = 0
        self.fechado = 0
        self.abriu_porta = None
        self.port = 8767
        self.comprovantes: list[str] = []
        self.registry = RegistroFalso()
        self.vault = Vault.load_or_create(data_dir() / MESSAGING_KEY_FILENAME)

    @classmethod
    def from_config(cls, path=None, **kwargs):
        objeto = cls()
        cls.criados.append(objeto)
        return objeto

    def start(self, *, open_port=None, start_round=True):
        self.abriu_porta = open_port
        self.iniciado += 1
        return bool(self.config.enabled)

    def registrar_comprovante(self, corpo: object) -> bool:
        """A porta da 1.7 chama com o recibo cifrado; quem decide e a fila 2.0."""
        self.comprovantes.append(str(corpo))
        return bool(corpo)

    def close(self):
        self.fechado += 1


class RegistroFalso:
    """O que a tela sabe perguntar ao motor: quem esta vivo e como cada origem esta."""

    def __init__(self, motoristas=(), saude=None):
        self._motoristas = list(motoristas)
        self._saude = dict(saude or {})

    def drivers(self):
        return list(self._motoristas)

    def health_for(self, origem: str) -> Health:
        return self._saude.get(origem, Health(False, "o canal escolhido ainda nao respondeu"))


class MotoristaSonda:
    """Motorista que so sabe fazer a prova de acesso, sem rede nenhuma por traz."""

    def __init__(self, nome: str, saude: Health | None = None, erro: Exception | None = None):
        self.name = nome
        self.saude = saude if saude is not None else Health(True, "", "sonda")
        self.erro = erro
        self.chamadas = 0

    def testar_acesso(self) -> Health:
        self.chamadas += 1
        if self.erro is not None:
            raise self.erro
        return self.saude


class ExecucaoDireta:
    """Thread de mentira: roda o trabalho na hora, para o teste nao esperar agulha."""

    def __init__(self, target=None, args=(), **_kw):
        self._target = target
        self._args = args

    def start(self) -> None:
        self._target(*self._args)

    def join(self, timeout=None) -> None:
        return None


def textos_de_rotulos(widget) -> list[str]:
    """Todo texto de rotulo vivo na arvore, inclusive os que ninguem guarda na mao."""
    achados: list[str] = []
    for filho in widget.winfo_children():
        if isinstance(filho, ttk.Label):
            achados.append(str(filho.cget("text")))
        achados.extend(textos_de_rotulos(filho))
    return achados


@unittest.skipUnless(TEM_TELA, "Tk precisa de tela (no Linux a esteira usa xvfb)")
class PainelBase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(self._destruir)

        ambiente = mock.patch.dict(
            os.environ, {"GASPAR_HOME": str(Path(self.tmp.name) / "dados")}
        )
        ambiente.start()
        self.addCleanup(ambiente.stop)

        autostart = mock.patch.object(app_module.autostart, "is_enabled", return_value=False)
        autostart.start()
        self.addCleanup(autostart.stop)

        FakeOverlay.instances.clear()
        self.overlay_patch = mock.patch.object(app_module, "GasparOverlay", FakeOverlay)
        self.overlay_patch.start()
        self.addCleanup(self.overlay_patch.stop)

        self.root = tk.Tk()
        self.root.withdraw()
        self.app = app_module.GasparApp(self.root)
        self._cancelar_timers()

    def _destruir(self):
        try:
            self.app.closing = True
        except Exception:
            pass
        # As janelas proprias do painel (Celular/SMS, QR, ajustes, registro) morrem
        # com o Tk vivo, e o coletor de lixo passa aqui antes do root.destroy():
        # variaveis e imagens huercas acordam depois da destruicao e derrubam o
        # interpretador Tcl no meio da suite (medido em Windows).
        try:
            for filha in self.root.winfo_children():
                filha.destroy()
            # larga o app antes de recolher: as variaveis e imagens que ele segura
            # tem de morrer com o Tk vivo, nao depois do root.destroy()
            self.app = None
            gc.collect()
        except Exception:
            pass
        try:
            self.root.destroy()
        except Exception:
            pass

    def _cancelar_timers(self):
        for job in self.root.tk.call("after", "info"):
            try:
                self.root.after_cancel(job)
            except Exception:
                pass

    def reconstruir(self, overlay_cls=FakeOverlay, start_minimized=False):
        self.app.closing = True
        try:
            self.root.destroy()
        except tk.TclError:
            pass
        if overlay_cls is not FakeOverlay:
            self.overlay_patch.stop()
            self.overlay_patch = mock.patch.object(app_module, "GasparOverlay", overlay_cls)
            self.overlay_patch.start()
            self.addCleanup(self.overlay_patch.stop)
        else:
            FakeOverlay.instances.clear()
        self.root = tk.Tk()
        self.root.withdraw()
        self.app = app_module.GasparApp(self.root, start_minimized=start_minimized)
        self._cancelar_timers()
        return self.app

    def pump(self):
        self.root.update()

    def arquivo_config(self) -> dict:
        alvo = Path(os.environ["GASPAR_HOME"]) / "config.json"
        return json.loads(alvo.read_text(encoding="utf-8"))

    def abrir_painel_sms(self):
        self.app.open_sms_panel()
        self.pump()
        self.app._sms_window.withdraw()
        return self.app._sms_window


class ConstrucaoTests(PainelBase):
    def test_painel_monta_com_os_valores_salvos(self):
        self.assertIn("Gaspar", self.root.title())
        self.assertEqual(self.app.interval_var.get(), "300")
        self.assertEqual(self.app.key_var.get(), "Nenhuma")
        self.assertFalse(self.app.var_mouse.get())
        self.assertFalse(self.app.var_keep.get())
        self.assertFalse(self.app.var_auto.get())
        self.assertTrue(self.app.var_idle.get())
        self.assertTrue(self.app.var_fullscreen.get())
        self.assertFalse(self.app.var_startup.get())
        self.assertIsNotNone(self.app._logo)

    def test_o_cta_explica_a_identidade_e_a_dependencia_do_gasparzinho(self):
        """O painel diz o que o Gaspar e e o que falta para o envio funcionar."""
        texto = self.app.cta_texto.get()
        for termo in (
            "protetor de tela",
            "CaraCore PDV",
            "CaraCore Hub",
            "Gasparzinho",
            "instalado",
            "pareado",
            "ainda nao participam nesta versao",
            "CaraCore CSO",
            "Ink Agenda",
        ):
            self.assertIn(termo, texto)
        self.assertEqual("Abrir celular e pareamento", self.app.cta_button.cget("text"))
        self.app.cta_button.invoke()
        self.pump()
        self.assertIsNotNone(self.app._sms_window, "o CTA abre o painel do celular")
        self.app._close_sms_window()

    def test_o_cabecalho_diz_o_papel_e_a_dependencia_do_gasparzinho(self):
        """O topo da janela apresenta o Gaspar como protetor de tela e diz o que falta."""
        self.assertEqual("Protetor de tela da Cara Core", self.app.cabecalho_papel_var.get())
        texto = self.app.cabecalho_dependencia_var.get()
        for termo in ("protetor de tela", "PDV", "Hub", "Gasparzinho", "instalado", "pareado"):
            self.assertIn(termo, texto)

    def test_com_o_padrao_desligado_o_botao_ativar_nao_inicia_nada(self):
        self.app.engine = FakeEngine()
        with mock.patch.object(app_module.messagebox, "showwarning") as aviso:
            self.app.toggle_simulation()
        aviso.assert_called_once()
        self.assertEqual(self.app.engine.started, 0)
        self.assertEqual(self.app.sim_var.get(), "Parada")

    def test_sobreposicao_nasce_ligada_e_botao_avisa(self):
        self.assertEqual(len(FakeOverlay.instances), 1)
        sobreposicao = FakeOverlay.instances[0]
        self.assertEqual(sobreposicao.kwargs["opacity"], 0.82)
        self.assertTrue(sobreposicao.kwargs["pause_fullscreen"])
        self.assertTrue(sobreposicao.visible)
        self.assertTrue(sobreposicao.panel_visible)
        self.assertEqual(self.app.overlay_button.cget("text"), "Tirar o Gaspar da tela")
        self.assertEqual(self.app.action_button.cget("text"), "Ativar")

    def test_aviso_de_atualizacao_comeca_escondido(self):
        self.assertEqual(self.app.update_frame.winfo_manager(), "")
        self.assertEqual(self.app.update_text_var.get(), "")

    def test_log_inicial_fica_na_reserva_antes_da_janela_de_logs(self):
        self.assertTrue(any("Aplicacao iniciada." in linha for linha in self.app._events_backlog))

    def test_falha_ao_criar_sobreposicao_desliga_o_recurso(self):
        class SobreposicaoQuebrada(FakeOverlay):
            def __init__(self, *args, **kwargs):
                raise RuntimeError("sem janela")

        app = self.reconstruir(overlay_cls=SobreposicaoQuebrada)
        self.assertFalse(app.settings.overlay)
        self.assertFalse(app.var_overlay.get())
        self.assertEqual(app.overlay_button.cget("text"), "Trazer o Gaspar de volta")
        self.assertTrue(any("Nao foi possivel criar o Gaspar flutuante" in l for l in app._system_backlog))


class IntervaloTests(PainelBase):
    def test_intervalo_valido_e_salvo(self):
        self.app.interval_var.set("90")
        self.assertTrue(self.app._commit_interval(focus=True))
        self.assertEqual(self.app.settings.interval, 90)
        self.assertEqual(self.arquivo_config()["interval"], 90)

    def test_intervalo_fora_da_faixa_e_ajustado(self):
        self.app.interval_var.set("5")
        self.assertTrue(self.app._commit_interval())
        self.assertEqual(self.app.interval_var.get(), "10")
        self.app.interval_var.set("99999")
        self.assertTrue(self.app._commit_interval())
        self.assertEqual(self.app.interval_var.get(), "3600")

    def test_intervalo_invalido_avisa_e_restaura(self):
        self.app.interval_var.set("abc")
        with mock.patch.object(app_module.messagebox, "showwarning") as aviso:
            self.assertFalse(self.app._commit_interval())
        aviso.assert_called_once()
        self.assertEqual(self.app.interval_var.get(), "300")

    def test_falha_ao_salvar_fica_no_log(self):
        with mock.patch.object(app_module, "save_settings", side_effect=OSError("disco cheio")):
            self.app._persist()
        self.assertTrue(any("Nao foi possivel salvar as preferencias" in l for l in self.app._system_backlog))


class OpcoesTests(PainelBase):
    def test_chaves_ligam_e_desligam_e_persistem(self):
        self.app.var_mouse.set(False)
        self.app._on_mouse_toggle()
        self.assertFalse(self.app.settings.simulate_mouse)
        self.assertFalse(self.arquivo_config()["simulate_mouse"])

        self.app.var_sound.set(True)
        self.app._on_sound_toggle()
        self.assertTrue(self.arquivo_config()["sound"])

        self.app.var_keep.set(False)
        self.app._on_keep_toggle()
        self.assertFalse(self.arquivo_config()["keep_teams"])

        self.app.var_idle.set(False)
        self.app._on_idle_toggle()
        self.assertFalse(self.arquivo_config()["only_when_idle"])

    def test_telemetria_e_inicio_automatico(self):
        self.app.var_system.set(True)
        self.app._on_system_toggle()
        self.assertTrue(self.arquivo_config()["system_telemetry"])
        self.app.var_auto.set(False)
        self.app._on_auto_toggle()
        self.assertFalse(self.arquivo_config()["auto_start"])

    def test_pausa_em_tela_cheia_avisa_a_sobreposicao(self):
        self.app.var_fullscreen.set(False)
        self.app._on_fullscreen_toggle()
        self.assertFalse(self.app.settings.pause_fullscreen)
        self.assertFalse(FakeOverlay.instances[0].pause_fullscreen)

    def test_tecla_de_atividade(self):
        self.app.key_var.set("Espaço")
        self.app._on_key_change()
        self.assertEqual(self.app.settings.press_key, "space")
        self.assertEqual(self.arquivo_config()["press_key"], "space")
        self.app.key_var.set("desconhecida")
        self.app._on_key_change()
        self.assertEqual(self.app.settings.press_key, "shift")

    def test_iniciar_com_o_sistema_liga_e_desliga(self):
        with mock.patch.object(app_module.autostart, "enable", return_value="") as ligar:
            self.app.var_startup.set(True)
            self.app._on_startup_toggle()
        ligar.assert_called_once()
        with mock.patch.object(app_module.autostart, "disable", return_value="") as desligar:
            self.app.var_startup.set(False)
            self.app._on_startup_toggle()
        desligar.assert_called_once()

    def test_iniciar_com_o_sistema_com_erro_desfaz_a_marca(self):
        self.app.var_startup.set(True)
        with mock.patch.object(app_module.autostart, "enable", return_value="sem permissao"):
            with mock.patch.object(app_module.messagebox, "showerror") as erro:
                self.app._on_startup_toggle()
        erro.assert_called_once()
        self.assertFalse(self.app.var_startup.get())

    def test_opacidade_ajusta_a_sobreposicao(self):
        self.app._on_opacity_change("60")
        self.assertEqual(self.app.opacity_label.cget("text"), "60%")
        self.assertAlmostEqual(FakeOverlay.instances[0].opacity, 0.60)
        self.app._on_opacity_change("20")
        self.assertEqual(self.app.opacity_label.cget("text"), "50%")
        self.app._persist_opacity()
        self.assertIsNone(self.app._opacity_job)
        self.assertEqual(self.arquivo_config()["opacity"], 50)

    def test_opacidade_invalida_nao_muda_nada(self):
        antes = self.app.settings.opacity
        self.app._on_opacity_change("texto")
        self.assertEqual(self.app.settings.opacity, antes)


class SobreposicaoTests(PainelBase):
    def test_tirar_e_trazer_a_sobreposicao(self):
        sobreposicao = FakeOverlay.instances[0]
        self.app.set_overlay(False)
        self.assertFalse(self.app.settings.overlay)
        self.assertFalse(sobreposicao.visible)
        self.assertEqual(self.app.overlay_button.cget("text"), "Trazer o Gaspar de volta")
        self.app.toggle_overlay()
        self.assertTrue(self.app.settings.overlay)
        self.assertTrue(sobreposicao.visible)
        self.assertTrue(self.app.overlay_visible)

    def test_pedir_o_mesmo_estado_nao_faz_nada(self):
        antes = len(self.app._events_backlog)
        self.app.set_overlay(True)
        self.assertEqual(len(self.app._events_backlog), antes)


class SimulacaoTests(PainelBase):
    def setUp(self):
        super().setUp()
        self.engine = FakeEngine()
        self.app.engine = self.engine
        self.app.settings.press_key = "f15"

    def test_ativar_e_desativar(self):
        self.engine.remaining = 42
        self.app.toggle_simulation()
        self.assertEqual(self.engine.started, 1)
        self.assertEqual(self.app.sim_var.get(), "Ativa")
        self.assertEqual(self.app.next_var.get(), "42s")
        self.assertEqual(self.app.action_button.cget("text"), "Desativar")
        self.engine.remaining = None
        self.app.toggle_simulation()
        self.assertEqual(self.engine.stopped, 1)
        self.assertEqual(self.app.sim_var.get(), "Parada")
        self.assertEqual(self.app.next_var.get(), "-")

    def test_intervalo_invalido_nao_inicia(self):
        self.app.interval_var.set("abc")
        with mock.patch.object(app_module.messagebox, "showwarning"):
            self.app.toggle_simulation()
        self.assertEqual(self.engine.started, 0)

    def test_sem_acao_escolhida_avisa(self):
        self.app.settings.simulate_mouse = False
        self.app.settings.press_key = "none"
        self.app.settings.keep_teams = False
        self.app.var_mouse.set(False)
        self.app.var_keep.set(False)
        with mock.patch.object(app_module.messagebox, "showwarning") as aviso:
            self.app.toggle_simulation()
        aviso.assert_called_once()
        self.assertEqual(self.engine.started, 0)

    def test_inicio_automatico_so_com_a_opcao_ligada(self):
        self.app.settings.auto_start = False
        self.app._maybe_auto_start()
        self.assertEqual(self.engine.started, 0)
        self.app.settings.auto_start = True
        self.app._maybe_auto_start()
        self.assertEqual(self.engine.started, 1)
        self.app.closing = True
        self.app._maybe_auto_start()
        self.assertEqual(self.engine.started, 1)

    def test_relogio_esconde_o_painel_da_sobreposicao(self):
        self.app._panel_visible = True
        self.app._tick()
        self.assertFalse(FakeOverlay.instances[0].panel_visible)
        self._cancelar_timers()


class CelularSmsTests(PainelBase):
    def setUp(self):
        super().setUp()
        self.janela = self.abrir_painel_sms()

    def usar_fakes(self, enabled=True):
        self.app.sms_config = FakeSmsConfig(enabled=enabled)
        self.app.sms_bridge = FakeBridge()
        return self.app.sms_config, self.app.sms_bridge

    def test_janela_abre_e_reaproveita(self):
        primeira = self.app._sms_window
        self.assertTrue(primeira.winfo_exists())
        self.app.open_sms_panel()
        self.pump()
        self.assertIs(self.app._sms_window, primeira)
        self.app._close_sms_window()
        self.assertIsNone(self.app._sms_window)
        self.app._close_sms_window()

    def test_sem_configuracao_mostra_ponte_desligada(self):
        self.app._refresh_sms_ui()
        self.app._update_sms_api()
        self.assertEqual(self.app.sms_api_var.get(), "Ponte desligada")
        self.assertEqual(self.app._sms_api_url(), "http://127.0.0.1:0")

    def test_texto_vazio_avisa_que_nao_ha_envios(self):
        self.app.sms_text.configure(state=tk.NORMAL)
        self.app._set_sms_text([])
        self.assertIn("Nenhum envio registrado.", self.app.sms_text.get("1.0", "end"))

    def test_servidor_e_ponte_sobem_e_descem(self):
        config, bridge = self.usar_fakes()
        Servidor = servidor_falso()
        with mock.patch.object(app_module, "SmsHttpServer", Servidor), mock.patch.object(
            app_module, "lan_ip", return_value="192.168.0.5"
        ):
            self.app._start_sms_services()
        self.assertIsNotNone(self.app.sms_server)
        self.assertEqual(bridge.started, 1)
        self.assertEqual(bridge.base_url, "http://192.168.0.5:8788")
        self.assertEqual(self.app.sms_token_var.get(), "token-fake")
        self.assertIn("/api/sms", self.app.sms_api_var.get())
        self.assertTrue(any("Servidor local de SMS ativo na porta 8788" in l for l in self.app._events_backlog))

        self.app._stop_sms_services()
        self.assertIsNone(self.app.sms_server)
        self.assertEqual(bridge.stopped, 1)
        self.assertEqual(bridge.base_url, "")
        self.assertEqual(self.app.sms_api_var.get(), "Servidor local desligado")

    def test_porta_ocupada_avisa_sem_derrubar_o_painel(self):
        config, bridge = self.usar_fakes()
        Servidor = servidor_falso(erro=OSError("porta ocupada"))
        with mock.patch.object(app_module, "SmsHttpServer", Servidor):
            self.app._start_sms_services()
        self.assertIsNone(self.app.sms_server)
        self.assertTrue(any("Nao foi possivel abrir a porta 8788" in l for l in self.app._system_backlog))

    def test_liga_e_desliga_a_ponte(self):
        config, bridge = self.usar_fakes(enabled=False)
        self.app.sms_enabled_var.set(True)
        Servidor = servidor_falso()
        with mock.patch.object(app_module, "SmsHttpServer", Servidor), mock.patch.object(
            app_module, "lan_ip", return_value="127.0.0.1"
        ):
            self.app._on_sms_enabled()
        self.assertTrue(config.enabled)
        self.assertEqual(config.saved, 1)
        self.assertEqual(bridge.started, 1)
        self.assertTrue(any("Ponte de SMS ligada." in l for l in self.app._events_backlog))

        self.app.sms_enabled_var.set(False)
        self.app._on_sms_enabled()
        self.assertFalse(config.enabled)
        self.assertEqual(bridge.stopped, 1)
        self.assertTrue(any("Ponte de SMS desligada." in l for l in self.app._events_backlog))

    def test_procurar_celular_encontra_e_nao_encontra(self):
        _, bridge = self.usar_fakes()
        with mock.patch.object(self.app, "_refresh_sms_ui"):
            self.app._find_phone_worker()
            self.pump()
            self.assertIn("192.168.0.9", self.app.sms_status_var.get())

            bridge.phone_result = {"found": False}
            self.app._find_phone_worker()
            self.pump()
            self.assertIn("nao encontrado", self.app.sms_status_var.get())

            with mock.patch.object(bridge, "refresh_phone", side_effect=RuntimeError("rede")):
                self.app._find_phone_worker()
            self.pump()
            self.assertIn("nao encontrado", self.app.sms_status_var.get())

    def test_procurar_sem_ponte_avisa(self):
        with mock.patch.object(app_module.messagebox, "showinfo") as aviso:
            self.app._on_find_phone()
        aviso.assert_called_once()
        self.usar_fakes(enabled=False)
        with mock.patch.object(app_module.messagebox, "showinfo") as aviso:
            self.app._on_find_phone()
        aviso.assert_called_once()

    def test_pareamento_exige_servidor(self):
        with mock.patch.object(app_module.messagebox, "showinfo") as aviso:
            self.app._on_show_qr()
        aviso.assert_called_once()

    def test_qr_pareia_e_fecha(self):
        self.usar_fakes()
        self.app.sms_server = SimpleNamespace(port=8788)
        self.app._on_show_qr()
        self.pump()
        self.app._sms_qr_window.withdraw()
        self.assertIsNotNone(self.app._sms_qr_window)
        self.assertIsNotNone(self.app._sms_qr_photo)
        self.assertTrue(any("QR de pareamento exibido." in l for l in self.app._events_backlog))
        instrucoes = self.app.sms_qr_instrucoes_var.get()
        for termo in (
            "No celular, abra o Gasparzinho",
            "Aponte para o codigo abaixo",
            "Sem o Gasparzinho instalado e pareado",
        ):
            self.assertIn(termo, instrucoes)
        primeira = self.app._sms_qr_window
        self.app._on_show_qr()
        self.pump()
        self.assertIs(self.app._sms_qr_window, primeira)
        self.app._close_qr_window()
        self.assertIsNone(self.app._sms_qr_window)

    def test_qr_com_erro_mostra_texto_no_lugar_da_imagem(self):
        self.usar_fakes()
        self.app.sms_server = SimpleNamespace(port=8788)
        with mock.patch.object(app_module, "make_qr", side_effect=RuntimeError("sem qrcode")):
            self.app._on_show_qr()
            self.pump()
        self.assertIn("Nao foi possivel gerar o QR", self.app._sms_qr_image_label.cget("text"))

    def test_a_janela_do_qr_se_torna_com_o_titulo_do_pareamento(self):
        """O titulo e a primeira palavra que o lojista le antes de apontar a camera."""
        self.usar_fakes()
        self.app.sms_server = SimpleNamespace(port=8788)
        self.app._on_show_qr()
        self.pump()
        self.assertEqual("Parear celular", self.app._sms_qr_window.title(), "titulo da janela do QR")

    def test_o_prazo_do_qr_na_tela_e_o_prazo_que_o_codigo_cobra(self):
        """Tela e token tem de dizer o mesmo prazo: os dois lados falham se um deles mudar."""
        self.usar_fakes()
        self.app.sms_server = SimpleNamespace(port=8788)
        self.app._on_show_qr()
        self.pump()
        esperado = f"O codigo vale por {SETUP_TTL_SECONDS // 60} minutos."
        self.assertIn(esperado, textos_de_rotulos(self.app._sms_qr_window), "o prazo escrito na tela")
        self.assertEqual(15 * 60, SETUP_TTL_SECONDS, "o pareamento foi combinado em quinze minutos")

    def test_envio_de_teste(self):
        config, bridge = self.usar_fakes()
        self.app.sms_number_var.set("11999999999")
        with mock.patch.object(bridge, "enqueue", return_value=SimpleNamespace(id="abcdef1234567890")) as enfileirar:
            self.app._on_test_send()
        enfileirar.assert_called_once_with("11999999999", self.app.sms_message_var.get(), manual=True)
        self.assertTrue(any("Teste de SMS enfileirado (abcdef12)" in l for l in self.app._events_backlog))

        bridge.enqueue_error = app_module.InvalidMessage("numero invalido")
        with mock.patch.object(app_module.messagebox, "showwarning") as aviso:
            self.app._on_test_send()
        aviso.assert_called_once()

        bridge.enqueue_error = RuntimeError("inesperado")
        with mock.patch.object(app_module.messagebox, "showerror") as erro:
            self.app._on_test_send()
        erro.assert_called_once()

    def test_envio_sem_ponte_ou_desligada_avisa(self):
        with mock.patch.object(app_module.messagebox, "showinfo") as aviso:
            self.app._on_test_send()
        aviso.assert_called_once()
        self.usar_fakes(enabled=False)
        with mock.patch.object(app_module.messagebox, "showinfo") as aviso:
            self.app._on_test_send()
        aviso.assert_called_once()

    def test_pedido_de_teste_nao_enfileira_com_o_celular_cedido(self):
        """O botão da 1.7 obedece à reserva: enfileirar no motorista parado diria "enviado" à toa.

        Amarra três pontas ao mesmo tempo: o pedido de teste não chega ao bridge, o
        aviso diz o motivo e onde desligar a barra, e o log registra a recusa.
        """
        _, bridge = self.usar_fakes()
        self.app.messaging_config = MessagingConfig(enabled=True, transports={"PDV": MEIO_CELULAR})
        self.assertTrue(self.app._motivo_celular_reservado(), "a reserva tem de estar de pé no teste")
        with mock.patch.object(app_module.messagebox, "showwarning") as aviso:
            self.app._on_test_send()
        self.assertEqual([], bridge.enviados)
        self.assertFalse(any("enfileirado" in l for l in self.app._events_backlog))
        texto = aviso.call_args[0][1]
        self.assertIn("barra 2.0", texto)
        self.assertIn("Mensagens pelo computador", texto, "o aviso aponta o quadro onde desligar")
        self.assertTrue(
            any("Teste de SMS" in linha and "nao enviado" in linha for linha in self.app._events_backlog)
        )

    def test_pedido_de_teste_livre_quando_o_celular_nesta_fora_do_meio(self):
        """A reserva só morde com o celular pelo Wi-Fi: escolhendo o e-mail, a 1.7 segue de pé.

        A outra metade da regra, medida no mesmo fake que registra o enqueue: sem
        reserva o teste passa por aqui exatamente como passava antes da barra 2.0.
        """
        _, bridge = self.usar_fakes()
        self.app.messaging_config = MessagingConfig(enabled=True, transports={"PDV": EmailBridgeDriver.name})
        self.assertEqual("", self.app._motivo_celular_reservado())
        self.app.sms_number_var.set("11999999999")
        with mock.patch.object(app_module.messagebox, "showwarning") as aviso:
            self.app._on_test_send()
        aviso.assert_not_called()
        self.assertEqual([("11999999999", self.app.sms_message_var.get(), True)], bridge.enviados)
        self.assertTrue(any("Teste de SMS enfileirado" in l for l in self.app._events_backlog))

    def test_pedido_de_teste_com_campo_celular_vazio_diz_onde_digitar(self):
        """D1 do laudo: "numero ausente" e palavra de programa, nao de balcao.

        A frase tem de nomear o campo que existe na tela ("Celular") e dizer que nada
        entrou na fila. O contrato da ponte nao se mexe: quem chamar o enqueue com o
        campo vazio continua recebendo o InvalidMessage de sempre.
        """
        _, bridge = self.usar_fakes()
        self.app.sms_number_var.set("   ")
        with mock.patch.object(app_module.messagebox, "showwarning") as aviso:
            self.app._on_test_send()
        aviso.assert_called_once()
        texto = aviso.call_args[0][1]
        self.assertIn("Celular", texto, "a frase aponta o campo da tela")
        self.assertIn("numero", texto.lower())
        self.assertEqual([], bridge.enviados)
        self.assertTrue(any("nenhum numero digitado" in l for l in self.app._events_backlog))
        self.assertFalse(any("enfileirado" in l for l in self.app._events_backlog))

    def test_apagar_historico_pede_confirmacao(self):
        _, bridge = self.usar_fakes()
        with mock.patch.object(app_module.messagebox, "askyesno", return_value=False):
            self.app._on_sms_erase()
        self.assertEqual(bridge.erased, 0)
        with mock.patch.object(app_module.messagebox, "askyesno", return_value=True):
            self.app._on_sms_erase()
        self.assertEqual(bridge.erased, 1)
        self.assertEqual(self.app._sms_signature, ())

    def test_copiar_e_rotacionar_token(self):
        config, _ = self.usar_fakes()
        self.app._on_copy_token()
        self.assertEqual(self.root.clipboard_get(), "token-fake")
        self.app._on_rotate_token()
        self.assertEqual(config.rotated, 1)
        self.assertEqual(self.app.sms_token_var.get(), "token-rotacionado")
        self.assertTrue(any("Novo token da API gerado" in l for l in self.app._events_backlog))

    def test_copiar_token_com_falha_avisa(self):
        self.usar_fakes()
        with mock.patch.object(self.root, "clipboard_clear", side_effect=tk.TclError("sem area")):
            with mock.patch.object(app_module.messagebox, "showerror") as erro:
                self.app._on_copy_token()
        erro.assert_called_once()

    def test_status_da_ponte_por_estado(self):
        config, bridge = self.usar_fakes()
        self.app._refresh_sms_ui()
        self.assertEqual(self.app.sms_status_var.get(), "Celular ainda nao pareado")
        self.assertIn("fila 1", self.app.sms_detail_var.get())

        config.enabled = False
        self.app._refresh_sms_ui()
        self.assertEqual(self.app.sms_status_var.get(), "Ponte de SMS desligada")

        config.enabled = True
        bridge.phone_online = True
        bridge.phone_host = "192.168.0.9"
        self.app._refresh_sms_ui()
        self.assertIn("Celular conectado", self.app.sms_status_var.get())

        bridge.phone_online = False
        self.app._refresh_sms_ui()
        self.assertIn("sem resposta recente", self.app.sms_status_var.get())

    def test_detalhe_mostra_diagnostico_e_cifra(self):
        config, bridge = self.usar_fakes()
        config.last_diagnostic_at = 1_700_000_000
        config.last_diagnostic_sms_ok = True
        config.last_diagnostic_battery_ok = False
        bridge.e2e = {"required": True, "phone_key": "chave", "fingerprint": "1234567890"}
        self.app._refresh_sms_ui()
        detalhe = self.app.sms_detail_var.get()
        self.assertIn("pareado", detalhe)
        self.assertIn("SMS ok", detalhe)
        self.assertIn("bateria otimizada", detalhe)
        self.assertIn("cifrado ponta a ponta (12345678)", detalhe)
        bridge.e2e = {"required": True, "phone_key": ""}
        self.app._refresh_sms_ui()
        self.assertIn("sem chave do celular", self.app.sms_detail_var.get())

    def test_lista_de_envios_so_reescreve_quando_muda(self):
        _, bridge = self.usar_fakes()
        bridge.store.jobs = [
            SimpleNamespace(id="1", status="entregue", updated_at=1_700_000_000, confirmed=True, recipient_tag="abc12345", template="venda", actor=""),
            SimpleNamespace(id="2", status="falhou", updated_at=1_700_000_100, confirmed=False, recipient_tag="", template="", actor="manual"),
            SimpleNamespace(id="3", status="enviado", updated_at=1_700_000_200, confirmed=True, recipient_tag="def", template="", actor=""),
        ]
        with mock.patch.object(self.app, "_set_sms_text") as escrever:
            self.app._refresh_sms_ui()
            self.app._refresh_sms_ui()
        escrever.assert_called_once()
        linhas = escrever.call_args.args[0]
        self.assertEqual(len(linhas), 3)
        self.assertIn("ok", linhas[0])
        self.assertIn("abc12345", linhas[0])
        self.assertIn("!", linhas[1])
        self.assertIn("+", linhas[2])

    def test_diagnostico_do_celular_pareado(self):
        self.usar_fakes()
        self.app._on_sms_diagnostic({"sms_ok": True, "battery_ok": True})
        self.pump()
        self.assertTrue(any("Celular pareado: SMS ok; bateria ok." in l for l in self.app._events_backlog))
        self.app._on_sms_log("fila andou")
        self.assertTrue(any("SMS: fila andou" in l for l in self.app._events_backlog))

    def test_relogio_do_sms_para_ao_fechar(self):
        self.app.closing = True
        self.app._sms_tick()
        self.assertIsNone(self.app._sms_poll_job)
        self.app.closing = False
        with mock.patch.object(self.app, "_refresh_sms_ui") as atualizar:
            self.app._sms_tick()
        atualizar.assert_called_once()
        self.assertIsNotNone(self.app._sms_poll_job)
        self._cancelar_timers()

    def test_construcao_inicial_com_ponte_desligada(self):
        config = FakeSmsConfig(enabled=False)
        with mock.patch.object(app_module, "load_sms_config", return_value=config):
            self.app._init_sms()
        self.assertIsNotNone(self.app.sms_config)
        self.assertIsNotNone(self.app.sms_bridge)
        self.assertIsNone(self.app.sms_server)
        self.assertIsNotNone(self.app._sms_poll_job)
        self._cancelar_timers()

    def test_construcao_inicial_com_erro_avisa(self):
        with mock.patch.object(app_module, "load_sms_config", side_effect=RuntimeError("config quebrada")):
            self.app._init_sms()
        self.assertTrue(any("Ponte de SMS indisponivel: config quebrada" in l for l in self.app._system_backlog))

    def test_janela_avisa_quando_a_ponte_nao_esta_disponivel(self):
        with mock.patch.object(app_module, "SMS_AVAILABLE", False), mock.patch.object(
            app_module, "SMS_IMPORT_ERROR", "sem modulo"
        ):
            self.app._build_sms_window(tk.Toplevel(self.root))
        self.assertIn("indisponivel", self.app.sms_status_var.get())
        self.assertIn("sem modulo", self.app.sms_detail_var.get())


class BarraMensagens20Tests(PainelBase):
    """O painel so liga a barra 2.0 quando o arquivo manda - e ai o celular e dela.

    A regra de convivencia (Onda B6-A, decisao do dono em 21/11/2026): com
    ``messaging.enabled`` verdadeiro e alguma origem escolhendo ``android_lan``, a
    ponte de SMS da 1.7 cede a porta 49998. Com o motor desligado - o padrao - a 1.7
    faz exatamente o que sempre fez.
    """

    def setUp(self):
        super().setUp()
        ServicoMensagensFalso.criados = []
        self.abrir_painel_sms()

    def usar_ponte(self, enabled=True):
        self.app.sms_config = FakeSmsConfig(enabled=enabled)
        self.app.sms_bridge = FakeBridge()
        return self.app.sms_config, self.app.sms_bridge

    def ligar_o_motor(self, config):
        """Rel o arquivo e liga, com o servico falso contando os passos."""
        with mock.patch.object(app_module, "load_messaging_config", return_value=config), mock.patch.object(
            app_module, "MessagingService", ServicoMensagensFalso
        ):
            self.app._init_messaging()
        return self.app.messaging_service

    def subir_a_1_7(self):
        Servidor = servidor_falso()
        with mock.patch.object(app_module, "SmsHttpServer", Servidor), mock.patch.object(
            app_module, "lan_ip", return_value="192.168.0.5"
        ):
            self.app._start_sms_services()

    def test_sem_arquivo_da_barra_o_gaspar_continua_a_17(self):
        self.app._init_messaging()
        self.assertIsNotNone(self.app.messaging_config)
        self.assertFalse(self.app.messaging_config.enabled)
        self.assertIsNone(self.app.messaging_service)
        self.assertEqual("", self.app._motivo_celular_reservado())

    def test_motor_desligado_no_arquivo_nem_constroi_o_servico(self):
        servico = self.ligar_o_motor(MessagingConfig(enabled=False, transports={"PDV": MEIO_CELULAR}))
        self.assertIsNone(servico)
        self.assertEqual([], ServicoMensagensFalso.criados)

    def test_motor_ligado_no_arquivo_sobe_a_barra(self):
        servico = self.ligar_o_motor(MessagingConfig(enabled=True))
        self.assertIsNotNone(servico)
        self.assertEqual(1, servico.iniciado)
        self.assertIs(servico, self.app.messaging_service)

    def test_arquivo_quebrado_avisa_sem_derrubar_o_painel(self):
        with mock.patch.object(app_module, "load_messaging_config", side_effect=RuntimeError("config quebrada")):
            self.app._init_messaging()
        self.assertIsNone(self.app.messaging_service)
        self.assertTrue(
            any("Barra de mensagens indisponivel: config quebrada" in l for l in self.app._system_backlog)
        )

    def test_dependencia_ausente_do_motor_avisa_e_nao_tenta_nada(self):
        with mock.patch.object(app_module, "MESSAGING_AVAILABLE", False), mock.patch.object(
            app_module, "MESSAGING_IMPORT_ERROR", "sem modulo"
        ):
            self.app._init_messaging()
            self.assertEqual("", self.app._motivo_celular_reservado())
        self.assertTrue(
            any("Barra de mensagens indisponivel: sem modulo" in l for l in self.app._system_backlog)
        )

    def test_motor_desligado_deixa_a_ponte_1_7_usar_o_celular(self):
        _, ponte = self.usar_ponte()
        self.app.messaging_config = MessagingConfig(enabled=False, transports={"PDV": MEIO_CELULAR})
        self.subir_a_1_7()
        self.assertEqual(1, ponte.started)
        self.assertIsNotNone(self.app.sms_server)
        self.assertIn("/api/sms", self.app.sms_api_var.get())

    def test_meio_de_email_nao_tira_o_celular_da_ponte_1_7(self):
        _, ponte = self.usar_ponte()
        self.app.messaging_config = MessagingConfig(
            enabled=True, transports={"PDV": EmailBridgeDriver.name, "HUB": EmailBridgeDriver.name}
        )
        self.subir_a_1_7()
        self.assertEqual(1, ponte.started)
        self.assertIsNotNone(self.app.sms_server)

    def test_motor_no_celular_segura_a_49998_e_a_1_7_cede(self):
        _, ponte = self.usar_ponte()
        self.app.messaging_config = MessagingConfig(enabled=True, transports={"HUB": MEIO_CELULAR})
        self.subir_a_1_7()
        self.assertEqual(0, ponte.started)
        self.assertTrue(any("cede a porta 49998" in l for l in self.app._events_backlog))
        self.assertIn("cede a porta 49998", self.app.sms_api_var.get())
        self.assertIn("HUB", self.app.sms_api_var.get())

    def test_a_porta_do_comprovante_fica_de_pe_com_o_celular_cedido(self):
        """Ceder o celular nao e fechar a porta: e pela 8766 que o recibo volta para casa."""
        _, ponte = self.usar_ponte()
        self.app.messaging_config = MessagingConfig(enabled=True, transports={"HUB": MEIO_CELULAR})
        self.subir_a_1_7()
        self.assertEqual(0, ponte.started)
        self.assertIsNotNone(self.app.sms_server)
        self.assertEqual(1, self.app.sms_server.iniciado)
        self.assertIsNotNone(self.app.sms_server.send_blocker)
        self.assertIsNone(
            self.app.sms_server.on_receipt, "sem barra 2.0 subida, ainda nao ha para quem entregar"
        )

    def test_a_volta_do_celular_entregue_pelo_painel_chega_na_barra_2_0(self):
        _, ponte = self.usar_ponte()
        self.subir_a_1_7()
        with mock.patch.object(app_module, "MessagingService", ServicoMensagensFalso):
            self.app.messaging_config = MessagingConfig(enabled=True, transports={"PDV": MEIO_CELULAR})
            self.app._start_messaging()
        self.app.sms_server.on_receipt("RECIBO-CIFRADO")
        self.assertEqual(["RECIBO-CIFRADO"], self.app.messaging_service.comprovantes)

    def test_a_reserva_aponta_o_produto_para_o_contrato_local(self):
        self.usar_ponte()
        self.subir_a_1_7()
        self.assertEqual("", self.app._motivo_de_envio_cedido())
        with mock.patch.object(app_module, "MessagingService", ServicoMensagensFalso):
            self.app.messaging_config = MessagingConfig(enabled=True, transports={"PDV": MEIO_CELULAR})
            self.app._start_messaging()
        motivo = self.app._motivo_de_envio_cedido()
        self.assertIn("barra de mensagens 2.0", motivo)
        self.assertIn("http://127.0.0.1:8767/v2/messages", motivo)

    def test_o_token_do_pdv_continua_visivel_quando_a_1_7_cede_o_celular(self):
        self.usar_ponte()
        self.app.messaging_config = MessagingConfig(enabled=True, transports={"PDV": MEIO_CELULAR})
        self.subir_a_1_7()
        self.assertEqual("token-fake", self.app.sms_token_var.get())

    def test_motor_que_sobe_depois_pede_o_celular_de_volta(self):
        _, ponte = self.usar_ponte()
        self.subir_a_1_7()
        self.assertEqual(1, ponte.started)
        self.assertIsNotNone(self.app.sms_server)
        with mock.patch.object(app_module, "MessagingService", ServicoMensagensFalso):
            self.app.messaging_config = MessagingConfig(enabled=True, transports={"PDV": MEIO_CELULAR})
            self.app._start_messaging()
        self.assertEqual(1, ponte.stopped)
        # a porta nao caiu: passou a encaminhar o recibo para a fila nova
        self.assertIsNotNone(self.app.sms_server)
        self.assertEqual(
            self.app.messaging_service.registrar_comprovante, self.app.sms_server.on_receipt
        )
        self.assertTrue(any("cede a porta 49998" in l for l in self.app._events_backlog))

    def test_ligar_a_ponte_no_painel_com_celular_reservado_avisa_o_lojista(self):
        config, ponte = self.usar_ponte(enabled=False)
        self.app.messaging_config = MessagingConfig(enabled=True, transports={"PDV": MEIO_CELULAR})
        self.app.sms_enabled_var.set(True)
        Servidor = servidor_falso()
        with mock.patch.object(app_module, "SmsHttpServer", Servidor):
            self.app._on_sms_enabled()
        self.assertTrue(config.enabled)
        self.assertEqual(1, config.saved)
        self.assertEqual(0, ponte.started)
        self.assertEqual(1, len(Servidor.instancias))
        self.assertIsNotNone(self.app.sms_server)
        self.assertIsNotNone(self.app.sms_server.send_blocker)
        eventos = self.app._events_backlog
        self.assertTrue(any("Ponte de SMS ligada." in l for l in eventos))
        self.assertTrue(any("cede a porta 49998" in l for l in eventos))

    def test_fechar_a_barra_duas_vezes_nao_estoura(self):
        servico = self.ligar_o_motor(MessagingConfig(enabled=True))
        self.app._stop_messaging()
        self.app._stop_messaging()
        self.assertEqual(1, servico.fechado)
        self.assertIsNone(self.app.messaging_service)


class TelaDaBarraTests(PainelBase):
    """A tela do lojista na aba Celular / SMS (Onda B6-6): escolher, guardar, conferir.

    O que aqui se amarra: a tela repete o que o arquivo diz, troca um programa sem
    tocar no outro, nao finge que salvou quando o disco recusou, sela a senha antes
    de escrever e pergunta o acesso sem enviar nada a ninguem. Rede de verdade: zero.
    """

    def setUp(self):
        super().setUp()
        ServicoMensagensFalso.criados = []
        for patch in (
            mock.patch.object(app_module, "MessagingService", ServicoMensagensFalso),
            # o endereco da casa sai de um soquete de verdade: aqui e uma constante
            mock.patch.object(app_module, "lan_ip", return_value="192.168.0.5"),
            # nem a barra desligada deixa a 1.7 abrir porta dentro de um teste
            mock.patch.object(app_module, "SmsHttpServer", servidor_falso()),
        ):
            patch.start()
            self.addCleanup(patch.stop)
        self.ponte = FakeBridge()
        self.app.sms_bridge = self.ponte
        self.app.sms_config = FakeSmsConfig(enabled=True)
        self.arquivo = data_dir() / "messaging.json"
        self.abrir_painel_sms()

    def gravar_e_ler(self, **corpo) -> MessagingConfig:
        """Escreve o arquivo da barra na pasta temporaria e faz o painel rele-lo."""
        dados = {"enabled": False, "transports": {}, "transport_settings": {}}
        dados.update(corpo)
        self.arquivo.write_text(json.dumps(dados), encoding="utf-8")
        self.app._init_messaging()
        return self.app.messaging_config

    def no_arquivo(self) -> dict:
        return json.loads(self.arquivo.read_text(encoding="utf-8"))

    def subir_a_1_7(self):
        self.app._start_sms_services()

    def abrir_ajustes(self) -> dict:
        self.app._open_meios_window()
        self.pump()
        return self.app._meio_campos

    def conferir_acesso(self) -> None:
        """Aperta o botao com a thread rodando na hora: o teste nao espera agulha."""
        with mock.patch.object(app_module, "threading", SimpleNamespace(Thread=ExecucaoDireta)):
            self.app._on_testar_acesso()
        self.pump()

    # ------------------------------------------------------------- o que a tela diz

    def test_a_tela_repete_o_que_o_arquivo_diz(self):
        self.gravar_e_ler(enabled=True, transports={"PDV": MEIO_CELULAR})
        self.assertTrue(self.app.msg_enabled_var.get())
        self.assertEqual(app_module._rotulo_meio(MEIO_CELULAR), self.app.msg_meio_var["PDV"].get())
        self.assertEqual(app_module._rotulo_meio(""), self.app.msg_meio_var["HUB"].get())
        self.assertIn("CaraCore Hub nao envia mensagens", self.app.msg_status_var["HUB"].get())
        self.assertIn("ainda nao esta pronto", self.app.msg_status_var["PDV"].get())
        self.assertIn("a ponte antiga esta cedida", self.app.msg_status_var["PDV"].get())

    def test_a_barra_desligada_avisa_que_nada_sai(self):
        self.gravar_e_ler(enabled=False, transports={"PDV": MEIO_CELULAR})
        self.assertIn("a barra esta desligada, nada sai", self.app.msg_status_var["PDV"].get())
        self.gravar_e_ler(enabled=True, transports={"PDV": MEIO_CELULAR})
        servico = self.app.messaging_service
        servico.registry = RegistroFalso(saude={"PDV": Health(True, "", "android-lan")})
        self.app._refresh_messaging_ui()
        self.assertIn("pronto para enviar - android-lan", self.app.msg_status_var["PDV"].get())

    def test_avisa_quando_ha_segredo_por_origem_sem_o_segredo_comum(self):
        """O celular sela o comprovante com a chave comum: sem ela, a entrega fica em duvida."""
        self.gravar_e_ler(
            enabled=False,
            transport_settings={
                MEIO_CELULAR: {
                    "segredos_por_origem_sealed": {"PDV": "selo-pdv", "HUB": "selo-hub"}
                }
            },
        )
        aviso = self.app.msg_alerta_var.get()
        self.assertIn("segredo comum do celular esta vazio", aviso)
        self.assertIn("CaraCore PDV", aviso)
        self.assertIn("CaraCore Hub", aviso)
        self.assertIn("comprovante", aviso)
        self.assertIn("a entrega fica em duvida", aviso)
        self.assertNotIn("aguardando", aviso, "a mensagem sai; quem espera confirmacao e o estado")
        # com a chave comum guardada, o aviso some
        self.gravar_e_ler(
            enabled=False,
            transport_settings={
                MEIO_CELULAR: {
                    "segredo_sealed": "selo-comum",
                    "segredos_por_origem_sealed": {"PDV": "selo-pdv"},
                }
            },
        )
        self.assertEqual("", self.app.msg_alerta_var.get())

    def test_a_tela_nao_oferece_o_canal_que_nao_tem_codigo(self):
        self.assertEqual(
            ["", MEIO_CELULAR, "loopback", EmailBridgeDriver.name], app_module._canais_da_tela()
        )
        self.assertNotIn("usb_modem", app_module.MEIO_APELIDO)

    def test_o_canal_que_a_tela_nao_conhece_nao_e_reescrito(self):
        """Um nome tecnico no arquivo aparece sem maquiagem e sai intacto da troca."""
        self.gravar_e_ler(enabled=False, transports={"PDV": "usb_modem"})
        self.assertEqual("usb_modem", self.app.msg_meio_var["PDV"].get())
        self.app._on_meio_change("PDV")
        self.assertEqual({"PDV": "usb_modem"}, self.no_arquivo()["transports"])

    def test_escolher_o_canal_grava_e_nao_mexe_no_vizinho(self):
        config = self.gravar_e_ler(enabled=True, transports={"HUB": EmailBridgeDriver.name})
        self.app.msg_meio_var["PDV"].set(app_module._rotulo_meio(MEIO_CELULAR))
        self.app._on_meio_change("PDV")
        self.assertEqual(MEIO_CELULAR, config.transport_for("PDV"))
        self.assertEqual(EmailBridgeDriver.name, config.transport_for("HUB"))
        self.assertEqual(
            {"PDV": MEIO_CELULAR, "HUB": EmailBridgeDriver.name}, self.no_arquivo()["transports"]
        )
        eventos = self.app._events_backlog
        self.assertTrue(any("CaraCore PDV passa a enviar por Celular pela rede da loja" in l for l in eventos))

    def test_tirar_o_canal_de_um_programa_para_de_enviar_por_ele(self):
        config = self.gravar_e_ler(enabled=True, transports={"PDV": MEIO_CELULAR, "HUB": MEIO_CELULAR})
        self.app.msg_meio_var["PDV"].set(app_module._rotulo_meio(""))
        self.app._on_meio_change("PDV")
        self.assertEqual("", config.transport_for("PDV"))
        self.assertEqual({"HUB": MEIO_CELULAR}, self.no_arquivo()["transports"])
        self.assertIn("CaraCore PDV nao envia mensagens", self.app.msg_status_var["PDV"].get())
        # o celular continua reservado: ainda ha um programa usando-o
        self.assertIn("a ponte antiga esta cedida", self.app.msg_status_var["HUB"].get())

    def test_as_frentes_reservadas_aparecem_sem_canal_e_nao_trocam(self):
        """Ink e CSO existem no contrato, mas ainda nao participam nesta versao."""
        self.gravar_e_ler(enabled=True, transports={"INK": MEIO_CELULAR, "CSO": "loopback"})
        self.assertEqual(["CSO", "HUB", "INK", "PDV"], sorted(self.app.msg_meio_var))
        self.assertEqual(app_module._rotulo_meio(""), self.app.msg_meio_var["INK"].get())
        self.assertEqual(app_module._rotulo_meio(""), self.app.msg_meio_var["CSO"].get())
        self.assertIn("Ink Agenda ainda nao participa", self.app.msg_status_var["INK"].get())
        self.assertIn("CaraCore CSO ainda nao participa", self.app.msg_status_var["CSO"].get())
        # a tentativa de escolher canal nao grava nada e a linha volta ao "sem canal"
        self.app.msg_meio_var["CSO"].set(app_module._rotulo_meio("loopback"))
        self.app._on_meio_change("CSO")
        self.assertEqual(app_module._rotulo_meio(""), self.app.msg_meio_var["CSO"].get())
        self.assertEqual(
            {"INK": MEIO_CELULAR, "CSO": "loopback"}, self.no_arquivo()["transports"]
        )

    def test_ligar_a_barra_pelo_painel_sobe_o_motor_e_grava(self):
        config = self.gravar_e_ler(enabled=False)
        self.app.msg_enabled_var.set(True)
        self.app._on_messaging_enabled()
        self.assertTrue(config.enabled)
        self.assertTrue(self.no_arquivo()["enabled"])
        self.assertIsNotNone(self.app.messaging_service)
        self.assertTrue(any("Barra de mensagens 2.0 ligada." in l for l in self.app._events_backlog))

    def test_desligar_a_barra_devolve_o_celular_a_ponte_1_7(self):
        self.subir_a_1_7()
        self.assertEqual(1, self.ponte.started)
        self.gravar_e_ler(enabled=True, transports={"PDV": MEIO_CELULAR})
        self.assertEqual("", self.ponte.base_url, "com a barra em cima do celular, a 1.7 nao envia")
        motor = self.app.messaging_service
        self.app.msg_enabled_var.set(False)
        self.app._on_messaging_enabled()
        self.assertEqual(1, motor.fechado)
        self.assertIsNone(self.app.messaging_service)
        self.assertEqual(2, self.ponte.started, "a barra saiu de cima: o aparelho volta para a 1.7")
        self.assertIn("http://192.168.0.5:", self.ponte.base_url)
        self.assertFalse(self.no_arquivo()["enabled"])
        self.assertIsNone(self.app.sms_server.on_receipt, "a volta do celular voltou a ser da 1.7")

    def test_um_cambio_que_nao_e_o_celular_nao_reinicia_a_ponte_1_7(self):
        self.subir_a_1_7()
        self.gravar_e_ler(enabled=True, transports={"PDV": EmailBridgeDriver.name})
        self.assertEqual(1, self.ponte.started, "a 1.7 ja estava de pe com o celular: ninguem a tocou")
        self.app.msg_meio_var["HUB"].set(app_module._rotulo_meio("loopback"))
        self.app._on_meio_change("HUB")
        self.assertEqual(1, self.ponte.started)

    def test_arquivo_que_nao_deixa_escrever_nao_finge_que_mudou(self):
        config = self.gravar_e_ler(enabled=False, transports={"PDV": MEIO_CELULAR})
        with mock.patch.object(MessagingConfig, "save", side_effect=OSError("disco cheio")):
            self.app.msg_enabled_var.set(True)
            self.app._on_messaging_enabled()
        self.assertFalse(config.enabled, "o que nao foi para o disco nao pode ficar na memoria")
        self.assertFalse(self.app.msg_enabled_var.get())
        self.assertIsNone(self.app.messaging_service)
        self.assertTrue(
            any("Nao foi possivel salvar a barra de mensagens" in l for l in self.app._system_backlog)
        )

    def test_troca_que_nao_consegue_salvar_volta_atras(self):
        config = self.gravar_e_ler(enabled=False, transports={"PDV": EmailBridgeDriver.name})
        self.app.msg_meio_var["PDV"].set(app_module._rotulo_meio(MEIO_CELULAR))
        with mock.patch.object(MessagingConfig, "save", side_effect=OSError("protegido")):
            self.app._on_meio_change("PDV")
        self.assertEqual(EmailBridgeDriver.name, config.transport_for("PDV"))
        self.assertEqual(
            app_module._rotulo_meio(EmailBridgeDriver.name), self.app.msg_meio_var["PDV"].get()
        )

    def test_a_janela_de_ajustes_que_nao_consegue_salvar_volta_atras(self):
        """O que o disco recusou não pode continuar na memória: a tela releria um canal salvo.

        A janela de ajustes tinha o rollback só na palavra. Aqui se amarra o bloco em
        memória, o que o log conta e o que fica na tela para o lojista tentar de novo.
        """
        config = self.gravar_e_ler(enabled=True, transports={"PDV": EmailBridgeDriver.name})
        campos = self.abrir_ajustes()[EmailBridgeDriver.name]
        campos["smtp_host"].set("smtp.usado-agora.test.invalid")
        with mock.patch.object(MessagingConfig, "save", side_effect=OSError("disco cheio")):
            self.app._salvar_meios()
        self.assertEqual({}, config.settings_for(EmailBridgeDriver.name), "a memória voltou ao antes")
        self.assertNotIn(EmailBridgeDriver.name, config.transport_settings)
        self.assertIsNotNone(self.app._meios_window, "a janela fica aberta para tentar de novo")
        self.assertEqual("smtp.usado-agora.test.invalid", campos["smtp_host"].get())
        self.assertFalse(any("Ajustes dos canais salvos" in l for l in self.app._events_backlog))
        self.assertTrue(
            any("Nao foi possivel salvar a barra" in l for l in self.app._system_backlog),
            "a recusa do disco tem de aparecer no registro",
        )

    def test_a_janela_devolve_o_mapa_inteiro_sem_inventar_canal(self):
        """Depois de um disco que recusa, a memória é o mapa de antes, chave por chave.

        O rollback não pode deixar para trás o bloco de um canal que ninguém escolheu:
        a fábrica percorre os citados, e um bloco órfão na memória monta caixa postal
        que o arquivo nunca aprovou.
        """
        selo = self.app._cofre_da_barra().seal("senha-de-antes")
        antes = {
            EmailBridgeDriver.name: {"user": "loja@loja.test.invalid", "password_sealed": selo},
            MEIO_CELULAR: {"segredo_sealed": "abc", "descobrir": True},
        }
        config = self.gravar_e_ler(
            enabled=True,
            transports={"PDV": EmailBridgeDriver.name},
            transport_settings={nome: dict(bloco) for nome, bloco in antes.items()},
        )
        mapa_de_antes = {nome: dict(bloco) for nome, bloco in config.transport_settings.items()}
        campos = self.abrir_ajustes()[EmailBridgeDriver.name]
        campos["smtp_host"].set("smtp.usado-agora.test.invalid")
        with mock.patch.object(MessagingConfig, "save", side_effect=OSError("disco cheio")):
            self.app._salvar_meios()
        self.assertEqual(mapa_de_antes, config.transport_settings)
        self.assertEqual(antes[MEIO_CELULAR], config.settings_for(MEIO_CELULAR))

    # ------------------------------------------------------- ajustes e segredo selado

    def test_a_senha_digitada_vai_selada_para_o_arquivo(self):
        config = self.gravar_e_ler(enabled=True, transports={"PDV": EmailBridgeDriver.name})
        campos = self.abrir_ajustes()[EmailBridgeDriver.name]
        self.assertEqual("", campos["password"].get(), "a senha nunca volta para a tela")
        campos["user"].set("loja@loja.test.invalid")
        campos["smtp_host"].set("smtp.test.invalid")
        campos["password"].set("senha-de-app-de-verdade")
        self.app._salvar_meios()
        bruto = self.arquivo.read_text(encoding="utf-8")
        self.assertNotIn("senha-de-app-de-verdade", bruto)
        bloco = json.loads(bruto)["transport_settings"][EmailBridgeDriver.name]
        cofre = self.app.messaging_service.vault
        self.assertEqual("senha-de-app-de-verdade", cofre.open(bloco["password_sealed"]))
        self.assertEqual("smtp.test.invalid", config.settings_for(EmailBridgeDriver.name)["smtp_host"])
        self.assertIsNone(self.app._meios_window, "salvar fecha a janela dos ajustes")

    def test_campo_em_branco_mantem_o_selo_e_o_arquivo_nao_perde_ajuste_fino(self):
        selo = self.app._cofre_da_barra().seal("senha-de-antes")
        guardado = {
            "enabled": True,
            "user": "loja@loja.test.invalid",
            "password_sealed": selo,
            "mailbox": "COMPRAS",
            "max_poll_messages": 7,
        }
        self.gravar_e_ler(
            enabled=True,
            transports={"PDV": EmailBridgeDriver.name},
            transport_settings={EmailBridgeDriver.name: dict(guardado)},
        )
        campos = self.abrir_ajustes()[EmailBridgeDriver.name]
        self.assertEqual("loja@loja.test.invalid", campos["user"].get())
        self.app._salvar_meios()
        bloco = self.no_arquivo()["transport_settings"][EmailBridgeDriver.name]
        self.assertEqual(selo, bloco["password_sealed"])
        self.assertEqual("COMPRAS", bloco["mailbox"], "o que a tela nao mostra nao e apagado")
        self.assertEqual(7, bloco["max_poll_messages"])

    def test_a_janela_nao_escreve_um_selo_vazio_para_o_campo_que_nunca_teve_senha(self):
        self.gravar_e_ler(enabled=True, transports={"PDV": EmailBridgeDriver.name})
        self.abrir_ajustes()
        self.app._salvar_meios()
        bloco = self.no_arquivo()["transport_settings"][EmailBridgeDriver.name]
        self.assertNotIn("password_sealed", bloco)
        self.assertNotIn("bridge_key_sealed", bloco)
        self.assertNotIn("bridge_keys_sealed", bloco)

    def test_o_painel_guarda_o_segredo_proprio_do_hub_sem_texto_claro(self):
        """O celular pareado por produto (PDV e Hub) fica utilizavel pela propria janela."""
        self.gravar_e_ler(enabled=True, transports={"PDV": MEIO_CELULAR, "HUB": MEIO_CELULAR})
        campos = self.abrir_ajustes()[MEIO_CELULAR]
        campos["segredo"].set("segredo-comum")
        campos["segredo_hub"].set("segredo-so-do-hub")
        self.app._salvar_meios()
        bruto = self.arquivo.read_text(encoding="utf-8")
        self.assertNotIn("segredo-so-do-hub", bruto)
        bloco = self.no_arquivo()["transport_settings"][MEIO_CELULAR]
        self.assertNotIn("segredos_por_origem", bloco, "o mapa aberto nunca vai para o disco")
        selo = bloco["segredos_por_origem_sealed"]["HUB"]
        cofre = Vault.load_or_create(data_dir() / MESSAGING_KEY_FILENAME)
        self.assertEqual("segredo-so-do-hub", cofre.open(selo))
        motorista = construir(MEIO_CELULAR, bloco, vault=cofre, home=data_dir())
        self.assertEqual("segredo-so-do-hub", motorista.settings.segredo_para("HUB"))
        self.assertEqual("segredo-comum", motorista.settings.segredo_para("PDV"))

    def test_o_painel_guarda_a_chave_da_ponte_propria_do_hub(self):
        """A caixa de e-mail tambem aceita a chave do Hub, mantendo a comum como reserva."""
        self.gravar_e_ler(enabled=True, transports={"HUB": EmailBridgeDriver.name})
        campos = self.abrir_ajustes()[EmailBridgeDriver.name]
        campos["bridge_key"].set("chave-comum")
        campos["bridge_key_hub"].set("chave-so-do-hub")
        self.app._salvar_meios()
        bruto = self.arquivo.read_text(encoding="utf-8")
        self.assertNotIn("chave-so-do-hub", bruto)
        bloco = self.no_arquivo()["transport_settings"][EmailBridgeDriver.name]
        self.assertNotIn("bridge_keys", bloco, "o mapa aberto nunca vai para o disco")
        cofre = Vault.load_or_create(data_dir() / MESSAGING_KEY_FILENAME)
        self.assertEqual("chave-so-do-hub", cofre.open(bloco["bridge_keys_sealed"]["HUB"]))
        motorista = construir(EmailBridgeDriver.name, bloco, vault=cofre, home=data_dir())
        self.assertEqual("chave-so-do-hub", cofre.open(motorista.settings.chave_selada_para("HUB")))
        self.assertEqual("chave-comum", cofre.open(motorista.settings.chave_selada_para("PDV")))

    def test_a_porta_em_branco_monta_o_canal_na_porta_do_motorista(self):
        """A janela escreve texto; o motorista converte. Porta em branco nao e porta quebrada."""
        self.gravar_e_ler(enabled=True, transports={"PDV": EmailBridgeDriver.name})
        campos = self.abrir_ajustes()[EmailBridgeDriver.name]
        campos["user"].set("loja@loja.test.invalid")
        campos["smtp_host"].set("smtp.test.invalid")
        self.app._salvar_meios()
        bloco = self.no_arquivo()["transport_settings"][EmailBridgeDriver.name]
        self.assertEqual("", bloco["smtp_port"], "em branco vai para o arquivo como em branco")
        cofre = Vault.load_or_create(data_dir() / MESSAGING_KEY_FILENAME)
        motorista = construir(EmailBridgeDriver.name, bloco, vault=cofre, home=data_dir())
        self.assertEqual(465, motorista.settings.smtp_port)

    def test_a_janela_preserva_o_que_so_o_motorista_sabe_ler(self):
        """Os padroes gravados pela janela sao os do proprio canal, nao os de uma caixa."""
        self.gravar_e_ler(enabled=True, transports={"PDV": MEIO_CELULAR})
        self.abrir_ajustes()
        self.app._salvar_meios()
        bloco = self.no_arquivo()["transport_settings"][MEIO_CELULAR]
        self.assertIs(True, bloco["descobrir"], "procurar o celular nasce ligado")
        self.assertIs(True, bloco["exigir_e2e"], "a exigencia de cifra nao se desliga sozinha")
        self.assertIs(False, bloco["ligada"])

    def test_o_endereco_de_volta_digitado_monta_o_motorista(self):
        """Sem endereco de volta o comprovante nao tem para onde voltar: a tela tem de ensinar.

        A janela escreve texto e a barra e o motorista que convertem - por isso o caso
        atravessa os tres: o que se digita, o que fica no arquivo e o que o canal monta.
        """
        self.gravar_e_ler(enabled=True, transports={"PDV": MEIO_CELULAR})
        campos = self.abrir_ajustes()[MEIO_CELULAR]
        self.assertEqual("", campos["base_url"].get(), "de fabrica ninguem ensina o endereco ao celular")
        campos["base_url"].set("http://192.168.0.9:8766/")
        self.app._salvar_meios()
        bloco = self.no_arquivo()["transport_settings"][MEIO_CELULAR]
        self.assertEqual("http://192.168.0.9:8766/", bloco["base_url"])
        cofre = Vault.load_or_create(data_dir() / MESSAGING_KEY_FILENAME)
        motorista = construir(MEIO_CELULAR, bloco, vault=cofre, home=data_dir())
        self.assertEqual("http://192.168.0.9:8766", motorista.settings.base_url)

    def test_a_janela_rele_o_endereco_de_volta_que_ja_esta_no_arquivo(self):
        """Abrir e fechar sem tocar nao pode apagar o endereco que outra pessoa gravou."""
        guardado = {"base_url": "http://192.168.0.9:8766", "descobrir": True}
        self.gravar_e_ler(
            enabled=True,
            transports={"PDV": MEIO_CELULAR},
            transport_settings={MEIO_CELULAR: dict(guardado)},
        )
        campos = self.abrir_ajustes()[MEIO_CELULAR]
        self.assertEqual("http://192.168.0.9:8766", campos["base_url"].get())
        self.app._salvar_meios()
        bloco = self.no_arquivo()["transport_settings"][MEIO_CELULAR]
        self.assertEqual("http://192.168.0.9:8766", bloco["base_url"])
        self.assertIs(True, bloco["descobrir"])

    def test_a_janela_ajustes_reaproveita_a_que_ja_esta_aberta(self):
        self.gravar_e_ler(enabled=True)
        self.abrir_ajustes()
        primeira = self.app._meios_window
        self.abrir_ajustes()
        self.assertIs(primeira, self.app._meios_window)
        self.app._close_meios_window()
        self.assertIsNone(self.app._meios_window)
        self.assertEqual({}, self.app._meio_campos)

    def test_sem_cofre_nao_se_gruda_a_senha_e_nada_muda(self):
        config = self.gravar_e_ler(enabled=True, transports={"PDV": EmailBridgeDriver.name})
        campos = self.abrir_ajustes()[EmailBridgeDriver.name]
        campos["password"].set("senha-que-nao-tem-onde-guardar")
        self.app.messaging_service.vault = None
        with mock.patch.object(app_module.messagebox, "showerror") as erro:
            self.app._salvar_meios()
        self.assertIn("Nada foi alterado", erro.call_args[0][1])
        self.assertEqual({}, config.settings_for(EmailBridgeDriver.name))
        self.assertIsNotNone(self.app._meios_window, "a janela fica aberta para o lojista tentar de novo")

    # ------------------------------------------------------------- testar o acesso

    def test_a_tela_conferre_o_acesso_pelo_motorista_vivo(self):
        celular = MotoristaSonda(MEIO_CELULAR, Health(True, "", "192.168.0.9:49998"))
        self.gravar_e_ler(enabled=True, transports={"PDV": MEIO_CELULAR, "HUB": MEIO_CELULAR})
        self.app.messaging_service.registry = RegistroFalso([celular])
        self.conferir_acesso()
        self.assertEqual(2, celular.chamadas, "as duas origens compartilham o mesmo celular")
        self.assertIn("Ultimo teste de acesso", self.app.msg_verificado_var.get())
        self.assertIn("acesso conferido (192.168.0.9:49998)", self.app.msg_verificado_var.get())
        eventos = self.app._events_backlog
        self.assertTrue(any("Teste de acesso PDV (Celular pela rede da loja)" in l for l in eventos))
        self.assertTrue(any("Teste de acesso HUB" in l for l in eventos))

    def test_a_tela_diz_quem_nao_atendeu(self):
        celular = MotoristaSonda(MEIO_CELULAR, Health(False, "o celular nao atendeu em 192.168.0.50:49998"))
        self.gravar_e_ler(enabled=True, transports={"PDV": MEIO_CELULAR})
        self.app.messaging_service.registry = RegistroFalso([celular])
        self.conferir_acesso()
        self.assertIn("sem acesso: o celular nao atendeu", self.app.msg_verificado_var.get())

    def test_a_sonda_que_estoura_nao_derruba_a_tela(self):
        celular = MotoristaSonda(MEIO_CELULAR, erro=RuntimeError("o motorista esqueceu um passo"))
        self.gravar_e_ler(enabled=True, transports={"PDV": MEIO_CELULAR})
        self.app.messaging_service.registry = RegistroFalso([celular])
        self.conferir_acesso()
        self.assertIn("a verificacao nao terminou: o motorista esqueceu um passo", self.app.msg_verificado_var.get())

    def test_a_sonda_monta_o_canal_do_arquivo_sem_ligar_o_motor(self):
        self.gravar_e_ler(enabled=False, transports={"PDV": "loopback"})
        self.conferir_acesso()
        self.assertIn("Ensaio neste computador", self.app.msg_verificado_var.get())
        self.assertIn("acesso conferido", self.app.msg_verificado_var.get())
        self.assertIsNone(self.app.messaging_service, "conferir o acesso nao liga a barra")

    def test_o_canal_que_nao_monta_diz_o_motivo_em_vez_de_sumir(self):
        self.gravar_e_ler(enabled=False, transports={"PDV": "usb_modem"})
        self.conferir_acesso()
        self.assertIn("nao deu para preparar o canal com os ajustes salvos", self.app.msg_verificado_var.get())
        self.assertTrue(
            any("nao montou para o teste" in l for l in self.app._system_backlog),
            "o motivo tecnico fica no registro, nao na tela do lojista",
        )

    def test_sem_canal_escolhido_a_tela_pede_escolha_primeiro(self):
        self.gravar_e_ler(enabled=True)
        with mock.patch.object(app_module.messagebox, "showinfo") as aviso:
            self.conferir_acesso()
        self.assertIn("Escolha primeiro", aviso.call_args[0][1])
        self.assertEqual({}, self.app._msg_sondas, "nada foi perguntado a ninguem")

    def test_o_primeiro_acesso_conferido_nao_aparece_antes_de_existir(self):
        self.gravar_e_ler(enabled=True, transports={"PDV": MEIO_CELULAR})
        self.assertIn("Nenhum teste de acesso ainda", self.app.msg_verificado_var.get())


@unittest.skipUnless(TEM_TELA, "Tk precisa de tela (no Linux a esteira usa xvfb)")
class AcessoDeProgramaTests(PainelBase):
    """A janela que emite, gira e revoga o acesso de um programa da loja (lacuna G-1/G8).

    O codigo da emissao existe desde a Alpha (``service.issue_credential``), mas nenhum
    caminho de produto chamava: o lojista nao tinha onde obter a credencial. O que aqui
    se amarra: abrir a janela nao emite nada; emitir exige a caixa marcada; as chaves
    aparecem so na tela e cobertas; girar pede decisao e derruba o par antigo; revogar
    tira do ar; fechar a janela esquece o texto sem desligar o acesso; com a barra
    desligada nenhuma porta se abre; com ela ligada quem emite e o cofre vivo da barra;
    a lista de programas nao depende mais de constante do codigo; e nenhum arquivo da
    casa fica com o texto das chaves.
    """

    def setUp(self):
        super().setUp()
        for patch in (
            mock.patch.object(app_module, "lan_ip", return_value="192.168.0.5"),
            # nem a barra desligada deixa a 1.7 abrir porta dentro de um teste
            mock.patch.object(app_module, "SmsHttpServer", servidor_falso()),
        ):
            patch.start()
            self.addCleanup(patch.stop)
        self.app.sms_bridge = FakeBridge()
        self.app.sms_config = FakeSmsConfig(enabled=True)
        self.arquivo = data_dir() / "messaging.json"
        self.gravar()
        self.abrir_painel_sms()

    def gravar(self, **corpo) -> MessagingConfig:
        dados = {"enabled": False, "transports": {}, "transport_settings": {}}
        dados.update(corpo)
        self.arquivo.write_text(json.dumps(dados), encoding="utf-8")
        self.app._init_messaging()
        return self.app.messaging_config

    def no_arquivo(self) -> dict:
        return json.loads(self.arquivo.read_text(encoding="utf-8"))

    def abrir_acesso(self) -> dict:
        self.app._abrir_janela_de_acesso()
        self.pump()
        return self.app._acesso_linhas

    def habilitar(self, origem: str) -> None:
        linhas = self.app._acesso_linhas[origem]
        linhas["confirmar"].set(True)
        self.app._liberar_botoes_de_acesso(origem)

    def criar(self, origem: str) -> None:
        """Marca a caixa e aperta o botao, como o lojista faz na frente da tela."""
        linhas = self.app._acesso_linhas[origem]
        self.assertEqual(0, int(linhas["criar"].instate(["disabled"])), "a caixa libera o botao")
        linhas["criar"].invoke()
        self.pump()

    def acrescentar(self, codigo: str) -> None:
        self.app._acesso_codigo_var.set(codigo)
        self.app._acrescentar_programa_de_acesso()
        self.pump()

    def cofre(self) -> CredentialVault:
        """Abre a fila de bancada por fora, para conferir o que o painel escreveu."""
        vault = Vault.load_or_create(data_dir() / MESSAGING_KEY_FILENAME)
        store = MessageStore(data_dir() / MESSAGING_DB_FILENAME, vault)
        self.addCleanup(store.close)
        return CredentialVault(store, vault)

    # ---------------------------------------------------------------- o que a janela faz

    def test_abrir_a_janela_nao_emite_nada(self):
        linhas = self.abrir_acesso()
        self.assertEqual({"PDV", "HUB", "INK", "CSO"}, set(linhas))
        self.assertEqual({}, self.app._acesso_pares)
        for origem in linhas:
            self.assertFalse(self.cofre().describe()[origem]["emitida_em"], f"{origem} nao foi criado")
        self.assertIn("ainda nao tem acesso criado", self.app._acesso_estado.get())

    def test_o_botao_nasce_desligado_e_a_janela_recusa_emitir_sem_a_caixa(self):
        self.abrir_acesso()
        self.assertEqual(1, int(self.app._acesso_linhas["PDV"]["criar"].instate(["disabled"])))
        with mock.patch.object(app_module.messagebox, "showinfo") as aviso:
            self.app._emitir_acesso("PDV")
        self.assertIn("Marque primeiro", aviso.call_args[0][1])
        self.assertEqual({}, self.app._acesso_pares)
        self.assertFalse(self.cofre().describe()["PDV"]["emitida_em"], "sem a caixa marcada nada e emitido")

    def test_criar_o_acesso_emite_o_par_que_a_barra_usa(self):
        self.abrir_acesso()
        self.habilitar("PDV")
        self.criar("PDV")
        par = self.app._acesso_pares["PDV"]
        self.assertTrue(par["token"] and par["secret"])
        self.assertEqual("PDV", self.cofre().resolve(par["token"]))
        self.assertEqual(par["secret"], self.cofre().secret_for("PDV"))
        self.assertIn("acesso criado em", self.app._acesso_estado.get())
        self.assertFalse(self.cofre().describe()["HUB"]["emitida_em"], "o vizinho nao foi tocado")

    def test_a_tela_mostra_as_chaves_cobertas_e_so_mostrar_as_descobre(self):
        self.abrir_acesso()
        self.habilitar("PDV")
        self.criar("PDV")
        par = self.app._acesso_pares["PDV"]
        for chave in ("token", "secret"):
            slot = self.app._acesso_linhas["PDV"][chave]
            self.assertEqual(par[chave], slot["texto"].get())
            self.assertEqual("*", str(slot["entrada"].cget("show")), f"{chave} aparece coberto")
            slot["mostrar"].set(True)
            self.app._mostrar_chave(slot["entrada"], slot["mostrar"])
            self.assertEqual("", str(slot["entrada"].cget("show")))
            slot["mostrar"].set(False)
            self.app._mostrar_chave(slot["entrada"], slot["mostrar"])
            self.assertEqual("*", str(slot["entrada"].cget("show")))

    def test_nem_os_arquivos_da_casa_nem_o_historico_guardam_o_texto_das_chaves(self):
        antes = self.arquivo.read_text(encoding="utf-8")
        self.abrir_acesso()
        self.habilitar("PDV")
        self.criar("PDV")
        par = self.app._acesso_pares["PDV"]
        sujos = [
            pasta.name
            for pasta in data_dir().iterdir()
            if pasta.is_file() and any(chave.encode("utf-8") in pasta.read_bytes() for chave in par.values())
        ]
        self.assertEqual([], sujos, "a fila so guarda o digesto do token e o segredo cifrado")
        self.assertEqual(antes, self.arquivo.read_text(encoding="utf-8"), "criar acesso nao toca no arquivo")
        historico = "\n".join(self.app._events_backlog) + "\n".join(self.app._system_backlog)
        for chave in par.values():
            self.assertNotIn(chave, historico)
        self.assertTrue(any("Acesso criado para CaraCore PDV" in l for l in self.app._events_backlog))

    def test_girar_pede_confirmacao_e_o_nao_mantem_o_par_antigo(self):
        self.abrir_acesso()
        self.habilitar("PDV")
        self.criar("PDV")
        velho = dict(self.app._acesso_pares["PDV"])
        self.habilitar("PDV")
        with mock.patch.object(app_module.messagebox, "askyesno", return_value=False) as pergunta:
            self.criar("PDV")
        self.assertEqual(1, pergunta.call_count, "trocar chave e decisao, nao efeito colateral")
        self.assertIn("para de funcionar", pergunta.call_args[0][1])
        self.assertEqual(velho, self.app._acesso_pares["PDV"], "negar nao emite nada")
        self.assertEqual("PDV", self.cofre().resolve(velho["token"]))
        self.assertIn("Nenhuma chave foi criada", self.app._acesso_estado.get())

    def test_girar_com_confirmacao_derruba_o_par_antigo(self):
        self.abrir_acesso()
        self.habilitar("PDV")
        self.criar("PDV")
        velho = dict(self.app._acesso_pares["PDV"])
        self.habilitar("PDV")
        with mock.patch.object(app_module.messagebox, "askyesno", return_value=True):
            self.criar("PDV")
        novo = self.app._acesso_pares["PDV"]
        self.assertNotEqual(velho["token"], novo["token"])
        self.assertIsNone(self.cofre().resolve(velho["token"]), "o par antigo para de servir")
        self.assertEqual("PDV", self.cofre().resolve(novo["token"]))
        self.assertTrue(self.cofre().describe()["PDV"]["girada_em"], "a janela registra que o par girou")

    def test_revogar_tira_o_acesso_do_ar_e_esquece_as_chaves(self):
        self.abrir_acesso()
        self.habilitar("PDV")
        self.criar("PDV")
        token = self.app._acesso_pares["PDV"]["token"]
        self.assertEqual(0, int(self.app._acesso_linhas["PDV"]["revogar"].instate(["disabled"])))
        with mock.patch.object(app_module.messagebox, "askyesno", return_value=True) as pergunta:
            self.app._revogar_acesso("PDV")
        self.assertIn("Revogar agora", pergunta.call_args[0][1])
        self.assertIsNone(self.cofre().resolve(token), "sem credencial o pedido nao entra")
        self.assertFalse(self.cofre().exists("PDV"))
        self.assertEqual({}, self.app._acesso_pares)
        self.assertIn("CaraCore PDV: ainda nao tem acesso criado", self.app._acesso_estado.get())
        self.assertEqual(
            1, int(self.app._acesso_linhas["PDV"]["revogar"].instate(["disabled"])), "nao ha o que revogar"
        )
        self.assertTrue(any("Acesso revogado para CaraCore PDV" in l for l in self.app._events_backlog))

    def test_revogar_sem_confirmacao_nao_tira_nada_do_ar(self):
        self.abrir_acesso()
        self.habilitar("PDV")
        self.criar("PDV")
        token = self.app._acesso_pares["PDV"]["token"]
        with mock.patch.object(app_module.messagebox, "askyesno", return_value=False):
            self.app._revogar_acesso("PDV")
        self.assertEqual("PDV", self.cofre().resolve(token))
        self.assertEqual(token, self.app._acesso_pares["PDV"]["token"])

    def test_fechar_a_janela_esquece_as_chaves_mas_mantem_o_acesso(self):
        self.abrir_acesso()
        self.habilitar("PDV")
        self.criar("PDV")
        self.assertTrue(self.app._acesso_pares)
        token = self.app._acesso_pares["PDV"]["token"]
        self.app._fechar_janela_de_acesso()
        self.assertEqual({}, self.app._acesso_pares)
        self.assertIsNone(self.app._acesso_window)
        self.assertIsNone(self.app._acesso_estado)
        self.assertEqual("PDV", self.cofre().resolve(token), "esquecer o texto nao desliga o programa")

    def test_reabrir_a_janela_mostra_o_acesso_ja_criado(self):
        self.abrir_acesso()
        janela = self.app._acesso_window
        self.app._abrir_janela_de_acesso()
        self.assertIs(janela, self.app._acesso_window, "a mesma janela volta para frente, nao abre outra")
        self.habilitar("PDV")
        self.criar("PDV")
        self.app._fechar_janela_de_acesso()
        self.abrir_acesso()
        self.assertIn("CaraCore PDV: acesso criado em", self.app._acesso_estado.get())
        self.assertIn("CaraCore Hub: ainda nao tem acesso criado", self.app._acesso_estado.get())

    def test_com_a_barra_desligada_a_emissao_nao_liga_o_motor_nem_abre_porta(self):
        gravado = self.arquivo.read_text(encoding="utf-8")
        self.abrir_acesso()
        self.habilitar("PDV")
        self.criar("PDV")
        self.assertIsNone(self.app.messaging_service, "criar acesso nao liga a barra")
        self.assertEqual(gravado, self.arquivo.read_text(encoding="utf-8"), "o arquivo da barra nao muda")

    def test_com_a_barra_ligada_quem_emite_e_o_cofre_vivo_dela(self):
        vault = Vault.load_or_create(data_dir() / MESSAGING_KEY_FILENAME)
        vivo = MessageStore(data_dir() / "barra-viva.db", vault)
        self.addCleanup(vivo.close)
        self.app.messaging_service = SimpleNamespace(credentials=CredentialVault(vivo, vault))
        self.abrir_acesso()
        self.habilitar("PDV")
        self.criar("PDV")
        par = self.app._acesso_pares["PDV"]
        self.assertEqual("PDV", CredentialVault(vivo, vault).resolve(par["token"]))
        self.assertFalse(
            (data_dir() / MESSAGING_DB_FILENAME).exists(), "com a barra ligada o painel nao abre fila paralela"
        )

    def test_copiar_usa_a_area_de_transferencia_e_a_falta_de_chaves_diz_na_tela(self):
        self.abrir_acesso()
        with mock.patch.object(self.root, "clipboard_clear"), mock.patch.object(
            self.root, "clipboard_append"
        ) as cola:
            self.app._copiar_acesso("PDV", "token")
        self.assertEqual([], cola.call_args_list)
        self.assertIn("Nada para copiar ainda", self.app._acesso_estado.get())
        self.habilitar("PDV")
        self.criar("PDV")
        par = self.app._acesso_pares["PDV"]
        with mock.patch.object(self.root, "clipboard_clear") as limpa, mock.patch.object(
            self.root, "clipboard_append"
        ) as cola:
            self.app._copiar_acesso("PDV", "token")
            self.app._copiar_acesso("PDV", "secret")
        self.assertEqual(2, limpa.call_count)
        self.assertEqual([mock.call(par["token"]), mock.call(par["secret"])], cola.call_args_list)
        self.assertIn("Chave de assinatura copiada", self.app._acesso_estado.get())

    def test_a_area_de_transferencia_quebrada_nao_derruba_a_janela(self):
        self.abrir_acesso()
        self.habilitar("PDV")
        self.criar("PDV")
        with mock.patch.object(self.root, "clipboard_clear", side_effect=tk.TclError("sem X")), mock.patch.object(
            self.root, "clipboard_append"
        ):
            self.app._copiar_acesso("PDV", "token")
        self.assertIn("Digite a chave no programa", self.app._acesso_estado.get())

    # ------------------------------------------------- paridade entre os programas da casa

    def test_o_ciclo_de_acesso_fecha_para_todo_programa_conhecido(self):
        """Criar, girar e revogar vale para os programas que enviam; os reservados so leem.

        A janela foi escrita quando so o PDV existia e os casos acima batem no nome dele.
        Aqui o mesmo corpo roda para os quatro codigos que o contrato conhece: para PDV e
        Hub a linha aparece, o rotulo e o do proprio programa, a chave sai do cofre pelo
        token, girar derruba o par anterior e revogar tira do ar. Ink e CSO continuam na
        lista, mas com a criacao bloqueada.
        """
        self.abrir_acesso()
        self.assertEqual(set(ORIGENS_CONHECIDAS), set(self.app._acesso_linhas))
        botoes = [self.app._acesso_linhas[o]["criar"] for o in ORIGENS_CONHECIDAS]
        self.assertEqual(len(ORIGENS_CONHECIDAS), len({id(b) for b in botoes}), "cada programa tem o seu quadro")
        for origem in ("PDV", "HUB"):
            with self.subTest(origem=origem):
                rotulo = app_module._rotulo_origem(origem)
                linhas = self.app._acesso_linhas
                self.habilitar(origem)
                self.criar(origem)
                par = self.app._acesso_pares[origem]
                self.assertEqual(origem, self.cofre().resolve(par["token"]))
                self.assertEqual(par["secret"], self.cofre().secret_for(origem))
                self.assertIn(f"{rotulo}: acesso criado em", self.app._acesso_estado.get())
                self.assertEqual(0, int(linhas[origem]["revogar"].instate(["disabled"])))
                for chave in ("token", "secret"):
                    self.assertEqual(par[chave], linhas[origem][chave]["texto"].get(), f"{chave} na tela")
                self.habilitar(origem)
                with mock.patch.object(app_module.messagebox, "askyesno", return_value=True):
                    self.criar(origem)
                novo = self.app._acesso_pares[origem]
                self.assertNotEqual(par["token"], novo["token"], "girar emite outro par")
                self.assertIsNone(self.cofre().resolve(par["token"]), "o par anterior parou de servir")
                self.assertEqual(origem, self.cofre().resolve(novo["token"]))
                self.assertTrue(self.cofre().describe()[origem]["girada_em"])
                with mock.patch.object(app_module.messagebox, "askyesno", return_value=True):
                    self.app._revogar_acesso(origem)
                self.assertIsNone(self.cofre().resolve(novo["token"]), "revogado sai do ar")
                self.assertFalse(self.cofre().exists(origem))
                self.assertNotIn(origem, self.app._acesso_pares, "a janela esqueceu as chaves")
                self.assertIn(f"{rotulo}: ainda nao tem acesso criado", self.app._acesso_estado.get())
                self.assertEqual(1, int(self.app._acesso_linhas[origem]["revogar"].instate(["disabled"])))
        estado_inicial = self.app._acesso_estado.get()
        for origem in ("INK", "CSO"):
            self.assertIn(
                f"{app_module._rotulo_origem(origem)}: ainda nao participa nesta versao; nao cria acesso",
                estado_inicial,
            )
        self.assertNotIn("consulta", estado_inicial, "a tela nao promete consulta que nao entrega")
        for origem in ("INK", "CSO"):
            with self.subTest(reservada=origem):
                rotulo = app_module._rotulo_origem(origem)
                self.habilitar(origem)
                self.assertEqual(
                    1,
                    int(self.app._acesso_linhas[origem]["criar"].instate(["disabled"])),
                    "a caixa marcada nao libera a criacao de um programa reservado",
                )
                self.app._emitir_acesso(origem)
                self.assertFalse(self.cofre().exists(origem))
                self.assertNotIn(origem, self.app._acesso_pares)
                self.assertIn(f"{rotulo} ainda nao participa", self.app._acesso_estado.get())
                self.assertNotIn("consulta", self.app._acesso_estado.get())
        self.assertEqual(
            {},
            {o: v for o, v in self.cofre().describe().items() if v["emitida_em"]},
            "nenhum programa ficou com acesso de pe",
        )

    def test_a_linha_reservada_avisa_o_que_a_janela_nao_faz_por_ela(self):
        """Ink e CSO seguem na lista, e so elas levam o aviso do que esta janela nao faz.

        Sem o aviso, o lojista marca a caixa de um programa reservado e espera uma chave
        que nunca vem: a linha tem de dizer em voz alta que nao envia mensagem e que a
        janela nao cria nem troca as chaves deste programa.
        """
        self.abrir_acesso()
        aviso = (
            "Ainda nao participa nesta versao: nao envia mensagens e esta janela nao "
            "cria nem troca as chaves deste programa."
        )
        na_janela = textos_de_rotulos(self.app._acesso_window).count(aviso)
        self.assertEqual(2, na_janela, "as duas linhas reservadas levam o aviso, uma vez cada")
        for origem in ORIGENS_CONHECIDAS:
            with self.subTest(origem=origem):
                quadro = self.app._acesso_linhas[origem]["criar"].master
                self.assertEqual(
                    origem_somente_leitura(origem),
                    aviso in textos_de_rotulos(quadro),
                    "o aviso da linha reservada e so dela",
                )

    # ------------------------------------------------------- a lista nao e mais constante

    def test_codigo_novo_no_arquivo_ganha_linha_na_janela_sem_versao_nova(self):
        self.gravar(transports={"LAUDA": "loopback"})
        linhas = self.abrir_acesso()
        self.assertIn("LAUDA", linhas, "a porta aceita o codigo, a tela tem de mostrar")
        self.habilitar("LAUDA")
        self.criar("LAUDA")
        self.assertEqual("LAUDA", self.cofre().resolve(self.app._acesso_pares["LAUDA"]["token"]))
        self.assertIn("LAUDA: acesso criado em", self.app._acesso_estado.get())

    def test_acrescentar_um_programa_poe_a_linha_dele_no_painel_com_canal_vazio(self):
        self.abrir_acesso()
        self.acrescentar("lauda")
        config = self.app.messaging_config
        self.assertEqual("", config.transport_for("LAUDA"), "entrar na lista nao escolhe canal")
        self.assertEqual({"LAUDA": ""}, self.no_arquivo()["transports"])
        self.assertIn("LAUDA", self.app._acesso_linhas)
        self.assertIn("LAUDA", self.app.msg_meio_var, "o painel ganhou a linha do programa novo")
        self.assertIn("LAUDA nao envia mensagens", self.app.msg_status_var["LAUDA"].get())
        self.assertEqual("", self.app._acesso_codigo_var.get(), "o campo se limpa depois de acrescentar")
        self.assertTrue(any("LAUDA acrescentado" in l for l in self.app._events_backlog))

    def test_acrescentar_e_depois_criar_o_acesso_de_um_programa_novo(self):
        self.abrir_acesso()
        self.acrescentar("LAUDA")
        self.habilitar("LAUDA")
        self.criar("LAUDA")
        par = self.app._acesso_pares["LAUDA"]
        self.assertEqual("LAUDA", self.cofre().resolve(par["token"]))
        self.assertFalse(self.cofre().exists("INK"), "os outros programas seguem como estavam")

    def test_o_programa_nao_repete_e_a_chave_ja_criada_continua_na_tela(self):
        self.abrir_acesso()
        self.habilitar("PDV")
        self.criar("PDV")
        par = dict(self.app._acesso_pares["PDV"])
        self.acrescentar("CSO")
        self.assertIn("ja esta na lista desta janela", self.app._acesso_estado.get())
        self.assertEqual({}, self.no_arquivo()["transports"], "repetir quem ja tem linha nao grava nada")
        self.acrescentar("LAUDA")
        self.assertIn("LAUDA", self.app._acesso_linhas, "a janela remonta com o programa novo")
        self.assertEqual(
            par["token"], self.app._acesso_linhas["PDV"]["token"]["texto"].get(), "remontar nao esconde a chave"
        )
        with mock.patch.object(self.root, "clipboard_clear"), mock.patch.object(
            self.root, "clipboard_append"
        ) as cola:
            self.app._copiar_acesso("PDV", "token")
        self.assertEqual([mock.call(par["token"])], cola.call_args_list, "a chave continua copiavel")

    def test_codigo_fora_do_formato_nao_entra_na_lista(self):
        self.abrir_acesso()
        for codigo in ("1LAUDA", "lauda!", "A", "LAUDA 9999"):
            with self.subTest(codigo=codigo), mock.patch.object(
                app_module.messagebox, "showwarning"
            ) as aviso:
                self.acrescentar(codigo)
            self.assertIn("Esse codigo nao serve", aviso.call_args[0][1])
            self.assertNotIn(codigo.strip().upper(), self.app._acesso_linhas)
        self.assertEqual({}, self.no_arquivo()["transports"], "nada foi gravado")
        self.assertNotIn("LAUDA", self.app.msg_meio_var)

    def test_o_disco_que_recusa_nao_deixa_programa_na_memoria(self):
        config = self.app.messaging_config
        self.abrir_acesso()
        with mock.patch.object(config, "save", side_effect=OSError("disco cheio")):
            self.acrescentar("LAUDA")
        self.assertNotIn("LAUDA", config.transports, "o que o disco recusou nao fica na memoria")
        self.assertNotIn("LAUDA", self.app._acesso_linhas)
        self.assertNotIn("LAUDA", self.app.msg_meio_var)
        self.assertIn("nao conseguiu gravar os ajustes", self.app._acesso_estado.get())
        self.assertEqual({}, self.no_arquivo()["transports"])


class ForaDoAlcancePainelTests(PainelBase):
    """A chave "Autoriza e-mail quando o celular nao responder no Wi-Fi da loja" no painel.

    O que aqui se amarra: a chave nasce desligada, ligar pede um sim e desligar nunca
    pede, o que o disco recusou volta atras, a linha embaixo da chave diz pelo nome quem
    esta parado, e nenhuma troca automatica de canal acontece pelas costas do lojista.
    """

    def setUp(self):
        super().setUp()
        ServicoMensagensFalso.criados = []
        for patch in (
            mock.patch.object(app_module, "MessagingService", ServicoMensagensFalso),
            mock.patch.object(app_module, "lan_ip", return_value="192.168.0.5"),
            mock.patch.object(app_module, "SmsHttpServer", servidor_falso()),
        ):
            patch.start()
            self.addCleanup(patch.stop)
        self.app.sms_bridge = FakeBridge()
        self.app.sms_config = FakeSmsConfig(enabled=True)
        self.arquivo = data_dir() / "messaging.json"
        self.abrir_painel_sms()

    def gravar_e_ler(self, **corpo) -> MessagingConfig:
        dados = {"enabled": False, "transports": {}, "transport_settings": {}}
        dados.update(corpo)
        self.arquivo.write_text(json.dumps(dados), encoding="utf-8")
        self.app._init_messaging()
        return self.app.messaging_config

    def no_arquivo(self) -> dict:
        return json.loads(self.arquivo.read_text(encoding="utf-8"))

    def bloco_no_arquivo(self) -> dict:
        return self.no_arquivo()["transport_settings"].get(EmailBridgeDriver.name, {})

    def test_a_chave_nasce_desligada_e_abrir_a_tela_nao_a_arma(self):
        config = self.gravar_e_ler(enabled=True, transports={"PDV": EmailBridgeDriver.name})
        self.assertIs(self.app.msg_alcance_var.get(), False)
        self.assertIs(self._fora_do_alcance_ligado_da(config), False)
        self.assertNotIn("fora_do_alcance", self.bloco_no_arquivo(), "a janela so abre, nao decide")

    def test_ligar_a_chave_pede_um_sim_e_o_nao_nao_grava_nada(self):
        config = self.gravar_e_ler(enabled=True, transports={"PDV": EmailBridgeDriver.name})
        with mock.patch.object(app_module.messagebox, "askyesno", return_value=False) as pergunta:
            self.app.msg_alcance_var.set(True)
            self.app._on_fora_do_alcance()
        self.assertEqual(1, pergunta.call_count, "ligar e a metade que pede")
        self.assertIs(self._fora_do_alcance_ligado_da(config), False)
        self.assertNotIn("fora_do_alcance", self.bloco_no_arquivo())
        self.assertIs(self.app.msg_alcance_var.get(), False, "a tela volta ao que o arquivo diz")
        self.assertFalse(any("fora da loja autorizado" in l for l in self.app._events_backlog))

    def test_ligar_com_o_sim_grava_a_chave_e_registra_sem_segredo(self):
        self.gravar_e_ler(enabled=True, transports={"PDV": EmailBridgeDriver.name})
        with mock.patch.object(app_module.messagebox, "askyesno", return_value=True):
            self.app.msg_alcance_var.set(True)
            self.app._on_fora_do_alcance()
        self.assertIs(self.bloco_no_arquivo().get("fora_do_alcance"), True)
        self.assertTrue(any("E-mail fora da loja autorizado" in l for l in self.app._events_backlog))
        registro = self.app._events_backlog + self.app._system_backlog
        self.assertTrue(all("password" not in l and "senha" not in l for l in registro), registro)

    def test_desligar_a_chave_nao_pergunta_nada(self):
        config = self.gravar_e_ler(
            enabled=True,
            transports={"PDV": EmailBridgeDriver.name},
            transport_settings={EmailBridgeDriver.name: {"fora_do_alcance": True}},
        )
        with mock.patch.object(app_module.messagebox, "askyesno") as pergunta:
            self.app.msg_alcance_var.set(False)
            self.app._on_fora_do_alcance()
        self.assertEqual(0, pergunta.call_count, "fechar a saida nunca pede confirmacao")
        self.assertIs(config.settings_for(EmailBridgeDriver.name)["fora_do_alcance"], False)
        self.assertIs(self.bloco_no_arquivo()["fora_do_alcance"], False)
        self.assertTrue(any("E-mail fora da loja desautorizado" in l for l in self.app._events_backlog))

    def test_o_disco_que_recusa_devolve_a_chave_para_o_lugar(self):
        config = self.gravar_e_ler(enabled=True, transports={"PDV": EmailBridgeDriver.name})
        with mock.patch.object(app_module.messagebox, "askyesno", return_value=True), mock.patch.object(
            MessagingConfig, "save", side_effect=OSError("protegido")
        ):
            self.app.msg_alcance_var.set(True)
            self.app._on_fora_do_alcance()
        self.assertIs(self._fora_do_alcance_ligado_da(config), False, "o que nao esta no disco nao fica na memoria")
        self.assertIs(self.app.msg_alcance_var.get(), False)
        self.assertNotIn("fora_do_alcance", self.bloco_no_arquivo())
        self.assertTrue(any("Nao foi possivel salvar a barra" in l for l in self.app._system_backlog))

    # ------------------------------------------------------- a linha que explica a chave

    def test_a_linha_da_tela_diz_pelo_nome_quem_a_chave_segura(self):
        self.gravar_e_ler(enabled=True, transports={"PDV": EmailBridgeDriver.name, "HUB": MEIO_CELULAR})
        estado = self.app.msg_alcance_estado.get()
        self.assertIn("CaraCore PDV escolheu a caixa de e-mail e esta parado", estado)
        self.assertNotIn("CaraCore Hub", estado, "quem nao escolheu a caixa nao aparece na frase")
        self.gravar_e_ler(
            enabled=True,
            transports={"PDV": EmailBridgeDriver.name, "HUB": MEIO_CELULAR},
            transport_settings={EmailBridgeDriver.name: {"fora_do_alcance": True}},
        )
        self.assertIn("Ligado. CaraCore PDV envia pela caixa de e-mail", self.app.msg_alcance_estado.get())

    def test_o_nome_da_chave_e_o_mesmo_na_barra_no_ajuste_e_na_linha(self):
        """Um nome so para a chave: o que o lojista ve e o que a saude cita."""
        self.gravar_e_ler(enabled=True, transports={"PDV": EmailBridgeDriver.name, "HUB": MEIO_CELULAR})
        esperado = "Autoriza e-mail quando o celular nao responder no Wi-Fi da loja"
        self.assertEqual(esperado, EmailBridgeDriver.ROTULO_DA_CHAVE_FORA_DO_ALCANCE)
        self.assertEqual(esperado, self.app.msg_alcance_check.cget("text"))
        rotulos = {
            chave: rotulo
            for chave, rotulo, _tipo, _padrao in app_module._campos_dos_canais()[app_module.CANAL_EMAIL]
        }
        self.assertEqual(esperado, rotulos["fora_do_alcance"])
        estado = self.app.msg_alcance_estado.get()
        self.assertIn("escolheu a caixa de e-mail e esta parado", estado)
        self.assertIn(f"Ligue a chave '{esperado}' para o e-mail sair", estado)

    def test_a_chave_desligada_com_celular_diz_como_liberar_a_reserva(self):
        self.gravar_e_ler(enabled=True, transports={"PDV": MEIO_CELULAR})
        estado = self.app.msg_alcance_estado.get()
        self.assertIn("usa apenas o Wi-Fi da loja", estado)
        self.assertIn(
            "Ligue a chave 'Autoriza e-mail quando o celular nao responder no Wi-Fi da loja' "
            "para liberar a reserva",
            estado,
        )

    def test_a_chave_autoriza_email_de_reserva_mas_wifi_continua_prioritario(self):
        self.gravar_e_ler(
            enabled=True,
            transports={"PDV": MEIO_CELULAR},
            transport_settings={
                MEIO_CELULAR: {"ligada": True},
                EmailBridgeDriver.name: {
                    "enabled": True,
                    "fora_do_alcance": True,
                    "user": "loja@example.invalid",
                    "password_sealed": "selo-senha",
                    "bridge_key_sealed": "selo-chave",
                    "smtp_host": "smtp.example.invalid",
                    "imap_host": "imap.example.invalid",
                },
            },
        )
        self.assertIn("tenta Wi-Fi primeiro", self.app.msg_alcance_estado.get())
        self.assertIn("tenta a caixa de e-mail", self.app.msg_alcance_estado.get())
        self.assertIn("testa o Wi-Fi outra vez", self.app.msg_alcance_estado.get())

    def test_a_chave_ligada_sem_caixa_completa_avisa_que_reserva_nao_esta_pronta(self):
        self.gravar_e_ler(
            enabled=True,
            transports={"PDV": MEIO_CELULAR},
            transport_settings={EmailBridgeDriver.name: {"fora_do_alcance": True}},
        )
        self.assertIn("precisa de uma caixa de e-mail completa", self.app.msg_alcance_estado.get())

    # ------------------------------------------------------------- as duas decisoes juntas

    def test_escolher_a_caixa_oferece_a_chave_e_o_nao_deixa_o_canal_salvo(self):
        config = self.gravar_e_ler(enabled=True, transports={})
        with mock.patch.object(app_module.messagebox, "askyesno", return_value=False):
            self.app.msg_meio_var["PDV"].set(app_module._rotulo_meio(EmailBridgeDriver.name))
            self.app._on_meio_change("PDV")
        self.assertEqual(EmailBridgeDriver.name, config.transport_for("PDV"), "o canal escolhido nao depende da chave")
        self.assertIs(self._fora_do_alcance_ligado_da(config), False, "o nao nao arma a saida")
        self.assertTrue(any("passa a enviar por Caixa de e-mail da loja" in l for l in self.app._events_backlog))

    def test_escolher_a_caixa_e_dizer_sim_arma_na_mesma_entrada(self):
        self.gravar_e_ler(enabled=True, transports={})
        with mock.patch.object(app_module.messagebox, "askyesno", return_value=True):
            self.app.msg_meio_var["PDV"].set(app_module._rotulo_meio(EmailBridgeDriver.name))
            self.app._on_meio_change("PDV")
        self.assertEqual(EmailBridgeDriver.name, self.no_arquivo()["transports"]["PDV"])
        self.assertIs(self.bloco_no_arquivo()["fora_do_alcance"], True)
        self.assertIs(self.app.msg_alcance_var.get(), True)

    def test_a_chave_ja_ligada_nao_recebe_um_segundo_sim_por_cima_da_troca(self):
        self.gravar_e_ler(
            enabled=True,
            transports={},
            transport_settings={EmailBridgeDriver.name: {"fora_do_alcance": True}},
        )
        with mock.patch.object(app_module.messagebox, "askyesno") as pergunta:
            self.app.msg_meio_var["PDV"].set(app_module._rotulo_meio(EmailBridgeDriver.name))
            self.app._on_meio_change("PDV")
        self.assertEqual(0, pergunta.call_count, "ja decidido nao se decide de novo")

    # ------------------------------------------------- nenhuma troca pelas costas do lojista

    def test_a_chave_desligada_para_o_envio_mas_nao_realoca_o_canal(self):
        config = self.gravar_e_ler(enabled=True, transports={"PDV": EmailBridgeDriver.name})
        self.app._refresh_messaging_ui()
        self.assertEqual(EmailBridgeDriver.name, config.transport_for("PDV"), "parado nao e realocado")
        self.assertEqual(
            app_module._rotulo_meio(EmailBridgeDriver.name), self.app.msg_meio_var["PDV"].get()
        )
        self.assertEqual({"PDV": EmailBridgeDriver.name}, self.no_arquivo()["transports"])

    def test_o_gaspar_nao_escolhe_canal_por_nos_quem_o_arquivo_deixa_sem_canal(self):
        config = self.gravar_e_ler(
            enabled=True,
            transports={"PDV": ""},
            transport_settings={EmailBridgeDriver.name: {"fora_do_alcance": True}},
        )
        self.app._refresh_messaging_ui()
        self.assertEqual("", config.transport_for("PDV"))
        self.assertEqual(app_module._rotulo_meio(""), self.app.msg_meio_var["PDV"].get())
        self.assertEqual({"PDV": ""}, self.no_arquivo()["transports"], "a barra nao completa a escolha sozinha")

    # ------------------------------------------------------------------- a janela de ajustes

    def test_a_janela_de_ajustes_mostra_a_chave_com_o_que_o_arquivo_diz(self):
        self.gravar_e_ler(
            enabled=True,
            transports={"PDV": EmailBridgeDriver.name},
            transport_settings={EmailBridgeDriver.name: {"fora_do_alcance": True, "user": "loja@test.invalid"}},
        )
        self.app._open_meios_window()
        self.pump()
        campos = self.app._meio_campos[EmailBridgeDriver.name]
        self.assertIs(campos["fora_do_alcance"].get(), True, "a janela repete o arquivo")
        self.assertIs(campos["enabled"].get(), False, "as duas chaves sao independentes na tela")
        campos["smtp_host"].set("smtp.novo.test.invalid")
        self.app._salvar_meios()
        self.assertIs(self.bloco_no_arquivo()["fora_do_alcance"], True, "salvar ajuste nao desarma a chave")

    @staticmethod
    def _fora_do_alcance_ligado_da(config: MessagingConfig) -> bool:
        return bool(config.settings_for(EmailBridgeDriver.name).get("fora_do_alcance"))


class AtualizacaoTests(PainelBase):
    def info(self, **campos):
        base = dict(
            versao="1.8.0",
            mandatory=False,
            url="https://exemplo/Gaspar-1.8.0.exe",
            sha256="a" * 64,
            tamanho=100,
            notas="Correcoes.",
            notes_url="https://exemplo/notas",
            publicado_em="2026-11-12T10:00:00Z",
        )
        base.update(campos)
        return updates.Disponivel(**base)

    def estado(self) -> dict:
        return updates.carregar_estado()

    def test_mostrar_opcional_abre_o_aviso(self):
        self.app.mostrar_atualizacao(self.info())
        self.assertIsNotNone(self.app.update_info)
        self.assertEqual(self.app.update_frame.winfo_manager(), "pack")
        self.assertIn("1.8.0 disponivel", self.app.update_text_var.get())
        self.assertEqual(str(self.app.update_skip_button.cget("state")), str(tk.NORMAL))
        self.assertTrue(any("Atualizacao 1.8.0 disponivel (opcional)" in l for l in self.app._events_backlog))

    def test_mostrar_obrigatoria_bloqueia_o_pular(self):
        self.app.mostrar_atualizacao(self.info(mandatory=True))
        self.assertIn("necessaria", self.app.update_text_var.get())
        self.assertEqual(str(self.app.update_skip_button.cget("state")), str(tk.DISABLED))
        self.assertTrue(any("(obrigatoria)" in l for l in self.app._events_backlog))

    def test_versao_pulada_nao_volta(self):
        updates.salvar_estado(skipped_version="1.8.0")
        self.app.mostrar_atualizacao(self.info())
        self.assertIsNone(self.app.update_info)
        self.assertEqual(self.app.update_frame.winfo_manager(), "")

    def test_versao_adiada_fica_guardada_sem_aviso(self):
        updates.salvar_estado(deferred_version="1.8.0")
        self.app.mostrar_atualizacao(self.info())
        self.assertIsNotNone(self.app.update_info)
        self.assertEqual(self.app.update_frame.winfo_manager(), "")

    def test_bandeja_avisa_uma_vez_so(self):
        bandeja = FakeTray()
        self.app.tray_icon = bandeja
        info = self.info()
        self.app._notificar_atualizacao(info)
        self.app._notificar_atualizacao(info)
        self.assertEqual(len(bandeja.notifications), 1)
        self.assertEqual(self.estado()["notified_version"], "1.8.0")
        self.assertGreaterEqual(bandeja.menu_updates, 1)

    def test_sem_bandeja_nao_grava_aviso(self):
        self.app._notificar_atualizacao(self.info())
        self.assertNotIn("notified_version", self.estado())

    def test_botao_da_bandeja_abre_o_painel(self):
        self.app.mostrar_atualizacao(self.info())
        self.app.show_update()
        self.assertEqual(self.app.update_frame.winfo_manager(), "pack")

    def test_ver_novidades(self):
        self.app.mostrar_atualizacao(self.info())
        with mock.patch.object(app_module.updates, "abrir_pagina", return_value=True) as abrir:
            self.app._on_update_notes()
        abrir.assert_called_once_with("https://exemplo/notas")
        self.assertTrue(any("Pagina de novidades da versao 1.8.0 aberta" in l for l in self.app._events_backlog))

    def test_depois_guarda_a_versao_e_esconde_o_aviso(self):
        self.app.mostrar_atualizacao(self.info())
        self.app._on_update_later()
        self.assertEqual(self.estado()["deferred_version"], "1.8.0")
        self.assertEqual(self.app.update_frame.winfo_manager(), "")

    def test_pular_versao(self):
        self.app.mostrar_atualizacao(self.info())
        self.app._on_update_skip()
        self.assertEqual(self.estado()["skipped_version"], "1.8.0")
        self.assertIsNone(self.app.update_info)
        self.assertTrue(any("Atualizacao 1.8.0 pulada" in l for l in self.app._events_backlog))

    def test_obrigatoria_nao_pode_ser_pulada(self):
        self.app.mostrar_atualizacao(self.info(mandatory=True))
        self.app._on_update_skip()
        self.assertEqual(self.app.update_info.versao, "1.8.0")
        self.assertNotIn("skipped_version", self.estado())

    def test_fora_do_windows_o_botao_abre_o_download(self):
        with mock.patch("sys.platform", "linux"), mock.patch.object(
            app_module.updates, "abrir_pagina", return_value=True
        ) as abrir:
            self.app.mostrar_atualizacao(self.info())
            self.app._on_update_now()
        abrir.assert_called_once_with("https://exemplo/notas")
        self.assertEqual(self.app.update_now_button.cget("text"), "Abrir download")

    def test_fora_do_windows_com_pagina_indisponivel_mostra_o_endereco(self):
        self.app.mostrar_atualizacao(self.info(notes_url=""))
        with mock.patch("sys.platform", "linux"), mock.patch.object(
            app_module.updates, "abrir_pagina", return_value=False
        ):
            self.app._on_update_now()
        self.assertIn("https://exemplo/Gaspar-1.8.0.exe", self.app.update_status_var.get())

    def test_no_windows_baixa_em_segundo_plano(self):
        self.app.mostrar_atualizacao(self.info())
        with mock.patch("sys.platform", "win32"), mock.patch.object(
            self.app, "_baixar_atualizacao"
        ) as baixar:
            self.app._on_update_now()
            self.app._update_worker.join(timeout=2)
        baixar.assert_called_once()
        self.assertIn("Baixando", self.app.update_status_var.get())

    def test_nao_dispara_dois_downloads(self):
        self.app.mostrar_atualizacao(self.info())
        self.app._update_worker = mock.Mock(is_alive=lambda: True)
        with mock.patch.object(self.app, "_baixar_atualizacao") as baixar:
            self.app._on_update_now()
        baixar.assert_not_called()

    def test_download_concluido_entrega_ao_instalador(self):
        info = self.info()
        self.app.mostrar_atualizacao(info)
        instalador = Path(self.tmp.name) / "Gaspar-1.8.0.exe"
        with mock.patch.object(app_module.updates, "baixar_instalador", return_value=instalador), mock.patch.object(
            app_module.updates, "aplicar_windows"
        ) as aplicar:
            self.app._baixar_atualizacao(info)
            self.pump()
        aplicar.assert_called_once()
        self.assertEqual(self.estado()["pending_version"], "1.8.0")
        self.assertTrue(self.app.closing)
        self.assertTrue(any("Instalacao da versao 1.8.0 iniciada" in l for l in self.app._events_backlog))

    def test_download_com_falha_avisa_e_libera_os_botoes(self):
        info = self.info()
        self.app.mostrar_atualizacao(info)
        with mock.patch.object(
            app_module.updates, "baixar_instalador", side_effect=updates.FalhaAtualizacao("SHA-256 do pacote nao confere")
        ):
            self.app._baixar_atualizacao(info)
            self.pump()
        self.assertIn("SHA-256 do pacote nao confere", self.app.update_status_var.get())
        self.assertEqual(str(self.app.update_now_button.cget("state")), str(tk.NORMAL))

    def test_erro_inesperado_no_download(self):
        info = self.info()
        self.app.mostrar_atualizacao(info)
        with mock.patch.object(app_module.updates, "baixar_instalador", side_effect=RuntimeError("disco")):
            self.app._baixar_atualizacao(info)
            self.pump()
        self.assertIn("erro inesperado (RuntimeError)", self.app.update_status_var.get())

    def test_instalar_recusa_versao_diferente(self):
        self.app.mostrar_atualizacao(self.info())
        with mock.patch.object(app_module.updates, "aplicar_windows") as aplicar:
            self.app._aplicar_atualizacao(Path("x.exe"), self.info(versao="1.9.0"))
        aplicar.assert_not_called()
        self.assertNotIn("pending_version", self.estado())

    def test_instalador_que_nao_inicia_avisa(self):
        info = self.info()
        self.app.mostrar_atualizacao(info)
        with mock.patch.object(app_module.updates, "aplicar_windows", side_effect=OSError("sem permissao")):
            self.app._aplicar_atualizacao(Path("x.exe"), info)
        self.assertIn("nao foi possivel iniciar o instalador", self.app.update_status_var.get())

    def test_botoes_ocupados_respeitam_a_obrigatoriedade(self):
        self.app.mostrar_atualizacao(self.info(mandatory=True))
        self.app._update_busy(True)
        self.assertEqual(str(self.app.update_skip_button.cget("state")), str(tk.DISABLED))
        self.app.mostrar_atualizacao(self.info())
        self.app._update_busy(False)
        self.assertEqual(str(self.app.update_skip_button.cget("state")), str(tk.NORMAL))

    def test_resultado_da_instalacao_aparece_ao_abrir(self):
        updates.salvar_estado(pending_version="1.8.0")
        alvo = updates.estado_path().with_name("update-result.txt")
        alvo.write_text("version=1.8.0\ncode=0\n", encoding="ascii")
        with mock.patch.object(app_module.updates, "chave_publica", return_value=None):
            self.app._init_updates()
        self.assertTrue(any("Atualizacao para 1.8.0 concluida." in l for l in self.app._events_backlog))
        self.assertEqual(self.estado().get("pending_version"), "")

    def test_instalacao_com_codigo_de_erro_fica_no_log(self):
        alvo = updates.estado_path().with_name("update-result.txt")
        alvo.write_text("version=1.8.0\ncode=5\n", encoding="ascii")
        with mock.patch.object(app_module.updates, "chave_publica", return_value=None):
            self.app._init_updates()
        self.assertTrue(any("nao concluiu (codigo 5)" in l for l in self.app._system_backlog))

    def test_canal_desativado_sem_chave(self):
        with mock.patch.object(app_module.updates, "chave_publica", return_value=None):
            self.app._init_updates()
        self.assertTrue(any("chave publica ausente" in l for l in self.app._system_backlog))

    def test_vigia_comeca_quando_ha_chave(self):
        vigia = mock.Mock()
        with mock.patch.object(app_module.updates, "chave_publica", return_value=object()), mock.patch.object(
            app_module.updates, "Vigia", return_value=vigia
        ):
            self.app._init_updates()
        vigia.iniciar.assert_called_once()
        self.assertIs(self.app._update_vigia, vigia)


class DimensaoDeTelaTests(unittest.TestCase):
    """A cabotagem de janela em tela pequena nao depende de haver display (degrau 1).

    O que aqui se amarra: a janela nunca fica maior do que o chamador pediu, nunca fica
    maior do que a tela que existe, o ``minsize`` nunca passa do tamanho que a janela
    recebeu, a ``geometry`` gravada e a mesma que a funcao devolve, e em tela grande o
    tamanho pedido continua valendo igual -- ou seja, quem tem monitor normal nao ve
    nada mudar.
    """

    TELAS = (
        (1920, 1080),
        (1366, 768),
        (1024, 600),
        (800, 480),
        (400, 300),
        (320, 240),
        (300, 200),
        (0, 0),
    )
    PEDIDOS = (
        (580, 740, (540, 620)),
        (560, 660, None),
        (580, 620, None),
        (640, 420, (520, 320)),
        (900, 760, (720, 620)),
        (960, 760, (760, 560)),
    )

    def test_a_janela_cabe_na_tela_e_o_piso_nunca_passa_dela(self):
        for largura, altura, piso in self.PEDIDOS:
            for tela_l, tela_a in self.TELAS:
                with self.subTest(pedido=f"{largura}x{altura}", tela=f"{tela_l}x{tela_a}"):
                    janela = mock.Mock()
                    janela.winfo_screenwidth.return_value = tela_l
                    janela.winfo_screenheight.return_value = tela_a
                    escolhida, escolhida_a = app_module._dimensao_de_tela(janela, largura, altura, piso)
                    self.assertLessEqual(escolhida, largura, "a funcao nao estica o pedido")
                    self.assertLessEqual(escolhida_a, altura, "a funcao nao estica o pedido")
                    self.assertGreater(escolhida, 0)
                    self.assertGreater(escolhida_a, 0)
                    if tela_l >= 240 and tela_a >= 240:
                        self.assertLessEqual(escolhida, tela_l, "a janela cabe na largura da tela")
                        self.assertLessEqual(escolhida_a, tela_a, "a janela cabe na altura da tela")
                    else:
                        self.assertEqual((largura, altura), (escolhida, escolhida_a), "tela sem medida: como era")
                    if tela_l - 40 >= largura and tela_a - 120 >= altura:
                        self.assertEqual((largura, altura), (escolhida, escolhida_a), "tela grande nao e cortada")
                    janela.geometry.assert_called_once_with(f"{escolhida}x{escolhida_a}")
                    self.assertEqual(2, len(janela.minsize.call_args[0]), "o piso e largura e altura")
                    piso_l, piso_a = janela.minsize.call_args[0]
                    self.assertLessEqual(piso_l, escolhida, "minsize maior que a janela corta a janela")
                    self.assertLessEqual(piso_a, escolhida_a, "minsize maior que a janela corta a janela")

    def test_a_tela_que_recusa_a_medida_nao_derruba_a_janela(self):
        janela = mock.Mock()
        janela.winfo_screenwidth.side_effect = tk.TclError("sem X")
        escolhida, escolhida_a = app_module._dimensao_de_tela(janela, 580, 620)
        self.assertEqual((580, 620), (escolhida, escolhida_a), "sem medida vale o tamanho de sempre")
        janela.geometry.assert_called_once_with("580x620")


class ControlesDeJanelaTests(PainelBase):
    """Os controles de janela tem de ser os mesmos no Windows e no Linux.

    O que aqui se amarra: cada botao da barra existe com o rotulo certo, recolher
    minimiza de verdade (sem sair da barra de tarefas), maximizar/restaurar guarda
    a geometria anterior e o rotulo acompanha, ha plano B quando o gerenciador de
    janelas do Linux nao conhece "zoomed", e a janela filha nao nasce fora da tela.
    """

    def test_a_barra_traz_recolher_maximizar_ocultar_e_sair(self):
        self.assertEqual("Recolher", self.app.min_button.cget("text"))
        self.assertEqual("Maximizar", self.app.max_button.cget("text"))
        self.assertEqual("Ocultar", self.app.hide_button.cget("text"))
        self.assertEqual("Sair", self.app.quit_button.cget("text"))

    def test_recolher_minimiza_sem_sumir_da_barra_de_tarefas(self):
        with mock.patch.object(self.root, "iconify") as minimizar:
            self.app._recolher_janela()
        minimizar.assert_called_once_with()
        self.assertFalse(self.app._panel_visible)
        self.assertFalse(FakeOverlay.instances[0].panel_visible)

    def test_maximizar_e_restaurar_guardam_a_geometria_e_o_rotulo(self):
        estado = {"valor": "normal"}

        def state(*args):
            if args:
                estado["valor"] = args[0]
                return None
            return estado["valor"]

        with mock.patch.object(self.root, "state", side_effect=state), mock.patch.object(
            self.root, "geometry", side_effect=lambda *args: "" if args else "900x700+10+10"
        ) as geometria:
            self.app._maximizar_janela()
            self.assertEqual("zoomed", estado["valor"])
            self.assertEqual("Restaurar", self.app.max_button.cget("text"))
            self.app._alternar_maximizacao()
        self.assertEqual("normal", estado["valor"])
        self.assertEqual("Maximizar", self.app.max_button.cget("text"))
        geometria.assert_any_call("900x700+10+10")

    def test_maximizar_tem_plano_b_quando_o_sistema_nao_conhece_zoomed(self):
        with mock.patch.object(self.root, "state", side_effect=tk.TclError("sem wm")), mock.patch.object(
            self.root, "attributes"
        ) as atributos, mock.patch.object(self.root, "geometry"):
            self.app._maximizar_janela()
        atributos.assert_any_call("-zoomed", True)

    def test_a_janela_principal_organiza_operacao_e_ajustes(self):
        abas = [
            self.app._notebook.tab(indice, "text")
            for indice in range(self.app._notebook.index("end"))
        ]
        self.assertEqual(["Operacao", "Ajustes"], abas)
        self.assertIs(self.app.update_frame.master, self.app._aba_ajustes)
        self.assertEqual("", self.app.update_frame.winfo_manager(), "o aviso nasce fora da tela")
        self.assertTrue(self.app._aba_operacao.winfo_children(), "a aba de operacao tem conteudo")

    def test_a_janela_do_celular_usa_duas_colunas_em_tela_larga(self):
        janela = tk.Toplevel(self.root)
        self.app._build_sms_window(janela, 900)
        self.assertTrue(self.app._sms_duas_colunas)
        self.assertEqual(0, int(self.app.sms_teste_frame.grid_info()["column"]))
        self.assertEqual(1, int(self.app.sms_api_frame.grid_info()["column"]))
        janela.destroy()

    def test_a_janela_do_celular_empilha_numa_coluna_quando_e_estreita(self):
        janela = tk.Toplevel(self.root)
        self.app._build_sms_window(janela)
        self.assertFalse(self.app._sms_duas_colunas)
        self.assertEqual(0, int(self.app.sms_api_frame.grid_info()["column"]))
        self.assertEqual(3, int(self.app.sms_api_frame.grid_info()["row"]))
        janela.destroy()

    def test_a_janela_filha_nunca_nasce_fora_da_tela(self):
        janela = mock.Mock()
        janela.winfo_reqwidth.return_value = 600
        janela.winfo_reqheight.return_value = 500
        janela.winfo_screenwidth.return_value = 800
        janela.winfo_screenheight.return_value = 600
        with mock.patch.object(self.root, "winfo_rootx", return_value=700), mock.patch.object(
            self.root, "winfo_rooty", return_value=500
        ):
            self.app._posicionar_janela_filha(janela, 120, 80)
        janela.geometry.assert_called_once_with("+200+100")


class JanelasTests(PainelBase):
    def test_logs_abrem_com_a_reserva_e_recebem_novas_linhas(self):
        self.app.log_event("linha antiga")
        self.app.open_logs()
        self.pump()
        self.app._logs_window.withdraw()
        self.assertIn("linha antiga", self.app.events_text.get("1.0", "end"))
        self.app.log_event("linha nova")
        self.pump()
        self.assertIn("linha nova", self.app.events_text.get("1.0", "end"))
        janela = self.app._logs_window
        self.app.open_logs()
        self.pump()
        self.assertIs(self.app._logs_window, janela)
        self.app._close_logs_window()
        self.assertIsNone(self.app._logs_window)
        self.assertIsNone(self.app.events_text)

    def test_reserva_de_log_e_limitada(self):
        reserva = []
        for indice in range(501):
            self.app._remember(reserva, f"l{indice}")
        self.assertEqual(len(reserva), 401)
        self.assertEqual(reserva[0], "l100")

    def abrir_acesso(self):
        if not app_module.MESSAGING_AVAILABLE:
            self.skipTest("a barra de mensagens nao esta disponivel neste computador")
        # cada caso comeca com a tela limpa: o Tk do caso anterior ainda pode ter a janela
        for fechar in (self.app._fechar_janela_de_acesso, self.app._close_sms_window):
            fechar()
        if self.app.messaging_config is None:
            self.app._init_messaging()
        self.app._abrir_janela_de_acesso()
        self.pump()
        self.assertIsNotNone(self.app._acesso_window, "a janela de acesso abriu")
        return self.app._acesso_window

    def test_as_janelas_altas_tem_um_corpo_que_rola(self):
        """A janela alta vem com moldura rolavel, nao com o conteudo colado nela (degrau 2).

        Sem a moldura, numa tela de notebook velha o botao de baixo fica abaixo da borda
        e o lojista nao alcanca a ultima linha. Aqui o que se confere e a estrutura: a
        janela tem um quadro de casca, dentro dele um canvas e uma barra, e o conteudo
        mora dentro do canvas -- entao o que passa da altura se alcancando rolando.
        """
        janela = self.abrir_acesso()
        self._conferer_corpo_rolavel(janela)
        self.app._fechar_janela_de_acesso()
        self.app.open_sms_panel()
        self.pump()
        self._conferer_corpo_rolavel(self.app._sms_window)
        self.app._close_sms_window()

    def test_remontar_a_janela_de_acesso_nao_empilha_barras_de_rolagem(self):
        """Acrescentar um programa remonta a janela: a moldura velha tem de sair junto."""
        janela = self.abrir_acesso()
        antes = self._conferer_corpo_rolavel(janela)
        self.app._acesso_codigo_var.set("LAUDA")
        self.app._acrescentar_programa_de_acesso()
        self.pump()
        depois = self._conferer_corpo_rolavel(janela)
        self.assertIsNot(antes, depois, "remontar refaz o corpo da janela")
        self.assertEqual(1, len(janela.winfo_children()), "a moldura velha nao ficou atras")
        self.assertIn("LAUDA", self.app._acesso_linhas)

    def test_o_painel_do_celular_explica_a_dependencia_do_gasparzinho(self):
        """A tela do celular nao promete envio sem o Gasparzinho pareado."""
        if not app_module.MESSAGING_AVAILABLE:
            self.skipTest("a barra de mensagens nao esta disponivel neste computador")
        self.app.open_sms_panel()
        self.pump()
        for termo in ("protetor de tela", "Gasparzinho", "pareie", "ainda nao participam", "CSO", "Ink Agenda"):
            self.assertIn(termo, self.app.sms_cta_var.get())
        for termo in ("Gasparzinho", "instalado", "pareado", "ainda nao participam", "CSO", "Ink Agenda"):
            self.assertIn(termo, self.app.msg_dependencia_var.get())
        self.assertEqual("Parear Gasparzinho", self.app.sms_parear_button.cget("text"))
        self.app._close_sms_window()

    def _conferer_corpo_rolavel(self, window):
        cascas = [filho for filho in window.winfo_children() if isinstance(filho, ttk.Frame)]
        self.assertEqual(1, len(cascas), "uma casca por janela")
        canvas = [filho for filho in cascas[0].winfo_children() if isinstance(filho, tk.Canvas)]
        barras = [filho for filho in cascas[0].winfo_children() if isinstance(filho, ttk.Scrollbar)]
        self.assertEqual(1, len(canvas), "a casca tem um canvas")
        self.assertEqual(1, len(barras), "a casca tem uma barra")
        self.assertNotEqual("", canvas[0].cget("yscrollcommand"), "a barra segue o canvas")
        self.assertNotEqual("", str(barras[0].cget("command")), "o canvas obedece a barra")
        for evento in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.assertNotEqual("", window.bind(evento), f"a roda do mouse rola esta janela: {evento}")
        itens = canvas[0].find_withtag("all")
        self.assertEqual(1, len(itens), "o conteudo inteiro mora num so quadro dentro do canvas")
        canvas[0].update_idletasks()
        regiao = [int(v) for v in canvas[0].cget("scrollregion").split()]
        self.assertEqual(4, len(regiao), "o canvas conhece a altura do conteudo")
        self.assertGreater(regiao[3], 0, "a regiao rolavel tem altura")
        return canvas[0]

    def test_as_janelas_altas_recebem_piso_de_tela(self):
        """Quem antes vinha com tamanho fixo agora recebe um piso que cabe na tela.

        O defeito que isto fecha: um ``minsize(540, 620)`` numa tela de 600 px de altura
        faz o gerenciador de janelas devolver a janela cortada, e o lojista nao ve o
        rodape. Aqui o piso nunca passa do que a janela pediu nem do que a tela tem.
        """
        tela_l = self.root.winfo_screenwidth()
        tela_a = self.root.winfo_screenheight()
        janelas = [(self.abrir_acesso(), 580, 620)]
        self.app.open_sms_panel()
        self.pump()
        janelas.append((self.app._sms_window, 900, 760))
        for janela, largura, altura in janelas:
            with self.subTest(janela=janela.title()):
                piso_l, piso_a = janela.minsize()
                self.assertGreater(piso_l, 0, "a janela tem piso")
                self.assertGreater(piso_a, 0, "a janela tem piso")
                self.assertLessEqual(piso_l, largura, "o piso nao passa do tamanho pedido")
                self.assertLessEqual(piso_a, altura, "o piso nao passa do tamanho pedido")
                if tela_a >= 240:
                    self.assertLessEqual(piso_a, tela_a, "o piso cabe na altura da tela")
                if tela_l >= 240:
                    self.assertLessEqual(piso_l, tela_l, "o piso cabe na largura da tela")
        self.app._close_sms_window()


class JanelasLogLongoTests(PainelBase):
    def test_log_longo_apaga_o_comeco(self):
        self.app.open_logs()
        self.app._logs_window.withdraw()
        texto = self.app.events_text
        texto.configure(state=tk.NORMAL)
        texto.insert("1.0", "\n".join(f"l{i}" for i in range(2000)) + "\n")
        texto.configure(state=tk.DISABLED)
        self.app._append(texto, "ultima")
        linhas = int(texto.index("end-1c").split(".")[0])
        self.assertLess(linhas, 2001)
        self.assertIn("ultima", texto.get("1.0", "end"))

    def test_ocultar_e_mostrar_o_painel(self):
        self.app.hide_window()
        self.assertFalse(self.app._panel_visible)
        self.assertFalse(FakeOverlay.instances[0].panel_visible)
        self.assertTrue(any("Painel minimizado." in l for l in self.app._events_backlog))
        self.app.show_panel()
        self.assertTrue(self.app._panel_visible)
        self.assertTrue(FakeOverlay.instances[0].panel_visible)

    def test_ocultar_na_bandeja(self):
        self.app.tray_icon = FakeTray()
        self.app.hide_window()
        self.assertTrue(any("Painel oculto na bandeja" in l for l in self.app._events_backlog))

    def test_abrir_pasta_de_dados(self):
        with mock.patch("sys.platform", "linux"), mock.patch.object(app_module.subprocess, "Popen") as popen:
            self.app._open_data_folder()
        self.assertEqual(popen.call_args.args[0][0], "xdg-open")

    def test_pasta_de_dados_com_erro_avisa(self):
        with mock.patch("sys.platform", "linux"), mock.patch.object(
            app_module.subprocess, "Popen", side_effect=OSError("sem gerenciador")
        ):
            with mock.patch.object(app_module.messagebox, "showerror") as erro:
                self.app._open_data_folder()
        erro.assert_called_once()

    def test_blackbox_em_desenvolvimento(self):
        with mock.patch.object(app_module.subprocess, "Popen") as popen:
            self.app.open_blackbox()
        self.assertEqual(popen.call_args.args[0], [sys.executable, "-m", "gaspar.blackbox"])

    def test_blackbox_empacotado_sem_executavel_avisa(self):
        with mock.patch.object(sys, "frozen", True, create=True), mock.patch.object(
            sys, "executable", str(Path(self.tmp.name) / "Gaspar.exe")
        ):
            with mock.patch.object(app_module.messagebox, "showinfo") as aviso:
                self.app.open_blackbox()
        aviso.assert_called_once()

    def test_blackbox_empacotado_abre_o_executavel_vizinho(self):
        base = Path(self.tmp.name) / "instalado"
        base.mkdir()
        alvo = base / "gaspar_blackbox.exe"
        alvo.write_bytes(b"x")
        with mock.patch.object(sys, "frozen", True, create=True), mock.patch.object(
            sys, "executable", str(base / "Gaspar.exe")
        ), mock.patch.object(sys, "platform", "win32"), mock.patch.object(
            app_module.subprocess, "Popen"
        ) as popen:
            self.app.open_blackbox()
        self.assertEqual(popen.call_args.args[0], [str(alvo)])
        self.assertEqual(popen.call_args.kwargs["cwd"], str(base))

    def test_bandeja_indisponivel_fica_no_log(self):
        with mock.patch.object(app_module, "create_tray", return_value=(None, "sem pystray")):
            self.app._init_tray()
        self.assertTrue(any("Bandeja do sistema indisponivel: sem pystray" in l for l in self.app._system_backlog))

    def test_abrir_minimizado_com_bandeja_esconde(self):
        self.app.start_minimized = True
        with mock.patch.object(app_module, "create_tray", return_value=(FakeTray(), None)):
            self.app._init_tray()
        self.assertEqual(self.root.state(), "withdrawn")

    def test_abrir_minimizado_sem_bandeja_mostra(self):
        self.app.start_minimized = True
        with mock.patch.object(app_module, "create_tray", return_value=(None, "sem pystray")):
            self.app._init_tray()
        self.assertIn(self.root.state(), ("normal", "zoomed"))
        self.app.hide_window()

    def test_ui_respeita_o_fechamento(self):
        chamada = mock.Mock()
        self.app.ui(chamada, 1, 2)
        self.pump()
        chamada.assert_called_once_with(1, 2)
        self.app.closing = True
        self.app.ui(chamada, 3)
        self.pump()
        chamada.assert_called_once_with(1, 2)

    def test_sinal_sonoro_nao_quebra(self):
        self.app._bell()
        self.pump()

    def test_sair_encerra_tudo_e_salva(self):
        self.app.engine = FakeEngine(running=True)
        sobreposicao = FakeOverlay.instances[0]
        bandeja = FakeTray()
        self.app.tray_icon = bandeja
        self.app._update_vigia = mock.Mock()
        self.app.sms_bridge = FakeBridge()
        self.app.sms_server = SimpleNamespace(stop=mock.Mock())
        barra = ServicoMensagensFalso(MessagingConfig(enabled=True))
        self.app.messaging_service = barra
        self.app.quit()
        self.assertTrue(self.app.closing)
        self.assertEqual(self.app.engine.stopped, 1)
        self.assertTrue(sobreposicao.destroyed)
        self.assertEqual(bandeja.stopped, 1)
        self.app._update_vigia.parar.assert_called_once()
        self.assertEqual(self.app.sms_bridge.stopped, 1)
        self.assertEqual(1, barra.fechado)
        self.assertIsNone(self.app.messaging_service)
        self.assertTrue(self.arquivo_config())
        self.app.quit()


if __name__ == "__main__":
    unittest.main()
