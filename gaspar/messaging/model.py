# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Cara Core Informática - Christian Vladimir Uhdre Mulato

"""Modelos e validacoes do contrato de mensageria do Gaspar 2.0.

O texto fica em portugues porque e o que o lojista ve na tela. O cliente e um
codigo livre escolhido por quem integra: qualquer aplicacao externa ganha um
nome proprio na tela de acesso e usa a mesma porta. Nao existe lista de produtos
conhecidos nem frente em somente leitura - a porta e uma so e aceita todo mundo
que tiver credencial.

O fluxo e unidirecional: o Gaspar recebe o pedido, entrega ao celular e encerra.
Nao ha trilha de eventos, resposta de cliente nem comprovante de entrega.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

MIN_CLIENTE = 1
MAX_CLIENTE = 32
_CLIENTE_PADRAO = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,31}")

STATUS_FILA = "fila"
STATUS_ENVIANDO = "enviando"
STATUS_ENVIADO = "enviado"
STATUS_FALHOU = "falhou"
STATUS_INCERTO = "incerto"

STATUS: tuple[str, ...] = (
    STATUS_FILA,
    STATUS_ENVIANDO,
    STATUS_ENVIADO,
    STATUS_FALHOU,
    STATUS_INCERTO,
)

# Estados que nao se mexem mais sozinhos.
STATUS_TERMINAIS: frozenset[str] = frozenset({STATUS_ENVIADO, STATUS_FALHOU})

MAX_TEXTO = 480
MIN_DIGITOS = 10
MAX_DIGITOS = 15
MAX_ID_EXTERNO = 64
MAX_CHAVE_REPETICAO = 96

_NON_DIGITS = re.compile(r"[^0-9+]")


def validar_cliente(cliente: object) -> str:
    """Aceita qualquer nome curto de aplicacao e devolve a forma canonica.

    O nome viaja junto do pedido e e a identidade de quem integrou. Nao e uma
    chave estrangeira para uma lista interna: um programa novo passa a usar a
    barra no minuto em que recebe a credencial.
    """
    text = str(cliente or "").strip()
    if not _CLIENTE_PADRAO.fullmatch(text):
        raise ValueError(
            f"cliente invalido: use {MIN_CLIENTE} a {MAX_CLIENTE} caracteres "
            "(comece com letra ou digito; letras, digitos, ponto, hifen ou _)"
        )
    return text


def normalizar_destino(valor: object) -> str:
    """Deixa o numero no formato E.164 sem espaco nem simbolo sobrando."""
    if valor is None:
        raise ValueError("destino ausente")
    text = _NON_DIGITS.sub("", str(valor).strip())
    if not text:
        raise ValueError("destino ausente")
    prefix = "+" if text.startswith("+") else ""
    digits = text[1:] if prefix else text
    if not digits.isdigit() or not MIN_DIGITOS <= len(digits) <= MAX_DIGITOS:
        raise ValueError("destino invalido")
    return f"{prefix}{digits}"


def normalizar_texto(valor: object) -> str:
    if valor is None:
        raise ValueError("mensagem ausente")
    text = str(valor).strip()
    if not text:
        raise ValueError("mensagem ausente")
    if len(text) > MAX_TEXTO:
        raise ValueError(f"mensagem longa demais (maximo {MAX_TEXTO} caracteres)")
    return text


def normalizar_identificador(valor: object, campo: str, limite: int) -> str:
    text = str(valor or "").strip()
    if not text:
        raise ValueError(f"{campo} ausente")
    if len(text) > limite:
        raise ValueError(f"{campo} longo demais (maximo {limite} caracteres)")
    return text


def mascara_destino(numero: str) -> str:
    """Ultimos quatro digitos, o resto vira asterisco."""
    text = str(numero or "")
    digits = "".join(char for char in text if char.isdigit())
    if len(digits) <= 4:
        return "****"
    return "*" * (len(digits) - 4) + digits[-4:]


@dataclass
class Message:
    """Um pedido de envio, ja com o conteudo aberto para quem pode ler."""

    id: str
    cliente: str
    external_id: str
    idempotency_key: str
    recipient: str
    text: str
    status: str = STATUS_FILA
    motivo: str = ""
    transport: str = ""
    device_id: str = ""
    attempts: int = 0
    created_at: float = 0.0
    updated_at: float = 0.0
    sent_at: float = 0.0
    finished_at: float = 0.0
    recipient_tag: str = ""

    def to_public_dict(self) -> dict:
        """Versao para o cliente: sem numero completo e sem o texto do SMS."""
        return {
            "id_mensagem": self.id,
            "cliente": self.cliente,
            "id_externo": self.external_id,
            "status": self.status,
            "motivo": self.motivo,
            "transporte": self.transport,
            "dispositivo": self.device_id,
            "tentativas": self.attempts,
            "destino": mascara_destino(self.recipient),
            "criado_em": self.created_at,
            "atualizado_em": self.updated_at,
            "enviado_em": self.sent_at,
        }
