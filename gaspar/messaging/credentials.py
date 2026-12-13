# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Cara Core Informática - Christian Vladimir Uhdre Mulato

"""Credenciais de acesso a porta unica de mensagens.

Cada aplicacao externa recebe um nome proprio e um token:

- ``cliente``: o nome curto que o lojista escolhe na tela (PDV, Agenda, Loja...);
- ``token``: apresenta quem esta pedindo. O banco guarda apenas digesto com sal,
  entao quem le o arquivo da fila nao consegue reimprimir a credencial.

A credencial e o que faz o isolamento: o cliente de um pedido vem de quem
apresentou o token, nunca do corpo da requisicao. Nao ha segredo de assinatura
nem lista de nomes conhecidos: qualquer programa entra pelo mesmo caminho.
"""

from __future__ import annotations

import hashlib
import secrets
import time
from dataclasses import dataclass

from .errors import CredentialError
from .model import validar_cliente
from .vault import Vault

TOKEN_BYTES = 32
SALT_BYTES = 16
_DIGEST_DOMAIN = b"gaspar-messaging-credential-v2"

_DDL = """
CREATE TABLE IF NOT EXISTS credentials (
    origem TEXT PRIMARY KEY,
    salt TEXT NOT NULL,
    verifier TEXT NOT NULL,
    created_at REAL NOT NULL,
    rotated_at REAL NOT NULL DEFAULT 0
);
"""


def new_token() -> str:
    return secrets.token_urlsafe(TOKEN_BYTES)


def _digest(token: str, salt: bytes) -> str:
    material = _DIGEST_DOMAIN + salt + str(token or "").encode("utf-8")
    return hashlib.sha256(material).hexdigest()


@dataclass(frozen=True)
class Credential:
    """O que o programa recebe uma unica vez, ao ganhar acesso."""

    cliente: str
    token: str

    def to_dict(self) -> dict:
        return {"cliente": self.cliente, "token": self.token}


class CredentialVault:
    """Emite, confere e gira as credenciais dentro da propria fila."""

    def __init__(self, store, vault: Vault):
        self._store = store
        self._vault = vault
        with self._store.lock, self._store.handle:
            self._store.handle.executescript(_DDL)

    def issue(self, cliente: str, *, replace: bool = True) -> Credential:
        """Cria a credencial do cliente. O token so e devolvido nesta chamada."""
        name = validar_cliente(cliente)
        token = new_token()
        salt = secrets.token_bytes(SALT_BYTES)
        now = time.time()
        with self._store.lock, self._store.handle:
            existing = self._store.handle.execute(
                "SELECT created_at FROM credentials WHERE origem = ?", (name,)
            ).fetchone()
            if existing is not None and not replace:
                raise CredentialError(f"{name} ja tem credencial; gire para trocar")
            if existing is None:
                self._store.handle.execute(
                    "INSERT INTO credentials (origem, salt, verifier, created_at, rotated_at)"
                    " VALUES (?, ?, ?, ?, 0)",
                    (name, salt.hex(), _digest(token, salt), now),
                )
            else:
                self._store.handle.execute(
                    "UPDATE credentials SET salt = ?, verifier = ?, rotated_at = ?"
                    " WHERE origem = ?",
                    (salt.hex(), _digest(token, salt), now, name),
                )
        return Credential(name, token)

    def ensure(self, cliente: str) -> tuple[Credential | None, bool]:
        """Devolve (credencial, criada_agora). Quando ja existia, a credencial vem vazia."""
        name = validar_cliente(cliente)
        if self.exists(name):
            return None, False
        return self.issue(name, replace=False), True

    def resolve(self, token: object) -> str | None:
        """Qual cliente este token representa? None quando nao serve para nenhum."""
        text = str(token or "").strip()
        if not text:
            return None
        with self._store.lock:
            rows = self._store.handle.execute(
                "SELECT origem, salt, verifier FROM credentials"
            ).fetchall()
        for row in rows:
            try:
                salt = bytes.fromhex(row["salt"])
            except ValueError:  # pragma: no cover - linha escrita por outra versao
                continue
            if secrets.compare_digest(_digest(text, salt), str(row["verifier"])):
                return str(row["origem"])
        return None

    def exists(self, cliente: str) -> bool:
        name = validar_cliente(cliente)
        with self._store.lock:
            return (
                self._store.handle.execute(
                    "SELECT 1 FROM credentials WHERE origem = ?", (name,)
                ).fetchone()
                is not None
            )

    def revoke(self, cliente: str) -> bool:
        name = validar_cliente(cliente)
        with self._store.lock, self._store.handle:
            return (
                self._store.handle.execute(
                    "DELETE FROM credentials WHERE origem = ?", (name,)
                ).rowcount
                == 1
            )

    def describe(self) -> dict[str, dict]:
        """Metadados de cada credencial. Token e digesto nunca saem daqui."""
        with self._store.lock:
            rows = self._store.handle.execute(
                "SELECT origem, created_at, rotated_at FROM credentials ORDER BY origem"
            ).fetchall()
        return {
            str(row["origem"]): {
                "emitida_em": float(row["created_at"]),
                "girada_em": float(row["rotated_at"]),
            }
            for row in rows
        }
