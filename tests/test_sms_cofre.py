# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Cara Core Informática - Christian Vladimir Uhdre Mulato

"""O segredo do pareamento mora no cofre, nunca em texto aberto no arquivo.

O QR precisa entregar o segredo ao celular, e por isso ele viaja na imagem; o
que nao pode acontecer e o mesmo segredo ficar parado em claro no
``sms_config.json``. Estes casos leem o arquivo por byte e provam a migracao,
a recusa quando o cofre some e o prazo do segredo enquanto nao ha celular.
"""

from __future__ import annotations

import base64
import json
import tempfile
import unittest
from pathlib import Path

from gaspar.messaging.vault import KEY_FILENAME, Vault
from gaspar.sms import e2e
from gaspar.sms.config import SETUP_TTL_SECONDS, SmsConfig, load_config


class SegredoSeladoTeste(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.base = Path(pasta.name)
        self.alvo = self.base / "sms_config.json"

    def cofre(self) -> Vault:
        return Vault.load_or_create(self.base / KEY_FILENAME)

    def test_o_arquivo_nao_guarda_o_segredo_em_claro(self):
        config = SmsConfig(path=str(self.alvo))
        config.ensure_secrets()
        segredo = config.shared_secret_b64
        config.save()
        texto = self.alvo.read_text(encoding="utf-8")
        salvo = json.loads(texto)
        self.assertNotIn("shared_secret_b64", salvo)
        self.assertTrue(salvo["shared_secret_sealed"])
        self.assertNotIn(segredo, texto)
        self.assertEqual(segredo, self.cofre().open(salvo["shared_secret_sealed"]))
        self.assertEqual(segredo, load_config(self.alvo).shared_secret_b64)

    def test_arquivo_antigo_em_claro_e_selado_ao_reler(self):
        self.alvo.write_text(
            json.dumps({"shared_secret_b64": "segredo-da-versao-antiga", "http_port": 49111}),
            encoding="utf-8",
        )
        config = load_config(self.alvo)
        self.assertEqual("segredo-da-versao-antiga", config.shared_secret_b64)
        texto = self.alvo.read_text(encoding="utf-8")
        salvo = json.loads(texto)
        self.assertNotIn("shared_secret_b64", salvo)
        self.assertNotIn("segredo-da-versao-antiga", texto)
        self.assertEqual(49111, salvo["http_port"])
        self.assertEqual(
            "segredo-da-versao-antiga", self.cofre().open(salvo["shared_secret_sealed"])
        )

    def test_sem_o_cofre_o_segredo_antigo_nao_abre_e_o_qr_renova(self):
        config = SmsConfig(path=str(self.alvo))
        config.ensure_secrets()
        antigo = config.shared_secret_b64
        config.save()
        (self.base / KEY_FILENAME).unlink()
        relido = load_config(self.alvo)
        self.assertEqual("", relido.shared_secret_b64)
        relido.setup_payload("192.168.0.10")
        relido.save()
        self.assertNotEqual(antigo, relido.shared_secret_b64)
        salvo = json.loads(self.alvo.read_text(encoding="utf-8"))
        self.assertEqual(relido.shared_secret_b64, self.cofre().open(salvo["shared_secret_sealed"]))

    def test_o_qr_novo_renova_o_segredo_enquanto_nao_ha_celular(self):
        config = load_config(self.alvo)
        config.http_port = 8788
        primeiro = config.setup_payload("192.168.0.10").split("|")
        segundo = config.setup_payload("192.168.0.10").split("|")
        self.assertEqual(primeiro[3], segundo[3], "o QR exibido nao muda sozinho")
        self.assertEqual(primeiro[4], segundo[4])
        config.setup_token_created -= SETUP_TTL_SECONDS + 1
        terceiro = config.setup_payload("192.168.0.10").split("|")
        self.assertNotEqual(primeiro[3], terceiro[3])
        self.assertNotEqual(primeiro[4], terceiro[4])
        self.assertEqual(config.shared_secret_b64, terceiro[3])
        config.save()
        self.assertEqual(config.shared_secret_b64, load_config(self.alvo).shared_secret_b64)

    def test_celular_pareado_nao_perde_o_segredo_num_qr_novo(self):
        config = load_config(self.alvo)
        config.ensure_secrets()
        _, publica = e2e.generate_keypair()
        config.phone_public_key_b64 = base64.b64encode(publica).decode("ascii")
        anterior = config.shared_secret_b64
        config.setup_token_created -= SETUP_TTL_SECONDS + 1
        partes = config.setup_payload("192.168.0.10").split("|")
        self.assertEqual(anterior, partes[3])

    def test_ler_e_gravar_duas_vezes_nao_remexe_o_selo(self):
        config = load_config(self.alvo)
        config.ensure_secrets()
        config.save()
        primeira = self.alvo.read_bytes()
        load_config(self.alvo).save()
        self.assertEqual(primeira, self.alvo.read_bytes())


if __name__ == "__main__":
    unittest.main()
