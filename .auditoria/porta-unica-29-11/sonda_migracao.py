"""Sonda de bancada: um banco da versao 1 sobrevive a abertura pela versao 2?

Fora do versionamento (.gitignore prova). Nao toca %APPDATA%: trabalha em tempfile.
"""

from __future__ import annotations

import sqlite3
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from gaspar.messaging.store import SCHEMA_VERSION, MessageStore  # noqa: E402
from gaspar.messaging.vault import Vault  # noqa: E402

_V1 = """
CREATE TABLE messages (
    id TEXT PRIMARY KEY,
    origem TEXT NOT NULL CHECK (origem IN ('PDV', 'HUB')),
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
    delivered_at REAL NOT NULL DEFAULT 0,
    finished_at REAL NOT NULL DEFAULT 0,
    UNIQUE (origem, idempotency_key)
);
CREATE INDEX ix_messages_claim ON messages (origem, status, created_at);
CREATE TABLE events (
    id INTEGER PRIMARY KEY AUTOINCREMENT, origem TEXT NOT NULL, origin_seq INTEGER NOT NULL,
    message_id TEXT NOT NULL, event TEXT NOT NULL, status TEXT NOT NULL,
    motivo TEXT NOT NULL DEFAULT '', transport TEXT NOT NULL DEFAULT '', created_at REAL NOT NULL,
    UNIQUE (origem, origin_seq)
);
CREATE TABLE counters (origem TEXT PRIMARY KEY, seq INTEGER NOT NULL DEFAULT 0);
CREATE TABLE inbounds (
    id TEXT PRIMARY KEY, transport TEXT NOT NULL, device_id TEXT NOT NULL DEFAULT '',
    sender_enc TEXT NOT NULL, sender_tag TEXT NOT NULL, text_enc TEXT NOT NULL,
    reference TEXT NOT NULL DEFAULT '', received_at REAL NOT NULL, origem TEXT NOT NULL DEFAULT '',
    message_id TEXT NOT NULL DEFAULT '', routed_at REAL NOT NULL DEFAULT 0
);
"""

LINHAS = [
    ("v1-pdv-1", "PDV", "vend-1", "chave-1", "1"),
    ("v1-pdv-2", "PDV", "vend-2", "chave-2", "0"),
    ("v1-hub-1", "HUB", "avis-9", "chave-9", "3"),
]


def criar_v1(caminho: Path) -> None:
    conn = sqlite3.connect(str(caminho))
    conn.executescript(_V1)
    conn.executemany(
        "INSERT INTO messages (id, origem, external_id_enc, idempotency_key, recipient_enc,"
        " recipient_tag, text_enc, status, attempts, created_at, updated_at)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, 'fila', ?, 1700000000, 1700000000)",
        [(i, o, e, k, "cifra-" + i, "tag-" + i, "texto-" + i, a) for i, o, e, k, a in LINHAS],
    )
    conn.execute("INSERT INTO counters (origem, seq) VALUES ('PDV', 7)")
    conn.execute("PRAGMA user_version=1")
    conn.commit()
    conn.close()


def main() -> int:
    base = Path(tempfile.mkdtemp(prefix="cc-mig-"))
    db = base / "messaging.db"
    criar_v1(db)
    vault = Vault.load_or_create(base / "messaging-vault.key")

    antes = sqlite3.connect(str(db)).execute("SELECT COUNT(*) FROM messages").fetchone()[0]
    store = MessageStore(db, vault, max_pending=50)
    depois = store.handle.execute("SELECT COUNT(*) AS n FROM messages").fetchone()["n"]
    ddl = store.handle.execute(
        "SELECT sql FROM sqlite_master WHERE name = 'messages'"
    ).fetchone()[0]
    versao = int(store.handle.execute("PRAGMA user_version").fetchone()[0])
    indices = {
        r["name"] for r in store.handle.execute("PRAGMA index_list(messages)")
    }
    ids = sorted(r["id"] for r in store.handle.execute("SELECT id FROM messages"))
    print(f"migracao: {store.migracao}")
    print(f"linhas antes={antes} depois={depois} user_version={versao}")
    print(f"indice novo? {'ix_messages_external' in indices} indices={sorted(indices)}")
    print(f"ids preservados: {ids}")
    print(f"check sumiu: {'CHECK (origem' not in ddl}")

    # origem nova entra e sai pela mesma fila
    msg, criado = store.enqueue(
        origem="INK", external_id="ag-1", recipient="+5548999998888", text="Oi", idempotency_key="k-ink"
    )
    print(f"enqueue INK criado={criado} id={msg.id[:8]} origem={msg.origem}")
    print(f"origem_da_mensagem(v1-hub-1) = {store.origem_da_mensagem('v1-hub-1')}")
    print(f"origem_da_mensagem(inexistente) = {store.origem_da_mensagem('nope')!r}")
    print(f"origens_pendentes = {store.origens_pendentes()}")
    print(f"origens_na_fila = {store.origens_na_fila()}")
    print(f"stats por_origem = {sorted(store.stats()['por_origem'])}")
    store.close()

    # reabrir nao mexe em nada
    store2 = MessageStore(db, vault, max_pending=50)
    print(f"reabertura: {store2.migracao}")
    n = store2.handle.execute("SELECT COUNT(*) AS n FROM messages").fetchone()["n"]
    print(f"linhas na reabertura = {n}")
    store2.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
