# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Cara Core Informática - Christian Vladimir Uhdre Mulato

"""Testes da lista de modulos que precisa ir para o pacote (ressalva D6 da Alpha).

Sem build e sem PyInstaller: aqui so se confere o texto dos dois specs contra os
modulos que existem no codigo-fonte. A presenca fisica dentro do executavel se
prova na maquina de build com ``python packaging/verifica_pacote.py``.

O verificador e carregado pelo caminho do arquivo de proposito: ``packaging`` e
tambem o nome de um pacote instalado pelo pip, e esse e que ganha o ``import``.
"""

from __future__ import annotations

import ast
import importlib.util
import re
import tempfile
import unittest
from pathlib import Path

from gaspar import updates

RAIZ = Path(__file__).resolve().parents[1]
SPECS = (
    RAIZ / "packaging" / "windows" / "gaspar.spec",
    RAIZ / "packaging" / "linux" / "gaspar.spec",
)
ARQUIVO_VERIFICADOR = RAIZ / "packaging" / "verifica_pacote.py"
ARQUIVO_ISS = RAIZ / "packaging" / "windows" / "gaspar.iss"
EMBALADOR_WINDOWS = RAIZ / "packaging" / "windows" / "build_windows.py"
VERSAO_WINDOWS = RAIZ / "packaging" / "windows" / "version_info.txt"
PACOTE_MENSAGERIA = "gaspar.messaging"


def _modulo_embalador():
    """O empacotador do Windows, carregado pelo caminho (nao e um pacote)."""
    espec = importlib.util.spec_from_file_location("build_windows_gaspar", EMBALADOR_WINDOWS)
    modulo = importlib.util.module_from_spec(espec)
    espec.loader.exec_module(modulo)
    return modulo


def literal_de_versao_do_iss(texto: str) -> tuple[str | None, bool]:
    """Devolve o ``#define MyAppVersion "..."`` e se ele esta dentro de ``#ifndef``."""
    achado = re.search(r'#define\s+MyAppVersion\s+"([^"]*)"', texto)
    if not achado:
        return None, False
    antes = texto[: achado.start()]
    return achado.group(1), "#ifndef MyAppVersion" in antes


def carregar_verificador():
    espec = importlib.util.spec_from_file_location("verifica_pacote_gaspar", ARQUIVO_VERIFICADOR)
    modulo = importlib.util.module_from_spec(espec)
    espec.loader.exec_module(modulo)
    return modulo


MODULOS = carregar_verificador()


def nomes_de_gaspar_no_spec(caminho: Path) -> list[str]:
    """Toda string ``gaspar.*`` atribuida a ``hiddenimports``, na ordem do arquivo."""
    arvore = ast.parse(caminho.read_text(encoding="utf-8"), filename=str(caminho))
    vistos: list[str] = []
    for no in ast.walk(arvore):
        valor = no.value if isinstance(no, (ast.AugAssign, ast.Assign)) else None
        if not isinstance(valor, (ast.List, ast.Tuple)):
            continue
        for item in valor.elts:
            if isinstance(item, ast.Constant) and isinstance(item.value, str):
                if item.value == "gaspar" or item.value.startswith("gaspar."):
                    vistos.append(item.value)
    return vistos


def existe_no_codigo(nome: str) -> bool:
    try:
        return importlib.util.find_spec(nome) is not None
    except (ImportError, ValueError):
        return False


class PackagingManifestTestCase(unittest.TestCase):
    def setUp(self):
        self.esperados = set(MODULOS.modulos_no_codigo(PACOTE_MENSAGERIA))

    def test_a_varredura_do_codigo_enxerga_os_subpacotes(self):
        self.assertIn("gaspar.messaging", self.esperados)
        self.assertIn("gaspar.messaging.transports", self.esperados)
        self.assertIn("gaspar.messaging.transports.loopback", self.esperados)
        self.assertGreaterEqual(len(self.esperados), 13)

    def test_os_dois_specs_listam_a_mensageria_inteira(self):
        for spec in SPECS:
            with self.subTest(spec=spec.relative_to(RAIZ).as_posix()):
                listados = set(nomes_de_gaspar_no_spec(spec))
                faltando = sorted(self.esperados - listados)
                self.assertEqual([], faltando, f"faltam modulos no hiddenimports de {spec}")

    def test_os_dois_specs_tem_a_mesma_lista_de_modulos_gaspar(self):
        por_plataforma = {
            spec.parent.name: set(nomes_de_gaspar_no_spec(spec)) for spec in SPECS
        }
        self.assertEqual(
            {"windows", "linux"}, set(por_plataforma), "esperava os dois specs"
        )
        self.assertEqual(
            por_plataforma["windows"],
            por_plataforma["linux"],
            "os dois specs perderam sincronia",
        )

    def test_nenhum_nome_do_spec_aponta_para_codigo_que_nao_existe(self):
        for spec in SPECS:
            for nome in sorted(set(nomes_de_gaspar_no_spec(spec))):
                with self.subTest(nome=nome, spec=str(spec.parent.name)):
                    self.assertTrue(
                        existe_no_codigo(nome),
                        f"{nome} esta listado em {spec.name}, mas nao existe no codigo",
                    )

    def test_a_lista_nao_repete_o_mesmo_modulo(self):
        for spec in SPECS:
            vistos = nomes_de_gaspar_no_spec(spec)
            duplicados = sorted({nome for nome in vistos if vistos.count(nome) > 1})
            with self.subTest(spec=str(spec.parent.name)):
                self.assertEqual([], duplicados)

    def test_a_guarda_morde_com_um_modulo_a_menos(self):
        """Sem esta prova, o teste acima passaria mesmo com o parser quebrado."""
        esperados = sorted(self.esperados)
        casa = tempfile.TemporaryDirectory()
        self.addCleanup(casa.cleanup)
        spec_falso = Path(casa.name) / "gaspar.spec"
        linhas = "\n".join(f'    "{nome}",' for nome in esperados[:-1])
        spec_falso.write_text(f"hiddenimports = [\n{linhas}\n]\n", encoding="utf-8")
        listados = set(nomes_de_gaspar_no_spec(spec_falso))
        self.assertEqual(len(esperados) - 1, len(listados))
        self.assertEqual([esperados[-1]], sorted(self.esperados - listados))


class VersaoDoInstaladorTest(unittest.TestCase):
    """A versao do instalador tem um unico dono: ``gaspar.__version__``.

    O empacotador le a versao do codigo e passa ``/DMyAppVersion=`` ao ISCC, e a
    esteira recusa a etiqueta ``gaspar-vX.Y.Z`` que nao bate. O que este caso
    guarda e o degrau de baixo: o literal dentro do ``#ifndef`` do ``gaspar.iss``,
    que so vale para quem compila a ma no com o ISCC direto na linha de comando.
    Se ele divergir, o pacote sai com a etiqueta de dentro do instalador trocada -
    o que a prova pos-publicacao do canal nao ve, porque o manifesto e montado a
    partir da release.
    """

    def test_o_embalador_le_a_versao_do_codigo(self):
        embalador = _modulo_embalador()
        self.assertEqual(updates.__version__, embalador.read_version())

    def test_as_versoes_do_executavel_batem_com_o_codigo(self):
        arvore = ast.parse(VERSAO_WINDOWS.read_text(encoding="utf-8"))
        chamadas = [
            no for no in ast.walk(arvore)
            if isinstance(no, ast.Call) and isinstance(no.func, ast.Name)
        ]
        fixos = next(no for no in chamadas if no.func.id == "FixedFileInfo")
        versao = tuple(int(parte) for parte in updates.__version__.split(".")) + (0,)
        for campo in ("filevers", "prodvers"):
            valor = next(arg.value for arg in fixos.keywords if arg.arg == campo)
            self.assertEqual(versao, ast.literal_eval(valor))
        strings = {
            ast.literal_eval(no.args[0]): ast.literal_eval(no.args[1])
            for no in chamadas
            if no.func.id == "StringStruct"
        }
        for campo in ("FileVersion", "ProductVersion"):
            self.assertEqual(".".join(map(str, versao)), strings[campo])

    def test_a_fallback_do_iss_bate_com_a_versao_do_codigo(self):
        texto = ARQUIVO_ISS.read_text(encoding="utf-8")
        literal, protegido = literal_de_versao_do_iss(texto)
        self.assertTrue(protegido, "o #define MyAppVersion perdeu o #ifndef que o cerca")
        self.assertEqual(
            updates.__version__,
            literal,
            "compile a mao sairia com versao diferente do codigo",
        )

    def test_a_fallback_aparece_na_linha_de_exemplo_do_topo(self):
        # A linha 3 ensina o comando manual; se ela ficar velha, o integrador
        # digita uma versao que nao existe e o #ifndef nem chega a valer.
        topo = ARQUIVO_ISS.read_text(encoding="utf-8").splitlines()[:4]
        exemplo = [linha for linha in topo if "ISCC.exe" in linha]
        self.assertTrue(exemplo, "sumiu o exemplo de linha de comando no cabecalho")
        self.assertIn(f"/DMyAppVersion={updates.__version__}", exemplo[0])

    def test_a_guarda_morde_com_um_literal_divergente(self):
        """Sem esta prova, a leitura do #define acima poderia estar sempre vazia."""
        texto = ARQUIVO_ISS.read_text(encoding="utf-8")
        literal, protegido = literal_de_versao_do_iss(texto)
        velho = "\n".join(
            linha.replace(f'MyAppVersion "{literal}"', 'MyAppVersion "0.0.1"')
            for linha in texto.splitlines()
        )
        outra, ainda_protegida = literal_de_versao_do_iss(velho)
        self.assertEqual("0.0.1", outra)
        self.assertTrue(ainda_protegida)
        self.assertNotEqual(outra, updates.__version__)


if __name__ == "__main__":
    unittest.main()
