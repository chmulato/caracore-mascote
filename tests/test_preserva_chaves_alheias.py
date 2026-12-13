# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Cara Core Informática - Christian Vladimir Uhdre Mulato

"""Rollback nao pode apagar o que esta versao ainda nao sabe ler.

Os tres loaders de configuracao regravam o proprio JSON a partir dos campos do
dataclass. Se cada um descartar a chave que nao reconhece, uma maquina que recebe
uma versao nova e volta para a antiga perde o ajuste sem aviso -- e o da ponte de
SMS grava dentro do proprio ``load_config``, antes de qualquer clique.
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from gaspar.config import Settings, load_settings, save_settings
from gaspar.messaging import config as barra_config
from gaspar.sms import config as ponte_config

CHAVE_ALHEIA = "ajuste_de_versao_futura"


def _ler(target: Path) -> dict:
    return json.loads(target.read_text(encoding="utf-8"))


def _escrever(target: Path, payload: dict) -> None:
    target.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


class RodamapDaBarraTeste(unittest.TestCase):
    def test_chave_alheia_continua_apos_regravar(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "config.json"
            _escrever(target, {"interval": 120, CHAVE_ALHEIA: {"teto": 4, "ligado": True}})
            save_settings(load_settings(target), target)
            payload = _ler(target)
            self.assertEqual(payload[CHAVE_ALHEIA], {"teto": 4, "ligado": True})
            self.assertEqual(payload["interval"], 120)

    def test_arquivo_limpo_nao_ganha_campo_novo(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "config.json"
            save_settings(Settings(interval=90), target)
            self.assertNotIn("desconhecidas", _ler(target))
            self.assertEqual(_ler(target)["interval"], 90)

    def test_regravar_duas_vezes_nao_muda_uma_virgula(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "config.json"
            save_settings(load_settings(target), target)
            primeira = target.read_bytes()
            save_settings(load_settings(target), target)
            self.assertEqual(primeira, target.read_bytes())

    def test_campo_conhecido_vence_sobre_ruido_de_mesmo_nome(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "config.json"
            settings = Settings(interval=300)
            settings.desconhecidas = {"interval": 7}
            save_settings(settings, target)
            self.assertEqual(_ler(target)["interval"], 300)

    def test_arquivo_torto_continua_valendo_o_padrao(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "config.json"
            _escrever(target, {"interval": 120, CHAVE_ALHEIA: 1})
            target.write_text("[]", encoding="utf-8")
            self.assertEqual(load_settings(target), Settings())


class RodamapDaPonteTeste(unittest.TestCase):
    def test_o_proprio_load_preserva_a_chave_alheia(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "sms_config.json"
            _escrever(target, {"http_port": 49111, CHAVE_ALHEIA: ["a", 1, None]})
            ponte_config.load_config(target)
            payload = _ler(target)
            self.assertEqual(payload[CHAVE_ALHEIA], ["a", 1, None])
            self.assertEqual(payload["http_port"], 49111)

    def test_a_chave_alheia_nao_se_duplica_a_cada_gravacao(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "sms_config.json"
            config = ponte_config.load_config(target)
            config.desconhecidas = {CHAVE_ALHEIA: 1}
            config.save(target)
            primeira = target.read_bytes()
            ponte_config.load_config(target).save(target)
            self.assertEqual(primeira, target.read_bytes())
            self.assertEqual(_ler(target)[CHAVE_ALHEIA], 1)

    def test_ajuste_conhecido_continua_so_no_lugar_dele(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "sms_config.json"
            ponte_config.load_config(target)
            payload = _ler(target)
            self.assertNotIn("desconhecidas", payload)
            self.assertIn("http_port", payload)


class RodamapDaFilaTeste(unittest.TestCase):
    def test_chave_alheia_volta_para_o_arquivo(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "messaging.json"
            _escrever(target, {"port": 8767, CHAVE_ALHEIA: {"origem": "INK"}})
            barra_config.load_config(target).save(target)
            payload = _ler(target)
            self.assertEqual(payload[CHAVE_ALHEIA], {"origem": "INK"})
            self.assertEqual(payload["port"], 8767)

    def test_to_dict_limpo_nao_carrega_o_campo_novo(self):
        self.assertNotIn("desconhecidas", barra_config.MessagingConfig().to_dict())

    def test_rodamap_dos_ajustes_de_motorista(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "messaging.json"
            _escrever(
                target,
                {
                    "enabled": True,
                    "transports": {"PDV": "loopback"},
                    "transport_settings": {"smtp_email": {"host_saida": "x"}},
                    CHAVE_ALHEIA: True,
                },
            )
            barra_config.load_config(target).save(target)
            payload = _ler(target)
            self.assertTrue(payload[CHAVE_ALHEIA])
            self.assertEqual(payload["enabled"], True)
            self.assertEqual(payload["transports"], {"PDV": "loopback"})
            self.assertEqual(payload["transport_settings"], {"smtp_email": {"host_saida": "x"}})


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
