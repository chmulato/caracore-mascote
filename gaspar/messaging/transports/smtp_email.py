# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Cara Core Informática - Christian Vladimir Uhdre Mulato

"""E-mail de reserva: a caixa postal da loja leva o pedido ate o celular.

Quando o celular nao responde na rede local, o computador do balcao escreve o
pedido dentro da caixa postal da loja e o aplicativo Gasparzinho o le de fora,
pelo 4G, e dispara o SMS pelo chip proprio. Esta ponta so escreve: o fluxo acaba
no envio e nao ha recado de volta a esperar.

O que viaja dentro do e-mail esta cifrado e autenticado com AES-GCM
(``gaspar.sms.crypto``) usando a chave da ponte, a mesma que o celular recebeu no
pareamento. No cabecalho fica apenas o identificador da fila - um numero sem
relacao com o cliente. Senha de app e chave da ponte entram seladas pelo cofre da
fila (``vault.py``): no disco nao ha texto claro.

``health()`` nao abre conexao nenhuma. Quem prova que a caixa postal esta viva e
o ``testar_acesso()`` (entra e sai sem escrever) e o primeiro envio. Depois de uma
entrega que nao deu para confirmar, o resultado e ``incerto``: a fila nunca
reenvia sozinha, porque reenviar duplicaria o SMS do cliente.

As conexoes entram por fabrica (``smtp_factory``). O produto usa a de verdade; os
testes usam a de mentirinha e assim nenhuma linha daqui depende da internet.
"""

from __future__ import annotations

import base64
import json
import smtplib
import time
from dataclasses import dataclass
from email.message import EmailMessage
from typing import Callable

from gaspar.messaging.errors import MessagingError
from gaspar.messaging.model import (
    Message,
    normalizar_destino,
    normalizar_texto,
    validar_cliente,
)
from gaspar.messaging.transport import (
    Health,
    SmsTransportDriver,
    SubmitResult,
    accepted,
    rejected,
    unavailable,
    unknown,
)
from gaspar.messaging.vault import Vault
from gaspar.sms import crypto

#: marca no assunto: o aplicativo reconhece o recado por ela
ASSUNTO_PREFIXO = "GASPAR"

#: o unico envelope que sai daqui
TIPO_PEDIDO = "pedido"

VERSAO_ENVELOPE = 1
TIMEOUT_SEGUNDOS = 20

#: etapa em que a conversa com o servidor caiu
ETAPA_CONEXAO = "conexao"
ETAPA_LOGIN = "login"
#: recusa dita pelo servidor com codigo: ele garante que o pedido nao entrou
ETAPA_RECUSA = "recusa"
#: o pedido foi empurrado e a resposta nao voltou: pode ter entrado
ETAPA_ENTREGA = "entrega"

ConexaoFactory = Callable[..., object]


class EmailBridgeError(MessagingError):
    """A ponte de e-mail nao tem como falar com a caixa postal pedida."""


class _Queda(Exception):
    """Falha classificada pela etapa: antes da entrega nada saiu; nela, duvida."""

    def __init__(self, etapa: str, motivo: str) -> None:
        super().__init__(motivo)
        self.etapa = etapa
        self.motivo = motivo[:200]


# ------------------------------------------------------------------- envelope


def selar_envelope(chave: bytes, corpo: dict) -> str:
    """JSON -> AES-GCM -> base64 de uma linha so, para caber num corpo de texto."""
    if not chave:
        raise EmailBridgeError("a ponte de e-mail precisa de uma chave")
    payload = json.dumps(corpo, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return base64.b64encode(crypto.encrypt(chave, payload)).decode("ascii")


def abrir_envelope(chave: bytes, texto: object) -> dict:
    """O caminho inverso. Qualquer desvio vira erro: sem envelope aberto, nao ha prova."""
    compacto = "".join(str(texto or "").split())
    if not compacto:
        raise ValueError("corpo de e-mail vazio")
    bruto = base64.b64decode(compacto, validate=True)
    dados = json.loads(crypto.decrypt(chave, bruto).decode("utf-8"))
    if not isinstance(dados, dict):
        raise ValueError("envelope da ponte nao e um objeto")
    if int(dados.get("v") or 0) != VERSAO_ENVELOPE:
        raise ValueError("versao de envelope desconhecida")
    if str(dados.get("tipo") or "") != TIPO_PEDIDO:
        raise ValueError("tipo de envelope desconhecido")
    return dados


# ---------------------------------------------------------------- configuracao


def _texto(valor: object) -> str:
    return str(valor if valor is not None else "").strip()


def _porta(valor: object, padrao: int) -> int:
    try:
        numero = int(float(str(valor)))
    except (TypeError, ValueError):
        return padrao
    return numero if 1 <= numero <= 65535 else padrao


@dataclass
class EmailSettings:
    """Opcoes da ponte. O que e segredo chega aqui ja selado pelo cofre da fila."""

    enabled: bool = False
    #: endereco da caixa postal da loja (a mesma que o celular le)
    user: str = ""
    #: senha de app, selada por ``Vault.seal``
    password_sealed: str = ""
    #: chave da ponte em base64, selada por ``Vault.seal``
    bridge_key_sealed: str = ""
    from_address: str = ""
    #: para quem o pedido e escrito; por padrao, a propria caixa
    queue_address: str = ""
    message_id_domain: str = "gaspar.local"
    smtp_host: str = ""
    smtp_port: int = 465
    #: ssl (465) | starttls (587) | plano (so para tubo de teste local)
    smtp_security: str = "ssl"
    #: dados de leitura: nao sao usados aqui, vao no pareamento para o celular
    imap_host: str = ""
    imap_port: int = 993
    mailbox: str = "INBOX"

    def __post_init__(self) -> None:
        self.enabled = bool(self.enabled)
        for campo in (
            "user",
            "password_sealed",
            "bridge_key_sealed",
            "from_address",
            "queue_address",
            "message_id_domain",
            "smtp_host",
            "smtp_security",
            "imap_host",
            "mailbox",
        ):
            setattr(self, campo, _texto(getattr(self, campo)))
        self.smtp_security = (self.smtp_security or "ssl").lower()
        if self.smtp_security not in ("ssl", "starttls", "plano"):
            self.smtp_security = "ssl"
        self.smtp_port = _porta(self.smtp_port, 465)
        self.imap_port = _porta(self.imap_port, 993)

    @property
    def endereco_remetente(self) -> str:
        return self.from_address or self.user

    @property
    def endereco_fila(self) -> str:
        return self.queue_address or self.user

    def faltando(self) -> list[str]:
        """O que impede a ponte de funcionar - nomes de campo, nunca valores."""
        faltando = []
        if not self.user:
            faltando.append("conta")
        if not self.password_sealed:
            faltando.append("senha selada")
        if not self.bridge_key_sealed:
            faltando.append("chave da ponte selada")
        if not self.smtp_host:
            faltando.append("servidor de saida")
        return faltando

    def to_dict(self) -> dict:
        """Forma gravavel: os segredos continuam selados."""
        return {
            "enabled": self.enabled,
            "user": self.user,
            "password_sealed": self.password_sealed,
            "bridge_key_sealed": self.bridge_key_sealed,
            "from_address": self.from_address,
            "queue_address": self.queue_address,
            "message_id_domain": self.message_id_domain,
            "smtp_host": self.smtp_host,
            "smtp_port": self.smtp_port,
            "smtp_security": self.smtp_security,
            "imap_host": self.imap_host,
            "imap_port": self.imap_port,
            "mailbox": self.mailbox,
        }

    @classmethod
    def from_dict(cls, dados: object) -> "EmailSettings":
        itens = dados if isinstance(dados, dict) else {}
        conhecidos = {chave: valor for chave, valor in itens.items() if chave in cls.__dataclass_fields__}
        return cls(**conhecidos)


# ------------------------------------------------------------------ motorista


def _smtp_ssl(host: str, porta: int):
    return smtplib.SMTP_SSL(host, porta, timeout=TIMEOUT_SEGUNDOS)


def _smtp_plano(host: str, porta: int):
    return smtplib.SMTP(host, porta, timeout=TIMEOUT_SEGUNDOS)


class EmailBridgeDriver(SmsTransportDriver):
    """Escreve o pedido na caixa postal da loja; o celular o le e dispara o SMS."""

    name = "smtp_email"
    device_id = ""

    def __init__(
        self,
        settings: EmailSettings | None = None,
        *,
        vault: Vault | None = None,
        smtp_factory: ConexaoFactory | None = None,
        clock: Callable[[], float] = time.time,
    ) -> None:
        self.settings = settings if settings is not None else EmailSettings()
        self._vault = vault
        self._smtp_factory = smtp_factory
        self._clock = clock
        self.device_id = f"email:{self.settings.user}" if self.settings.user else "email"

    # ------------------------------------------------------------------ saude

    def health(self) -> Health:
        """Checagem local de proposito: sem abrir conexao com nada."""
        if not self.settings.enabled:
            return Health(False, "ponte de e-mail desligada na configuracao")
        faltando = self.settings.faltando()
        if faltando:
            return Health(False, "ponte de e-mail incompleta: falta " + ", ".join(faltando))
        return Health(True, "", self.device_id)

    def testar_acesso(self) -> Health:
        """Entra na caixa postal e sai: nao escreve e nao apaga recado nenhum."""
        saude = self.health()
        if not saude.available:
            return saude
        try:
            cliente = self._conectar()
        except _Queda as queda:
            return Health(False, self._razao(queda.motivo))
        except (MessagingError, ValueError, OSError) as exc:
            return Health(False, self._razao(exc))
        _fechar(cliente)
        return Health(True, "", self.device_id)

    @property
    def ligada(self) -> bool:
        return bool(self.settings.enabled) and not self.settings.faltando()

    def _senha(self) -> str:
        return self._abrir_segredo(self.settings.password_sealed, "a senha de app")

    def _chave(self) -> bytes:
        texto = self._abrir_segredo(self.settings.bridge_key_sealed, "a chave da ponte")
        return crypto.key_from_base64(texto)

    def _abrir_segredo(self, selado: str, nome: str) -> str:
        if not selado:
            raise EmailBridgeError(f"falta {nome} selada na configuracao da ponte")
        if self._vault is None:
            raise EmailBridgeError(f"o cofre da fila nao esta montado para abrir {nome}")
        return self._vault.open(selado)

    def _abertos(self) -> list[str]:
        """Os segredos desta ponte ja abertos, para sumirem de qualquer texto exibido."""
        abertos: list[str] = []
        for selado in (self.settings.password_sealed, self.settings.bridge_key_sealed):
            try:
                aberto = self._abrir_segredo(selado, "segredo")
            except (MessagingError, ValueError):
                continue
            if aberto:
                abertos.append(aberto)
        return abertos

    def _razao(self, texto: object) -> str:
        """O motivo que pode ir para a tela, para a saude e para o log: sem segredo.

        A senha (crua e em base64) e a chave da ponte (selada e aberta) saem, e o
        que nao tem como virar UTF-8 vira escape: a frase continua legivel e nunca
        derruba quem grava depois.
        """
        limpo = str(texto or "")
        segredos: list[str] = [self.settings.password_sealed, self.settings.bridge_key_sealed]
        for aberto in self._abertos():
            segredos += [aberto, base64.b64encode(aberto.encode("utf-8", "replace")).decode("ascii")]
        for segredo in segredos:
            if segredo:
                limpo = limpo.replace(segredo, "***")
        try:
            limpo.encode("utf-8")
        except UnicodeEncodeError:
            limpo = limpo.encode("utf-8", "backslashreplace").decode("ascii")
        return limpo[:200]

    # ------------------------------------------------------------------ envio

    def submit(self, message: Message) -> SubmitResult:
        saude = self.health()
        if not saude.available:
            return unavailable(saude.reason or "ponte de e-mail indisponivel")
        try:
            corpo = self._corpo_do_pedido(message)
            envelope = selar_envelope(self._chave(), corpo)
        except UnicodeEncodeError:
            # emoji escrito pela metade nao tem como virar mensagem: recusa, nao maquia
            return rejected("a mensagem tem caracteres que o celular nao aceita")
        except (MessagingError, ValueError) as exc:
            return rejected(self._razao(exc))
        try:
            mail = self._mensagem(message, envelope, corpo["origem"])
            cliente = self._conectar()
        except (MessagingError, ValueError) as exc:
            # nada foi entregue ao servidor: a fila pode tentar de novo
            return rejected(self._razao(exc))
        except _Queda as queda:
            return rejected(self._razao(queda.motivo))
        try:
            self._entregar(cliente, mail)
        except _Queda as queda:
            if queda.etapa == ETAPA_ENTREGA:
                return unknown(self._razao(queda.motivo))
            return rejected(self._razao(queda.motivo))
        finally:
            _fechar(cliente)
        return accepted("pedido gravado na caixa postal da loja", message.id)

    def _corpo_do_pedido(self, message: Message) -> dict:
        """Os mesmos porteiros do resto da barra: numero e texto validos ou nada sai."""
        origem = validar_cliente(message.cliente)
        destino = normalizar_destino(message.recipient)
        texto = normalizar_texto(message.text)
        return {
            "v": VERSAO_ENVELOPE,
            "tipo": TIPO_PEDIDO,
            "referencia": str(message.id),
            "origem": origem,
            "id_externo": str(message.external_id or ""),
            "para": destino,
            "texto": texto,
            "quando": float(message.created_at or self._clock()),
        }

    def _mensagem(self, message: Message, envelope: str, cliente: str = "") -> EmailMessage:
        """O assunto leva o cliente: e por ele que o celular organiza os pedidos."""
        mail = EmailMessage()
        mail["Subject"] = f"{ASSUNTO_PREFIXO} {cliente or message.cliente} {message.id}"
        mail["From"] = self.settings.endereco_remetente
        mail["To"] = self.settings.endereco_fila
        mail["Message-ID"] = f"<{message.id}@{self.settings.message_id_domain}>"
        mail.set_content(envelope)
        return mail

    def _conectar(self):
        """Abre, sobe para TLS e autentica. Cai com etapa de conexao ou de login."""
        senha = self._senha()
        host, porta = self.settings.smtp_host, self.settings.smtp_port
        seguranca = self.settings.smtp_security
        try:
            if self._smtp_factory is not None:
                cliente = self._smtp_factory(host, porta)
            elif seguranca == "ssl":
                cliente = _smtp_ssl(host, porta)
            else:
                cliente = _smtp_plano(host, porta)
            if seguranca == "starttls":
                cliente.starttls()  # type: ignore[attr-defined]
        except Exception as exc:
            raise _Queda(ETAPA_CONEXAO, f"nao deu para falar com o servidor de saida: {str(exc)[:150]}") from exc
        try:
            cliente.login(self.settings.user, senha)  # type: ignore[attr-defined]
        except Exception as exc:
            _fechar(cliente)
            raise _Queda(ETAPA_LOGIN, f"o servidor de saida recusou a credencial: {str(exc)[:150]}") from exc
        return cliente

    def _entregar(self, cliente, mail: EmailMessage) -> None:
        """Uma tentativa de entrega, classificada pelo que o servidor respondeu."""
        try:
            cliente.send_message(mail)  # type: ignore[attr-defined]
        except (
            smtplib.SMTPRecipientsRefused,
            smtplib.SMTPSenderRefused,
            smtplib.SMTPDataError,
            smtplib.SMTPResponseException,
        ) as exc:
            raise _Queda(ETAPA_RECUSA, f"o servidor de saida recusou o pedido: {str(exc)[:150]}") from exc
        except Exception as exc:
            # o pedido pode ter entrado sem que a resposta voltasse: duvida, nao reenvio
            raise _Queda(ETAPA_ENTREGA, f"a entrega do pedido nao deu para confirmar: {str(exc)[:150]}") from exc

    # ------------------------------------------------------------------ painel

    def describe(self) -> dict:
        base = super().describe()
        base.update(
            {
                "ligada": self.ligada,
                "conta": self.settings.user,
            }
        )
        return base

    def shutdown(self) -> None:
        """Nada fica aberto entre um envio e outro: cada envio tem conexao propria."""
        return None


# ----------------------------------------------------------------- utilidades


def _fechar(cliente) -> None:
    fechar = getattr(cliente, "quit", None) or getattr(cliente, "close", None)
    if callable(fechar):
        try:
            fechar()
        except Exception:
            pass
