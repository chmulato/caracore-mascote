"""Medidor de ruido tecnico em arquivos de leitura (fora do versionamento).

Duas reguas:
  casa    = a usada no README raiz (arquivo, comando, cifra, plataforma, build)
  android = a mesma mais o vocabulario de projeto Android (adb, gradle, JSON,
            Activity, porta, SDK, token de API, HTTP/TCP/UDP)
"""
import re
import sys

CASA = {
    'terminal': r'\bsudo\b|\bapt\b|\bbash\b|\bpython\b|\bgradle\b|\bgit \b',
    'arquivo': r'`[^`]+\.(json|txt|exe|deb|apk|py|md)`|%APPDATA%|~/\.config|`hosts`|SHA256SUMS|`android/`|`sms_`|config\.json|cycle_log',
    'cifra': r'HMAC|envelope|cifrad|assinad|token|checksum|X-Api|49998|8766|8767|E2E',
    'plataforma': r'X11|XWayland|Wayland|APK|\.deb|AppImage|SmartScreen|telemetria|regress',
    'build': r'c[oó]digo-fonte|reposit[oó]rio|compil|empacot|build|testes unit[aá]rios|manual-tecnico|pont[a] a ponta',
}
ANDROID = dict(CASA)
ANDROID.update({
    'projeto-android': r'\badb\b|gradlew|keytool|sdkmanager|AGP\b|Gradle|JDK|compileSdk|targetSdk|minSdk|versionCode|versionName|Activity|Fragment|ContentProvider|Android Studio|\.bat\b|keystore',
    'rede-aberta': r'\bHTTP\b|\bTCP\b|\bUDP\b|\bJSON\b|\bTLS\b|base64|endpoint|payload|port[a] 499|\bAPI\b|Broadcast|broadcast|intent|extra\b',
    'arquivo-android': r'\.apk\b|\.aab\b|\.properties|\.java\b|\.xml\b|sms_config|build\\|`[^`]+\.(java|xml|gradle|properties|keystore|jks|bat)`',
})


def medir(caminho, reguas, ate=None):
    linhas = open(caminho, encoding='utf-8').read().split('\n')
    if ate:
        linhas = linhas[:ate]
    uteis = [l for l in linhas if l.strip()]
    hits = []
    for i, l in enumerate(linhas, 1):
        achou = [g for g, p in reguas.items() if re.search(p, l, re.I)]
        if achou:
            hits.append((i, achou, l.strip()))
    return len(linhas), len(uteis), hits


def linha(nome, total, uteis, hits):
    pct = 100 * len(hits) / uteis if uteis else 0
    print('%-30s linhas %3d | conteudo %3d | ruido %3d = %5.1f%%' % (nome, total, uteis, len(hits), pct))


if __name__ == '__main__':
    arquivos = sys.argv[1:] or ['README.md', 'android/README.md', 'android/README-PDV-SMS.md']
    for f in arquivos:
        for nome, reguas in (('casa   ', CASA), ('android', ANDROID)):
            linha('%s [%s]' % (f, nome), *medir(f, reguas))
    # corte do handbook: o arquivo medido em duas metades
    md = open('android/README-PDV-SMS.md', encoding='utf-8').read().split('\n')
    corte = next((i for i, l in enumerate(md) if l.startswith('# Para quem compila')), len(md))
    for rotulo, bloco in (('metade do cliente', md[:corte]), ('metade de build', md[corte:])):
        ruins = [l for l in bloco if l.strip()]
        hits = [l for l in ruins
                if [g for g, p in ANDROID.items() if re.search(p, l, re.I)]]
        print('%-30s linhas %3d | conteudo %3d | ruido %3d = %5.1f%%'
              % ('  ' + rotulo, len(bloco), len(ruins), len(hits),
                 100 * len(hits) / len(ruins) if ruins else 0))
