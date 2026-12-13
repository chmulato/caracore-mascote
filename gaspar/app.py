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
from . import autostart, updates
from .config import (
    KEY_CHOICES,
    MAX_INTERVAL,
    MIN_INTERVAL,
    Settings,
    load_settings,
    save_settings,
)
from .eventlog import EventLog
from .overlay import GasparOverlay
from .paths import asset_path, data_dir, log_path, project_root
from .presence import PresenceEngine
from .tray import create_tray

try:
    from .sms.audit import AuditLog
    from .sms.bridge import InvalidMessage, QueueFull, RateLimited, SmsBridge
    from .sms.config import load_config as load_sms_config
    from .sms.network import lan_ip
    from .sms.qr import make_qr
    from .sms.server import SmsHttpServer
    from .sms.store import SmsStore

    SMS_AVAILABLE = True
    SMS_IMPORT_ERROR = ""
except Exception as _sms_import_error:
    SMS_AVAILABLE = False
    SMS_IMPORT_ERROR = str(_sms_import_error)

try:
    from .messaging.config import load_config as load_messaging_config
    from .messaging.convivencia import motivo_celular_reservado, origens_com_celular
    from .messaging.credentials import CredentialVault
    from .messaging.model import ORIGENS_CONHECIDAS, origem_somente_leitura, validar_origem
    from .messaging.service import DB_FILENAME as MESSAGING_DB_FILENAME, MessagingService
    from .messaging.store import MessageStore
    from .messaging.transport import Health
    from .messaging.transports.android_lan import NOME_MOTORISTA as CANAL_CELULAR
    from .messaging.transports.factory import construir as construir_meio
    from .messaging.transports.factory import email_fallback_autorizado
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

#: os programas da familia que pedem mensagens ao mascote
ORIGEM_APELIDO = {
    "PDV": "CaraCore PDV",
    "HUB": "CaraCore Hub",
    "INK": "Ink Agenda",
    "CSO": "CaraCore CSO",
}

#: os canais mostrados na tela, na ordem em que o lojista os ve
def _canais_da_tela() -> list[str]:
    if not MESSAGING_AVAILABLE:
        return []
    return [""] + list(nomes_disponiveis())


def _rotulo_origem(origem: str) -> str:
    return ORIGEM_APELIDO.get(origem, origem)


def _origens_da_barra(config: object = None, extras: object = ()) -> list[str]:
    """As linhas que a tela mostra: os produtos conhecidos mais o que o arquivo cita.

    Um codigo novo escrito a mao no arquivo de ajustes ganha linha na barra sem
    esperar versao nova do mascote. Origem fora do formato do contrato nao vira
    linha torta: fica de fora e o arquivo continua valido para as outras.
    """
    citadas = set(ORIGENS_CONHECIDAS) | {str(x) for x in (extras or ())}
    escolhas = getattr(config, "transports", None)
    if isinstance(escolhas, dict):
        citadas |= {str(x) for x in escolhas}
    validas = set()
    for chave in citadas:
        try:
            validas.add(validar_origem(chave))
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


#: segredos por origem que a janela mostra: campo -> (mapa selado no arquivo, origem).
#: Em branco vale o segredo comum. E o que deixa o celular pareado por produto
#: (PDV de um lado, Hub do outro) utilizavel sem editar o arquivo a mao.
SEGREDOS_POR_ORIGEM_DA_TELA: dict[str, tuple[str, str]] = {
    "segredo_pdv": ("segredos_por_origem_sealed", "PDV"),
    "segredo_hub": ("segredos_por_origem_sealed", "HUB"),
    "bridge_key_pdv": ("bridge_keys_sealed", "PDV"),
    "bridge_key_hub": ("bridge_keys_sealed", "HUB"),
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
            ("ligada", "Este canal esta ligado", "caixa", False),
            ("host", "Endereco do celular na rede (vazio = procurar)", "texto", ""),
            ("descobrir", "Procurar o celular na rede da loja", "caixa", True),
            ("exigir_e2e", "So enviar mensagem que apenas o celular sabe abrir", "caixa", True),
            ("chave_celular", "Chave do celular (vem do pareamento)", "texto", ""),
            (
                "base_url",
                "Endereco onde o celular devolve o comprovante (vazio = o do pareamento)",
                "texto",
                "",
            ),
            ("segredo", "Segredo do pareamento", "senha", ""),
            ("segredo_pdv", "Segredo proprio do CaraCore PDV (vazio = o comum)", "senha", ""),
            ("segredo_hub", "Segredo proprio do CaraCore Hub (vazio = o comum)", "senha", ""),
        ),
        CANAL_EMAIL: (
            ("enabled", "Esta caixa de e-mail esta ligada", "caixa", False),
            (
                "fora_do_alcance",
                CanalDeEmail.ROTULO_DA_CHAVE_FORA_DO_ALCANCE,
                "caixa",
                False,
            ),
            ("user", "Conta da loja", "texto", ""),
            ("password", "Senha de app da conta", "senha", ""),
            ("smtp_host", "Servidor de saida", "texto", ""),
            ("smtp_port", "Porta de saida", "texto", ""),
            ("smtp_security", "Como a conversa com o servidor e protegida", "cifra", "ssl"),
            ("queue_address", "Caixa onde o pedido entra (vazio = a propria conta)", "texto", ""),
            ("imap_host", "Servidor de entrada (le a resposta do celular)", "texto", ""),
            ("pop3_host", "Servidor de entrada em POP3, se nao houver IMAP", "texto", ""),
            ("bridge_key", "Chave da ponte", "senha", ""),
            ("bridge_key_pdv", "Chave da ponte do CaraCore PDV (vazio = a comum)", "senha", ""),
            ("bridge_key_hub", "Chave da ponte do CaraCore Hub (vazio = a comum)", "senha", ""),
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
        self._panel_visible = not start_minimized
        self._geometria_antes = ""
        self.log = EventLog(log_path(), enabled=self.settings.logging)
        self.tray_icon = None
        self.overlay: GasparOverlay | None = None
        self._logo = None
        self._opacity_job = None
        self.sms_config = None
        self.sms_audit = None
        self.sms_store = None
        self.sms_bridge = None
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
            value=(
                "1. No celular, abra o Gasparzinho.\n"
                "2. Toque no botao de leitura de QR.\n"
                "3. Aponte para o codigo abaixo.\n"
                "O celular cria a propria chave e o conteudo passa a ir cifrado.\n"
                "Sem o Gasparzinho instalado e pareado, o envio nao funciona."
            ),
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
        self._logs_window = None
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
        ttk.Label(titles, text="Gaspar", style="Brand.TLabel").pack(anchor=tk.W)
        self.cabecalho_papel_var = tk.StringVar(value="Protetor de tela da Cara Core")
        ttk.Label(titles, textvariable=self.cabecalho_papel_var, style="Sub.TLabel").pack(anchor=tk.W)
        self.cabecalho_dependencia_var = tk.StringVar(
            value=(
                "Presenca ativa, protetor de tela e mensagens para o PDV e o Hub. "
                "O envio pelo celular precisa do Gasparzinho instalado e pareado."
            )
        )
        ttk.Label(
            titles,
            textvariable=self.cabecalho_dependencia_var,
            style="Hint.TLabel",
            wraplength=420,
            justify=tk.LEFT,
        ).pack(anchor=tk.W, pady=(4, 0))

        self._window_bar(container)

        notebook = ttk.Notebook(container)
        notebook.pack(fill=tk.BOTH, expand=True, pady=(8, 0))
        operacao = ttk.Frame(notebook, padding=(0, 8))
        ajustes = ttk.Frame(notebook, padding=(0, 8))
        notebook.add(operacao, text="Operacao")
        notebook.add(ajustes, text="Ajustes")
        self._notebook = notebook
        self._aba_operacao = operacao
        self._aba_ajustes = ajustes

        status = ttk.LabelFrame(operacao, text="Status", padding=10)
        status.pack(fill=tk.X, pady=(10, 8))
        for column in (1, 3):
            status.columnconfigure(column, weight=1)

        ttk.Label(status, text="Simulacao", style="Hint.TLabel").grid(row=0, column=0, sticky=tk.W)
        ttk.Label(status, text="Proxima acao", style="Hint.TLabel").grid(row=0, column=2, sticky=tk.W, padx=(20, 0))
        ttk.Label(status, text="Ciclos", style="Hint.TLabel").grid(row=0, column=4, sticky=tk.W, padx=(20, 0))

        self.sim_var = tk.StringVar(value="Parada")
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
        ttk.Label(
            screen,
            text="A simulacao e a ponte de SMS continuam funcionando sem o mascote na tela.",
            style="Hint.TLabel",
            wraplength=360,
            justify=tk.LEFT,
        ).pack(side=tk.LEFT, padx=(10, 0))
        self._refresh_overlay_button()

        cta = ttk.LabelFrame(operacao, text="Mensagens para o PDV e o Hub", padding=10)
        cta.pack(fill=tk.X, pady=(0, 8))
        self.cta_texto = tk.StringVar(
            value=(
                "O Gaspar e o protetor de tela da Cara Core Informatica e tambem envia "
                "mensagens para os aplicativos CaraCore PDV e CaraCore Hub. Para o envio pelo "
                "celular acontecer, o Gasparzinho precisa estar instalado e pareado no celular da "
                "loja. CaraCore CSO e Ink Agenda ainda nao participam nesta versao: nao enviam "
                "mensagens e nao recebem acesso por esta tela."
            )
        )
        ttk.Label(
            cta,
            textvariable=self.cta_texto,
            wraplength=520,
            justify=tk.LEFT,
        ).pack(anchor=tk.W)
        self.cta_button = ttk.Button(
            cta, text="Abrir celular e pareamento", command=self.open_sms_panel
        )
        self.cta_button.pack(anchor=tk.W, pady=(8, 0))

        settings_frame = ttk.LabelFrame(ajustes, text="Configuracao", padding=10)
        settings_frame.pack(fill=tk.X)
        settings_frame.columnconfigure(1, weight=1)
        settings_frame.columnconfigure(4, weight=1)

        ttk.Label(settings_frame, text="Intervalo").grid(row=0, column=0, sticky=tk.W)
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
        ttk.Label(settings_frame, text="segundos", style="Hint.TLabel").grid(row=0, column=2, sticky=tk.W)

        ttk.Label(settings_frame, text="Tecla").grid(row=0, column=3, sticky=tk.W, padx=(20, 0))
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
        ttk.Checkbutton(options, text="Movimentar o mouse", variable=self.var_mouse, command=self._on_mouse_toggle).grid(row=0, column=0, sticky=tk.W, padx=(0, 24))
        ttk.Checkbutton(options, text="Sinal sonoro", variable=self.var_sound, command=self._on_sound_toggle).grid(row=0, column=1, sticky=tk.W)
        ttk.Checkbutton(options, text="Gaspar flutuante", variable=self.var_overlay, command=self._on_overlay_toggle).grid(row=1, column=0, sticky=tk.W, padx=(0, 24), pady=(4, 0))
        ttk.Checkbutton(options, text="Manter Teams/Slack ativo", variable=self.var_keep, command=self._on_keep_toggle).grid(row=1, column=1, sticky=tk.W, pady=(4, 0))
        ttk.Checkbutton(options, text="Registrar uso de CPU e memoria (local)", variable=self.var_system, command=self._on_system_toggle).grid(row=2, column=0, sticky=tk.W, padx=(0, 24), pady=(4, 0))
        ttk.Checkbutton(options, text="Iniciar simulacao ao abrir", variable=self.var_auto, command=self._on_auto_toggle).grid(row=2, column=1, sticky=tk.W, pady=(4, 0))
        ttk.Checkbutton(options, text="Agir somente quando eu estiver ausente", variable=self.var_idle, command=self._on_idle_toggle).grid(row=3, column=0, sticky=tk.W, padx=(0, 24), pady=(4, 0))
        ttk.Checkbutton(options, text="Pausar em tela cheia", variable=self.var_fullscreen, command=self._on_fullscreen_toggle).grid(row=3, column=1, sticky=tk.W, pady=(4, 0))
        ttk.Checkbutton(options, text="Iniciar com o sistema", variable=self.var_startup, command=self._on_startup_toggle).grid(row=4, column=0, sticky=tk.W, pady=(4, 0))

        opacity_row = ttk.Frame(settings_frame)
        opacity_row.grid(row=2, column=0, columnspan=5, sticky=tk.W, pady=(12, 0))
        ttk.Label(opacity_row, text="Opacidade do Gaspar").pack(side=tk.LEFT)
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

        self.update_anchor = settings_frame
        self.update_frame = ttk.LabelFrame(ajustes, text="Atualizacao", padding=10)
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
            text="Atualizar agora",
            style="Accent.TButton",
            command=self._on_update_now,
        )
        self.update_now_button.pack(side=tk.LEFT)
        self.update_later_button = ttk.Button(
            update_buttons,
            text="Depois",
            command=self._on_update_later,
        )
        self.update_later_button.pack(side=tk.LEFT, padx=(8, 0))
        self.update_skip_button = ttk.Button(
            update_buttons,
            text="Pular esta versao",
            command=self._on_update_skip,
        )
        self.update_skip_button.pack(side=tk.LEFT, padx=(8, 0))
        self.update_notes_button = ttk.Button(
            update_buttons,
            text="Ver novidades",
            command=self._on_update_notes,
        )
        self.update_notes_button.pack(side=tk.LEFT, padx=(8, 0))

        actions = ttk.Frame(container)
        actions.pack(fill=tk.X, pady=8)
        self.action_button = ttk.Button(
            actions,
            text="Ativar",
            style="Accent.TButton",
            command=self.toggle_simulation,
        )
        self.action_button.pack(side=tk.LEFT)
        ttk.Button(actions, text="Celular / SMS", command=self.open_sms_panel).pack(side=tk.LEFT, padx=(8, 0))
        ttk.Button(actions, text="Abrir logs", command=self.open_logs).pack(side=tk.LEFT, padx=(8, 0))

        footer = ttk.Frame(container)
        footer.pack(fill=tk.X, pady=(8, 0))
        ttk.Label(
            footer,
            text=f"v{__version__} - {COMPANY}",
            style="Hint.TLabel",
        ).pack(side=tk.LEFT)

    def _window_bar(self, parent: ttk.Frame) -> None:
        """Controles de janela que existem no Windows e no Linux.

        O "X" da moldura continua ocultando para a bandeja (a barra de tarefas nao
        some por acidente); recolher, maximizar/restaurar e sair ficam aqui, sempre
        no mesmo lugar nas duas plataformas.
        """
        barra = ttk.Frame(parent)
        barra.pack(fill=tk.X, pady=(8, 0))
        botoes = ttk.Frame(barra)
        botoes.pack(side=tk.RIGHT)
        self.min_button = ttk.Button(botoes, text="Recolher", command=self._recolher_janela)
        self.min_button.pack(side=tk.LEFT)
        self.max_button = ttk.Button(botoes, text="Maximizar", command=self._alternar_maximizacao)
        self.max_button.pack(side=tk.LEFT, padx=(6, 0))
        self.hide_button = ttk.Button(botoes, text="Ocultar", command=self.hide_window)
        self.hide_button.pack(side=tk.LEFT, padx=(6, 0))
        self.quit_button = ttk.Button(botoes, text="Sair", command=self.quit)
        self.quit_button.pack(side=tk.LEFT, padx=(6, 0))
        ttk.Label(
            barra,
            text="O botao X oculta o Gaspar; use Sair para encerrar de vez.",
            style="Hint.TLabel",
            wraplength=360,
            justify=tk.LEFT,
        ).pack(side=tk.LEFT)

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
        window.title("Gaspar - Celular / SMS")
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
        larga = bool(largura and largura >= 840)
        self._sms_duas_colunas = larga
        texto_largo = max(320, (largura - 60) // 2) if larga else 520
        colunas = 2 if larga else 1
        linha_barra = 3 if larga else 4
        linha_recente = linha_barra + 1

        outer.columnconfigure(0, weight=1)
        if larga:
            outer.columnconfigure(1, weight=1)
        outer.rowconfigure(linha_recente, weight=1)

        header = ttk.Frame(outer)
        header.grid(row=0, column=0, columnspan=colunas, sticky=tk.EW)
        header.columnconfigure(0, weight=1)
        self.sms_status_var = tk.StringVar(value="Verificando a ponte de SMS...")
        self.sms_detail_var = tk.StringVar(value="")
        ttk.Label(header, textvariable=self.sms_status_var, style="Value.TLabel").grid(row=0, column=0, sticky=tk.W)
        self.sms_enabled_var = tk.BooleanVar(value=bool(self.sms_config and self.sms_config.enabled))
        ttk.Checkbutton(
            header,
            text="Ponte ativa",
            variable=self.sms_enabled_var,
            command=self._on_sms_enabled,
        ).grid(row=0, column=1, sticky=tk.E)
        ttk.Label(
            header,
            textvariable=self.sms_detail_var,
            style="Hint.TLabel",
            wraplength=texto_largo if larga else 520,
            justify=tk.LEFT,
        ).grid(row=1, column=0, columnspan=2, sticky=tk.W, pady=(4, 0))
        self.sms_cta_var = tk.StringVar(
            value=(
                "Gaspar e o protetor de tela da Cara Core. Para o PDV ou o Hub enviarem "
                "pelo celular, instale o Gasparzinho no celular da loja e pareie com este "
                "computador. CSO e Ink Agenda ainda nao participam nesta versao: nao enviam mensagens."
            )
        )
        ttk.Label(
            header,
            textvariable=self.sms_cta_var,
            wraplength=texto_largo if larga else 520,
            justify=tk.LEFT,
        ).grid(row=2, column=0, columnspan=2, sticky=tk.W, pady=(6, 0))

        actions = ttk.Frame(outer)
        actions.grid(row=1, column=0, columnspan=colunas, sticky=tk.W, pady=(8, 0))
        ttk.Button(actions, text="Procurar celular", command=self._on_find_phone).pack(side=tk.LEFT)
        self.sms_parear_button = ttk.Button(actions, text="Parear Gasparzinho", command=self._on_show_qr)
        self.sms_parear_button.pack(side=tk.LEFT, padx=(8, 0))

        test = ttk.LabelFrame(outer, text="Envio de teste", padding=8)
        self.sms_teste_frame = test
        test.grid(row=2, column=0, sticky=tk.EW, pady=(10, 0), padx=(0, 10) if larga else (0, 0))
        test.columnconfigure(1, weight=1)
        ttk.Label(test, text="Celular").grid(row=0, column=0, sticky=tk.W)
        self.sms_number_var = tk.StringVar(value="")
        ttk.Entry(test, textvariable=self.sms_number_var, width=18 if larga else 22).grid(
            row=0, column=1, sticky=tk.W, padx=(8, 8)
        )
        ttk.Button(test, text="Enviar teste", command=self._on_test_send).grid(row=0, column=2, sticky=tk.E)
        ttk.Label(test, text="Mensagem").grid(row=1, column=0, sticky=tk.W, pady=(6, 0))
        self.sms_message_var = tk.StringVar(value="Teste do Gaspar: conexao com o celular funcionando.")
        ttk.Entry(test, textvariable=self.sms_message_var).grid(
            row=1, column=1, columnspan=2, sticky=tk.EW, padx=(8, 0), pady=(6, 0)
        )

        api = ttk.LabelFrame(outer, text="Integracao com o PDV", padding=8)
        self.sms_api_frame = api
        api.grid(
            row=2 if larga else 3,
            column=1 if larga else 0,
            sticky=tk.EW,
            pady=(10, 0),
            padx=(10, 0) if larga else (0, 0),
        )
        api.columnconfigure(0, weight=1)
        self.sms_api_var = tk.StringVar(value="Ponte desligada")
        ttk.Label(
            api,
            textvariable=self.sms_api_var,
            style="Hint.TLabel",
            wraplength=texto_largo,
            justify=tk.LEFT,
        ).grid(row=0, column=0, sticky=tk.W)
        ttk.Label(api, text="Token", style="Hint.TLabel").grid(row=1, column=0, sticky=tk.W, pady=(6, 0))
        token_row = ttk.Frame(api)
        token_row.grid(row=2, column=0, sticky=tk.EW, pady=(2, 0))
        token_row.columnconfigure(0, weight=1)
        self.sms_token_var = tk.StringVar(value="")
        ttk.Entry(token_row, textvariable=self.sms_token_var, state="readonly").grid(row=0, column=0, sticky=tk.EW)
        ttk.Button(token_row, text="Copiar", command=self._on_copy_token).grid(row=0, column=1, padx=(6, 0))
        ttk.Button(token_row, text="Gerar novo", command=self._on_rotate_token).grid(row=0, column=2, padx=(6, 0))
        ttk.Label(
            api,
            text="Somente este computador pode pedir SMS, e cada pedido leva uma assinatura.",
            style="Hint.TLabel",
            wraplength=texto_largo,
            justify=tk.LEFT,
        ).grid(row=3, column=0, sticky=tk.W, pady=(6, 0))

        self._build_messaging_block(outer, linha_barra, colunas)

        recent = ttk.LabelFrame(outer, text="Ultimos envios  |  ok entregue  + aceito pelo celular  ! falha", padding=8)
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
        ttk.Label(
            footer,
            text="O conteudo vai cifrado de ponta a ponta; a auditoria guarda so metadados.",
            style="Hint.TLabel",
        ).pack(side=tk.LEFT)
        ttk.Button(footer, text="Apagar historico", command=self._on_sms_erase).pack(side=tk.RIGHT)
        ttk.Button(footer, text="Fechar", command=self._close_sms_window).pack(side=tk.RIGHT, padx=(0, 8))

        if not SMS_AVAILABLE:
            self.sms_status_var.set("Ponte de SMS indisponivel")
            self.sms_detail_var.set(f"Dependencia ausente: {SMS_IMPORT_ERROR}")

    def _build_messaging_block(self, outer: ttk.Frame, row: int, colunas: int = 1) -> None:
        """O quadro da barra 2.0 dentro da aba do celular.

        A tela nao fala em porta, motorista nem assinatura. O lojista ve duas
        perguntas - se a barra esta ligada e por onde cada programa envia - e uma
        linha de resposta por programa, que e o que ele precisa para saber se pode
        voltar ao caixa.
        """
        quadro = ttk.LabelFrame(outer, text="Mensagens pelo computador (barra 2.0)", padding=8)
        quadro.grid(row=row, column=0, columnspan=colunas, sticky=tk.EW, pady=(10, 0))
        quadro.columnconfigure(1, weight=1)
        if not MESSAGING_AVAILABLE:
            ttk.Label(
                quadro,
                text=f"Indisponivel neste computador: {MESSAGING_IMPORT_ERROR}",
                style="Hint.TLabel",
                wraplength=520,
                justify=tk.LEFT,
            ).grid(row=0, column=0, columnspan=2, sticky=tk.W)
            return
        self.msg_dependencia_var = tk.StringVar(
            value=(
                "PDV e Hub enviam por este computador quando o canal escolhido esta ligado. "
                "Pelo celular, o envio so funciona com o Gasparzinho instalado e pareado no "
                "celular da loja. CSO e Ink Agenda ainda nao participam nesta versao: nao enviam "
                "mensagens nem recebem acesso por esta tela."
            )
        )
        ttk.Label(
            quadro,
            textvariable=self.msg_dependencia_var,
            wraplength=520,
            justify=tk.LEFT,
        ).grid(row=0, column=0, columnspan=2, sticky=tk.W, pady=(0, 6))
        self.msg_enabled_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            quadro,
            text="Ligar a barra de mensagens",
            variable=self.msg_enabled_var,
            command=self._on_messaging_enabled,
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
        self._montar_chave_de_alcance(acoes)
        botoes = ttk.Frame(acoes)
        botoes.grid(row=2, column=0, sticky=tk.W, pady=(6, 0))
        ttk.Button(botoes, text="Testar acesso", command=self._on_testar_acesso).pack(side=tk.LEFT)
        ttk.Button(
            botoes, text="Criar acesso de programa", command=self._abrir_janela_de_acesso
        ).pack(side=tk.LEFT, padx=(8, 0))
        ttk.Button(
            botoes, text="Ajustar celular e caixa de e-mail", command=self._open_meios_window
        ).pack(side=tk.LEFT, padx=(8, 0))
        self.msg_verificado_var = tk.StringVar(
            value="Nenhum teste de acesso ainda. Ele nao envia mensagem nenhuma a ninguem."
        )
        ttk.Label(
            quadro,
            textvariable=self.msg_verificado_var,
            style="Hint.TLabel",
            wraplength=520,
            justify=tk.LEFT,
        ).grid(row=linha + 1, column=0, columnspan=2, sticky=tk.W, pady=(4, 0))
        self.msg_alerta_var = tk.StringVar(value="")
        ttk.Label(
            quadro,
            textvariable=self.msg_alerta_var,
            style="Hint.TLabel",
            wraplength=520,
            justify=tk.LEFT,
        ).grid(row=linha + 2, column=0, columnspan=2, sticky=tk.W, pady=(4, 0))

    def _montar_chave_de_alcance(self, pai: ttk.Frame) -> None:
        """A chave que decide se a mensagem pode sair da rede da loja. Nasce desligada."""
        self.msg_alcance_var = tk.BooleanVar(value=False)
        self.msg_alcance_check = ttk.Checkbutton(
            pai,
            text=CanalDeEmail.ROTULO_DA_CHAVE_FORA_DO_ALCANCE,
            variable=self.msg_alcance_var,
            command=self._on_fora_do_alcance,
        )
        self.msg_alcance_check.grid(row=0, column=0, sticky=tk.W)
        self.msg_alcance_estado = tk.StringVar(value="")
        ttk.Label(
            pai, textvariable=self.msg_alcance_estado, style="Hint.TLabel", wraplength=520, justify=tk.LEFT
        ).grid(row=1, column=0, sticky=tk.W, pady=(2, 0))

    def _init_sms(self) -> None:
        if not SMS_AVAILABLE:
            self.log_system(f"Ponte de SMS indisponivel: {SMS_IMPORT_ERROR}")
            return
        try:
            base = data_dir()
            self.sms_config = load_sms_config()
            self.sms_audit = AuditLog(base / "sms_audit.jsonl", self.sms_config.audit_retention_days)
            self.sms_store = SmsStore(base / "sms_state.json", self.sms_audit)
            self.sms_bridge = SmsBridge(self.sms_config, self.sms_store, on_log=self._on_sms_log)
            if self.sms_config.enabled:
                self._start_sms_services()
        except Exception as exc:
            self.log_system(f"Ponte de SMS indisponivel: {exc}")
            return
        self._sms_poll_job = self.root.after(2500, self._sms_tick)

    def _start_sms_services(self) -> None:
        if self.sms_bridge is None or self.sms_config is None:
            return
        reservado = self._motivo_celular_reservado()
        if reservado:
            # O celular envia pela barra 2.0, mas a porta por onde ele devolve o
            # comprovante e esta aqui: continua de pe, agora entregando para a fila nova.
            self.log_event(reservado)
            self._ligar_porta_de_comprovantes()
            self._update_sms_api()
            return
        self._soltar_porta_de_comprovantes()
        self.sms_bridge.start()
        if self.sms_server is None:
            server = None
            try:
                server = SmsHttpServer(
                    self.sms_bridge,
                    self.sms_config,
                    on_diagnostic=self._on_sms_diagnostic,
                    on_log=self._on_sms_log,
                )
                server.start()
            except OSError as exc:
                if server is not None:
                    try:
                        server.stop()
                    except Exception:
                        pass
                self.sms_server = None
                self.log_system(f"Nao foi possivel abrir a porta {self.sms_config.http_port}: {exc}")
            else:
                self.sms_server = server
                self.log_event(f"Servidor local de SMS ativo na porta {server.port}.")
        if self.sms_server is not None:
            # a porta pode ter chegado de pe pelos comprovantes: o envio da 1.7 volta para ela
            self.sms_bridge.base_url = self._base_url_da_ponte()
        self._update_sms_api()

    def _base_url_da_ponte(self) -> str:
        """O endereco que o celular usa para falar com esta casa. Vazio sem porta."""
        if self.sms_server is None:
            return ""
        return f"http://{lan_ip() or '127.0.0.1'}:{self.sms_server.port}"

    def _stop_sms_services(self) -> None:
        server, self.sms_server = self.sms_server, None
        if server is not None:
            try:
                server.stop()
            except Exception:
                pass
        if self.sms_bridge is not None:
            self.sms_bridge.base_url = ""
            try:
                self.sms_bridge.stop()
            except Exception:
                pass
        self._update_sms_api()

    def _ligar_porta_de_comprovantes(self) -> None:
        """Mantem de pe a porta que devolve o comprovante e entrega a volta para a 2.0.

        A fila da 1.7 nao passa por aqui: quem envia passou a ser o motorista do celular.
        A porta e a mesma que o aplicativo do celular conhece do pareamento, entao um
        celular pareado ontem continua fechando a volta hoje sem refazer nada.
        """
        service = self.messaging_service
        on_receipt = service.registrar_comprovante if service is not None else None
        if self.sms_server is not None:
            self.sms_server.on_receipt = on_receipt
            self.sms_server.send_blocker = self._motivo_de_envio_cedido
            return
        if self.sms_bridge is None or self.sms_config is None:
            return
        server = None
        try:
            server = SmsHttpServer(
                self.sms_bridge,
                self.sms_config,
                on_diagnostic=self._on_sms_diagnostic,
                on_log=self._on_sms_log,
                on_receipt=on_receipt,
                send_blocker=self._motivo_de_envio_cedido,
            )
            server.start()
        except OSError as exc:
            if server is not None:
                try:
                    server.stop()
                except Exception:
                    pass
            self.log_system(f"Nao foi possivel abrir a porta dos comprovantes: {exc}")
        else:
            self.sms_server = server
            self.log_event(
                f"Comprovantes do celular serao recebidos na porta {server.port} para a barra de mensagens."
            )

    def _parar_envio_da_ponte(self) -> None:
        """Desliga a fila da 1.7 sem fechar a porta por onde o celular responde."""
        if self.sms_bridge is None:
            return
        self.sms_bridge.base_url = ""
        try:
            self.sms_bridge.stop()
        except Exception:
            pass

    def _motivo_de_envio_cedido(self) -> str:
        """A frase que o produto ouve ao pedir um SMS pela porta antiga. Vazio quando pode."""
        if not self._motivo_celular_reservado():
            return ""
        service = self.messaging_service
        porta = service.port if service is not None else 0
        destino = (
            f" Envie para http://127.0.0.1:{porta}/v2/messages informando a origem."
            if porta
            else ""
        )
        return (
            "O celular desta casa envia pela barra de mensagens 2.0 e a ponte antiga esta cedida."
            + destino
        )

    def _sms_api_url(self) -> str:
        if self.sms_server is not None:
            port = self.sms_server.port
        elif self.sms_config is not None:
            port = self.sms_config.http_port
        else:
            port = 0
        return f"http://127.0.0.1:{port}"

    def _update_sms_api(self) -> None:
        if not hasattr(self, "sms_api_var"):
            return
        if self.sms_config is None:
            self.sms_api_var.set("Ponte desligada")
            self.sms_token_var.set("")
            return
        self.sms_token_var.set(self.sms_config.api_token)
        reservado = self._motivo_celular_reservado()
        if reservado:
            self.sms_api_var.set(reservado)
            return
        if self.sms_server is None or not self.sms_config.enabled:
            self.sms_api_var.set("Servidor local desligado")
            return
        self.sms_api_var.set(f"Endereco para o PDV (somente este computador): {self._sms_api_url()}/api/sms")

    # --- Barra de mensagens 2.0 ----------------------------------------------

    def _init_messaging(self) -> None:
        """Le o arquivo da barra 2.0 e liga o motor quando o arquivo manda.

        O padrao e ``enabled: false``: neste caso nada monta, nenhuma porta abre e o
        Gaspar segue sendo a 1.7 que o lojista ja usa.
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

    def _start_messaging(self) -> None:
        service = MessagingService.from_config(on_log=self._on_messaging_log)
        if not service.start():
            service.close()
            self.messaging_service = None
            return
        self.messaging_service = service
        reservado = self._motivo_celular_reservado()
        if reservado:
            # O motor subiu com o celular na mao: a 1.7 sai de cima da 49998 e para de
            # enviar, mas a porta dos comprovantes continua de pe - agora entregando
            # a volta para a fila nova.
            self._parar_envio_da_ponte()
            self._ligar_porta_de_comprovantes()
            self.log_event(reservado)
        else:
            # O canal escolhido nao e o celular (ou o motor nao o quis): o aparelho
            # volta para a 1.7, que e quem sempre o usou nesta casa.
            self._devolver_a_ponte_antiga()
        self._update_sms_api()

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

    def _motivo_celular_reservado(self) -> str:
        """Por que a ponte 1.7 nao deve tocar no celular agora. Vazio quando pode."""
        if not MESSAGING_AVAILABLE:
            return ""
        return motivo_celular_reservado(self.messaging_config)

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
            self._devolver_a_ponte_antiga()
        self._refresh_sms_ui()
        self._refresh_messaging_ui()

    # ------------------------------------------------- a saida para fora da loja

    def _fora_do_alcance_ligado(self) -> bool:
        config = self.messaging_config
        if config is None:
            return False
        return bool(config.settings_for(CANAL_EMAIL).get("fora_do_alcance"))

    def _gravar_fora_do_alcance(self, valor: bool) -> bool:
        """Poe a chave no bloco do e-mail e grava. O disco recusa? a memoria volta atras.

        Nao reinicia a barra: quem chama decide quando o novo valor entra em cena, para
        uma troca de canal nao fechar e abrir o motor duas vezes.
        """
        config = self.messaging_config
        if config is None:
            return False
        antes = dict(config.settings_for(CANAL_EMAIL))
        bloco = dict(antes)
        bloco["fora_do_alcance"] = bool(valor)
        config.set_settings(CANAL_EMAIL, bloco)
        if self._salvar_configuracao_da_barra():
            return True
        config.set_settings(CANAL_EMAIL, antes)
        return False

    def _pergunta_do_fora_do_alcance(self) -> str:
        return (
            "Esta opcao autoriza o envio por e-mail fora da rede da loja. Se a origem "
            "usar o celular pela rede local, o Gaspar tenta primeiro o Wi-Fi e so usa "
            "o e-mail se o celular nao responder; cada pedido novo testa o Wi-Fi outra "
            "vez. Se a origem escolher a caixa de e-mail, ela usa sempre esse canal e "
            "so envia com esta chave ligada.\n\n"
            "Desligada, nada e enviado por e-mail. Ligar agora?"
        )

    def _on_fora_do_alcance(self) -> None:
        """A caneta na tela. Ligar pede um sim; desligar nunca pede."""
        variavel = getattr(self, "msg_alcance_var", None)
        if variavel is None:
            return
        desejado = bool(variavel.get())
        if desejado == self._fora_do_alcance_ligado():
            return
        if desejado and not messagebox.askyesno(
            CanalDeEmail.ROTULO_DA_CHAVE_FORA_DO_ALCANCE,
            self._pergunta_do_fora_do_alcance(),
            parent=self.root,
        ):
            self._refresh_messaging_ui()
            return
        if not self._gravar_fora_do_alcance(desejado):
            self._refresh_messaging_ui()
            return
        if desejado:
            self.log_event(
                "E-mail fora da loja autorizado: a caixa da loja pode levar mensagens para fora."
            )
        else:
            self.log_event("E-mail fora da loja desautorizado: nada sai pelo e-mail.")
        self._reiniciar_a_barra()

    def _oferecer_o_fora_do_alcance(self) -> None:
        """O lojista acabou de escolher a caixa de e-mail: oferece a chave na hora."""
        if messagebox.askyesno(
            CanalDeEmail.ROTULO_DA_CHAVE_FORA_DO_ALCANCE,
            self._pergunta_do_alcance_foro(),
            parent=self.root,
        ):
            self._gravar_fora_do_alcance(True)

    def _pergunta_do_alcance_foro(self) -> str:
        return (
            "A caixa de e-mail da loja so leva uma mensagem ate o celular quando ele esta "
            f"fora da rede da loja se a chave '{CanalDeEmail.ROTULO_DA_CHAVE_FORA_DO_ALCANCE}' "
            "estiver ligada.\n\n"
            "Ligar agora?"
        )

    def _refletir_fora_do_alcance(self, config: object) -> None:
        """A linha embaixo da chave: quem esta parado por causa dela, dito pelo nome."""
        estado = getattr(self, "msg_alcance_estado", None)
        if estado is None or config is None:
            return
        escolhendo = [
            origem
            for origem in _origens_da_barra(config, self._msg_sondas.keys())
            if not origem_somente_leitura(origem)
            and config.transport_for(origem) == CANAL_EMAIL
        ]
        usando_wifi = [
            origem
            for origem in _origens_da_barra(config, self._msg_sondas.keys())
            if not origem_somente_leitura(origem)
            and config.transport_for(origem) == CANAL_CELULAR
        ]
        nomes = ", ".join(_rotulo_origem(origem) for origem in escolhendo)
        nomes_wifi = ", ".join(_rotulo_origem(origem) for origem in usando_wifi)
        if self._fora_do_alcance_ligado():
            if escolhendo:
                estado.set(f"Ligado. {nomes} envia pela caixa de e-mail, por onde o celular estiver.")
            elif usando_wifi and email_fallback_autorizado(config):
                estado.set(
                    f"Ligado. {nomes_wifi} tenta Wi-Fi primeiro; se o celular nao responder, "
                    "tenta a caixa de e-mail. Cada pedido novo testa o Wi-Fi outra vez."
                )
            elif usando_wifi:
                estado.set(
                    f"Ligado, mas {nomes_wifi} ainda precisa de uma caixa de e-mail completa "
                    "para usar o canal de reserva."
                )
            else:
                estado.set("Ligado. Nenhum programa escolheu a caixa de e-mail, entao nada sai por ela.")
            return
        if escolhendo:
            estado.set(
                f"Desligado. {nomes} escolheu a caixa de e-mail e esta parado: nada sai da rede "
                f"da loja. Ligue a chave '{CanalDeEmail.ROTULO_DA_CHAVE_FORA_DO_ALCANCE}' "
                "para o e-mail sair."
            )
        elif usando_wifi:
            estado.set(
                f"Desligado. {nomes_wifi} usa apenas o Wi-Fi da loja; nao ha envio por e-mail. "
                f"Ligue a chave '{CanalDeEmail.ROTULO_DA_CHAVE_FORA_DO_ALCANCE}' para liberar "
                "a reserva pela caixa de e-mail."
            )
        else:
            estado.set("Desligado. Nenhuma mensagem sai da rede da loja pela caixa de e-mail.")

    def _on_meio_change(self, origem: str) -> None:
        """A troca do canal de uma origem. O outro programa nao e tocado."""
        config = self.messaging_config
        variavel = getattr(self, "msg_meio_var", {}).get(origem)
        if config is None or variavel is None:
            return
        if origem_somente_leitura(origem):
            variavel.set(_rotulo_meio(""))
            self.log_event(
                f"{_rotulo_origem(origem)} ainda nao participa nesta versao: nao envia mensagens."
            )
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
        if nome == CANAL_EMAIL and not self._fora_do_alcance_ligado():
            # a escolha ja esta no disco: agora e a hora de perguntar pela outra metade
            self._oferecer_o_fora_do_alcance()
        self.log_event(f"{_rotulo_origem(origem)} passa a enviar por {rotulo}.")
        self._reiniciar_a_barra()
        self._refresh_sms_ui()

    def _reiniciar_a_barra(self) -> None:
        """Rel o arquivo para a escolha valer na hora, sem fechar o Gaspar."""
        self._stop_messaging()
        if self.messaging_config is not None and self.messaging_config.enabled:
            self._start_messaging()
        else:
            self._devolver_a_ponte_antiga()
        self._refresh_messaging_ui()

    def _devolver_a_ponte_antiga(self) -> None:
        """Sem a barra em cima do celular, a 1.7 volta a enviar pelo aparelho.

        O sinal de que a ponte esta cedida e o endereco que o motorista dela usa:
        quem cede limpa, quem recebe devolve. Assim um cambio de canal que nao tem
        nada a ver com o celular nao reinicia a 1.7 que ja estava de pe.
        """
        if self.sms_bridge is None or self.sms_config is None or not self.sms_config.enabled:
            return
        if self._motivo_celular_reservado() or self.sms_bridge.base_url:
            return
        self._start_sms_services()

    def _soltar_porta_de_comprovantes(self) -> None:
        """A 1.7 voltou a mandar: a porta deixa de encaminhar o recibo para a fila 2.0."""
        if self.sms_server is None:
            return
        self.sms_server.on_receipt = None
        self.sms_server.send_blocker = None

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
        ttk.Label(quadro, text=f"{_rotulo_origem(origem)} envia por:").grid(
            row=linha, column=0, sticky=tk.W, pady=(6, 0)
        )
        escolha = tk.StringVar(value=_rotulo_meio(""))
        combo = ttk.Combobox(
            quadro,
            textvariable=escolha,
            values=rotulos,
            state="disabled" if origem_somente_leitura(origem) else "readonly",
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

    def _aviso_do_segredo_comum(self) -> str:
        """Aviso para a janela quando o celular tem segredo por origem e nenhum comum.

        O aplicativo do celular sela o comprovante com o segredo comum. Sem esse
        segredo guardado aqui, o comprovante nao abre: a mensagem ja saiu e o estado
        da entrega fica em duvida.
        """
        config = self.messaging_config
        if config is None:
            return ""
        ajustes = config.settings_for(CANAL_CELULAR)
        if str(ajustes.get("segredo_sealed") or "").strip():
            return ""
        proprios = ajustes.get("segredos_por_origem_sealed")
        if not isinstance(proprios, dict):
            return ""
        origens = [
            origem
            for mapa, origem in SEGREDOS_POR_ORIGEM_DA_TELA.values()
            if mapa == "segredos_por_origem_sealed" and str(proprios.get(origem) or "").strip()
        ]
        if not origens:
            return ""
        nomes = " e ".join(_rotulo_origem(origem) for origem in origens)
        return (
            f"Atencao: {nomes} com segredo proprio, mas o segredo comum do celular esta "
            "vazio. Um comprovante selado pelo celular com a chave comum nao abre aqui: a "
            "mensagem ja saiu e a entrega fica em duvida, sem confirmacao. Preencha o "
            "segredo comum em 'Ajustar celular e caixa de e-mail' para liberar esses "
            "comprovantes."
        )

    def _refresh_messaging_ui(self) -> None:
        """As linhas de resposta da barra: o que o arquivo diz e o que o canal informa."""
        if not MESSAGING_AVAILABLE or not hasattr(self, "msg_status_var"):
            return
        config = self.messaging_config
        if config is None:
            for origem, variavel in self.msg_status_var.items():
                variavel.set(f"{_rotulo_origem(origem)}: ainda lendo os ajustes da barra.")
            alerta = getattr(self, "msg_alerta_var", None)
            if alerta is not None:
                alerta.set("")
            return
        self.msg_enabled_var.set(config.enabled)
        self._acrescentar_origens_novas(config)
        alcance = getattr(self, "msg_alcance_var", None)
        if alcance is not None:
            alcance.set(self._fora_do_alcance_ligado())
        self._refletir_fora_do_alcance(config)
        service = self.messaging_service
        for origem in _origens_da_barra(config, self._msg_sondas.keys()):
            if origem_somente_leitura(origem):
                escolha = self.msg_meio_var.get(origem)
                if escolha is not None and escolha.get() != _rotulo_meio(""):
                    escolha.set(_rotulo_meio(""))
                self.msg_status_var[origem].set(
                    f"{_rotulo_origem(origem)} ainda nao participa nesta versao: "
                    "nao envia mensagens."
                )
                continue
            nome = config.transport_for(origem)
            escolha = self.msg_meio_var.get(origem)
            if escolha is not None and escolha.get() != _rotulo_meio(nome):
                escolha.set(_rotulo_meio(nome))
            if not nome:
                self.msg_status_var[origem].set(f"{_rotulo_origem(origem)} nao envia mensagens.")
                continue
            texto = f"{_rotulo_origem(origem)} por {_rotulo_meio(nome)}: "
            if not config.enabled:
                texto += "a barra esta desligada, nada sai."
            elif service is None:
                texto += "a barra nao conseguiu subir (veja o registro de eventos)."
            else:
                saude = service.registry.health_for(origem)
                if saude.available:
                    texto += "pronto para enviar"
                    texto += f" - {saude.detail}" if saude.detail else ""
                    texto += f" ({saude.reason})" if saude.reason else ""
                else:
                    texto += f"ainda nao esta pronto: {saude.reason or 'sem motivo informado'}"
                if config.enabled and origem in origens_com_celular(config):
                    texto += "  |  o celular esta com a barra; a ponte antiga esta cedida"
            self.msg_status_var[origem].set(texto)
        alerta = getattr(self, "msg_alerta_var", None)
        if alerta is not None:
            alerta.set(self._aviso_do_segredo_comum())
        self._refresh_sondas()

    def _refresh_sondas(self) -> None:
        """A linha do ultimo teste de acesso, com a hora para nao virar boato."""
        if not self._msg_sondas:
            return
        partes = [f"{_rotulo_origem(o)}: {self._msg_sondas[o]}" for o in sorted(self._msg_sondas)]
        self.msg_verificado_var.set("Ultimo teste de acesso - " + "  |  ".join(partes))

    def _on_testar_acesso(self) -> None:
        """Manda a pergunta de verdade a cada canal escolhido, sem enviar nada a ninguem."""
        config = self.messaging_config
        if not MESSAGING_AVAILABLE or config is None:
            messagebox.showinfo(
                "Testar acesso", "A barra de mensagens nao esta disponivel neste computador.", parent=self.root
            )
            return
        escolhas = [
            (origem, config.transport_for(origem))
            for origem in _origens_da_barra(config, self._msg_sondas.keys())
            if not origem_somente_leitura(origem)
        ]
        escolhas = [(origem, nome) for origem, nome in escolhas if nome]
        if not escolhas:
            messagebox.showinfo(
                "Testar acesso",
                "Escolha primeiro por onde cada programa vai enviar as mensagens.",
                parent=self.root,
            )
            return
        for origem, nome in escolhas:
            self._msg_sondas[origem] = f"conferindo {_rotulo_meio(nome)}..."
            alvo = self.msg_status_var.get(origem)
            if alvo is not None:
                alvo.set(f"{_rotulo_origem(origem)} por {_rotulo_meio(nome)}: conferindo agora...")
        self._refresh_sondas()
        threading.Thread(target=self._testar_acesso_worker, args=(escolhas,), daemon=True).start()

    def _testar_acesso_worker(self, escolhas: list[tuple[str, str]]) -> None:
        for origem, nome in escolhas:
            saude = self._sondar_meio(nome)
            self.ui(self._apresentar_sonda, origem, nome, saude)

    def _sondar_meio(self, nome: str) -> Health:
        motorista = self._motorista_para_sonda(nome)
        if motorista is None:
            return Health(False, "nao deu para preparar o canal com os ajustes salvos")
        try:
            return motorista.testar_acesso()
        except Exception as exc:  # a sonda nunca derruba o painel
            return Health(False, f"a verificacao nao terminou: {str(exc)[:120]}")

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
                home=data_dir(),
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
            resumo = "acesso conferido" + (f" ({saude.detail})" if saude.detail else "")
            resumo += f" - {saude.reason}" if saude.reason else ""
        else:
            resumo = f"sem acesso: {saude.reason or 'motivo nao informado'}"
        self._msg_sondas[origem] = f"{hora} {_rotulo_meio(nome)}: {resumo}"
        self.log_event(f"Teste de acesso {origem} ({_rotulo_meio(nome)}): {resumo}")
        self._refresh_messaging_ui()

    def _open_meios_window(self) -> None:
        """A janela dos ajustes de cada canal: celular pela rede e caixa de e-mail."""
        if not MESSAGING_AVAILABLE or self.messaging_config is None:
            messagebox.showinfo(
                "Ajustes dos canais", "A barra de mensagens nao esta disponivel neste computador.", parent=self.root
            )
            return
        if self._meios_window is not None and self._meios_window.winfo_exists():
            self._meios_window.deiconify()
            self._meios_window.lift()
            self._meios_window.focus_force()
            return
        window = tk.Toplevel(self.root)
        window.title("Gaspar - canais de envio da barra 2.0")
        _dimensao_de_tela(window, 560, 660)
        window.transient(self.root)
        window.protocol("WM_DELETE_WINDOW", self._close_meios_window)
        self._meios_window = window
        self._montar_ajustes_dos_canais(window)

    def _close_meios_window(self) -> None:
        window, self._meios_window = self._meios_window, None
        self._meio_campos = {}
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
        linha = 0
        for nome, definicao in _campos_dos_canais().items():
            guardados = config.settings_for(nome)
            quadro = ttk.LabelFrame(outer, text=_rotulo_meio(nome), padding=8)
            quadro.grid(row=linha, column=0, sticky=tk.EW, pady=(0, 10))
            quadro.columnconfigure(1, weight=1)
            campos: dict[str, object] = {}
            for indice, (chave, rotulo, tipo, padrao) in enumerate(definicao):
                variavel = self._campo_de_ajuste(quadro, indice, chave, rotulo, tipo, padrao, guardados)
                campos[chave] = variavel
            self._meio_campos[nome] = campos
            linha += 1
        rodape = ttk.Frame(outer)
        rodape.grid(row=linha, column=0, sticky=tk.EW)
        ttk.Label(
            rodape,
            text=(
                "A senha digitada aqui e guardada cifrada neste computador e nao aparece na tela de novo.\n"
                "Deixar o campo em branco mantem a senha que ja esta guardada.\n"
                "Os ajustes finos de servidor continuam apenas no arquivo de ajustes."
            ),
            style="Hint.TLabel",
            wraplength=520,
            justify=tk.LEFT,
        ).pack(anchor=tk.W)
        botoes = ttk.Frame(rodape)
        botoes.pack(fill=tk.X, pady=(8, 0))
        ttk.Button(botoes, text="Salvar", command=self._salvar_meios).pack(side=tk.RIGHT)
        ttk.Button(botoes, text="Fechar", command=self._close_meios_window).pack(side=tk.RIGHT, padx=(0, 8))

    @staticmethod
    def _tem_selo_de_segredo(chave: str, guardados: dict) -> bool:
        """O campo ja tem selo? Vale tanto o campo unico quanto o mapa por origem."""
        alvo = SEGREDOS_POR_ORIGEM_DA_TELA.get(chave)
        if alvo is not None:
            mapa, origem = alvo
            blocos = guardados.get(mapa)
            return isinstance(blocos, dict) and bool(str(blocos.get(origem) or "").strip())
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
            aviso = f"{rotulo} (ja guardada: deixe em branco para manter)"
        ttk.Label(quadro, text=aviso).grid(row=indice, column=0, sticky=tk.W, pady=(5, 0))
        if tipo == "senha":
            variavel = tk.StringVar(value="")
            ttk.Entry(quadro, textvariable=variavel, show="*", width=36).grid(
                row=indice, column=1, sticky=tk.EW, padx=(8, 0), pady=(5, 0)
            )
        elif tipo == "cifra":
            valor = str(guardados.get(chave) or "ssl")
            variavel = tk.StringVar(value=ROTULO_DA_CIFRA.get(valor, CIFRAS_OFERECIDAS[0]))
            ttk.Combobox(
                quadro, textvariable=variavel, values=list(CIFRAS_OFERECIDAS), state="readonly", width=34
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
            if chave in SEGREDOS_POR_ORIGEM_DA_TELA:
                # este campo mora num mapa por origem, tratado depois do laco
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
        for chave, (mapa_nome, origem) in SEGREDOS_POR_ORIGEM_DA_TELA.items():
            variavel = campos.get(chave)
            if variavel is None:
                continue
            mapa = bloco.get(mapa_nome)
            mapa = dict(mapa) if isinstance(mapa, dict) else {}
            digitado = str(variavel.get()).strip()
            if digitado and vault is not None:
                mapa[origem] = vault.seal(digitado)
            if any(str(valor or "").strip() for valor in mapa.values()):
                bloco[mapa_nome] = mapa
            else:
                bloco.pop(mapa_nome, None)
        return bloco

    def _salvar_meios(self) -> None:
        config = self.messaging_config
        janela = self._meios_window
        if config is None:
            return
        vault = self._cofre_da_barra() if self._algum_segredo_digitado() else None
        if vault is None and self._algum_segredo_digitado():
            messagebox.showerror(
                "Canais de envio",
                (
                    "Sem o cofre deste computador nao da para guardar a senha digitada.\n\n"
                    "Confira se a pasta de dados do Gaspar esta disponivel e tente de novo. "
                    "Nada foi alterado."
                ),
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
        """Janela onde o lojista cria o par de chaves que o programa da loja vai usar."""
        if not MESSAGING_AVAILABLE or self.messaging_config is None:
            messagebox.showinfo(
                "Acesso de programa", "A barra de mensagens nao esta disponivel neste computador.", parent=self.root
            )
            return
        if self._acesso_window is not None and self._acesso_window.winfo_exists():
            self._acesso_window.deiconify()
            self._acesso_window.lift()
            self._acesso_window.focus_force()
            return
        window = tk.Toplevel(self.root)
        window.title("Gaspar - acesso de programa")
        _dimensao_de_tela(window, 580, 620)
        window.transient(self.root)
        window.protocol("WM_DELETE_WINDOW", self._fechar_janela_de_acesso)
        self._acesso_window = window
        self._montar_quadro_de_acesso(window)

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
        ttk.Label(
            corpo,
            text=(
                "Estas duas chaves sao o que o programa da loja mostra ao Gaspar.\n"
                "Elas aparecem uma unica vez, aqui na tela: o Gaspar nao guarda o texto delas."
            ),
            style="Hint.TLabel",
            wraplength=540,
            justify=tk.LEFT,
        ).grid(row=0, column=0, sticky=tk.W)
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
        ttk.Label(
            rodape, textvariable=self._acesso_estado, style="Hint.TLabel", wraplength=540, justify=tk.LEFT
        ).grid(row=0, column=0, sticky=tk.W)
        ttk.Button(rodape, text="Fechar", command=self._fechar_janela_de_acesso).grid(
            row=1, column=0, sticky=tk.W, pady=(8, 0)
        )
        self._preencher_estado_dos_acessos(info)

    def _linha_de_acesso(self, corpo: ttk.Frame, linha: int, origem: str, info: dict) -> None:
        """Uma caixa da janela: as duas chaves do produto, criar e revogar."""
        quadro = ttk.LabelFrame(corpo, text=_rotulo_origem(origem), padding=8)
        quadro.grid(row=linha, column=0, sticky=tk.EW, pady=(10, 0))
        quadro.columnconfigure(1, weight=1)
        campos: dict[str, object] = {}
        par = self._acesso_pares.get(origem) or {}
        for indice, chave in enumerate(("token", "secret")):
            rotulo = "Chave de identificacao" if chave == "token" else "Chave de assinatura"
            texto = tk.StringVar(value=str(par.get(chave) or ""))
            entrada = ttk.Entry(quadro, textvariable=texto, show="*", state="readonly")
            entrada.grid(row=indice, column=1, sticky=tk.EW, padx=(8, 4), pady=2)
            mostrar = tk.BooleanVar(value=False)
            ttk.Checkbutton(
                quadro,
                text="mostrar",
                variable=mostrar,
                command=lambda entrada=entrada, mostrar=mostrar: self._mostrar_chave(entrada, mostrar),
            ).grid(row=indice, column=2, padx=(0, 6))
            ttk.Button(
                quadro, text="Copiar", command=lambda o=origem, k=chave: self._copiar_acesso(o, k)
            ).grid(row=indice, column=3, pady=2)
            ttk.Label(quadro, text=rotulo).grid(row=indice, column=0, sticky=tk.W)
            campos[chave] = {"texto": texto, "entrada": entrada, "mostrar": mostrar}
        confirmar = tk.BooleanVar(value=False)
        caixa_de_confirmacao = ttk.Checkbutton(
            quadro,
            text="Vou copiar as duas chaves agora, na hora.",
            variable=confirmar,
            command=lambda o=origem: self._liberar_botoes_de_acesso(o),
        )
        caixa_de_confirmacao.grid(row=2, column=0, columnspan=4, sticky=tk.W, pady=(6, 0))
        criar = ttk.Button(quadro, text="Criar acesso", command=lambda o=origem: self._emitir_acesso(o))
        criar.grid(row=3, column=0, sticky=tk.W, pady=(6, 0))
        criar.configure(state=tk.DISABLED)
        dados = info.get(origem) or {}
        revogar = ttk.Button(quadro, text="Revogar acesso", command=lambda o=origem: self._revogar_acesso(o))
        revogar.grid(row=3, column=1, columnspan=3, sticky=tk.W, padx=(8, 0), pady=(6, 0))
        if not float(dados.get("emitida_em") or 0.0) and not float(dados.get("girada_em") or 0.0):
            revogar.configure(state=tk.DISABLED)
        if origem_somente_leitura(origem):
            caixa_de_confirmacao.configure(state=tk.DISABLED)
            ttk.Label(
                quadro,
                text=(
                    "Ainda nao participa nesta versao: nao envia mensagens e esta janela nao "
                    "cria nem troca as chaves deste programa."
                ),
                style="Hint.TLabel",
                wraplength=500,
                justify=tk.LEFT,
            ).grid(row=4, column=0, columnspan=4, sticky=tk.W, pady=(6, 0))
        campos["confirmar"] = confirmar
        campos["criar"] = criar
        campos["revogar"] = revogar
        self._acesso_linhas[origem] = campos

    def _quadro_de_cadastro(self, corpo: ttk.Frame, linha: int) -> None:
        """Cadastro de um programa que ainda nao esta na lista do painel."""
        quadro = ttk.LabelFrame(corpo, text="Programa fora da lista", padding=8)
        quadro.grid(row=linha, column=0, sticky=tk.EW, pady=(10, 0))
        quadro.columnconfigure(1, weight=1)
        ttk.Label(quadro, text="Codigo do programa:").grid(row=0, column=0, sticky=tk.W)
        self._acesso_codigo_var = tk.StringVar()
        ttk.Entry(quadro, textvariable=self._acesso_codigo_var, width=16).grid(
            row=0, column=1, sticky=tk.W, padx=(8, 6)
        )
        ttk.Button(quadro, text="Acrescentar", command=self._acrescentar_programa_de_acesso).grid(
            row=0, column=2
        )
        ttk.Label(
            quadro,
            text=(
                "Para um programa que o Gaspar ainda nao conhece: de 2 a 12 caracteres, comeca com "
                "letra maiuscula e aceita letras maiusculas, digitos ou _ (ex.: LAUDA)."
            ),
            style="Hint.TLabel",
            wraplength=520,
            justify=tk.LEFT,
        ).grid(row=1, column=0, columnspan=3, sticky=tk.W, pady=(6, 0))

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
            origem = validar_origem(bruto)
        except ValueError:
            messagebox.showwarning(
                "Acesso de programa",
                "Esse codigo nao serve para a barra de mensagens.\n\n"
                "Use de 2 a 12 caracteres: comece com letra maiuscula e siga com letras "
                "maiusculas, digitos ou _ (ex.: LAUDA).",
                parent=self._acesso_window or self.root,
            )
            return
        if origem in self._origens_de_acesso():
            variavel.set("")
            self._set_estado_acesso(f"{_rotulo_origem(origem)} ja esta na lista desta janela.")
            return
        config.transports.setdefault(origem, "")
        if not self._salvar_configuracao_da_barra():
            config.transports.pop(origem, None)
            self._set_estado_acesso(
                f"{_rotulo_origem(origem)} nao foi acrescentado: o Gaspar nao conseguiu gravar os ajustes."
            )
            return
        variavel.set("")
        self.log_event(f"{_rotulo_origem(origem)} acrescentado a lista de programas da barra.")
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
            liberado = campos["confirmar"].get() and not origem_somente_leitura(origem)
            campos["criar"].configure(state=tk.NORMAL if liberado else tk.DISABLED)
        except tk.TclError:
            pass

    def _preencher_estado_dos_acessos(self, info: object = None) -> None:
        if info is None:
            info = self._com_credenciais(lambda cofre: cofre.describe())
        if info is None:
            self._set_estado_acesso("A barra de mensagens nao esta disponivel neste computador.")
            return
        partes = []
        for origem in self._origens_de_acesso(info):
            dados = (info or {}).get(origem) or {}
            quando = float(dados.get("girada_em") or 0.0) or float(dados.get("emitida_em") or 0.0)
            if quando:
                hora = datetime.fromtimestamp(quando).strftime("%d/%m/%Y %H:%M")
                partes.append(f"{_rotulo_origem(origem)}: acesso criado em {hora}.")
            elif origem_somente_leitura(origem):
                partes.append(
                    f"{_rotulo_origem(origem)}: ainda nao participa nesta versao; nao cria acesso."
                )
            else:
                partes.append(f"{_rotulo_origem(origem)}: ainda nao tem acesso criado.")
        self._set_estado_acesso("\n".join(partes))

    def _emitir_acesso(self, origem: str) -> None:
        """Pede o par de chaves de verdade a barra e mostra ele na janela, uma unica vez."""
        if origem_somente_leitura(origem):
            self._set_estado_acesso(
                f"{_rotulo_origem(origem)} ainda nao participa nesta versao: "
                "nao envia mensagens e nao cria acesso."
            )
            return
        campos = self._acesso_linhas.get(origem)
        if campos is not None and not campos["confirmar"].get():
            messagebox.showinfo(
                "Acesso de programa",
                "Marque primeiro a caixa que diz que voce vai copiar as duas chaves agora.",
                parent=self._acesso_window or self.root,
            )
            return
        if self._com_credenciais(lambda cofre: cofre.exists(origem)):
            # Girar tira do ar o programa que ainda usa o par antigo: e decisao do
            # lojista, nao efeito colateral de um botao.
            if not messagebox.askyesno(
                "Acesso de programa",
                f"{_rotulo_origem(origem)} ja tem um acesso criado.\n\n"
                "Criar de novo troca as duas chaves: o programa que usa a chave antiga "
                "para de funcionar ate receber a nova.\n\nCriar um acesso novo mesmo assim?",
                parent=self._acesso_window or self.root,
            ):
                self._set_estado_acesso(
                    f"{_rotulo_origem(origem)} manteve o acesso que ja existia. Nenhuma chave foi criada."
                )
                return
        resultado = self._com_credenciais(lambda cofre: (cofre.issue(origem), cofre.describe()))
        if resultado is None or campos is None:
            self._set_estado_acesso("O acesso nao foi criado: a fila da barra nao abriu.")
            return
        credencial, info = resultado
        self._acesso_pares[origem] = {"token": credencial.token, "secret": credencial.secret}
        for chave in ("token", "secret"):
            slot = campos[chave]
            slot["mostrar"].set(False)
            slot["entrada"].configure(show="*")
            slot["texto"].set(self._acesso_pares[origem][chave])
        campos["confirmar"].set(False)
        try:
            campos["criar"].configure(state=tk.DISABLED)
            campos["revogar"].configure(state=tk.NORMAL)
        except tk.TclError:
            pass
        dados = (info or {}).get(origem) or {}
        quando = float(dados.get("girada_em") or 0.0) or float(dados.get("emitida_em") or 0.0)
        hora = datetime.fromtimestamp(quando).strftime("%d/%m/%Y %H:%M") if quando else "agora"
        self._set_estado_acesso(
            f"{_rotulo_origem(origem)}: acesso criado em {hora}. Copie as duas chaves agora e feche esta janela."
        )
        self.log_event(f"Acesso criado para {_rotulo_origem(origem)}. As chaves aparecem so nesta janela.")

    def _revogar_acesso(self, origem: str) -> None:
        """Apaga a credencial do programa: o acesso dele para na hora, o canal fica como esta."""
        if not messagebox.askyesno(
            "Acesso de programa",
            f"Revogar tirara {_rotulo_origem(origem)} do ar: as chaves atuais passam a ser recusadas.\n\n"
            "Revogar agora?",
            parent=self._acesso_window or self.root,
        ):
            return
        resultado = self._com_credenciais(lambda cofre: cofre.revoke(origem))
        if resultado is None:
            self._set_estado_acesso("O acesso nao foi revogado: a fila da barra nao abriu.")
            return
        self._acesso_pares.pop(origem, None)
        self._remontar_quadro_de_acesso()
        self.log_event(
            f"Acesso revogado para {_rotulo_origem(origem)}. "
            "O programa precisa de um acesso novo para voltar a enviar."
            if resultado
            else f"{_rotulo_origem(origem)} ja nao tinha acesso criado."
        )

    def _copiar_acesso(self, origem: str, chave: str) -> None:
        """Leva a chave escolhida para a area de transferencia; o texto nao e gravado em arquivo."""
        texto = (self._acesso_pares.get(origem) or {}).get(chave, "")
        if not texto:
            self._set_estado_acesso("Nada para copiar ainda: crie o acesso primeiro.")
            return
        try:
            self.root.clipboard_clear()
            self.root.clipboard_append(texto)
        except tk.TclError:
            self._set_estado_acesso(
                "A area de transferencia deste computador nao respondeu. Digite a chave no programa."
            )
            return
        rotulo = "de identificacao" if chave == "token" else "de assinatura"
        self._set_estado_acesso(f"Chave {rotulo} copiada. Cole no programa da loja e feche esta janela depois.")

    def _on_sms_enabled(self) -> None:
        if self.sms_config is None:
            return
        enabled = bool(self.sms_enabled_var.get())
        self.sms_config.enabled = enabled
        self.sms_config.save()
        if enabled:
            # Se o celular estiver reservado, o aviso de que a 1.7 cedeu vem depois desta linha.
            self.log_event("Ponte de SMS ligada.")
            self._start_sms_services()
        else:
            self._stop_sms_services()
            self.log_event("Ponte de SMS desligada.")
        self._refresh_sms_ui()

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
        if self.sms_bridge is None or self.sms_config is None:
            messagebox.showinfo("Celular", "A ponte de SMS nao esta disponivel.", parent=self.root)
            return
        if not self.sms_config.enabled:
            messagebox.showinfo("Celular", "Ligue a ponte de SMS para procurar o celular.", parent=self.root)
            return
        self.sms_status_var.set("Procurando celular na rede...")
        threading.Thread(target=self._find_phone_worker, daemon=True).start()

    def _find_phone_worker(self) -> None:
        try:
            result = self.sms_bridge.refresh_phone()
        except Exception as exc:
            result = {"found": False, "error": str(exc)}
        self.ui(self._after_find_phone, result)

    def _after_find_phone(self, result: dict) -> None:
        if result.get("found"):
            self.sms_status_var.set(f"Celular encontrado em {result.get('host')}.")
        else:
            self.sms_status_var.set("Celular nao encontrado. Confira o app e a rede Wi-Fi.")
        self._refresh_sms_ui()

    def _on_show_qr(self) -> None:
        if self.sms_config is None or self.sms_server is None:
            messagebox.showinfo("Pareamento", "Ligue a ponte de SMS antes de parear o Gasparzinho.", parent=self.root)
            return
        if self._sms_qr_window is not None and self._sms_qr_window.winfo_exists():
            self._sms_qr_window.deiconify()
            self._sms_qr_window.lift()
            self._sms_qr_window.focus_force()
            self._refresh_qr_window()
            return
        window = tk.Toplevel(self.root)
        window.title("Parear celular")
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
        self._sms_qr_image_label = ttk.Label(body, text="Gerando QR...")
        self._sms_qr_image_label.pack(pady=10)
        ttk.Label(body, text="O codigo vale por 15 minutos.", style="Hint.TLabel").pack(anchor=tk.W)
        row = ttk.Frame(body)
        row.pack(fill=tk.X, pady=(8, 0))
        ttk.Button(row, text="Gerar novo QR", command=self._refresh_qr_window).pack(side=tk.LEFT)
        ttk.Button(row, text="Fechar", command=self._close_qr_window).pack(side=tk.RIGHT)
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
                self._sms_qr_image_label.configure(image="", text=f"Nao foi possivel gerar o QR:\n{exc}")

    def _close_qr_window(self) -> None:
        window, self._sms_qr_window = self._sms_qr_window, None
        self._sms_qr_image_label = None
        self._sms_qr_photo = None
        if window is not None:
            try:
                window.destroy()
            except tk.TclError:
                pass

    def _on_test_send(self) -> None:
        if self.sms_bridge is None or self.sms_config is None:
            messagebox.showinfo("Envio de teste", "A ponte de SMS nao esta disponivel.", parent=self.root)
            return
        if not self.sms_config.enabled:
            messagebox.showinfo("Envio de teste", "Ligue a ponte de SMS primeiro.", parent=self.root)
            return
        reservado = self._motivo_celular_reservado()
        if reservado:
            # O teste e da ponte 1.7, mas quem segura o celular agora e a barra 2.0:
            # enfileirar aqui era por o pedido na fila de uma ponte parada, que sai
            # sozinha quando a barra se desliga - sem ninguem ter voltado a pedir.
            self.log_event(f"Teste de SMS nao enviado: {reservado}")
            messagebox.showwarning(
                "Envio de teste",
                (
                    "O celular desta casa esta com a barra 2.0, entao este teste nao "
                    "sairia agora.\n\n"
                    'Para testar por aqui, desligue a barra no quadro "Mensagens pelo '
                    'computador (barra 2.0)" desta mesma aba.\n\n'
                    f"O que a barra informa: {reservado}"
                ),
                parent=self.root,
            )
            return
        if not self.sms_number_var.get().strip():
            # o validador da ponte devolve "numero ausente", que e palavra de programa:
            # quem esta no balcao precisa saber o que digitar e em que campo.
            self.log_event("Teste de SMS nao enviado: nenhum numero digitado.")
            messagebox.showwarning(
                "Envio de teste",
                (
                    'Digite um numero de celular no campo "Celular" antes de enviar o teste.\n\n'
                    "Nada foi enviado, e nenhum pedido entrou na fila."
                ),
                parent=self.root,
            )
            return
        try:
            job = self.sms_bridge.enqueue(self.sms_number_var.get(), self.sms_message_var.get(), manual=True)
        except (InvalidMessage, RateLimited, QueueFull) as exc:
            messagebox.showwarning("Envio de teste", str(exc), parent=self.root)
            return
        except Exception as exc:
            messagebox.showerror("Envio de teste", str(exc), parent=self.root)
            return
        self.log_event(f"Teste de SMS enfileirado ({job.id[:8]}).")
        self._refresh_sms_ui()

    def _on_sms_erase(self) -> None:
        if self.sms_bridge is None:
            return
        confirmar = messagebox.askyesno(
            "Apagar historico",
            "Apagar os envios e a trilha de auditoria de SMS deste computador?\n\n"
            "Um pedido que ja estava saindo ainda pode ser concluido pelo celular. "
            "Esta acao nao pode ser desfeita.",
            parent=self.root,
        )
        if not confirmar:
            return
        self.sms_bridge.erase_history()
        self._sms_signature = None
        self._refresh_sms_ui()

    def _on_copy_token(self) -> None:
        token = self.sms_config.api_token if self.sms_config is not None else ""
        if not token:
            return
        try:
            self.root.clipboard_clear()
            self.root.clipboard_append(token)
            self.log_event("Token da API copiado para a area de transferencia.")
        except tk.TclError as exc:
            messagebox.showerror("Token", f"Nao foi possivel copiar:\n{exc}", parent=self.root)

    def _on_rotate_token(self) -> None:
        if self.sms_config is None:
            return
        self.sms_config.rotate_api_token()
        self.sms_config.save()
        self._update_sms_api()
        self.log_event("Novo token da API gerado. Atualize o cadastro do PDV.")

    def _refresh_sms_ui(self) -> None:
        try:
            alive = self._sms_window is not None and bool(self._sms_window.winfo_exists())
        except tk.TclError:
            alive = False
        if not alive or self.sms_config is None or self.sms_bridge is None:
            return
        stats = self.sms_bridge.stats()
        phone = stats.get("phone", {})
        counts = stats.get("counts", {})
        if not self.sms_config.enabled:
            status = "Ponte de SMS desligada"
        elif phone.get("online"):
            status = f"Celular conectado - {phone.get('host') or 'rede local'}"
        elif phone.get("host"):
            status = f"Celular conhecido ({phone.get('host')}), sem resposta recente"
        else:
            status = "Celular ainda nao pareado"
        self.sms_status_var.set(status)
        details = [
            f"fila {counts.get('fila', 0)}",
            f"enviados {counts.get('enviado', 0)}",
            f"entregues {counts.get('entregue', 0)}",
            f"falhas {counts.get('falhou', 0)}",
        ]
        if self.sms_config.last_diagnostic_at:
            when = datetime.fromtimestamp(self.sms_config.last_diagnostic_at).strftime("%d/%m %H:%M")
            sms = "SMS ok" if self.sms_config.last_diagnostic_sms_ok else "SMS negado"
            battery = "bateria ok" if self.sms_config.last_diagnostic_battery_ok else "bateria otimizada"
            details.insert(0, f"pareado {when} ({sms}, {battery})")
        crypto = stats.get("e2e", {})
        if crypto.get("required"):
            if crypto.get("phone_key"):
                details.append(f"cifrado ponta a ponta ({str(crypto.get('fingerprint', ''))[:8]})")
            else:
                details.append("sem chave do celular")
        self.sms_detail_var.set(" - ".join(details))
        self._update_sms_api()
        recent = self.sms_bridge.store.recent(8)
        signature = tuple((job.id, job.status, job.updated_at) for job in recent)
        if signature != self._sms_signature:
            self._sms_signature = signature
            lines = []
            for job in recent:
                when = datetime.fromtimestamp(job.updated_at).strftime("%d/%m %H:%M")
                if job.status == "entregue":
                    mark = "ok"
                elif job.status == "falhou":
                    mark = "!"
                elif job.confirmed:
                    mark = "+"
                else:
                    mark = " "
                destino = job.recipient_tag[:8] if job.recipient_tag else "--------"
                rotulo = job.template or job.actor or ""
                lines.append(f"{when} {job.status:<9}{mark} #{destino:<8} {rotulo}")
            self._set_sms_text(lines)

    def _set_sms_text(self, lines: list[str]) -> None:
        try:
            self.sms_text.configure(state=tk.NORMAL)
            self.sms_text.delete("1.0", tk.END)
            self.sms_text.insert(tk.END, "\n".join(lines) if lines else "Nenhum envio registrado.")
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
                "Intervalo invalido",
                f"Informe um numero entre {MIN_INTERVAL} e {MAX_INTERVAL} segundos.",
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
            messagebox.showerror("Inicializacao automatica", error, parent=self.root)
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
            self.overlay_button.configure(text="Tirar o Gaspar da tela")
        else:
            self.overlay_button.configure(text="Trazer o Gaspar de volta")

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
                    "Nada para simular",
                    "Ative ao menos o movimento do mouse ou uma tecla de atividade.",
                    parent=self.root,
                )
                return
            self.engine.start()
        self._set_status()

    def _set_status(self) -> None:
        running = self.engine.is_running
        self.sim_var.set("Ativa" if running else "Parada")
        self.sim_label.configure(style="StatusOn.TLabel" if running else "StatusOff.TLabel")
        self.action_button.configure(text="Desativar" if running else "Ativar")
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
            botao.configure(text="Restaurar" if self._esta_maximizada() else "Maximizar")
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
        window.title("Gaspar - Registros")
        _dimensao_de_tela(window, 640, 420, piso=(520, 320))
        window.transient(self.root)
        window.protocol("WM_DELETE_WINDOW", self._close_logs_window)
        self._logs_window = window

        outer = ttk.Frame(window, padding=10)
        outer.pack(fill=tk.BOTH, expand=True)
        notebook = ttk.Notebook(outer)
        notebook.pack(fill=tk.BOTH, expand=True)
        self.events_text = self._make_log_tab(notebook, "Eventos")
        self.system_text = self._make_log_tab(notebook, "Sistema")
        for line in self._events_backlog:
            self._append(self.events_text, line)
        for line in self._system_backlog:
            self._append(self.system_text, line)

        actions = ttk.Frame(outer)
        actions.pack(fill=tk.X, pady=(8, 0))
        ttk.Button(actions, text="Abrir pasta de dados", command=self._open_data_folder).pack(side=tk.LEFT)
        ttk.Button(actions, text="Fechar", command=self._close_logs_window).pack(side=tk.RIGHT)

    def _close_logs_window(self) -> None:
        window, self._logs_window = self._logs_window, None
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
            messagebox.showerror("Abrir logs", f"Nao foi possivel abrir a pasta:\n{exc}", parent=self.root)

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
                        "Gaspar BlackBox",
                        "O executavel do BlackBox nao foi encontrado nesta instalacao.",
                        parent=self.root,
                    )
                    return
                subprocess.Popen([str(candidate)], cwd=str(candidate.parent))
            else:
                subprocess.Popen(
                    [sys.executable, "-m", "gaspar.blackbox"],
                    cwd=str(project_root()),
                )
        except Exception as exc:
            messagebox.showerror("Gaspar BlackBox", f"Nao foi possivel abrir o BlackBox:\n{exc}", parent=self.root)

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
