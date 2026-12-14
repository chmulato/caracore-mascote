# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Cara Core Informática - Christian Vladimir Uhdre Mulato

"""Descoberta dos servidores de e-mail a partir do endereco, sem perguntar portas.

A ordem e a mesma que Outlook e Thunderbird usam: primeiro os dominios conhecidos
(sem tocar a rede), depois o arquivo de autoconfig que o proprio provedor publica
(Autoconfig/Autodiscover por HTTPS), por ultimo o DNS do dominio (SRV e MX, se o
pacote de DNS estiver instalado). Nada foi encontrado: a area avancada continua la
para o tecnico preencher a mao.

Esta funcao nunca ve senha: recebe so o endereco. Nenhum erro de rede escapa: a
descoberta falha em silencio e a tela explica o proximo passo.
"""

from __future__ import annotations

import re
import socket
import xml.etree.ElementTree as ElementTree
from urllib.error import URLError
from urllib.request import Request, urlopen

HTTP_TIMEOUT = 3.0
DNS_TIMEOUT = 2.0
_EMAIL_RE = re.compile(r"^[^@\s]+@([^@\s]+)$")

#: o caminho feliz de cada provedor: a tela preenche os servidores por tras do nome
PRESETS: dict[str, dict[str, str]] = {
    "Gmail (Google)": {
        "smtp_host": "smtp.gmail.com",
        "smtp_port": "465",
        "smtp_security": "ssl",
        "imap_host": "imap.gmail.com",
        "imap_port": "993",
    },
    "UOL Host": {
        "smtp_host": "smtps.uhserver.com",
        "smtp_port": "465",
        "smtp_security": "ssl",
        "imap_host": "imap.uhserver.com",
        "imap_port": "993",
    },
    "Outlook / Hotmail": {
        "smtp_host": "smtp.office365.com",
        "smtp_port": "587",
        "smtp_security": "starttls",
        "imap_host": "outlook.office365.com",
        "imap_port": "993",
    },
    "Yahoo": {
        "smtp_host": "smtp.mail.yahoo.com",
        "smtp_port": "465",
        "smtp_security": "ssl",
        "imap_host": "imap.mail.yahoo.com",
        "imap_port": "993",
    },
    "iCloud (Apple)": {
        "smtp_host": "smtp.mail.me.com",
        "smtp_port": "587",
        "smtp_security": "starttls",
        "imap_host": "imap.mail.me.com",
        "imap_port": "993",
    },
    "BOL": {
        "smtp_host": "smtp.bol.com.br",
        "smtp_port": "465",
        "smtp_security": "ssl",
        "imap_host": "imap.bol.com.br",
        "imap_port": "993",
    },
    "IG": {
        "smtp_host": "smtp.mail.ig.com.br",
        "smtp_port": "465",
        "smtp_security": "ssl",
        "imap_host": "imap.mail.ig.com.br",
        "imap_port": "993",
    },
}

#: dominio do endereco -> nome do provedor conhecido
DOMINIOS: dict[str, str] = {
    "gmail.com": "Gmail (Google)",
    "googlemail.com": "Gmail (Google)",
    "google.com": "Gmail (Google)",
    "uol.com.br": "UOL Host",
    "uol.com": "UOL Host",
    "uhserver.com": "UOL Host",
    "outlook.com": "Outlook / Hotmail",
    "hotmail.com": "Outlook / Hotmail",
    "hotmail.com.br": "Outlook / Hotmail",
    "live.com": "Outlook / Hotmail",
    "live.com.br": "Outlook / Hotmail",
    "msn.com": "Outlook / Hotmail",
    "office365.com": "Outlook / Hotmail",
    "yahoo.com": "Yahoo",
    "yahoo.com.br": "Yahoo",
    "icloud.com": "iCloud (Apple)",
    "me.com": "iCloud (Apple)",
    "mac.com": "iCloud (Apple)",
    "bol.com.br": "BOL",
    "ig.com.br": "IG",
}

#: sufixo do servidor MX -> provedor (dominio proprio hospedado no provedor)
MX_PROVEDORES: dict[str, str] = {
    "uhserver.com": "UOL Host",
    "uol.com.br": "UOL Host",
    "gmail.com": "Gmail (Google)",
    "googlemail.com": "Gmail (Google)",
    "yahoo.com": "Yahoo",
    "outlook.com": "Outlook / Hotmail",
    "hotmail.com": "Outlook / Hotmail",
}

PROVEDOR_DE_FORA = "Outro provedor (preencher os servidores)"


def dominio_do_email(endereco: object) -> str:
    """O dominio depois do @, em minusculo; endereco torto devolve vazio."""
    casa = _EMAIL_RE.match(str(endereco or "").strip().lower())
    return casa.group(1) if casa else ""


def provedor_por_dominio(dominio: str) -> str:
    """O nome do provedor quando o dominio (ou subdominio) ja e conhecido."""
    texto = str(dominio or "").strip().lower().rstrip(".")
    while texto:
        nome = DOMINIOS.get(texto)
        if nome:
            return nome
        ponto = texto.find(".")
        if ponto < 0:
            return ""
        texto = texto[ponto + 1:]
    return ""


def _nome_local(tag: object) -> str:
    texto = str(tag or "")
    return texto.rsplit("}", 1)[-1].lower()


def _texto(filho) -> str:
    return str(getattr(filho, "text", "") or "").strip()


def parse_autoconfig(xml_bytes: bytes) -> dict:
    """Le o clientConfig do provedor e devolve os campos que a tela usa.

        Estranha ou sem servidor util: devolve objeto vazio, nunca estoura.
    """
    try:
        raiz = ElementTree.fromstring(xml_bytes)
    except ElementTree.ParseError:
        return {}
    if _nome_local(raiz.tag) != "clientconfig":
        return {}
    saida: dict[str, str] = {}
    entrada: dict[str, str] = {}
    rotulo = ""
    for elem in raiz.iter():
        nome = _nome_local(elem.tag)
        if nome == "emailprovider":
            rotulo = _texto(elem.find("displayName")) or str(elem.get("id") or "")
        elif nome in ("incomingserver", "outgoingserver"):
            tipo = str(elem.get("type") or "").lower()
            alvo = entrada if nome == "incomingserver" else saida
            if nome == "incomingserver" and tipo not in ("imap", ""):
                continue
            if nome == "outgoingserver" and tipo not in ("smtp", ""):
                continue
            host = porta = cifra = ""
            for filho in elem:
                chave = _nome_local(filho.tag)
                if chave == "hostname":
                    host = _texto(filho)
                elif chave == "port":
                    porta = _texto(filho)
                elif chave == "sockettype":
                    cifra = "starttls" if _texto(filho).upper() == "STARTTLS" else "ssl"
            if host:
                alvo.update({"host": host, "port": porta, "cifra": cifra})
    if not saida or not entrada.get("host"):
        return {}
    return {
        "provedor": rotulo,
        "smtp_host": saida["host"],
        "smtp_port": saida.get("port") or ("465" if saida.get("cifra") == "ssl" else "587"),
        "smtp_security": saida.get("cifra") or "ssl",
        "imap_host": entrada["host"],
        "imap_port": entrada.get("port") or "993",
    }


def _buscar_autoconfig(endereco: str, dominio: str):
    """Os tres enderecos que Outlook e Thunderbird tentam, por HTTPS apenas."""
    urls = (
        f"https://autoconfig.{dominio}/mail/config-v1.1.xml?emailaddress={endereco}",
        f"https://{dominio}/.well-known/autoconfig/mail/config-v1.1.xml",
        f"https://autodiscover.{dominio}/autodiscover/autodiscover.xml",
    )
    for url in urls:
        try:
            pedido = Request(url, headers={"User-Agent": "gaspar-config/2.0"}, method="GET")
            with urlopen(pedido, timeout=HTTP_TIMEOUT) as resposta:
                corpo = resposta.read(64 * 1024)
        except (URLError, OSError, ValueError):
            continue
        if b"<clientConfig" in corpo[:4096] or b"<clientconfig" in corpo[:4096].lower():
            achado = parse_autoconfig(corpo)
            if achado:
                return achado
    return None


def _resolver_dns():
    """O resolvedor do dnspython, ou None quando o pacote nao esta instalado."""
    try:
        from dns import resolver
    except ImportError:
        return None
    return resolver


def _srv_host_port(resolver, nome: str) -> tuple[str, int] | None:
    try:
        respostas = resolver.resolve(nome, "SRV", lifetime=DNS_TIMEOUT)
    except Exception:
        return None
    for registro in sorted(respostas, key=lambda r: int(r.priority)):
        alvo = str(registro.target).rstrip(".")
        if alvo:
            return alvo, int(registro.port)
    return None


def descobrir_srv(dominio: str) -> dict:
    """SRV do dominio: _submissions/_imaps (ssl) e, na falta, _smtp/_imap (starttls)."""
    resolver = _resolver_dns()
    if resolver is None:
        return {}
    saida = _srv_host_port(resolver, f"_submissions._tcp.{dominio}")
    entrada = _srv_host_port(resolver, f"_imaps._tcp.{dominio}")
    cifra = "ssl"
    if saida is None or entrada is None:
        saida = _srv_host_port(resolver, f"_smtp._tcp.{dominio}")
        entrada = _srv_host_port(resolver, f"_imap._tcp.{dominio}")
        cifra = "starttls"
    if saida is None or entrada is None:
        return {}
    return {
        "provedor": dominio,
        "smtp_host": saida[0],
        "smtp_port": str(saida[1]),
        "smtp_security": cifra,
        "imap_host": entrada[0],
        "imap_port": str(entrada[1]),
    }


def descobrir_mx(dominio: str) -> dict:
    """MX do dominio apontando para um provedor conhecido (dominio proprio hospedado)."""
    resolver = _resolver_dns()
    if resolver is None:
        return {}
    try:
        respostas = resolver.resolve(dominio, "MX", lifetime=DNS_TIMEOUT)
    except Exception:
        return {}
    for registro in sorted(respostas, key=lambda r: int(r.preference)):
        troca = str(registro.exchange).rstrip(".").lower()
        for sufixo, nome in MX_PROVEDORES.items():
            if troca == sufixo or troca.endswith("." + sufixo):
                return dict(PRESETS[nome], provedor=nome)
    return {}


def descobrir(endereco: object) -> dict:
    """A cadeia inteira: preset -> autoconfig -> SRV -> MX. Falha vira ``nenhuma``.

    Devolve ``{"origem": ..., "provedor": ..., "campos": {...}}``. ``campos`` so tem
    o que a tela precisa (smtp/imap, porta, cifra) e nunca tem senha nem token.
    """
    dominio = dominio_do_email(endereco)
    vazio = {"origem": "nenhuma", "provedor": "", "campos": {}}
    if not dominio:
        return vazio
    nome = provedor_por_dominio(dominio)
    if nome:
        return {"origem": "preset", "provedor": nome, "campos": dict(PRESETS[nome])}
    achado = _buscar_autoconfig(str(endereco).strip().lower(), dominio)
    if achado:
        rotulo = achado.pop("provedor", "") or dominio
        return {"origem": "autoconfig", "provedor": rotulo, "campos": achado}
    achado = descobrir_srv(dominio) or descobrir_mx(dominio)
    if achado:
        rotulo = achado.pop("provedor", "") or dominio
        return {"origem": "dns", "provedor": rotulo, "campos": achado}
    return vazio


def host_resolvivel(host: str) -> bool:
    """Um empurrao barato: o nome do servidor existe no DNS? (so diagnostico)."""
    texto = str(host or "").strip()
    if not texto:
        return False
    try:
        socket.getaddrinfo(texto, None)
    except OSError:
        return False
    return True
