# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Cara Core Informática - Christian Vladimir Uhdre Mulato

"""Testes de comportamento da janela do Gaspar BlackBox (Tk real).

Andam na arvore viva: procuram os rotulos dos botoes, executam o comando
real de cada um e conferem o que a janela mostra. Sem tela (Linux sem
xvfb) a classe inteira e pulada, como no painel principal.
"""

from __future__ import annotations

import gc
import os
import sys
import tempfile
import tkinter as tk
import types
import unittest
from pathlib import Path
from tkinter import ttk
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from gaspar import blackbox, telemetry_hosts  # noqa: E402

TEM_TELA = bool(os.environ.get("DISPLAY")) or sys.platform in ("win32", "darwin")


def _textos(widget) -> list[str]:
    achados: list[str] = []
    for filho in widget.winfo_children():
        try:
            achados.append(str(filho.cget("text")))
        except tk.TclError:
            pass
        achados.extend(_textos(filho))
    return achados


def _botoes(widget) -> dict[str, ttk.Button]:
    achados: dict[str, ttk.Button] = {}
    for filho in widget.winfo_children():
        if isinstance(filho, ttk.Button):
            achados[str(filho.cget("text"))] = filho
        achados.update(_botoes(filho))
    return achados


@unittest.skipUnless(TEM_TELA, "Tk precisa de tela (no Linux a esteira usa xvfb)")
class BlackBoxJanelaTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        ambiente = mock.patch.dict(
            os.environ,
            {
                "GASPAR_HOME": str(Path(self.tmp.name) / "dados"),
                "APPDATA": str(Path(self.tmp.name) / "appdata"),
            },
        )
        ambiente.start()
        self.addCleanup(ambiente.stop)

        try:
            self.root = tk.Tk()
        except tk.TclError:
            self.skipTest("sem interpretador Tcl disponivel")
        self.root.withdraw()
        self.addCleanup(self._destruir)
        self.app = blackbox.BlackBoxApp(self.root)

    def _destruir(self):
        try:
            for filha in self.root.winfo_children():
                filha.destroy()
            self.app = None
            gc.collect()
        except Exception:
            pass
        try:
            self.root.destroy()
        except Exception:
            pass

    def make_boxes(self, resposta):
        vistos = []
        fake = types.SimpleNamespace(
            askyesno=lambda titulo, msg: (vistos.append(("ask", titulo, msg)), resposta)[1],
            showinfo=lambda titulo, msg: vistos.append(("info", titulo, msg)),
            showerror=lambda titulo, msg: vistos.append(("erro", titulo, msg)),
        )
        return fake, vistos

    def test_janela_mostra_aviso_de_limpeza_e_aponta_para_a_confirmacao(self):
        textos = _textos(self.root)
        self.assertIn(blackbox.AVISO_LIMPEZA, textos)
        self.assertTrue(any("lista completa aparece na confirmacao" in t for t in textos))
        self.assertTrue(any(f"{len(telemetry_hosts.DOMAINS)} dominios" in t for t in textos))

    def test_janela_tem_os_quatro_botoes_comando(self):
        botoes = _botoes(self.root)
        for rotulo in (
            "Aplicar bloqueio",
            "Remover bloqueio",
            "Atualizar cache DNS",
            "Ver dominios do bloco",
        ):
            self.assertIn(rotulo, botoes)
            self.assertTrue(str(botoes[rotulo].cget("command")))

    def test_botao_aplicar_pede_confirmacao_antes_de_gravar(self):
        fake, vistos = self.make_boxes(False)
        botoes = _botoes(self.root)
        with mock.patch.object(blackbox, "messagebox", fake), mock.patch.object(
            blackbox, "apply_block"
        ) as aplica:
            botoes["Aplicar bloqueio"].invoke()
        self.assertEqual(vistos[0][0], "ask")
        for dominio in telemetry_hosts.DOMAINS:
            self.assertIn(dominio, vistos[0][2])
        aplica.assert_not_called()

    def test_botao_remover_confirmado_mostra_aviso_pos_operacao(self):
        fake, vistos = self.make_boxes(True)
        botoes = _botoes(self.root)
        with mock.patch.object(blackbox, "messagebox", fake), mock.patch.object(
            blackbox, "remove_block", return_value=None
        ):
            botoes["Remover bloqueio"].invoke()
        infos = [v for v in vistos if v[0] == "info"]
        self.assertIn("Bloqueio removido", [v[1] for v in infos])
        self.assertIn("residuos", infos[0][2])

    def test_botao_ver_dominios_enumera_todos_na_tela(self):
        fake, vistos = self.make_boxes(True)
        botoes = _botoes(self.root)
        with mock.patch.object(blackbox, "messagebox", fake):
            botoes["Ver dominios do bloco"].invoke()
        titulo, msg = [v for v in vistos if v[0] == "info"][0][1:]
        self.assertIn(str(len(telemetry_hosts.DOMAINS)), titulo)
        for dominio in telemetry_hosts.DOMAINS:
            self.assertIn(dominio, msg)


if __name__ == "__main__":
    unittest.main()
