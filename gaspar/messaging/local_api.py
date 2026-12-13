# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Cara Core Informática - Christian Vladimir Uhdre Mulato

"""Porta unica da barra de mensagens: HTTP em 127.0.0.1, sem bibliotecas do Gaspar.

Toda aplicacao externa entra pelo mesmo caminho. O pedido minimo e::

    {"id_externo": "venda-123", "destino": "11999998888", "mensagem": "Oi!"}

Quem esta pedindo vem da credencial (``X-Api-Token`` ou ``Bearer``), nunca do
corpo. O ``202`` significa uma coisa e so uma: o pedido ficou guardado com
seguranca. Ele nao diz que o SMS saiu - para isso existe a consulta de estado
pelo ``id_externo``.

O fluxo e unidirecional: nao ha trilha de eventos, resposta de cliente nem
comprovante de entrega para buscar.
"""

from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from .config import MAX_BODY_BYTES, MessagingConfig, is_loopback_host
from .errors import InvalidRequest, MessagingError, QueueFull, StorageError

SERVICE_NAME = "gaspar-messaging"
TOKEN_HEADER = "X-Api-Token"
MAX_REASON = 200


class MessagingApi:
    """Servidor HTTP do contrato local. Nasce parado e so abre com a barra ligada."""

    def __init__(self, service, *, host: str | None = None, port: int | None = None):
        config: MessagingConfig = service.config
        self.service = service
        self.config = config
        bind_host = config.host if host is None else str(host)
        bind_port = int(config.port if port is None else port)
        self._httpd = ThreadingHTTPServer((bind_host, bind_port), _ApiHandler)
        self._httpd.api = self
        self._httpd.daemon_threads = True
        self._thread: threading.Thread | None = None

    @property
    def port(self) -> int:
        return int(self._httpd.server_address[1])

    def start(self) -> None:
        if self._thread is not None:
            return
        self._thread = threading.Thread(
            target=self._httpd.serve_forever,
            kwargs={"poll_interval": 0.2},
            name="gaspar-messaging-http",
            daemon=True,
        )
        self._thread.start()

    def stop(self) -> None:
        if self._thread is None:
            return
        try:
            self._httpd.shutdown()
        except Exception:
            pass
        try:
            self._httpd.server_close()
        finally:
            self._thread = None

    def client_for(self, token: object) -> str | None:
        """O cliente e o que a credencial representa. None quando ela nao vale nada."""
        return self.service.credentials.resolve(token)

    def allows_local_only(self, address: object) -> bool:
        return is_loopback_host(address)


class _ApiHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "GasparMessaging/2.0"

    #: preenchido por ``_authenticate`` antes de qualquer rota usar
    _cliente: str = ""

    def log_message(self, fmt, *args) -> None:
        return

    @property
    def api(self) -> MessagingApi:
        return self.server.api

    # ---------------------------------------------------------------- sair

    def _send(self, code: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        self.end_headers()
        try:
            self.wfile.write(body)
        except OSError:
            pass
        self.close_connection = True

    def _fail(self, code: int, error: object, **extra) -> None:
        self._send(code, {"ok": False, "error": str(error)[:MAX_REASON], **extra})

    # -------------------------------------------------------------- entrada

    def _read_body(self) -> bytes | None:
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            return None
        if length <= 0 or length > MAX_BODY_BYTES:
            return None
        try:
            return self.rfile.read(length)
        except OSError:
            return None

    @staticmethod
    def _parse_json(raw: bytes) -> dict | None:
        try:
            data = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return None
        return data if isinstance(data, dict) else None

    def _token(self) -> str:
        provided = (self.headers.get(TOKEN_HEADER) or "").strip()
        if provided:
            return provided
        header = (self.headers.get("Authorization") or "").strip()
        if header.lower().startswith("bearer "):
            return header[7:].strip()
        return ""

    # ------------------------------------------------------------ autenticar

    def _authenticate(self) -> str | None:
        """Devolve o cliente da credencial, ou None depois de ja ter respondido o erro."""
        client = self.client_address[0] if self.client_address else ""
        if not self.api.allows_local_only(client):
            self._fail(403, "a porta de mensagens so aceita pedidos do proprio computador")
            return None
        cliente = self.api.client_for(self._token())
        if cliente is None:
            self._fail(401, "credencial invalida ou ausente")
            return None
        self._cliente = cliente
        return cliente

    # ---------------------------------------------------------------- GET

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        query = parse_qs(parsed.query)
        if path in ("/", "/v2"):
            self._send(200, {"ok": True, "servico": SERVICE_NAME})
            return
        if self._authenticate() is None:
            return
        if path == "/v2/health":
            self._health()
            return
        if path == "/v2/status":
            self._by_external(query)
            return
        self._fail(404, "rota desconhecida")

    def _health(self) -> None:
        service = self.api.service
        cliente = self._cliente
        meios = {}
        driver = service.registry.driver_for(cliente)
        if driver is not None:
            meios[cliente] = {"meio": driver.name, **service.registry.health_for(cliente).to_dict()}
        self._send(
            200,
            {
                "ok": True,
                "servico": SERVICE_NAME,
                "cliente": cliente,
                "ativo": bool(self.api.config.enabled),
                "porta": self.api.port,
                "meios": meios,
            },
        )

    def _by_external(self, query: dict) -> None:
        external = str((query.get("id_externo") or [""])[0])
        if not external.strip():
            self._fail(400, "informe id_externo")
            return
        try:
            message = self.api.service.store.get_by_external(self._cliente, external)
        except InvalidRequest as exc:
            self._fail(400, str(exc))
            return
        if message is None:
            self._fail(404, "pedido nao encontrado")
            return
        self._send(200, {"ok": True, "pedido": message.to_public_dict()})

    # --------------------------------------------------------------- POST

    def do_POST(self) -> None:
        path = urlparse(self.path).path.rstrip("/") or "/"
        if path not in ("/v2/mensagem", "/v2/messages"):
            self._fail(404, "rota desconhecida")
            return
        raw = self._read_body()
        if raw is None:
            self._fail(400, "corpo invalido")
            return
        if self._authenticate() is None:
            return
        body = self._parse_json(raw)
        if body is None:
            self._fail(400, "corpo invalido")
            return
        self._enqueue(body)

    def _enqueue(self, body: dict) -> None:
        service = self.api.service
        if service.store.minute_count(self._cliente) >= service.config.per_minute_limit_per_origin:
            self._fail(429, "limite por minuto deste cliente atingido: aguarde alguns segundos")
            return
        if service.store.day_count(self._cliente) >= service.config.daily_limit_per_origin:
            self._fail(429, "cota diaria deste cliente esgotada")
            return
        try:
            message, created = service.store.enqueue(
                cliente=self._cliente,
                external_id=str(body.get("id_externo") or ""),
                recipient=str(body.get("destino") or ""),
                text=str(body.get("mensagem") or ""),
                idempotency_key=str(body.get("chave_repeticao") or ""),
            )
        except InvalidRequest as exc:
            self._fail(400, str(exc))
        except QueueFull as exc:
            self._fail(507, str(exc))
        except StorageError as exc:
            self._fail(500, str(exc))
        except MessagingError as exc:  # pragma: no cover - defesa do contrato
            self._fail(400, str(exc))
        else:
            self._send(
                202,
                {
                    "ok": True,
                    "criado": created,
                    "pedido": message.to_public_dict(),
                    "aviso": "o pedido esta guardado; o estado se consulta em /v2/status",
                },
            )
