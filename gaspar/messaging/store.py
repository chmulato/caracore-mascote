# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Cara Core Informática - Christian Vladimir Uhdre Mulato

"""Fila SQLite do Gaspar 2.0: a unica dona do estado de cada pedido.

Regras que fazem o isolamento entre clientes funcionar:

- toda leitura e escrita carrega o cliente; um pedido de um programa nunca
  aparece para outro, nem pelo identificador nem pelo ``id_externo``;
- numero do cliente, texto do SMS e ``id_externo`` so existem cifrados no banco.

O fluxo e unidirecional. Nao ha trilha de eventos, caixa de respostas nem
comprovante de entrega: a fila nasce, sai e encerra. A fila da uma unica chance
automatica por pedido e trata ``incerto`` como estado que espera conferencia
humana - ela nao reenvia sozinha e nao troca de meio sozinha.
"""

from __future__ import annotations

import sqlite3
import threading
import time
import uuid
from datetime import datetime
from pathlib import Path

from .errors import InvalidRequest, QueueFull, StorageError
from .model import (
    STATUS,
    STATUS_ENVIADO,
    STATUS_ENVIANDO,
    STATUS_FALHOU,
    STATUS_FILA,
    STATUS_INCERTO,
    Message,
    normalizar_destino,
    normalizar_identificador,
    normalizar_texto,
    validar_cliente,
)
from .vault import Vault

SCHEMA_VERSION = 3
DOMAIN_EXTERNAL = "id_externo"
DOMAIN_RECIPIENT = "destino"
MAX_MOTIVO = 200

_MESSAGES_DDL = """CREATE TABLE IF NOT EXISTS messages (
    id TEXT PRIMARY KEY,
    cliente TEXT NOT NULL,
    external_id_enc TEXT NOT NULL,
    idempotency_key TEXT NOT NULL,
    recipient_enc TEXT NOT NULL,
    recipient_tag TEXT NOT NULL,
    text_enc TEXT NOT NULL,
    status TEXT NOT NULL,
    motivo TEXT NOT NULL DEFAULT '',
    transport TEXT NOT NULL DEFAULT '',
    device_id TEXT NOT NULL DEFAULT '',
    reference TEXT NOT NULL DEFAULT '',
    attempts INTEGER NOT NULL DEFAULT 0,
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL,
    sent_at REAL NOT NULL DEFAULT 0,
    finished_at REAL NOT NULL DEFAULT 0,
    UNIQUE (cliente, idempotency_key)
)"""

#: colunas da fila na ordem do desenho. A migracao copia exactamente estas.
_MESSAGE_COLUMNS = (
    "id",
    "cliente",
    "external_id_enc",
    "idempotency_key",
    "recipient_enc",
    "recipient_tag",
    "text_enc",
    "status",
    "motivo",
    "transport",
    "device_id",
    "reference",
    "attempts",
    "created_at",
    "updated_at",
    "sent_at",
    "finished_at",
)

_MESSAGES_INDEXES = """CREATE INDEX IF NOT EXISTS ix_messages_claim ON messages (cliente, status, created_at);
CREATE INDEX IF NOT EXISTS ix_messages_external ON messages (cliente, external_id_enc, created_at);
CREATE INDEX IF NOT EXISTS ix_messages_recipient ON messages (recipient_tag, created_at);"""

_SCHEMA = f"""
{_MESSAGES_DDL};
{_MESSAGES_INDEXES}
"""

#: tabelas que a versao 2 usava para a volta (eventos, respostas e cursores)
_TABELAS_DO_LEGADO = ("events", "counters", "inbounds")


def _day_start(now: float | None = None) -> float:
    moment = datetime.fromtimestamp(time.time() if now is None else now).astimezone()
    return moment.replace(hour=0, minute=0, second=0, microsecond=0).timestamp()


def _motivo(texto: object) -> str:
    return str(texto or "").strip()[:MAX_MOTIVO]


def _external_plaintext(cliente: str, external_id: str) -> str:
    """O id_externo e cifrado junto com o cliente: dois programas que avisam o
    mesmo numero de venda nao podem ser ligados por quem le o arquivo da fila."""
    return f"{cliente}|{external_id}"


def _external_lido(cliente: str, blob: str, vault: Vault) -> str:
    texto = vault.reveal(blob, DOMAIN_EXTERNAL)
    prefixo = f"{cliente}|"
    return texto[len(prefixo) :] if texto.startswith(prefixo) else texto


_TEMP_TABLE = "messages__v3"


def _user_version(conn: sqlite3.Connection) -> int:
    row = conn.execute("PRAGMA user_version").fetchone()
    try:
        return int(row[0])
    except (TypeError, ValueError, IndexError):
        return 0


def _colunas_da_tabela(conn: sqlite3.Connection, tabela: str) -> list[str]:
    return [str(row["name"]) for row in conn.execute(f"PRAGMA table_info({tabela})")]


def migrar(conn: sqlite3.Connection, *, destino: int = SCHEMA_VERSION) -> dict:
    """Prepara a fila para o schema da casa sem perder nenhum pedido.

    A versao 3 corta o legado da volta: some a coluna ``delivered_at`` e somem as
    tabelas ``events``, ``counters`` e ``inbounds``. Os pedidos ja guardados sao
    copiados linha a linha; se a copia nao bater, a tabela nova cai e a antiga
    fica intacta no lugar.
    """
    atual = _user_version(conn)
    relatorio = {"de": atual, "para": destino, "reconstruiu": False, "linhas": 0}
    if atual >= destino:
        relatorio["motivo"] = "fila ja no schema atual"
        return relatorio
    colunas = _colunas_da_tabela(conn, "messages")
    if not colunas:
        relatorio["motivo"] = "fila ainda nao criada"
    else:
        origem_das_colunas: list[str] = []
        for nome in _MESSAGE_COLUMNS:
            if nome in colunas:
                origem_das_colunas.append(nome)
            elif nome == "cliente" and "origem" in colunas:
                # fila da versao 2 chamava o cliente de "origem"
                origem_das_colunas.append("origem AS cliente")
            else:
                raise StorageError("fila com colunas desconhecidas: " + nome)
        lista = ", ".join(_MESSAGE_COLUMNS)
        leitura = ", ".join(origem_das_colunas)
        antes = int(conn.execute("SELECT COUNT(*) AS n FROM messages").fetchone()["n"])
        conn.execute(f"DROP TABLE IF EXISTS {_TEMP_TABLE}")
        conn.execute(_MESSAGES_DDL.replace("messages", _TEMP_TABLE, 1))
        conn.execute(f"INSERT INTO {_TEMP_TABLE} ({lista}) SELECT {leitura} FROM messages")
        depois = int(conn.execute(f"SELECT COUNT(*) AS n FROM {_TEMP_TABLE}").fetchone()["n"])
        if depois != antes:
            conn.execute(f"DROP TABLE IF EXISTS {_TEMP_TABLE}")
            raise StorageError(
                f"migracao parou sem tocar na fila: {antes} linha(s) antes e {depois} depois"
            )
        conn.execute("DROP TABLE messages")
        conn.execute(f"ALTER TABLE {_TEMP_TABLE} RENAME TO messages")
        conn.executescript(_MESSAGES_INDEXES)
        relatorio["reconstruiu"] = True
        relatorio["linhas"] = depois
        relatorio["motivo"] = "fila sem a volta (eventos, respostas e comprovantes)"
    for tabela in _TABELAS_DO_LEGADO:
        conn.execute(f"DROP TABLE IF EXISTS {tabela}")
    return relatorio


class MessageStore:
    """Fila persistida em SQLite, com leitura e escrita sempre amarradas ao cliente."""

    def __init__(self, path: Path, vault: Vault, *, max_pending: int = 2000):
        self.path = Path(path)
        self.vault = vault
        self.max_pending = max(1, int(max_pending))
        self._lock = threading.RLock()
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self._conn = sqlite3.connect(str(self.path), check_same_thread=False)
        except sqlite3.Error as exc:
            raise StorageError("nao foi possivel abrir a fila do Gaspar") from exc
        self._conn.row_factory = sqlite3.Row
        try:
            with self._lock, self._conn:
                self._conn.execute("PRAGMA journal_mode=WAL")
                self._conn.execute("PRAGMA foreign_keys=ON")
                self.migracao = migrar(self._conn)
                self._conn.executescript(_SCHEMA)
                self._conn.execute(f"PRAGMA user_version={SCHEMA_VERSION}")
        except Exception:
            # fila que nao abriu nao pode deixar o arquivo travado na maquina da loja
            self._conn.close()
            raise

    # ------------------------------------------------------------------ util

    @property
    def handle(self) -> sqlite3.Connection:
        """Conexao da fila. Uso de dentro do pacote, sempre sob ``lock``."""
        return self._conn

    @property
    def lock(self) -> threading.RLock:
        return self._lock

    def close(self) -> None:
        with self._lock:
            try:
                self._conn.close()
            except sqlite3.Error:
                pass

    def _row_to_message(self, row: sqlite3.Row) -> Message:
        return Message(
            id=row["id"],
            cliente=row["cliente"],
            external_id=_external_lido(row["cliente"], row["external_id_enc"], self.vault),
            idempotency_key=row["idempotency_key"],
            recipient=self.vault.open(row["recipient_enc"]),
            text=self.vault.open(row["text_enc"]),
            status=row["status"],
            motivo=row["motivo"],
            transport=row["transport"],
            device_id=row["device_id"],
            attempts=int(row["attempts"] or 0),
            created_at=float(row["created_at"]),
            updated_at=float(row["updated_at"]),
            sent_at=float(row["sent_at"]),
            finished_at=float(row["finished_at"]),
            recipient_tag=row["recipient_tag"],
        )

    def _raw_message(self, message_id: str, cliente: str) -> sqlite3.Row | None:
        """A linha do pedido, vista so pelo cliente dele."""
        cursor = self._conn.execute(
            "SELECT * FROM messages WHERE id = ? AND cliente = ?", (message_id, cliente)
        )
        return cursor.fetchone()

    # ------------------------------------------------------------- escrever

    def enqueue(
        self,
        *,
        cliente: str,
        external_id: str,
        recipient: str,
        text: str,
        idempotency_key: str = "",
    ) -> tuple[Message, bool]:
        """Guarda um pedido. Devolve (pedido, criado_agora) - repeticao achata no mesmo id."""
        try:
            name = validar_cliente(cliente)
            external = normalizar_identificador(external_id, "id_externo", 64)
            number = normalizar_destino(recipient)
            body = normalizar_texto(text)
            key = str(idempotency_key or "").strip() or uuid.uuid4().hex
            key = normalizar_identificador(key, "chave_repeticao", 96)
        except ValueError as exc:
            raise InvalidRequest(str(exc)) from exc

        now = time.time()
        record = (
            uuid.uuid4().hex,
            name,
            self.vault.deterministic(_external_plaintext(name, external), DOMAIN_EXTERNAL),
            key,
            self.vault.seal(number),
            self.vault.tag(number, DOMAIN_RECIPIENT),
            self.vault.seal(body),
            STATUS_FILA,
            now,
            now,
        )
        with self._lock, self._conn:
            pending = self._conn.execute(
                "SELECT COUNT(*) AS n FROM messages WHERE cliente = ? AND status IN (?, ?)",
                (name, STATUS_FILA, STATUS_ENVIANDO),
            ).fetchone()["n"]
            if pending >= self.max_pending:
                raise QueueFull("fila cheia: resolva os pedidos pendentes antes de enviar mais")
            cursor = self._conn.execute(
                "INSERT OR IGNORE INTO messages (id, cliente, external_id_enc, idempotency_key,"
                " recipient_enc, recipient_tag, text_enc, status, created_at, updated_at)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                record,
            )
            if cursor.rowcount == 0:
                existing = self._conn.execute(
                    "SELECT * FROM messages WHERE cliente = ? AND idempotency_key = ?",
                    (name, key),
                ).fetchone()
                if existing is None:  # pragma: no cover - protecao contra banco estranho
                    raise StorageError("a fila perdeu o rastro do pedido repetido")
                return self._row_to_message(existing), False
            message_id = record[0]
        message = self.get(name, message_id)
        if message is None:  # pragma: no cover - recem-inserido
            raise StorageError("o pedido nao ficou guardado na fila")
        return message, True

    def claim_next(self, cliente: str) -> Message | None:
        """Pega o pedido mais antigo na fila daquele cliente e marca como em envio."""
        name = validar_cliente(cliente)
        now = time.time()
        with self._lock, self._conn:
            row = self._conn.execute(
                "SELECT id FROM messages WHERE cliente = ? AND status = ?"
                " ORDER BY created_at, id LIMIT 1",
                (name, STATUS_FILA),
            ).fetchone()
            if row is None:
                return None
            updated = self._conn.execute(
                "UPDATE messages SET status = ?, attempts = attempts + 1, updated_at = ?"
                " WHERE id = ? AND status = ?",
                (STATUS_ENVIANDO, now, row["id"], STATUS_FILA),
            )
            if updated.rowcount != 1:  # pragma: no cover - so com concorrencia externa
                return None
        return self.get(name, row["id"])

    def mark(
        self,
        message_id: str,
        status: str,
        *,
        cliente: str,
        motivo: str = "",
        transport: str = "",
        device_id: str = "",
        reference: str = "",
    ) -> Message | None:
        """Muda o estado do pedido. O pedido de outro cliente e invisivel aqui."""
        if status not in STATUS:
            raise InvalidRequest(f"estado desconhecido: {status}")
        name = validar_cliente(cliente)
        with self._lock, self._conn:
            row = self._raw_message(message_id, name)
            if row is None:
                return None
            now = time.time()
            changes: dict[str, object] = {
                "status": status,
                "motivo": _motivo(motivo),
                "updated_at": now,
            }
            if transport:
                changes["transport"] = transport
            if device_id:
                changes["device_id"] = device_id
            if reference:
                changes["reference"] = reference
            if status == STATUS_ENVIADO and not row["sent_at"]:
                changes["sent_at"] = now
            if status in (STATUS_FALHOU, STATUS_INCERTO):
                changes["finished_at"] = now
            assignments = ", ".join(f"{column} = ?" for column in changes)
            self._conn.execute(
                f"UPDATE messages SET {assignments} WHERE id = ? AND cliente = ?",
                (*changes.values(), message_id, name),
            )
            fresh = self._raw_message(message_id, name)
        return None if fresh is None else self._row_to_message(fresh)

    def reconcile_after_restart(self) -> int:
        """Abre o que ficou travado em 'enviando' e devolve para conferencia humana.

        Na volta de um corte de energia o Gaspar nao sabe se o SMS saiu. Reenviar
        duplica mensagem e cobranca, entao o pedido vira 'incerto'.
        """
        with self._lock, self._conn:
            rows = self._conn.execute(
                "SELECT id, cliente FROM messages WHERE status = ?", (STATUS_ENVIANDO,)
            ).fetchall()
            for row in rows:
                self.mark(
                    row["id"],
                    STATUS_INCERTO,
                    cliente=row["cliente"],
                    motivo="queda antes da confirmacao",
                )
        return len(rows)

    # -------------------------------------------------------------- ler

    def get(self, cliente: str, message_id: str) -> Message | None:
        """Le o pedido so para o cliente dele: para outro programa e como se nao existisse."""
        name = validar_cliente(cliente)
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM messages WHERE id = ? AND cliente = ?", (message_id, name)
            ).fetchone()
        return None if row is None else self._row_to_message(row)

    def get_by_external(self, cliente: str, external_id: str) -> Message | None:
        name = validar_cliente(cliente)
        try:
            external = normalizar_identificador(external_id, "id_externo", 64)
        except ValueError as exc:
            raise InvalidRequest(str(exc)) from exc
        blob = self.vault.deterministic(_external_plaintext(name, external), DOMAIN_EXTERNAL)
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM messages WHERE cliente = ? AND external_id_enc = ?"
                " ORDER BY created_at DESC LIMIT 1",
                (name, blob),
            ).fetchone()
        return None if row is None else self._row_to_message(row)

    def recent(self, limit: int = 20) -> list[Message]:
        """Os pedidos mais recentes, de todos os clientes, para a tela do painel."""
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM messages ORDER BY created_at DESC LIMIT ?",
                (max(1, min(int(limit), 200)),),
            ).fetchall()
        return [self._row_to_message(row) for row in rows]

    def counts(self, cliente: str | None = None) -> dict[str, int]:
        name = validar_cliente(cliente) if cliente else None
        with self._lock:
            if name is None:
                rows = self._conn.execute("SELECT status, COUNT(*) AS n FROM messages GROUP BY status")
            else:
                rows = self._conn.execute(
                    "SELECT status, COUNT(*) AS n FROM messages WHERE cliente = ? GROUP BY status",
                    (name,),
                )
            result = dict.fromkeys(STATUS, 0)
            for row in rows:
                if row["status"] in result:
                    result[row["status"]] = int(row["n"])
            return result

    def day_count(self, cliente: str) -> int:
        """Quantos pedidos este cliente abriu desde a meia-noite dela."""
        return self._count_since(cliente, _day_start())

    def minute_count(self, cliente: str, *, now: float | None = None) -> int:
        """Quantos pedidos este cliente abriu nos ultimos 60 segundos."""
        return self._count_since(cliente, (time.time() if now is None else float(now)) - 60.0)

    def _count_since(self, cliente: str, since: float) -> int:
        name = validar_cliente(cliente)
        with self._lock:
            row = self._conn.execute(
                "SELECT COUNT(*) AS n FROM messages WHERE cliente = ? AND created_at >= ?",
                (name, since),
            ).fetchone()
        return int(row["n"])

    def clientes_na_fila(self) -> tuple[str, ...]:
        """Os clientes que tem linha na fila hoje, em ordem de nome.

        E o que o banco diz, nao a lista do codigo: um programa novo que chegou
        pela porta aparece aqui sem ninguem precisar conhecer o nome dele.
        """
        with self._lock:
            rows = self._conn.execute("SELECT DISTINCT cliente FROM messages").fetchall()
        return tuple(sorted({str(row["cliente"]) for row in rows if row["cliente"]}))

    def clientes_pendentes(self) -> tuple[str, ...]:
        """Clientes com pedido esperando a ronda. E a lista que o despacho percorre."""
        with self._lock:
            rows = self._conn.execute(
                "SELECT DISTINCT cliente FROM messages WHERE status IN (?, ?) ORDER BY cliente",
                (STATUS_FILA, STATUS_ENVIANDO),
            ).fetchall()
        return tuple(str(row["cliente"]) for row in rows if row["cliente"])

    def cliente_da_mensagem(self, message_id: str) -> str:
        """O cliente de um pedido pelo id. O id e unico na fila, entao uma leitura basta."""
        with self._lock:
            row = self._conn.execute(
                "SELECT cliente FROM messages WHERE id = ?", (str(message_id or "").strip(),)
            ).fetchone()
        return str(row["cliente"]) if row is not None else ""

    def stats(self) -> dict:
        return {
            "por_cliente": {name: self.counts(name) for name in self.clientes_na_fila()},
            "total": self.counts(),
        }
