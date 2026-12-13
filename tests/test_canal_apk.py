# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Cara Core Informática - Christian Vladimir Uhdre Mulato

"""Testes do APK Android anunciado pelo canal de atualizacao do Gaspar."""

from __future__ import annotations

import base64
import json
import unittest
from unittest.mock import patch

from tools import gaspar_channel as canal


class ArquivoAndroidRemotoTests(unittest.TestCase):
    def test_le_build_gradle_na_etiqueta_do_repositorio_android(self):
        conteudo = "versionCode 200\nversionName '2.0.0'\n"
        resposta = json.dumps(
            {
                "encoding": "base64",
                "content": base64.b64encode(conteudo.encode("utf-8")).decode("ascii"),
            }
        )
        with patch.object(canal, "gh", return_value=resposta) as gh:
            texto = canal._texto_remoto(
                "chmulato/caracore-gasparzinho", "build.gradle", "android-v2.0"
            )
        self.assertEqual(texto, conteudo)
        gh.assert_called_once_with(
            [
                "api",
                "--method",
                "GET",
                "repos/chmulato/caracore-gasparzinho/contents/build.gradle",
                "-f",
                "ref=android-v2.0",
            ]
        )

    def test_recusa_arquivo_remoto_com_codificacao_inesperada(self):
        with patch.object(canal, "gh", return_value='{"encoding":"none"}'):
            with self.assertRaisesRegex(canal.Falha, "conteudo base64"):
                canal._texto_remoto(
                    "chmulato/caracore-gasparzinho", "build.gradle", "android-v2.0"
                )

    def test_recusa_repo_do_celular_fora_do_caminho_que_o_aplicativo_aceita(self):
        """Com o repo errado o manifesto sai assinado e o celular recusa o pacote."""
        config = {
            "repo": "chmulato/caracore-mascote",
            "android_repo": "chmulato/cararore-gasparzinho",
            "android_tag_prefix": "android-v",
            "android_gradle": "build.gradle",
        }
        with patch.object(
            canal, "release", side_effect=AssertionError("nao deve consultar a release")
        ):
            with self.assertRaisesRegex(canal.Falha, "fora do caminho"):
                canal.asset_android(config, "android-v2.0")

    def test_config_do_canal_aponta_para_repos_da_casa(self):
        config = canal.ler_config()
        for campo in ("repo", "android_repo"):
            with self.subTest(campo=campo):
                self.assertTrue(str(config[campo]).startswith(canal.REPO_DA_CASA), config[campo])

    def test_monta_asset_com_a_release_e_versao_do_repo_android_separado(self):
        config = {
            "repo": "chmulato/caracore-mascote",
            "android_repo": "chmulato/caracore-gasparzinho",
            "android_tag_prefix": "android-v",
            "android_gradle": "build.gradle",
        }
        assets = [
            {
                "name": "pdv-sms-enviar-2.0.0-release.apk",
                "digest": "sha256:" + "a" * 64,
                "size": 1234,
            }
        ]
        with (
            patch.object(canal, "release", return_value={"assets": assets}) as release,
            patch.object(
                canal, "_texto_remoto", return_value="versionCode 200\nversionName '2.0.0'\n"
            ) as texto_remoto,
            patch.object(canal, "_somas_do_sidecar", return_value={}),
        ):
            resultado = canal.asset_android(config, "android-v2.0")

        release.assert_called_once_with(
            "chmulato/caracore-gasparzinho", "android-v2.0"
        )
        texto_remoto.assert_called_once_with(
            "chmulato/caracore-gasparzinho", "build.gradle", "android-v2.0"
        )
        self.assertEqual(
            resultado,
            {
                "version_code": 200,
                "version_name": "2.0.0",
                "url": (
                    "https://github.com/chmulato/caracore-gasparzinho/releases/download/"
                    "android-v2.0/pdv-sms-enviar-2.0.0-release.apk"
                ),
                "sha256": "a" * 64,
                "size": 1234,
            },
        )


if __name__ == "__main__":
    unittest.main()
