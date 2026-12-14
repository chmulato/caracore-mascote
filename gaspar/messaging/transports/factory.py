# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Cara Core Informática - Christian Vladimir Uhdre Mulato

"""A fabrica que transforma o ``messaging.json`` em motoristas vivos.

A fila sabe o nome do meio escolhido para cada cliente, mas nao tem como montar
o que existe por traz do nome. Esta pagina fecha esse buraco e concentra duas
regras:

* **o que tem codigo**: os nomes que a fabrica sabe montar. Um nome sem codigo
  recusa com esse motivo em vez de um generico;
* **o que nao pode ir em claro**: a senha da caixa postal e o segredo do
  pareamento entram no arquivo selados pelo cofre da fila (``Vault.seal``).
  Achando texto aberto no bloco, o motorista nao e montado e o cliente fica
  desligado - aceitar em claro sem reclamar seria o caminho para o segredo morar
  para sempre no disco.

Nada aqui abre conexao: montar e ler ajuste e abrir selo. A rede aparece quando a
fila pede um envio. O e-mail pode ser montado como reserva do celular, desde que a
caixa esteja ligada e completa.
"""

from __future__ import annotations

from typing import Callable

from gaspar.messaging.errors import MessagingError, StorageError
from gaspar.messaging.transport import SmsTransportDriver
from gaspar.messaging.vault import Vault

from ..config import _as_bool
from .android_lan import NOME_MOTORISTA as NOME_ANDROID_LAN
from .android_lan import AndroidLanTransportDriver, LanSettings
from .loopback import LoopbackTransportDriver
from .smtp_email import EmailBridgeDriver, EmailSettings

NOME_LOOPBACK = LoopbackTransportDriver.name
NOME_EMAIL = EmailBridgeDriver.name

#: nomes que a RFC ja anunciava, mas que ainda nao tem codigo para montar
MEIOS_SEM_CODIGO: dict[str, str] = {
    "usb_modem": "o motorista do modem USB ainda nao foi escrito",
}

#: campos que so podem aparecer no arquivo com o sufixo ``_sealed``
CAMPOS_EM_CLARO: dict[str, tuple[str, ...]] = {
    NOME_ANDROID_LAN: ("segredo",),
    NOME_EMAIL: ("password", "bridge_key"),
}

#: motorista -> {campo selado no arquivo -> campo aberto no objeto em memoria}
CAMPOS_SELADOS: dict[str, dict[str, str]] = {
    NOME_ANDROID_LAN: {"segredo_sealed": "segredo"},
}

#: o que a fabrica monta, em ordem para caber em uma frase de ajuda
NOMES_MONTAVEIS: tuple[str, ...] = (NOME_ANDROID_LAN, NOME_LOOPBACK, NOME_EMAIL)


class MotoristaNaoMontavel(MessagingError):
    """O bloco do arquivo nao da para montar o motorista - e o motivo e dito."""


def nomes_disponiveis() -> tuple[str, ...]:
    return NOMES_MONTAVEIS


def construir(nome: str, ajustes: object = None, *, vault: Vault | None = None) -> SmsTransportDriver:
    """Monta um motorista a partir do bloco de ajustes dele no arquivo.

    Os ajustes vem como vieram do ``messaging.json``: o que a fabrica nao conhece
    fica de fora, e o que e segredo so entra selado.
    """
    nome = str(nome or "").strip()
    corpo = ajustes if isinstance(ajustes, dict) else {}
    if nome in MEIOS_SEM_CODIGO:
        raise MotoristaNaoMontavel(MEIOS_SEM_CODIGO[nome])
    if nome == NOME_LOOPBACK:
        return _montar_loopback(corpo)
    if nome == NOME_EMAIL:
        return _montar_email(corpo, vault=vault)
    if nome == NOME_ANDROID_LAN:
        return _montar_android_lan(corpo, vault=vault)
    ajuda = ", ".join(NOMES_MONTAVEIS)
    raise MotoristaNaoMontavel(f"meio desconhecido: {nome or '(vazio)'}; sei montar {ajuda}")


def montar_registry(
    registry,
    config: object,
    *,
    vault: Vault | None = None,
    log: Callable[[str], None] | None = None,
) -> list[str]:
    """Registra todo motorista que algum cliente escolheu. Retorna os nomes montados.

    Um bloco recusado nao derruba a barra: o motorista fica de fora, o cliente que o
    escolheu fica desligado e o motivo vai para o log.
    """
    citados = {
        nome
        for nome in (getattr(config, "transports", {}) or {}).values()
        if str(nome or "").strip()
    }
    if email_fallback_autorizado(config):
        citados.add(NOME_EMAIL)
    registrados: list[str] = []
    for nome in sorted(citados):
        if nome in registry.names():
            continue
        ajustes = getattr(config, "settings_for", dict)(nome)
        try:
            registry.register(construir(nome, ajustes, vault=vault))
        except MotoristaNaoMontavel as exc:
            _logar(log, f"meio '{nome}' nao montado: {str(exc)[:220]}")
            continue
        registrados.append(nome)
    return registrados


def email_fallback_autorizado(config: object) -> bool:
    """O e-mail entra como reserva quando o bloco esta ligado e completo."""
    if not _as_bool(getattr(config, "enabled", False), False):
        return False
    ajustes = getattr(config, "settings_for", dict)(NOME_EMAIL)
    if not isinstance(ajustes, dict) or not _as_bool(ajustes.get("enabled"), False):
        return False
    return all(
        str(ajustes.get(campo) or "").strip()
        for campo in ("user", "password_sealed", "bridge_key_sealed", "smtp_host")
    )


# --------------------------------------------------------------------- internos


def _montar_loopback(corpo: dict) -> LoopbackTransportDriver:
    """Meio de bancada: grava o pedido em memoria e nao envia nada para a rua."""
    dispositivo = str(corpo.get("dispositivo") or "").strip() or "loopback-0"
    disponivel = _as_bool(corpo.get("disponivel", True), True)
    return LoopbackTransportDriver(device_id=dispositivo, available=disponivel)


def _montar_email(corpo: dict, *, vault: Vault | None) -> EmailBridgeDriver:
    recusar_segredo_em_claro(NOME_EMAIL, corpo)
    settings = EmailSettings.from_dict(corpo)
    return EmailBridgeDriver(settings, vault=vault)


def _montar_android_lan(corpo: dict, *, vault: Vault | None) -> AndroidLanTransportDriver:
    recusar_segredo_em_claro(NOME_ANDROID_LAN, corpo)
    settings = LanSettings.from_dict(_abrir_selados(NOME_ANDROID_LAN, corpo, vault))
    return AndroidLanTransportDriver(settings)


def recusar_segredo_em_claro(nome: str, corpo: dict) -> None:
    """Nada de segredo aberto no arquivo: o bloco e recusado com o campo no nome."""
    proibidos = [campo for campo in CAMPOS_EM_CLARO.get(nome, ()) if corpo.get(campo)]
    if proibidos:
        selados = ", ".join(f"{campo}_sealed" for campo in proibidos)
        raise MotoristaNaoMontavel(
            f"o bloco traz {', '.join(proibidos)} em claro; grave selado pelo cofre da fila ({selados})"
        )


def _abrir_selados(nome: str, corpo: dict, vault: Vault | None) -> dict:
    """Troca campo selado por campo aberto, so em memoria. O arquivo nao muda."""
    aberto = dict(corpo)
    for campo_selado, campo_aberto in CAMPOS_SELADOS.get(nome, {}).items():
        if campo_selado not in aberto:
            continue
        aberto[campo_aberto] = _abrir(vault, aberto.pop(campo_selado), campo_aberto)
    return aberto


def _abrir(vault: Vault | None, valor: object, campo: str) -> object:
    if vault is None:
        raise MotoristaNaoMontavel(f"{campo} esta selado, mas nao ha cofre da fila para abri-lo")
    try:
        if isinstance(valor, dict):
            return {chave: vault.open(item) for chave, item in valor.items()}
        return vault.open(str(valor or ""))
    except (StorageError, ValueError, TypeError, UnicodeDecodeError):
        # O motivo cita o campo, nunca o conteudo: quem le o log nao ve segredo.
        raise MotoristaNaoMontavel(
            f"{campo} selado nao abriu com a chave desta maquina; pareie de novo ou resele"
        )


def _logar(log: Callable[[str], None] | None, mensagem: str) -> None:
    if log is None:
        return
    try:
        log(mensagem)
    except Exception:
        pass
