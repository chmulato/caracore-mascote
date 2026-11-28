"""Testes da rotina de release do canal (sem rede externa e sem chave real)."""

from __future__ import annotations

import base64
import json
import sys
import unittest
from unittest import mock

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from gaspar import updates
from tools import gaspar_channel as canal

CONFIG = {"key_id": "gaspar-teste", "tag_prefix": "gaspar-v"}
CONFIG_ASSETS = {
    **CONFIG,
    "repo": "chmulato/caracore-mascote",
    "app_id": "gaspar",
    "assets": {
        "windows-setup": "^GasparSetup-.*[.]exe$",
        "linux-deb": "^gaspar_.*_amd64[.]deb$",
    },
}
CONFIG_ANDROID = {**CONFIG_ASSETS, "android_tag_prefix": "android-v"}
APK_NOME = "pdv-sms-enviar-2.0-release.apk"
APK_SHA = "c" * 64


def chave_teste():
    privada = Ed25519PrivateKey.generate()
    return privada, privada.public_key()


def payload_teste(versao: str = "1.8.0", **campos) -> dict:
    dados = {
        "appId": "gaspar",
        "version": versao,
        "channel": "stable",
        "published_at": "2026-11-12T10:00:00Z",
        "mandatory": False,
        "min_supported": "1.7.0",
        "notes_url": "https://gaspar.caracore.com.br/",
        "releaseNotes": "Correcoes desta versao.",
        "assets": {
            "windows-setup": {
                "url": (
                    "https://github.com/chmulato/caracore-mascote/releases/download/"
                    f"gaspar-v{versao}/GasparSetup-{versao}.exe"
                ),
                "sha256": "a" * 64,
                "size": 123,
            },
            "linux-deb": {
                "url": (
                    "https://github.com/chmulato/caracore-mascote/releases/download/"
                    f"gaspar-v{versao}/gaspar_{versao}_amd64.deb"
                ),
                "sha256": "b" * 64,
                "size": 456,
            },
        },
    }
    dados.update(campos)
    return dados


def envelope(payload: dict, privada) -> bytes:
    return canal.assinar(payload, CONFIG, privada)


class ProvaTest(unittest.TestCase):
    def test_aceita_release_oficial_e_espelho_iguais(self):
        privada, publica = chave_teste()
        payload = payload_teste()
        corpo = envelope(payload, privada)
        linhas = canal.conferir_prova(
            "1.8.0", payload, CONFIG, corpo, corpo, ["1.6.0", "1.7.0"], publica
        )
        texto = "\n".join(linhas)
        self.assertIn("canal oficial: 1.8.0", texto)
        self.assertIn("espelho no gateway: mesmos bytes", texto)
        self.assertIn("1.6.0: aviso da 1.8.0 obrigatorio", texto)
        self.assertIn("1.7.0: aviso da 1.8.0 opcional", texto)
        self.assertIn("versao atual 1.8.0: sem aviso", texto)
        self.assertIn("adulterado", texto)

    def test_espelho_com_bytes_diferentes_e_recusado(self):
        privada, publica = chave_teste()
        payload = payload_teste()
        corpo = envelope(payload, privada)
        outro = envelope(payload_teste(releaseNotes="Outro texto."), privada)
        with self.assertRaises(canal.Falha) as erro:
            canal.conferir_prova(
                "1.8.0", payload, CONFIG, corpo, outro, ["1.6.0"], publica
            )
        self.assertIn("mesmos bytes", str(erro.exception))

    def test_manifesto_de_outra_release_e_recusado(self):
        privada, publica = chave_teste()
        corpo = envelope(payload_teste(), privada)
        esperado = payload_teste(assets={"windows-setup": {"url": "u", "sha256": "c" * 64}})
        with self.assertRaises(canal.Falha) as erro:
            canal.conferir_prova(
                "1.8.0", esperado, CONFIG, corpo, corpo, ["1.6.0"], publica
            )
        self.assertIn("nao corresponde a release", str(erro.exception))
        self.assertIn("assets", str(erro.exception))

    def test_canal_atrasado_pede_espera(self):
        privada, publica = chave_teste()
        corpo = envelope(payload_teste("1.7.2"), privada)
        with self.assertRaises(canal.VersaoAtrasada):
            canal.conferir_prova(
                "1.8.0", payload_teste(), CONFIG, corpo, corpo, ["1.6.0"], publica
            )

    def test_key_id_divergente_e_recusado(self):
        privada, publica = chave_teste()
        payload = payload_teste()
        corpo = envelope(payload, privada)
        with self.assertRaises(canal.Falha) as erro:
            canal.conferir_prova(
                "1.8.0", payload, {"key_id": "outra-chave"}, corpo, corpo, ["1.6.0"], publica
            )
        self.assertIn("key_id", str(erro.exception))

    def test_adulteracao_da_versao_e_recusada(self):
        privada, publica = chave_teste()
        corpo = envelope(payload_teste(), privada)
        canal.conferir_adulteracao(corpo, publica)
        envelope_adulterado = json.loads(corpo)
        payload = json.loads(base64.b64decode(envelope_adulterado["payload"]))
        payload["version"] = "9.9.9"
        envelope_adulterado["payload"] = base64.b64encode(
            json.dumps(payload, separators=(",", ":")).encode("utf-8")
        ).decode("ascii")
        with self.assertRaises(updates.FalhaAtualizacao):
            updates.verificar_envelope(json.dumps(envelope_adulterado).encode("utf-8"), publica)


class ReferenciasTest(unittest.TestCase):
    def _manifesto(self, **campos):
        privada, publica = chave_teste()
        corpo = envelope(payload_teste(**campos), privada)
        return updates.verificar_envelope(corpo, publica)

    def test_abaixo_do_minimo_e_obrigatoria(self):
        linhas = canal.conferir_referencias(self._manifesto(), ["1.6.0", "1.7.0"])
        self.assertIn("1.6.0: aviso da 1.8.0 obrigatorio", linhas[0])
        self.assertIn("1.7.0: aviso da 1.8.0 opcional", linhas[1])

    def test_corpo_marcado_obrigatorio_vale_para_todos(self):
        manifesto = self._manifesto(mandatory=True)
        linhas = canal.conferir_referencias(manifesto, ["1.6.0", "1.7.0"])
        self.assertTrue(all("obrigatorio" in linha for linha in linhas))

    def test_sem_versao_anterior_a_regra_nao_e_provada(self):
        with self.assertRaises(canal.Falha):
            canal.conferir_referencias(self._manifesto(), [])


class TagsTest(unittest.TestCase):
    def test_aceita_etiqueta_do_gaspar_e_a_antiga(self):
        self.assertEqual(canal.versao_da_tag("gaspar-v1.7.1"), "1.7.1")
        self.assertEqual(canal.versao_da_tag("v1.6.0"), "1.6.0")

    def test_recusa_etiqueta_de_outro_app(self):
        self.assertIsNone(canal.versao_da_tag("android-v1.3"))

    def test_escolhe_a_mais_nova_sem_confiar_na_ordem(self):
        escolhida = canal._mais_nova([("gaspar-v1.7.1", "1.7.1"), ("gaspar-v1.10.0", "1.10.0")])
        self.assertEqual(escolhida, ("gaspar-v1.10.0", "1.10.0"))


class AssetAndroidTest(unittest.TestCase):
    """O pacote do celular entra no mesmo manifesto sem mandar no computador."""

    GRADLE = "        versionCode 9\n        versionName '2.0'\n"
    APK = {"name": APK_NOME, "size": 2094869, "digest": f"sha256:{APK_SHA}"}

    def setUp(self):
        self.lidos = []

    def _rodar(self, assets, tag="android-v2.0", somas=None, gradle=None, marcadores=()):
        dados = {
            "tagName": tag,
            "assets": assets,
            **{marca: True for marca in marcadores},
        }

        def falso_git(argumentos):
            self.lidos.append(argumentos)
            return self.GRADLE if gradle is None else gradle

        with mock.patch.multiple(
            canal,
            release=lambda repo, alvo: dados,
            git=falso_git,
            _somas_do_sidecar=lambda repo, lista: somas or {},
        ):
            return canal.asset_android(CONFIG_ANDROID, tag)

    def test_le_as_versoes_do_commit_etiquetado_e_nao_do_disco(self):
        asset = self._rodar([self.APK])
        self.assertEqual(self.lidos, [["show", "android-v2.0:android/build.gradle"]])
        self.assertEqual(asset["version_name"], "2.0")
        self.assertEqual(asset["version_code"], 9)

    def test_o_nome_do_pacote_vem_da_ancora_do_gradle(self):
        asset = self._rodar([self.APK, {"name": "pdv-sms-enviar-2.0.aab", "size": 1909267}])
        self.assertEqual(
            asset["url"],
            "https://github.com/chmulato/caracore-mascote/releases/download/"
            f"android-v2.0/{APK_NOME}",
        )
        self.assertEqual(asset["sha256"], APK_SHA)
        self.assertEqual(asset["size"], 2094869)

    def test_a_soma_tambem_podeVir_do_sidecar(self):
        asset = self._rodar(
            [{"name": APK_NOME, "size": 10}, {"name": "SHA256SUMS.txt", "size": 3}],
            somas={APK_NOME: APK_SHA},
        )
        self.assertEqual(asset["sha256"], APK_SHA)

    def test_pacote_plantado_com_outro_nome_e_recusado(self):
        with self.assertRaises(canal.Falha) as erro:
            self._rodar([{"name": "app-release.apk", "size": 1, "digest": f"sha256:{APK_SHA}"}])
        self.assertIn("nao tem o pacote", str(erro.exception))
        self.assertIn(APK_NOME, str(erro.exception))

    def test_rascunho_e_pre_release_nao_entram_no_canal(self):
        for marca in ("isDraft", "isPrerelease"):
            with self.subTest(marca=marca), self.assertRaises(canal.Falha):
                self._rodar([self.APK], marcadores=(marca,))

    def test_etiqueta_de_outro_produto_e_recusada(self):
        with self.assertRaises(canal.Falha) as erro:
            self._rodar([self.APK], tag="gaspar-v1.7.4")
        self.assertIn("fora do padrao", str(erro.exception))
        self.assertEqual(self.lidos, [], "leu o gradle antes de conferir a etiqueta")

    def test_sem_soma_verificavel_nao_assina(self):
        with self.assertRaises(canal.Falha) as erro:
            self._rodar([{"name": APK_NOME, "size": 1}])
        self.assertIn("sem sha256 verificavel", str(erro.exception))

    def test_gradle_sem_versao_e_recusado(self):
        with self.assertRaises(canal.Falha) as erro:
            self._rodar([self.APK], gradle="defaultConfig { }\n")
        self.assertIn("versionName", str(erro.exception))

    def test_a_soma_divergente_entre_digest_e_sidecar_e_recusada(self):
        with self.assertRaises(canal.Falha) as erro:
            self._rodar([self.APK], somas={APK_NOME: "f" * 64})
        self.assertIn("diverge", str(erro.exception))


class PayloadComAndroidTest(unittest.TestCase):
    def _montar(self, android=None):
        dados = {
            "tagName": "gaspar-v1.8.0",
            "body": "Notas.",
            "publishedAt": "2026-11-28T10:00:00Z",
            "assets": [
                {"name": "GasparSetup-1.8.0.exe", "size": 123, "digest": "sha256:" + "a" * 64},
                {"name": "gaspar_1.8.0_amd64.deb", "size": 456, "digest": "sha256:" + "b" * 64},
            ],
        }
        with mock.patch.object(canal, "_somas_do_sidecar", lambda repo, assets: {}):
            return canal.montar_payload(dados, CONFIG_ASSETS, android)

    def test_sem_a_opcao_o_manifesto_e_exatamente_o_de_antes(self):
        _, payload = self._montar()
        self.assertEqual(set(payload["assets"]), {"windows-setup", "linux-deb"})

    def test_a_opcao_acrescenta_o_pacote_do_celular_sem_trocar_os_outros(self):
        apk = {"version_code": 9, "version_name": "2.0", "url": "https://x/y.apk",
               "sha256": APK_SHA, "size": 10}
        _, payload = self._montar(apk)
        self.assertEqual(set(payload["assets"]), {"windows-setup", "linux-deb", canal.ASSET_ANDROID})
        self.assertEqual(payload["assets"][canal.ASSET_ANDROID], apk)
        self.assertEqual(payload["assets"]["windows-setup"]["sha256"], "a" * 64)
        self.assertEqual(payload["version"], "1.8.0")

    def test_o_computador_ignora_um_pacote_de_celular_mais_novo(self):
        apk = {"version_code": 999, "version_name": "9.9", "url": "https://x/mas-novo.apk",
               "sha256": "e" * 64, "size": 1}
        _, payload = self._montar(apk)
        privada, publica = chave_teste()
        manifesto = updates.verificar_envelope(canal.assinar(payload, CONFIG, privada), publica)
        disponivel = updates.avaliar(manifesto, local="1.7.4")
        escolha = "windows-setup" if sys.platform == "win32" else "linux-deb"
        self.assertEqual(disponivel.url, payload["assets"][escolha]["url"])
        self.assertEqual(disponivel.sha256, payload["assets"][escolha]["sha256"])
        self.assertEqual(disponivel.versao, "1.8.0")


if __name__ == "__main__":
    unittest.main()
