# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Cara Core Informática - Christian Vladimir Uhdre Mulato

"""Erros do contrato de mensageria.

Os nomes sao genericos de proposito: quem chama a API local recebe um codigo,
nunca um numero de cliente nem o texto de um SMS.
"""

from __future__ import annotations


class MessagingError(Exception):
    """Base de todo erro desta camada."""


class InvalidRequest(MessagingError):
    """Pedido fora do formato: falta campo, campo invalido ou corpo grande."""


class QueueFull(MessagingError):
    """A fila guardada atingiu o limite configurado."""


class CredentialError(MessagingError):
    """Credencial ausente, invalida ou ja existente."""


class StorageError(MessagingError):
    """A fila SQLite nao pode ser aberta ou gravada."""
