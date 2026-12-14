# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Cara Core Informática - Christian Vladimir Uhdre Mulato

"""Testes do lado que fala com o celular: descoberta na rede, IP local e QR."""

from __future__ import annotations

import socket
import sys
import unittest
from unittest import mock

from gaspar.sms import discovery, network, qr
from gaspar.sms.protocol import DISCOVERY_PORT


class FakeUdp:
    def __init__(self, respostas):
        self.respostas = list(respostas)
        self.envios: list[tuple[bytes, tuple[str, int]]] = []

    def setsockopt(self, *_args):
        pass

    def bind(self, *_args):
        pass

    def settimeout(self, *_args):
        pass

    def sendto(self, dados, destino):
        self.envios.append((dados, destino))

    def recvfrom(self, _tamanho):
        if self.respostas:
            item = self.respostas.pop(0)
            if isinstance(item, Exception):
                raise item
            return item, ("192.168.0.7", DISCOVERY_PORT)
        raise socket.timeout()

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False


class DiscoveryTests(unittest.TestCase):
    def test_finds_the_phone_and_asks_on_broadcast(self):
        fake = FakeUdp([b"CARACORE-APK|192.168.0.7|49998", socket.timeout()])
        with mock.patch.object(discovery.socket, "socket", return_value=fake):
            achados = discovery.discover(timeout=0.4)
        self.assertEqual(achados, [("192.168.0.7", 49998)])
        destinos = {destino[0] for _dados, destino in fake.envios}
        self.assertIn("255.255.255.255", destinos)
        self.assertTrue(all(destino[1] == DISCOVERY_PORT for _dados, destino in fake.envios))

    def test_bad_datagram_is_ignored_and_send_errors_do_not_stop(self):
        fake = FakeUdp([b"outro|1|2", OSError("sem rede")])
        with mock.patch.object(discovery.socket, "socket", return_value=fake):
            achados = discovery.discover(timeout=0.4)
        self.assertEqual(achados, [])

    def test_broadcast_addresses_always_include_the_global_one(self):
        with mock.patch.dict(sys.modules, {"psutil": None}):
            self.assertIn("255.255.255.255", discovery._broadcast_addresses())

    def test_subnet_broadcast_is_derived_when_the_adapter_has_none(self):
        class Endereco:
            family = socket.AF_INET

            def __init__(self, address, netmask, broadcast=None):
                self.address = address
                self.netmask = netmask
                self.broadcast = broadcast

        class PsutilDeMentira:
            @staticmethod
            def net_if_addrs():
                return {
                    "Wi-Fi": [
                        Endereco("192.168.15.7", "255.255.255.0"),
                        Endereco("127.0.0.1", "255.0.0.0", "127.255.255.255"),
                    ]
                }

        with mock.patch.dict(sys.modules, {"psutil": PsutilDeMentira}):
            alvos = discovery._broadcast_addresses()
        # O adaptador veio sem broadcast; a mascara ainda da o destino da sub-rede.
        self.assertIn("192.168.15.255", alvos)
        self.assertIn("255.255.255.255", alvos)
        self.assertNotIn("127.255.255.255", alvos)

    def test_the_saved_host_is_asked_by_unicast_along_with_the_broadcasts(self):
        fake = FakeUdp([socket.timeout()])
        with mock.patch.object(discovery.socket, "socket", return_value=fake):
            achados = discovery.discover(timeout=0.4, hosts=["192.168.15.22"])
        destinos = {destino[0] for _dados, destino in fake.envios}
        self.assertIn("192.168.15.22", destinos)
        self.assertIn("255.255.255.255", destinos)
        self.assertEqual(achados, [])

    def test_a_loopback_saved_host_is_never_the_phone_of_the_store(self):
        fake = FakeUdp([socket.timeout()])
        with mock.patch.object(discovery.socket, "socket", return_value=fake):
            discovery.discover(timeout=0.4, hosts=["127.0.0.1", "localhost", ""])
        destinos = {destino[0] for _dados, destino in fake.envios}
        self.assertNotIn("127.0.0.1", destinos)
        self.assertNotIn("localhost", destinos)

    def test_only_literal_ipv4_saved_hosts_are_asked(self):
        """Nome de maquina pediria DNS dentro do laco; IPv6 nao fala com o celular."""
        fake = FakeUdp([socket.timeout()])
        with mock.patch.object(discovery.socket, "socket", return_value=fake):
            discovery.discover(
                timeout=0.4,
                hosts=["celular-da-loja.local", "::1", "fe80::1", "192.168.15.9"],
            )
        destinos = {destino[0] for _dados, destino in fake.envios}
        self.assertIn("192.168.15.9", destinos)
        self.assertNotIn("celular-da-loja.local", destinos)
        self.assertNotIn("::1", destinos)
        self.assertNotIn("fe80::1", destinos)


class FakeSock:
    def __init__(self, endereco="192.168.1.5", erro=None):
        self.endereco = endereco
        self.erro = erro

    def connect(self, _alvo):
        if self.erro:
            raise self.erro

    def getsockname(self):
        return (self.endereco, 1234)

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False


class NetworkTests(unittest.TestCase):
    def test_uses_the_route_address(self):
        with mock.patch.object(network.socket, "socket", return_value=FakeSock("192.168.1.5")):
            self.assertEqual(network.lan_ip(), "192.168.1.5")

    def test_skips_loopback_and_falls_back(self):
        with mock.patch.object(network.socket, "socket", return_value=FakeSock("127.0.0.1")), mock.patch.object(
            network.socket, "gethostbyname", return_value="10.0.0.9"
        ):
            self.assertEqual(network.lan_ip(), "10.0.0.9")

    def test_connect_error_falls_back(self):
        with mock.patch.object(
            network.socket, "socket", return_value=FakeSock(erro=OSError("sem rota"))
        ), mock.patch.object(network.socket, "gethostbyname", return_value="10.0.0.9"):
            self.assertEqual(network.lan_ip(), "10.0.0.9")

    def test_no_address_at_all(self):
        with mock.patch.object(
            network.socket, "socket", return_value=FakeSock(erro=OSError("sem rota"))
        ), mock.patch.object(network.socket, "gethostbyname", side_effect=OSError("sem dns")):
            self.assertEqual(network.lan_ip(), "")


class QrTests(unittest.TestCase):
    def test_generates_an_rgb_image(self):
        imagem = qr.make_qr("CARACORE-SETUP|1|2|3|4|5")
        self.assertEqual(imagem.mode, "RGB")
        self.assertGreater(imagem.width, 0)
        self.assertGreater(imagem.height, 0)

    def test_small_box_size_is_clamped(self):
        self.assertEqual(qr.make_qr("x", box_size=0, border=0).mode, "RGB")

    def test_missing_dependency_is_explained(self):
        with mock.patch.dict(sys.modules, {"qrcode": None}):
            with self.assertRaisesRegex(RuntimeError, "qrcode"):
                qr.make_qr("x")


if __name__ == "__main__":
    unittest.main()
