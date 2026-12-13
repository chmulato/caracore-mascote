# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Cara Core Informática - Christian Vladimir Uhdre Mulato

"""Servidor de pareamento do celular: QR, diagnostico e chave publica.

E a porta que o aplicativo Gasparzinho procura para se apresentar. O lote inteiro
cabe em quatro rotas:

* ``GET /api/health``: o painel pergunta se ha celular pareado; a rota nao pede
  token, por isso so responde para o proprio computador (o celular usa o
  diagnostico e a chave);
* ``POST /api/mobile/diagnostic``: o aplicativo chega com o token do QR, entrega a
  chave publica e recebe as instrucoes da casa (inclusive o e-mail de reserva);
* ``POST /api/mobile/key``: o aplicativo entrega a chave publica em envelope
  cifrado pelo segredo do pareamento;
* ``POST /api/mobile/receipt`` e ``POST /api/mobile/confirmacao``: o fluxo e
  unidirecional, entao o que chega aqui e aceito e descartado - o aplicativo nao
  fica preso a um erro por mandar um aviso que o Gaspar 2.0 nao usa.

O pareamento e o unico momento em que um segredo chega pela rede: a chave do QR
vale 15 minutos e so serve para o diagnostico.
"""

from __future__ import annotations

import base64
import ipaddress
import json
import secrets
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

from .crypto import decrypt, key_from_base64


def endereco_local(host: object) -> bool:
    """True so para o proprio computador, inclusive IPv4 escrito como IPv6."""
    try:
        ip = ipaddress.ip_address(str(host or "").strip())
    except ValueError:
        return False
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped
    return ip.is_loopback


#: preset da casa para a caixa de reserva, repassado no pareamento
EMAIL_PRESET: dict = {
    "smtp_host": "smtps.uhserver.com",
    "smtp_port": 465,
    "smtp_security": "ssl",
    "imap_host": "imap.uhserver.com",
    "imap_port": 993,
    "mailbox": "INBOX",
}


class SmsHttpServer:
    def __init__(
        self,
        config,
        host: str = "0.0.0.0",
        port: int | None = None,
        on_diagnostic=None,
        on_log=None,
        on_pairing=None,
        email_preset: dict | None = None,
    ):
        self.config = config
        self.on_diagnostic = on_diagnostic
        self.on_log = on_log
        #: entrega ao painel o que o pareamento aprendeu (chave e endereco do celular)
        self.on_pairing = on_pairing
        self.email_preset = dict(email_preset or EMAIL_PRESET)
        bind_port = config.http_port if port is None else port
        self._httpd = ThreadingHTTPServer((host, bind_port), _Handler)
        self._httpd.app = self
        self._httpd.daemon_threads = True
        self._thread: threading.Thread | None = None

    def avisar_pareamento(self, info: dict) -> None:
        if self.on_pairing is None:
            return
        try:
            self.on_pairing(info)
        except Exception as exc:
            self.log(f"pareamento nao chegou ao painel: {str(exc)[:120]}")

    @property
    def port(self) -> int:
        return int(self._httpd.server_address[1])

    def start(self) -> None:
        if self._thread is not None:
            return
        self._thread = threading.Thread(
            target=self._httpd.serve_forever,
            kwargs={"poll_interval": 0.2},
            name="gaspar-sms-http",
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

    def log(self, message: str) -> None:
        if self.on_log is not None:
            try:
                self.on_log(message)
            except Exception:
                pass


class _Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "GasparSMS/2.0"

    def log_message(self, fmt, *args) -> None:
        return

    @property
    def app(self) -> SmsHttpServer:
        return self.server.app

    def _send(self, code: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Connection", "close")
        self.end_headers()
        try:
            self.wfile.write(body)
        except OSError:
            pass
        self.close_connection = True

    def _read_body(self) -> bytes | None:
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            return None
        if length <= 0 or length > 65536:
            return None
        try:
            return self.rfile.read(length)
        except OSError:
            return None

    @staticmethod
    def _parse_json(raw: bytes) -> dict | None:
        try:
            data = json.loads(raw.decode("utf-8"))
        except (ValueError, OSError):
            return None
        return data if isinstance(data, dict) else None

    def _body(self) -> dict | None:
        raw = self._read_body()
        return self._parse_json(raw) if raw is not None else None

    def _pairing_info(self, phone_key: str, extra: dict) -> dict:
        config = self.app.config
        info = {
            "phone_host": self.client_address[0] if self.client_address else "",
            "phone_port": int(config.phone_port),
            "shared_secret_b64": config.shared_secret_b64,
            "phone_public_key_b64": phone_key,
            "license_token": config.license_token or "",
        }
        info.update(extra)
        return info

    def do_GET(self) -> None:
        path = urlparse(self.path).path.rstrip("/") or "/"
        if path == "/api/health":
            origem = self.client_address[0] if self.client_address else ""
            if not endereco_local(origem):
                self._send(
                    403,
                    {
                        "ok": False,
                        "error": "o estado da ponte so responde no proprio computador",
                    },
                )
                return
            config = self.app.config
            self._send(
                200,
                {
                    "ok": True,
                    "paired": config.has_phone_key(),
                    "fingerprint": config.phone_key_fingerprint(),
                    "porta": self.app.port,
                },
            )
            return
        self._send(404, {"ok": False, "error": "rota desconhecida"})

    def do_POST(self) -> None:
        path = urlparse(self.path).path.rstrip("/") or "/"
        if path == "/api/mobile/diagnostic":
            self._diagnostic()
            return
        if path == "/api/mobile/key":
            self._key()
            return
        if path in ("/api/mobile/receipt", "/api/mobile/confirmacao"):
            # fluxo unidirecional: o aviso e aceito e descartado
            self._send(202, {"ok": True, "ignorado": True})
            return
        self._send(404, {"ok": False, "error": "rota desconhecida"})

    def _diagnostic(self) -> None:
        body = self._body()
        if body is None:
            self._send(400, {"ok": False, "error": "corpo invalido"})
            return
        config = self.app.config
        if not config.setup_token_valid(body.get("token")):
            self._send(403, {"ok": False, "error": "token de pareamento invalido ou expirado"})
            return
        phone_key = str(body.get("phone_public_key") or "").strip()
        if phone_key:
            if not config.set_phone_public_key(phone_key, allow_replace=True):
                self._send(400, {"ok": False, "error": "chave do celular invalida"})
                return
        elif config.e2e_required or not config.has_phone_key():
            self._send(
                400,
                {
                    "ok": False,
                    "error": "o aplicativo nao enviou a chave do celular; atualize o Gasparzinho",
                },
            )
            return
        config.last_diagnostic_at = time.time()
        config.last_diagnostic_sms_ok = bool(body.get("sms_ok"))
        config.last_diagnostic_battery_ok = bool(body.get("battery_ok"))
        config.last_diagnostic_message = str(body.get("message") or "")[:500]
        config.setup_token = ""
        config.save()
        self.app.log(
            f"Diagnostico do celular recebido; pareamento concluido com chave {config.phone_key_fingerprint()}."
        )
        if self.app.on_diagnostic is not None:
            try:
                self.app.on_diagnostic(body)
            except Exception:
                pass
        self.app.avisar_pareamento(self._pairing_info(config.phone_public_key(), {}))
        self._send(200, {"ok": True, "paired": True, "email": self.app.email_preset})

    def _key(self) -> None:
        body = self._body()
        if body is None:
            self._send(400, {"ok": False, "error": "corpo invalido"})
            return
        blob = body.get("blob")
        if not isinstance(blob, str) or not blob.strip():
            self._send(400, {"ok": False, "error": "pedido ausente"})
            return
        try:
            clear = decrypt(
                key_from_base64(self.app.config.shared_secret_b64),
                base64.b64decode(blob.strip(), validate=True),
            )
            pedido = json.loads(clear.decode("utf-8"))
        except Exception:
            self._send(400, {"ok": False, "error": "pedido invalido"})
            return
        if not isinstance(pedido, dict):
            self._send(400, {"ok": False, "error": "pedido invalido"})
            return
        config = self.app.config
        if not config.set_phone_public_key(pedido.get("phone_public_key")):
            self._send(
                409,
                {"ok": False, "error": "chave do celular ja registrada; pareie o celular de novo"},
            )
            return
        config.save()
        self.app.log(f"Chave de criptografia do celular registrada ({config.phone_key_fingerprint()}).")
        self.app.avisar_pareamento(self._pairing_info(config.phone_public_key(), {}))
        self._send(200, {"ok": True, "fingerprint": config.phone_key_fingerprint()})
