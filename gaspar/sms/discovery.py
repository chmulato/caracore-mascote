# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Cara Core Informática - Christian Vladimir Uhdre Mulato

"""Procura o celular na mesma rede Wi-Fi."""

from __future__ import annotations

import ipaddress
import socket
import time
from collections.abc import Iterable

from .protocol import DISCOVER_MAGIC, DISCOVERY_PORT, parse_discovery


def _directed_broadcast(address: object, netmask: object) -> str:
    """Broadcast da sub-rede a partir do IP e da mascara do proprio adaptador."""
    try:
        texto = str(address or "").strip()
        mascara = str(netmask or "").strip()
        if not texto or not mascara:
            return ""
        rede = ipaddress.IPv4Network(f"{texto}/{mascara}", strict=False)
    except ValueError:
        return ""
    if rede.num_addresses < 4:
        return ""
    return str(rede.broadcast_address)


def _broadcast_addresses() -> set[str]:
    targets = {"255.255.255.255"}
    try:
        import psutil

        for addresses in psutil.net_if_addrs().values():
            for address in addresses:
                if address.family != socket.AF_INET:
                    continue
                texto = str(address.address or "").strip()
                if not texto or texto.startswith("127.") or texto == "0.0.0.0":
                    continue
                if address.broadcast:
                    targets.add(str(address.broadcast))
                # No Windows o adaptador Wi-Fi pode vir sem ``broadcast``; a
                # mascara continua la e da o mesmo destino (ex.: 192.168.15.255).
                derivado = _directed_broadcast(texto, getattr(address, "netmask", ""))
                if derivado:
                    targets.add(derivado)
    except Exception:
        pass
    return targets


def _unicast_hosts(hosts: Iterable[object] | None) -> set[str]:
    """Hosts salvos que valem um envio direto; loopback nunca e o celular da loja.

    So entra IPv4 literal: nome de maquina obrigaria uma consulta DNS dentro do
    laco de descoberta, e IPv6 nao fala com a ponte do celular.
    """
    alvos: set[str] = set()
    for item in hosts or ():
        texto = str(item or "").strip()
        if not texto:
            continue
        try:
            endereco = ipaddress.ip_address(texto)
        except ValueError:
            continue
        if not isinstance(endereco, ipaddress.IPv4Address):
            continue
        if endereco.is_loopback or endereco.is_unspecified or endereco.is_multicast:
            continue
        alvos.add(texto)
    return alvos


def discover(
    timeout: float = 1.6,
    port: int = DISCOVERY_PORT,
    hosts: Iterable[object] | None = None,
) -> list[tuple[str, int]]:
    """Envia o aviso de descoberta e devolve os celulares que responderam.

    ``hosts`` sao enderecos ja salvos (o ultimo celular encontrado). Eles recebem
    o aviso em unicast, alem dos broadcasts, para o celular responder mesmo numa
    rede que filtra broadcast. Broadcast global continua sempre presente.
    """
    targets = _broadcast_addresses() | _unicast_hosts(hosts)
    found: dict[str, tuple[str, int]] = {}
    deadline = time.monotonic() + max(0.4, timeout)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind(("", 0))
        sock.settimeout(0.2)
        next_send = 0.0
        while time.monotonic() < deadline:
            now = time.monotonic()
            if now >= next_send:
                for address in targets:
                    try:
                        sock.sendto(DISCOVER_MAGIC, (address, port))
                    except OSError:
                        pass
                next_send = now + 0.4
            try:
                data, _ = sock.recvfrom(512)
            except socket.timeout:
                continue
            except OSError:
                break
            parsed = parse_discovery(data)
            if parsed:
                found[parsed[0]] = parsed
    return list(found.values())
