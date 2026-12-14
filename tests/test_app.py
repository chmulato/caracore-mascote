# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Cara Core Informática - Christian Vladimir Uhdre Mulato

"""Painel do Gaspar: constroi a janela de verdade, escondida, com dados temporarios.

Os testes de tela pulam quando nao ha display (a esteira Linux roda sob xvfb).
Nada aqui abre porta fixa, toca no hosts real ou inicia a bandeja de verdade.
"""

from __future__ import annotations

import base64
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

from PIL import Image

from gaspar import app as app_module
from gaspar import i18n
from gaspar import updates
from gaspar.messaging.config import MessagingConfig
from gaspar.messaging.service import DB_FILENAME as MESSAGING_DB_FILENAME
from gaspar.messaging.transport import Health
from gaspar.messaging.vault import KEY_FILENAME as MESSAGING_KEY_FILENAME, Vault
from gaspar.paths import data_dir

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


def servidor_falso(erro: Exception | None = None):
    class Servidor:
        instancias: list["Servidor"] = []

        def __init__(self, config, on_diagnostic=None, on_log=None, on_pairing=None):
            self.port = 8788
            self.stopped = 0
            self.iniciado = 0
            self.on_diagnostic = on_diagnostic
            self.on_log = on_log
            self.on_pairing = on_pairing
            Servidor.instancias.append(self)
            if erro is not None:
                raise erro

        def start(self):
            self.iniciado += 1

        def stop(self):
            self.stopped += 1

    return Servidor


class ArmazemFalso:
    """O que a janela do celular pergunta a fila: contagem e ultimos envios."""

    def counts(self) -> dict:
        return {}

    def recent(self, limit=8) -> list:
        return []


class ServicoMensagensFalso:
    """Imita ``MessagingService`` sem fila e sem porta: so conta os passos.

    O cofre e o registro entram de mentira mas funcionando, porque a tela pergunta
    a saude por origem e reusa o motorista vivo na hora de conferir o acesso.
    """

    criados: list["ServicoMensagensFalso"] = []

    def __init__(self, config=None):
        self.config = config if config is not None else MessagingConfig(enabled=True)
        self.iniciado = 0
        self.fechado = 0
        self.abriu_porta = None
        self.port = 8767
        self.registry = RegistroFalso()
        self.store = ArmazemFalso()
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


def textos_de_botoes(widget) -> list[str]:
    achados: list[str] = []
    for filho in widget.winfo_children():
        if isinstance(filho, ttk.Button):
            achados.append(str(filho.cget("text")))
        achados.extend(textos_de_botoes(filho))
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
        # timer pendente do ciclo do celular viraria "invalid command name" no Tcl
        # depois do root.destroy(); cancela com o interpretador ainda vivo
        self._cancelar_timers()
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
            "Cara Core Informatica",
            "qualquer programa",
            "unica porta local",
            "Gasparzinho",
            "instalado",
            "pareado",
        ):
            self.assertIn(termo, texto)
        for nome_de_produto in ("PDV", "Hub", "CSO", "Ink Agenda"):
            self.assertNotIn(nome_de_produto, texto)
        self.assertEqual("Abrir celular e pareamento", self.app.cta_button.cget("text"))
        self.app.cta_button.invoke()
        self.pump()
        self.assertIsNotNone(self.app._sms_window, "o CTA abre o painel do celular")
        self.app._close_sms_window()

    def test_o_cabecalho_diz_o_papel_e_a_dependencia_do_gasparzinho(self):
        """O topo da janela apresenta o Gaspar como protetor de tela e diz o que falta."""
        self.assertEqual("Protetor de tela da Cara Core", self.app.cabecalho_papel_var.get())
        texto = self.app.cabecalho_dependencia_var.get()
        for termo in (
            "protetor de tela",
            "porta local",
            "qualquer programa",
            "Gasparzinho",
            "instalado",
            "pareado",
        ):
            self.assertIn(termo, texto)
        for nome_de_produto in ("PDV", "Hub", "CSO", "Ink Agenda"):
            self.assertNotIn(nome_de_produto, texto)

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


class LayoutResponsivoTests(PainelBase):
    def test_o_cabecalho_tem_o_menu_sanduiche_desenhado_e_o_status_rapido(self):
        linhas = [
            item
            for item in self.app._menu_botao.find_all()
            if self.app._menu_botao.type(item) == "line"
        ]
        self.assertEqual(3, len(linhas), "o icone e desenhado, sem depender de fonte")
        self.assertIn("Celular", self.app.quick_status_var.get())
        self.assertIn("Canal 2.0", self.app.quick_status_var.get())

    def test_o_menu_sanduiche_abre_as_cinco_secoes_e_fecha_de_novo(self):
        self.assertFalse(self.app._menu_aberto)
        self.assertEqual("", self.app._menu_quadro.winfo_manager())
        self.app._alternar_menu()
        self.assertTrue(self.app._menu_aberto)
        self.assertNotEqual("", self.app._menu_quadro.winfo_manager())
        rotulos = [
            str(filho.cget("text"))
            for filho in self.app._menu_quadro.winfo_children()
            if isinstance(filho, ttk.Button)
        ]
        for termo in (
            "Inicio - protetor de tela e canais",
            "Celular e pareamento",
            "Caixa de e-mail",
            "Canais e permissoes",
            "Diagnostico",
        ):
            self.assertIn(termo, rotulos)
        self.app._alternar_menu()
        self.assertFalse(self.app._menu_aberto)
        self.assertEqual("", self.app._menu_quadro.winfo_manager())

    def test_o_corte_de_768_separa_o_painel_compacto_do_de_mesa(self):
        self.app._aplicar_layout(767)
        self.assertTrue(self.app._layout_compacto, "abaixo de 768px o painel empilha")
        self.app._aplicar_layout(768)
        self.assertFalse(self.app._layout_compacto, "de 768px para cima e o painel de mesa")

    def test_no_compacto_os_cartoes_empilham_numa_coluna_sem_estourar(self):
        self.app._aplicar_layout(640)
        protetor = self.app._cartao_protetor.grid_info()
        pdv = self.app._cartao_pdv.grid_info()
        self.assertEqual((0, 0), (int(protetor["row"]), int(protetor["column"])))
        self.assertEqual((1, 0), (int(pdv["row"]), int(pdv["column"])))
        quebra = int(self.app._cta_texto_label.cget("wraplength"))
        self.assertLessEqual(quebra, 640 - 40, "o texto quebra dentro da janela estreita")

    def test_no_desktop_os_cartoes_ficam_lado_a_lado(self):
        self.app._aplicar_layout(1024)
        protetor = self.app._cartao_protetor.grid_info()
        pdv = self.app._cartao_pdv.grid_info()
        self.assertEqual((0, 0), (int(protetor["row"]), int(protetor["column"])))
        self.assertEqual((0, 1), (int(pdv["row"]), int(pdv["column"])))
        larga = int(self.app._cta_texto_label.cget("wraplength"))
        self.app._aplicar_layout(640)
        estreita = int(self.app._cta_texto_label.cget("wraplength"))
        self.assertNotEqual(larga, estreita, "a quebra de linha acompanha a largura")
        self.assertLessEqual(larga, 1024 - 40, "no desktop o texto cabe na metade da janela")
        self.assertLessEqual(estreita, 640 - 40, "no compacto o texto cabe na coluna unica")

    def test_o_menu_se_recolhe_sozinho_quando_a_janela_fica_estreita(self):
        self.app._aplicar_layout(1024)
        self.app._alternar_menu()
        self.assertTrue(self.app._menu_aberto)
        self.app._aplicar_layout(700)
        self.assertFalse(self.app._menu_aberto, "no compacto o menu nao come a dobra")
        self.assertEqual("", self.app._menu_quadro.winfo_manager())

    def test_o_cta_e_a_primeira_dobra_da_operacao(self):
        filhos = self.app._aba_operacao.pack_slaves()
        self.assertIs(self.app._cta_quadro, filhos[0], "o CTA vem antes de tudo na aba")
        self.assertEqual("Abrir celular e pareamento", self.app.cta_button.cget("text"))
        self.assertEqual("Accent.TButton", str(self.app.cta_button.cget("style")))

    def test_a_secao_celular_do_menu_abre_o_painel_e_recolhe_o_menu(self):
        self.app._alternar_menu()
        self.app._menu_abrir_celular()
        self.pump()
        self.assertIsNotNone(self.app._sms_window)
        self.assertFalse(self.app._menu_aberto)
        self.app._close_sms_window()

    def test_o_status_do_cabecalho_reserva_largura_antes_do_titulo(self):
        filhos = self.app._cabecalho_frame.pack_slaves()
        self.assertIs(self.app._lado_cabecalho, filhos[0], "o bloco da direita entra primeiro no pack")
        for largura in (640, 760, 768, 960, 1024, 1280):
            self.app._aplicar_layout(largura)
            self.root.update_idletasks()
            esperado = max(150, min(300, largura // 3))
            self.assertEqual(esperado, int(self.app._quick_status_label.cget("wraplength")))
            medida = self.app._quick_status_label.winfo_reqwidth()
            self.assertGreaterEqual(medida, 120, f"o status nao pode virar um fio em {largura}px")
            self.assertLessEqual(medida, largura - 40, f"o status estoura a janela em {largura}px")

    def test_no_compacto_o_hero_nao_deixa_coluna_fantasma(self):
        self.app._aplicar_layout(640)
        self.assertEqual(
            0,
            int(self.app._hero_frame.grid_columnconfigure(1)["weight"]),
            "no compacto a coluna 1 vazia nao pode comer metade da largura",
        )
        self.assertEqual(
            (1, 0),
            (
                int(self.app._cartao_pdv.grid_info()["row"]),
                int(self.app._cartao_pdv.grid_info()["column"]),
            ),
            "no compacto o PDV fica abaixo do protetor, na coluna unica",
        )
        self.app._aplicar_layout(1024)
        self.assertEqual(1, int(self.app._hero_frame.grid_columnconfigure(1)["weight"]))
        self.assertEqual(0, int(self.app._cartao_protetor.grid_info()["row"]))
        self.assertEqual(1, int(self.app._cartao_pdv.grid_info()["column"]))

    def test_as_quebras_de_texto_cabem_nas_larguras_suportadas(self):
        alvos = (
            ("cta", "_cta_texto_label"),
            ("cartao do pdv", "_cta_pdv_texto_label"),
            ("cabecalho", "_cabecalho_dependencia_label"),
            ("status rapido", "_quick_status_label"),
            ("aviso da tela", "_screen_aviso_label"),
            ("dica da barra", "_dica_barra_label"),
        )
        for largura in (760, 900, 1024, 1280):
            self.app._aplicar_layout(largura)
            self.root.update_idletasks()
            for nome, atributo in alvos:
                rotulo = getattr(self.app, atributo)
                self.assertLessEqual(
                    rotulo.winfo_reqwidth(),
                    largura - 40,
                    f"o texto {nome} nao cabe em {largura}px",
                )

    def test_o_menu_sanduiche_responde_ao_teclado_e_ao_escape(self):
        self.assertEqual(1, int(self.app._menu_botao.cget("takefocus")))
        # O Tk descarta FocusIn/FocusOut gerados por codigo: o anel so acende
        # com foco de teclado de verdade, entao o teste mapeia a janela e foca.
        self.root.deiconify()
        self.root.update_idletasks()
        self.app._menu_botao.focus_force()
        self.root.update()
        self.assertEqual("normal", self.app._menu_botao.itemcget(self.app._menu_foco, "state"))
        primeiro = self.app._menu_botoes[0]
        with mock.patch.object(primeiro, "focus_set") as focar:
            self.app._menu_botao.event_generate("<Return>")
            self.assertTrue(self.app._menu_aberto, "Enter abre o menu")
            focar.assert_called_once()
        with mock.patch.object(self.app._menu_botao, "focus_set") as voltar:
            self.root.event_generate("<Escape>")
            self.assertFalse(self.app._menu_aberto, "Escape fecha o menu")
            voltar.assert_called_once()
        self.root.focus_force()
        self.root.update()
        self.assertEqual("hidden", self.app._menu_botao.itemcget(self.app._menu_foco, "state"))
        self.root.withdraw()

    def test_a_primeira_dobra_nao_repete_os_destinos_do_menu(self):
        acoes = self.app.action_button.master
        self.assertEqual(
            [self.app.action_button],
            acoes.pack_slaves(),
            "So o controle principal fica na barra de acoes; o celular fica no CTA e o diagnostico no menu",
        )

    def test_a_janela_do_celular_nasce_com_os_ajustes_tecnicos_recolhidos(self):
        janela = tk.Toplevel(self.root)
        self.app._build_sms_window(janela, 767)
        self.assertEqual("", self.app.sms_avancado_frame.winfo_manager())
        self.assertEqual("Mostrar ajustes tecnicos", self.app.sms_avancado_botao.cget("text"))
        self.assertEqual(3, len(self.app._sms_actions.pack_slaves()), "procurar, parear e avancado")
        for rotulo in self.app._sms_wraps_span:
            self.assertLessEqual(int(rotulo.cget("wraplength")), 767 - 40)
        self.app._alternar_avancado_do_celular()
        self.assertNotEqual("", self.app.sms_avancado_frame.winfo_manager())
        self.assertEqual("Ocultar ajustes tecnicos", self.app.sms_avancado_botao.cget("text"))
        self.app._alternar_avancado_do_celular()
        self.assertEqual("", self.app.sms_avancado_frame.winfo_manager())
        janela.destroy()

    def test_a_janela_do_celular_recalcula_a_quebra_ao_encolher(self):
        janela = tk.Toplevel(self.root)
        janela.geometry("900x760")
        self.app._build_sms_window(janela, 900)
        self.pump()
        largura_real = janela.winfo_width()
        self.assertGreaterEqual(largura_real, 860, "a janela mapeada segue a largura pedida")
        self.assertEqual(
            max(260, largura_real - 70),
            int(self.app._sms_wraps_span[0].cget("wraplength")),
            "a quebra de texto acompanha a largura real medida da janela",
        )
        janela.event_generate("<Configure>", width=760, height=640)
        self.pump()
        self.assertEqual(760 - 70, int(self.app._sms_wraps_span[0].cget("wraplength")))
        janela.event_generate("<Configure>", width=300, height=640)
        self.pump()
        self.assertEqual(290, int(self.app._sms_wraps_span[0].cget("wraplength")))
        janela.destroy()

    def test_a_janela_dos_canais_quebra_o_texto_e_mantem_os_botoes(self):
        if not app_module.MESSAGING_AVAILABLE:
            self.skipTest("a barra de mensagens nao esta disponivel neste computador")
        if self.app.messaging_config is None:
            self.app._init_messaging()
        self.app._open_meios_window()
        self.pump()
        janela = self.app._meios_window
        try:
            rodape = self.app._meios_wraps[0]
            self.assertEqual(480, int(rodape.cget("wraplength")))
            janela.event_generate("<Configure>", width=440, height=620)
            self.pump()
            self.assertEqual(360, int(rodape.cget("wraplength")))
            self.assertLessEqual(rodape.winfo_reqwidth(), 440 - 40)
            rotulo = self.app._meio_rotulos[0]
            self.assertGreaterEqual(int(rotulo.cget("wraplength")), 150)
            self.assertLessEqual(rotulo.winfo_reqwidth(), 440 - 40)

            def botoes_com_texto(widget, texto):
                achados = []
                for filho in widget.winfo_children():
                    if isinstance(filho, ttk.Button) and str(filho.cget("text")) == texto:
                        achados.append(filho)
                    achados.extend(botoes_com_texto(filho, texto))
                return achados

            for texto in ("Salvar", "Fechar"):
                achados = botoes_com_texto(janela, texto)
                self.assertEqual(1, len(achados), f"o botao {texto} existe uma vez")
                self.assertLessEqual(
                    achados[0].winfo_reqwidth(), 440 - 40, f"o botao {texto} cabe sem rolagem horizontal"
                )
        finally:
            self.app._close_meios_window()

    def test_o_menu_leva_cada_entrada_ao_seu_cartao(self):
        if not app_module.MESSAGING_AVAILABLE:
            self.skipTest("a barra de mensagens nao esta disponivel neste computador")
        if self.app.messaging_config is None:
            self.app._init_messaging()

        def canvas_da_janela(janela):
            for filho in janela.winfo_children():
                if isinstance(filho, ttk.Frame):
                    for neto in filho.winfo_children():
                        if isinstance(neto, tk.Canvas):
                            return neto
            return None

        self.app._menu_abrir_caixa_de_email()
        self.pump()
        try:
            canvas = canvas_da_janela(self.app._meios_window)
            self.assertIsNotNone(canvas)
            self.assertGreater(
                canvas.yview()[0], 0.0, "a entrada de e-mail rola ate a caixa de e-mail"
            )
        finally:
            self.app._close_meios_window()
        self.app._menu_abrir_canais()
        self.pump()
        try:
            canvas = canvas_da_janela(self.app._meios_window)
            self.assertEqual(0.0, canvas.yview()[0], "a entrada de canais abre no topo")
        finally:
            self.app._close_meios_window()

    def test_a_janela_de_acesso_quebra_o_texto_dentro_do_piso_de_460(self):
        """A 480 px, dentro do piso de 460, nenhum texto some pela direita."""
        if not app_module.MESSAGING_AVAILABLE:
            self.skipTest("a barra de mensagens nao esta disponivel neste computador")
        if self.app.messaging_config is None:
            self.app._init_messaging()
        self.app._abrir_janela_de_acesso()
        self.pump()
        janela = self.app._acesso_window
        self.assertIsNotNone(janela, "a janela de acesso abriu")
        try:
            self.assertTrue(self.app._acesso_wraps, "os textos de apoio entram no reflow")
            for largura in (480, 460):
                janela.event_generate("<Configure>", width=largura, height=600)
                janela.update_idletasks()
                esperado = max(180, largura - 70)
                for alvo in self.app._acesso_wraps:
                    self.assertEqual(
                        esperado,
                        int(alvo.cget("wraplength")),
                        f"a quebra acompanha a janela de {largura}px",
                    )
                    self.assertLessEqual(
                        alvo.winfo_reqwidth(),
                        largura - 40,
                        f"o texto nao passa da margem em {largura}px",
                    )
        finally:
            self.app._fechar_janela_de_acesso()


class IdiomaTests(PainelBase):
    def setUp(self):
        super().setUp()
        self.addCleanup(i18n.definir_idioma, "pt-BR")

    def test_catalogo_responde_no_idioma_pedido_e_cai_no_portugues_quando_falta(self):
        tradutor = i18n.Tradutor(
            {
                "pt-BR": {"oi": "Oi", "so_pt": "So no portugues", "bem_vindo": "Ola, {nome}"},
                "en": {"oi": "Hi", "bem_vindo": "Hello, {nome}"},
            },
            idioma="en",
        )
        self.assertEqual("Hi", tradutor.texto("oi"))
        self.assertEqual("So no portugues", tradutor.texto("so_pt"), "a chave ausente cai no pt-BR")
        self.assertEqual("Hello, Ana", tradutor.texto("bem_vindo", nome="Ana"))
        self.assertEqual("Hello, {nome}", tradutor.texto("bem_vindo", faltando="x"))
        self.assertEqual("chave.inexistente", tradutor.texto("chave.inexistente"))
        self.assertEqual("pt-BR", i18n.Tradutor(idioma="fr").idioma, "idioma desconhecido volta ao padrao")

    def test_o_painel_abre_em_portugues_por_padrao(self):
        self.assertEqual("pt-BR", i18n.idioma_atual())
        self.assertEqual("Abrir celular e pareamento", self.app.cta_button.cget("text"))
        self.assertEqual("Ativar", self.app.action_button.cget("text"))

    def test_troca_ao_vivo_para_ingles_repinta_a_tela_e_guarda_a_escolha(self):
        self.app.language_var.set(i18n.ROTULOS_DE_IDIOMA["en"])
        self.app._on_language_change()
        self.pump()
        self.assertEqual("en", i18n.idioma_atual())
        self.assertEqual("Open phone and pairing", self.app.cta_button.cget("text"))
        self.assertEqual("Operation", self.app._notebook.tab(0, "text"))
        self.assertEqual("Settings", self.app._notebook.tab(1, "text"))
        self.assertEqual("Stopped", self.app.sim_var.get())
        self.assertEqual("Activate", self.app.action_button.cget("text"))
        self.assertIn("Channel 2.0", self.app.quick_status_var.get())
        self.assertEqual("en", self.arquivo_config()["language"])

        self.app.language_var.set(i18n.ROTULOS_DE_IDIOMA["pt-BR"])
        self.app._on_language_change()
        self.assertEqual("Abrir celular e pareamento", self.app.cta_button.cget("text"))
        self.assertEqual("pt-BR", self.arquivo_config()["language"])

    def test_painel_abre_em_ingles_quando_a_configuracao_pede(self):
        alvo = Path(os.environ["GASPAR_HOME"]) / "config.json"
        alvo.parent.mkdir(parents=True, exist_ok=True)
        alvo.write_text(json.dumps({"language": "en"}), encoding="utf-8")
        app = self.reconstruir()
        self.assertEqual("en", app.settings.language)
        self.assertEqual("Open phone and pairing", app.cta_button.cget("text"))
        self.assertEqual("Settings", app._notebook.tab(1, "text"))

    def test_idioma_desconhecido_na_configuracao_volta_para_o_portugues(self):
        alvo = Path(os.environ["GASPAR_HOME"]) / "config.json"
        alvo.parent.mkdir(parents=True, exist_ok=True)
        alvo.write_text(json.dumps({"language": "fr"}), encoding="utf-8")
        app = self.reconstruir()
        self.assertEqual("pt-BR", app.settings.language)
        self.assertEqual("Abrir celular e pareamento", app.cta_button.cget("text"))

    def test_catalogo_tem_as_mesmas_chaves_nos_dois_idiomas(self):
        self.assertEqual(
            set(i18n.CATALOGOS["pt-BR"]),
            set(i18n.CATALOGOS["en"]),
            "uma chave sem par deixaria a tela pela metade no outro idioma",
        )

    def test_a_janela_do_celular_aberta_repinta_ao_trocar_o_idioma(self):
        self.app._init_sms()
        self.app.open_sms_panel()
        self.pump()
        janela = self.app._sms_window
        janela.withdraw()
        try:
            self.assertEqual("Gaspar - Celular / SMS", janela.title())
            self.assertEqual("Parear Gasparzinho", self.app.sms_parear_button.cget("text"))
            self.assertEqual("Pareamento do celular desligado", self.app.sms_status_var.get())
            self.assertIn("sem chave do celular", self.app.sms_detail_var.get())
            self.assertIn("1. No celular, abra o Gasparzinho.", self.app.sms_qr_instrucoes_var.get())
            self.assertIn("Ultimos envios", str(self.app.sms_text.master.cget("text")))

            self.app.language_var.set(i18n.ROTULOS_DE_IDIOMA["en"])
            self.app._on_language_change()
            self.pump()
            self.assertEqual("Gaspar - Phone / SMS", janela.title())
            self.assertEqual("Pair Gasparzinho", self.app.sms_parear_button.cget("text"))
            self.assertEqual("Phone pairing off", self.app.sms_status_var.get())
            self.assertIn("1. On the phone, open Gasparzinho.", self.app.sms_qr_instrucoes_var.get())
            self.assertIn("Recent sends", str(self.app.sms_text.master.cget("text")))

            self.app.language_var.set(i18n.ROTULOS_DE_IDIOMA["pt-BR"])
            self.app._on_language_change()
            self.assertEqual("Gaspar - Celular / SMS", janela.title())
            self.assertEqual("Parear Gasparzinho", self.app.sms_parear_button.cget("text"))
            self.assertEqual("Pareamento do celular desligado", self.app.sms_status_var.get())
        finally:
            self.app._close_sms_window()

    def test_a_janela_de_acesso_aberta_repinta_ao_trocar_o_idioma(self):
        if not app_module.MESSAGING_AVAILABLE:
            self.skipTest("a barra de mensagens nao esta disponivel neste computador")
        alvo = Path(os.environ["GASPAR_HOME"]) / "messaging.json"
        alvo.parent.mkdir(parents=True, exist_ok=True)
        alvo.write_text(
            json.dumps({"transports": {"PDV": "", "HUB": ""}}), encoding="utf-8"
        )
        self.app._init_messaging()
        self.app._abrir_janela_de_acesso()
        self.pump()
        janela = self.app._acesso_window
        self.assertIsNotNone(janela, "a janela de acesso abriu")
        janela.withdraw()
        try:
            textos = textos_de_rotulos(janela)
            self.assertEqual(2, textos.count("Chave do programa"))
            self.assertIn("Codigo do programa:", textos)
            self.assertNotIn("Chave de assinatura", textos)
            self.app.language_var.set(i18n.ROTULOS_DE_IDIOMA["en"])
            self.app._on_language_change()
            self.pump()
            self.assertEqual("Gaspar - program access", janela.title())
            textos = textos_de_rotulos(janela)
            self.assertEqual(2, textos.count("Program key"))
            self.assertIn("Program code:", textos)
            self.assertNotIn("Signature key", textos)
        finally:
            self.app._fechar_janela_de_acesso()

    def test_a_janela_de_registros_aberta_repinta_ao_trocar_o_idioma(self):
        self.app.open_logs()
        self.pump()
        janela = self.app._logs_window
        janela.withdraw()
        try:
            self.assertEqual("Gaspar - Registros", janela.title())
            self.assertEqual("Eventos", self.app._logs_notebook.tab(0, "text"))
            self.app.language_var.set(i18n.ROTULOS_DE_IDIOMA["en"])
            self.app._on_language_change()
            self.assertEqual("Gaspar - Records", janela.title())
            self.assertEqual("Events", self.app._logs_notebook.tab(0, "text"))
            self.assertEqual("System", self.app._logs_notebook.tab(1, "text"))
            botoes = []

            def juntar_botoes(widget):
                for filho in widget.winfo_children():
                    if isinstance(filho, ttk.Button):
                        botoes.append(str(filho.cget("text")))
                    juntar_botoes(filho)

            juntar_botoes(janela)
            self.assertIn("Open data folder", botoes)
            self.assertIn("Close", botoes)
        finally:
            self.app._close_logs_window()

    def test_o_proximo_passo_da_caixa_corrige_o_texto_e_mantem_os_termos_da_casa(self):
        bloco = {"enabled": True}
        texto = self.app._proximo_passo_da_caixa(bloco)
        self.assertTrue(texto.startswith("A caixa de e-mail ainda precisa de um ajuste: "))
        self.assertTrue(
            texto.endswith(
                ". O que voce ja digitou continua guardado; complete e clique em Salvar de novo."
            )
        )
        for termo in ("digite a senha de aplicativo", "eu procuro o servidor sozinho", "traga a chave da ponte"):
            self.assertIn(termo, texto)

        self.app.language_var.set(i18n.ROTULOS_DE_IDIOMA["en"])
        self.app._on_language_change()
        texto_en = self.app._proximo_passo_da_caixa(bloco)
        self.assertIn("app password", texto_en)
        self.assertIn("bridge key", texto_en)
        self.assertTrue(texto_en.endswith("complete it and click Save again."))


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



class BaseDaBarra(PainelBase):
    """Arquivo da barra com dois programas e o painel lendo esse mesmo arquivo."""

    PROGRAMAS = ("PDV", "HUB")

    def setUp(self):
        super().setUp()
        if not app_module.MESSAGING_AVAILABLE:
            self.skipTest("a barra de mensagens nao esta disponivel neste computador")

    def arquivo_da_barra(self) -> Path:
        return Path(os.environ["GASPAR_HOME"]) / "messaging.json"

    def gravar_barra(self, **campos) -> dict:
        dados = {"transports": {nome: "" for nome in self.PROGRAMAS}}
        dados.update(campos)
        self.arquivo_da_barra().parent.mkdir(parents=True, exist_ok=True)
        self.arquivo_da_barra().write_text(json.dumps(dados), encoding="utf-8")
        return dados

    def ler_barra(self) -> dict:
        return json.loads(self.arquivo_da_barra().read_text(encoding="utf-8"))

    def recarregar_barra(self):
        self.app._init_messaging()
        return self.app.messaging_config

    def bloco_do_canal(self, nome: str) -> dict:
        return self.ler_barra()["transport_settings"][nome]


class PareamentoDoCelularTests(BaseDaBarra):
    """A janela do celular e o QR: o pareamento preenche tudo sem digitacao."""

    SEGREDO = "segredo-de-pareamento-de-mentirinha"
    CHAVE_PUBLICA = base64.b64encode(bytes(range(32, 64))).decode("ascii")

    def setUp(self):
        super().setUp()
        if not app_module.SMS_AVAILABLE:
            self.skipTest("o pareamento do celular nao esta disponivel neste computador")
        self.app._init_sms()
        self._cancelar_timers()
        self.janela = self.abrir_painel_sms()

    def test_a_janela_nasce_com_o_pareamento_desligado(self):
        self.assertEqual("Pareamento do celular desligado", self.app.sms_status_var.get())
        self.assertEqual("Parear Gasparzinho", self.app.sms_parear_button.cget("text"))
        self.assertIn("fila 0", self.app.sms_detail_var.get())
        self.assertIn("sem chave do celular", self.app.sms_detail_var.get())

    def test_sem_a_porta_ligada_o_qr_ensina_a_ligar(self):
        self.assertIsNone(self.app.sms_server)
        with mock.patch.object(app_module.messagebox, "showinfo") as aviso:
            self.app._on_show_qr()
        aviso.assert_called_once()
        self.assertIn("Ligue o pareamento", aviso.call_args.args[1])
        self.assertIsNone(self.app._sms_qr_window)

    def test_o_qr_mostra_as_instrucoes_e_o_prazo_de_quinze_minutos(self):
        self.app.sms_server = SimpleNamespace(stop=mock.Mock())
        with mock.patch.object(app_module, "lan_ip", return_value="192.168.0.10"), mock.patch.object(
            app_module, "make_qr", return_value=Image.new("1", (12, 12))
        ):
            self.app._on_show_qr()
            self.pump()
            janela = self.app._sms_qr_window
            self.assertIsNotNone(janela, "o QR abriu")
            janela.withdraw()
            try:
                self.assertEqual("Parear celular", janela.title())
                self.assertIn(
                    "1. No celular, abra o Gasparzinho.",
                    self.app.sms_qr_instrucoes_var.get(),
                )
                textos = textos_de_rotulos(janela)
                self.assertIn("O codigo vale por 15 minutos.", textos)
                self.assertIn("Gerar novo QR", textos_de_botoes(janela))

                self.app.language_var.set(i18n.ROTULOS_DE_IDIOMA["en"])
                self.app._on_language_change()
                self.pump()
                self.assertEqual("Pair phone", janela.title())
                self.assertIn(
                    "1. On the phone, open Gasparzinho.",
                    self.app.sms_qr_instrucoes_var.get(),
                )
                self.assertIn("The code is valid for 15 minutes.", textos_de_rotulos(janela))

                self.app._on_show_qr()
                self.assertIs(janela, self.app._sms_qr_window, "o QR aberto e reaproveitado")
            finally:
                self.app._close_qr_window()

    def test_o_qr_lido_sela_segredo_chave_e_email_sem_digitacao(self):
        self.recarregar_barra()
        self.app._aplicar_pareamento(
            {
                "shared_secret_b64": self.SEGREDO,
                "phone_host": "192.168.0.9",
                "phone_port": 49998,
                "phone_public_key_b64": self.CHAVE_PUBLICA,
            }
        )
        self.pump()
        arquivo = self.ler_barra()
        self.assertNotIn(self.SEGREDO, json.dumps(arquivo), "segredo nao pode ir para o disco em claro")

        celular = self.bloco_do_canal("android_lan")
        self.assertTrue(celular["ligada"])
        self.assertEqual("192.168.0.9", celular["host"])
        self.assertEqual("49998", celular["porta"])
        self.assertEqual(self.CHAVE_PUBLICA, celular["chave_celular"])
        cofre = Vault.load_or_create(data_dir() / MESSAGING_KEY_FILENAME)
        self.assertEqual(self.SEGREDO, cofre.open(celular["segredo_sealed"]))

        email = self.bloco_do_canal("smtp_email")
        self.assertEqual(self.SEGREDO, cofre.open(email["bridge_key_sealed"]))
        for chave, valor in (
            ("smtp_host", "smtps.uhserver.com"),
            ("smtp_port", "465"),
            ("smtp_security", "ssl"),
            ("imap_host", "imap.uhserver.com"),
            ("imap_port", "993"),
            ("mailbox", "INBOX"),
        ):
            self.assertEqual(valor, email[chave], chave)

        self.assertEqual("192.168.0.9", self.app.sms_config.phone_host)
        self.assertEqual(49998, self.app.sms_config.phone_port)
        self.assertTrue(
            any(
                "Celular pareado: segredo selado no cofre e ajustes do canal preenchidos." in linha
                for linha in self.app._events_backlog
            )
        )

    def test_novo_pareamento_renova_a_chave_da_ponte_de_email(self):
        self.recarregar_barra()
        cofre = Vault.load_or_create(data_dir() / MESSAGING_KEY_FILENAME)
        antiga = cofre.seal("segredo-de-uma-ligacao-anterior")
        self.app.messaging_config.set_settings(
            app_module.CANAL_EMAIL, {"bridge_key_sealed": antiga}
        )
        self.app.messaging_config.save()
        self.recarregar_barra()
        self.app._aplicar_pareamento(
            {
                "shared_secret_b64": self.SEGREDO,
                "phone_host": "192.168.0.9",
                "phone_port": 49998,
                "phone_public_key_b64": self.CHAVE_PUBLICA,
            }
        )
        self.pump()
        email = self.bloco_do_canal("smtp_email")
        self.assertEqual(self.SEGREDO, cofre.open(email["bridge_key_sealed"]))

    def test_ligar_o_pareamento_abre_a_porta_e_grava_a_escolha(self):
        Servidor = servidor_falso()
        with mock.patch.object(app_module, "SmsHttpServer", Servidor):
            self.app.sms_enabled_var.set(True)
            self.app._on_sms_enabled()
        self.assertEqual(1, Servidor.instancias[0].iniciado)
        self.assertTrue(self.app.sms_config.enabled)
        self.assertEqual(8788, self.app.sms_server.port)
        self.assertTrue(
            any("Porta de pareamento ativa na porta 8788." in linha for linha in self.app._events_backlog)
        )
        self.assertEqual("Celular ainda nao pareado", self.app.sms_status_var.get())
        salvo = json.loads(
            (Path(os.environ["GASPAR_HOME"]) / "sms_config.json").read_text(encoding="utf-8")
        )
        self.assertTrue(salvo["enabled"])

    def test_o_celular_encontrado_na_rede_preenche_o_canal_sozinho(self):
        self.recarregar_barra()
        self.app._close_sms_window()
        self.app._after_find_phone({"found": True, "host": "192.168.0.9", "port": 49998})
        self.pump()
        bloco = self.bloco_do_canal("android_lan")
        self.assertEqual("192.168.0.9", bloco["host"])
        self.assertEqual("49998", bloco["porta"])
        self.assertEqual("192.168.0.9", self.app.sms_config.phone_host)
        self.assertEqual("Celular encontrado em 192.168.0.9.", self.app.sms_status_var.get())
        self.assertTrue(
            any(
                "Celular encontrado na rede em 192.168.0.9." in linha
                for linha in self.app._events_backlog
            )
        )

        self.app._after_find_phone({"found": False})
        self.assertEqual(
            "Celular nao encontrado. Confira o app e a rede Wi-Fi.",
            self.app.sms_status_var.get(),
        )


class BarraMensagens20Tests(BaseDaBarra):
    """O motor da barra 2.0: nasce desligado, sobe so quando o arquivo manda."""

    def test_sem_arquivo_a_barra_nasce_desligada_e_sem_motor(self):
        self.recarregar_barra()
        self.assertIsNotNone(self.app.messaging_config)
        self.assertFalse(self.app.messaging_config.enabled)
        self.assertFalse(self.app.messaging_config.transports)
        self.assertIsNone(self.app.messaging_service)
        banco = Path(os.environ["GASPAR_HOME"]) / MESSAGING_DB_FILENAME
        self.assertFalse(banco.exists(), "barra desligada nao pode criar a fila")

    def test_motor_ligado_sobe_uma_vez_e_fecha_ao_desligar(self):
        self.gravar_barra(enabled=True)
        ServicoMensagensFalso.criados.clear()
        with mock.patch.object(app_module, "MessagingService", ServicoMensagensFalso):
            self.app._init_messaging()
            servico = self.app.messaging_service
            self.assertIsNotNone(servico)
            self.assertEqual(1, servico.iniciado)
            self.assertEqual([servico], ServicoMensagensFalso.criados)
            self.app._stop_messaging()
            self.assertEqual(1, servico.fechado)
            self.assertIsNone(self.app.messaging_service)
            self.app._stop_messaging()
            self.assertEqual(1, servico.fechado, "fechar duas vezes nao pode reaproveitar o servico")

    def test_arquivo_quebrado_volta_ao_padrao_desligado(self):
        self.arquivo_da_barra().write_text("{nao-e-json", encoding="utf-8")
        self.app._init_messaging()
        self.assertIsNotNone(self.app.messaging_config)
        self.assertFalse(self.app.messaging_config.enabled)
        self.assertIsNone(self.app.messaging_service)

    def test_dependencia_ausente_fica_no_registro_e_nao_monta_nada(self):
        with mock.patch.object(app_module, "MESSAGING_AVAILABLE", False), mock.patch.object(
            app_module, "MESSAGING_IMPORT_ERROR", "sem modulo"
        ):
            self.app.messaging_config = None
            self.app._init_messaging()
        self.assertIsNone(self.app.messaging_config)
        self.assertIsNone(self.app.messaging_service)
        self.assertTrue(
            any(
                "Barra de mensagens indisponivel: sem modulo" in linha
                for linha in self.app._system_backlog
            )
        )


class TelaDaBarraTests(BaseDaBarra):
    """A tela da barra: uma linha por programa, uma resposta por canal."""

    def setUp(self):
        super().setUp()
        self.gravar_barra()
        self.recarregar_barra()
        self.janela = self.abrir_painel_sms()

    def test_cada_programa_do_arquivo_tem_a_sua_linha_na_barra(self):
        self.assertEqual({"PDV", "HUB"}, set(self.app.msg_meio_var))
        self.assertEqual("Sem canal (este programa nao envia)", self.app.msg_meio_var["PDV"].get())
        self.assertEqual("Acesso 2 nao envia mensagens.", self.app.msg_status_var["PDV"].get())
        self.assertIn("Celular pela rede da loja", self.app.msg_rotulos)
        self.assertIn("Caixa de e-mail da loja", self.app.msg_rotulos)
        self.assertEqual(
            "Nenhum teste de acesso ainda. Ele nao envia mensagem nenhuma a ninguem.",
            self.app.msg_verificado_var.get(),
        )

    def test_escolher_o_canal_grava_o_arquivo_e_troca_so_aquela_linha(self):
        self.app.msg_meio_var["PDV"].set("Celular pela rede da loja")
        self.app._on_meio_change("PDV")
        self.assertEqual("android_lan", self.ler_barra()["transports"]["PDV"])
        self.assertEqual("", self.ler_barra()["transports"]["HUB"], "o outro programa nao e tocado")
        self.assertEqual(
            "Acesso 2 por Celular pela rede da loja: a barra esta desligada, nada sai.",
            self.app.msg_status_var["PDV"].get(),
        )
        self.assertTrue(
            any(
                "Acesso 2 passa a enviar por Celular pela rede da loja." in linha
                for linha in self.app._events_backlog
            )
        )

        self.app.msg_meio_var["PDV"].set("Sem canal (este programa nao envia)")
        self.app._on_meio_change("PDV")
        self.assertNotIn("PDV", self.ler_barra()["transports"])
        self.assertEqual("", self.ler_barra()["transports"].get("HUB", ""))

    def test_canal_desconhecido_no_arquivo_nao_vira_escolha_da_tela(self):
        self.gravar_barra(transports={"PDV": "usb_modem"})
        self.recarregar_barra()
        self.app._refresh_messaging_ui()
        self.assertEqual("usb_modem", self.app.msg_meio_var["PDV"].get())
        self.assertIn(
            "Acesso 1 por usb_modem: a barra esta desligada, nada sai.",
            self.app.msg_status_var["PDV"].get(),
        )
        self.app.msg_meio_var["PDV"].set("usb_modem")
        self.app._on_meio_change("PDV")
        self.assertEqual("usb_modem", self.ler_barra()["transports"]["PDV"])

    def test_ligar_a_barra_mostra_o_canal_pronto_e_desligar_fecha_o_motor(self):
        self.gravar_barra(transports={"PDV": "android_lan"})
        self.recarregar_barra()
        ServicoMensagensFalso.criados.clear()
        with mock.patch.object(app_module, "MessagingService", ServicoMensagensFalso):
            self.app.msg_enabled_var.set(True)
            self.app._on_messaging_enabled()
            servico = self.app.messaging_service
            self.assertIsNotNone(servico)
            self.assertTrue(self.ler_barra()["enabled"])
            servico.registry._saude["PDV"] = Health(True, "", "192.168.0.9:49998")
            self.app._refresh_messaging_ui()
            self.assertEqual(
                "Acesso 1 por Celular pela rede da loja: pronto para enviar - 192.168.0.9:49998",
                self.app.msg_status_var["PDV"].get(),
            )
            self.app.msg_enabled_var.set(False)
            self.app._on_messaging_enabled()
        self.assertFalse(self.ler_barra()["enabled"])
        self.assertEqual(1, servico.fechado)
        self.assertIn("a barra esta desligada, nada sai", self.app.msg_status_var["PDV"].get())

    def test_o_disco_recusando_o_ligamento_volta_a_caixa(self):
        self.gravar_barra(transports={"PDV": "android_lan"})
        self.recarregar_barra()
        with mock.patch.object(MessagingConfig, "save", side_effect=OSError("disco cheio")):
            self.app.msg_enabled_var.set(True)
            self.app._on_messaging_enabled()
        self.assertFalse(self.app.messaging_config.enabled)
        self.assertFalse(self.app.msg_enabled_var.get())
        self.assertIsNone(self.app.messaging_service)
        self.assertFalse(self.ler_barra().get("enabled", False))
        self.assertTrue(
            any(
                "Nao foi possivel salvar a barra de mensagens: disco cheio" in linha
                for linha in self.app._system_backlog
            )
        )

    def test_o_teste_de_acesso_conferir_mostra_a_resposta_do_canal(self):
        self.gravar_barra(transports={"PDV": "android_lan"})
        self.recarregar_barra()
        sonda = MotoristaSonda("android_lan", Health(True, "", "192.168.0.9:49998"))
        with mock.patch.object(self.app, "_motorista_para_sonda", return_value=sonda), mock.patch.object(
            app_module.threading, "Thread", ExecucaoDireta
        ):
            self.app._on_testar_acesso()
        self.pump()
        self.assertEqual(1, sonda.chamadas)
        texto = self.app.msg_verificado_var.get()
        self.assertIn("Ultimo teste de acesso", texto)
        self.assertIn("acesso conferido (192.168.0.9:49998)", texto)
        self.assertIn("Acesso 1", texto)

    def test_o_teste_de_acesso_conta_a_recusa_e_o_erro_sem_derrubar_o_painel(self):
        self.gravar_barra(transports={"PDV": "android_lan"})
        self.recarregar_barra()
        for sonda, esperado in (
            (MotoristaSonda("android_lan", Health(False, "sem rota")), "sem acesso: sem rota"),
            (
                MotoristaSonda("android_lan", erro=OSError("sem rota")),
                "a verificacao nao terminou: sem rota",
            ),
            (None, "nao deu para preparar o canal com os ajustes salvos"),
        ):
            with mock.patch.object(
                self.app, "_motorista_para_sonda", return_value=sonda
            ), mock.patch.object(app_module.threading, "Thread", ExecucaoDireta):
                self.app._on_testar_acesso()
                self.pump()
            self.assertIn(esperado, self.app.msg_verificado_var.get())

    def test_sem_canal_escolhido_o_teste_avisa_em_vez_de_procurar_rede(self):
        with mock.patch.object(app_module.messagebox, "showinfo") as aviso:
            self.app._on_testar_acesso()
        aviso.assert_called_once()
        self.assertIn("Escolha primeiro", aviso.call_args.args[1])
        self.assertIsNone(self.app.messaging_service)


class CaixaDeEmailTests(BaseDaBarra):
    """A caixa de e-mail em cinco perguntas, com o tecnico atras de um botao."""

    def setUp(self):
        super().setUp()
        self.gravar_barra()
        self.recarregar_barra()
        self.app._open_meios_window()
        self.pump()
        self.assertIsNotNone(self.app._meios_window)

    def tearDown(self):
        self.app._close_meios_window()
        super().tearDown()

    def campos(self) -> dict:
        return self.app._meio_campos[app_module.CANAL_EMAIL]

    def test_a_caixa_abre_no_provedor_da_casa_com_o_tecnico_recolhido(self):
        campos = self.campos()
        self.assertEqual("UOL Host", self.app._email_provedor_var.get())
        self.assertEqual("smtps.uhserver.com", campos["smtp_host"].get())
        self.assertEqual("465", campos["smtp_port"].get())
        self.assertEqual("imap.uhserver.com", campos["imap_host"].get())
        self.assertEqual("993", campos["imap_port"].get())
        self.assertEqual("", self.app._email_avancado_frame.winfo_manager())
        self.assertEqual("Mostrar opcoes avancadas", self.app._email_avancado_botao.cget("text"))
        self.app._alternar_avancados_do_email()
        self.assertNotEqual("", self.app._email_avancado_frame.winfo_manager())
        self.assertEqual("Ocultar opcoes avancadas", self.app._email_avancado_botao.cget("text"))
        self.assertEqual(
            "Protecao total (porta 465)", campos["smtp_security"].get()
        )
        self.assertEqual({}, self.app.messaging_config.settings_for(app_module.CANAL_EMAIL))

    def test_escolher_outro_provedor_preenche_os_servidores_sem_salvar(self):
        self.app._email_provedor_var.set("Gmail (Google)")
        self.app._aplicar_provedor_de_email()
        campos = self.campos()
        self.assertEqual("smtp.gmail.com", campos["smtp_host"].get())
        self.assertEqual("imap.gmail.com", campos["imap_host"].get())
        self.assertEqual({}, self.app.messaging_config.settings_for(app_module.CANAL_EMAIL))

    def test_digitou_gmail_a_caixa_procura_o_servidor_so_zinha(self):
        campos = self.campos()
        campos["user"].set("Loja@Gmail.com")
        self.app._detectar_servidor_email()
        self.assertEqual("smtp.gmail.com", campos["smtp_host"].get())
        self.assertEqual("465", campos["smtp_port"].get())
        self.assertEqual("imap.gmail.com", campos["imap_host"].get())
        self.assertEqual("Gmail (Google)", self.app._email_provedor_var.get())
        self.assertEqual("Servidor encontrado: Gmail (Google)", self.app._email_descoberta_var.get())

    def test_dominio_desconhecido_avisa_para_abrir_as_opcoes_avancadas(self):
        campos = self.campos()
        campos["user"].set("loja@exemplo-dificil.test")
        com_fila_imediata = (
            mock.patch.object(
                app_module.email_auto,
                "descobrir",
                return_value={"origem": "nenhuma", "provedor": "", "campos": {}},
            ),
            mock.patch.object(app_module.threading, "Thread", ExecucaoDireta),
        )
        with com_fila_imediata[0], com_fila_imediata[1]:
            self.app._detectar_servidor_email()
            self.pump()
        self.assertIn("nao veio sozinho", self.app._email_descoberta_var.get())
        self.assertEqual("smtps.uhserver.com", campos["smtp_host"].get())

    def test_a_caixa_explica_o_fluxo_e_so_mostra_tres_perguntas(self):
        janela = self.app._meios_window
        vistos = []

        def varrer(widget):
            try:
                texto = widget.cget("text")
            except tk.TclError:
                texto = ""
            if isinstance(texto, str) and texto.strip():
                vistos.append(texto)
            for filho in widget.winfo_children():
                varrer(filho)

        varrer(janela)
        self.assertTrue(
            any("unica porta local" in texto for texto in vistos),
            "a janela explica o fluxo em linguagem de loja",
        )
        avanco = self.app._email_avancado_frame
        self.assertEqual("", avanco.winfo_manager())
        tem_combobox = any(isinstance(filho, ttk.Combobox) for filho in avanco.winfo_children())
        self.assertTrue(tem_combobox, "o seletor de provedor mora no avancado")

    def test_caixa_ligada_e_incompleta_guarda_e_mostra_o_proximo_passo(self):
        campos = self.campos()
        campos["enabled"].set(True)
        campos["user"].set("loja@example.invalid")
        self.app._salvar_meios()
        self.pump()
        self.assertIsNotNone(self.app._meios_window, "a janela fica aberta para o proximo passo")
        self.assertIn("digite a senha de aplicativo", self.app._dica_do_email_var.get())
        bloco = self.bloco_do_canal("smtp_email")
        self.assertTrue(bloco["enabled"])
        self.assertEqual("loja@example.invalid", bloco["user"])
        self.assertEqual("smtps.uhserver.com", bloco["smtp_host"])
        self.assertEqual("imap.uhserver.com", bloco["imap_host"])
        self.assertTrue(
            any("falta completar" in linha for linha in self.app._events_backlog)
        )

    def test_a_caixa_completa_salva_selada_e_fecha_a_janela(self):
        senha = "senha-de-app-de-mentirinha"
        chave = base64.b64encode(bytes(range(32))).decode("ascii")
        campos = self.campos()
        campos["enabled"].set(True)
        campos["user"].set("loja@example.invalid")
        campos["password"].set(senha)
        campos["bridge_key"].set(chave)
        self.app._salvar_meios()
        self.pump()
        self.assertIsNone(self.app._meios_window)
        bloco = self.bloco_do_canal("smtp_email")
        self.assertTrue(bloco["password_sealed"])
        self.assertTrue(bloco["bridge_key_sealed"])
        self.assertNotIn(senha, json.dumps(bloco))
        self.assertNotIn(chave, json.dumps(bloco))
        self.assertEqual("imap.uhserver.com", bloco["imap_host"])
        cofre = Vault.load_or_create(data_dir() / MESSAGING_KEY_FILENAME)
        self.assertEqual(senha, cofre.open(bloco["password_sealed"]))
        self.assertEqual(chave, cofre.open(bloco["bridge_key_sealed"]))
        self.assertTrue(
            any("Ajustes dos canais salvos:" in linha for linha in self.app._events_backlog)
        )

    def test_o_disco_recusando_o_salvar_mantem_a_janela_e_o_arquivo(self):
        campos = self.campos()
        campos["user"].set("loja@example.invalid")
        with mock.patch.object(MessagingConfig, "save", side_effect=OSError("disco cheio")):
            self.app._salvar_meios()
        self.assertIsNotNone(self.app._meios_window)
        self.assertEqual({}, self.app.messaging_config.settings_for(app_module.CANAL_EMAIL))
        self.assertTrue(
            any(
                "Nao foi possivel salvar a barra de mensagens: disco cheio" in linha
                for linha in self.app._system_backlog
            )
        )


class AcessoDeProgramaTests(BaseDaBarra):
    """A janela de acesso: uma chave por programa, mostrada uma unica vez."""

    def setUp(self):
        super().setUp()
        if not app_module.MESSAGING_AVAILABLE:
            self.skipTest("a barra de mensagens nao esta disponivel neste computador")
        self.gravar_barra()
        self.recarregar_barra()
        self.app._abrir_janela_de_acesso()
        self.pump()
        self.janela = self.app._acesso_window
        self.assertIsNotNone(self.janela, "a janela de acesso abriu")
        self.janela.withdraw()

    def tearDown(self):
        self.app._fechar_janela_de_acesso()
        super().tearDown()

    def criar(self, origem: str = "PDV") -> str:
        campos = self.app._acesso_linhas[origem]
        campos["confirmar"].set(True)
        self.app._emitir_acesso(origem)
        return campos["token"]["texto"].get()

    def test_a_janela_lista_cada_programa_com_uma_unica_chave(self):
        textos = textos_de_rotulos(self.janela)
        self.assertEqual(2, textos.count("Chave do programa"))
        self.assertNotIn("Chave de assinatura", textos)
        self.assertIn("Codigo do programa:", textos)
        self.assertEqual({"PDV", "HUB"}, set(self.app._acesso_linhas))
        self.assertEqual(
            {"token", "confirmar", "criar", "revogar"},
            set(self.app._acesso_linhas["PDV"]),
        )
        self.assertEqual(
            "Acesso 1: ainda nao tem acesso criado.\nAcesso 2: ainda nao tem acesso criado.",
            self.app._acesso_estado.get(),
        )

    def test_sem_marcar_a_caixa_o_acesso_nao_e_criado(self):
        with mock.patch.object(app_module.messagebox, "showinfo") as aviso:
            self.app._emitir_acesso("PDV")
        aviso.assert_called_once()
        self.assertIn("Marque primeiro", aviso.call_args.args[1])
        self.assertNotIn("PDV", self.app._acesso_pares)
        self.assertFalse(self.app._com_credenciais(lambda cofre: cofre.exists("PDV")))

    def test_criar_acesso_mostra_a_chave_uma_vez_e_nao_grava_o_texto(self):
        token = self.criar()
        self.assertTrue(token)
        self.assertEqual(token, self.app._acesso_pares["PDV"]["token"])
        self.assertIn("Acesso 2: acesso criado em", self.app._acesso_estado.get())
        self.assertTrue(
            any("Acesso 2 criado agora." in linha for linha in self.app._events_backlog)
        )
        self.assertNotIn(token, "\n".join(self.app._events_backlog))
        for arquivo in Path(os.environ["GASPAR_HOME"]).rglob("*"):
            if arquivo.is_file():
                self.assertNotIn(
                    token.encode("utf-8"), arquivo.read_bytes(), f"{arquivo.name} guardou a chave"
                )
        self.assertEqual(
            "PDV", self.app._com_credenciais(lambda cofre: cofre.resolve(token))
        )
        self.assertIsNone(self.app.messaging_service, "criar acesso nao liga o motor")

    def test_criar_de_novo_pergunta_antes_de_trocar_a_chave(self):
        primeiro = self.criar()
        campos = self.app._acesso_linhas["PDV"]
        campos["confirmar"].set(True)
        with mock.patch.object(app_module.messagebox, "askyesno", return_value=False):
            self.app._emitir_acesso("PDV")
        self.assertEqual(primeiro, campos["token"]["texto"].get())
        self.assertIn("Nenhuma chave foi criada.", self.app._acesso_estado.get())

    def test_trocar_a_chave_quando_o_lojista_confirma(self):
        primeiro = self.criar()
        campos = self.app._acesso_linhas["PDV"]
        campos["confirmar"].set(True)
        with mock.patch.object(app_module.messagebox, "askyesno", return_value=True):
            self.app._emitir_acesso("PDV")
        segundo = campos["token"]["texto"].get()
        self.assertTrue(segundo)
        self.assertNotEqual(primeiro, segundo)
        self.assertIn("Copie a chave agora", self.app._acesso_estado.get())
        self.assertEqual(
            "PDV", self.app._com_credenciais(lambda cofre: cofre.resolve(segundo))
        )

    def test_revogar_tira_o_acesso_do_ar(self):
        self.criar()
        with mock.patch.object(app_module.messagebox, "askyesno", return_value=True):
            self.app._revogar_acesso("PDV")
        self.assertIn("Acesso 2: ainda nao tem acesso criado.", self.app._acesso_estado.get())
        self.assertTrue(
            any("Acesso 2 ficou sem acesso." in linha for linha in self.app._events_backlog)
        )
        self.assertFalse(self.app._com_credenciais(lambda cofre: cofre.exists("PDV")))

    def test_copiar_a_chave_leva_o_token_para_a_area_de_transferencia(self):
        self.app._copiar_acesso("PDV", "token")
        self.assertEqual(
            "Nada para copiar ainda: crie o acesso primeiro.",
            self.app._acesso_estado.get(),
        )
        token = self.criar()
        self.app._copiar_acesso("PDV", "token")
        self.assertEqual(token, self.root.clipboard_get())
        self.assertEqual(
            "Chave do programa copiada. Cole no programa e feche esta janela depois.",
            self.app._acesso_estado.get(),
        )

    def test_mostrar_a_chave_revela_e_esconde_o_campo(self):
        self.criar()
        slot = self.app._acesso_linhas["PDV"]["token"]
        self.assertEqual("*", slot["entrada"].cget("show"))
        slot["mostrar"].set(True)
        self.app._mostrar_chave(slot["entrada"], slot["mostrar"])
        self.assertEqual("", slot["entrada"].cget("show"))
        slot["mostrar"].set(False)
        self.app._mostrar_chave(slot["entrada"], slot["mostrar"])
        self.assertEqual("*", slot["entrada"].cget("show"))

    def test_programa_novo_entra_na_lista_com_o_canal_vazio(self):
        self.app._acesso_codigo_var.set("lauda")
        self.app._acrescentar_programa_de_acesso()
        self.assertEqual("", self.ler_barra()["transports"]["lauda"])
        self.assertIn("lauda", self.app._acesso_linhas, "a tela remonta com o programa novo")
        self.assertTrue(
            any(
                "Acesso 3 acrescentado a lista de programas da barra." in linha
                for linha in self.app._events_backlog
            )
        )
        self.app._acesso_codigo_var.set("lauda")
        self.app._acrescentar_programa_de_acesso()
        self.assertIn("Acesso 3 ja esta na lista desta janela.", self.app._acesso_estado.get())

    def test_codigo_fora_do_formato_nao_grava_nada(self):
        for cru in ("-lauda", "lauda!", "lauda 9999"):
            self.app._acesso_codigo_var.set(cru)
            with mock.patch.object(app_module.messagebox, "showwarning") as aviso:
                self.app._acrescentar_programa_de_acesso()
            aviso.assert_called_once()
            self.assertIn("Esse codigo nao serve", aviso.call_args.args[1])
        self.assertEqual({"HUB", "PDV"}, set(self.ler_barra()["transports"]))

    def test_fechar_a_janela_esquece_as_chaves_e_reabrir_mostra_o_criado(self):
        token = self.criar()
        self.app._fechar_janela_de_acesso()
        self.assertEqual({}, self.app._acesso_pares)
        self.app._abrir_janela_de_acesso()
        self.pump()
        self.janela = self.app._acesso_window
        self.janela.withdraw()
        self.assertEqual("", self.app._acesso_linhas["PDV"]["token"]["texto"].get())
        self.assertIn("Acesso 2: acesso criado em", self.app._acesso_estado.get())
        self.assertNotIn(token, self.app._acesso_estado.get())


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

    def test_a_janela_do_celular_ocupa_uma_coluna_em_tela_larga(self):
        janela = tk.Toplevel(self.root)
        self.app._build_sms_window(janela, 900)
        for filho in self.app._sms_corpo.grid_slaves():
            self.assertEqual(0, int(filho.grid_info()["column"]), filho.winfo_class())
        self.assertEqual(900 - 70, int(self.app._sms_wraps_span[0].cget("wraplength")))
        janela.destroy()

    def test_a_janela_do_celular_abre_na_largura_de_sempre_quando_nao_ha_medida(self):
        janela = tk.Toplevel(self.root)
        self.app._build_sms_window(janela)
        self.assertEqual(720 - 70, int(self.app._sms_wraps_span[0].cget("wraplength")))
        self.assertEqual("", self.app.sms_avancado_frame.winfo_manager())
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
        cta = self.app.sms_cta_var.get()
        for termo in ("protetor de tela", "Gasparzinho", "pareie"):
            self.assertIn(termo, cta)
        dependencia = self.app.msg_dependencia_var.get()
        for termo in (
            "Qualquer programa",
            "canal",
            "Gasparzinho",
            "instalado",
            "pareado",
        ):
            self.assertIn(termo, dependencia)
        for texto in (cta, dependencia):
            for aposentado in ("ainda nao participam", "PDV", "Hub", "CSO", "Ink Agenda"):
                self.assertNotIn(aposentado, texto)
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
        servidor = SimpleNamespace(stop=mock.Mock())
        self.app.sms_server = servidor
        barra = ServicoMensagensFalso(MessagingConfig(enabled=True))
        self.app.messaging_service = barra
        self.app.quit()
        self.assertTrue(self.app.closing)
        self.assertEqual(self.app.engine.stopped, 1)
        self.assertTrue(sobreposicao.destroyed)
        self.assertEqual(bandeja.stopped, 1)
        self.app._update_vigia.parar.assert_called_once()
        servidor.stop.assert_called_once()
        self.assertEqual(1, barra.fechado)
        self.assertIsNone(self.app.messaging_service)
        self.assertTrue(self.arquivo_config())
        self.app.quit()


if __name__ == "__main__":
    unittest.main()
