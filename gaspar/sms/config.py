# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Cara Core Informática - Christian Vladimir Uhdre Mulato

"""Preferencias e segredos do pareamento com o celular."""

from __future__ import annotations

import base64
import json
import os
import secrets
import threading
import time
from dataclasses import dataclass, field, fields
from pathlib import Path

from ..paths import data_dir
from . import e2e
from .protocol import COMMAND_PORT

CONFIG_FILENAME = "sms_config.json"
DEFAULT_HTTP_PORT = 8766
SETUP_TTL_SECONDS = 15 * 60
MIN_HTTP_PORT = 1024
MAX_HTTP_PORT = 65535
_SAVE_LOCK = threading.Lock()


@dataclass
class SmsConfig:
    enabled: bool = False
    http_port: int = DEFAULT_HTTP_PORT
    #: segredo do pareamento em memoria; no disco ele mora so selado
    shared_secret_b64: str = field(default="", repr=False, compare=False)
    shared_secret_sealed: str = field(default="", repr=False, compare=False)
    setup_token: str = ""
    setup_token_created: float = 0.0
    phone_host: str = ""
    phone_port: int = COMMAND_PORT
    license_token: str = ""
    command_sequence: int = 0
    e2e_required: bool = True
    phone_public_key_b64: str = ""
    phone_key_updated_at: float = 0.0
    last_diagnostic_at: float = 0.0
    last_diagnostic_sms_ok: bool = False
    last_diagnostic_battery_ok: bool = False
    last_diagnostic_message: str = ""
    path: str = field(default="", repr=False, compare=False)
    #: o que o arquivo tem e esta versao ainda nao conhece; volta igual ao regrava
    desconhecidas: dict = field(default_factory=dict, repr=False, compare=False)

    def ensure_secrets(self) -> None:
        if not self.shared_secret_b64:
            self.shared_secret_b64 = base64.b64encode(os.urandom(32)).decode("ascii")
            self._selado_de = None

    def _cofre(self):
        # importacao tardia: o cofre importa gaspar.sms.crypto, que carrega este pacote
        from ..messaging.vault import KEY_FILENAME, Vault

        base = Path(self.path).parent if self.path else data_dir()
        cache = getattr(self, "_cofre_cache", None)
        if cache is not None and cache[0] == base:
            return cache[1]
        vault = Vault.load_or_create(base / KEY_FILENAME)
        self._cofre_cache = (base, vault)
        return vault

    def phone_public_key(self) -> str:
        return str(self.phone_public_key_b64 or "").strip()

    def has_phone_key(self) -> bool:
        return e2e.is_valid_public_key_b64(self.phone_public_key())

    def set_phone_public_key(self, value: object, allow_replace: bool = False) -> bool:
        """Guarda a chave publica do celular.

        Trocar uma chave ja registrada so vale com o token de pareamento; assim
        ninguem que descubra o segredo da rede troca o celular por outro.
        """
        if not e2e.is_valid_public_key_b64(value):
            return False
        normalized = str(value).strip()
        current = self.phone_public_key()
        if current == normalized:
            return True
        if current and not allow_replace:
            return False
        self.phone_public_key_b64 = normalized
        self.phone_key_updated_at = time.time()
        return True

    def phone_key_fingerprint(self) -> str:
        return e2e.fingerprint_b64(self.phone_public_key())

    def next_command_sequence(self) -> int:
        """Contador que so avanca; o celular recusa sequencia repetida."""
        self.command_sequence = max(0, int(self.command_sequence)) + 1
        self.save()
        return self.command_sequence

    def new_setup_token(self) -> str:
        self.setup_token = secrets.token_hex(8)
        self.setup_token_created = time.time()
        return self.setup_token

    def setup_token_valid(self, token: object) -> bool:
        if not token or not self.setup_token:
            return False
        if not secrets.compare_digest(str(token).strip(), self.setup_token):
            return False
        return (time.time() - self.setup_token_created) <= SETUP_TTL_SECONDS

    def setup_payload(self, ip: str) -> str:
        """QR lido pelo app: CARACORE-SETUP|ip|porta|chave|token|licenca.

        Sem celular pareado, o segredo nasce junto com o token e vive o mesmo
        prazo: um QR fotografado numa sessao nao serve na sessao seguinte.
        """
        self.ensure_secrets()
        if not self.setup_token_valid(self.setup_token):
            self.new_setup_token()
            if not self.has_phone_key():
                self.shared_secret_b64 = base64.b64encode(os.urandom(32)).decode("ascii")
                self._selado_de = None
        address = (ip or "").strip()
        if not address:
            raise ValueError("endereco de rede indisponivel")
        return "|".join(
            (
                "CARACORE-SETUP",
                address,
                str(self.http_port),
                self.shared_secret_b64,
                self.setup_token,
                self.license_token or "",
            )
        )

    def save(self, path: Path | None = None) -> Path:
        target = Path(path or self.path or (data_dir() / CONFIG_FILENAME))
        self.path = str(target)
        target.parent.mkdir(parents=True, exist_ok=True)
        conhecidos = {
            item.name: getattr(self, item.name)
            for item in fields(self)
            if item.name not in ("path", "desconhecidas", "shared_secret_b64")
        }
        if self.shared_secret_b64:
            if (
                not self.shared_secret_sealed
                or getattr(self, "_selado_de", None) != self.shared_secret_b64
            ):
                self.shared_secret_sealed = self._cofre().seal(self.shared_secret_b64)
                self._selado_de = self.shared_secret_b64
            conhecidos["shared_secret_sealed"] = self.shared_secret_sealed
        gravado = {**(self.desconhecidas or {}), **conhecidos}
        tmp = target.with_suffix(target.suffix + ".tmp")
        with _SAVE_LOCK:
            tmp.write_text(json.dumps(gravado, ensure_ascii=False, indent=2), encoding="utf-8")
            os.replace(tmp, target)
        try:
            os.chmod(target, 0o600)
        except OSError:
            pass
        return target


def _as_bool(value: object, atual: bool) -> bool:
    """O que nao e um sim claro deixa o valor de antes."""
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        texto = value.strip().lower()
        if texto in ("1", "true", "sim", "on"):
            return True
        if texto in ("0", "false", "nao", "off", ""):
            return False
        return atual
    if isinstance(value, (int, float)):
        return bool(value)
    return atual


def _coerce(config: SmsConfig, raw: dict) -> None:
    for item in fields(SmsConfig):
        if item.name == "path" or item.name not in raw:
            continue
        value = raw[item.name]
        current = getattr(config, item.name)
        if isinstance(current, bool):
            setattr(config, item.name, _as_bool(value, current))
        elif isinstance(current, int):
            try:
                setattr(config, item.name, int(value))
            except (TypeError, ValueError):
                pass
        elif isinstance(current, float):
            try:
                setattr(config, item.name, float(value))
            except (TypeError, ValueError):
                pass
        elif isinstance(value, str):
            setattr(config, item.name, value)


def _clamp(config: SmsConfig) -> None:
    config.http_port = max(MIN_HTTP_PORT, min(MAX_HTTP_PORT, config.http_port or DEFAULT_HTTP_PORT))
    config.phone_port = max(1, min(65535, config.phone_port or COMMAND_PORT))
    config.command_sequence = max(0, config.command_sequence or 0)
    if not e2e.is_valid_public_key_b64(config.phone_public_key_b64):
        config.phone_public_key_b64 = ""
        config.phone_key_updated_at = 0.0


def load_config(path: Path | None = None) -> SmsConfig:
    target = Path(path or (data_dir() / CONFIG_FILENAME))
    config = SmsConfig(path=str(target))
    try:
        raw = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raw = {}
    if isinstance(raw, dict):
        _coerce(config, raw)
        conhecidos = {item.name for item in fields(SmsConfig)} - {"path", "desconhecidas"}
        config.desconhecidas = {
            chave: valor for chave, valor in raw.items() if chave not in conhecidos
        }
    _clamp(config)
    if config.shared_secret_b64:
        # texto aberto de versao anterior: o save abaixo sela e some do arquivo
        config._selado_de = None
    elif config.shared_secret_sealed:
        from ..messaging.errors import StorageError

        try:
            config.shared_secret_b64 = config._cofre().open(config.shared_secret_sealed)
            config._selado_de = config.shared_secret_b64
        except StorageError:
            # sem o cofre desta maquina, o pareamento antigo nao volta: o QR renova
            config.shared_secret_sealed = ""
            config._selado_de = None
    config.save(target)
    return config
