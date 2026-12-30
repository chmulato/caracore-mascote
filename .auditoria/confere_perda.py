"""Confere se a divisao do handbook do android perdeu conteudo.

Compara cada linha nao-vazia do arquivo original (HEAD) com o texto junto dos tres
arquivos atuais. Uma linha so conta como perdida quando nao existe em lugar nenhum.
"""
import re
import sys

FONTE = sys.argv[1] if len(sys.argv) > 1 else '.auditoria/android-README-PDV-SMS.md.antes'
ALVOS = ('android/README-PDV-SMS.md', 'android/BUILD.md', 'android/README.md')
CORTES = ('## Wi', '## Confirma', '## Aviso', '## Permiss', '## Seguran')


def norm(s):
    return re.sub(r'[\s`*_~\u2011-]+', '', s).strip().lower()


junto = norm('\n'.join(open(f, encoding='utf-8').read() for f in ALVOS))
linhas = open(FONTE, encoding='utf-8').read().split('\n')

perdidas, em_corte, bloco = [], [], False
for i, l in enumerate(linhas, 1):
    texto = l.strip()
    if texto.startswith('```'):
        bloco = not bloco
        continue
    if any(texto.startswith(c) for c in CORTES):
        em_corte = [i, texto]
    if not texto or norm(texto) in junto:
        continue
    perdidas.append((i, em_corte[0] if em_corte else 0, texto[:110]))

print('secoes do original que eram de leitura e nao viraram BUILD:', len(perdidas), 'linhas sem equivalente')
for i, secao, t in perdidas:
    print('%4d (secao %4d) %s' % (i, secao, t))
