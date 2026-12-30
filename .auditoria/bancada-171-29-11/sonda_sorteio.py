"""Sonda: quantos sorteios de `random.choices` o teste do motor faz por corrida.

A linha 186 de `gaspar/presence.py` sorteia o tipo de movimento com pesos
[45, 40, 15] para micro/small/medium. As sentencas 196-199 sao o ramo `small`,
entao so aparecem como cobertas se pelo menos um sorteio cair em `small`. Contar
os sorteios por corrida da a probabilidade exata de o placar mover 4 sentencas.
"""

import os
import random
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
os.environ["GASPAR_HOME"] = tempfile.mkdtemp(prefix="gaspar-sonda-")
sys.path.insert(0, str(REPO))

escolhas = []
original = random.choices


def espiar(seq, *a, **kw):
    r = original(seq, *a, **kw)
    if seq and str(seq[0]) == "micro":
        escolhas.append(r[0])
    return r


random.choices = espiar

from gaspar import presence  # noqa: E402

presence.random = sys.modules["random"]

suite = unittest.defaultTestLoader.discover(str(REPO / "tests"), pattern="test_*.py")
res = unittest.TextTestRunner(verbosity=0, stream=open(os.devnull, "w")).run(suite)

random.choices = original
micro = escolhas.count("micro")
small = escolhas.count("small")
medium = escolhas.count("medium")
total = len(escolhas)
print("sorteios na corrida do test_engine:", total,
      "| micro=%d small=%d medium=%d" % (micro, small, medium))
print("casos:", res.testsRun, "falhas:", len(res.failures), "erros:", len(res.errors))
if total:
    p_nunca_small = (1 - 40 / 100) ** total
    print("P(nenhum sorteio cair em small) com %d sorteios = %.1f%%"
          % (total, 100 * p_nunca_small))
    print("P(algum cair em small) = %.1f%%" % (100 * (1 - p_nunca_small)))
