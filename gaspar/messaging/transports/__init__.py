# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Cara Core Informática - Christian Vladimir Uhdre Mulato

"""Motoristas de envio disponiveis e escolha por cliente.

Cada cliente aponta para um motorista na configuracao. Um motorista pode atender
varios clientes ao mesmo tempo, mas as filas, as cotas e as credenciais
continuam separadas.
"""

from __future__ import annotations

from gaspar.messaging.model import validar_cliente
from gaspar.messaging.transport import Health, SmsTransportDriver

from ..errors import MessagingError


class UnknownTransport(MessagingError):
    """A configuracao apontou para um motorista que nao foi registrado."""


class TransportRegistry:
    """Registro vivo dos motoristas e do que cada origem esta usando."""

    def __init__(self) -> None:
        self._drivers: dict[str, SmsTransportDriver] = {}
        self._by_origin: dict[str, str] = {}

    def register(self, driver: SmsTransportDriver) -> None:
        name = str(getattr(driver, "name", "") or "").strip()
        if not name:
            raise MessagingError("motorista sem nome")
        self._drivers[name] = driver

    def bind(self, cliente: str, transport: str) -> None:
        """Liga um cliente a um motorista. Vacuo desliga o cliente."""
        name = validar_cliente(cliente)
        chosen = str(transport or "").strip()
        if not chosen:
            self._by_origin.pop(name, None)
            return
        if chosen not in self._drivers:
            raise UnknownTransport(f"motorista desconhecido: {chosen}")
        self._by_origin[name] = chosen

    def unbind(self, cliente: str) -> None:
        self._by_origin.pop(validar_cliente(cliente), None)

    def driver_for(self, cliente: str) -> SmsTransportDriver | None:
        name = self._by_origin.get(validar_cliente(cliente))
        if not name:
            return None
        return self._drivers.get(name)

    def driver_named(self, name: str) -> SmsTransportDriver | None:
        """Localiza um motorista registrado sem mudar a escolha do cliente."""
        return self._drivers.get(str(name or "").strip())

    def names(self) -> list[str]:
        return sorted(self._drivers)

    def drivers(self) -> list[SmsTransportDriver]:
        """Todos os motoristas registrados, em ordem de nome."""
        return [self._drivers[name] for name in sorted(self._drivers)]

    def bindings(self) -> dict[str, str]:
        return dict(sorted(self._by_origin.items()))

    def clientes(self) -> tuple[str, ...]:
        """Os clientes que a barra apresenta: quem tem credencial ou meio escolhido."""
        return tuple(sorted(self._by_origin))

    def health_for(self, cliente: str) -> Health:
        """Checagem de um unico cliente. Um programa nao mexe no meio do vizinho."""
        driver = self.driver_for(cliente)
        if driver is None:
            return Health(False, "nenhum meio ativo para este cliente")
        return self._probe(driver)

    @staticmethod
    def _probe(driver: SmsTransportDriver) -> Health:
        try:
            return driver.health()
        except Exception as exc:  # o motorista nao pode derrubar a checagem
            return Health(False, "falha ao checar o meio", str(exc)[:200])

    def health(self) -> dict[str, Health]:
        """Checagem de cada cliente ligado, uma vez por motorista repetido."""

        result: dict[str, Health] = {}
        cache: dict[str, Health] = {}
        for cliente in self.clientes():
            driver = self.driver_for(cliente)
            if driver is None:
                result[cliente] = Health(False, "nenhum meio ativo para este cliente")
                continue
            cached = cache.get(driver.name)
            if cached is None:
                cached = self._probe(driver)
                cache[driver.name] = cached
            result[cliente] = cached
        return result

    def describe(self) -> dict[str, dict]:
        return {name: driver.describe() for name, driver in sorted(self._drivers.items())}

    def shutdown(self) -> None:
        for driver in self._drivers.values():
            try:
                driver.shutdown()
            except Exception:
                pass
