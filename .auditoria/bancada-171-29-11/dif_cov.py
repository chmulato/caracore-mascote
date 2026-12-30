"""Compara tres corridas da mesma arvore e diz ONDE a cobertura moveu.

Le os cov-<a|b|c>.json gerados por `coverage json` e, para cada arquivo, calcula o
conjunto de sentencas marcadas como nao executadas. O que interessa nao e a
percentagem (que e agregado): e a lista de numeros de linha que aparecem como
"fora" em uma corrida e desaparecem em outra. Uma linha que salta entre corridas
identicas e caminho nao deterministico (tempo, soquete, Tk, GC), e e isso que
move o TOTAL de 1203 para 1207 sem mudar nenhuma letra do codigo.
"""

import json
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
TAGS = ["a", "b", "c"]

runs = {}
for tag in TAGS:
    p = BASE / ("cov-%s.json" % tag)
    if not p.exists():
        print("falta %s (ainda nao rodou)" % p.name)
        continue
    runs[tag] = json.loads(p.read_text(encoding="utf-8"))

if not runs:
    sys.exit("nenhum json encontrado")

print("== totais medidos ==")
for tag, data in runs.items():
    t = data["totals"]
    print("   corrida %s: sentencas=%d fora=%d cobertura=%d%%"
          % (tag, t["num_statements"], t["missing_lines"], t["percent_covered"]))

print("\n== por arquivo: onde o numero de 'fora' difere entre corridas ==")
present = list(runs.keys())
files = set()
for data in runs.values():
    files.update(data["files"].keys())

movel = []
for name in sorted(files):
    contagens = {}
    conjuntos = {}
    for tag in present:
        f = runs[tag]["files"].get(name)
        if f is None:
            continue
        contagens[tag] = len(f["missing_lines"])
        conjuntos[tag] = set(f["missing_lines"])
    if len(set(contagens.values())) > 1:
        base = present[0]
        extra = {}
        faltando = {}
        for tag in present[1:]:
            extra[tag] = sorted(conjuntos[tag] - conjuntos[base])
            faltando[tag] = sorted(conjuntos[base] - conjuntos[tag])
        print("   %-46s %s | MOVENDO" % (name, " ".join("%s=%d" % (t, contagens[t]) for t in present)))
        for tag in present[1:]:
            if extra[tag]:
                print("        linhas fora so em %s: %s" % (tag, extra[tag]))
            if faltando[tag]:
                print("        linhas fora so em %s: %s" % (tag, faltando[tag]))
        movel.append(name)

if not movel:
    print("   nenhum arquivo moveu entre as corridas disponiveis")

print("\n== soma ==")
print("   arquivos com contagem movendo: %d" % len(movel))
