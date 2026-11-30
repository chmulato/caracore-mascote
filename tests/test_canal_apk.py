"""Pins entre o APK do canal e quem produz o manifesto.

Cada teste amarra uma string que existe em dois lugares e so se desfaz quando os
dois mudam juntos. Nada aqui abre rede nem roda Java: e leitura de arquivo, do
mesmo jeitao do AndroidManifestTests em test_sms.py.
"""

from __future__ import annotations

import base64
import json
import re
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from cryptography.hazmat.primitives import serialization

from gaspar import updates
from tools import gaspar_channel as canal

RAIZ = Path(__file__).resolve().parents[1]
NS = "{http://schemas.android.com/apk/res/android}"
PROVEDOR_DE_ARQUIVO = "androidx.core.content.FileProvider"
FONTE = RAIZ / "android" / "src" / "main" / "java" / "br" / "com" / "caracore" / "pdv" / "sms"
MANIFESTO_XML = RAIZ / "android" / "src" / "main" / "AndroidManifest.xml"
FILE_PATHS = RAIZ / "android" / "src" / "main" / "res" / "xml" / "file_paths.xml"
BUILD_GRADLE = RAIZ / "android" / "build.gradle"
CHAVE_PEM = RAIZ / "assets" / updates.CHAVE_PUBLICA_ASSET
CONFIG = RAIZ / "release" / "channel.json"

# SPKI de uma chave Ed25519: 12 bytes de cabecalho + 32 bytes de chave crua.
SPKI_ED25519 = "302a300506032b6570032100"


def _constante(classe: str, nome: str) -> str:
    """O valor literal de um ``static final String`` declarado na classe citada."""
    texto = (FONTE / f"{classe}.java").read_text(encoding="utf-8")
    achado = re.search(rf"\b{nome}\s*=\s*\"([^\"]+)\"", texto)
    if not achado:
        raise AssertionError(f"{classe}.java nao declara a string {nome}")
    return achado.group(1)


def _numero(classe: str, nome: str) -> int:
    texto = (FONTE / f"{classe}.java").read_text(encoding="utf-8")
    achado = re.search(rf"\b{nome}\s*=\s*(\d+)", texto)
    if not achado:
        raise AssertionError(f"{classe}.java nao declara o numero {nome}")
    return int(achado.group(1))


class ChavePublicaTest(unittest.TestCase):
    def test_pin_do_apk_e_a_mesma_chave_do_pem_versionado(self):
        pin = _constante("ManifestoDoCanal", "CHAVE_PUBLICA_HEX")
        publica = updates.chave_publica(CHAVE_PEM)
        self.assertIsNotNone(publica, f"chave publica ilegivel em {CHAVE_PEM}")
        crua = publica.public_bytes(
            serialization.Encoding.Raw, serialization.PublicFormat.Raw
        ).hex()
        self.assertEqual(pin.lower(), crua)

    def test_o_pem_e_um_spki_ed25519_de_verdade(self):
        # Sem isto o teste acima poderia comparar duas metades truncadas da mesma chave.
        linhas = CHAVE_PEM.read_text(encoding="utf-8").splitlines()
        corpo = "".join(l.strip() for l in linhas if l.strip() and not l.startswith("-----"))
        spki = base64.b64decode(corpo).hex()
        self.assertTrue(spki.startswith(SPKI_ED25519), f"DER com outro cabecalho: {spki[:24]}")
        self.assertEqual(len(spki), 88)
        self.assertEqual(
            spki[len(SPKI_ED25519):], _constante("ManifestoDoCanal", "CHAVE_PUBLICA_HEX").lower()
        )


class InstalacaoTest(unittest.TestCase):
    def _provedor(self, nome):
        raiz = ET.parse(MANIFESTO_XML).getroot()
        for node in raiz.iter("provider"):
            if node.get(NS + "name") == nome:
                return node
        return None

    def test_autoridade_do_provider_de_arquivos_e_a_mesma_do_java(self):
        node = self._provedor(PROVEDOR_DE_ARQUIVO)
        self.assertIsNotNone(node, f"{PROVEDOR_DE_ARQUIVO} ausente do AndroidManifest.xml")
        self.assertEqual(node.get(NS + "authorities"), _constante("InstaladorDoApk", "AUTORIDADE"))
        self.assertEqual(node.get(NS + "exported"), "false")
        self.assertEqual(node.get(NS + "grantUriPermissions"), "true")

    def test_o_provider_aponta_para_o_file_paths_que_a_bancada_confere(self):
        node = self._provedor(PROVEDOR_DE_ARQUIVO)
        self.assertIsNotNone(node, f"{PROVEDOR_DE_ARQUIVO} ausente do AndroidManifest.xml")
        alvo = None
        for meta in node.iter("meta-data"):
            if meta.get(NS + "name") == "android.support.FILE_PROVIDER_PATHS":
                alvo = meta.get(NS + "resource")
        self.assertEqual(alvo, "@xml/file_paths", "o provider nao aponta para o xml testado")
        self.assertTrue(FILE_PATHS.is_file(), f"{FILE_PATHS} nao existe")

    def test_pasta_emprestada_e_a_pasta_onde_o_apk_desce(self):
        trilha = re.search(
            r'<cache-path[^>]*path="([^"]+)"', FILE_PATHS.read_text(encoding="utf-8")
        )
        self.assertIsNotNone(trilha, "file_paths.xml sem cache-path")
        self.assertEqual(trilha.group(1).strip("/"), _constante("InstaladorDoApk", "PASTA_NO_CACHE"))

    def test_o_apk_desce_na_pasta_do_cache_que_o_provider_empresta(self):
        destino = (FONTE / "InstaladorDoApk.java").read_text(encoding="utf-8")
        self.assertIn("getCacheDir()", destino)
        self.assertIn(_constante("InstaladorDoApk", "PASTA_NO_CACHE"), destino)

    def test_permissao_de_instalar_desta_declara(self):
        xml = MANIFESTO_XML.read_text(encoding="utf-8")
        self.assertIn("android.permission.REQUEST_INSTALL_PACKAGES", xml)


class NomeDoPacoteTest(unittest.TestCase):
    def test_ancora_de_release_e_a_que_o_gradle_produz(self):
        gradle = BUILD_GRADLE.read_text(encoding="utf-8")
        modelos = re.findall(r'outputFileName\s*=\s*"([^"]+)"', gradle)
        self.assertTrue(modelos, "build.gradle nao renomeia o APK")
        ancora = (
            _constante("DescarregaApk", "PREFIXO")
            + "${variant.versionName}"
            + _constante("DescarregaApk", "SUFIXO")
        )
        self.assertIn(ancora, modelos, f"o build.gradle anuncia {modelos}")

    def test_o_debug_nao_confunde_o_nome_do_pacote_do_canal(self):
        # O sufixo -release e o que separa o APK da loja do APK de bancada.
        gradle = BUILD_GRADLE.read_text(encoding="utf-8")
        modelos = re.findall(r'outputFileName\s*=\s*"([^"]+)"', gradle)
        soltos = [m for m in modelos if not m.endswith(_constante("DescarregaApk", "SUFIXO"))]
        self.assertEqual(len(soltos), 1, f"nomes de saida inesperados: {modelos}")
        self.assertIn("debug", gradle.lower())


class FerramentaTest(unittest.TestCase):
    def test_nome_do_asset_e_o_mesmo_nos_dois_lados(self):
        self.assertEqual(canal.ASSET_ANDROID, _constante("ManifestoDoCanal", "ASSET"))

    def test_prefijos_do_nome_do_apk_sao_os_mesmos(self):
        self.assertEqual(canal.APK_PREFIXO, _constante("DescarregaApk", "PREFIXO"))
        self.assertEqual(canal.APK_SUFIXO, _constante("DescarregaApk", "SUFIXO"))

    def test_enderecos_consultados_sao_os_da_configuracao(self):
        config = json.loads(CONFIG.read_text(encoding="utf-8"))
        self.assertEqual(_constante("ClienteDeCanal", "URL_PRINCIPAL"), config["url_de_gateway"])
        self.assertEqual(_constante("ClienteDeCanal", "URL_RESERVA"), config["url_de_publicacao"])

    def test_a_configuracao_declara_a_etiqueta_e_o_gradle_do_celular(self):
        config = json.loads(CONFIG.read_text(encoding="utf-8"))
        self.assertEqual(config["android_tag_prefix"], "android-v")
        caminho = RAIZ / config["android_gradle"]
        self.assertTrue(caminho.is_file(), f"{caminho} declarado em channel.json nao existe")


class GradleTest(unittest.TestCase):
    def test_le_o_versionName_e_o_versionCode_do_commit(self):
        nome, codigo = canal._versoes_do_build_gradle(
            "versionCode 9\n        versionName '2.0'\n"
        )
        self.assertEqual((nome, codigo), ("2.0", 9))

    def test_recusa_gradle_sem_versao(self):
        with self.assertRaises(canal.Falha):
            canal._versoes_do_build_gradle("defaultConfig { }")

    def test_o_gradle_versionado_do_repo_tem_versao_legivel(self):
        nome, codigo = canal._versoes_do_build_gradle(BUILD_GRADLE.read_text(encoding="utf-8"))
        self.assertTrue(re.match(r"^\d+\.\d+", nome), nome)
        self.assertGreater(codigo, 0)


if __name__ == "__main__":
    unittest.main()
