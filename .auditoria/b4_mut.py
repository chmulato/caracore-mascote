"""Sonda de mutacao da Onda B4: sera que os testes do canal Wi-Fi mordem de verdade?

Copia o pacote e os testes para uma arvore descartavel dentro de .auditoria,
estraga uma propriedade por vez e confere se o grupo correspondente fica
vermelho. O repositorio de trabalho nao e tocado.
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

RAIZ = Path("D:/onedrive/dev/caracore-mascote")
ALVO = RAIZ / ".auditoria" / "b4mut"
MODULO = ALVO / "gaspar" / "messaging" / "transports" / "android_lan.py"

MUTACOES = [
    (
        "A-origem-fora-do-comando",
        '            "origem": origem,\n',
        "",
        "EnvioTeste",
    ),
    (
        "B-origem-fora-do-envelope",
        '            "origem": message.origem,\n',
        "",
        "EnvioTeste",
    ),
    (
        "C-uma-credencial-só-para-todos",
        "            return crypto.key_from_base64(self.settings.segredo_para(origem))\n",
        "            return crypto.key_from_base64(self.settings.segredo)\n",
        "IsolamentoTeste",
    ),
    (
        "D-duvida-virando-recusa",
        '                except OSError:\n                    return unknown(f"o pedido comecou a sair e a rede caiu em {rotulo}")\n',
        '                except OSError:\n                    return rejected(f"o pedido comecou a sair e a rede caiu em {rotulo}")\n',
        "EnvioTeste",
    ),
    (
        "E-duvida-reenviada-no-proximo-endereco",
        "            if ultimo.outcome != OUTCOME_REJECTED:\n",
        "            if ultimo.outcome == OUTCOME_ACCEPTED:\n",
        "EnvioTeste",
    ),
    (
        "F-sequencia-que-nao-sobe",
        "        self._sequencia_local += 1\n",
        "        self._sequencia_local = max(self._sequencia_local, 1)\n",
        "SequenciaTeste",
    ),
    (
        "G-meio-desligado-que-envia-mesmo-assim",
        '        if not self.settings.ligada:\n            return unavailable("meio desligado na configuracao")\n',
        "",
        "SaudeTeste",
    ),
    (
        "H-comprovante-sem-teto",
        "        while len(self._ordem) > LIMITE_COMPROVANTES:\n",
        "        while len(self._ordem) > 10 * LIMITE_COMPROVANTES:\n",
        "ComprovanteTeste",
    ),
    (
        "I-envelope-opcional",
        "            if self.settings.exigir_e2e:\n",
        "            if False:\n",
        "EnvioTeste",
    ),
    (
        "J-health-abrindo-rede",
        "        if not self.settings.tem_endereco():\n",
        "        if not self._enderecos():\n",
        "SaudeTeste",
    ),
    (
        "K-recusa-de-sequencia-ignorada",
        "            if RECUSA_DE_SEQUENCIA in erro.lower():\n",
        "            if False:\n",
        "EnvioTeste",
    ),
    (
        "L-texto-impossivel-maquiado",
        '        return json.dumps(corpo, ensure_ascii=False, separators=(",", ":")).encode("utf-8")\n',
        '        return json.dumps(corpo, ensure_ascii=False, separators=(",", ":")).encode("utf-8", "ignore")\n',
        "TextoImpossivelTeste",
    ),
    (
        "M-comprovante-que-nao-se-reordena",
        "            self._ordem.remove(ref)\n",
        "",
        "RecantosTeste",
    ),
    (
        "N-cabecalho-de-quadro-perdido",
        "        return protocol.frame(crypto.encrypt(chave, payload))\n",
        "        return crypto.encrypt(chave, payload)\n",
        "EnvioTeste",
    ),
]


def montar_arvore():
    if ALVO.exists():
        shutil.rmtree(ALVO)
    (ALVO / "gaspar").parent.mkdir(parents=True)
    shutil.copytree(RAIZ / "gaspar", ALVO / "gaspar", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(RAIZ / "tests", ALVO / "tests", ignore=shutil.ignore_patterns("__pycache__"))


def limpar_cache():
    """O .pyc do round anterior nao pode responder pela mutacao: mesma data, mesmo tamanho.

    Uma mutacao que troca ``!=`` por ``==`` nao muda o tamanho do arquivo, e o
    cache de bytecode e invalidado por (mtime em segundos, tamanho). Sem isto a
    sonda verde seria a ilusao de sempre.
    """
    for cache in ALVO.rglob("__pycache__"):
        shutil.rmtree(cache, ignore_errors=True)


def testes(grupo: str) -> tuple[int, str]:
    limpar_cache()
    ambiente = dict(
        os.environ,
        GASPAR_HOME=str(RAIZ / ".auditoria" / "home_b4"),
        PYTHONDONTWRITEBYTECODE="1",
    )
    processo = subprocess.run(
        [sys.executable, "-m", "unittest", "tests.test_messaging_lan." + grupo],
        cwd=str(ALVO),
        capture_output=True,
        text=True,
        env=ambiente,
    )
    saida = (processo.stderr or "") + (processo.stdout or "")
    resumo = ""
    for linha in saida.splitlines():
        if linha.startswith(("Ran ", "OK", "FAILED")):
            resumo += linha.strip() + " | "
    return processo.returncode, resumo.strip()


linhas: list[str] = []
montar_arvore()
pristino = MODULO.read_text(encoding="utf-8").replace("\r\n", "\n")

grupos = sorted({g for _, _, _, g in MUTACOES})
base, resumo = testes("SaudeTeste")
print(f"copia intacta (SaudeTeste): rc={base} {resumo}")
for grupo in grupos:
    rc, res = testes(grupo)
    linhas.append(f"[baseline] {grupo}: {'OK' if rc == 0 else 'VERMELHO SEM MUTAR - sonda invalida'} :: {res}")

for nome, velho, novo, grupo in MUTACOES:
    if velho not in pristino:
        linhas.append(f"{nome}: PADRAO NAO ENCONTRADO - sonda invalida")
        continue
    MODULO.write_text(pristino.replace(velho, novo, 1), encoding="utf-8", newline="\n")
    if MODULO.read_text(encoding="utf-8").replace("\r\n", "\n") == pristino:
        linhas.append(f"{nome}: A MUTACAO NAO CHEGOU AO ARQUIVO - sonda invalida")
        continue
    rc, res = testes(grupo)
    linhas.append(
        f"{nome} -> {grupo}: {'VERMELHO (a sonda mordeu)' if rc else 'VERDE (teste decorativo!)'} :: {res}"
    )
    MODULO.write_text(pristino, encoding="utf-8", newline="\n")
    rc, res = testes(grupo)
    linhas.append(f"    restaurado -> {grupo}: {'OK' if rc == 0 else 'AINDA VERMELHO'} :: {res}")

print("\n".join(linhas))
(RAIZ / ".auditoria" / "b4_mutacoes.log").write_text(
    "\n".join(linhas) + "\n", encoding="utf-8", newline="\r\n"
)
