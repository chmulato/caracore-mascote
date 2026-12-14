# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Cara Core Informática - Christian Vladimir Uhdre Mulato

"""Painel principal do Gaspar - Mascote Cara Core."""

from __future__ import annotations

import os
import subprocess
import sys
import threading
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import messagebox, ttk

from PIL import Image, ImageTk

from . import COMPANY, __version__
from . import autostart, email_auto, updates
from .config import (
    KEY_CHOICES,
    MAX_INTERVAL,
    MIN_INTERVAL,
    Settings,
    load_settings,
    save_settings,
)
from .eventlog import EventLog
from .i18n import ROTULOS_DE_IDIOMA, definir_idioma, idioma_atual, t
from .overlay import GasparOverlay
from .paths import asset_path, data_dir, log_path, project_root
from .presence import PresenceEngine
from .tray import create_tray

try:
    from .sms.config import load_config as load_sms_config
    from .sms.discovery import discover as discover_phone
    from .sms.network import lan_ip
    from .sms.qr import make_qr
    from .sms.server import SmsHttpServer

    SMS_AVAILABLE = True
    SMS_IMPORT_ERROR = ""
except Exception as _sms_import_error:
    SMS_AVAILABLE = False
    SMS_IMPORT_ERROR = str(_sms_import_error)

try:
    from .messaging.config import load_config as load_messaging_config
    from .messaging.credentials import CredentialVault
    from .messaging.model import validar_cliente
    from .messaging.service import DB_FILENAME as MESSAGING_DB_FILENAME, MessagingService
    from .messaging.store import MessageStore
    from .messaging.transport import Health
    from .messaging.transports.android_lan import NOME_MOTORISTA as CANAL_CELULAR
    from .messaging.transports.factory import construir as construir_meio
    from .messaging.transports.factory import nomes_disponiveis
    from .messaging.transports.smtp_email import EmailBridgeDriver as CanalDeEmail
    from .messaging.vault import KEY_FILENAME as MESSAGING_KEY_FILENAME, Vault

    CANAL_EMAIL = CanalDeEmail.name
    MESSAGING_AVAILABLE = True
    MESSAGING_IMPORT_ERROR = ""
except Exception as _messaging_import_error:
    MESSAGING_AVAILABLE = False
    MESSAGING_IMPORT_ERROR = str(_messaging_import_error)

KEY_LABELS = list(KEY_CHOICES.values())
LABEL_TO_KEY = {label: key for key, label in KEY_CHOICES.items()}

#: como o lojista le cada canal da barra 2.0 - o nome tecnico fica no arquivo
MEIO_APELIDO = {
    "": "Sem canal (este programa nao envia)",
    "android_lan": "Celular pela rede da loja",
    "smtp_email": "Caixa de e-mail da loja",
    "loopback": "Ensaio neste computador (nada sai para a rua)",
}
APELIDO_DO_MEIO = {apelido: nome for nome, apelido in MEIO_APELIDO.items()}

#: os canais mostrados na tela, na ordem em que o lojista os ve
def _canais_da_tela() -> list[str]:
    if not MESSAGING_AVAILABLE:
        return []
    return [""] + list(nomes_disponiveis())



def _origens_da_barra(config: object = None, extras: object = ()) -> list[str]:
    """Os clientes que a tela mostra: quem ja tem linha no arquivo ou na fila.

    Nao existe lista de produtos da casa: qualquer codigo valido do contrato
    ganha linha na barra no minuto em que recebe credencial. Codigo fora do
    formato fica de fora sem derrubar o resto.
    """
    citadas = {str(x) for x in (extras or ())}
    escolhas = getattr(config, "transports", None)
    if isinstance(escolhas, dict):
        citadas |= {str(x) for x in escolhas}
    validas = set()
    for chave in citadas:
        try:
            validas.add(validar_cliente(chave))
        except ValueError:
            continue
    return sorted(validas)


def _rotulo_meio(nome: str) -> str:
    return MEIO_APELIDO.get(nome, nome or MEIO_APELIDO[""])


#: os dois rotulos de protecao que a tela oferece
CIFRAS_OFERECIDAS = ("Protecao total (porta 465)", "Protecao ao ligar (porta 587)")
#: o que o arquivo guarda por tras de cada rotulo; a terceira linha so aparece se ja estava la
CIFRA_DOS_ROTULOS = {
    CIFRAS_OFERECIDAS[0]: "ssl",
    CIFRAS_OFERECIDAS[1]: "starttls",
    "Sem protecao, apenas para ensaio local": "plano",
}
ROTULO_DA_CIFRA = {valor: rotulo for rotulo, valor in CIFRA_DOS_ROTULOS.items()}

#: o caminho feliz de cada provedor vive em ``gaspar/email_auto.py`` (mesma fonte
#: da autodescoberta); a tela so reusa a tabela
PROVEDORES_DE_EMAIL: dict[str, dict[str, str]] = email_auto.PRESETS
PROVEDOR_DE_FORA = email_auto.PROVEDOR_DE_FORA

#: corte entre o painel compacto (tablet/celular: uma coluna) e o de mesa (duas
#: colunas). Vem do grid do Bootstrap: abaixo de 768px tudo empilha, de 768px para
#: cima os cartoes ficam lado a lado.
LARGURA_DESKTOP = 768


def _provedor_guardado(guardados: dict) -> str:
    """Qual nome abrir ja escolhido: o do provedor cujos servidores estao no arquivo."""
    saida = str(guardados.get("smtp_host") or "").strip().lower()
    for nome, valores in PROVEDORES_DE_EMAIL.items():
        if saida and saida == valores["smtp_host"]:
            return nome
    return PROVEDOR_DE_FORA


#: o provedor que a casa usa no pareamento: a tela ja nasce com ele preenchido
PROVEDOR_DA_CASA = {
    "smtp_host": "smtps.uhserver.com",
    "smtp_port": "465",
    "smtp_security": "ssl",
    "imap_host": "imap.uhserver.com",
    "imap_port": "993",
}

#: o que o pareamento completa na caixa de e-mail quando o campo ainda esta vazio
PRESET_DE_EMAIL_DO_PAREAMENTO: dict[str, str] = {
    "smtp_host": "smtps.uhserver.com",
    "smtp_port": "465",
    "smtp_security": "ssl",
    "imap_host": "imap.uhserver.com",
    "imap_port": "993",
    "mailbox": "INBOX",
}


def _campos_dos_canais() -> dict[str, tuple[tuple[str, str, str, object], ...]]:
    """Que ajuste de cada canal a janela mostra: chave, o que a tela diz, tipo, padrao.

    O padrao e o do proprio motorista, nao um ``False`` generico: ``descobrir`` e
    ``exigir_e2e`` nascem ligados no codigo, e grava-los desligados por descuido
    mudaria a seguranca do canal sem ninguem pedir.

    Campo do tipo ``senha`` nunca volta para a tela. O que ja esta guardado fica no
    arquivo selado e so muda se o lojista digitar algo no campo - deixar em branco e
    dizer "mantenhamos o que esta ai".
    """
    return {
        CANAL_CELULAR: (
            ("ligada", t("campo.ligada"), "caixa", False),
            ("host", t("campo.host"), "texto", ""),
            ("porta", t("campo.porta"), "texto", ""),
            ("descobrir", t("campo.descobrir"), "caixa", True),
            ("exigir_e2e", t("campo.exigir_e2e"), "caixa", True),
            ("chave_celular", t("campo.chave_celular"), "texto", ""),
            ("segredo", t("campo.segredo"), "senha", ""),
        ),
        CANAL_EMAIL: (
            ("enabled", t("campo.enabled"), "caixa", False),
            ("user", t("campo.user"), "texto", ""),
            ("password", t("campo.password"), "senha", ""),
            ("smtp_host", t("campo.smtp_host"), "texto", ""),
            ("smtp_port", t("campo.smtp_port"), "texto", ""),
            ("imap_host", t("campo.imap_host"), "texto", ""),
            ("imap_port", t("campo.imap_port"), "texto", ""),
            ("smtp_security", t("campo.smtp_security"), "cifra", "ssl"),
            ("queue_address", t("campo.queue_address"), "texto", ""),
            ("bridge_key", t("campo.bridge_key"), "senha", ""),
        ),
    }


def _dimensao_de_tela(
    window: tk.Misc, largura: int, altura: int, piso: tuple[int, int] | None = None
) -> tuple[int, int]:
    """Cabota a janela na tela que existe e devolve o tamanho escolhido.

    O tamanho pedido e o teto, nunca o piso: em tela pequena a janela fica mais baixa
    e o ``_corpo_rolavel`` do chamador e o que mantem os botoes alcancaveis. O piso
    nunca passa do tamanho que a janela recebeu, porque um ``minsize`` maior que a area
    util faz o gerenciador de janelas devolver uma janela cortada. A reserva de altura
    (120 px) cobre barra de titulo e barra de tarefas; sem ela a janela encosta no
    rodape da area de trabalho.
    """
    try:
        tela_l = int(window.winfo_screenwidth())
        tela_a = int(window.winfo_screenheight())
    except tk.TclError:
        tela_l = tela_a = 0
    if tela_l < 240 or tela_a < 240:
        escolhida, escolhida_a = largura, altura
    else:
        livre_l, livre_a = max(200, tela_l - 40), max(200, tela_a - 120)
        escolhida, escolhida_a = min(largura, livre_l), min(altura, livre_a)
    if piso is None:
        piso_l, piso_a = max(320, largura - 120), max(240, altura - 160)
    else:
        piso_l, piso_a = piso
    window.geometry(f"{escolhida}x{escolhida_a}")
    window.minsize(min(escolhida, piso_l), min(escolhida_a, piso_a))
    return escolhida, escolhida_a


class GasparApp:
    def __init__(self, root: tk.Tk, start_minimized: bool = False):
        self.root = root
        self.start_minimized = start_minimized
        self.closing = False
        self.settings: Settings = load_settings()
        definir_idioma(self.settings.language)
        self._panel_visible = not start_minimized
        self._geometria_antes = ""
        self.log = EventLog(log_path(), enabled=self.settings.logging)
        self.tray_icon = None
        self.overlay: GasparOverlay | None = None
        self._logo = None
        self._opacity_job = None
        self.sms_config = None
        self.sms_server = None
        self.messaging_config = None
        self.messaging_service = None
        self._sms_qr_photo = None
        self._sms_poll_job = None
        self._sms_signature = None
        self._sms_window = None
        self._sms_qr_window = None
        self._sms_qr_image_label = None
        self.sms_qr_instrucoes_var = tk.StringVar(
            master=root,
            value=t("qr.instrucoes"),
        )
        self._meios_window = None
        self._meio_campos: dict[str, dict[str, object]] = {}
        self._msg_sondas: dict[str, str] = {}
        self._acesso_window = None
        self._acesso_corpo = None
        self._acesso_codigo_var: tk.StringVar | None = None
        self._acesso_estado: tk.StringVar | None = None
        self._acesso_linhas: dict[str, dict[str, object]] = {}
        self._acesso_pares: dict[str, dict[str, str]] = {}
        self._acesso_wraps: list[object] = []
        self._acesso_largura = 580
        self._logs_window = None
        self._logs_notebook = None
        self.events_text = None
        self.system_text = None
        self._events_backlog: list[str] = []
        self._system_backlog: list[str] = []
        self.update_info = None
        self._update_vigia = None
        self._update_worker = None

        self.engine = PresenceEngine(
            settings_provider=lambda: self.settings,
            log_event=self.log_event,
            log_system=self.log_system,
            bell=self._bell,
        )

        self._build_ui()
        self._wire_events()
        self._apply_overlay_state()
        self._set_status()
        self.root.after(350, self._init_tray)
        self.root.after(700, self._maybe_auto_start)
        self.root.after(500, self._tick)
        self.root.after(450, self._init_sms)
        self.root.after(900, self._init_messaging)
        self.root.after(1200, self._init_updates)

        self.log_event("Aplicacao iniciada.")

    def _build_ui(self) -> None:
        self.root.title(f"{COMPANY} - Gaspar")
        self._i18n_vivos: list[tuple[object, str, str, dict]] = []
        self._titulos_vivos: list[tuple[tk.Toplevel, str]] = []
        self._vincular_var(self.sms_qr_instrucoes_var, "qr.instrucoes")
        self.root.resizable(True, True)
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        largura, altura = _dimensao_de_tela(self.root, 960, 760, piso=(760, 560))
        x = max(0, (screen_width - largura) // 2)
        y = max(0, (screen_height - altura) // 3)
        self.root.geometry(f"{largura}x{altura}+{x}+{y}")
        self._set_window_icon()

        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("Brand.TLabel", font=("Segoe UI", 22, "bold"), foreground="#3f6b00")
        style.configure("Sub.TLabel", foreground="#4b5563")
        style.configure("Hint.TLabel", foreground="#6b7280")
        style.configure("Value.TLabel", font=("Segoe UI", 12, "bold"))
        style.configure("StatusOn.TLabel", font=("Segoe UI", 12, "bold"), foreground="#15803d")
        style.configure("StatusOff.TLabel", font=("Segoe UI", 12, "bold"), foreground="#6b7280")
        style.configure("Accent.TButton", font=("Segoe UI", 10, "bold"), padding=(14, 8))

        shell = ttk.Frame(self.root)
        shell.pack(fill=tk.BOTH, expand=True)
        canvas = tk.Canvas(shell, highlightthickness=0, bd=0)
        scrollbar = ttk.Scrollbar(shell, orient=tk.VERTICAL, command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        container = ttk.Frame(canvas, padding=12)
        container_id = canvas.create_window((0, 0), window=container, anchor=tk.NW)
        container.bind(
            "<Configure>",
            lambda _event: canvas.configure(scrollregion=canvas.bbox("all")),
        )
        canvas.bind(
            "<Configure>",
            lambda event: canvas.itemconfigure(container_id, width=event.width),
        )

        def scroll_panel(event) -> None:
            if event.widget.winfo_class() in ("Text", "TCombobox", "TSpinbox", "TScale", "Scale"):
                return
            step = -3 if getattr(event, "delta", 0) > 0 or getattr(event, "num", 0) == 4 else 3
            canvas.yview_scroll(step, "units")

        self.root.bind_all("<MouseWheel>", scroll_panel, add="+")
        self.root.bind_all("<Button-4>", scroll_panel, add="+")
        self.root.bind_all("<Button-5>", scroll_panel, add="+")
        self._canvas = canvas

        header = ttk.Frame(container)
        header.pack(fill=tk.X)
        self._cabecalho_frame = header

        # O bloco da direita entra no pack ANTES do titulo: quem entra primeiro
        # reserva a largura pedida e o titulo se dobra no que sobrar. Invertido,
        # o status rapido era o ultimo da fila e ficava esmagado num fio.
        lado = ttk.Frame(header)
        lado.pack(side=tk.RIGHT, anchor=tk.NE, padx=(12, 0))
        self._lado_cabecalho = lado
        self._menu_botao = tk.Canvas(
            lado,
            width=40,
            height=32,
            highlightthickness=0,
            bd=0,
            cursor="hand2",
            takefocus=1,
        )
        for indice in range(3):
            altura_da_linha = 9 + indice * 7
            self._menu_botao.create_line(
                10, altura_da_linha, 30, altura_da_linha, width=2, capstyle=tk.ROUND, fill="#3f6b00"
            )
        self._menu_foco = self._menu_botao.create_rectangle(
            1, 1, 39, 31, outline="#3f6b00", dash=(2, 2), state="hidden"
        )
        self._menu_botao.pack(side=tk.RIGHT)
        self._menu_botao.bind("<Button-1>", lambda _event: self._alternar_menu())
        self._menu_botao.bind("<Return>", lambda _event: self._alternar_menu())
        self._menu_botao.bind("<space>", lambda _event: self._alternar_menu())
        self._menu_botao.bind("<Escape>", self._ao_escape_do_menu)
        self._menu_botao.bind(
            "<FocusIn>", lambda _event: self._menu_botao.itemconfigure(self._menu_foco, state="normal")
        )
        self._menu_botao.bind(
            "<FocusOut>", lambda _event: self._menu_botao.itemconfigure(self._menu_foco, state="hidden")
        )
        self.quick_status_var = tk.StringVar(value=self._texto_status_rapido())
        self._quick_status_label = ttk.Label(
            lado,
            textvariable=self.quick_status_var,
            style="Hint.TLabel",
            wraplength=210,
            justify=tk.RIGHT,
        )
        self._quick_status_label.pack(side=tk.RIGHT, padx=(0, 10))

        try:
            with Image.open(asset_path("gaspar.png")) as image:
                preview = image.convert("RGBA")
                preview.thumbnail((92, 92))
                self._logo = ImageTk.PhotoImage(preview, master=self.root)
            ttk.Label(header, image=self._logo).pack(side=tk.LEFT, padx=(0, 14))
        except Exception as exc:
            self.log_system(f"Nao foi possivel carregar o logo do Gaspar: {exc}")

        titles = ttk.Frame(header)
        titles.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self._titulos_cabecalho = titles
        ttk.Label(titles, text=t("app.brand"), style="Brand.TLabel").pack(anchor=tk.W)
        self.cabecalho_papel_var = tk.StringVar(value=t("app.papel"))
        self._vincular_var(self.cabecalho_papel_var, "app.papel")
        ttk.Label(titles, textvariable=self.cabecalho_papel_var, style="Sub.TLabel").pack(anchor=tk.W)
        self.cabecalho_dependencia_var = tk.StringVar(value=t("app.dependencia"))
        self._vincular_var(self.cabecalho_dependencia_var, "app.dependencia")
        self._cabecalho_dependencia_label = ttk.Label(
            titles,
            textvariable=self.cabecalho_dependencia_var,
            style="Hint.TLabel",
            wraplength=420,
            justify=tk.LEFT,
        )
        self._cabecalho_dependencia_label.pack(anchor=tk.W, pady=(4, 0))

        self._menu_quadro = ttk.Frame(container, padding=(8, 6))
        self._menu_aberto = False
        self._menu_botoes: list[ttk.Button] = []
        self._vincular(ttk.Label(self._menu_quadro, style="Sub.TLabel"), "menu.label").pack(
            anchor=tk.W, padx=8
        )
        for rotulo, acao in (
            ("menu.inicio", self._ir_para_inicio),
            ("menu.celular", self._menu_abrir_celular),
            ("menu.email", self._menu_abrir_caixa_de_email),
            ("menu.canais", self._menu_abrir_canais),
            ("menu.diagnostico", self._menu_abrir_diagnostico),
        ):
            botao = ttk.Button(self._menu_quadro, command=acao)
            self._vincular(botao, rotulo)
            botao.pack(fill=tk.X, padx=8, pady=2)
            self._menu_botoes.append(botao)

        self._barra_janela = self._window_bar(container)

        notebook = ttk.Notebook(container)
        notebook.pack(fill=tk.BOTH, expand=True, pady=(8, 0))
        operacao = ttk.Frame(notebook, padding=(0, 8))
        ajustes = ttk.Frame(notebook, padding=(0, 8))
        notebook.add(operacao, text=t("tabs.operacao"))
        notebook.add(ajustes, text=t("tabs.ajustes"))
        self._notebook = notebook
        self._aba_operacao = operacao
        self._aba_ajustes = ajustes

        hero = ttk.LabelFrame(operacao, padding=12)
        self._vincular(hero, "hero.titulo")
        hero.pack(fill=tk.X, pady=(10, 8))
        hero.columnconfigure(0, weight=1)
        hero.columnconfigure(1, weight=1)
        self._hero_frame = hero
        self._cta_quadro = hero

        self._cartao_protetor = ttk.LabelFrame(hero, padding=12)
        self._vincular(self._cartao_protetor, "hero.protetor.titulo")
        self.cta_texto = tk.StringVar(value=t("hero.cta_texto"))
        self._vincular_var(self.cta_texto, "hero.cta_texto")
        self._cta_texto_label = ttk.Label(
            self._cartao_protetor,
            textvariable=self.cta_texto,
            wraplength=420,
            justify=tk.LEFT,
        )
        self._cta_texto_label.pack(anchor=tk.W)
        self.cta_button = ttk.Button(
            self._cartao_protetor,
            style="Accent.TButton",
            command=self.open_sms_panel,
        )
        self._vincular(self.cta_button, "hero.cta_botao")
        self.cta_button.pack(anchor=tk.W, pady=(10, 0))

        self._cartao_pdv = ttk.LabelFrame(hero, padding=12)
        self._vincular(self._cartao_pdv, "hero.pdv.titulo")
        self._cta_pdv_texto_var = tk.StringVar(value=t("hero.pdv_texto"))
        self._vincular_var(self._cta_pdv_texto_var, "hero.pdv_texto")
        self._cta_pdv_texto_label = ttk.Label(
            self._cartao_pdv,
            textvariable=self._cta_pdv_texto_var,
            wraplength=420,
            justify=tk.LEFT,
        )
        self._cta_pdv_texto_label.pack(anchor=tk.W)
        botao_pdv = ttk.Button(self._cartao_pdv, command=self._menu_abrir_canais)
        self._vincular(botao_pdv, "hero.pdv_botao")
        botao_pdv.pack(anchor=tk.W, pady=(10, 0))

        status = ttk.LabelFrame(operacao, padding=10)
        self._vincular(status, "status.titulo")
        status.pack(fill=tk.X, pady=(10, 8))
        for column in (1, 3):
            status.columnconfigure(column, weight=1)

        self._vincular(ttk.Label(status, style="Hint.TLabel"), "status.simulacao").grid(
            row=0, column=0, sticky=tk.W
        )
        self._vincular(ttk.Label(status, style="Hint.TLabel"), "status.proxima").grid(
            row=0, column=2, sticky=tk.W, padx=(20, 0)
        )
        self._vincular(ttk.Label(status, style="Hint.TLabel"), "status.ciclos").grid(
            row=0, column=4, sticky=tk.W, padx=(20, 0)
        )

        self.sim_var = tk.StringVar(value=t("status.parada"))
        self.next_var = tk.StringVar(value="-")
        self.cycles_var = tk.StringVar(value="0")
        self.sim_label = ttk.Label(status, textvariable=self.sim_var, style="StatusOff.TLabel")
        self.sim_label.grid(row=1, column=0, sticky=tk.W)
        ttk.Label(status, textvariable=self.next_var, style="Value.TLabel").grid(row=1, column=2, sticky=tk.W, padx=(20, 0))
        ttk.Label(status, textvariable=self.cycles_var, style="Value.TLabel").grid(row=1, column=4, sticky=tk.W, padx=(20, 0))

        screen = ttk.Frame(operacao)
        screen.pack(fill=tk.X, pady=(0, 8))
        self.overlay_button = ttk.Button(screen, command=self.toggle_overlay)
        self.overlay_button.pack(side=tk.LEFT)
        self._screen_aviso_label = self._vincular(
            ttk.Label(
                screen,
                style="Hint.TLabel",
                wraplength=360,
                justify=tk.LEFT,
            ),
            "screen.aviso",
        )
        self._screen_aviso_label.pack(side=tk.LEFT, padx=(10, 0))
        self._refresh_overlay_button()

        # A antiga caixa de CTA virou os cartoes da primeira dobra (hero), acima.

        settings_frame = ttk.LabelFrame(ajustes, padding=10)
        self._vincular(settings_frame, "settings.titulo")
        settings_frame.pack(fill=tk.X)
        settings_frame.columnconfigure(1, weight=1)
        settings_frame.columnconfigure(4, weight=1)

        self._vincular(ttk.Label(settings_frame), "settings.intervalo").grid(row=0, column=0, sticky=tk.W)
        self.interval_var = tk.StringVar(value=str(self.settings.interval))
        self.interval_spin = ttk.Spinbox(
            settings_frame,
            from_=MIN_INTERVAL,
            to=MAX_INTERVAL,
            increment=10,
            width=7,
            textvariable=self.interval_var,
        )
        self.interval_spin.grid(row=0, column=1, sticky=tk.W, padx=(8, 4))
        self._vincular(ttk.Label(settings_frame, style="Hint.TLabel"), "settings.segundos").grid(
            row=0, column=2, sticky=tk.W
        )

        self._vincular(ttk.Label(settings_frame), "settings.tecla").grid(row=0, column=3, sticky=tk.W, padx=(20, 0))
        self.key_var = tk.StringVar(value=KEY_CHOICES.get(self.settings.press_key, "Shift"))
        self.key_combo = ttk.Combobox(
            settings_frame,
            values=KEY_LABELS,
            textvariable=self.key_var,
            state="readonly",
            width=12,
        )
        self.key_combo.grid(row=0, column=4, sticky=tk.W, padx=(8, 0))

        self.var_mouse = tk.BooleanVar(value=self.settings.simulate_mouse)
        self.var_sound = tk.BooleanVar(value=self.settings.sound)
        self.var_overlay = tk.BooleanVar(value=self.settings.overlay)
        self.var_keep = tk.BooleanVar(value=self.settings.keep_teams)
        self.var_system = tk.BooleanVar(value=self.settings.system_telemetry)
        self.var_auto = tk.BooleanVar(value=self.settings.auto_start)
        self.var_startup = tk.BooleanVar(value=autostart.is_enabled())
        self.var_idle = tk.BooleanVar(value=self.settings.only_when_idle)
        self.var_fullscreen = tk.BooleanVar(value=self.settings.pause_fullscreen)

        options = ttk.Frame(settings_frame)
        options.grid(row=1, column=0, columnspan=5, sticky=tk.W, pady=(10, 0))
        options.columnconfigure(1, weight=1)
        self._vincular(
            ttk.Checkbutton(options, variable=self.var_mouse, command=self._on_mouse_toggle),
            "settings.opcao.mouse",
        ).grid(row=0, column=0, sticky=tk.W, padx=(0, 24))
        self._vincular(
            ttk.Checkbutton(options, variable=self.var_sound, command=self._on_sound_toggle),
            "settings.opcao.som",
        ).grid(row=0, column=1, sticky=tk.W)
        self._vincular(
            ttk.Checkbutton(options, variable=self.var_overlay, command=self._on_overlay_toggle),
            "settings.opcao.overlay",
        ).grid(row=1, column=0, sticky=tk.W, padx=(0, 24), pady=(4, 0))
        self._vincular(
            ttk.Checkbutton(options, variable=self.var_keep, command=self._on_keep_toggle),
            "settings.opcao.keep",
        ).grid(row=1, column=1, sticky=tk.W, pady=(4, 0))
        self._vincular(
            ttk.Checkbutton(options, variable=self.var_system, command=self._on_system_toggle),
            "settings.opcao.system",
        ).grid(row=2, column=0, sticky=tk.W, padx=(0, 24), pady=(4, 0))
        self._vincular(
            ttk.Checkbutton(options, variable=self.var_auto, command=self._on_auto_toggle),
            "settings.opcao.auto",
        ).grid(row=2, column=1, sticky=tk.W, pady=(4, 0))
        self._vincular(
            ttk.Checkbutton(options, variable=self.var_idle, command=self._on_idle_toggle),
            "settings.opcao.idle",
        ).grid(row=3, column=0, sticky=tk.W, padx=(0, 24), pady=(4, 0))
        self._vincular(
            ttk.Checkbutton(options, variable=self.var_fullscreen, command=self._on_fullscreen_toggle),
            "settings.opcao.fullscreen",
        ).grid(row=3, column=1, sticky=tk.W, pady=(4, 0))
        self._vincular(
            ttk.Checkbutton(options, variable=self.var_startup, command=self._on_startup_toggle),
            "settings.opcao.startup",
        ).grid(row=4, column=0, sticky=tk.W, pady=(4, 0))

        opacity_row = ttk.Frame(settings_frame)
        opacity_row.grid(row=2, column=0, columnspan=5, sticky=tk.W, pady=(12, 0))
        self._vincular(ttk.Label(opacity_row), "settings.opacidade").pack(side=tk.LEFT)
        self.opacity_var = tk.DoubleVar(value=self.settings.opacity)
        self.opacity_scale = ttk.Scale(
            opacity_row,
            from_=50,
            to=100,
            orient=tk.HORIZONTAL,
            length=200,
            variable=self.opacity_var,
            command=self._on_opacity_change,
        )
        self.opacity_scale.pack(side=tk.LEFT, padx=(10, 8))
        self.opacity_label = ttk.Label(
            opacity_row,
            text=f"{self.settings.opacity}%",
            style="Hint.TLabel",
        )
        self.opacity_label.pack(side=tk.LEFT)

        idioma_row = ttk.Frame(settings_frame)
        idioma_row.grid(row=3, column=0, columnspan=5, sticky=tk.W, pady=(12, 0))
        self._vincular(ttk.Label(idioma_row), "settings.idioma").pack(side=tk.LEFT)
        self.language_var = tk.StringVar(
            value=ROTULOS_DE_IDIOMA.get(idioma_atual(), ROTULOS_DE_IDIOMA["pt-BR"])
        )
        self.language_combo = ttk.Combobox(
            idioma_row,
            textvariable=self.language_var,
            values=list(ROTULOS_DE_IDIOMA.values()),
            state="readonly",
            width=20,
        )
        self.language_combo.pack(side=tk.LEFT, padx=(10, 8))
        self.language_combo.bind("<<ComboboxSelected>>", lambda _evento: self._on_language_change())
        self._vincular(ttk.Label(idioma_row, style="Hint.TLabel"), "settings.idioma.dica").pack(
            side=tk.LEFT
        )

        self.update_anchor = settings_frame
        self.update_frame = ttk.LabelFrame(ajustes, padding=10)
        self._vincular(self.update_frame, "update.titulo")
        self.update_text_var = tk.StringVar()
        ttk.Label(
            self.update_frame,
            textvariable=self.update_text_var,
            wraplength=470,
            justify=tk.LEFT,
        ).pack(anchor=tk.W)
        self.update_status_var = tk.StringVar()
        ttk.Label(
            self.update_frame,
            textvariable=self.update_status_var,
            style="Hint.TLabel",
            wraplength=470,
            justify=tk.LEFT,
        ).pack(anchor=tk.W)
        update_buttons = ttk.Frame(self.update_frame)
        update_buttons.pack(anchor=tk.W, pady=(8, 0))
        self.update_now_button = ttk.Button(
            update_buttons,
            style="Accent.TButton",
            command=self._on_update_now,
        )
        self._vincular(self.update_now_button, "update.agora")
        self.update_now_button.pack(side=tk.LEFT)
        self.update_later_button = ttk.Button(
            update_buttons,
            command=self._on_update_later,
        )
        self._vincular(self.update_later_button, "update.depois")
        self.update_later_button.pack(side=tk.LEFT, padx=(8, 0))
        self.update_skip_button = ttk.Button(
            update_buttons,
            command=self._on_update_skip,
        )
        self._vincular(self.update_skip_button, "update.pular")
        self.update_skip_button.pack(side=tk.LEFT, padx=(8, 0))
        self.update_notes_button = ttk.Button(
            update_buttons,
            command=self._on_update_notes,
        )
        self._vincular(self.update_notes_button, "update.novidades")
        self.update_notes_button.pack(side=tk.LEFT, padx=(8, 0))

        actions = ttk.Frame(container)
        actions.pack(fill=tk.X, pady=8)
        self.action_button = ttk.Button(
            actions,
            style="Accent.TButton",
            command=self.toggle_simulation,
        )
        self._vincular(self.action_button, "actions.ativar")
        self.action_button.pack(side=tk.LEFT)

        footer = ttk.Frame(container)
        footer.pack(fill=tk.X, pady=(8, 0))
        ttk.Label(
            footer,
            text=f"v{__version__} - {COMPANY}",
            style="Hint.TLabel",
        ).pack(side=tk.LEFT)

        self._layout_compacto = None
        self._aplicar_layout(largura)
        self.root.bind("<Configure>", self._ao_redimensionar, add="+")
        self.root.bind("<Escape>", self._ao_escape_do_menu, add="+")

    def _window_bar(self, parent: ttk.Frame) -> ttk.Frame:
        """Controles de janela que existem no Windows e no Linux.

        O "X" da moldura continua ocultando para a bandeja (a barra de tarefas nao
        some por acidente); recolher, maximizar/restaurar e sair ficam aqui, sempre
        no mesmo lugar nas duas plataformas.
        """
        barra = ttk.Frame(parent)
        barra.pack(fill=tk.X, pady=(8, 0))
        botoes = ttk.Frame(barra)
        botoes.pack(side=tk.RIGHT)
        self.min_button = ttk.Button(botoes, command=self._recolher_janela)
        self._vincular(self.min_button, "windowbar.recolher")
        self.min_button.pack(side=tk.LEFT)
        self.max_button = ttk.Button(botoes, command=self._alternar_maximizacao)
        self._vincular(self.max_button, "windowbar.maximizar")
        self.max_button.pack(side=tk.LEFT, padx=(6, 0))
        self.hide_button = ttk.Button(botoes, command=self.hide_window)
        self._vincular(self.hide_button, "windowbar.ocultar")
        self.hide_button.pack(side=tk.LEFT, padx=(6, 0))
        self.quit_button = ttk.Button(botoes, command=self.quit)
        self._vincular(self.quit_button, "windowbar.sair")
        self.quit_button.pack(side=tk.LEFT, padx=(6, 0))
        self._dica_barra_label = self._vincular(
            ttk.Label(
                barra,
                style="Hint.TLabel",
                wraplength=360,
                justify=tk.LEFT,
            ),
            "windowbar.dica",
        )
        self._dica_barra_label.pack(side=tk.LEFT)
        return barra

    # --- Idioma da tela -----------------------------------------------------

    def _vincular(self, widget, chave: str, opcao: str = "text", **valores: object):
        """Escreve o texto traduzido agora e guarda o alvo para a troca de idioma."""
        widget.configure(**{opcao: t(chave, **valores)})
        self._i18n_vivos.append((widget, chave, opcao, dict(valores)))
        return widget

    def _vincular_var(self, variavel, chave: str, **valores: object) -> None:
        variavel.set(t(chave, **valores))
        self._i18n_vivos.append((variavel, chave, "", dict(valores)))

    def _titulo_janela(self, window: tk.Toplevel, chave: str) -> tk.Toplevel:
        """Escreve o titulo no idioma atual e guarda a janela para a troca ao vivo."""
        try:
            window.title(t(chave))
        except tk.TclError:
            return window
        self._titulos_vivos.append((window, chave))
        return window

    def _on_language_change(self) -> None:
        """Guarda a escolha no config.json e repinta os textos vivos do painel."""
        rotulo = str(self.language_var.get())
        idioma = "en" if rotulo == ROTULOS_DE_IDIOMA["en"] else "pt-BR"
        if idioma == idioma_atual():
            return
        definir_idioma(idioma)
        self.settings.language = idioma
        try:
            save_settings(self.settings)
        except OSError as exc:
            self.log_system(f"Nao foi possivel guardar o idioma: {exc}")
            self.settings.language = idioma_atual()
            definir_idioma(self.settings.language)
            self.language_var.set(ROTULOS_DE_IDIOMA[self.settings.language])
            return
        self._aplicar_idioma_nos_textos()
        self.log_event("Idioma do painel alterado.")

    def _aplicar_idioma_nos_textos(self) -> None:
        for alvo, chave, opcao, valores in self._i18n_vivos:
            texto = t(chave, **valores)
            try:
                if opcao:
                    alvo.configure(**{opcao: texto})
                else:
                    alvo.set(texto)
            except tk.TclError:
                continue
        for janela, chave in self._titulos_vivos:
            try:
                if janela.winfo_exists():
                    janela.title(t(chave))
            except tk.TclError:
                continue
        self._notebook.tab(0, text=t("tabs.operacao"))
        self._notebook.tab(1, text=t("tabs.ajustes"))
        self._refresh_overlay_button()
        self._set_status()
        self._atualizar_status_rapido()
        # as linhas de estado das janelas abertas sao calculadas, nao catalogo:
        # sem recalcular, o texto velho ficaria congelado na tela trocada.
        self._refresh_sms_ui()
        self._refresh_messaging_ui()
        if self._acesso_window is not None and self._acesso_window.winfo_exists():
            self._remontar_quadro_de_acesso()
        if self._logs_window is not None and self._logs_window.winfo_exists():
            try:
                self._logs_notebook.tab(0, text=t("logs.eventos"))
                self._logs_notebook.tab(1, text=t("logs.sistema"))
            except (tk.TclError, AttributeError):
                pass
        self.language_var.set(ROTULOS_DE_IDIOMA[idioma_atual()])

    # --- Layout responsivo e menu sanduiche ---------------------------------

    def _ao_redimensionar(self, event) -> None:
        if event.widget is not self.root or event.width < 240:
            return
        try:
            self._aplicar_layout(int(event.width))
        except tk.TclError:
            pass

    def _aplicar_layout(self, largura: int) -> None:
        """Adapta o painel ao tamanho da janela (corte do grid em 768px).

        Abaixo de 768px os dois cartoes da primeira dobra empilham numa coluna e o
        menu sanduiche se recolhe; de 768px para cima ficam lado a lado. No
        compacto a coluna 1 do hero perde o peso, senao ela fica vazia e come
        metade da largura util. As quebras de linha sao recalculadas com folga
        para o texto nao encostar na borda nem empurrar o status do cabecalho.
        """
        compacto = largura < LARGURA_DESKTOP
        if compacto != self._layout_compacto:
            self._layout_compacto = compacto
            self._hero_frame.columnconfigure(1, weight=0 if compacto else 1)
            if compacto:
                self._cartao_protetor.grid(row=0, column=0, sticky="nsew")
                self._cartao_pdv.grid(row=1, column=0, sticky="nsew", pady=(12, 0))
            else:
                self._cartao_protetor.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
                self._cartao_pdv.grid(row=0, column=1, sticky="nsew", padx=(10, 0))
        if compacto and self._menu_aberto:
            self._fechar_menu()
        quebra = max(240, largura - 120) if compacto else max(280, (largura - 190) // 2)
        self._cta_texto_label.configure(wraplength=quebra)
        self._cta_pdv_texto_label.configure(wraplength=quebra)
        self._cabecalho_dependencia_label.configure(
            wraplength=max(170, min(560, largura - 500))
        )
        self._quick_status_label.configure(wraplength=max(150, min(300, largura // 3)))
        self._screen_aviso_label.configure(wraplength=max(200, largura - 480))
        self._dica_barra_label.configure(wraplength=max(220, largura - 560))

    def _ao_escape_do_menu(self, _event=None):
        if self._menu_aberto:
            self._fechar_menu()
            self._menu_botao.focus_set()
            return "break"
        return None

    def _alternar_menu(self) -> None:
        if self._menu_aberto:
            self._fechar_menu()
        else:
            self._menu_quadro.pack(fill=tk.X, before=self._barra_janela)
            self._menu_aberto = True
            if self._menu_botoes:
                self._menu_botoes[0].focus_set()

    def _fechar_menu(self) -> None:
        if self._menu_aberto:
            self._menu_quadro.pack_forget()
            self._menu_aberto = False

    def _ir_para_inicio(self) -> None:
        self._fechar_menu()
        self._notebook.select(self._aba_operacao)
        self._canvas.yview_moveto(0)

    def _menu_abrir_celular(self) -> None:
        self._fechar_menu()
        self.open_sms_panel()

    def _menu_abrir_caixa_de_email(self) -> None:
        self._fechar_menu()
        self._open_meios_window(foco=CANAL_EMAIL)

    def _menu_abrir_canais(self) -> None:
        self._fechar_menu()
        self._open_meios_window(foco=CANAL_CELULAR)

    def _menu_abrir_diagnostico(self) -> None:
        self._fechar_menu()
        self.open_logs()

    def _texto_status_rapido(self) -> str:
        """Resumo do cabecalho: o celular esta pareado e qual canal esta ativo.

        Le apenas o que ja esta na memoria (nada de rede): e um retrato do momento,
        atualizado quando a ponte ou a barra 2.0 mudam de estado.
        """
        config = getattr(self, "sms_config", None)
        if config is None:
            celular = t("quick.celular.confirmar")
        elif not getattr(config, "enabled", False):
            celular = t("quick.celular.desligada")
        else:
            barra = getattr(self, "messaging_config", None)
            bloco: dict = {}
            if barra is not None:
                try:
                    bloco = barra.settings_for(CANAL_CELULAR)
                except Exception:
                    bloco = {}
            host = str(bloco.get("host") or getattr(config, "phone_host", "") or "")
            pareado = bool(
                getattr(config, "has_phone_key", lambda: False)()
                or str(bloco.get("chave_celular") or "").strip()
            )
            if pareado:
                celular = t("quick.celular.pareado", host=host or t("sms.rede_local"))
            else:
                celular = t("quick.celular.aguardando")
        barra = getattr(self, "messaging_config", None)
        if barra is not None and getattr(barra, "enabled", False):
            porta = getattr(barra, "port", None)
            if porta:
                canal = t("quick.canal.ligado", porta=porta)
            else:
                canal = t("quick.canal.desconhecido")
        else:
            canal = t("quick.canal.desligado")
        return t("quick.juncao", celular=celular, canal=canal)

    def _atualizar_status_rapido(self) -> None:
        var = getattr(self, "quick_status_var", None)
        if var is not None:
            var.set(self._texto_status_rapido())

    def _make_log_tab(self, notebook: ttk.Notebook, title: str) -> tk.Text:
        frame = ttk.Frame(notebook)
        notebook.add(frame, text=title)
        scrollbar = ttk.Scrollbar(frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        text = tk.Text(
            frame,
            height=7,
            wrap=tk.WORD,
            state=tk.DISABLED,
            font=("Consolas", 9),
            background="#f8fafc",
            relief=tk.FLAT,
            padx=6,
            pady=6,
        )
        text.pack(fill=tk.BOTH, expand=True)
        text.configure(yscrollcommand=scrollbar.set)
        scrollbar.configure(command=text.yview)
        return text

    def _corpo_rolavel(self, window: tk.Toplevel, padding: int = 12) -> tuple[ttk.Frame, ttk.Frame]:
        """Moldura que rola quando o conteudo nao cabe na janela (tela pequena).

        Devolve o quadro onde a tela monta o seu conteudo e a casca que engole tudo
        quando a janela e remontada. O "break" na roda do mouse e o que impede a
        janela de cima de rolar o painel de baixo, que tambem usa bind_all.
        """
        casca = ttk.Frame(window)
        casca.pack(fill=tk.BOTH, expand=True)
        canvas = tk.Canvas(casca, highlightthickness=0, bd=0)
        barra = ttk.Scrollbar(casca, orient=tk.VERTICAL, command=canvas.yview)
        canvas.configure(yscrollcommand=barra.set)
        barra.pack(side=tk.RIGHT, fill=tk.Y)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        corpo = ttk.Frame(canvas, padding=padding)
        item = canvas.create_window((0, 0), window=corpo, anchor=tk.NW)
        corpo.bind("<Configure>", lambda _e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda e: canvas.itemconfigure(item, width=e.width))

        def rolar(event) -> str:
            if event.widget.winfo_class() in ("Text", "TCombobox", "TSpinbox", "TScale", "Scale"):
                return ""
            passo = -3 if getattr(event, "delta", 0) > 0 or getattr(event, "num", 0) == 4 else 3
            canvas.yview_scroll(passo, "units")
            return "break"

        window.bind("<MouseWheel>", rolar, add="+")
        window.bind("<Button-4>", rolar, add="+")
        window.bind("<Button-5>", rolar, add="+")
        return corpo, casca

    # --- Ponte local de SMS -------------------------------------------------

    def open_sms_panel(self) -> None:
        if self._sms_window is not None and self._sms_window.winfo_exists():
            self._sms_window.deiconify()
            self._sms_window.lift()
            self._sms_window.focus_force()
            self._refresh_sms_ui()
            self._refresh_messaging_ui()
            return
        window = tk.Toplevel(self.root)
        self._titulo_janela(window, "sms.titulo")
        largura, _altura = _dimensao_de_tela(window, 900, 760, piso=(720, 620))
        window.transient(self.root)
        window.protocol("WM_DELETE_WINDOW", self._close_sms_window)
        self._sms_window = window
        self._build_sms_window(window, largura)
        self._refresh_sms_ui()
        self._refresh_messaging_ui()

    def _close_sms_window(self) -> None:
        window, self._sms_window = self._sms_window, None
        if window is not None:
            try:
                window.destroy()
            except tk.TclError:
                pass

    def _build_sms_window(self, window: tk.Toplevel, largura: int | None = None) -> None:
        outer, _casca = self._corpo_rolavel(window)
        self._sms_corpo = outer
        self._sms_wraps_span: list[ttk.Label] = []
        colunas = 1
        linha_barra = 3
        linha_recente = linha_barra + 1

        outer.columnconfigure(0, weight=1)
        outer.rowconfigure(linha_recente, weight=1)

        header = ttk.Frame(outer)
        header.grid(row=0, column=0, columnspan=colunas, sticky=tk.EW)
        header.columnconfigure(0, weight=1)
        self._sms_header = header
        self.sms_status_var = tk.StringVar(value=t("sms.verificando"))
        self._vincular_var(self.sms_status_var, "sms.verificando")
        self.sms_detail_var = tk.StringVar(value="")
        ttk.Label(header, textvariable=self.sms_status_var, style="Value.TLabel").grid(row=0, column=0, sticky=tk.W)
        self.sms_enabled_var = tk.BooleanVar(value=bool(self.sms_config and self.sms_config.enabled))
        self._vincular(
            ttk.Checkbutton(
                header,
                text="",
                variable=self.sms_enabled_var,
                command=self._on_sms_enabled,
            ),
            "sms.ponte_ativa",
        ).grid(row=0, column=1, sticky=tk.E)
        self._sms_wraps_span.append(
            ttk.Label(
                header,
                textvariable=self.sms_detail_var,
                style="Hint.TLabel",
                justify=tk.LEFT,
            )
        )
        self._sms_wraps_span[-1].grid(row=1, column=0, columnspan=2, sticky=tk.W, pady=(4, 0))
        self.sms_cta_var = tk.StringVar(value=t("sms.cta"))
        self._vincular_var(self.sms_cta_var, "sms.cta")
        self._sms_wraps_span.append(
            ttk.Label(
                header,
                textvariable=self.sms_cta_var,
                justify=tk.LEFT,
            )
        )
        self._sms_wraps_span[-1].grid(row=2, column=0, columnspan=2, sticky=tk.W, pady=(6, 0))

        actions = ttk.Frame(outer)
        actions.grid(row=1, column=0, columnspan=colunas, sticky=tk.W, pady=(8, 0))
        self._sms_actions = actions
        self._vincular(ttk.Button(actions, text="", command=self._on_find_phone), "sms.procurar").pack(
            side=tk.LEFT
        )
        self.sms_parear_button = self._vincular(
            ttk.Button(actions, text="", command=self._on_show_qr), "sms.parear"
        )
        self.sms_parear_button.pack(side=tk.LEFT, padx=(8, 0))
        self.sms_avancado_botao = self._vincular(
            ttk.Button(actions, text="", command=self._alternar_avancado_do_celular),
            "sms.avancado_mostrar",
        )
        self.sms_avancado_botao.pack(side=tk.LEFT, padx=(8, 0))

        avancado = self._vincular(ttk.LabelFrame(outer, text="", padding=8), "sms.avancado_titulo")
        self.sms_avancado_frame = avancado
        avancado.grid(row=2, column=0, columnspan=colunas, sticky=tk.EW, pady=(10, 0))
        avancado.grid_remove()
        avancado.columnconfigure(1, weight=1)
        self._sms_campos: dict[str, object] = {}
        definicao = _campos_dos_canais().get(CANAL_CELULAR, ())
        guardados = (
            self.messaging_config.settings_for(CANAL_CELULAR)
            if self.messaging_config is not None
            else {}
        )
        self._meio_rotulos = []
        for indice, (chave, rotulo, tipo, padrao) in enumerate(definicao):
            self._sms_campos[chave] = self._campo_de_ajuste(
                avancado, indice, chave, rotulo, tipo, padrao, guardados
            )
        self._meio_rotulos = []
        self._vincular(
            ttk.Button(avancado, text="", command=self._salvar_celular_avancado), "sms.salvar_avancado"
        ).grid(row=len(definicao), column=0, columnspan=2, sticky=tk.W, pady=(8, 0))
        dica = self._vincular(
            ttk.Label(avancado, text="", style="Hint.TLabel", justify=tk.LEFT),
            "sms.avancado_dica",
        )
        dica.grid(row=len(definicao) + 1, column=0, columnspan=2, sticky=tk.W, pady=(6, 0))
        self._sms_wraps_span.append(dica)

        self._build_messaging_block(outer, linha_barra, colunas)

        recent = self._vincular(ttk.LabelFrame(outer, text="", padding=8), "sms.ultimos_envios")
        recent.grid(row=linha_recente, column=0, columnspan=colunas, sticky=tk.NSEW, pady=(10, 0))
        recent.columnconfigure(0, weight=1)
        recent.rowconfigure(0, weight=1)
        self.sms_text = tk.Text(
            recent,
            height=5,
            wrap=tk.WORD,
            state=tk.DISABLED,
            font=("Consolas", 9),
            background="#f8fafc",
            relief=tk.FLAT,
            padx=6,
            pady=6,
        )
        self.sms_text.grid(row=0, column=0, sticky=tk.NSEW)

        footer = ttk.Frame(outer)
        footer.grid(row=linha_recente + 1, column=0, columnspan=colunas, sticky=tk.EW, pady=(10, 0))
        self._sms_footer = footer
        # Os botoes entram antes da dica: quem entra primeiro no pack reserva a
        # largura, e os controles nunca ficam cortados pelo texto de apoio.
        self._vincular(ttk.Button(footer, text="", command=self._close_sms_window), "sms.fechar").pack(
            side=tk.RIGHT
        )
        self._sms_wraps_span.append(
            self._vincular(
                ttk.Label(
                    footer,
                    text="",
                    style="Hint.TLabel",
                    justify=tk.LEFT,
                ),
                "sms.rodape",
            )
        )
        self._sms_wraps_span[-1].pack(side=tk.LEFT)
        self._sms_recent = recent
        self._sms_ultima_largura = largura
        window.bind("<Configure>", self._sms_ao_redimensionar, add="+")
        self._sms_reflow(int(largura or 0) or 720)

        if not SMS_AVAILABLE:
            self._vincular_var(self.sms_status_var, "sms.sem_ponte")
            self._vincular_var(self.sms_detail_var, "sms.dependencia_ausente", erro=SMS_IMPORT_ERROR)

    def _sms_ao_redimensionar(self, event) -> None:
        if event.widget.winfo_toplevel() is not event.widget:
            return
        try:
            self._sms_reflow(int(event.width))
        except tk.TclError:
            pass

    def _sms_reflow(self, largura: int) -> None:
        """Recalcula a quebra dos textos da janela do celular pela largura real."""
        largura = max(360, int(largura))
        span = max(260, largura - 70)
        for rotulo in self._sms_wraps_span:
            try:
                rotulo.configure(wraplength=span)
            except tk.TclError:
                pass

    def _build_messaging_block(self, outer: ttk.Frame, row: int, colunas: int = 1) -> None:
        """O quadro da barra 2.0 dentro da aba do celular.

        A tela nao fala em porta, motorista nem assinatura. O lojista ve duas
        perguntas - se a barra esta ligada e por onde cada programa envia - e uma
        linha de resposta por programa, que e o que ele precisa para saber se pode
        voltar ao caixa.
        """
        quadro = self._vincular(ttk.LabelFrame(outer, text="", padding=8), "msg.titulo")
        quadro.grid(row=row, column=0, columnspan=colunas, sticky=tk.EW, pady=(10, 0))
        quadro.columnconfigure(1, weight=1)
        if not MESSAGING_AVAILABLE:
            self._sms_wraps_span.append(
                self._vincular(
                    ttk.Label(
                        quadro,
                        text="",
                        style="Hint.TLabel",
                        justify=tk.LEFT,
                    ),
                    "msg.indisponivel",
                    erro=MESSAGING_IMPORT_ERROR,
                )
            )
            self._sms_wraps_span[-1].grid(row=0, column=0, columnspan=2, sticky=tk.W)
            return
        self.msg_dependencia_var = tk.StringVar(value=t("msg.dependencia"))
        self._vincular_var(self.msg_dependencia_var, "msg.dependencia")
        self._sms_wraps_span.append(
            ttk.Label(
                quadro,
                textvariable=self.msg_dependencia_var,
                justify=tk.LEFT,
            )
        )
        self._sms_wraps_span[-1].grid(row=0, column=0, columnspan=2, sticky=tk.W, pady=(0, 6))
        self.msg_enabled_var = tk.BooleanVar(value=False)
        self._vincular(
            ttk.Checkbutton(
                quadro,
                text="",
                variable=self.msg_enabled_var,
                command=self._on_messaging_enabled,
            ),
            "msg.ligar",
        ).grid(row=1, column=0, columnspan=2, sticky=tk.W)
        self.msg_meio_var: dict[str, tk.StringVar] = {}
        self.msg_status_var: dict[str, tk.StringVar] = {}
        rotulos = [_rotulo_meio(nome) for nome in _canais_da_tela()]
        self.msg_rotulos = rotulos
        self.msg_quadro = quadro
        linha = 2
        for origem in _origens_da_barra(self.messaging_config):
            linha = self._linha_de_origem(quadro, linha, origem, rotulos)
        self.msg_proxima_linha = linha
        acoes = ttk.Frame(quadro)
        self.msg_acoes = acoes
        acoes.grid(row=linha, column=0, columnspan=2, sticky=tk.W, pady=(8, 0))
        botoes = ttk.Frame(acoes)
        botoes.grid(row=0, column=0, sticky=tk.W)
        self._vincular(ttk.Button(botoes, text="", command=self._on_testar_acesso), "msg.testar").pack(
            side=tk.LEFT
        )
        self._vincular(
            ttk.Button(botoes, text="", command=self._abrir_janela_de_acesso), "msg.criar"
        ).pack(side=tk.LEFT, padx=(8, 0))
        self._vincular(
            ttk.Button(botoes, text="", command=self._open_meios_window), "msg.ajustar"
        ).pack(side=tk.LEFT, padx=(8, 0))
        self.msg_verificado_var = tk.StringVar(value=t("msg.sem_teste"))
        self._vincular_var(self.msg_verificado_var, "msg.sem_teste")
        self._sms_wraps_span.append(
            ttk.Label(
                quadro,
                textvariable=self.msg_verificado_var,
                style="Hint.TLabel",
                justify=tk.LEFT,
            )
        )
        self._sms_wraps_span[-1].grid(row=linha + 1, column=0, columnspan=2, sticky=tk.W, pady=(4, 0))

    def _init_sms(self) -> None:
        """Le o arquivo do celular. Ligado, sobe apenas a porta de pareamento."""
        if not SMS_AVAILABLE:
            self.log_system(f"Pareamento do celular indisponivel: {SMS_IMPORT_ERROR}")
            return
        try:
            self.sms_config = load_sms_config()
        except Exception as exc:
            self.sms_config = None
            self.log_system(f"Pareamento do celular indisponivel: {exc}")
            return
        if self.sms_config.enabled:
            self._start_sms_services()
        self._sms_poll_job = self.root.after(2500, self._sms_tick)
        self._atualizar_status_rapido()

    def _start_sms_services(self) -> None:
        """Sobe a porta que o Gasparzinho procura para se apresentar."""
        if self.sms_config is None or self.sms_server is not None:
            return
        server = None
        try:
            server = SmsHttpServer(
                self.sms_config,
                on_diagnostic=self._on_sms_diagnostic,
                on_log=self._on_sms_log,
                on_pairing=self._on_pairing,
            )
            server.start()
        except OSError as exc:
            if server is not None:
                try:
                    server.stop()
                except Exception:
                    pass
            self.log_system(f"Nao foi possivel abrir a porta {self.sms_config.http_port}: {exc}")
            return
        self.sms_server = server
        self.log_event(f"Porta de pareamento ativa na porta {server.port}.")

    def _stop_sms_services(self) -> None:
        server, self.sms_server = self.sms_server, None
        if server is not None:
            try:
                server.stop()
            except Exception:
                pass

    def _on_pairing(self, info: dict) -> None:
        """O pareamento concluido chega da thread do servidor: aplica na tela."""
        self.ui(self._aplicar_pareamento, info)

    def _aplicar_pareamento(self, info: dict) -> None:
        """Sela o segredo no cofre e preenche o canal sem pedir digitacao ao lojista."""
        config = self.messaging_config
        vault = self._cofre_da_barra()
        if config is None or vault is None:
            return
        segredo = str(info.get("shared_secret_b64") or "").strip()
        host = str(info.get("phone_host") or "").strip()
        try:
            porta = int(info.get("phone_port") or 0)
        except (TypeError, ValueError):
            porta = 0
        bloco = dict(config.settings_for(CANAL_CELULAR))
        if segredo:
            bloco["segredo_sealed"] = vault.seal(segredo)
        chave = str(info.get("phone_public_key_b64") or "").strip()
        if chave:
            bloco["chave_celular"] = chave
        if host and host not in ("127.0.0.1", "::1"):
            bloco["host"] = host
        if porta:
            bloco["porta"] = str(porta)
        bloco["ligada"] = True
        bloco.setdefault("descobrir", True)
        bloco.setdefault("exigir_e2e", True)
        config.set_settings(CANAL_CELULAR, bloco)
        email = dict(config.settings_for(CANAL_EMAIL))
        if segredo:
            # o celular aprendeu este segredo no QR: a reserva de e-mail usa o mesmo
            email["bridge_key_sealed"] = vault.seal(segredo)
        for chave_email, valor in PRESET_DE_EMAIL_DO_PAREAMENTO.items():
            if not str(email.get(chave_email) or "").strip():
                email[chave_email] = valor
        config.set_settings(CANAL_EMAIL, email)
        if not self._salvar_configuracao_da_barra():
            return
        if self.sms_config is not None:
            if host:
                self.sms_config.phone_host = host
            if porta:
                self.sms_config.phone_port = porta
            try:
                self.sms_config.save()
            except OSError:
                pass
        self.log_event(
            "Celular pareado: segredo selado no cofre e ajustes do canal preenchidos."
        )
        self._reiniciar_a_barra()
        self._refresh_sms_ui()

    # --- Barra de mensagens 2.0 ----------------------------------------------

    def _init_messaging(self) -> None:
        """Le o arquivo da barra 2.0 e liga o motor quando o arquivo manda.

        O padrao e ``enabled: false``: neste caso nada monta e nenhuma porta abre.
        """
        if not MESSAGING_AVAILABLE:
            self.log_system(f"Barra de mensagens indisponivel: {MESSAGING_IMPORT_ERROR}")
            return
        try:
            self.messaging_config = load_messaging_config()
            if self.messaging_config.enabled:
                self._start_messaging()
        except Exception as exc:
            self.messaging_service = None
            self.log_system(f"Barra de mensagens indisponivel: {exc}")
        self._refresh_messaging_ui()
        self._atualizar_status_rapido()

    def _start_messaging(self) -> None:
        service = MessagingService.from_config(on_log=self._on_messaging_log)
        if not service.start():
            service.close()
            self.messaging_service = None
            return
        self.messaging_service = service

    def _stop_messaging(self) -> None:
        service, self.messaging_service = self.messaging_service, None
        if service is None:
            return
        try:
            service.close()
        except Exception as exc:
            self.log_system(f"Fechando a barra de mensagens: {exc}")

    def _on_messaging_log(self, message: str) -> None:
        self.log_event(f"Mensagens 2.0: {message}")

    # ------------------------------------------- a barra na tela de quem atende

    def _on_messaging_enabled(self) -> None:
        """Liga ou desliga a barra 2.0 e entrega o celular a quem fica de pe."""
        config = self.messaging_config
        if config is None or not hasattr(self, "msg_enabled_var"):
            return
        ligado = bool(self.msg_enabled_var.get())
        if ligado == config.enabled:
            return
        config.enabled = ligado
        if not self._salvar_configuracao_da_barra():
            # o que nao foi para o disco nao pode ficar na memoria: a tela releria True
            config.enabled = not ligado
            self.msg_enabled_var.set(config.enabled)
            return
        if ligado:
            self.log_event("Barra de mensagens 2.0 ligada.")
            self._start_messaging()
        else:
            self._stop_messaging()
            self.log_event("Barra de mensagens 2.0 desligada.")
        self._refresh_sms_ui()
        self._refresh_messaging_ui()

    def _on_meio_change(self, origem: str) -> None:
        """A troca do canal de uma origem. O outro programa nao e tocado."""
        config = self.messaging_config
        variavel = getattr(self, "msg_meio_var", {}).get(origem)
        if config is None or variavel is None:
            return
        rotulo = str(variavel.get()).strip()
        if rotulo not in APELIDO_DO_MEIO:
            # nome que so existe no arquivo: a tela nao escolhe o que nao conhece
            variavel.set(_rotulo_meio(config.transport_for(origem)))
            return
        nome = APELIDO_DO_MEIO[rotulo]
        if nome == config.transport_for(origem):
            return
        anterior = config.transport_for(origem)
        config.set_transport(origem, nome)
        if not self._salvar_configuracao_da_barra():
            config.set_transport(origem, anterior)
            variavel.set(_rotulo_meio(anterior))
            return
        self.log_event(f"{self._rotulo_origem(origem)} passa a enviar por {rotulo}.")
        self._reiniciar_a_barra()
        self._refresh_sms_ui()

    def _reiniciar_a_barra(self) -> None:
        """Rel o arquivo para a escolha valer na hora, sem fechar o Gaspar."""
        self._stop_messaging()
        if self.messaging_config is not None and self.messaging_config.enabled:
            self._start_messaging()
        self._refresh_messaging_ui()
        self._atualizar_status_rapido()

    def _salvar_configuracao_da_barra(self) -> bool:
        """Escreve o arquivo da barra. False quando o disco nao deixa - e a tela nao finge."""
        config = self.messaging_config
        if config is None:
            return False
        try:
            config.save()
        except OSError as exc:
            self.log_system(f"Nao foi possivel salvar a barra de mensagens: {exc}")
            return False
        return True

    def _linha_de_origem(self, quadro, linha: int, origem: str, rotulos: list[str]) -> int:
        """Uma linha da barra: quem envia, por onde, e a resposta do canal.

        Devolve a proxima linha livre do quadro, para quem monta varias em sequencia.
        """
        self._vincular(
            ttk.Label(quadro, text=""), "msg.envia_por", origem=self._rotulo_origem(origem)
        ).grid(row=linha, column=0, sticky=tk.W, pady=(6, 0))
        escolha = tk.StringVar(value=_rotulo_meio(""))
        combo = ttk.Combobox(
            quadro,
            textvariable=escolha,
            values=rotulos,
            state="readonly",
            width=32,
        )
        combo.grid(row=linha, column=1, sticky=tk.EW, padx=(8, 0), pady=(6, 0))
        combo.bind("<<ComboboxSelected>>", lambda _evento, o=origem: self._on_meio_change(o))
        estado = tk.StringVar(value="")
        ttk.Label(
            quadro, textvariable=estado, style="Hint.TLabel", wraplength=520, justify=tk.LEFT
        ).grid(row=linha + 1, column=0, columnspan=2, sticky=tk.W)
        self.msg_meio_var[origem] = escolha
        self.msg_status_var[origem] = estado
        return linha + 2

    def _acrescentar_origens_novas(self, config: object) -> None:
        """Origem que o arquivo apresentou depois da janela aberta ganha a sua linha."""
        quadro = getattr(self, "msg_quadro", None)
        if quadro is None:
            return
        novas = [
            origem
            for origem in _origens_da_barra(config, self._msg_sondas.keys())
            if origem not in self.msg_meio_var
        ]
        for origem in novas:
            self.msg_proxima_linha = self._linha_de_origem(
                quadro, self.msg_proxima_linha, origem, self.msg_rotulos
            )
            self.msg_acoes.grid_configure(row=self.msg_proxima_linha)

    def _refresh_messaging_ui(self) -> None:
        """As linhas de resposta da barra: o que o arquivo diz e o que o canal informa."""
        if not MESSAGING_AVAILABLE or not hasattr(self, "msg_status_var"):
            return
        config = self.messaging_config
        if config is None:
            for origem, variavel in self.msg_status_var.items():
                variavel.set(t("msg.lendo", origem=self._rotulo_origem(origem)))
            return
        self.msg_enabled_var.set(config.enabled)
        self._acrescentar_origens_novas(config)
        service = self.messaging_service
        for origem in _origens_da_barra(config, self._msg_sondas.keys()):
            nome = config.transport_for(origem)
            escolha = self.msg_meio_var.get(origem)
            if escolha is not None and escolha.get() != _rotulo_meio(nome):
                escolha.set(_rotulo_meio(nome))
            if not nome:
                self.msg_status_var[origem].set(
                    t("msg.sem_canal", origem=self._rotulo_origem(origem))
                )
                continue
            texto = t("msg.linha", origem=self._rotulo_origem(origem), meio=_rotulo_meio(nome))
            if not config.enabled:
                texto += t("msg.barra_desligada")
            elif service is None:
                texto += t("msg.barra_nao_subiu")
            else:
                saude = service.registry.health_for(origem)
                if saude.available:
                    texto += t("msg.pronto")
                    texto += f" - {saude.detail}" if saude.detail else ""
                    texto += f" ({saude.reason})" if saude.reason else ""
                else:
                    texto += t(
                        "msg.nao_pronto", motivo=saude.reason or t("msg.sem_motivo")
                    )
            self.msg_status_var[origem].set(texto)
        self._refresh_sondas()

    def _refresh_sondas(self) -> None:
        """A linha do ultimo teste de acesso, com a hora para nao virar boato."""
        if not self._msg_sondas:
            return
        partes = [f"{self._rotulo_origem(o)}: {self._msg_sondas[o]}" for o in sorted(self._msg_sondas)]
        self.msg_verificado_var.set(t("msg.ultimo_teste", partes="  |  ".join(partes)))

    def _on_testar_acesso(self) -> None:
        """Manda a pergunta de verdade a cada canal escolhido, sem enviar nada a ninguem."""
        config = self.messaging_config
        if not MESSAGING_AVAILABLE or config is None:
            messagebox.showinfo(
                t("testar.titulo"), t("testar.sem_barra"), parent=self.root
            )
            return
        escolhas = [
            (origem, config.transport_for(origem))
            for origem in _origens_da_barra(config, self._msg_sondas.keys())
        ]
        escolhas = [(origem, nome) for origem, nome in escolhas if nome]
        if not escolhas:
            messagebox.showinfo(
                t("testar.titulo"),
                t("testar.escolha"),
                parent=self.root,
            )
            return
        for origem, nome in escolhas:
            self._msg_sondas[origem] = t("msg.conferindo", meio=_rotulo_meio(nome))
            alvo = self.msg_status_var.get(origem)
            if alvo is not None:
                alvo.set(
                    t("msg.conferindo_agora", origem=self._rotulo_origem(origem), meio=_rotulo_meio(nome))
                )
        self._refresh_sondas()
        threading.Thread(target=self._testar_acesso_worker, args=(escolhas,), daemon=True).start()

    def _testar_acesso_worker(self, escolhas: list[tuple[str, str]]) -> None:
        for origem, nome in escolhas:
            saude = self._sondar_meio(nome)
            self.ui(self._apresentar_sonda, origem, nome, saude)

    def _sondar_meio(self, nome: str) -> Health:
        motorista = self._motorista_para_sonda(nome)
        if motorista is None:
            return Health(False, t("msg.sonda_canal_nao_montou"))
        try:
            return motorista.testar_acesso()
        except Exception as exc:  # a sonda nunca derruba o painel
            return Health(False, t("msg.sonda_falhou", erro=str(exc)[:120]))

    def _motorista_para_sonda(self, nome: str):
        """O canal vivo, ou um igual montado so para conferir quando a barra esta desligada."""
        service = self.messaging_service
        if service is not None:
            for motorista in service.registry.drivers():
                if motorista.name == nome:
                    return motorista
        config = self.messaging_config
        try:
            return construir_meio(
                nome,
                config.settings_for(nome) if config is not None else {},
                vault=self._cofre_da_barra(),
            )
        except Exception as exc:
            self.log_system(f"Canal '{nome}' nao montou para o teste: {str(exc)[:160]}")
            return None

    def _cofre_da_barra(self):
        service = self.messaging_service
        if service is not None:
            return service.vault
        try:
            return Vault.load_or_create(data_dir() / MESSAGING_KEY_FILENAME)
        except OSError as exc:
            self.log_system(f"O cofre da barra nao abriu: {exc}")
            return None

    def _apresentar_sonda(self, origem: str, nome: str, saude: Health) -> None:
        hora = datetime.now().strftime("%H:%M")
        if saude.available:
            resumo = t("msg.acesso_conferido") + (f" ({saude.detail})" if saude.detail else "")
            resumo += f" - {saude.reason}" if saude.reason else ""
        else:
            resumo = t(
                "msg.sem_acesso",
                motivo=saude.reason or t("msg.motivo_nao_informado"),
            )
        self._msg_sondas[origem] = f"{hora} {_rotulo_meio(nome)}: {resumo}"
        self.log_event(f"Teste de acesso {origem} ({_rotulo_meio(nome)}): {resumo}")
        self._refresh_messaging_ui()

    def _open_meios_window(self, foco: str | None = None) -> None:
        """A janela dos ajustes de cada canal: celular pela rede e caixa de e-mail.

        ``foco`` diz qual cartao o menu pediu; abrir pelo cartao certo evita que
        duas entradas do menu caiam no mesmo lugar sem diferenca nenhuma.
        """
        if not MESSAGING_AVAILABLE or self.messaging_config is None:
            messagebox.showinfo(
                t("canais.titulo_aviso"), t("canais.sem_barra"), parent=self.root
            )
            return
        if self._meios_window is not None and self._meios_window.winfo_exists():
            self._meios_window.deiconify()
            self._meios_window.lift()
            self._meios_window.focus_force()
            self._rolar_ate_cartao(foco)
            return
        window = tk.Toplevel(self.root)
        self._titulo_janela(window, "canais.titulo_janela")
        _dimensao_de_tela(window, 560, 660)
        window.transient(self.root)
        window.protocol("WM_DELETE_WINDOW", self._close_meios_window)
        self._meios_window = window
        self._montar_ajustes_dos_canais(window)
        self._rolar_ate_cartao(foco)

    def _rolar_ate_cartao(self, nome: str | None) -> None:
        if not nome:
            return
        quadro = getattr(self, "_meios_cartoes", {}).get(nome)
        if quadro is None or self._meios_window is None:
            return
        canvas = None
        for filho in self._meios_window.winfo_children():
            if isinstance(filho, ttk.Frame):
                for neto in filho.winfo_children():
                    if isinstance(neto, tk.Canvas):
                        canvas = neto
        if canvas is None:
            return
        try:
            self._meios_window.update_idletasks()
            altura = max(1, quadro.master.winfo_height())
            cartoes = [
                item
                for item in getattr(self, "_meios_cartoes", {}).values()
                if item.winfo_exists()
            ]
            inicio = min((item.winfo_y() for item in cartoes), default=0)
            deslocamento = max(0, quadro.winfo_y() - inicio)
            canvas.yview_moveto(max(0.0, min(1.0, deslocamento / altura)))
        except tk.TclError:
            pass

    def _meios_ao_redimensionar(self, event) -> None:
        if event.widget.winfo_toplevel() is not event.widget:
            return
        try:
            self._meios_reflow(int(event.width))
        except tk.TclError:
            pass

    def _meios_reflow(self, largura: int) -> None:
        """Quebra os textos da janela dos canais pela largura real da janela.

        A janela aceita encolher ate o piso da tela; sem isto o texto de apoio e
        os rotulos longos iam parar fora da margem direita.
        """
        largura = max(400, int(largura))
        span = max(240, largura - 80)
        rotulo = max(150, min(300, (largura - 190) // 2))
        for alvo in getattr(self, "_meios_wraps", ()):
            try:
                alvo.configure(wraplength=span)
            except tk.TclError:
                pass
        for alvo in getattr(self, "_meio_rotulos", ()):
            try:
                alvo.configure(wraplength=rotulo)
            except tk.TclError:
                pass

    def _close_meios_window(self) -> None:
        window, self._meios_window = self._meios_window, None
        self._meio_campos = {}
        self._email_provedor_var = None
        self._email_avancado_frame = None
        self._email_avancado_botao = None
        self._dica_do_email_var = None
        if window is not None:
            try:
                window.destroy()
            except tk.TclError:
                pass

    def _montar_ajustes_dos_canais(self, window: tk.Toplevel) -> None:
        config = self.messaging_config
        if config is None:
            return
        outer, _casca = self._corpo_rolavel(window)
        outer.columnconfigure(0, weight=1)
        self._meio_campos = {}
        self._meios_wraps: list[ttk.Label] = []
        self._meio_rotulos: list[ttk.Label] = []
        self._meios_cartoes: dict[str, ttk.LabelFrame] = {}
        linha = 0
        for nome, definicao in _campos_dos_canais().items():
            guardados = config.settings_for(nome)
            quadro = ttk.LabelFrame(outer, text=_rotulo_meio(nome), padding=8)
            quadro.grid(row=linha, column=0, sticky=tk.EW, pady=(0, 10))
            quadro.columnconfigure(1, weight=1)
            self._meios_cartoes[nome] = quadro
            if nome == CANAL_EMAIL:
                campos = self._montar_caixa_de_email(quadro, definicao, guardados)
            else:
                campos = {}
                for indice, (chave, rotulo, tipo, padrao) in enumerate(definicao):
                    campos[chave] = self._campo_de_ajuste(
                        quadro, indice, chave, rotulo, tipo, padrao, guardados
                    )
            self._meio_campos[nome] = campos
            linha += 1
        rodape = ttk.Frame(outer)
        rodape.grid(row=linha, column=0, sticky=tk.EW)
        self._meios_wraps.append(
            ttk.Label(
                rodape,
                text=t("canais.rodape"),
                style="Hint.TLabel",
                justify=tk.LEFT,
            )
        )
        self._meios_wraps[-1].pack(anchor=tk.W)
        self._dica_do_email_var = tk.StringVar(value="")
        self._meios_wraps.append(
            ttk.Label(
                rodape,
                textvariable=self._dica_do_email_var,
                style="Hint.TLabel",
                justify=tk.LEFT,
            )
        )
        self._meios_wraps[-1].pack(anchor=tk.W, pady=(6, 0))
        botoes = ttk.Frame(rodape)
        botoes.pack(fill=tk.X, pady=(8, 0))
        ttk.Button(botoes, text=t("canais.salvar"), command=self._salvar_meios).pack(side=tk.RIGHT)
        ttk.Button(botoes, text=t("canais.fechar"), command=self._close_meios_window).pack(
            side=tk.RIGHT, padx=(0, 8)
        )
        window.bind("<Configure>", self._meios_ao_redimensionar, add="+")
        self._meios_reflow(560)

    def _montar_caixa_de_email(self, quadro: ttk.Frame, definicao, guardados: dict) -> dict:
        """A caixa de e-mail em tres perguntas; o servidor se descobre sozinho.

        O lojista liga a caixa e digita e-mail e senha de aplicativo. O Gaspar
        procura os servidores (provedores conhecidos, autoconfig do dominio, DNS)
        e conta o resultado em uma linha. Porta, servidor e seletor de provedor
        continuam existindo, recolhidos em opcoes avancadas: servem para
        diagnostico e para o provedor que nao se descobre sozinho.
        """
        guardados = dict(guardados or {})
        servidor_guardado = bool(str(guardados.get("smtp_host") or "").strip())
        if not servidor_guardado:
            guardados.update(PROVEDOR_DA_CASA)
        por_chave = {chave: (rotulo, tipo, padrao) for chave, rotulo, tipo, padrao in definicao}
        campos: dict[str, object] = {}
        linha = 0
        for chave in ("enabled", "user", "password"):
            rotulo, tipo, padrao = por_chave[chave]
            campos[chave] = self._campo_de_ajuste(quadro, linha, chave, rotulo, tipo, padrao, guardados)
            linha += 1
        self._email_descoberta_var = tk.StringVar(value="")
        descoberta = ttk.Label(
            quadro,
            textvariable=self._email_descoberta_var,
            style="Hint.TLabel",
            wraplength=540,
            justify=tk.LEFT,
        )
        descoberta.grid(row=linha, column=0, columnspan=2, sticky=tk.W, pady=(4, 0))
        if hasattr(self, "_meio_rotulos"):
            self._meio_rotulos.append(descoberta)
        linha += 1
        como_funciona = ttk.Label(
            quadro,
            text=t("email.como.funciona"),
            style="Hint.TLabel",
            wraplength=540,
            justify=tk.LEFT,
        )
        como_funciona.grid(row=linha, column=0, columnspan=2, sticky=tk.W, pady=(6, 0))
        if hasattr(self, "_meio_rotulos"):
            self._meio_rotulos.append(como_funciona)
        linha += 1
        for filho in quadro.grid_slaves(row=1, column=1):
            if isinstance(filho, ttk.Entry):
                filho.bind("<FocusOut>", lambda _evento: self._detectar_servidor_email())
                filho.bind("<Return>", lambda _evento: self._detectar_servidor_email())
        self._email_avancado_botao = ttk.Button(
            quadro, text=t("canais.avancado_mostrar"), command=self._alternar_avancados_do_email
        )
        self._email_avancado_botao.grid(row=linha, column=0, columnspan=2, sticky=tk.W, pady=(8, 0))
        self._email_avancado_frame = ttk.LabelFrame(
            quadro, text=t("canais.avancado_titulo"), padding=6
        )
        self._email_avancado_frame.grid(row=linha + 1, column=0, columnspan=2, sticky=tk.EW, pady=(6, 0))
        self._email_avancado_frame.grid_remove()
        self._email_avancado_frame.columnconfigure(1, weight=1)
        avanco = 0
        etiqueta_provedor = ttk.Label(self._email_avancado_frame, text=t("canais.provedor_label"))
        etiqueta_provedor.grid(row=avanco, column=0, sticky=tk.W)
        if hasattr(self, "_meio_rotulos"):
            self._meio_rotulos.append(etiqueta_provedor)
        self._email_provedor_var = tk.StringVar(value=_provedor_guardado(guardados))
        provedor = ttk.Combobox(
            self._email_avancado_frame,
            textvariable=self._email_provedor_var,
            values=[*PROVEDORES_DE_EMAIL, PROVEDOR_DE_FORA],
            state="readonly",
            width=30,
        )
        provedor.grid(row=avanco, column=1, sticky=tk.EW, padx=(8, 0))
        provedor.bind("<<ComboboxSelected>>", lambda _evento: self._aplicar_provedor_de_email())
        avanco += 1
        for chave in ("smtp_host", "smtp_port", "imap_host", "imap_port"):
            rotulo, tipo, padrao = por_chave[chave]
            campos[chave] = self._campo_de_ajuste(
                self._email_avancado_frame, avanco, chave, rotulo, tipo, padrao, guardados
            )
            avanco += 1
        for chave in ("smtp_security", "queue_address", "bridge_key"):
            rotulo, tipo, padrao = por_chave[chave]
            campos[chave] = self._campo_de_ajuste(
                self._email_avancado_frame, avanco, chave, rotulo, tipo, padrao, guardados
            )
            avanco += 1
        if not servidor_guardado and str(guardados.get("user") or "").strip():
            self._detectar_servidor_email()
        return campos

    def _set_email_descoberta(self, texto: str) -> None:
        var = getattr(self, "_email_descoberta_var", None)
        if var is not None:
            try:
                var.set(texto)
            except tk.TclError:
                pass

    def _detectar_servidor_email(self) -> None:
        """O e-mail digitado manda procurar os servidores: preset na hora, rede em fila.

        Dominio conhecido nao toca a rede. O resto procura em linha separada, com
        timeout curto: a janela nunca espera o provedor responder.
        """
        campos = self._meio_campos.get(CANAL_EMAIL) or {}
        var = campos.get("user")
        if var is None:
            return
        endereco = str(var.get()).strip().lower()
        if not endereco:
            return
        dominio = email_auto.dominio_do_email(endereco)
        if not dominio:
            self._set_email_descoberta(t("email.invalido"))
            return
        nome = email_auto.provedor_por_dominio(dominio)
        if nome:
            self._aplicar_descoberta(endereco, {"origem": "preset", "provedor": nome, "campos": dict(email_auto.PRESETS[nome])})
            return
        self._set_email_descoberta(t("email.busca"))
        threading.Thread(target=self._descobrir_email_em_fila, args=(endereco,), daemon=True).start()

    def _descobrir_email_em_fila(self, endereco: str) -> None:
        try:
            resultado = email_auto.descobrir(endereco)
        except Exception as exc:  # a descoberta nunca derruba o painel
            self.ui(
                self._set_email_descoberta,
                t("email.nao_encontrado") + f" ({str(exc)[:60]})",
            )
            return
        self.ui(self._aplicar_descoberta, endereco, resultado)

    def _aplicar_descoberta(self, endereco: str, resultado: dict) -> None:
        """Preenche os servidores encontrados e conta o resultado em linguagem de loja."""
        campos = self._meio_campos.get(CANAL_EMAIL) or {}
        var = campos.get("user")
        if var is not None and str(var.get()).strip().lower() != endereco:
            return
        if str(resultado.get("origem") or "") == "nenhuma":
            self._set_email_descoberta(t("email.nao_encontrado"))
            return
        corpo = resultado.get("campos") or {}
        for chave in ("smtp_host", "smtp_port", "imap_host", "imap_port"):
            alvo = campos.get(chave)
            if alvo is not None and corpo.get(chave):
                alvo.set(str(corpo[chave]))
        cifra = campos.get("smtp_security")
        if cifra is not None and corpo.get("smtp_security"):
            cifra.set(ROTULO_DA_CIFRA.get(corpo["smtp_security"], CIFRAS_OFERECIDAS[0]))
        provedor = str(resultado.get("provedor") or "")
        escolha = getattr(self, "_email_provedor_var", None)
        if escolha is not None and provedor in PROVEDORES_DE_EMAIL:
            escolha.set(provedor)
        self._set_email_descoberta(t("email.encontrado", provedor=provedor))

    def _alternar_avancados_do_email(self) -> None:
        """Mostra ou recolhe o bloco tecnico sem perder o que ja estava digitado."""
        frame = getattr(self, "_email_avancado_frame", None)
        botao = getattr(self, "_email_avancado_botao", None)
        if frame is None or botao is None:
            return
        if frame.winfo_manager():
            frame.grid_remove()
            botao.configure(text=t("canais.avancado_mostrar"))
        else:
            frame.grid()
            botao.configure(text=t("canais.avancado_ocultar"))

    def _aplicar_provedor_de_email(self) -> None:
        """A escolha do provedor preenche os quatro campos de servidor; nada e salvo aqui."""
        valores = PROVEDORES_DE_EMAIL.get(str(self._email_provedor_var.get()).strip())
        if not valores:
            return
        campos = self._meio_campos.get(CANAL_EMAIL, {})
        for chave, valor in valores.items():
            variavel = campos.get(chave)
            if variavel is None:
                continue
            if chave == "smtp_security":
                variavel.set(ROTULO_DA_CIFRA.get(valor, CIFRAS_OFERECIDAS[0]))
            else:
                variavel.set(valor)
        self._set_email_descoberta(t("email.encontrado", provedor=str(self._email_provedor_var.get())))

    def _proximo_passo_da_caixa(self, bloco: dict | None) -> str:
        """A caixa ligada e incompleta: diz o proximo passo, sem bloquear o salvamento."""
        if not bloco or not bloco.get("enabled"):
            return ""
        faltas: list[str] = []
        if not str(bloco.get("user") or "").strip():
            faltas.append(t("email.falta.user"))
        if not str(bloco.get("password_sealed") or "").strip():
            faltas.append(t("email.falta.password"))
        if not str(bloco.get("smtp_host") or "").strip():
            faltas.append(t("email.falta.smtp"))
        if not str(bloco.get("imap_host") or "").strip():
            faltas.append(t("email.falta.imap"))
        if not str(bloco.get("bridge_key_sealed") or "").strip():
            faltas.append(t("email.falta.bridge"))
        if not faltas:
            return ""
        return t("email.falta.prefixo") + "; ".join(faltas) + t("email.falta.sufixo")

    @staticmethod
    def _tem_selo_de_segredo(chave: str, guardados: dict) -> bool:
        """O campo ja tem selo? A tela mostra que a senha velha continua valendo."""
        return bool(guardados.get(f"{chave}_sealed"))

    def _campo_de_ajuste(
        self, quadro: ttk.Frame, indice: int, chave: str, rotulo: str, tipo: str, padrao: object, guardados: dict
    ):
        """Uma linha da janela. Os tres tipos de senha nascem vazios, sempre."""
        if tipo == "caixa":
            variavel = tk.BooleanVar(value=bool(guardados.get(chave, padrao)))
            ttk.Checkbutton(quadro, text=rotulo, variable=variavel).grid(
                row=indice, column=0, columnspan=2, sticky=tk.W
            )
            return variavel
        aviso = rotulo
        if tipo == "senha" and self._tem_selo_de_segredo(chave, guardados):
            aviso = t("canais.campo.ja_guardada", rotulo=rotulo)
        etiqueta = ttk.Label(quadro, text=aviso)
        etiqueta.grid(row=indice, column=0, sticky=tk.W, pady=(5, 0))
        if hasattr(self, "_meio_rotulos"):
            self._meio_rotulos.append(etiqueta)
        if tipo == "senha":
            variavel = tk.StringVar(value="")
            ttk.Entry(quadro, textvariable=variavel, show="*", width=30).grid(
                row=indice, column=1, sticky=tk.EW, padx=(8, 0), pady=(5, 0)
            )
        elif tipo == "cifra":
            valor = str(guardados.get(chave) or "ssl")
            variavel = tk.StringVar(value=ROTULO_DA_CIFRA.get(valor, CIFRAS_OFERECIDAS[0]))
            ttk.Combobox(
                quadro, textvariable=variavel, values=list(CIFRAS_OFERECIDAS), state="readonly", width=30
            ).grid(row=indice, column=1, sticky=tk.EW, padx=(8, 0), pady=(5, 0))
        else:
            variavel = tk.StringVar(value=str(guardados.get(chave, "")))
            ttk.Entry(quadro, textvariable=variavel).grid(
                row=indice, column=1, sticky=tk.EW, padx=(8, 0), pady=(5, 0)
            )
        return variavel

    def _algum_segredo_digitado(self) -> bool:
        for nome, campos in self._meio_campos.items():
            for chave, _rotulo, tipo, _padrao in _campos_dos_canais().get(nome, ()):
                variavel = campos.get(chave)
                if tipo == "senha" and variavel is not None and str(variavel.get()).strip():
                    return True
        return False

    def _colher_canal(self, nome: str, vault) -> dict:
        """O que a tela diz, posto por cima do que ja estava no arquivo.

        A janela responde por uma linha de cada ajuste. O que ela nao mostra (porta,
        mailbox, limites, onde guardar o estado) continua onde sempre esteve, e o
        segredo que ninguem redigitou mantem o selo antigo: campo em branco na tela
        quer dizer "nao mexi aqui", nunca "apaga".
        """
        config = self.messaging_config
        guardados = config.settings_for(nome) if config is not None else {}
        campos = self._meio_campos.get(nome, {})
        bloco: dict = dict(guardados)
        for chave, _rotulo, tipo, _padrao in _campos_dos_canais().get(nome, ()):
            variavel = campos.get(chave)
            if variavel is None:
                continue
            if tipo == "senha":
                selo = f"{chave}_sealed"
                digitado = str(variavel.get()).strip()
                if digitado and vault is not None:
                    bloco[selo] = vault.seal(digitado)
                elif not str(bloco.get(selo) or "").strip():
                    # selo vazio no arquivo: a fabrica tentaria abri-lo e recusaria o canal
                    bloco.pop(selo, None)
            elif tipo == "caixa":
                bloco[chave] = bool(variavel.get())
            elif tipo == "cifra":
                bloco[chave] = CIFRA_DOS_ROTULOS.get(str(variavel.get()).strip(), "ssl")
            else:
                bloco[chave] = str(variavel.get()).strip()
        if nome == CANAL_EMAIL and not str(bloco.get("imap_host") or "").strip():
            # caminho feliz: quem nao preenche a entrada fica com o mesmo nome do
            # servidor de saida trocando "smtp" por "imap" (Gmail, UOL e a maioria)
            saida = str(bloco.get("smtp_host") or "").strip()
            if saida.lower().startswith("smtp."):
                bloco["imap_host"] = "imap." + saida[5:]
        return bloco

    def _salvar_meios(self) -> None:
        config = self.messaging_config
        janela = self._meios_window
        if config is None:
            return
        vault = self._cofre_da_barra() if self._algum_segredo_digitado() else None
        if vault is None and self._algum_segredo_digitado():
            messagebox.showerror(
                t("canais.titulo_erro"),
                t("canais.sem_cofre"),
                parent=janela or self.root,
            )
            return
        novos = {nome: self._colher_canal(nome, vault) for nome in self._meio_campos}
        antes: dict[str, dict] = {}
        alterados: list[str] = []
        for nome, bloco in novos.items():
            guardado = config.settings_for(nome)
            if bloco == guardado:
                continue
            antes[nome] = guardado
            config.set_settings(nome, bloco)
            alterados.append(nome)
        if not self._salvar_configuracao_da_barra():
            # o que o disco recusou nao pode ficar na memoria: no proximo arranque a
            # barra montaria um canal que o arquivo nega, e a tela releria um ajuste salvo
            for nome, guardado in antes.items():
                config.set_settings(nome, guardado)
            return
        if alterados:
            nomes = ", ".join(_rotulo_meio(nome) for nome in sorted(alterados))
            self.log_event(f"Ajustes dos canais salvos: {nomes}.")
        else:
            self.log_event("Nada mudou nos ajustes dos canais.")
        dica = self._proximo_passo_da_caixa(novos.get(CANAL_EMAIL))
        variavel = getattr(self, "_dica_do_email_var", None)
        if dica and variavel is not None:
            # o que foi digitado ja esta no disco; a janela fica para mostrar o resto
            self.log_event("A caixa de e-mail salvou, mas ainda falta completar: a janela mostra o proximo passo.")
            variavel.set(dica)
            self._reiniciar_a_barra()
            self._refresh_sms_ui()
            return
        self._close_meios_window()
        self._reiniciar_a_barra()
        self._refresh_sms_ui()

    # ------------------------------------------------------------------- acesso de programa

    def _com_credenciais(self, acao):
        """Executa 'acao' contra o cofre de credenciais, com a barra ligada ou desligada.

        Ligada, responde o cofre vivo dela. Desligada, a mesma fila abre por alguns
        instantes so para escrever a credencial e fecha: nenhuma porta de rede se abre
        para isso, e o arquivo usado e o mesmo que a barra passa a usar quando liga.
        """
        service = self.messaging_service
        if service is not None:
            return acao(service.credentials)
        vault = self._cofre_da_barra()
        if vault is None:
            return None
        store = None
        try:
            store = MessageStore(data_dir() / MESSAGING_DB_FILENAME, vault)
            return acao(CredentialVault(store, vault))
        except OSError as exc:
            self.log_system(f"A fila da barra nao abriu: {exc}")
            return None
        finally:
            if store is not None:
                store.close()

    def _rotulo_origem(self, origem: str, info: object = None) -> str:
        """A tela nao conhece produtos: cada codigo vira um acesso numerado na lista.

        O numero sai da lista que a propria janela esta mostrando. Desenhar uma
        linha nunca abre o cofre: quem ja tem as linhas na mao (janela de acesso)
        passa o ``info`` junto, e o resto usa so o que o arquivo da barra cita.
        """
        lista = self._origens_de_acesso(info)
        try:
            indice = lista.index(str(origem))
        except ValueError:
            indice = len(lista)
        return t("acesso.apelido", n=indice + 1)

    def _origens_de_acesso(self, info: object = None) -> list[str]:
        """Os produtos da janela: os da barra mais quem ja tem acesso criado no banco.

        A porta aceita qualquer codigo no formato do contrato, entao a tela nao pode
        listar uma constante: quem tem linha no painel ou linha na fila aparece aqui.
        """
        citadas = set(_origens_da_barra(self.messaging_config, self._msg_sondas.keys()))
        for origem, dados in (info or {}).items():
            corpo = dados or {}
            if float(corpo.get("emitida_em") or 0.0) or float(corpo.get("girada_em") or 0.0):
                citadas.add(str(origem))
        return sorted(citadas)

    def _abrir_janela_de_acesso(self) -> None:
        """Janela onde o lojista cria o par de chaves que o programa vai usar."""
        if not MESSAGING_AVAILABLE or self.messaging_config is None:
            messagebox.showinfo(
                t("acesso.titulo"), t("acesso.sem_barra"), parent=self.root
            )
            return
        if self._acesso_window is not None and self._acesso_window.winfo_exists():
            self._acesso_window.deiconify()
            self._acesso_window.lift()
            self._acesso_window.focus_force()
            return
        window = tk.Toplevel(self.root)
        self._titulo_janela(window, "acesso.janela")
        self._acesso_largura = _dimensao_de_tela(window, 580, 620)[0]
        window.transient(self.root)
        window.protocol("WM_DELETE_WINDOW", self._fechar_janela_de_acesso)
        window.bind("<Configure>", self._acesso_ao_redimensionar, add="+")
        self._acesso_window = window
        self._montar_quadro_de_acesso(window)

    def _acesso_ao_redimensionar(self, event) -> None:
        if event.widget.winfo_toplevel() is not event.widget:
            return
        try:
            self._acesso_reflow(int(event.width))
        except tk.TclError:
            pass

    def _acesso_reflow(self, largura: int) -> None:
        """Quebra o texto da janela de acesso pela largura real.

        Na largura minima da tela os textos fixos de 540 px passavam da borda
        e sumiam pela direita; o vao acompanha a janela.
        """
        largura = max(200, int(largura))
        span = max(180, largura - 70)
        for alvo in getattr(self, "_acesso_wraps", ()):
            try:
                alvo.configure(wraplength=span)
            except tk.TclError:
                pass

    def _fechar_janela_de_acesso(self) -> None:
        """Fecha a janela e esquece as chaves: elas existem so enquanto ela esta aberta."""
        window, self._acesso_window = self._acesso_window, None
        self._acesso_corpo = None
        self._acesso_codigo_var = None
        self._acesso_estado = None
        self._acesso_pares = {}
        self._acesso_linhas = {}
        if window is not None:
            try:
                window.destroy()
            except tk.TclError:
                pass

    def _remontar_quadro_de_acesso(self) -> None:
        window = self._acesso_window
        if window is None or not window.winfo_exists():
            return
        self._montar_quadro_de_acesso(window)

    def _montar_quadro_de_acesso(self, window: tk.Toplevel) -> None:
        corpo, casca = self._corpo_rolavel(window)
        corpo.columnconfigure(0, weight=1)
        antigo, self._acesso_corpo = self._acesso_corpo, casca
        if antigo is not None:
            try:
                antigo.destroy()
            except tk.TclError:
                pass
        self._acesso_linhas = {}
        self._acesso_wraps = []
        explicacao = self._vincular(
            ttk.Label(corpo, text="", style="Hint.TLabel", wraplength=540, justify=tk.LEFT),
            "acesso.explicacao",
        )
        explicacao.grid(row=0, column=0, sticky=tk.W)
        self._acesso_wraps.append(explicacao)
        info = self._com_credenciais(lambda cofre: cofre.describe())
        linhas = info or {}
        linha = 1
        for origem in self._origens_de_acesso(linhas):
            self._linha_de_acesso(corpo, linha, origem, linhas)
            linha += 1
        self._quadro_de_cadastro(corpo, linha)
        linha += 1
        rodape = ttk.Frame(corpo)
        rodape.grid(row=linha, column=0, sticky=tk.EW, pady=(12, 0))
        rodape.columnconfigure(0, weight=1)
        self._acesso_estado = tk.StringVar(value="")
        estado = ttk.Label(
            rodape, textvariable=self._acesso_estado, style="Hint.TLabel", wraplength=540, justify=tk.LEFT
        )
        estado.grid(row=0, column=0, sticky=tk.W)
        self._acesso_wraps.append(estado)
        self._vincular(
            ttk.Button(rodape, text="", command=self._fechar_janela_de_acesso),
            "acesso.fechar",
        ).grid(row=1, column=0, sticky=tk.W, pady=(8, 0))
        try:
            largura = window.winfo_width()
            if largura <= 1:
                largura = getattr(self, "_acesso_largura", 580)
            self._acesso_reflow(largura)
        except tk.TclError:
            pass
        self._preencher_estado_dos_acessos(info)

    def _linha_de_acesso(self, corpo: ttk.Frame, linha: int, origem: str, info: dict) -> None:
        """Uma caixa da janela: a chave do programa, criar e revogar."""
        quadro = ttk.LabelFrame(corpo, text=self._rotulo_origem(origem, info), padding=8)
        quadro.grid(row=linha, column=0, sticky=tk.EW, pady=(10, 0))
        quadro.columnconfigure(1, weight=1)
        campos: dict[str, object] = {}
        par = self._acesso_pares.get(origem) or {}
        chaves = ("token",)
        for indice, chave in enumerate(chaves):
            rotulo = self._vincular(
                ttk.Label(quadro, text=""),
                "acesso.chave_id",
            )
            rotulo.grid(row=indice, column=0, sticky=tk.W)
            self._acesso_wraps.append(rotulo)
            texto = tk.StringVar(value=str(par.get(chave) or ""))
            entrada = ttk.Entry(quadro, textvariable=texto, show="*", state="readonly", width=14)
            entrada.grid(row=indice, column=1, sticky=tk.EW, padx=(8, 4), pady=2)
            mostrar = tk.BooleanVar(value=False)
            self._vincular(
                ttk.Checkbutton(
                    quadro,
                    text="",
                    variable=mostrar,
                    command=lambda entrada=entrada, mostrar=mostrar: self._mostrar_chave(entrada, mostrar),
                ),
                "acesso.mostrar",
            ).grid(row=indice, column=2, padx=(0, 6))
            self._vincular(
                ttk.Button(
                    quadro, text="", command=lambda o=origem, k=chave: self._copiar_acesso(o, k)
                ),
                "acesso.copiar",
            ).grid(row=indice, column=3, pady=2)
            campos[chave] = {"texto": texto, "entrada": entrada, "mostrar": mostrar}
        confirmar = tk.BooleanVar(value=False)
        caixa_de_confirmacao = self._vincular(
            ttk.Checkbutton(
                quadro,
                text="",
                variable=confirmar,
                command=lambda o=origem: self._liberar_botoes_de_acesso(o),
            ),
            "acesso.confirmar",
        )
        caixa_de_confirmacao.grid(row=len(chaves), column=0, columnspan=4, sticky=tk.W, pady=(6, 0))
        criar = self._vincular(
            ttk.Button(quadro, text="", command=lambda o=origem: self._emitir_acesso(o)),
            "acesso.criar",
        )
        criar.grid(row=len(chaves) + 1, column=0, sticky=tk.W, pady=(6, 0))
        criar.configure(state=tk.DISABLED)
        dados = info.get(origem) or {}
        revogar = self._vincular(
            ttk.Button(quadro, text="", command=lambda o=origem: self._revogar_acesso(o)),
            "acesso.revogar",
        )
        revogar.grid(row=len(chaves) + 1, column=1, columnspan=3, sticky=tk.W, padx=(8, 0), pady=(6, 0))
        if not float(dados.get("emitida_em") or 0.0) and not float(dados.get("girada_em") or 0.0):
            revogar.configure(state=tk.DISABLED)
        campos["confirmar"] = confirmar
        campos["criar"] = criar
        campos["revogar"] = revogar
        self._acesso_linhas[origem] = campos

    def _quadro_de_cadastro(self, corpo: ttk.Frame, linha: int) -> None:
        """Cadastro de um programa que ainda nao esta na lista do painel."""
        quadro = self._vincular(ttk.LabelFrame(corpo, text="", padding=8), "acesso.cadastro")
        quadro.grid(row=linha, column=0, sticky=tk.EW, pady=(10, 0))
        quadro.columnconfigure(1, weight=1)
        self._vincular(ttk.Label(quadro, text=""), "acesso.codigo").grid(
            row=0, column=0, sticky=tk.W
        )
        self._acesso_codigo_var = tk.StringVar()
        ttk.Entry(quadro, textvariable=self._acesso_codigo_var, width=16).grid(
            row=0, column=1, sticky=tk.W, padx=(8, 6)
        )
        self._vincular(
            ttk.Button(quadro, text="", command=self._acrescentar_programa_de_acesso),
            "acesso.acrescentar",
        ).grid(row=0, column=2)
        dica = self._vincular(
            ttk.Label(quadro, text="", style="Hint.TLabel", wraplength=520, justify=tk.LEFT),
            "acesso.cadastro_dica",
        )
        dica.grid(row=1, column=0, columnspan=3, sticky=tk.W, pady=(6, 0))
        self._acesso_wraps.append(dica)

    def _acrescentar_programa_de_acesso(self) -> None:
        """Poe um codigo novo na lista da janela e na linha do painel, sem escolher canal.

        A linha do painel e o que falta para o programa conseguir enviar: sem canal
        escolhido ele so aparece na barra depois de criado, e o arquivo e gravado com
        o canal vazio. O disco recusando, nada fica na memoria.
        """
        variavel = self._acesso_codigo_var
        config = self.messaging_config
        if variavel is None or config is None:
            return
        bruto = str(variavel.get()).strip()
        try:
            origem = validar_cliente(bruto)
        except ValueError:
            messagebox.showwarning(
                t("acesso.titulo"),
                t("acesso.codigo_invalido"),
                parent=self._acesso_window or self.root,
            )
            return
        if origem in self._origens_de_acesso():
            variavel.set("")
            self._set_estado_acesso(
                t("acesso.ja_na_lista", nome=self._rotulo_origem(origem))
            )
            return
        config.transports.setdefault(origem, "")
        if not self._salvar_configuracao_da_barra():
            config.transports.pop(origem, None)
            self._set_estado_acesso(
                t("acesso.nao_gravou", nome=self._rotulo_origem(origem))
            )
            return
        variavel.set("")
        self.log_event(f"{self._rotulo_origem(origem)} acrescentado a lista de programas da barra.")
        self._refresh_messaging_ui()
        self._remontar_quadro_de_acesso()

    def _mostrar_chave(self, entrada, mostrar: tk.BooleanVar) -> None:
        try:
            entrada.configure(show="" if mostrar.get() else "*")
        except tk.TclError:
            pass

    def _set_estado_acesso(self, texto: str) -> None:
        variavel = self._acesso_estado
        if variavel is not None:
            try:
                variavel.set(texto)
            except tk.TclError:
                pass

    def _liberar_botoes_de_acesso(self, origem: str) -> None:
        """O botao de criar so libera depois de o lojista dizer que vai copiar na hora."""
        campos = self._acesso_linhas.get(origem)
        if not campos:
            return
        try:
            liberado = bool(campos["confirmar"].get())
            campos["criar"].configure(state=tk.NORMAL if liberado else tk.DISABLED)
        except tk.TclError:
            pass

    def _preencher_estado_dos_acessos(self, info: object = None) -> None:
        if info is None:
            info = self._com_credenciais(lambda cofre: cofre.describe())
        if info is None:
            self._set_estado_acesso(t("acesso.sem_barra"))
            return
        partes = []
        for origem in self._origens_de_acesso(info):
            dados = (info or {}).get(origem) or {}
            quando = float(dados.get("girada_em") or 0.0) or float(dados.get("emitida_em") or 0.0)
            if quando:
                hora = datetime.fromtimestamp(quando).strftime("%d/%m/%Y %H:%M")
                partes.append(
                    t("acesso.estado_criado", nome=self._rotulo_origem(origem, info), hora=hora)
                )
            else:
                partes.append(
                    t("acesso.estado_sem_acesso", nome=self._rotulo_origem(origem, info))
                )
        self._set_estado_acesso("\n".join(partes))

    def _emitir_acesso(self, origem: str) -> None:
        """Pede a credencial de verdade a barra e mostra o token na janela, uma unica vez."""
        campos = self._acesso_linhas.get(origem)
        if campos is not None and not campos["confirmar"].get():
            messagebox.showinfo(
                t("acesso.titulo"),
                t("acesso.precisa_confirmar"),
                parent=self._acesso_window or self.root,
            )
            return
        if self._com_credenciais(lambda cofre: cofre.exists(origem)):
            # Girar tira do ar o programa que ainda usa o token antigo: e decisao do
            # lojista, nao efeito colateral de um botao.
            if not messagebox.askyesno(
                t("acesso.titulo"),
                t("acesso.girar", nome=self._rotulo_origem(origem)),
                parent=self._acesso_window or self.root,
            ):
                self._set_estado_acesso(
                    t("acesso.manter", nome=self._rotulo_origem(origem))
                )
                return
        resultado = self._com_credenciais(lambda cofre: (cofre.issue(origem), cofre.describe()))
        if resultado is None or campos is None:
            self._set_estado_acesso(t("acesso.fila_nao_abriu"))
            return
        credencial, info = resultado
        self._acesso_pares[origem] = {"token": credencial.token}
        slot = campos["token"]
        slot["mostrar"].set(False)
        slot["entrada"].configure(show="*")
        slot["texto"].set(credencial.token)
        campos["confirmar"].set(False)
        try:
            campos["criar"].configure(state=tk.DISABLED)
            campos["revogar"].configure(state=tk.NORMAL)
        except tk.TclError:
            pass
        dados = (info or {}).get(origem) or {}
        quando = float(dados.get("girada_em") or 0.0) or float(dados.get("emitida_em") or 0.0)
        hora = datetime.fromtimestamp(quando).strftime("%d/%m/%Y %H:%M") if quando else t("acesso.agora")
        self._set_estado_acesso(
            t("acesso.criado_agora", nome=self._rotulo_origem(origem, info), hora=hora)
        )
        self.log_event(f"{self._rotulo_origem(origem, info)} criado agora. As chaves aparecem so nesta janela.")

    def _revogar_acesso(self, origem: str) -> None:
        """Apaga a credencial do programa: o acesso dele para na hora, o canal fica como esta."""
        if not messagebox.askyesno(
            t("acesso.titulo"),
            t("acesso.revogar_pergunta", nome=self._rotulo_origem(origem)),
            parent=self._acesso_window or self.root,
        ):
            return
        resultado = self._com_credenciais(lambda cofre: cofre.revoke(origem))
        if resultado is None:
            self._set_estado_acesso(t("acesso.revogar_fila"))
            return
        self._acesso_pares.pop(origem, None)
        self._remontar_quadro_de_acesso()
        self.log_event(
            f"{self._rotulo_origem(origem)} ficou sem acesso. "
            "O programa precisa de um acesso novo para voltar a enviar."
            if resultado
            else f"{self._rotulo_origem(origem)} ja nao tinha acesso criado."
        )

    def _copiar_acesso(self, origem: str, chave: str) -> None:
        """Leva o token para a area de transferencia; o texto nao e gravado em arquivo."""
        texto = (self._acesso_pares.get(origem) or {}).get(chave, "")
        if not texto:
            self._set_estado_acesso(t("acesso.nada_copiar"))
            return
        try:
            self.root.clipboard_clear()
            self.root.clipboard_append(texto)
        except tk.TclError:
            self._set_estado_acesso(t("acesso.clipboard"))
            return
        self._set_estado_acesso(t("acesso.copiada", tipo=t("acesso.tipo_id")))

    def _alternar_avancado_do_celular(self) -> None:
        """Mostra ou recolhe os ajustes tecnicos sem perder o que ja estava digitado."""
        frame = getattr(self, "sms_avancado_frame", None)
        botao = getattr(self, "sms_avancado_botao", None)
        if frame is None or botao is None:
            return
        if frame.winfo_manager():
            frame.grid_remove()
            botao.configure(text=t("sms.avancado_mostrar"))
        else:
            frame.grid()
            botao.configure(text=t("sms.avancado_ocultar"))

    def _salvar_celular_avancado(self) -> None:
        """Grava os ajustes tecnicos do celular; o segredo nunca volta para a tela."""
        config = self.messaging_config
        if config is None:
            return
        guardados = dict(config.settings_for(CANAL_CELULAR))
        bloco = dict(guardados)
        digitado = ""
        for chave, _rotulo, tipo, _padrao in _campos_dos_canais().get(CANAL_CELULAR, ()):
            variavel = self._sms_campos.get(chave)
            if variavel is None:
                continue
            if tipo == "senha":
                digitado = str(variavel.get()).strip()
            elif tipo == "caixa":
                bloco[chave] = bool(variavel.get())
            else:
                bloco[chave] = str(variavel.get()).strip()
        porta = str(bloco.get("porta") or "").strip()
        if porta and not porta.isdigit():
            messagebox.showwarning(
                t("sms.avancado_titulo"),
                t("sms.porta_invalida"),
                parent=self._sms_window or self.root,
            )
            return
        if digitado:
            vault = self._cofre_da_barra()
            if vault is None:
                self.log_system("O cofre da barra nao abriu: o segredo do celular nao foi gravado.")
                return
            bloco["segredo_sealed"] = vault.seal(digitado)
        config.set_settings(CANAL_CELULAR, bloco)
        if not self._salvar_configuracao_da_barra():
            config.set_settings(CANAL_CELULAR, guardados)
            return
        for chave, _rotulo, tipo, _padrao in _campos_dos_canais().get(CANAL_CELULAR, ()):
            if tipo == "senha":
                variavel = self._sms_campos.get(chave)
                if variavel is not None:
                    variavel.set("")
        self.log_event("Ajustes tecnicos do celular salvos.")
        self._reiniciar_a_barra()
        self._refresh_sms_ui()

    def _on_sms_enabled(self) -> None:
        if self.sms_config is None:
            return
        enabled = bool(self.sms_enabled_var.get())
        self.sms_config.enabled = enabled
        try:
            self.sms_config.save()
        except OSError as exc:
            self.sms_config.enabled = not enabled
            self.sms_enabled_var.set(self.sms_config.enabled)
            self.log_system(f"Nao foi possivel salvar o pareamento: {exc}")
            return
        if enabled:
            self.log_event("Pareamento do celular ligado.")
            self._start_sms_services()
        else:
            self._stop_sms_services()
            self.log_event("Pareamento do celular desligado.")
        self._refresh_sms_ui()
        self._atualizar_status_rapido()

    def _on_sms_log(self, message: str) -> None:
        self.log_event(f"SMS: {message}")

    def _on_sms_diagnostic(self, body: dict) -> None:
        self.ui(self._after_sms_diagnostic, bool(body.get("sms_ok")), bool(body.get("battery_ok")))

    def _after_sms_diagnostic(self, sms_ok: bool, battery_ok: bool) -> None:
        self._close_qr_window()
        message = "SMS ok" if sms_ok else "SMS negado"
        battery = "bateria ok" if battery_ok else "bateria otimizada"
        self.log_event(f"Celular pareado: {message}; {battery}.")
        self._refresh_sms_ui()

    def _on_find_phone(self) -> None:
        if self.sms_config is None:
            messagebox.showinfo(t("dlg.celular"), t("dlg.sem_ponte"), parent=self.root)
            return
        self.sms_status_var.set(t("sms.procurando"))
        threading.Thread(target=self._find_phone_worker, daemon=True).start()

    def _find_phone_worker(self) -> None:
        try:
            achados = discover_phone()
        except Exception as exc:
            self.ui(self._after_find_phone, {"found": False, "error": str(exc)})
            return
        melhor = achados[0] if achados else None
        self.ui(
            self._after_find_phone,
            {
                "found": bool(melhor),
                "host": melhor[0] if melhor else "",
                "port": melhor[1] if melhor else 0,
            },
        )

    def _after_find_phone(self, result: dict) -> None:
        if result.get("found"):
            host = str(result.get("host") or "")
            try:
                porta = int(result.get("port") or 0)
            except (TypeError, ValueError):
                porta = 0
            self.sms_status_var.set(t("sms.encontrado", host=host))
            config = self.messaging_config
            if config is not None:
                bloco = dict(config.settings_for(CANAL_CELULAR))
                bloco["host"] = host
                if porta:
                    bloco["porta"] = str(porta)
                config.set_settings(CANAL_CELULAR, bloco)
                self._salvar_configuracao_da_barra()
            if self.sms_config is not None:
                self.sms_config.phone_host = host
                if porta:
                    self.sms_config.phone_port = porta
                try:
                    self.sms_config.save()
                except OSError:
                    pass
            self.log_event(f"Celular encontrado na rede em {host}.")
            self._reiniciar_a_barra()
        else:
            self.sms_status_var.set(t("sms.nao_encontrado"))
        self._refresh_sms_ui()

    def _on_show_qr(self) -> None:
        if self.sms_config is None or self.sms_server is None:
            messagebox.showinfo(t("dlg.pareamento"), t("dlg.ligue_para_parear"), parent=self.root)
            return
        if self._sms_qr_window is not None and self._sms_qr_window.winfo_exists():
            self._sms_qr_window.deiconify()
            self._sms_qr_window.lift()
            self._sms_qr_window.focus_force()
            self._refresh_qr_window()
            return
        window = tk.Toplevel(self.root)
        self._titulo_janela(window, "qr.titulo")
        window.transient(self.root)
        window.resizable(False, False)
        window.protocol("WM_DELETE_WINDOW", self._close_qr_window)
        body = ttk.Frame(window, padding=12)
        body.pack(fill=tk.BOTH, expand=True)
        ttk.Label(
            body,
            textvariable=self.sms_qr_instrucoes_var,
            justify=tk.LEFT,
        ).pack(anchor=tk.W)
        self._sms_qr_image_label = ttk.Label(body, text=t("qr.gerando"))
        self._sms_qr_image_label.pack(pady=10)
        self._vincular(ttk.Label(body, text="", style="Hint.TLabel"), "qr.validade").pack(anchor=tk.W)
        row = ttk.Frame(body)
        row.pack(fill=tk.X, pady=(8, 0))
        self._vincular(ttk.Button(row, text="", command=self._refresh_qr_window), "qr.gerar_novo").pack(side=tk.LEFT)
        self._vincular(ttk.Button(row, text="", command=self._close_qr_window), "qr.fechar").pack(side=tk.RIGHT)
        self._sms_qr_window = window
        self._refresh_qr_window()
        self._posicionar_janela_filha(window, 120, 80)

    def _posicionar_janela_filha(self, window: tk.Toplevel, deslocamento_x: int, deslocamento_y: int) -> None:
        """Encosta a janela na mae sem deixar metade dela fora da area de trabalho."""
        try:
            window.update_idletasks()
            largura = max(1, window.winfo_reqwidth())
            altura = max(1, window.winfo_reqheight())
            tela_l = int(window.winfo_screenwidth())
            tela_a = int(window.winfo_screenheight())
            x = min(max(0, self.root.winfo_rootx() + deslocamento_x), max(0, tela_l - largura))
            y = min(max(0, self.root.winfo_rooty() + deslocamento_y), max(0, tela_a - altura))
        except tk.TclError:
            return
        window.geometry(f"+{x}+{y}")

    def _refresh_qr_window(self) -> None:
        if self.sms_config is None:
            return
        window = self._sms_qr_window
        if window is None or not window.winfo_exists():
            return
        try:
            payload = self.sms_config.setup_payload(lan_ip())
            self.sms_config.save()
            image = make_qr(payload, box_size=5)
            photo = ImageTk.PhotoImage(image, master=window)
            self._sms_qr_photo = photo
            if self._sms_qr_image_label is not None:
                self._sms_qr_image_label.configure(image=photo, text="")
            self.log_event("QR de pareamento exibido.")
        except Exception as exc:
            if self._sms_qr_image_label is not None:
                self._sms_qr_image_label.configure(
                    image="", text=t("qr.erro", erro=exc)
                )

    def _close_qr_window(self) -> None:
        window, self._sms_qr_window = self._sms_qr_window, None
        self._sms_qr_image_label = None
        self._sms_qr_photo = None
        if window is not None:
            try:
                window.destroy()
            except tk.TclError:
                pass

    def _refresh_sms_ui(self) -> None:
        try:
            alive = self._sms_window is not None and bool(self._sms_window.winfo_exists())
        except tk.TclError:
            alive = False
        if not alive or self.sms_config is None:
            return
        config = self.messaging_config
        bloco = config.settings_for(CANAL_CELULAR) if config is not None else {}
        pareado = bool(
            self.sms_config.has_phone_key() or str(bloco.get("chave_celular") or "").strip()
        )
        if not self.sms_config.enabled:
            status = t("sms.status_desligada")
        elif pareado:
            host = str(bloco.get("host") or self.sms_config.phone_host or "")
            status = t("sms.status_pareado", host=host or t("sms.rede_local"))
        else:
            status = t("sms.status_sem_pareamento")
        self.sms_status_var.set(status)
        service = self.messaging_service
        counts = service.store.counts() if service is not None else {}
        details = [
            t("sms.det_fila", n=counts.get("fila", 0)),
            t("sms.det_enviados", n=counts.get("enviado", 0)),
            t("sms.det_incertos", n=counts.get("incerto", 0)),
            t("sms.det_falhas", n=counts.get("falhou", 0)),
        ]
        if self.sms_config.last_diagnostic_at:
            when = datetime.fromtimestamp(self.sms_config.last_diagnostic_at).strftime("%d/%m %H:%M")
            sms = t("sms.sms_ok") if self.sms_config.last_diagnostic_sms_ok else t("sms.sms_negado")
            battery = t("sms.bateria_ok") if self.sms_config.last_diagnostic_battery_ok else t("sms.bateria_otimizada")
            details.insert(0, t("sms.det_pareado", quando=when, sms=sms, bateria=battery))
        if self.sms_config.has_phone_key():
            details.append(
                t("sms.e2e", fingerprint=self.sms_config.phone_key_fingerprint()[:8])
            )
        elif not pareado:
            details.append(t("sms.sem_chave_celular"))
        self.sms_detail_var.set(" - ".join(details))
        recent = service.store.recent(8) if service is not None else []
        signature = tuple((item.id, item.status, item.updated_at) for item in recent)
        if signature != self._sms_signature:
            self._sms_signature = signature
            lines = []
            for item in recent:
                when = datetime.fromtimestamp(item.updated_at or item.created_at).strftime("%d/%m %H:%M")
                marca = "!" if item.status == "falhou" else " "
                destino = item.recipient_tag[:8] if item.recipient_tag else "--------"
                lines.append(f"{when} {item.cliente:<10}{item.status:<9}{marca} #{destino:<8}")
            self._set_sms_text(lines)

    def _set_sms_text(self, lines: list[str]) -> None:
        try:
            self.sms_text.configure(state=tk.NORMAL)
            self.sms_text.delete("1.0", tk.END)
            self.sms_text.insert(
                tk.END, "\n".join(lines) if lines else t("sms.nenhum_envio")
            )
            self.sms_text.configure(state=tk.DISABLED)
        except tk.TclError:
            pass

    def _sms_tick(self) -> None:
        if self.closing:
            return
        try:
            self._refresh_sms_ui()
            self._refresh_messaging_ui()
        except Exception:
            pass
        self._sms_poll_job = self.root.after(2500, self._sms_tick)

    def _set_window_icon(self) -> None:
        try:
            icon = tk.PhotoImage(file=str(asset_path("gaspar.png")))
            self.root.iconphoto(True, icon)
            self.root._icon_ref = icon
        except Exception:
            pass
        if sys.platform == "win32":
            try:
                self.root.iconbitmap(str(asset_path("gaspar.ico")))
            except Exception:
                pass

    def _wire_events(self) -> None:
        self.root.protocol("WM_DELETE_WINDOW", self.hide_window)
        self.root.bind("<Configure>", self._on_root_configure, add="+")
        self.interval_spin.bind("<FocusOut>", lambda _event: self._commit_interval())
        self.interval_spin.bind("<Return>", lambda _event: self._commit_interval(focus=True))
        self.key_combo.bind("<<ComboboxSelected>>", self._on_key_change)

    def _persist(self) -> None:
        try:
            save_settings(self.settings)
        except OSError as exc:
            self.log_system(f"Nao foi possivel salvar as preferencias: {exc}")

    def _commit_interval(self, focus: bool = False) -> bool:
        raw = self.interval_var.get().strip()
        try:
            value = int(raw)
        except ValueError:
            messagebox.showwarning(
                t("intervalo.titulo"),
                t("intervalo.texto", minimo=MIN_INTERVAL, maximo=MAX_INTERVAL),
                parent=self.root,
            )
            self.interval_var.set(str(self.settings.interval))
            return False

        clamped = max(MIN_INTERVAL, min(MAX_INTERVAL, value))
        if clamped != value:
            self.interval_var.set(str(clamped))
        self.settings.interval = clamped
        self._persist()
        if focus:
            self.root.focus_set()
        return True

    def _on_key_change(self, _event=None) -> None:
        label = self.key_var.get()
        self.settings.press_key = LABEL_TO_KEY.get(label, "shift")
        self._persist()
        self.log_event(f"Tecla de atividade alterada para {label}.")

    def _on_mouse_toggle(self) -> None:
        self.settings.simulate_mouse = bool(self.var_mouse.get())
        self._persist()
        self.log_event("Movimento do mouse " + ("ativado." if self.settings.simulate_mouse else "desativado."))

    def _on_sound_toggle(self) -> None:
        self.settings.sound = bool(self.var_sound.get())
        self._persist()
        self.log_event("Som " + ("ativado." if self.settings.sound else "desativado."))

    def _on_overlay_toggle(self) -> None:
        self.set_overlay(bool(self.var_overlay.get()))

    def _on_keep_toggle(self) -> None:
        self.settings.keep_teams = bool(self.var_keep.get())
        self._persist()
        self.log_event("Toque de atividade do Teams/Slack " + ("ativado." if self.settings.keep_teams else "desativado."))

    def _on_system_toggle(self) -> None:
        self.settings.system_telemetry = bool(self.var_system.get())
        self._persist()
        self.log_system("Registro de CPU e memoria " + ("ativado." if self.settings.system_telemetry else "desativado."))

    def _on_auto_toggle(self) -> None:
        self.settings.auto_start = bool(self.var_auto.get())
        self._persist()

    def _on_idle_toggle(self) -> None:
        self.settings.only_when_idle = bool(self.var_idle.get())
        self._persist()
        self.log_event(
            "Simulacao restrita aos periodos de ausencia "
            + ("ativada." if self.settings.only_when_idle else "desativada.")
        )

    def _on_fullscreen_toggle(self) -> None:
        self.settings.pause_fullscreen = bool(self.var_fullscreen.get())
        if self.overlay is not None:
            self.overlay.set_pause_fullscreen(self.settings.pause_fullscreen)
        self._persist()
        self.log_event(
            "Pausa em tela cheia "
            + ("ativada." if self.settings.pause_fullscreen else "desativada.")
        )

    def _on_opacity_change(self, value: str) -> None:
        try:
            percent = int(round(float(value)))
        except ValueError:
            return
        percent = max(50, min(100, percent))
        self.settings.opacity = percent
        self.opacity_label.configure(text=f"{percent}%")
        if self.overlay is not None:
            self.overlay.set_opacity(percent / 100)
        if self._opacity_job is not None:
            try:
                self.root.after_cancel(self._opacity_job)
            except tk.TclError:
                pass
        self._opacity_job = self.root.after(400, self._persist_opacity)

    def _persist_opacity(self) -> None:
        self._opacity_job = None
        self._persist()

    def _on_startup_toggle(self) -> None:
        wanted = bool(self.var_startup.get())
        error = autostart.enable() if wanted else autostart.disable()
        if error:
            self.var_startup.set(not wanted)
            messagebox.showerror(t("startup.titulo"), error, parent=self.root)
            return
        self.log_event("Inicializacao com o sistema " + ("ativada." if wanted else "desativada."))

    def set_overlay(self, enabled: bool) -> None:
        if enabled == self.settings.overlay:
            return
        self.settings.overlay = enabled
        self.var_overlay.set(enabled)
        self._apply_overlay_state()
        self._persist()
        self._refresh_overlay_button()
        self.log_event("Gaspar flutuante " + ("ativado." if enabled else "desativado."))

    def toggle_overlay(self) -> None:
        self.set_overlay(not self.settings.overlay)

    def _refresh_overlay_button(self) -> None:
        if self.settings.overlay:
            self.overlay_button.configure(text=t("overlay.tirar"))
        else:
            self.overlay_button.configure(text=t("overlay.trazer"))

    @property
    def overlay_visible(self) -> bool:
        return self.overlay is not None and self.overlay.is_visible

    def _apply_overlay_state(self) -> None:
        if self.settings.overlay:
            if self.overlay is None:
                try:
                    self.overlay = GasparOverlay(
                        self.root,
                        log=self.log_system,
                        opacity=self.settings.opacity / 100,
                        pause_fullscreen=self.settings.pause_fullscreen,
                    )
                except Exception as exc:
                    self.settings.overlay = False
                    self.var_overlay.set(False)
                    self._refresh_overlay_button()
                    self.log_system(f"Nao foi possivel criar o Gaspar flutuante: {exc}")
                    return
            self.overlay.set_panel_visible(self._panel_visible)
            self.overlay.show()
        elif self.overlay is not None:
            self.overlay.hide()

    def toggle_simulation(self) -> None:
        if self.engine.is_running:
            self.engine.stop()
        else:
            if not self._commit_interval():
                return
            active_actions = (
                self.settings.simulate_mouse
                or self.settings.press_key != "none"
                or self.settings.keep_teams
            )
            if not active_actions:
                messagebox.showwarning(
                    t("sim.titulo"), t("sim.texto"), parent=self.root
                )
                return
            self.engine.start()
        self._set_status()

    def _set_status(self) -> None:
        running = self.engine.is_running
        self.sim_var.set(t("status.ativa") if running else t("status.parada"))
        self.sim_label.configure(style="StatusOn.TLabel" if running else "StatusOff.TLabel")
        self.action_button.configure(text=t("actions.desativar") if running else t("actions.ativar"))
        remaining = self.engine.seconds_remaining()
        self.next_var.set(f"{remaining}s" if remaining is not None else "-")
        self.cycles_var.set(str(self.engine.cycles))

    def _tick(self) -> None:
        if self.closing:
            return
        visible = self.root.state() == "normal" and bool(self.root.winfo_viewable())
        if visible != self._panel_visible:
            self._panel_visible = visible
            if self.overlay is not None:
                self.overlay.set_panel_visible(visible)
        self._set_status()
        self.root.after(500, self._tick)

    def _init_updates(self) -> None:
        if self.closing:
            return
        resultado = updates.ler_resultado_instalacao()
        if resultado is not None:
            pendente = str(updates.carregar_estado().get("pending_version") or "")
            updates.salvar_estado(pending_version="")
            if resultado.get("code") == 0:
                self.log_event(
                    f"Atualizacao para {pendente} concluida." if pendente else "Atualizacao concluida."
                )
            else:
                self.log_system(
                    f"A instalacao{f' de {pendente}' if pendente else ''} nao concluiu "
                    f"(codigo {resultado.get('code')}). O canal sera consultado de novo."
                )
        chave = updates.chave_publica()
        if chave is None:
            self.log_system("Canal de atualizacao desativado: chave publica ausente em assets/.")
            return
        self._update_vigia = updates.Vigia(self, chave)
        self._update_vigia.iniciar()

    def mostrar_atualizacao(self, info: updates.Disponivel) -> None:
        if self.closing:
            return
        pulada = str(updates.carregar_estado().get("skipped_version") or "")
        if pulada and pulada == info.versao and not info.mandatory:
            return
        self.update_info = info
        adiada = str(updates.carregar_estado().get("deferred_version") or "")
        if adiada == info.versao and not info.mandatory:
            if self.tray_icon is not None:
                try:
                    self.tray_icon.update_menu()
                except Exception:
                    pass
            return
        if info.mandatory:
            self.update_text_var.set(
                f"Versao {info.versao} necessaria para continuar recebendo correcoes. "
                "Voce escolhe quando instalar; a simulacao segue funcionando."
            )
        else:
            self.update_text_var.set(
                f"Versao {info.versao} disponivel. Voce escolhe quando instalar; "
                "a simulacao segue funcionando."
            )
        self.update_status_var.set("")
        if sys.platform != "win32":
            self.update_now_button.configure(text="Abrir download")
        self.update_skip_button.configure(state=tk.DISABLED if info.mandatory else tk.NORMAL)
        self.update_notes_button.configure(state=tk.NORMAL if info.notes_url else tk.DISABLED)
        self._pack_update_banner()
        self.log_event(
            f"Atualizacao {info.versao} disponivel "
            f"({'obrigatoria' if info.mandatory else 'opcional'})."
        )
        self._notificar_atualizacao(info)

    def _pack_update_banner(self) -> None:
        try:
            if self.update_frame.winfo_manager() != "pack":
                self.update_frame.pack(fill=tk.X, pady=(0, 8), before=self.update_anchor)
        except tk.TclError:
            pass

    def _notificar_atualizacao(self, info: updates.Disponivel) -> None:
        if str(updates.carregar_estado().get("notified_version") or "") == info.versao:
            return
        if self.tray_icon is not None:
            try:
                self.tray_icon.notify(f"Versao {info.versao} pronta para instalar.", "Gaspar")
            except Exception:
                pass
            try:
                self.tray_icon.update_menu()
            except Exception:
                pass
            updates.salvar_estado(notified_version=info.versao)

    def show_update(self) -> None:
        if self.update_info is None:
            return
        self.show_panel()
        self._pack_update_banner()

    def _on_update_notes(self) -> None:
        info = self.update_info
        if info is None:
            return
        if updates.abrir_pagina(info.notes_url):
            self.log_event(f"Pagina de novidades da versao {info.versao} aberta.")

    def _on_update_later(self) -> None:
        info = self.update_info
        if info is not None:
            updates.salvar_estado(deferred_version=info.versao)
        try:
            self.update_frame.pack_forget()
        except tk.TclError:
            pass

    def _on_update_skip(self) -> None:
        info = self.update_info
        if info is None or info.mandatory:
            return
        updates.salvar_estado(skipped_version=info.versao, deferred_version="")
        self.update_info = None
        try:
            self.update_frame.pack_forget()
        except tk.TclError:
            pass
        if self.tray_icon is not None:
            try:
                self.tray_icon.update_menu()
            except Exception:
                pass
        self.log_event(f"Atualizacao {info.versao} pulada.")

    def _on_update_now(self) -> None:
        info = self.update_info
        if info is None:
            return
        if sys.platform != "win32":
            if updates.abrir_pagina(info.notes_url or info.url):
                self.log_event(f"Pagina de download da versao {info.versao} aberta.")
            else:
                self.update_status_var.set(f"Baixe a versao {info.versao} em: {info.url}")
            return
        if self._update_worker is not None and self._update_worker.is_alive():
            return
        self._update_busy(True)
        self.update_status_var.set("Baixando e conferindo a atualizacao...")
        self._update_worker = threading.Thread(
            target=self._baixar_atualizacao,
            args=(info,),
            name="gaspar-update-download",
            daemon=True,
        )
        self._update_worker.start()

    def _baixar_atualizacao(self, info: updates.Disponivel) -> None:
        try:
            instalador = updates.baixar_instalador(info.url, info.sha256, data_dir() / "updates")
        except updates.FalhaAtualizacao as exc:
            self.ui(self._update_falhou, info.versao, str(exc))
            return
        except Exception as exc:
            self.ui(self._update_falhou, info.versao, f"erro inesperado ({exc.__class__.__name__})")
            return
        self.ui(self._aplicar_atualizacao, instalador, info)

    def _aplicar_atualizacao(self, instalador: Path, info: updates.Disponivel) -> None:
        if self.closing:
            return
        if self.update_info is None or self.update_info.versao != info.versao:
            self._update_busy(False)
            return
        updates.salvar_estado(pending_version=info.versao, deferred_version="")
        self.update_status_var.set("Instalando... o Gaspar vai reabrir sozinho.")
        app_exe = Path(sys.executable) if getattr(sys, "frozen", False) else None
        try:
            updates.aplicar_windows(instalador, app_exe, info.versao)
        except Exception as exc:
            self._update_falhou(info.versao, f"nao foi possivel iniciar o instalador ({exc.__class__.__name__})")
            return
        self.log_event(f"Instalacao da versao {info.versao} iniciada; o Gaspar vai reabrir.")
        self.quit()

    def _update_falhou(self, versao: str, motivo: str) -> None:
        if self.closing:
            return
        self._update_busy(False)
        updates.salvar_estado(deferred_version="")
        self.update_status_var.set(f"Nao foi possivel atualizar agora: {motivo}. Tente novamente.")
        self.log_system(f"Atualizacao {versao}: {motivo}.")

    def _update_busy(self, ocupado: bool) -> None:
        estado = tk.DISABLED if ocupado else tk.NORMAL
        self.update_now_button.configure(state=estado)
        self.update_later_button.configure(state=estado)
        if self.update_info is not None and self.update_info.mandatory:
            self.update_skip_button.configure(state=tk.DISABLED)
        else:
            self.update_skip_button.configure(state=estado)

    def _maybe_auto_start(self) -> None:
        if self.closing or self.engine.is_running or not self.settings.auto_start:
            return
        self.engine.start()
        self._set_status()

    def _init_tray(self) -> None:
        if self.closing:
            return
        self.tray_icon, error = create_tray(self)
        if error:
            self.log_system(f"Bandeja do sistema indisponivel: {error}.")
        if self.start_minimized:
            if self.tray_icon is not None:
                self.root.withdraw()
            else:
                self.show_panel()

    def ui(self, callback, *args) -> None:
        if self.closing:
            return
        try:
            self.root.after(0, lambda: None if self.closing else callback(*args))
        except tk.TclError:
            pass

    def log_event(self, message: str) -> None:
        line = self.log.write("EVENTO", message)
        self._remember(self._events_backlog, line)
        if self.events_text is not None:
            self.ui(self._append, self.events_text, line)

    def log_system(self, message: str) -> None:
        line = self.log.write("SISTEMA", message)
        self._remember(self._system_backlog, line)
        if self.system_text is not None:
            self.ui(self._append, self.system_text, line)

    @staticmethod
    def _remember(backlog: list[str], line: str) -> None:
        backlog.append(line)
        if len(backlog) > 500:
            del backlog[:100]

    @staticmethod
    def _append(widget: tk.Text, line: str) -> None:
        try:
            widget.configure(state=tk.NORMAL)
            widget.insert(tk.END, line + "\n")
            line_count = int(widget.index("end-1c").split(".")[0])
            if line_count > 2000:
                widget.delete("1.0", "500.0")
            widget.see(tk.END)
            widget.configure(state=tk.DISABLED)
        except tk.TclError:
            pass

    def _bell(self) -> None:
        if self.closing:
            return
        try:
            self.root.after(0, self.root.bell)
        except tk.TclError:
            pass

    def hide_window(self) -> None:
        if self.tray_icon is not None:
            self.root.withdraw()
            self.log_event("Painel oculto na bandeja do sistema.")
        else:
            self.root.iconify()
            self.log_event("Painel minimizado.")
        self._panel_visible = False
        if self.overlay is not None:
            self.overlay.set_panel_visible(False)

    def _recolher_janela(self) -> None:
        """Minimiza para a barra de tarefas, jeito que existe nas duas plataformas."""
        try:
            self.root.iconify()
        except tk.TclError:
            return
        self._panel_visible = False
        if self.overlay is not None:
            self.overlay.set_panel_visible(False)
        self.log_event("Painel recolhido.")

    def _esta_maximizada(self) -> bool:
        """Pergunta ao gerenciador de janelas; cada sistema responde de um jeito."""
        try:
            if str(self.root.state()) == "zoomed":
                return True
        except tk.TclError:
            pass
        try:
            return bool(int(self.root.attributes("-zoomed")))
        except (tk.TclError, TypeError, ValueError):
            return False

    def _maximizar_janela(self) -> None:
        self._geometria_antes = self.root.geometry()
        try:
            self.root.state("zoomed")
        except tk.TclError:
            try:
                self.root.attributes("-zoomed", True)
            except tk.TclError:
                largura = max(320, self.root.winfo_screenwidth())
                altura = max(240, self.root.winfo_screenheight())
                self.root.geometry(f"{largura}x{altura}+0+0")
        self._atualizar_botao_maximizar()

    def _restaurar_janela(self) -> None:
        try:
            self.root.state("normal")
        except tk.TclError:
            pass
        try:
            self.root.attributes("-zoomed", False)
        except tk.TclError:
            pass
        geometria = getattr(self, "_geometria_antes", "")
        if geometria:
            try:
                self.root.geometry(geometria)
            except tk.TclError:
                pass
        self._atualizar_botao_maximizar()

    def _alternar_maximizacao(self) -> None:
        if self._esta_maximizada():
            self._restaurar_janela()
        else:
            self._maximizar_janela()

    def _atualizar_botao_maximizar(self) -> None:
        botao = getattr(self, "max_button", None)
        if botao is None:
            return
        try:
            botao.configure(
                text=t("windowbar.restaurar") if self._esta_maximizada() else t("windowbar.maximizar")
            )
        except tk.TclError:
            pass

    def _on_root_configure(self, event) -> None:
        if event.widget is self.root:
            self._atualizar_botao_maximizar()

    def show_panel(self) -> None:
        try:
            self.root.deiconify()
            self.root.state("normal")
            self.root.lift()
            self.root.focus_force()
        except tk.TclError:
            pass
        self._panel_visible = True
        if self.overlay is not None:
            self.overlay.set_panel_visible(True)

    def open_logs(self) -> None:
        if self._logs_window is not None and self._logs_window.winfo_exists():
            self._logs_window.deiconify()
            self._logs_window.lift()
            self._logs_window.focus_force()
            return
        window = tk.Toplevel(self.root)
        self._titulo_janela(window, "logs.janela")
        _dimensao_de_tela(window, 640, 420, piso=(520, 320))
        window.transient(self.root)
        window.protocol("WM_DELETE_WINDOW", self._close_logs_window)
        self._logs_window = window

        outer = ttk.Frame(window, padding=10)
        outer.pack(fill=tk.BOTH, expand=True)
        notebook = ttk.Notebook(outer)
        notebook.pack(fill=tk.BOTH, expand=True)
        self._logs_notebook = notebook
        self.events_text = self._make_log_tab(notebook, t("logs.eventos"))
        self.system_text = self._make_log_tab(notebook, t("logs.sistema"))
        for line in self._events_backlog:
            self._append(self.events_text, line)
        for line in self._system_backlog:
            self._append(self.system_text, line)

        actions = ttk.Frame(outer)
        actions.pack(fill=tk.X, pady=(8, 0))
        self._vincular(
            ttk.Button(actions, text="", command=self._open_data_folder), "logs.abrir_pasta"
        ).pack(side=tk.LEFT)
        self._vincular(
            ttk.Button(actions, text="", command=self._close_logs_window), "logs.fechar"
        ).pack(side=tk.RIGHT)

    def _close_logs_window(self) -> None:
        window, self._logs_window = self._logs_window, None
        self._logs_notebook = None
        self.events_text = None
        self.system_text = None
        if window is not None:
            try:
                window.destroy()
            except tk.TclError:
                pass

    def _open_data_folder(self) -> None:
        target = data_dir()
        try:
            if sys.platform == "win32":
                os.startfile(target)
            elif sys.platform == "darwin":
                subprocess.Popen(["open", str(target)])
            else:
                subprocess.Popen(["xdg-open", str(target)])
        except Exception as exc:
            messagebox.showerror(t("logs.titulo"), t("logs.erro", erro=exc), parent=self.root)

    def open_blackbox(self) -> None:
        try:
            if getattr(sys, "frozen", False):
                name = "gaspar_blackbox.exe" if sys.platform == "win32" else "gaspar_blackbox"
                base = Path(sys.executable).parent
                candidates = (
                    base / name,
                    base / "gaspar_blackbox" / name,
                    base / "blackbox" / name,
                    base.parent / "gaspar_blackbox" / name,
                )
                candidate = next((path for path in candidates if path.exists()), None)
                if candidate is None:
                    messagebox.showinfo(
                        t("blackbox.titulo"), t("blackbox.sem_exe"), parent=self.root
                    )
                    return
                subprocess.Popen([str(candidate)], cwd=str(candidate.parent))
            else:
                subprocess.Popen(
                    [sys.executable, "-m", "gaspar.blackbox"],
                    cwd=str(project_root()),
                )
        except Exception as exc:
            messagebox.showerror(t("blackbox.titulo"), t("blackbox.erro", erro=exc), parent=self.root)

    def quit(self) -> None:
        if self.closing:
            return
        self.closing = True
        if self._sms_poll_job is not None:
            try:
                self.root.after_cancel(self._sms_poll_job)
            except Exception:
                pass
            self._sms_poll_job = None
        self._close_qr_window()
        self._close_sms_window()
        self._close_logs_window()
        self._stop_sms_services()
        self._stop_messaging()
        if self._update_vigia is not None:
            self._update_vigia.parar()
        try:
            self.engine.stop()
        except Exception:
            pass
        if self.overlay is not None:
            try:
                self.overlay.destroy()
            except Exception:
                pass
        if self.tray_icon is not None:
            try:
                self.tray_icon.stop()
            except Exception:
                pass
        self._persist()
        try:
            self.root.destroy()
        except tk.TclError:
            pass


def enable_dpi_awareness() -> None:
    if sys.platform != "win32":
        return
    try:
        import ctypes

        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            import ctypes

            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    start_minimized = "--minimized" in args
    if "--version" in args:
        print(f"Gaspar {__version__}")
        return 0

    enable_dpi_awareness()
    root = tk.Tk()
    if start_minimized:
        root.withdraw()
    GasparApp(root, start_minimized=start_minimized)
    root.mainloop()
    return 0
