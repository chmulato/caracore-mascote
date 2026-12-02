# Guia técnico do Gaspar

Documentação para quem mantém, compila ou audita o Gaspar. O guia do usuário está no [README](../README.md).

- Branch oficial: **master**
- Versão: **1.7.4** (publicada)
- Licença: **MIT**
- Plataformas: **Windows 10/11** e **Linux (X11/XWayland)**

## Stack

- Python 3.10 ou superior (testado com 3.13)
- Tkinter/ttk
- Pillow
- pyautogui
- psutil
- pystray
- cryptography (AES-256-GCM da ponte de SMS)
- qrcode (QR de pareamento do celular)

No Linux, instale também `python3-tk`, `libx11-6`, `libxext6`, `libxtst6` e `libxss1`.

O código do aplicativo Android e sua esteira ficam em [caracore-gasparzinho](https://github.com/chmulato/caracore-gasparzinho). O app é Java, sem Kotlin, com minSdk 24, targetSdk 27, compileSdk 33, Gradle 7.5 e Android Gradle Plugin 7.4.2.

Separação concluída em 02/12/2026: os caminhos `android/...` nas medições históricas abaixo descrevem a árvore anterior e não arquivos atuais deste repositório.

## Arquitetura

| Módulo | Responsabilidade |
| --- | --- |
| `gaspar/__init__.py` | Nome, empresa e versão. |
| `gaspar/__main__.py` | Entrada `python -m gaspar`. |
| `gaspar/activity.py` | Detecção de ausência do usuário e de tela cheia. |
| `gaspar/app.py` | Painel principal, bandeja, preferências e orquestração. |
| `gaspar/autostart.py` | Início automático no Windows e no Linux. |
| `gaspar/blackbox.py` | Interface do Gaspar BlackBox. |
| `gaspar/config.py` | Preferências, limites e persistência. |
| `gaspar/eventlog.py` | Log com rotação. |
| `gaspar/overlay.py` | Mascote flutuante, transparência, click-through e z-order. |
| `gaspar/paths.py` | Ativos e pasta de dados do usuário. |
| `gaspar/presence.py` | Motor de simulação de presença. |
| `gaspar/sms/audit.py` | Trilha de auditoria LGPD só com metadados, retenção e expurgo. |
| `gaspar/sms/bridge.py` | Regras de envio, limites, fila, repetição e deduplicação por venda. |
| `gaspar/sms/client.py` | Conexão TCP com o aplicativo Android e leitura do recibo. |
| `gaspar/sms/config.py` | Configuração da ponte, segredos, chaves públicas e token da API. |
| `gaspar/sms/crypto.py` | Derivação da chave compartilhada e AES-256-GCM do canal. |
| `gaspar/sms/discovery.py` | Descoberta do celular na rede local (UDP). |
| `gaspar/sms/e2e.py` | Envelope de ponta a ponta: ECDH P-256, HKDF-SHA256, AES-256-GCM e rótulos HMAC. |
| `gaspar/sms/network.py` | Descoberta do IP local do computador. |
| `gaspar/sms/protocol.py` | Formato do anúncio, do comando e do enquadramento TCP. |
| `gaspar/sms/qr.py` | Geração do QR Code de pareamento. |
| `gaspar/sms/server.py` | API HTTP local para o PDV e recepção do diagnóstico do celular. |
| `gaspar/sms/signing.py` | Assinatura HMAC-SHA256 dos pedidos e cache de nonces. |
| `gaspar/sms/store.py` | Fila, histórico e relatórios; guarda o envelope, não o conteúdo. |
| `gaspar/sms/templates.py` | Modelos de mensagem transacionais e validação das variáveis. |
| `gaspar/telemetry_hosts.py` | Bloqueio de telemetria no arquivo `hosts`. |
| `gaspar/tray.py` | Ícone da bandeja. |
| `gaspar/updates.py` | Canal de atualização: assinatura Ed25519, consulta periódica e instalação no Windows. |

## Estrutura do repositório

```text
.
├── android/                       # aplicativo Android que envia os SMS
│   ├── src/                       # código Java, manifesto e recursos
│   ├── gradle/                    # wrapper do Gradle
│   ├── build.gradle
│   ├── settings.gradle
│   ├── pom.xml
│   ├── build.bat                  # debug, release, bundle e clean
│   ├── publicar-celular.bat       # instala o APK via adb
│   ├── verificar-app.bat          # dispositivo, app e permissão SEND_SMS
│   ├── criar-keystore.bat         # assinatura release
│   ├── keystore.properties.example
│   └── README.md
├── assets/
│   ├── gaspar.png                 # imagem oficial (512 px, transparência real)
│   ├── gaspar.ico                 # ícone 16..256 px
│   ├── gaspar_flutuando.gif       # animação de flutuação (220x220)
│   └── gaspar-update-public.pem   # chave pública Ed25519 do canal
├── docs/                          # loja publicada (só o comercial)
│   ├── assets/
│   ├── CNAME
│   ├── index.html
│   └── atualizacao.html
├── manual-tecnico/
│   └── tecnico.md                 # este guia
├── gaspar/
│   ├── __init__.py
│   ├── __main__.py
│   ├── activity.py
│   ├── app.py
│   ├── autostart.py
│   ├── blackbox.py
│   ├── config.py
│   ├── eventlog.py
│   ├── overlay.py
│   ├── paths.py
│   ├── presence.py
│   ├── sms/                       # ponte local de SMS
│   │   ├── __init__.py
│   │   ├── audit.py               # trilha LGPD só com metadados
│   │   ├── bridge.py
│   │   ├── client.py
│   │   ├── config.py
│   │   ├── crypto.py
│   │   ├── discovery.py
│   │   ├── e2e.py                 # envelope de ponta a ponta
│   │   ├── network.py
│   │   ├── protocol.py
│   │   ├── qr.py
│   │   ├── server.py
│   │   ├── signing.py             # assinatura HMAC dos pedidos
│   │   ├── store.py
│   │   └── templates.py           # modelos de mensagem
│   ├── telemetry_hosts.py
│   ├── tray.py
│   └── updates.py                 # canal de atualização
├── release/
│   └── channel.json               # configuração do canal
├── packaging/
│   ├── windows/
│   │   ├── build_windows.py
│   │   ├── gaspar.iss
│   │   ├── gaspar.spec
│   │   ├── gaspar_blackbox.spec
│   │   └── version_info.txt
│   └── linux/
│       ├── build_linux.sh
│       ├── gaspar.desktop
│       ├── gaspar-blackbox.desktop
│       ├── gaspar.spec
│       └── gaspar_blackbox.spec
├── tests/
│   ├── smoke_test.py              # 5 verificações de fumaça
│   ├── test_app.py                # 89 testes do painel (janela real escondida)
│   ├── test_core.py               # 45 testes do núcleo sem tela
│   ├── test_e2e_sms.py            # 6 testes de ponta a ponta da ponte
│   ├── test_e2e_update.py         # 7 testes de ponta a ponta do canal
│   ├── test_engine.py             # 20 testes do motor de presença
│   ├── test_isolamento.py         # 2 testes de isolamento das integrações
│   ├── test_channel.py            # 12 testes da rotina de release
│   ├── test_phone.py              # 15 testes de rede, descoberta e QR
│   ├── test_sms.py                # 59 testes da ponte
│   ├── test_updates.py            # 43 testes do canal (atualizador e ferramenta)
│   └── test_updates_extra.py      # 29 testes de lacunas do canal
├── tools/
│   ├── gaspar_channel.py          # init-key, sign, prova, check, monitor e verify
│   └── make_assets.py
├── .github/workflows/
│   ├── canal-monitor.yml
│   ├── channel.yml
│   └── gaspar.yml
├── run.py
├── run_blackbox.py
├── requirements.txt
├── requirements-dev.txt
├── LICENSE
└── README.md
```

## Rodar a partir do código

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate
# Linux
source .venv/bin/activate

python -m pip install -r requirements.txt
python run.py
```

Opções:

```bash
python run.py --minimized    # abre direto na bandeja
python run.py --version      # mostra a versão
python -m gaspar             # equivalente a run.py
python run_blackbox.py       # abre o BlackBox diretamente
```

O BlackBox pede elevação: UAC no Windows, `pkexec` no Linux. Sem privilégios de administrador ele não altera o arquivo `hosts`.

## Como a transparência e o click-through funcionam

### Windows

1. A janela usa `overrideredirect(True)`, `-topmost` e `-toolwindow`.
2. `-transparentcolor "#ff00ff"` remove o fundo magenta.
3. Via `ctypes`, são aplicados `WS_EX_LAYERED`, `WS_EX_TRANSPARENT` e `WS_EX_NOACTIVATE`.
4. `SetLayeredWindowAttributes(hwnd, 0x00FF00FF, alpha, LWA_COLORKEY | LWA_ALPHA)` combina a chave de cor com a opacidade.
5. `WS_EX_TRANSPARENT` faz o clique atravessar o mascote.
6. `WS_EX_NOACTIVATE` impede que a janela roube o foco.
7. Enquanto o painel está aberto, o overlay é posicionado abaixo da janela principal; ao fechar, volta ao topo.

### Linux

1. A janela continua sem bordas.
2. Cada quadro do GIF gera uma máscara 1-bit com a silhueta do Gaspar.
3. A extensão Shape do X11 (`XShapeCombineMask`) recorta o retângulo de fundo.
4. `XShapeCombineRectangles` com região vazia faz os cliques atravessarem o mascote.
5. A opacidade é aplicada com `-alpha` do Tk.
6. O Tk 8.6 ignora `-topmost` no X11. O mascote é override-redirect e fica acima das janelas gerenciadas pelo gerenciador de janelas; com o painel aberto ele é reempilhado logo abaixo do quadro do painel via Xlib.
7. Ao consultar a janela ativa, o Xlib encerraria o processo se ela já tivesse fechado (`BadWindow`); essas leituras de tela cheia ignoram o erro e seguem sem o dado.

Em Wayland puro, o recorte e o click-through do X11 não se aplicam; rode a sessão com XWayland ou use X11. A detecção de ausência e de tela cheia também depende de APIs do Windows ou do X11; quando indisponível, o app registra um aviso e usa apenas o intervalo configurado.

## Build no Windows

Pré-requisitos:

- Python 3.10+ 64 bits com Tkinter
- Dependências de desenvolvimento: `python -m pip install -r requirements-dev.txt`
- Inno Setup 6 (somente para gerar o instalador): <https://jrsoftware.org/isdl.php>

Comandos:

```bat
python packaging\windows\build_windows.py
python packaging\windows\build_windows.py --no-installer
python packaging\windows\build_windows.py --app-only
python packaging\windows\build_windows.py --blackbox-only
python packaging\windows\build_windows.py --installer-only
```

Saídas:

- `dist/windows/gaspar/gaspar.exe`
- `dist/windows/gaspar_blackbox/gaspar_blackbox.exe`
- `dist/installer/GasparSetup-1.7.4.exe` (quando o Inno Setup está instalado)

O instalador:

- Instala em `{autopf}\Cara Core\Gaspar`; na instalação por usuário isso resolve para `%LOCALAPPDATA%\Programs\Cara Core\Gaspar`.
- Oferece atalho na Área de Trabalho (opcional).
- Oferece início com o Windows (opcional, marcado como não).
- Registra o desinstalador.
- Inclui o Gaspar e o Gaspar BlackBox.
- O BlackBox pede elevação na execução; o Gaspar não precisa de administrador.

Para indicar um `ISCC.exe` fora do caminho padrão:

```bat
set INNO_SETUP_ISCC=C:\Program Files (x86)\Inno Setup 6\ISCC.exe
python packaging\windows\build_windows.py
```

Os executáveis não são assinados digitalmente. O SmartScreen pode exibir um aviso na primeira execução; isso é esperado em builds locais.

## Build no Linux

Pacotes Debian/Ubuntu:

```bash
sudo apt update
sudo apt install python3 python3-venv python3-tk python3-dev \
  dpkg-dev libx11-6 libxext6 libxtst6 libxss1 policykit-1
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
```

O `appimagetool` é opcional e necessário apenas para o AppImage. Baixe em <https://github.com/AppImage/appimagetool/releases> e informe o caminho:

```bash
export APPIMAGETOOL=/caminho/para/appimagetool
```

Comandos:

```bash
bash packaging/linux/build_linux.sh
bash packaging/linux/build_linux.sh --deb-only
bash packaging/linux/build_linux.sh --appimage-only
bash packaging/linux/build_linux.sh --skip-pyinstaller
```

Saídas:

- `dist/linux/gaspar/gaspar`
- `dist/linux/gaspar_blackbox/gaspar_blackbox`
- `dist/linux/gaspar_1.7.4_<arch>.deb`
- `dist/linux/Gaspar-1.7.4-<arch>.AppImage`

Instalação do `.deb`:

```bash
sudo apt install ./dist/linux/gaspar_1.7.4_amd64.deb
gaspar
gaspar-blackbox
```

O `.deb` instala:

- `/opt/caracore/gaspar`
- `/opt/caracore/gaspar_blackbox`
- `/usr/bin/gaspar`
- `/usr/bin/gaspar-blackbox`
- entradas de menu `gaspar.desktop` e `gaspar-blackbox.desktop`

AppImage:

```bash
chmod +x dist/linux/Gaspar-1.7.4-amd64.AppImage
./dist/linux/Gaspar-1.7.4-amd64.AppImage
```

O AppImage inclui o Gaspar e o BlackBox. O item **Gaspar BlackBox** do ícone da bandeja encontra o executável na própria instalação.

## Gaspar BlackBox

O BlackBox grava um bloco delimitado no arquivo `hosts`:

```text
# BLOCK TELEMETRIA - INICIO (Cara Core Black-Box)
0.0.0.0 vortex.data.microsoft.com
...
# BLOCK TELEMETRIA - FIM
```

- 29 domínios de telemetria (Microsoft e Application Insights). Login, marketplace de extensões e os sistemas do PDV ficam de fora.
- Aplicação idempotente: reaplicar não duplica o bloco.
- Remoção restaura o conteúdo original e preserva o estilo de quebra de linha.
- Atualização do cache DNS por `ipconfig`, `resolvectl`, `systemd-resolve` ou `nscd`, conforme disponível.
- Requer administrador/root.
- Reversível pelo botão **Remover bloqueio**.

Interface:

- Abra pelo item **Gaspar BlackBox** no ícone da bandeja do Gaspar.
- Ou use o atalho **Gaspar BlackBox** no Windows/Linux.
- O programa pede elevação sozinho.

CLI:

```bash
python -m gaspar.telemetry_hosts --status
python -m gaspar.telemetry_hosts --dry-run
python -m gaspar.telemetry_hosts --remove
```

O `--dry-run` não altera o arquivo e não exige administrador.

### Isolamento das integrações do PDV

O Gaspar não abre conexão com o Mercado Pago (`api.mercadopago.com`) nem com o PlugNotas/Tecnospeed (`api.plugnotas.com.br`, `api.sandbox.plugnotas.com.br`). Suas únicas saídas são o canal de atualização (`api.caracore.com.br` e `gaspar.caracore.com.br`) e a ponte local de SMS.

O BlackBox altera somente o arquivo `hosts`, com domínios exatos de telemetria da Microsoft. Nenhum endereço de pagamento ou nota está na lista, e não há regra de proxy, DNS ou firewall. O teste `tests/test_isolamento.py` falha se um domínio protegido aparecer na lista de bloqueio ou no código do pacote.

A lista exclui de propósito os endereços de login e de marketplace (`login.microsoftonline.com`, `vscode.dev`, `marketplace.visualstudio.com`): o bloqueio não impede autenticação nem instalação de extensões. O guia completo, com configurações de telemetria do VS Code/Cursor, extensões e firewall, está em [wiki.caracore.com.br/gaspar/blackbox.html](https://wiki.caracore.com.br/gaspar/blackbox.html).

## Ponte local de SMS

O PDV não fala com o celular diretamente. O caminho é:

```text
PDV  --HTTP localhost-->  Gaspar (ponte)  --TCP na Wi-Fi-->  app Android  -->  chip/SMS
                                  ^
                                  +-- HTTP: diagnóstico do celular no pareamento
```

Nada sai para a internet: a API escuta na rede local, o PDV pode chamar por `127.0.0.1` e o celular precisa estar na mesma rede Wi-Fi.

### Janela Celular / SMS

O botão **Celular / SMS** abre uma janela separada (o painel principal não foi alterado). Ela mostra o estado do celular, a caixa **Ponte ativa** (desmarcada por padrão), **Procurar celular**, **Parear celular**, envio de teste, endereço/token da API e os últimos envios. A ponte só sobe quando **Ponte ativa** está marcada e o app é iniciado; no teste de fumaça ela fica desligada para não abrir porta nem disparar aviso do firewall.

### Pareamento

O QR contém uma linha com seis campos separados por `|`:

```text
CARACORE-SETUP|<ip_do_pc>|<porta_http>|<chave_b64>|<token_de_setup>|<licenca>
```

- `ip_do_pc`: IP da rede local, obtido em `gaspar/sms/network.py` (conexão UDP para 8.8.8.8, sem enviar dados, com fallback pelo hostname).
- `porta_http`: porta da API local (padrão 8766).
- `chave_b64`: segredo compartilhado de 32 bytes, gerado com `os.urandom` e guardado em `sms_config.json`.
- `token_de_setup`: token de uso único, válido por 15 minutos; o app o envia no diagnóstico e ele é apagado em seguida.
- `licenca`: opcional, repassada ao app quando existir.

O app lê o QR, aplica IP, porta, chave e licença, testa permissões de SMS e otimização de bateria e faz `POST /api/mobile/diagnostic`. O Gaspar confere o token, grava o resultado do diagnóstico e conclui o pareamento. O mesmo token não pode ser usado duas vezes.

No primeiro uso o app cria um par de chaves **EC P-256** (a privada fica protegida pelo Android Keystore) e envia a **chave pública** no campo `phone_public_key` do diagnóstico. Essa chave é a ponta do envelope descrito abaixo. Um celular já pareado publica a mesma chave em `POST /api/mobile/key`, então atualizar o APK não exige reler o QR. Trocar uma chave já registrada só é aceito na rota do diagnóstico (com o token de pareamento), o que impede que alguém com o segredo da rede coloque outro aparelho no lugar.

### Descoberta do celular (UDP)

- Porta 49999, com broadcast para `255.255.255.255` e para os endereços de broadcast das interfaces (via `psutil`).
- O Gaspar envia `CARACORE-PDV-DISCOVER`.
- O app responde `CARACORE-APK|<ip>|<porta>`; o Gaspar guarda o IP e a porta em `sms_config.json`.
- Se a descoberta falhar, o pareamento por QR continua sendo a via principal, porque o app também informa o endereço do Gaspar.

### Envio (TCP + AES-256-GCM + envelope de ponta a ponta)

- Porta 49998 no celular.
- Cada mensagem é um quadro: 4 bytes de tamanho em big-endian, seguidos do texto cifrado do canal.
- O texto cifrado é `IV de 12 bytes + AESGCM(...)`, com tag de 128 bits.
- O conteúdo é o JSON `{"action":"send_sms","envelope":"...","id":"...","ts":...,"seq":N,"base":"http://ip:8766"}` em UTF-8. O campo `base` atualiza no celular o endereço do Gaspar para devolver o comprovante.
- A chave do canal é derivada do segredo do QR: decodifica o base64; se o resultado tiver menos de 32 bytes, aplica SHA-256; usa os primeiros 32 bytes. A mesma regra está em `gaspar/sms/crypto.py` e no `GatewayCrypto` do app Android.
- O `envelope` é o conteúdo real e **só o celular abre**: `base64(chave_efêmera(65) || IV(12) || AESGCM(numero||mensagem))`. A chave vem de ECDH P-256 entre uma chave efêmera do Gaspar e a chave pública do celular, passada por HKDF-SHA256 (salt `gaspar-sms-e2e-v1`, info `pdv-phone`). O AAD é o `id` do pedido, então o envelope não pode ser reaproveitado em outro pedido.
- Com `e2e_required` ligado (padrão), pedido sem a chave do celular é recusado com `400` e a mensagem pede novo pareamento. Com `e2e_required` desligado, o campo `number`/`message` volta a viajar no comando, apenas dentro do canal AES — é o modo antigo, para celular sem a versão com envelope.
- O aplicativo publicado (1.7) envia a chave pública e recebe a licença digitada no painel (ou aplicada pelo QR de pareamento), sem ler SMS. O 1.2 não envia a chave pública; por isso o Gaspar 1.7.1 ou mais novo, com `e2e_required` no padrão, recusa o envio até o celular ser atualizado (o indicado hoje é o 1.7). Quem continua no Gaspar 1.7.0 fica com o aplicativo 1.2.
- O celular responde na mesma conexão um quadro cifrado com `{"ok":true,"id":"...","status":"aceito","key":"<chave publica>"}` ou `{"ok":false,"error":"..."}`. O Gaspar espera essa resposta por até 0,8 s; ausência não invalida o envio. A `key` só é aceita para preencher a chave quando ainda não existe nenhuma registrada.
- O resultado final chega depois por `POST /api/mobile/receipt`, com o corpo JSON `{"id","status","detail","ts"}` cifrado em AES-GCM e codificado em base64. `status` é `sent`, `delivered` ou `failed`; a autenticação é a própria chave do pareamento, não o token da API.
- Estados do pedido: `fila`, `enviando`, `enviado` (chip aceitou ou pedido entregue ao celular), `entregue` (operadora confirmou) e `falhou`. O comprovante é idempotente e nunca rebaixa um pedido `entregue`.

### API para o PDV

Escuta em `0.0.0.0:<porta_http>` (padrão 8766). Autenticação por `X-Api-Token` ou `Authorization: Bearer <token>`; a comparação usa `secrets.compare_digest`.

| Método e rota | Função |
| --- | --- |
| `GET /api/health` | Estado da ponte, sem token: `ok`, `phone_online` e quantidade pendente. |
| `POST /api/sms` | Enfileira um SMS. Corpo: `{"number","venda_id","template","variaveis"}`. |
| `GET /api/sms` | Últimos 20 pedidos, sem número, texto nem envelope. |
| `GET /api/sms/<id>` | Um pedido pelo identificador, no mesmo formato reduzido. |
| `GET /api/sms/e2e` | Se a criptografia de ponta a ponta é obrigatória, se a chave do celular existe e o fingerprint. |
| `POST /api/mobile/diagnostic` | Recebe o diagnóstico do celular no pareamento (token de setup) e a chave pública. |
| `POST /api/mobile/key` | Celular já pareado publica a chave pública; blob AES-GCM com a chave do pareamento. |
| `POST /api/mobile/receipt` | Recebe o comprovante do celular (blob AES-GCM com a chave do pareamento). |
| `POST /api/mobile/confirmacao` | Recebe a decisão do lojista sobre um pedido de confirmação (blob AES-GCM com a chave do pareamento) e a grava na trilha de auditoria. |

`POST /api/sms` e `GET /api/sms*` só são aceitos de `127.0.0.1`/`::1`; pedido vindo da rede recebe `403`. O `POST` também exige a assinatura `X-Gaspar-Signature` (HMAC-SHA256 de `método\ncaminho\ntimestamp\nnonce\nsha256(corpo)`, com `X-Gaspar-Timestamp` e `X-Gaspar-Nonce`), tolerância de 60 s e nonce de uso único por 10 min.

Códigos de `POST /api/sms`: `202` aceito, `400` número/mensagem/modelo inválidos, chave do celular ausente ou corpo malformado, `401` token ou assinatura ausente, inválida, expirada ou repetida, `403` chamada fora do computador, `429` limite por minuto, por dia, por destinatário ou pedido repetido, `507` fila cheia. A resposta inclui `sealed`, `destino` e `conteudo` (rótulos HMAC), sem número nem texto.

O conteúdo é sempre um modelo: `template: "venda_confirmada"` com `variaveis: {"venda": "123", "total": "19,90"}` (o total é opcional). Texto livre é recusado enquanto `only_templates` estiver ligado. O envio de teste do painel é a única exceção, e é marcado como `origem: "painel"` na auditoria.

Códigos de `POST /api/mobile/receipt`: `202` comprovante aplicado, `400` blob ausente, adulterado ou com estado inválido, `404` pedido desconhecido.

Códigos de `POST /api/mobile/confirmacao`: `202` decisão registrada na trilha (`nova: true` na primeira vez, `nova: false` quando o celular reenviou a mesma resposta), `400` blob ausente, adulterado, sem identificador ou com estado fora de `aprovado`/`negado`/`expirado`. A rota nunca devolve `404` nem `405`: o aplicativo do celular trata esses dois códigos como "o computador não recebe decisões por aqui" e para de tentar, então uma resposta momentânea do Gaspar tem de continuar sendo `400` ou um erro de servidor.

Exemplo de chamada do PDV (o mesmo cálculo está em `gaspar/sms/signing.py`):

```python
import hashlib, hmac, json, secrets, time, urllib.request

token = "SEU_TOKEN"
corpo = json.dumps({
    "number": "5511999999999",
    "template": "venda_confirmada",
    "variaveis": {"venda": "123", "total": "19,90"},
    "venda_id": "venda-123",
}).encode()
nonce, agora = secrets.token_hex(8), int(time.time())
base = "\n".join(["POST", "/api/sms", str(agora), nonce, hashlib.sha256(corpo).hexdigest()])
assinatura = hmac.new(token.encode(), base.encode(), hashlib.sha256).hexdigest()
pedido = urllib.request.Request("http://127.0.0.1:8766/api/sms", data=corpo, method="POST")
for nome, valor in {
    "Content-Type": "application/json",
    "X-Api-Token": token,
    "X-Gaspar-Timestamp": str(agora),
    "X-Gaspar-Nonce": nonce,
    "X-Gaspar-Signature": assinatura,
}.items():
    pedido.add_header(nome, valor)
print(urllib.request.urlopen(pedido).read().decode())
```

```json
{"ok": true, "id": "7f3c...", "status": "fila", "confirmed": false, "sealed": true, "destino": "3f2a...", "conteudo": "9c1b..."}
```

O PDV deve tratar `sem resposta`, `401`, `403`, `429` e `507` como "não enviado" e tentar de novo mais tarde; o `venda_id` impede duplicidade quando a nova tentativa acontece dentro de 24 horas. O diagnóstico do celular usa `POST /api/mobile/diagnostic` com `token`, `sms_ok`, `battery_ok`, `message` e `phone_public_key`; esse token é o de pareamento, não o da API, e é apagado depois do primeiro uso.

### Regras de segurança e de custo

- Número normalizado entre 10 e 15 dígitos, com `+` opcional; mensagem limitada a 480 caracteres.
- `venda_id` é idempotente por 24 horas: repetir a mesma venda devolve o pedido já existente em vez de mandar outro SMS.
- Limites padrão: 20 pedidos por minuto e 300 por dia; fila máxima de 100 pedidos.
- Por destinatário: 1 por hora e 3 por dia. O mesmo texto para o mesmo destino em 30 minutos devolve o pedido existente em vez de enviar de novo. Os limites contam pelo rótulo HMAC do número, não pelo número gravado.
- No máximo duas tentativas por pedido. Celular offline gera `falhou` com o motivo, sem repetir para sempre.
- Ao abrir, pedidos `fila` voltam para a fila; pedidos `enviando` viram `falhou` com "envio interrompido ao fechar o Gaspar", para não arriscar cobrança duplicada.
- O app Android guarda um contador de sequência (`seq`) e recusa pedido com sequência repetida; também limita a 300 SMS por dia no próprio aparelho e ignora um identificador de pedido já aceito.
- `sms_config.json` é gravado com permissão restrita (quando o sistema permite). A auditoria não guarda número nem texto; o estado guarda o envelope cifrado, que o Gaspar não abre.
- O token da API, a chave compartilhada e a chave de auditoria só existem no computador do lojista. Nenhum segredo é versionado no repositório.

### Arquivos da ponte

| Arquivo | Conteúdo |
| --- | --- |
| `sms_config.json` | Estado, porta, token da API, chave compartilhada, chave de auditoria, chave pública do celular, limites e retenção. |
| `sms_state.json` | Até 500 pedidos, com status, horários, o envelope cifrado e os rótulos HMAC; sem número nem texto. |
| `sms_audit.jsonl` | Trilha de uma linha por mudança de estado, só com metadados; retenção padrão de 90 dias. |

Todos ficam na pasta de dados do usuário (`data_dir()`), respeitando `GASPAR_HOME`. O guia do usuário e o passo a passo do celular estão em [wiki.caracore.com.br/gaspar/sms.html](https://wiki.caracore.com.br/gaspar/sms.html); o termo de privacidade está em [wiki.caracore.com.br/gaspar/privacidade.html](https://wiki.caracore.com.br/gaspar/privacidade.html).

### Convivência com o motor 2.0 (a porta 49998)

Gravado em 2026-11-21 (Onda B6-A). A ponte da 1.7 e o motorista `android_lan` do motor 2.0 falam com o mesmo celular, pelo mesmo TCP na porta 49998 — o celular é o servidor e só existe um. Deixar os dois ligados ao mesmo tempo é colisão no aparelho, não no computador. A regra decidida pelo dono:

> Se o motor 2.0 (`messaging.enabled = True`) estiver ativo com o motorista `android_lan`, a ponte legada 1.7 (`sms.enabled`) cede a vez e desativa o acesso à porta 49998 automaticamente, para evitar colisão no mesmo celular. Quando o motor 2.0 estiver desligado (`enabled = False`), a 1.7 opera normalmente como hoje.

Onde isso vive no código:

- **A decisão** é uma função pura, sem Tk e sem soquete: `gaspar/messaging/convivencia.py`. `origens_com_celular(config)` responde quais origens escolheram `android_lan` (ela olha a *escolha*, independente do motor estar ligado), `motor_ligado(config)` lê o `enabled` e `celular_reservado(config)` junta os dois. `motivo_celular_reservado(config)` devolve a frase que vai para a tela do lojista, com as origens e o número da porta.
- **A recusa de abrir a 1.7** está no começo de `_start_sms_services()` em `gaspar/app.py`: havendo reserva, a ponte não sobe, o motivo entra no log do painel e na linha de estado da aba Celular (`sms_api_var`), e o token da 1.7 continua visível para quem precisa dele. O botão «Ligar ponte de SMS» (`_on_sms_enabled`) também respeita a reserva: ele salva a vontade do lojista e escreve o aviso em vez de mandar nada ao celular.
- **O envio de teste do painel obedece a mesma regra** (`_on_test_send`), desde 21/11/2026. Antes dela o botão enfileirava no `_SmsBridge` parado: a janela lia «Teste de SMS enfileirado» enquanto nada saía, e o pedido ficava na gaveta à espera de a barra ser desligada — hora em que sairia sozinho, sem que ninguém tivesse voltado a pedir. Agora a reserva é consultada antes do `enqueue`, e o lojista recebe o motivo, uma linha no registro de eventos (com a frase do `motivo_celular_reservado`) e o caminho na tela — desligar o quadro **Mensagens pelo computador (barra 2.0)** da mesma aba. O botão continua sendo da 1.7: nada dele toca a API `/v2/messages`. **Estado deste texto (re-derivado em 27/11/2026 contra o tronco `77ea5547`):** a regra está **versionada** — entrou no squash do PR #16 (`234ca97`, 21/11/2026 19:26), ancestral do tronco de hoje. `_on_test_send` consulta `_motivo_celular_reservado()` antes de enfileirar (`gaspar/app.py:1405`, chamada na linha `1412`), e as duas provas vivem na suíte versionada (`tests/test_app.py:771` e `tests/test_app.py:791`, classe `CelularSmsTests` — o número da linha é o da árvore `a4906b2`, re-medido em 28/11/2026; contra `77ea5547` eram `760` e `780`). A palavra anterior — «árvore local de 21/11/2026, ainda não versionada», com a `master` `e314969` enfileirando sem aviso — estava vencida pelo próprio merge.
- **Quem liga depois de a 1.7 já estar de pé** também é coberto: `_start_messaging()` desliga a ponte 1.7 que já estava rodando e registra o mesmo motivo na tela.

O que a regra **não** faz, e o que ela custa, escrito para ninguém descobrir tarde:

- **Ceder não se desfaz sozinho.** Se o lojista desligar o motor 2.0, a 1.7 não volta a usar o celular sozinha nesta execução — ela volta quando o Gaspar reiniciar ou quando o lojista ligar a ponte na aba Celular. Quem cedeu precisa ser religado de propósito.
- **Bloco de ajustes não reserva nada.** Ter um `transport_settings.android_lan` no arquivo sem nenhuma origem apontando para `android_lan` deixa o celular livre para a 1.7. Só a escolha por origem conta.
- **A reserva olha a escolha, não a saúde do motorista.** Um balcão que ligar o motor com `android_lan` sem levar o pareamento para `segredo_sealed` fica com as duas pontas desligadas: a 1.7 cede o celular por causa da escolha, e o 2.0 recusa cada pedido — `health()` mede `disponivel: false` com o motivo «celular sem segredo de pareamento», e com a chave faltando «celular sem chave de criptografia; pareie o celular de novo». O lojista vê na aba Celular quem ficou com o aparelho e, desde a **B6-6** (21/11/2026), também o motivo que o próprio motorista deu: a linha fecha com «ainda nao esta pronto: celular sem segredo de pareamento». Quem prepara a máquina pela tela só digita a senha no campo **Segredo do pareamento**; quem vai por linha de comando ainda precisa selá-la no arquivo (receita em «Segredo só selado» abaixo).
- **O segredo de pareamento não migra sozinho.** `android_lan` não lê `sms_config.json`: quem já tinha a 1.7 pareada precisa levar a mesma chave para o `messaging.json`, selada pela chave da fila. Deixar a herança automática de fora foi escolha desta onda, para não importar em segredo um arquivo que o lojista pode querer desligar.

A prova são os 12 casos de `tests/test_messaging_convivencia.py` (motor desligado não reserva; origem a origem reserva e nomeia a origem na frase; as duas reservando aparecem as duas; `smtp_email` e `loopback` não reservam; grafia errada não reserva; um `SimpleNamespace` torto não derruba a consulta; a consulta não muta a configuração) mais os casos de painel em `BarraMensagens20Tests` (`tests/test_app.py`), que medem a árvore real do Tk: com reserva a ponte 1.7 fica com `started == 0`, `sms_server` é `None`, a linha de estado traz «cede a porta 49998» e o token continua lá. Do lado do balcão, `CelularSmsTests` fecha as duas metades do botão de teste — com o celular cedido o `enqueue` da 1.7 não é chamado e o aviso aponta o quadro onde desligar a barra; com o canal escolhido sendo a caixa de e-mail, o teste passa pelo `enqueue` uma vez, com `manual=True`, como sempre passou — **esses dois casos foram escritos na árvore local de 21/11/2026 e hoje estão versionados**: saíram no squash do PR #16 (`234ca97`, 21/11/2026 19:26) e vivem em `tests/test_app.py:771` e `tests/test_app.py:791` (re-derivado em 28/11/2026 contra o tronco `77ea5547` — a palavra «ainda não versionada» estava vencida pelo próprio merge; as linhas contam-se na árvore `a4906b2`, que empurrou o arquivo).

## Motor de mensageria 2.0

A Fase Alpha do Gaspar 2.0 está no repositório como `gaspar/messaging/`: uma fila SQLite única em que cada pedido leva a `origem` (de 2026-11-29 em diante, qualquer código no formato do contrato — `PDV`, `HUB`, `INK`, `CSO` são os apelidos que a tela já conhece, não a lista do que o motor aceita), com credenciais, cotas e trilha de eventos separados por origem, API local assinada em `127.0.0.1:8767` e a interface `SmsTransportDriver`, que devolve `aceito`, `recusado`, `incerto` ou `indisponivel`. O motor ainda não está ligado ao painel: o `messaging.json` de fábrica é desligado (`enabled: false` — se re-derivou em 28/11/2026 que isso é default do código, não arquivo escrito; ver a nota no fim deste parágrafo) e nenhum outro módulo do mascote importa o pacote. O que o lojista usa continua sendo a ponte de SMS da 1.7. **Corrigido em 21/11/2026 (Onda B6-A):** o `gaspar/app.py` passou a importar o pacote (dentro do mesmo `try` que protege a ponte de SMS, então pacote ausente ou quebrado só desliga a peça) e o `messaging.json` passou a escolher o motorista de cada origem. A frase continua valendo no que importa para o balcão: `enabled: false` é o padrão de fábrica, com o motor desligado nenhuma porta abre e nenhum motorista se monta, e o que o lojista usa hoje continua sendo a ponte da 1.7. O detalhe do ligamento está em «Ligamento por arquivo e convivência com a 1.7» abaixo. **Re-derivado em 28/11/2026 pela medição da bancada (#171), com perfil limpo em pasta de passagem:** duas palavras deste parágrafo estavam vencidas. Num perfil limpo o `messaging.json` **não nasce** — o desligado é o default do código (`gaspar/messaging/config.py:79`, na pasta resolvida em `gaspar/paths.py:28`) —, e o arquivo só passa a existir quando alguém o grava. E «nada de arquivo de estado nasce» não sobreviveu à medição: abrir o serviço já cria `messaging-vault.key` e `messaging.db` (com `-shm`/`-wal`), com a barra desligada e antes de qualquer `start()` (`gaspar/messaging/service.py:46-49`). O que o motor desligado não toca continua sendo o resto: nenhuma caixa postal é lida, nenhum celular é procurado e nenhuma das portas 49998/49999/8766/8767 aparece no censo do sistema.

**Porta única: vocabulário de origem aberto e a migração `user_version` 1 → 2, gravado em 2026-11-29.** A barra deixa de conhecer o balcão por lista fixa e passa a conhecê-lo por formato. `gaspar/messaging/model.py` tem `validar_origem()`, que canoniza (`strip().upper()`) e exige `^[A-Z][A-Z0-9_]{1,11}$` — código fora disso derruba o pedido com `origem invalida: use 2 a 12 caracteres (comece com letra maiuscula; letras, digitos ou _)`, em vez de somar mais uma linha na tela. `ORIGENS_CONHECIDAS` (`PDV`, `HUB`, `INK`, `CSO`) virou o que o nome diz: a lista de apelidos que a barra mostra, não o conjunto do que o motor aceita. O que estava preso à lista antiga foi aberto junto: `config.py` grava `transports` lidos do arquivo (uma origem nova ligada por arquivo entra sem editar código), `service.bind_transports` e `app._origens_da_barra` trabalham sobre a união do conhecido com o citado, e `dispatcher.run_once` percorre o banco (`store.origens_pendentes()`) em vez de percorrer a lista do código — origem sem pedido esperando não gasta checagem de meio. A fila foi o único lugar com trava de dados: o `CHECK (origem IN ('PDV','HUB'))` saiu do `_SCHEMA` novo e `store.migrar()` reconstrói a tabela `messages` num banco que já existe, guiado por `PRAGMA user_version` (a casa nunca lia essa variável; ela passa a ser o carimbo). A migração é idempotente e mede antes de tocar: `user_version >= 2` → não faz nada; tabela ainda não criada → não faz nada; sem a trava de origem → não reescreve; coluna que a casa conhece ausente → `StorageError` e nada é derrubado. Quando reconstrói, copia as 17 colunas nominais para `messages__v2`, **confere a contagem antes de derrubar a antiga** (diferença → descarta o temporário, levanta erro e a fila velha fica inteira), renomeia e recria os três índices; o construtor grava `PRAGMA user_version=2`. Prova: `tests/test_messaging_store.py` (banco v1 real, com texto cifrado de verdade, reaberto pelo código novo — linhas, `id`, conteúdo legível, índices e carimbo conferidos; reabertura não muda nada) e `tests/test_messaging_transport.py` (uma rodada bombeia origem que só existe no arquivo). A retrocompatibilidade é o ponto: nenhum balcão perde pedido, e o `usb_modem` continua fora.

A auditoria da Fase Alpha (PR #6) registrou seis requisitos obrigatórios para abrir a Fase Beta. Eles valem como item de partida, e a coluna da prova é o que fecha cada um. Gravado em 2026-11-20.

**Ondas B1 e B2, gravado em 2026-11-20.** D1 a D5 estão cumpridos nesta onda, e D6 está cumprido na `master` (PR #9, mesclado). As células da coluna da prova dizem o que foi medido, não o que se pretende medir. Vermelho antes do código: os testes desta onda rodados sobre a `master` sem as mudanças fecharam com 89 testes, 4 falhas e 5 erros. Verde na árvore medida: 465 testes OK (1 pulo, o caso de modo de arquivo que o Windows não executa) e cobertura 81% contra o piso de 70% — `store.py` 97%, `service.py` 96%, `config.py` 91%, `local_api.py` 90%, `vault.py` 84%. Correção de registro na linha D1: a gravação citava `find_inbound`, função que não existe no motor; os buracos reais eram `mark`, `resolve_uncertain` e `get_inbound`.

| # | Requisito | Onde | Prova de que foi feito |
| --- | --- | --- | --- |
| D1 | Ler ou mutar pedido e resposta pelo `id` também filtra por `origem`, para o isolamento PDV/HUB não depender só da camada de API. | `gaspar/messaging/store.py`: `mark`, `resolve_uncertain`, `get_inbound` e o `_raw_message` que os três usam; chamadores ajustados em `dispatcher.py` e `local_api.py` | **Cumprido em 2026-11-20 (Onda B2).** Cinco casos: o `id` de um pedido do PDV apresentado pelo HUB não muda a linha nem escreve evento, conferir dúvida do vizinho cai com `UnknownMessage`, resposta já entregue a um não aparece para o outro e a contagem por minuto separa as duas origens. |
| D2 | `/v2/health` deixa de responder sem credencial e mostra apenas o motorista da origem que pediu. | `gaspar/messaging/local_api.py` e `TransportRegistry.health_for` | **Cumprido em 2026-11-20 (Onda B2).** Pergunta sem credencial cai com `401`; autenticada, a resposta traz a própria `origem` e só o meio dela. `test_saude_de_um_nao_checa_o_meio_do_vizinho` conta 0 chamadas ao motorista do vizinho, e a sonda por origem reusa o cache da sonda geral. |
| D3 | Cota por janela móvel de 60 segundos ao lado da cota diária, que hoje vira à meia-noite local do balcão. | `gaspar/messaging/store.py`: `minute_count` ao lado de `day_count`; `per_minute_limit_per_origin` em `config.py`, cobrado em `local_api.py` | **Cumprido em 2026-11-20 (Onda B2).** Padrão de 20 pedidos por minuto por origem, teto nunca acima da cota do dia, cobrado antes da cota diária. `test_cota_por_minuto_e_por_origem` gasta o limite em segundos, leva `429` e deixa o vizinho livre; `test_a_janela_de_sesenta_segundos_deixa_o_pedido_antigo_para_tras` conta 3 dentro da janela e 0 no segundo 61. |
| D4 | O rótulo que casa a resposta do cliente passa a ser HMAC-SHA256 truncado, em vez de `SHA-256(domínio + valor + chave)`. | `gaspar/messaging/vault.py`: `tag` com subchave derivada (`_derive`) e domínio `tag-v2` | **Cumprido em 2026-11-20 (Onda B2).** Vetores fixos numa chave de teste: `zl1QeMSKjd1ge1w0` (destino), `18SVsje9JhiJpQHu` (`id_externo`), `RWzYueNEiHLsWnDl` (vazio); o mesmo número nunca dá o mesmo rótulo em domínios diferentes, e uma chave de fora não reproduz o rótulo de dentro. Medido na `master`: o mesmo par chave/número dava `IxJiBM0xFa8CPf-D`, e a conta usava a própria subchave que cifra o conteúdo. A troca muda o rótulo, como previa esta linha, e vale porque nenhuma fila desse motor chegou a existir num balcão. |
| D5 | A chave da fila nasce com ACL restrita ao usuário no Windows, e a falha de restringir aparece no estado em vez de sumir dentro do `chmod` que o sistema ignora. | `gaspar/messaging/vault.py`: `load_or_create`, `restrict_to_owner` e `Vault.permissoes_fechadas`, reportado por `MessagingService.status()` | **Cumprido em 2026-11-20 (Onda B2).** Num arquivo de chave criado em pasta temporária o Windows dava 3 acessos herdados (sistema, administradores e direitos do proprietário) e passa a dar 1, o do dono da conta. O `icacls` só fecha com o SID escrito `*S-1-5-…:F`: com o SID puro ele sai 1332 e nada muda. Na criação, recusa significa chave que não nasce e nenhum arquivo que sobra; numa chave que já estava lá o reaperto é brando, e a recusa aparece no estado como `chave_restrita_ao_dono: false`. Oito casos em `PermissoesDaChaveTeste`: os dois que leem a ACL real só rodam no Windows, e no lugar contrário entra o caso do modo 0600. |
| D6 | Os submódulos de `gaspar.messaging` entram na lista fixa dos dois specs de empacotamento e a presença deles é provada no pacote. | `packaging/windows/gaspar.spec`, `packaging/linux/gaspar.spec`, `packaging/verifica_pacote.py`, `tests/test_packaging_manifest.py` | **Cumprido em 20/11/2026 (Onda B1).** Medido no artefato, não na árvore: o `gaspar.exe` gerado na `master` sem a lista tinha 629 módulos congelados, 26 do Gaspar e **0** dos 13 da mensageria. Com a lista, são 646 módulos, 39 do Gaspar e **13/13**, sem que nenhum dos 15 da ponte de SMS tenha sumido (diferença conferida conjunto por conjunto: 0 perdidos). Os quatro módulos a mais que não são da mensageria são `sqlite3`, que o pacote da 1.7 não precisava congelar e a fila do 2.0 passa a precisar. A mesma varredura virou passo dos dois jobs de pacote (`Conferir os módulos da mensageria no pacote (D6)`) e o `tests/test_packaging_manifest.py` compara a lista dos specs com o conteúdo de `gaspar/messaging/` a cada Portão. **Acrescido em 20/11/2026 (Onda B3):** `gaspar.messaging.transports.smtp_email` entrou nos dois specs e a lista foi de 13 para 14 módulos; a presença dentro do executável continua provada pelo passo que varre o artefato, não pela lista. **Acrescido em 20/11/2026 (Onda B4):** `gaspar.messaging.transports.android_lan` entrou nos dois specs e a lista foi de 14 para 15 módulos — o guardão mediu os 15 contra os 15 arquivos de `gaspar/messaging/` no Portão. **Acrescido em 21/11/2026 (Onda B6-A):** `gaspar.messaging.convivencia` e `gaspar.messaging.transports.factory` entraram nos dois specs, que vão de 15 para 17 módulos listados contra os 17 arquivos de `gaspar/messaging/`. Esta onda é também a primeira em que a mensageria entra no grafo de importes do `gaspar/app.py` (dentro do `try`), então o PyInstaller passaria a congelá-la sozinho — a lista fixa continua, e a varredura do artefato é que prova a presença. |

**Nota da Onda B1 sobre o mecanismo do D6.** O texto original desta tabela dizia que o `try` de `gaspar/app.py` escondia o módulo do PyInstaller. Não esconde: a análise estática do PyInstaller enxerga `import` até dentro de função, e a prova está no próprio pacote da 1.7.4 — `gaspar.sms.audit`, `.e2e`, `.signing` e `.templates` saem no executável sem estar listados nos specs. O que deixa a mensageria de fora é outra coisa: hoje nenhum arquivo de `gaspar/` importa `gaspar/messaging/`, então ela não está no grafo e só entra por lista explícita. Quando a barreira for ligada no painel, ela deve entrar pelo mesmo tipo de `try` que hoje protege a ponte de SMS — e aí, se faltar módulo no pacote, o Gaspar desliga a peça em vez de reclamar na tela do lojista. Daí as duas camadas: lista fixa nos specs e varredura do arquivo gerado.

O que falta para a Fase Beta existir é o que a RFC aprovou e ainda não foi escrito: o motorista `usb_modem` (modem USB), o ligamento no painel e o app Android 2.0. Os outros dois meios já estão escritos: a ponte de e-mail (`smtp_email`), na Onda B3, e o canal local (`android_lan`), na Onda B4 — os dois descritos abaixo, nenhum dos dois ainda no painel nem escolhível em `messaging.json`. **Corrigido em 20/11/2026 (Onda B5):** dos três itens desta frase, o app Android 2.0 deixou de faltar — ele está escrito na árvore desta branch (o `android/` sobe para `versionCode 9` / `versionName '2.0'`, Java 8 puro, zero Play Services/Firebase, com a ponte de e-mail no aparelho, a chave por origem e a tela do lojista), com gate local verde (build, 109 testes unitários do app, lint sem erros) e a tela provada em emulador Android 13. O que **continua** faltando são os outros dois: o `usb_modem` e o ligamento no painel. E nada disso está publicado: o pacote no ar segue o 1.7 (código 8), a 2.0 não tem etiqueta nem release, e o motor continua desligado de fábrica — `enabled: false` é o default, porque num perfil limpo o `messaging.json` nem é criado (re-medido em 28/11/2026 pela bancada #171). O relato do que foi medido no aparelho está em [android/STATUS_ATUAL.md](../android/STATUS_ATUAL.md).

**Corrigido em 21/11/2026 (Onda B6-A):** desta frase continua de pé só o `usb_modem` (ainda sem motorista). O que mudou: os dois meios escritos **já são escolhíveis no `messaging.json`** — `transports` por origem e `transport_settings` por motorista, montados pela fábrica nova — e o ligamento entre o arquivo e o aplicativo existe (`gaspar/app.py` lê a configuração, liga o motor quando o arquivo manda e deixa a ponte 1.7 de fora quando o celular fica com o 2.0). Faltava o lojista fazer isso sem editar arquivo: **cumprido no mesmo dia pela Onda B6-6** (aba Celular / SMS). A descrição do caminho por arquivo está em «Ligamento por arquivo (`messaging.json`) — Onda B6-A» e a da tela em «A tela do lojista — Onda B6-6».

### Ponte de e-mail (`smtp_email`)

Gravado em 2026-11-20 (Onda B3). `gaspar/messaging/transports/smtp_email.py` traz o `EmailBridgeDriver`: em vez de contratar um gateway de operadora, o computador da loja escreve o pedido na caixa postal do próprio balcão e o celular, lendo a mesma caixa, dispara pelo chip — inclusive no 4G, fora do Wi-Fi da loja. A caixa postal é a fila.

**Chaveamento automático (Wi-Fi primeiro):** quando uma origem escolhe `android_lan`, a barra continua tentando o celular pela rede local em cada pedido. Se a tentativa comprovar que o celular não foi encontrado ou não respondeu antes de qualquer byte do pedido sair, e `smtp_email` estiver ligado, autorizado por `fora_do_alcance` e com SMTP mais IMAP/POP3 configurados, o mesmo pedido é tentado pela caixa. Recusa de conteúdo/configuração não muda de canal, e resultado `incerto` nunca cai no e-mail; isso evita duplicar um SMS que talvez já tenha sido enviado. A próxima tentativa volta a começar pelo Wi-Fi, portanto a recuperação da rede local não exige trocar a configuração. O app Android entrega os dois caminhos ao mesmo `SmsDispatch`, que deduplica pelo identificador do pedido.

Do lado do computador:

- **Escrever** é SMTP (`ssl` na 465, `starttls` ou `plano`), com a Senha de App sempre selada pelo `Vault` do motor. Nada de senha mestra em texto claro: `EmailSettings` só conhece `password_sealed` e `bridge_key_sealed`, e o `to_dict()` grava os dois já selados — quem escrever o `messaging.json` (Onda B6) não tem como pôr a senha aberta sem trocar o tipo. **Fechado em 21/11/2026 (Onda B6-A):** até aqui o campo em claro era ignorado em silêncio por quem lia o bloco — o lojista escrevia `password`, nada reclamava e a ponte nascia sem senha. Agora a fábrica recusa por conteúdo: um bloco que traga `password` ou `bridge_key` em claro não monta o motorista, e a mensagem nomina o campo e o conserto (`password_sealed`) sem nunca escrever o valor no log.
- **Ler** prefere IMAP com cursor de `UID` e cai para POP3 quando só existe POP3. Cada recado já lido leva um carimbo (o `Message-ID`, ou a impressão SHA-256 do corpo quando ele falta) e o que a ponte aprendeu é pouco e limitado: 400 carimbos lidos e 200 recibos. O arquivo é o caminho que `state_path` receber — com `state_path` vazio a ponte funciona, mas esquece o cursor entre uma execução e outra. Cabe à Onda B6 apontar esse caminho para a pasta de dados do usuário. **Feito em 21/11/2026 (Onda B6-A):** sem `state_path` no bloco, a fábrica escreve `<pasta de dados do Gaspar>/bridge-smtp.state` — a mesma pasta da fila e da chave, respeitando `GASPAR_HOME`. Medido: montar a ponte e consultar a saúde dela não criam o arquivo; a primeira escrita é a barra fechando e gravando o cursor.
- **O corpo** é um envelope AES-256-GCM em base64 de uma linha só, com a chave da ponte também selada no cofre. Assunto e `Message-ID` carregam só o identificador do pedido, e o `To` é a caixa do balcão: o número do cliente não aparece em claro em nenhum byte do e-mail, e há teste para isso.
- **Os quatro desfechos** valem aqui, com um refinamento: a falha é classificada pela etapa. Conexão recusada, login recusado ou recusa explícita do servidor são `recusado` (nada chegou ao servidor, refazer é seguro); cair no meio do envio é `incerto` (o pedido pode ter passado, e a barra nunca reenvia sozinha). Um comprovante que chega depois pela mesma caixa resolve o `incerto` sem reenviar.
- **`health()` não abre conexão nenhuma**, de propósito: ela responde pelo estado da configuração. É por aí que o painel e o `/v2/health`, quando a ponte estiver ligada, poderão dizer se ela está de pé sem gastar uma ida ao servidor de e-mail a cada consulta.

A prova de que a ponte desligada não fala com o mundo é `tests/test_messaging_email.py`: `ZeroConexaoTeste` monta o motorista **sem** dublês — então são os caminhos reais de saída do módulo que estão na mira — com oito pontos da biblioteca padrão gravando e recusando (`smtplib.SMTP`, `smtplib.SMTP_SSL`, `imaplib.IMAP4`, `imaplib.IMAP4_SSL`, `poplib.POP3`, `poplib.POP3_SSL`, `socket.create_connection`, `socket.getaddrinfo`), e exige lista vazia depois de `health`, `submit`, `poll_inbound`, `resolve_uncertain` e `shutdown`. Um teste irmão liga a ponte e confere que o mesmo gravador registra exatamente uma tentativa, nomina o servidor e o endereço (`smtplib.SMTP_SSL smtp.test.invalid` na saída, `imaplib.IMAP4_SSL imap.test.invalid` na leitura) — sem essa contra-prova, o verde de antes poderia ser decorativo.

Cobertura medida no gate local (Python 3.13, `GASPAR_HOME` em área de passagem): 53 testes em `test_messaging_email.py`, 498 testes no total, `smtp_email.py` em 91% e o repositório em 82% contra o piso de 70% do Portão.

A ponte ainda é código vivo mas não instalado: nada em `config.py`, `local_api.py` ou no painel a referencia, então nenhum balcão a aciona hoje. O ligamento (escolher a conta, testar o acesso, mostrar o estado na aba Celular) é a Onda B6. **Cumprido no código em 21/11/2026 (Ondas B6-A e B6-6):** escolher a conta e acionar a ponte já existe — pelo `messaging.json` na B6-A (com `enabled: true` e `transports.HUB = "smtp_email"`, a fábrica monta o motorista, aponta o estado para a pasta de dados e a fila despacha por ele) e, desde a B6-6, **o painel também a referencia**: a caixa de e-mail da loja é uma das opções do seletor e a janela dos ajustes escreve a conta. O que falta hoje tem um nome só: a **validação contra uma caixa postal de verdade** — a tela da B6-6 (21/11/2026) deixou de ser falta, mas nenhum teste daqui substitui aquela prova.

**Ela também entrou na lista de empacotamento (D6).** Como o PR #9 já está na `master`, o guardão `tests/test_packaging_manifest.py` compara a lista dos dois specs com o conteúdo de `gaspar/messaging/` a cada Portão — um módulo novo sem linha no spec deixa o Portão vermelho. Esta onda acrescenta `gaspar.messaging.transports.smtp_email` nos dois specs: a mensageria passa de 13 para 14 módulos listados, e a varredura do arquivo gerado (o passo `Conferir os módulos da mensageria no pacote (D6)` dos dois jobs de pacote) é quem prova a presença dentro do executável, não a lista.

### Canal local (`android_lan`)

Gravado em 2026-11-20 (Onda B4). `gaspar/messaging/transports/android_lan.py` traz o `AndroidLanTransportDriver`: a barra de mensagens 2.0 passando a falar com o celular que **já está pareado** na rede local da loja, pelo mesmo TCP da 1.7. Não é canal novo — é o velho canal com uma entrada a mais.

O que foi medido antes de escrever, no código publicado do aplicativo Android (`GatewayListenerService.java`, `E2ECrypto.java`, `SmsReceiptSender.java`): o celular é o **servidor** TCP na porta 49998; o quadro é de quatro bytes com o tamanho, corpo cifrado com AES-256-GCM pela chave do pareamento (`crypto.key_from_base64`: base64, SHA-256 se curta, 32 bytes); dentro vai o pedido `{action, number|envelope, id, ts, base, seq}`; o envelope ponta a ponta usa EC P-256 efêmero + HKDF-SHA256 e **tem como AAD o `id` da mensagem em ASCII**; e o ACK só é escrito depois do `SmsManager.sendTextMessage`. Nada de `gaspar/sms/` foi alterado — o módulo novo **importa** `crypto`, `e2e`, `protocol` e `discovery` da v1.7 e escreve só o enquadramento e a leitura do ACK, que é onde o `origem` precisa entrar (o `PhoneClient.send()` da 1.7 não tem como carregá-lo).

- **`origem` (PDV ou HUB) vai no comando e dentro do envelope.** O aplicativo 1.7 lê as chaves que conhece com `optString`/`optLong` e ignora as outras, então o campo extra não quebra nenhum aparelho já instalado — é isso que permite mandar a barra nova para o balcão sem obrigar ninguém a atualizar o celular.
- **Número e texto só existem dentro do envelope** fechado na chave pública do celular. `exigir_e2e` nasce **ligado**: um aparelho que ainda não entregou a chave pública é recusado (`recusado`), em vez de receber o pedido em claro como na 1.7. O modo antigo continua disponível para quem escrever `exigir_e2e: false`.
- **A sequência é crescente e o celular recusa a que for igual ou menor que a última vista** (`error: "pedido repetido"`). É essa recusa — medida no código do app, não presumida — que transforma `recusado` em prova de que nada saiu duas vezes. Por isso um pedido `incerto` nunca é reenviado por este motorista, e a rodada de endereços para no primeiro `incerto`: empurrar o mesmo quadro no próximo IP seria duplicar o SMS e a cobrança do lojista.
- **Os quatro desfechos:** `aceito` quando o celular respondeu `ok`; `recusado` enquanto nada chegou ao rádio (meio desligado, sem pareamento, sem chave, sem endereço na rede, texto que o UTF-8 não escreve, recusa dita pelo próprio aplicativo); `incerto` quando o quadro foi empurrado na conexão e a resposta não voltou; `indisponivel` quando falta segredo de pareamento à origem.
- **Credencial por origem é meia-verdade hoje, e está escrita como tal.** `LanSettings` aceita `segredos_por_origem` e cai para o `segredo` único quando a origem não tem a sua, porque o aparelho 1.7 guarda **uma** chave por dispositivo em `SharedPreferences`, em texto claro. O isolamento real de credenciais no canal Wi-Fi só existe quando o APK 2.0 (Onda B5) passar a guardar uma por origem. Os testes desta onda provam o que o código já faz — cada origem usa o segredo que tem, e na falta usa o comum — e não provam o que ainda não foi escrito. **Acrescido em 20/11/2026 (Onda B5):** a metade do celular foi escrita. O app 2.0 guarda o segredo do PDV e o do Hub em entradas separadas (`gateway_shared_secret_pdv` / `gateway_shared_secret_hub`, lidas por `SmsPreferences.getGatewaySecretFor`) e abre uma por vez — a chave que descifra o recado é a autora, e a origem declarada dentro do pedido ainda tem de bater com ela (`PareamentoPorOrigem`), no Wi-Fi e na ponte de e-mail pela mesma chave. Medido no aparelho: as duas chaves gravadas e lidas por origem, e a linha do painel mudando de "Nenhum computador está ligado" para "PDV e HUB". Duas coisas esta nota **não** muda: o armazenamento continua `SharedPreferences` em texto claro (a cifra de Keystore do app 2.0 cobre a senha do Wi-Fi e a senha do aplicativo, não o segredo de pareamento), e como o QR de pareamento não carrega origem (`CARACORE-SETUP|ip|porta|chave|token|licenca`), o caminho de um pareamento por QR segue sendo chave única — que é exatamente o caso em que a queda para o `segredo` comum continua viva.
- **A volta é por comprovante, não por resposta.** `abrir_comprovante()` abre exatamente o blob AES-GCM que o app 1.7 POSTa em `/api/mobile/receipt`, tenta cada credencial (a da origem e a comum), traduz `sent/delivered/failed` para os estados da fila e guarda no máximo 200 em memória, por ordem de chegada. `resolve_uncertain()` responde só o que o celular contou e nunca reabre a rede.
- **`health()` não abre conexão nem faz descoberta**, de propósito: lê só a configuração, para o painel poder perguntar sem incomodar ninguém na rede. Quem abre soquete é `submit()`.

A prova é `tests/test_messaging_lan.py` (66 testes): o grupo `SaudeTeste` monta o motorista com **oito pontos da rede travados** (`socket.create_connection`, `socket.socket`, `socket.getaddrinfo`, `android_lan.discover` e os demais) e exige lista vazia de tentativas depois de `health`, `submit` desligado e `resolve_uncertain` — com teste irmão que liga o meio e confere que o mesmo gravador registra a tentativa, senão o verde seria decorativo. `PontaAPontaTeste` sobe um **aplicativo Android de mentirinha em TCP real em 127.0.0.1**, com par de chaves P-256 de verdade: ele abre o envelope com a chave privada, confere o AAD e devolve o ACK cifrado pelo mesmo caminho. É nesse grupo que se prova que o número e o texto não aparecem em claro no comando, que PDV e HUB chegam marcados cada um pela sua credencial, que a credencial de fora não abre a caixa e que celular mudo ou lento deixa o pedido em dúvida com o comando recebido **uma** vez.

Sonda de mutação (`.auditoria/b4_mut.py`, registro em `.auditoria/b4_mutacoes.log`): catorze quebras de uma propriedade cada — `origem` fora do comando, `origem` fora do envelope, uma credencial só para todas as origens, dúvida virando recusa, dúvida reenviada no endereço seguinte, sequência que não sobe, meio desligado que envia mesmo assim, comprovante sem teto, envelope opcional, `health()` abrindo rede, recusa de sequência ignorada, texto impossível maquiado com `errors="ignore"`, comprovante que não se reordena e cabeçalho de quadro perdido. **14/14 vermelhas**, cada grupo voltando a verde depois de restaurar. Fica a armadilha achada no caminho, porque ela morde de novo: uma mutação que troca `!=` por `==` não muda o tamanho do arquivo, e o `.pyc` é invalidado por (mtime em segundos, tamanho) — a primeira versão da sonda deu verde falso por ler o bytecode da rodada anterior. A sonda agora apaga `__pycache__` e roda com `PYTHONDONTWRITEBYTECODE=1`.

Cobertura medida no gate local (Python 3.13, `GASPAR_HOME` em área de passagem): `android_lan.py` em 99% (sobram a descoberta UDP real e dois ramos de rede que o soquete de mentira não reproduz), 590 testes no total e o repositório em 83% contra o piso de 70% do Portão.

Quando esta seção foi escrita (Onda B4) o canal era código vivo mas não instalado: nada fora dos testes referenciava `android_lan`, e quem enviava SMS pela rede local ainda era a ponte 1.7. **Isso mudou.** A escolha do motorista por origem na configuração, o estado na aba Celular e a rota do comprovante até `abrir_comprovante` foram abertos como Onda B6. **Cumprido em 21/11/2026 (Ondas B6-A e B6-5):** a escolha por origem no `messaging.json` existe e é ela que decide quem fica com o celular pareado — com `enabled: true` e uma origem em `android_lan`, a fábrica monta o motorista, o painel (`gaspar/app.py`) liga a barra e a ponte 1.7 cede a vez (ver «Convivência com o motor 2.0 (a porta 49998)») — e a volta do celular chegou ao `abrir_comprovante` (ver «A volta do celular (porta de comprovantes)»). Faltava o estado na aba Celular em linguagem de lojista: **cumprido no mesmo dia pela Onda B6-6** (seletor por origem, cinco frases de status e **Testar acesso**). Continua sem instalação: `enabled` nasce `false`, então nenhum balcão aciona nada disso antes de escolher.

**Também entrou na lista de empacotamento (D6):** `gaspar.messaging.transports.android_lan` nos dois specs, que passam de 14 para 15 módulos listados.

### Emoji, payload enxuto e o que pode ficar no registro — onda de 29/11/2026

Gravado em 2026-11-29. A pergunta da onda cabe numa frase do balcão: **o lojista pode escrever emoji na mensagem?** Pode, até 480, e nada do protocolo quebra — isso foi medido antes de mexer em qualquer arquivo (sonda em `.auditoria/emoji-480-29-11/sonda.py`). O que se mudou depois foi o que a medição achou de verdade: duas saídas por onde a frase de um servidor de e-mail podia levar um segredo para a tela, e o estouro cru de um emoji escrito pela metade.

**A régua é a mesma nos três pontos, e ela conta caractere, não byte nem unidade UTF-16.** `MAX_TEXTO = 480` (`gaspar/messaging/model.py:54`) é comparado com `len(text)` (`model.py:98`), que em Python conta **code points**; a ponte 1.x faz o mesmo (`gaspar/sms/bridge.py:67`, `len(text) > 480`); e o corte na leitura do e-mail (`transports/smtp_email.py:763`) é fatia de string, portanto também por caractere. Medido com um emoji astral (😄): 1 caractere, 2 unidades UTF-16, 4 bytes UTF-8. Com uma família escrita com ZWJ (👨‍👩‍👧): 5 caracteres, 8 unidades UTF-16, 18 bytes. Consequência prática: 480 emojis de verdade passam (são 960 unidades UTF-16 e 1.920 bytes — quem medisse por qualquer outra régua recusaria uma mensagem que o Gaspar aceita), e o 481º é recusado com a frase que nomeia o número (`mensagem longa demais (maximo 480 caracteres)`). **A assimetria com as duas pontas Java é real e continua sendo decisão do dono:** `GasparFilaService.textoValido` no PDV (`pdv-apps/src/main/java/br/com/caracore/pdv/integration/gaspar/GasparFilaService.java:138`) e `SmsDispatch` no aplicativo (`android/src/main/java/br/com/caracore/pdv/sms/SmsDispatch.java:13`, comparado em `:100`) medem `String.length()`, que é UTF-16 — os dois são **mais duros** que o Gaspar com emoji (480 emojis = 960 unidades > 480). O que passa na barra passa nos dois; o contrário não. Nadar contra isso exigiria mover um pin do contrato; o que se fez aqui foi deixar a diferença medida, nomeada e na fila de polimento como **L3**.

**Re-derivado em 29/11/2026: o celular também recusa, e a recusa volta escrita.** A tela do aplicativo tem barra própria (`SendSmsActivity.java:47`, «Mensagem acima de 480 caracteres») e o motorista devolve o que o celular respondeu: `_classificar` (`gaspar/messaging/transports/android_lan.py:470`) transforma o campo `error` do ack em `rejected(erro[:200])`, que vira o `motivo` da fila. Consequência prática, no sentido honesto: um texto de 241 a 480 emojis **não é truncado em lugar nenhum** — ele morre no PDV antes de sair, ou morre no celular e volta como recusa lida. Truncamento silencioso existe num único ponto do produto: a tesoura de 480 na **leitura** do e-mail, declarada acima.

**Quatro frases para o mesmo número, medidas uma por uma.** `mensagem longa demais (maximo 480 caracteres)` na porta 2.0 (`gaspar/messaging/model.py:99`); `mensagem acima de 480 caracteres` na ponte 1.x (`gaspar/sms/bridge.py:68`) e **a mesma frase** no despachante do app (`SmsDispatch.java:24`); `Mensagem acima de 480 caracteres` na tela do app (`SendSmsActivity.java:47`, maiúscula diferente); e `O aviso não foi guardado: o texto do aviso tem N caracteres e o Gaspar aceita no máximo 480. Encurte e mande de novo.` no PDV (`GasparFilaService.java:139`). Não se mexe nisso nesta onda — é cara e não muda o teto — mas fica gravado para o suporte: **a mesma reclamação chega ao balcão com quatro redações**, então a ajuda tem de apontar o número (480) e não a frase.


**O emoji não vai cru para a internet.** No caminho de e-mail, o corpo é o envelope AES-256-GCM em base64 de uma linha só — ASCII puro por construção — e o assunto é `GASPAR <ORIGEM> <id do pedido>`. Medido **com o construtor do próprio produto** (`_corpo_do_pedido` → `selar_envelope` → `_mensagem().as_bytes()`) num pedido de 480 emojis: envelope de 2.792 bytes, recado inteiro de **3.087 bytes** na fita, `isascii()` verdadeiro, assunto `GASPAR PDV <id>` — e nem o número do cliente nem o texto aparecem em nenhum byte. No caminho do celular, o quadro é `_quadro()` do motorista: **2.065 bytes** com o texto inline (sem envelope) e **2.936 bytes** com o envelope ponta a ponta, contra um `MAX_FRAME` de 65.536 — folga de mais de 62 mil bytes. Os dois números oscilam alguns bytes a cada passada (carimbo de tempo, nonce da cifra); o que não oscila é a ordem de grandeza. **Correção declarada:** esta seção dizia 3.145 bytes no e-mail e 1.960 bytes no celular; os dois eram de uma sonda que montava o JSON e o MIME à mão, sem chamar `_mensagem`/`_quadro` — os valores acima são os que o produto produz. No `gaspar/sms/audit.py` nada muda: a trilha continua com a lista nominal de campos, o conteúdo proibido continua proibido e todo valor escrito é truncado a 64.

**O corte de leitura não parte emoji no meio.** Como a régua é por caractere, a tesoura só cai entre caracteres: 700 emojis viram exatamente os 480 primeiros, ainda encodáveis em UTF-8. O caso feio — a barra caindo dentro de uma família ligada por ZWJ — foi escrito como teste: sai texto válido de 480 caracteres com um glifo incompleto no fim, nunca estouro. É limitação declarada de exibição, não de protocolo.

**Achado e corrigido: emoji partido ao meio estourava cru.** Um sobrogate solto (o que um JSON escrito com `\ud83d` devolve) passava pela porta e estourava em `selar_envelope` com `UnicodeEncodeError`; o texto do estouro — `surrogates not allowed`, com o pedaço do emoji dentro — era o que ia para o motivo da fila e para o log. Agora o e-mail recusa com a **mesma frase** do canal do celular (`a mensagem tem caracteres que o celular nao aceita`, `transports/smtp_email.py:557`), o motivo sai em ASCII e nada meio-emoji sai pela caixa. Provado por teste e por mutação (trocar a frase ou deixar o estouro voltar acende dois casos). **O que não mudou de propósito:** a porta (`normalizar_texto`, `model.py:98`) continua aceitando o sobrogate solto — a régua dela é o tamanho, e o caractere impreenchível só é barrado na saída, com motivo limpo e sem rastro. Fechar a porta mexe nos pins `model.py`/`local_api.py` do contrato do PDV, então é **decisão do dono**: entrou na fila de polimento como **L1**.

**Achado e corrigido: o servidor podia ecoar a senha de app no motivo.** `smtplib` e `imaplib` colocam a resposta do servidor no texto da exceção, e alguns servidores devolvem no erro o que receberam na autenticação. Esse texto era escrito cru em `ultimo_erro` → `health()` → painel, e no motivo do `recusado`/`incerto` que vai para a fila e para o log. Entrou um dono único para isso: `_razao()` (`transports/smtp_email.py:522`), aplicado em `submit`, `testar_acesso`, `_sondar_leitura` e `poll_inbound`. Ela tira os dois valores selados, a senha como foi digitada **e** a senha em base64, troca por `***`, escapa o que não tem como virar UTF-8 e corta a 200. Prova: dublês que respondem com a sentinela da senha no login, na recusa, no meio da entrega e na leitura — a senha não aparece em `motivo`, `ultimo_erro`, `health().reason`, `describe()` nem na sonda de acesso (mutação que desliga a faxina acende três casos).

**A borda do registro fora do e-mail, medida arquivo por arquivo.** O log do app é `gaspar/eventlog.py`: linha `AAAA-MM-DD HH:MM:SS - rotulo: mensagem` (`:28`), arquivo com teto de 1.000.000 bytes (`MAX_BYTES`, `:9`) que roda para `.txt.1` em `:47` — não é poço sem fundo. A ponte 1.x nunca escreve número nem texto: as oito linhas de log do arquivo passam por `_label(job)` (`gaspar/sms/bridge.py:322`), que devolve `recipient_tag[:8] or job.id[:8]` — carimbo opaco de 8, não o destino (`:164`, `:177`, `:336`, `:367`, `:393`, `:427`, `:439`, `:452`). No pacote da fila 2.0 não existe um `print(` sequer (varrido `gaspar/messaging/`: zero ocorrências), e no aplicativo nenhuma chamada `Log.d/v/i/w/e` leva senha, token, segredo ou corpo da mensagem (varrido `android/src/main/java`: zero). O que **pode** carregar texto de fora para a tela são três pontos, e eles ficam registrados como **L4**: o motor grava `str(exc)[:120]` na barra (`gaspar/messaging/dispatcher.py:85`), `str(exc)[:64]` no campo `reference` do pedido (`:102`) e `str(exc)[:200]` na health (`:112`); o motorista do celular escreve a fala da rede no motivo (`android_lan.py:448`, `[:80]`) e na sonda de acesso (`:310`, `[:60]`); `_classificar` escreve o `error` do celular (`:470`, `[:200]`). Nenhum caminho do produto coloca segredo numa exceção de soquete ou num ack — a faxina do e-mail é a única que trata credencial porque a única credencial que sai do computador é a de e-mail —, mas **o motor não conhece os segredos de ninguém**: quem trata é o motorista. A escolha de centralizar ou não isso fica com o dono.

**A prova que faltava: a fila de verdade, não o motorista sozinho.** Sondado em `.auditoria/emoji-480-29-11/` com `MessageStore` real, `Dispatcher` real e um servidor de mentirinha que devolve a senha no erro: a linha do pedido, o rastro (`events.motivo`), o `motivo` que a API devolve ao produto (`Message.to_public_dict`) e a frase da barra saem sem a senha crua, sem a senha em base64 e sem os dois valores selados; o arquivo `messaging.db` (e o `-wal`) não contém a senha, **nem o número do cliente, nem o texto do recado** — os dois continuam selados no cofre da fila, e o diagnóstico («credencial») continua legível no disco. O achado da sonda não foi um vazamento: foi que essa cadeia inteira **não tinha teste**. Entrou como grupo novo `FilaNaoGuardaSegredoTeste` (`tests/test_messaging_email.py:1232`), quatro casos: recusa que ecoa a senha, dúvida no meio da entrega, o arquivo da fila limpo, e o recado com emoji que volta inteiro do selo (480 emojis passam por `enqueue` → cofre → fila → motorista sem perder peça). Mutação que esvazia o `_razao()` (lista de segredos trocada por lista vazia) acende **3 dos 4** — o quarto é o do emoji, que não depende da faxina, e por isso continua verde. Arquivo restaurado byte por byte e conferido com `cmp`.

**Como a ponte trata o que já foi lido — e o que ela deliberadamente não faz.** A leitura é sempre `SELECT` + `UID SEARCH` + `UID FETCH (BODY.PEEK[])` + `LOGOUT` (`smtp_email.py:847`). `BODY.PEEK[]` é o verbo que **não** marca como lido no servidor, e não existe um único `STORE`, `COPY`, `MOVE`, `APPEND` ou `EXPUNGE` em `gaspar/` (varrido por grep: zero ocorrências). Consequência honesta, escrita sem maquiagem: **a caixa postal do balcão acumula** — os recados ficam lá com a marca de não-lidos, porque a prova do que o celular respondeu continua disponível e o programa do lojista não mexe nos dados dele. O que a ponte guarda para não reler é pouco e tem teto: o cursor de UID, 400 carimbos de `Message-ID` (`LIMITE_LIDOS`, `smtp_email.py:88`) e 200 recibos (`LIMITE_RECIBOS`, `:89`); o carimbo mais antigo sai da lista e, se um recado velhíssimo aparecer de novo, ele pode ser lido duas vezes — o teto é o preço de não crescer para sempre. O arquivo de estado guarda só o carimbo opaco: número do cliente, endereço do celular e endereço da loja não entram (teste que abre o JSON gravado e procura os três).
**Alavanca que não existe hoje, e por quê:** um botão opcional "mover para *Lido*/arquivo depois de conferir o carimbo" manteria a caixa limpa no provedor, mas escreve na caixa do operador e não tem como ser medido sem a caixa Gmail real da bancada #171. Virou a linha **L2** da fila de polimento, com nome de decisão do dono, não como item já feito.

**Prova desta onda.** `tests/test_messaging_email.py` foi de **63 casos no tronco para 91 na árvore**: 20 são desta onda — 16 no grupo `EmojiEProtecaoTeste` (`tests/test_messaging_email.py:1004`) e 4 no grupo novo `FilaNaoGuardaSegredoTeste` (`:1232`) —, e os 8 restantes vieram da onda da chave horas antes (5 em `ForaDeAlcanceTeste`, 2 realocados em `ZeroConexaoTeste`, 1 em `EnvioTeste`) — contagem medida por `grep -c "    def test_"` no blob do tronco contra a árvore, classe por classe. Os 20 novos cobrem: a barra por code point (480 passa, 481 recusa, família conta por peça), a fita ASCII sem número nem texto, os oito porteiros do payload, o corte que não quebra UTF-8, a recusa do meio emoji com a frase par do celular, os três ecos de senha, a caixa que nunca recebe verbo de mudança, e a fila real que grava motivo limpo e arquivo sem dado pessoal. Os dublês ganharam guarda: `ServidorIMAP` agora nomeia o verbo (`store`, `expunge`, `copy`, `move`, `delete`) em vez de estourar com `AttributeError`, grava o item pedido no FETCH e o `ServidorPOP3` recusa `dele`. Sonda de mutação em `.auditoria/emoji-480-29-11/mutantes.py`: **8/8 vermelhas** (faxina do motivo desligada, meio emoji estourando, corte passando da barra, assunto carregando o texto, porteiro de dado pessoal a mais, teto de lidos removido, `expunge()` na leitura, barra da porta em 481), cada uma restaurada por byte e conferida.

**Gate medido no recongelado (29/11 às 08:03Z).** Os 24 arquivos do lote foram congelados por SHA-256 e a régua rodou nessa árvore: `Ran 823 tests in 188,111 s`, `OK (skipped=1)`, `EXITCODE_TESTS=0`; o `coverage report --fail-under=70` fechou em `TOTAL 7732 1203 84%` com `EXITCODE_COVERAGE=0`. Zero `WinError 10053` no log da passada. O pacote `gaspar/messaging` está em **2.672 sentenças / 153 de fora = 94%**; `smtp_email.py` em 560/47 = 92% e `model.py` em 127/3 = 98%. A contagem bate com a previsão da onda: 819 + os 4 casos novos da fila = **823**. Duas ressalvas declaradas: **(a)** o placar de 819, medido às 07:46, foi vencido pela própria onda (a árvore mudou depois dele) e não vale como prova; **(b)** estes números são gravados dentro deste `tecnico.md`, que é um dos 24 congelados — a soma deste arquivo muda depois do gate, os outros 23 permanecem byte a byte iguais ao congelado, e nenhum teste lê este manual (`tests/test_isolamento.py` e `tests/test_padroes_desligados.py` só citam o caminho em mensagem de asserção), então o placar continua sendo o da árvore de código que foi testada.

**Do lado do PDV (29/11, mesmo dia).** O contrato congelado foi realinhado com a árvore real do Gaspar e a prova fechou nos dois instrumentos: `scripts/contratos/verificar_contrato_gaspar.py` devolve **40 OK, 2 avisos, 0 falhas** (os dois avisos são os de sempre — a sujeira declarada dos quatro pinos e a docstring do `signing.py`), e a trava Java `GasparContratoOficialTest` roda **9 testes com 0 falhas, 0 erros** (`BUILD SUCCESS` em 1:03 com `-am`, `target 25`; a estação precisa de `JAVA_HOME` no JDK 25 porque o JDK padrão é o 21 e o build morre em `invalid target release: 25`). O que mudou no contrato: o `README.md` ganhou o parágrafo que diz que o **480 é o mesmo número com duas réguas** (code point na barra, unidade UTF-16 no PDV e no aplicativo); o `procedencia.json` ganhou o bloco datado `reconferencia_2026_11_29_onda_emoji` e a lista `arquivos_sujos_medidos_2026_11_29` com os **24** arquivos do lote; o `GasparContratoOficialTest.java` ganhou `reconferenciaDaOndaDo480()`, que exige que o bloco nomeie os arquivos, a unidade de contagem e a saída do cliente; e o `SHA256SUMS` teve regravadas as duas linhas que mudaram (README e procedência), em LF como o blob do repositório. Duas honestidades registradas: **(a)** `arquivos_sujo_no_gaspar` **continua sendo só dos pinos (4)** — a trava Java amarra essa lista aos pinos marcados `alterado_na_arvore` e aos `pins_intactos_na_arvore`, então a sujeira inteira do lote entrou como campo novo e nomeado, não no lugar do existente; **(b)** a primeira versão do bloco dizia «oito arquivos de tests/», número que eu não tinha medido — foi corrigido no mesmo dia para os **três** arquivos que de fato mudaram de bytes depois do congelado das 07:17 (`transports/smtp_email.py`, `tests/test_messaging_email.py`, este manual). Nenhum pino se moveu, nenhuma recusa foi remedida por sonda, e o **L3 continua aberto**: o contrato agora mede e nomeia a diferença de régua, a escolha de quem aperta é do dono.

### Rodamapa de configuração: o que uma versão mais nova não apaga — onda de 29/11/2026

Gravado em 2026-11-29. A pergunta da onda: **se o balcão instalar a 2.0 e depois voltar para a versão anterior, o arquivo de ajuste sobrevive?** A medição respondeu que não — e respondeu antes de qualquer mudança. Os três carregadores de preferência faziam a mesma coisa: liam o JSON, copiavam para o objeto **só o que a lista de campos da própria versão conhece** e, ao regravar, escreviam essa lista (`gaspar/config.py:62`, `gaspar/sms/config.py:199-218`, `gaspar/messaging/config.py:239-242`). Uma chave escrita por uma versão mais nova — ou por alguém à mão — era lida, ignorada e **excluída do arquivo** na primeira gravação. Na ponte de SMS era pior que um esquecimento: `load_config()` termina em `config.save(target)` (`gaspar/sms/config.py:266-267`), então o simples abrir do programa reescrevia `sms_config.json` sem o que não constava da lista. Efeito prático no rollback: o primeiro campo novo que a 2.x acrescentar a um desses arquivos é apagado pela versão antiga na primeira inicialização dela, sem aviso e sem rastro — e o usuário não tem como saber que perdeu um ajuste.

**O que mudou.** Cada um dos três objetos ganhou um bolso chamado `desconhecidas` (`gaspar/config.py:41`, `gaspar/sms/config.py:74`, `gaspar/messaging/config.py:98`) que guarda o que a versão não conhece e devolve igual ao regravar. A mesclagem é `{**extras, **conhecidos}` — **o campo conhecido sempre vence** uma chave de mesmo nome, para um arquivo torto não conseguir trocar um valor do programa por fora. `to_dict()` da barra continua puro (não injeta o bolso no contrato), o bolso nunca vai para o arquivo como chave literal e um arquivo que não tem nada de estranho continua saindo byte a byte como saía antes. Nenhum campo antigo foi removido, renomeado ou reordenado; nenhuma chave existente deixou de ser lida.

**Prova, do vermelho ao verde.** Cartilha nova: `tests/test_preserva_chaves_alheias.py`, **11 casos** em três grupos (um por arquivo). Contra o código **sem** a mudança: `Ran 11 tests in 0,220 s` / `FAILED (errors=5)`, e os cinco erros são a mesma coisa — `KeyError: 'ajuste_de_versao_futura'` no `json.loads` do arquivo regravado (log em `.auditoria/rodamap-29-11/vermelho.log`): a chave alheia foi destruída, exatamente como a auditoria previa. Contra o código corrigido: `Ran 11 tests in 0,185 s` / `OK` (`verde-cartilha.log`). Os casos cobrem também o que não pode quebrar: arquivo limpo não ganha a chave nova; regravar duas vezes dá o mesmo byte; campo conhecido vence a chave de mesmo nome; arquivo torto continua caindo no padrão desligado; o `load_config()` da ponte — que é o que regrava sozinho — preserva; e os blocos de motorista (`transports`, `transport_settings`) voltam inteiros.

**Gate da casa na árvore desta onda.** `Ran 834 tests in 302,616 s`, `OK (skipped=1)`, `GATE_EXITCODE=0`; `coverage report --fail-under=70` fechou `TOTAL 7743 1203 84%` com `COV_EXITCODE=0` (log `.auditoria/rodamap-29-11/gate-pos-correcao.log`). A conta fecha: 823 da onda anterior + os 11 novos = **834**. Cobertura dos três arquivos tocados: `gaspar/config.py` **99%**, `gaspar/messaging/config.py` **95%**, `gaspar/sms/config.py` **91%**. Zero `WinError 10053`. Duas declarações: **(a)** os 302 s **não são comparáveis** aos 188 s da onda anterior — duas varreduras no repositório do PDV rodaram em paralelo e comeram disco; contagem e placar são de outra régua que o tempo; **(b)** o `1203` de sentenças fora é o valor mais frequente de um sorteio sem semente em `gaspar/presence.py:186` — medidas 53 passadas do pacote, a faixa é **1203 (61,5%) / 1206 (18,3%) / 1207 (20,3%)**, então ±4 é ruído do instrumento, não do produto; ligar a semente ou dublar o sorteio é decisão do dono.

**O que deliberadamente não se mexeu nesta onda.** `messaging.db` continua em `SCHEMA_VERSION = 2` com o `CHECK` de origem fora do `_CREATE_TABLES` (`gaspar/messaging/store.py:115`, `:198`): rebaixar o arquivo para a 1ª leitura é suportado porque as colunas novas têm valor padrão e os seletores usam `SELECT *` com índice por nome (`_row_to_message`, `:137`), e uma fila com coluna que a versão não conhece **recusa** em vez de adivinhar (`StorageError("fila com colunas desconhecidas")`, `:223`). O rotulador da fila já foi regravado uma vez, de `tag-v1` para `gaspar-messaging-tag-v2` (`vault.py:42`), e o `tag-v1` **nunca saiu do banco de desenvolvimento** — a primeira etiqueta do pacote da 2.0 ainda não existe —, então não há instalado que rebaixar. `bridge-smtp.state` criado com a ponte desligada (**A2**) e o `host = "0.0.0.0"` da ponte 1.x (`gaspar/sms/server.py:35`, nunca passado por ninguém: `gaspar/app.py:747`/`:808` constroem o servidor sem endereço) ficam como estão: a barra 2.0 é loopback por construção (`gaspar/messaging/config.py:101-105`) e a 1.x precisa da rede local para ver o celular, então **A1 é decisão do dono**, não ajuste de código. No aplicativo Android nada foi tocado — as mudanças da 2.0 do celular moram na branch do PR #21, noutra estação de trabalho, e o aparelho físico da bancada #171 não está ligado; o diagnóstico e o plano exato estão na seção acima e na fila.

**Colisão declarada: esta onda moveu um pino do contrato do PDV.** O manual já avisava, na seção da chave «Liga fora de alcance», que `gaspar/messaging/config.py` é um dos arquivos pinados e que um campo novo ali obrigaria a rerastrar o `procedencia.json` — foi exatamente o que aconteceu. Medido: a soma da árvore desse arquivo era `cd9a74798c9e…` quando o contrato realinhou às 08:03Z e é `5d03b2b0b5cc…` agora (blob do tronco `2480bbd`: `ffa39f0c356d…`). A regra do verificador só tolera divergência **nomeada com a soma certa** (`caracore-pdv-gaspar-42/scripts/contratos/verificar_contrato_gaspar.py:265-272`), então, do jeito está, o instrumento do PDV devolve **FALHA** neste pino — «o Gaspar mudou os arquivos que definem o contrato» — até que se regrave `sha256_na_arvore` de `config.py`, se atualize a lista `arquivos_sujos_medidos_2026_11_29` (24 arquivos registrados contra os **30** de agora: 29 alterados + o teste novo) e se reescreva a linha da procedência no `SHA256SUMS`. Os outros três pinos sujos continuam batendo com o gravado (`model.py` `6332ad15b97b`, `credentials.py` `77e5c81d1e15`, `service.py` `5c321bedc84a`) e os dois intactos também. **Nada disso foi editado aqui**: o contrato mora no repositório do PDV, fora do escopo pedido nesta etapa, e entra como pedido à parte.

### Sigilo do celular: carimbo de formato, aviso de troca de chave e rollback — onda de 29/11/2026

Gravado em 2026-11-29 na árvore local do tronco `2480bbd`, **sem commit e sem push**. A pergunta é a mesma do rodamapa acima, do lado do aparelho: **se o celular instalar uma versão mais nova e depois voltar para a 1.7.x, o que já está guardado continua legível?** Medido antes de mudar, no blob commitado (`git show HEAD:`): não havia resposta, porque não havia diagnóstico. Os três depósitos de segredo do app devolviam `null` para qualquer exceção da cifra — `EmailKeystore` (`HEAD:80`, `HEAD:87`), `WifiCredentialStore` (`HEAD:91`, `:108`, `:124`) — e o `GatewayListenerService` só registrava a recusa de origem (`HEAD:154`, «comando de fora do pareamento: ignorado»), sem linha nenhuma sobre a cifra. Uma chave do Android Keystore que deixou de existir — reset de fábrica parcial, restauro de backup, **APK assinado por outra chave** — se apresentava na tela como **ausência**: «nenhuma senha guardada», «nenhum pareamento». O lojista perdia o segredo e a única pista era um campo vazio, e o caminho de volta (refazer pareamento, redigitar a senha do e-mail) não lhe era dito.

**O que mudou.** Classe nova, `android/src/main/java/br/com/caracore/pdv/sms/CarimboDeFormato.java`, com um estado por blob: `NENHUM`, `ABRE`, `CHAVE_TROCADA`, `DANO`, `FORMATO_MAIS_NOVO` (`:33`). O carimbo mora numa chave **ao lado** do blob (`<nome>.carimbo`, `:69`) com o valor desta casa (`NOSSO = "gk1"`, `:24`), e não como prefixo do próprio blob — escolha deliberada e o coração do rollback: a 1.7.x lê a chave antiga sem saber que existe um carimbo ao lado, então rebaixar continua lendo o que a versão anterior escreveu, e nada é reescrito em formato que a versão antiga não entenda. Ao lado vai uma **sonda** (`<nome>.sonda`, `:73`): texto conhecido selado com a cifra de agora (`selar`, `:89`) que a leitura seguinte decifra e compara (`confere`, `:99`). É ela que separa «a chave mudou» de «o conteúdo está torto». Quando a sonda **não existe** (blob escrito antes desta onda, ou apagado à mão), o estado devolvido é `CHAVE_TROCADA` — não é chute: o remédio dos dois motivos é o mesmo (refazer pareamento e redigitar), e a linha do carimbo já nomeia o formato antes de a sonda ser olhada (`:94`, provada em `motivoNomeiaOFormatoMesmoAntesDeOlharASonda`). `tentar(blob, carimbo, sonda, cifra)` (`:117`) devolve o estado; `formato()` (`:77`) trata carimbo ausente como 0 (gravado antes de existir carimbo) e carimbo desconhecido como `-1` = **mais novo que este app**, que é o caso do rebaixamento: a versão antiga não decifra o que a nova escreveu e diz isso em vez de fingir que não há nada.

**Fim do fallback silencioso.** Os três depósitos passaram a perguntar o estado e a tratá-lo por causa: `E2ECrypto.estado(context)` (`:109`, com `ABRE` em `:124`, `FORMATO_MAIS_NOVO` em `:120` e a leitura do carimbo em `:150`), `EmailKeystore.estadoSenhaDeApp(context)` (`:69`) e `WifiCredentialStore.estadoSenha(context)` (`:135`). Na escrita, o carimbo e a sonda vão juntos (`EmailKeystore:93-94`, `WifiCredentialStore:105-108`); na apagada, saem os dois (`EmailKeystore:123-124`), para não sobrar carimbo órfão de blob. O serviço deixa de descartar em silêncio: `GatewayListenerService:208-217` consulta o estado antes de aceitar trabalho e `avisoDe(estado)` (`:331`) escreve a frase correspondente no log e na notificação.

**A tela diz o que fazer, em linguagem de loja.** `ConfigActivity:323` escolhe uma das quatro strings (`res/values/strings.xml:158-161`): sigilo ativo; «Sigilo desligado: a chave deste celular mudou. Refaça o pareamento no computador e digite a senha de novo.»; «Este celular guardou um sigilo escrito por um aplicativo mais novo. Atualize o aplicativo para voltar a ler.»; «Ainda sem sigilo: pareie este celular com o computador.» Nenhuma das quatro apaga dado nem desfaz pareamento por conta própria: o aviso é a ação pedida, não a ação executada. **Exigência de reconfiguração na troca de assinatura** fica assim resolvida sem migração: quem instala um APK assinado por outra chave acorda com `CHAVE_TROCADA` e o pedido de refazer pareamento e senha — nada é decifrado «por cima» e nada é regravado no formato novo sem o dono saber.

**O que esta onda não é.** Não é migração: nenhum blob existente foi reescrito, e um celular com dados da 1.7.x continua com eles legíveis na 2.0 (o carimbo é escrito na próxima gravação de cada chave). Não muda contrato com o PDV nem com o Hub — o envelope de ponta a ponta, os vetores de cifra e o `procedencia.json` estão intocados. Não empacota nem publica: o APK desta árvore é de teste, e a #161 (custódia da chave de release) e a #171 (aparelho físico) continuam sendo o portão de qualquer artefato assinado. A prova em aparelho (Keystore real, reset, backup restaurado) é a bancada; o que se prova aqui é o estado que o código devolve em cada uma das cinco situações, e isso se prova sem celular.

**Cartilha.** `android/src/test/java/br/com/caracore/pdv/sms/CarimboDeFormatoTest.java`, **13 casos** sobre uma `Cifra` de bancada (a mesma costura usada por `CanalDeTeste`): blob sem carimbo (veio da 1.7.x) abre; carimbo desta casa abre; carimbo desconhecido vira `FORMATO_MAIS_NOVO` e o blob não é tocado; blob desta casa com sonda ausente vira `CHAVE_TROCADA`; sonda que não decifra vira `CHAVE_TROCADA`; decifra mas não bate vira `DANO`; apagar remove carimbo e sonda; e o rebaixamento — ler o que a versão mais nova escreveu — devolve o estado sem exceção e sem regravar.

**Portão JVM desta árvore (medido em 29/11/2026 às 15:29, relógio da estação).** `./gradlew --no-daemon --rerun-tasks testDebugUnitTest` na base do tronco: **122 testes, 0 falhas, 0 erros, 0 pulos** em 13 classes, `BUILD SUCCESSFUL in 1m 10s`. As 13 cartilhas de `CarimboDeFormatoTest` estão nesse total.

### Ligamento por arquivo (`messaging.json`) — Onda B6-A

Gravado em 2026-11-21. Até aqui nenhum código do produto construía um motorista: a fila sabia o nome escolhido por origem, mas não tinha como montar o que havia por trás do nome. A onda fecha esse buraco e liga a barra ao aplicativo.

**A fábrica** é `gaspar/messaging/transports/factory.py`. `construir(nome, ajustes, vault=…, home=…)` monta `android_lan`, `loopback` e `smtp_email`; `usb_modem` recusa com o motivo próprio («o motorista do modem USB ainda não foi escrito»), e um nome que a fábrica não conhece responde o que ela sabe montar. `montar_registry(registry, config, …)` registra todo motorista que alguma origem citou. Um bloco recusado **não derruba a barra**: o motorista fica de fora, a origem que o escolheu fica desligada e o motivo vai para o log — erro de digitação no arquivo do Hub não tira o PDV do ar. Nada na fábrica abre conexão: montar é ler ajuste e abrir selo.

**O serviço** ganhou `MessagingService.montar_meios()`, chamado no construtor e de novo em `start()`. Com `enabled: false` (o padrão de fábrica) ele devolve lista vazia e não toca o mundo: nenhuma caixa postal é lida, nenhum celular é procurado, nenhuma porta abre. **Re-derivado em 28/11/2026 (bancada #171):** o «nenhum arquivo de estado nasce» desta frase estava vencido — os arquivos do serviço nascem antes do montar, no construtor (`gaspar/messaging/service.py:46-49` cria a `messaging-vault.key` e o `messaging.db`, com `-shm`/`-wal`), ligada ou não a barra; o que o montar desligado não faz é criar motorista, caixa ou escuta. Quem injeta um registro pronto — os testes e qualquer integrador — manda sozinho no que está ligado, e a fábrica não é chamada.

**O painel** importa o pacote dentro do mesmo `try` que protege a ponte de SMS (`MESSAGING_AVAILABLE` / `MESSAGING_IMPORT_ERROR`): módulo ausente ou quebrado desliga a peça e escreve uma linha no log, sem janela de erro para o lojista. `_init_messaging()` roda 900 ms depois de a janela abrir, lê o `messaging.json` e, quando o arquivo manda, `_start_messaging()` liga o motor. `quit()` fecha a barra junto com o resto.

#### Estrutura do `messaging.json`

Dois blocos, cada um na sua chave: `transports` diz **por origem** qual motorista aquela origem usa, e `transport_settings` diz **por motorista** como ele é montado.

```json
{
  "enabled": true,
  "transports": { "PDV": "android_lan", "HUB": "smtp_email" },
  "transport_settings": {
    "android_lan": { "ligada": true, "exigir_e2e": true, "segredo_sealed": "…", "chave_celular": "…" },
    "smtp_email": {
      "enabled": true, "fora_do_alcance": true,
      "smtp_host": "smtp.gmail.com", "smtp_port": 465, "smtp_security": "ssl",
      "user": "balcao@exemplo.com.br", "password_sealed": "…",
      "imap_host": "imap.gmail.com", "bridge_key_sealed": "…"
    }
  }
}
```

Os nomes de campo são os dos `dataclass` de cada motorista (`LanSettings` usa `ligada`, `EmailSettings` usa `enabled`, `fora_do_alcance` e `user`), e o que a fábrica não conhece fica de fora da leitura.

- **A caixa de e-mail tem duas chaves, e nenhuma delas é do programa.** `enabled` diz que a caixa está em uso; `fora_do_alcance` é o operador subindo a chave **«Liga fora de alcance»** na tela para autorizar a mensagem a passar pela internet. Com uma das duas desligada o motorista monta, responde `ligada: false`, recusa enviar e não toca na caixa — o motivo na tela cita o nome da chave. Escrito à mão no arquivo sem `fora_do_alcance`, o canal fica parado pela mesma razão: ler um arquivo antigo nunca arma a saída para a rua. Registrada em 29/11/2026 (onda «Liga fora de alcance»).

- **`transports` é por origem**, como pediu o dono: cada sistema escolhe o seu meio, e a origem que não cita nada fica desligada. `""` vale como «sem meio».
- **`transport_settings` é por motorista**, e isso é uma escolha registrada. Ler os ajustes também por origem permitiria escrever «PDV numa caixa postal, HUB em outra» — e o resultado seria **dois `EmailBridgeDriver` lendo a mesma caixa e cada um comendo os comprovantes do outro**, porque cada um tem seu cursor de `UID` lido. Um motorista por tipo é o que o resto do motor já assume (as credenciais, a fila e o `/v2/health` separam por origem; o aparelho e a caixa postal são um só). A partilha está gravada como teste, `test_duas_origens_no_mesmo_motorista_compartilham_uma_soa_caixa`, que exige `assertIs` entre os motoristas das duas origens.
- **Os dois exemplos do dono funcionam.** Hub no e-mail e PDV na LAN: os dois blocos acima. Ambos compartilhando a mesma caixa postal: `"transports": { "PDV": "smtp_email", "HUB": "smtp_email" }` com um bloco só de ajustes — que é exatamente o comportamento certo, uma caixa = um cursor.
- **O que ainda não é expressável:** duas caixas postais *diferentes* para PDV e HUB. Enquanto houver um motorista por tipo, isso não entra no arquivo. No Wi-Fi a separação por origem já existe e é o contorno: `segredos_por_origem_sealed` dá uma chave de pareamento por origem dentro do mesmo `android_lan`.
- **De onde vêm os dois campos do Wi-Fi.** `segredo` é a `shared_secret_b64` e `chave_celular` é a `phone_public_key_b64` do `sms_config.json` da 1.7. O primeiro é segredo e por isso só entra selado; o segundo é chave pública e pode ir em claro. Faltando a `chave_celular` com `exigir_e2e: true` (o padrão), o motorista monta mas fica indisponível — «celular sem chave de criptografia; pareie o celular de novo» — e a origem não envia. Medido com o exemplo acima escrito sem esse campo.

#### Segredo só selado

A recusa é do tipo que não deixa o vício entrar: o bloco que trouxer `segredo`/`segredos_por_origem` (Wi-Fi) ou `password`/`bridge_key` (e-mail) em texto aberto **não monta o motorista**. A mensagem nomina o campo e o conserto (`segredo_sealed`), nunca o valor — quem lê o log não vê segredo. Os selos são abertos em memória na montagem e gravados de volta só selados; um selo de outra máquina falha com «não abriu com a chave desta máquina; pareie de novo ou resele».

Enquanto não havia painel, quem escrevia o arquivo selava à mão com o cofre da fila. A partir da Onda B6-6 a tela faz isso sozinha (ver a seção da B6-6); o caminho manual continua valendo para preparar uma máquina por linha de comando:

```python
from gaspar.paths import data_dir
from gaspar.messaging.vault import Vault, KEY_FILENAME   # messaging-vault.key

vault = Vault.load_or_create(data_dir() / KEY_FILENAME)
print(vault.seal("senha de app da caixa postal"))        # cola o resultado em password_sealed
```

O cofre é o mesmo que cifra a fila, então o `messaging.json` pode ir por e-mail ou para outro balcão sem levar segredo nenhum: sem a `messaging-vault.key` da máquina, nada abre.

#### Estado da ponte de e-mail

Sem `state_path` dito no bloco, a fábrica aponta o cursor da ponte para `<pasta de dados do Gaspar>/bridge-smtp.state` (respeitando `GASPAR_HOME`). Isso fecha a pendência registrada na Onda B3 («cabe à Onda B6 apontar esse caminho para a pasta de dados do usuário») e evita o pior caso: o estado cair no diretório de trabalho de quem abriu o Gaspar. Montar a ponte e perguntar a saúde dela não criam esse arquivo — a primeira escrita é o fechamento da barra gravando o cursor.

#### O que ficou de fora desta onda

A Onda B6 foi aberta pelo dono em 2026-11-21 dividida em seis itens, com B6-A = B6-1 a B6-4 e B6-5/B6-6 para a onda seguinte. Como cada um foi medido:

| Item | O que é | Estado |
| --- | --- | --- |
| B6-1 | Fábrica que monta o motorista a partir do nome escolhido. | **Cumprido em 21/11/2026** — `transports/factory.py`, com `usb_modem` recusando por nome. |
| B6-2 | Estrutura do `messaging.json`: meio por origem e ajustes por motorista. | **Cumprido em 21/11/2026** — `transports` + `transport_settings` em `config.py`. |
| B6-3 | Ajustes de cada motorista lidos do arquivo, com segredo só selado e estado da ponte na pasta de dados. | **Cumprido em 21/11/2026** — `LanSettings.from_dict`, recusa de claro, `bridge-smtp.state`. |
| B6-4 | Ligamento no aplicativo: o `gaspar/app.py` construindo o serviço, respeitando a precedência da 49998 e entrando nos specs (D6). | **Cumprido em 21/11/2026** — `_init_messaging`/`_start_messaging`/`_stop_messaging`, `convivencia.py`, 17 módulos nos dois specs. |
| B6-5 | Rota do comprovante: dar a `abrir_comprovante` um chamador em produção (a volta do celular chega à fila). | **Cumprido em 21/11/2026** — `messaging/comprovantes.py` chamado pela porta 8766 (ver seção própria abaixo). |
| B6-6 | Tela do lojista: escolher meio por origem, testar acesso, mostrar o estado do motorista na aba Celular e selar o segredo sem editar arquivo. | **Cumprido em 21/11/2026** — quadro da barra na aba **Celular / SMS**, seletor por origem, botão **Testar acesso** e a janela dos ajustes que sela a senha (ver seção própria abaixo). |

Fora da conta da B6, continuam abertos: `usb_modem` (sem motorista), a publicação do app Android 2.0 (etiqueta `android-v2.0`, APK assinado e release — travada pela custódia da chave de assinatura) e a validação real (caixa de e-mail de verdade, QR carregando a origem e aparelho físico). Nada disso é decidível por código: os três dependem de máquina, chave e aparelho.

**Medido no gate local** (Python 3.13, `GASPAR_HOME` em área de passagem): 645 testes OK e 1 pulo, repositório em **83%** e `gaspar/messaging` em **94%** contra o piso de 70% do Portão; os dois módulos novos em `convivencia.py` **100%** e `transports/factory.py` **97%**. Os 55 testes novos são 31 em `tests/test_messaging_factory.py`, 12 em `tests/test_messaging_convivencia.py` e 12 em `BarraMensagens20Tests` (`tests/test_app.py`). Um dos 31 (`test_o_exemplo_do_manual_monta_os_dois_motoristas`) grava o JSON de exemplo desta seção — os blocos de `PDV` no celular e de `HUB` no e-mail —, monta os dois meios e exige os dois disponíveis: se um campo mudar de nome, o exemplo publicado fica vermelho aqui antes de enganar alguém na mão. **D6:** `gaspar.messaging.convivencia` e `gaspar.messaging.transports.factory` entraram nos dois specs, que vão de 15 para 17 módulos listados; o guardão compara a lista com `gaspar/messaging/` a cada Portão.

Fica um ponto de honestidade sobre a máquina de medição: a suíte Python em Windows tem as duas fraquezas já registradas (o caso do telefone offline que estoura o tempo da suíte e o 413 do `_read_body` que derruba o soquete com `WinError 10053`). Nesta onda o segundo apareceu em **3 das 5 execuções completas** nesta máquina e em **1 de 6 execuções isoladas do mesmo caso sobre o `763d010`** — o commit da `master` sem nenhuma linha desta onda —, então é herdado, não introduzido aqui, e continua medido sem correção deliberada (as duas fraquezas da suíte em Windows seguem na fila). O verde de 645 testes acima é de uma execução completa sem o tropeço; o Portão roda em `ubuntu-latest`, e nos Portões verdes desta fase (PR #10, #11 e #12) nenhum dos dois casos apareceu.

### A volta do celular (porta de comprovantes) — Onda B6-5

Gravado em 2026-11-21. A B4 escreveu `abrir_comprovante()` no motorista `android_lan` e a prova ficou nos testes: em produção ninguém chamava. A B6-A decidiu quem fica com o celular e, ao fazer isso, abriu um buraco que esta onda fecha.

**O buraco, medido no código e não presumido.** `_start_messaging()`, ao ver o celular reservado, chamava `_stop_sms_services()` — que fecha as duas coisas da 1.7: o trabalhador que envia **e** o `SmsHttpServer` da porta 8766. Na 1.7 os dois andam juntos e está certo. Na barra 2.0 não: quem envia passou a ser o motorista, mas a porta 8766 é a única porta por onde o celular devolve o recibo. Fechar a porta com o motor ligado deixava a fila 2.0 sem volta nenhuma — e derrubava junto `/api/mobile/key`, `/api/mobile/diagnostic` (o pareamento) e `/api/health`. Um celular pareado depois disso não se pareava mais.

**A porta escolhida é a que já existe.** Em vez de um segundo servidor, a 1.7 ganhou dois ganchos opcionais, ambos desligados por padrão, e a barra 2.0 se pendura neles:

| Gancho | O que faz | Sem gancho |
| --- | --- | --- |
| `on_receipt` | recebe o blob cifrado do POST `/api/mobile/receipt` antes de qualquer tentativa de abrir | a 1.7 descifra e cuida, como sempre |
| `send_blocker` | devolve um motivo para recusar o envio nesta porta (`503` + `codigo: "celular_reservado"`) | devolve vazio e o envio segue |

Por que reaproveitar em vez de montar outra porta: o aplicativo Android conhece **uma** URL de volta — a que gravou no pareamento (`ScanSetupActivity` → `setPdvBaseUrl`) e que cada comando pode atualizar pelo campo `base` (`GatewayListenerService`); o recibo sai para `<base>/api/mobile/receipt` (`SmsReceiptSender`). Dois servidores não disputam a mesma 8766, e um endereço novo obrigaria cada aparelho a ser pareado de novo por uma vantagem que não existe. Consequência honesta: **um celular pareado ontem continua fechando a volta hoje sem refazer nada**, e a rota nova não tem nenhuma URL própria para divulgar.

**O ponto único que junta as pontas** é `gaspar/messaging/comprovantes.py`. `aplicar_comprovante(store, registry, corpo)` pergunta a cada motorista registrado se ele sabe abrir aquele recibo (`abrir_comprovante` / `comprovante_de`), procura o pedido na fila de cada origem e escreve o estado com `store.mark(..., motivo="comprovante do celular")`. O `MessagingService` expõe isso como `registrar_comprovante(corpo)`, e é essa função que o painel entrega à porta. As regras que a onda jurou por teste:

- **A origem vem da fila, nunca do celular.** O recibo carrega só o `id`; `_procurar()` pergunta ao banco o dono daquele `id` (`store.origem_da_mensagem`) e lê a linha pela origem achada — desde 2026-11-29 não há mais lista de produtos para atravessar, que era o motivo pelo qual um código novo ficava sem comprovante registrado. Um aparelho não escolhe de qual produto ele fala.
- **Recibo que não é daqui cai na 1.7.** Chave que não abre, id que não está na barra: `aplicar_comprovante` devolve `False`, a porta passa adiante e a loja antiga atende do mesmo jeito. Prova: um recibo cifrado por outra chave chega e a ponte falsa registra `("job-da-17", "delivered")`.
- **Estado que já está fechado não reabre.** `entregue` é terminal; um `enviado` que chega depois é respondido sem escrever. Recibo repetido escreve uma vez.
- **Só os três estados do comprovante.** `enviado`/`entregue`/`falhou` — e a equivalência com o vocabulário do motorista (`ESTADO_ENVIADO/ENTREGUE/FALHOU`) está presa por teste, senão as duas listas envelhecem separadas. Estado inventado: responde sem escrever.
- **Nada aqui reenvia.** A volta só escreve o que o celular contou; a política de `incerto` da B4 continua intacta.
- **Motorista quebrado não tampa a porta.** O que estoura dentro de `abrir_comprovante` é engolido e a porta continua; um motorista sem o método não impede o que tem.

**O painel** passou a ter três métodos. `_ligar_porta_de_comprovantes()` instala os ganchos num servidor que já está de pé, ou monta e liga um quando a reserva pegou o celular antes de a 1.7 subir. `_parar_envio_da_ponte()` desliga só o trabalhador da fila antiga, sem fechar a porta. `_motivo_de_envio_cedido()` é a resposta que o produto lê: `503` com «O celular desta casa envia pela barra de mensagens 2.0 e a ponte antiga esta cedida. Envie para http://127.0.0.1:8767/v2/messages informando a origem.» Uma falha no gancho devolve vazio — não tranca o balcão que ainda pode enviar.

**Ordem de subida, que é o caso real.** O painel liga a 1.7 em 450 ms e a barra 2.0 em 900 ms: no arranque comum a porta 8766 já está de pé quando o motor toma o celular, e o caminho ali em cima é só instalar ganchos. O outro caminho — o operador acende o motor com a ponte desligada, ou o `enabled: true` chega antes de qualquer 1.7 — é o que monta o servidor na hora. Os dois têm teste.

**O que esta onda não é.** Não é a resposta do cliente: texto de quem responde ao SMS continua sem caminho pelo Wi-Fi, porque o aplicativo Android não tem `RECEIVE_SMS` (removido de propósito na 1.4). «Ida e volta» aqui é **comprovante de entrega**, e é isso que o lojista vê virar `entregue` na fila. Também não abriu janela de novidade anti-repetição: `/api/mobile/receipt` não pede `ts` nem nonce nem assinatura de cabeçalho — ele é autenticado pela própria cifra (só abre com o segredo do pareamento), que é o contrato da 1.7 desde antes desta onda e que ela mantém igual. E não encosta no e-mail: `smtp_email` já tinha a sua volta, pelo `poll_inbound` da ponte.

**Uma regra da B6-A precisou ser afiada, e isso mexeu em teste já verde.** A precedência foi gravada como «a 1.7 cede o celular», e três casos de `tests/test_app.py` tinham sido escritos como «a 1.7 inteira cai»: eles afirmavam `sms_server is None` e que a linha de reserva era a última do log. Com a porta de comprovantes de pé, esses três passaram a afirmar o contrato novo — o servidor continua vivo com os ganchos instalados, a fila antiga é que para. Os outros 98 casos de `test_app.py` não foram tocados. Nada do que a B6-A decidiu sobre **quem** fica com a 49998 mudou: só o que acontece com a porta 8766 depois disso.

**Medido no gate local** (Python 3.13, `GASPAR_HOME` em área de passagem): **671 testes OK** e 1 pulo em 71,8 s, repositório em **83%** e `gaspar/messaging` em **94%** contra o piso de 70% do Portão. Os módulos da volta: `messaging/comprovantes.py` **96%**, `messaging/service.py` **97%**, `sms/server.py` **81%**, `app.py` **88%**. `transports/android_lan.py` ficou em **99%** com **346** sentenças — a volta não acrescentou uma linha ao motorista, porque `abrir_comprovante` já estava lá desde a B4 e o que faltava era chamador. Os 26 testes novos são 23 em `tests/test_messaging_comprovantes.py` (13 em `ComprovanteNaFilaTeste`, 8 em `PortaDeComprovantesTeste` com um `SmsHttpServer` real em `127.0.0.1` e porta efêmera, 2 em `ServicoRegistraComprovanteTeste`) e 3 em `tests/test_app.py`, que vai de 101 para 104.

**D6:** `gaspar.messaging.comprovantes` entrou nos dois specs, que vão de 17 para **18** módulos listados; o guardão `tests/test_packaging_manifest.py` continua verde comparando a lista com `gaspar/messaging/`.

**A fraqueza de Windows medida de novo, e agora com nome mais largo.** O ponto registrado na onda passada («o `_read_body` que derruba o soquete com `WinError 10053`») não é só o 413 do corpo enorme: é **qualquer resposta dada antes de o corpo ser lido**. Nesta medição o mesmo abort estourou em `test_rota_desconhecida` — um `POST /v2/nada`, que responde 404 na linha de despacho sem tocar no corpo — e o caso ficou **2 de 3** execuções do módulo sozinho nesta árvore. Que é herdado, e não entrou aqui, foi provado no commit pai com a mesma imagem: num worktree limpo do `2a975bd` (sem nenhuma linha desta onda) o `tests.test_messaging_api` falhou **2 de 4** e depois **3 de 3**, com o abort em outro caso da mesma classe (`test_corpo_vazio_ou_enorme_ou_fora_de_json`) — mesma classe, mesma exceção, caso diferente a cada rodada, que é a assinatura de uma corrida e não de um contrato errado. O verde de 671 acima é de uma execução completa sem o tropeço, e foi reconfirmado no commit deste lote: a primeira passada naquele commit ainda levou o abort (671 com 1 erro), a segunda fechou em **671 OK, 1 pulo e 83% em 71,9 s** — o placar citado é o dessa segunda passada. A correção tem cara (drenar o corpo antes de responder, ou fechar com `SO_LINGER`/`shutdown` limpo) e continua fora de escopo: mexe no `local_api.py` da Alpha, já assinado, e no `_read_body` da 1.7.

### A tela do lojista (meio por origem, senha selada, prova de acesso) — Onda B6-6

Gravado em 2026-11-21. A B6-A ensinou o programa a ler o `messaging.json`; a B6-5 deu ao celular um caminho de volta. Faltava alguém **escrever** o arquivo, e quem escreve é o dono da loja, não quem edita JSON. Até esta onda, ligar a barra 2.0 numa loja significava editar texto na mão, e as duas limitações registradas na B6-A eram consequência disso: selar senha com um trecho de Python e não ter como saber se o canal escolhido responde.

#### Onde a barra mora na tela

Dentro da aba **Celular / SMS**, um quadro próprio — **Mensagens pelo computador (barra 2.0)** — e não uma aba nova: é ali que o lojista já ia procurar pelo celular. Cinco peças, todas em linguagem de loja:

| Peça da tela | O que é por trás |
| --- | --- |
| Caixa **Ligar a barra de mensagens** | `enabled` no arquivo |
| **CaraCore PDV envia por** / **CaraCore Hub envia por** (um seletor por programa) | `transports.PDV` / `transports.HUB` |
| Uma linha de resposta debaixo de cada seletor | a saúde daquele motorista, lida no motor vivo |
| Botão **Testar acesso** | `testar_acesso()` do motorista, sem enviar nada |
| Botão **Ajustar celular e caixa de e-mail** | a janela que escreve `transport_settings` |

A palavra *motorista*, o nome do arquivo, o número da porta e os apelidos técnicos (`android_lan`, `smtp_email`) não aparecem em nenhuma linha da tela. O vocabulário é este, e é o que o seletor oferece, nesta ordem:

| No arquivo | Na tela |
| --- | --- |
| — | Sem canal (este programa nao envia) |
| `android_lan` | Celular pela rede da loja |
| `loopback` | Ensaio neste computador (nada sai para a rua) |
| `smtp_email` | Caixa de e-mail da loja |

As linhas de resposta dizem sempre a mesma coisa em cinco frases, e nenhuma delas empurra o lojista para um termo que ele não pode procurar:

- `CaraCore PDV nao envia mensagens.` — nenhuma origem escolhida;
- `… a barra esta desligada, nada sai.` — `enabled: false`, que é o padrão de fábrica;
- `… a barra nao conseguiu subir (veja o registro de eventos).` — `enabled: true` com o motor morto (bloco recusado pela fábrica, porta ocupada);
- `… pronto para enviar - <detalhe> (<motivo>)` — o canal respondeu à pergunta de saúde;
- `… ainda nao esta pronto: <motivo>` — respondeu indisponível, com o motivo que o próprio motorista deu.

Quando alguma origem está no celular, a linha ainda fecha com `| o celular esta com a barra; a ponte antiga esta cedida` — a frase que a B6-A/B6-5 decidiu, dita em palavras de loja, porque é isso que explica por que a janela de cima parou de enviar.

#### O que a tela não oferece, e por quê

- **`usb_modem` não aparece no seletor.** Não tem motorista; um botão para um canal inexistente é promessa de loja que o código não assina. Continua listado em `MEIOS_SEM_CODIGO` na fábrica, que recusa por nome.
- **A terceira cifra do e-mail (`plano`) não é oferecida.** `smtp_security` só aceita `ssl` (465) e `starttls` (587) pela tela; `plano` existe para tubo de teste local e **sobrevive** se já estava no arquivo — a janela converte rótulo por rótulo e um valor que ela não oferece volta inteiro, senão abrir e salvar apagaria o ajuste de quem sabe o que fez.
- **Ajuste fino fica no arquivo:** `porta` e os três tempos do Wi-Fi; `from_address`, `message_id_domain`, `imap_port`, `pop3_port`, `mailbox`, `max_poll_messages` e `state_path` do e-mail, além de `segredos_por_origem_sealed` (a chave própria por origem, que é texto de integrador, não de balcão).
- **Nome que a tela não conhece não é reescrito.** Um `usb_modem` que alguém colocou na mão aparece no seletor sem maquiagem e sai do arquivo igual depois de qualquer troca — provado por teste, porque o caminho fácil (mapear rótulo → nome) apagaria o que não mapeia.

#### A janela dos ajustes escreve por cima, não do zero

É o ponto que mais facilmente comeria trabalho alheio, e foi pego na autoauditoria desta onda, não em produção. `_colher_canal()` parte de `dict(guardados)` — o bloco que já está no arquivo — e só por cima põe as chaves que a tela mostra. Reconstruir o bloco a partir da tela apagaria, a cada clique em **Salvar**, tudo o que a tela não mostra: `porta`, `timeout`, `mailbox`, `state_path`, `max_poll_messages` e o `segredos_por_origem_sealed` que dá uma chave por origem. O teste `test_campo_em_branco_mantem_o_selo_e_o_arquivo_nao_perde_ajuste_fino` grava um bloco com `mailbox` e `max_poll_messages`, salva sem digitar nada e exige os dois de volta.

O mesmo cuidado vale para os quadros de marcar. Cada linha da tabela de campos carrega o **padrão do próprio motorista**, não um `False` genérico: `descobrir` e `exigir_e2e` nascem ligados no `LanSettings`, e gravá-los desligados por descuido mudaria a segurança do canal (procurar o celular na rede e exigir envelope ponta a ponta) sem ninguém pedir. `test_a_janela_preserva_o_que_so_o_motorista_sabe_ler` fecha a janela, salva e lê o arquivo.

O segredo tem três regras, todas presas por teste:

1. **o campo de senha entra vazio, sempre** — o que está selado não volta para a tela;
2. **em branco quer dizer «não mexi aqui»**: o selo antigo continua no arquivo; digitado, o valor é selado por `Vault.seal` do cofre da fila antes de qualquer escrita, e o texto aberto não passa nem pela memória do arquivo;
3. **selo vazio não é gravado** — um `"password_sealed": ""` no arquivo faria a fábrica chamar `vault.open("")` e recusar o canal inteiro.

Sem cofre aberto (pasta de dados indisponível, chave corrompida), a janela **recusa salvar** com «Sem o cofre deste computador nao da para guardar a senha digitada… Nada foi alterado.» e fica aberta para tentar de novo: perder o texto digitado seria jogar o lojista de volta para o e-mail do banco.

Um detalhe honesto do caminho texto → número: a tela escreve a porta como texto, então uma porta deixada em branco vira `"smtp_port": ""` no arquivo. `EmailSettings._porta` converte para o padrão do motorista (465) — e `test_a_porta_em_branco_monta_o_canal_na_porta_do_motorista` monta o canal a partir do bloco que a janela gravou exatamente para essa regra não envelhecer em silêncio.

#### Testar acesso: a pergunta de verdade, sem efeito colateral

O contrato ganhou `SmsTransportDriver.testar_acesso()`. Ele **não é abstrato de propósito**: o padrão devolve a saúde que a configuração diz, porque há meio que não tem o que conferir de fora (`loopback`) e meio que só saberia mentir — um envio de prova chegaria ao cliente. Quem tem teste honesto reimplementa:

- **`android_lan`** abre o soquete TCP no endereço que usaria para enviar, fecha sem empurrar um byte e devolve `<host>:<porta>`. Se o endereço fixo falhou e a descoberta está ligada, gira pela lista descoberta (limitada) antes de desistir; sem nenhum celular na rede, diz «nao apareceu na rede» sem ter tocado em porta nenhuma.
- **`smtp_email`** conecta e autentica na saída, dá `quit` sem escrever mensagem; e sonda a entrada **só se ela foi configurada** — IMAP com `login`/`logout` (nunca `SELECT`, `SEARCH` ou `FETCH`: ler a caixa da loja não é papel de um botão de teste) ou POP3 com `USER`/`PASS`/`QUIT`. As três respostas possíveis são «saída e entrada conferem», «a saida confere; a leitura esta desligada (falta o servidor de entrada)» e «a saida confere, mas a leitura falhou: <motivo>» — a saída boa não é escondida quando a entrada está errada, nem o contrário.

Três decisões de desenho valem registro:

- **reusa o motorista vivo.** Com a barra de pé, a pergunta vai ao objeto que a fila já usa (`registry.drivers()`), então PDV e HUB no mesmo celular batem no mesmo canal, uma pergunta depois da outra — nenhum segundo motorista é montado para a tela. Medido por contador: duas origens, duas chamadas, um motorista. Com a barra desligada, a tela monta um canal igualzinho a partir do arquivo (`construir`) para o lojista conferir **antes** de ligar nada; isso não liga a barra, não abre a fila e não toca na porta de comprovantes.
- **nunca derruba o painel.** O que estourar dentro da sonda vira `Health(False, "a verificacao nao terminou: …")`; um canal que não monta vira «nao deu para preparar o canal com os ajustes salvos» na tela e o motivo completo vai para o registro de eventos com o nome do canal.
- **roda fora da linha da interface**, e o resultado chega com hora e com o identificador que o motorista devolve — `14:32 Celular pela rede da loja: acesso conferido (192.168.0.9:49998)` ou `14:32 Caixa de e-mail da loja: acesso conferido (email:balcao@exemplo.com.br) - a saida confere; a leitura esta desligada (falta o servidor de entrada)`. No registro de eventos a mesma linha sai nomeada por origem (`Teste de acesso PDV (Caixa de e-mail da loja): …`), e é lá — não na tela — que vai o motivo técnico completo de um canal que não monta (`Canal 'usb_modem' nao montou para o teste: o motorista do modem USB ainda nao foi escrito`). O que o lojista lê antes do primeiro clique é o texto fixo da linha: «Nenhum teste de acesso ainda. Ele nao envia mensagem nenhuma a ninguem.»

#### Ligar, desligar e trocar de canal agora é decisão de tela — e a 1.7 acompanha

É aqui que esta onda afiou comportamento da 1.7, e não só acrescentou botões. Antes, só a leitura do arquivo na inicialização decidia quem ficava com o celular; com o painel decidindo, três caminhos novos precisavam existir:

| Ação na tela | O que acontece com a barra | O que acontece com a 1.7 |
| --- | --- | --- |
| Marcar **Ligar a barra de mensagens** | `enabled: true` no arquivo e `_start_messaging()` | se o canal escolhido for o celular, `_parar_envio_da_ponte()` + porta de comprovantes de pé |
| Desmarcar | `_stop_messaging()` | **`_devolver_a_ponte_antiga()`**: a ponte volta a enviar |
| Trocar o canal de uma origem | `_reiniciar_a_barra()` (relê o arquivo sem fechar o Gaspar) | volta para a 1.7 se o celular ficou livre; **não é tocada** se a troca não envolve o celular |

A regra de quem recebe o aparelho de volta é a mesma que a B6-5 afiou para a porta: **o sinal de que a ponte está cedida é o `base_url` do motorista dela** — quem cede limpa, quem recebe devolve. Isso evita o efeito colateral feio de reiniciar uma ponte que já estava de pé por uma troca que nada tem a ver com o celular (e-mail → ensaio, por exemplo), que é caso de teste próprio. Junto disso, `_start_sms_services()` passou a **reanexar** o `base_url` quando encontrou a porta já levantada pelos comprovantes, e `_soltar_porta_de_comprovantes()` desinstala os ganchos da 2.0 quando a 1.7 volta a mandar. São as duas pontas que faltavam para o ciclo fechar sem reiniciar o programa.

E uma decisão que custou duas linhas: **o que não foi para o disco não pode ficar na memória.** `_on_messaging_enabled`, `_on_meio_change` e `_salvar_meios` desfazem o modelo quando `save()` estoura (`OSError`, pasta protegida, disco cheio), reverteram a caixinha e param ali, com uma linha no registro do sistema. Sem isso, a tela mostrava «desligado» enquanto o config dizia `True` — e a próxima releitura diria o contrário da última frase dita ao lojista. **Emendado em 21/11/2026:** a janela dos ajustes tinha a regra só na palavra — ela aplicava os blocos na memória, via `set_settings`, e devolvia cedo quando o disco recusava, deixando o config com um canal que o `messaging.json` nega — e o primeiro salvamento que der certo depois disso leva o bloco fantasma para o arquivo, onde a fábrica montaria uma caixa postal que ninguém gravou). `_salvar_meios` agora guarda o bloco anterior de cada canal que tocou e devolve todos se a escrita falhar; a janela continua aberta, o texto digitado continua nos campos, e a prova é dupla: `test_a_janela_de_ajustes_que_nao_consegue_salvar_volta_atras` (memória igual a antes, sem linha de «salvos») e `test_a_janela_devolve_o_mapa_inteiro_sem_inventar_canal` (o mapa inteiro volta chave por chave, inclusive um canal que a janela não mostra). **Estado deste texto (re-derivado em 27/11/2026 contra o tronco `77ea5547`):** a emenda está **versionada** — entrou no mesmo squash do PR #16 (`234ca97`, 21/11/2026 19:26). `_salvar_meios` (`gaspar/app.py:1244`) anota o bloco de cada canal que tocou (`:1262` e `:1268`) e devolve todos quando a escrita falha (`:1271`, laço de volta em `:1274-1275`); a prova `test_a_janela_de_ajustes_que_nao_consegue_salvar_volta_atras` está em `tests/test_app.py:1285` e a do mapa inteiro, `test_a_janela_devolve_o_mapa_inteiro_sem_inventar_canal`, em `tests/test_app.py:1306` (linhas contadas na árvore `a4906b2`; contra `77ea5547` eram `1255` e `1276`). A palavra anterior — «emenda da árvore local de 21/11/2026, ainda não versionada», com a `master` `e314969` deixando o bloco fantasma na memória — estava vencida pelo próprio merge.

#### O que esta onda não é

- **Não migra o pareamento da 1.7.** O segredo (`shared_secret_b64`) e a chave pública do celular continuam no `sms_config.json`, e a janela dos ajustes **não lê o arquivo de outro produto** — decisão registrada, não esquecimento: a barra não escreve nem apaga pareamento, e enquanto o lojista não colar o segredo uma vez no campo **Segredo do pareamento** (ou gravar `segredo_sealed` pelo caminho manual), o canal do celular fica indisponível com o motivo dito. Uma onda própria, se o dono quiser o degrau automático.
- **Não prova entrega.** «Acesso conferido» quer dizer «dá para falar com o servidor/celular agora», não «o SMS chegou»: a entrega é o comprovante da B6-5.
- **Não inventou capacidade no motor.** Um motorista por tipo continua valendo — duas caixas postais diferentes para PDV e HUB seguem fora de escopo, e a tela reflete isso: os ajustes são **por canal**, não por origem.
- **Não encosta no 1.7.4 em produção.** O padrão de fábrica continua `enabled: false`: com o arquivo como está hoje, a aba nova mostra a barra desligada e nada monta, nenhuma porta abre.
- **Nenhum dos testes desta onda viu um aparelho ou uma caixa postal de verdade.** São 25 casos de painel com janela escondida, soquete e conexão de mentira: provam a tela, o arquivo e a decisão sobre a ponte — não provam que a loja consegue ligar a barra num balcão com celular pareado. Essa é a pendência de validação real que continua aberta, com nome, depois da B6.

**Medido no gate local** (Python 3.13, `GASPAR_HOME` em área de passagem): **714 testes OK** e 1 pulo, na árvore do lote (90,6 s) e reconfirmado no commit dele (98,0 s — o único número daqui que se move sozinho é o relógio da suíte em Windows), repositório em **84%** e `gaspar/messaging` em **94%** (2.561 sentenças, 148 delas fora da conta em Windows e 157 no Linux do Portão) contra o piso de 70% do Portão. Os módulos da sonda: `messaging/transport.py` **100%**, `transports/android_lan.py` **99%** (366 sentenças, eram 346), `transports/smtp_email.py` **91%**, `gaspar/app.py` **89%** (era 88%). Os 43 testes novos são 25 em `TelaDaBarraTests` (`tests/test_app.py`, que vai de 104 para 129), 10 em `SondaDeAcessoTeste` (`tests/test_messaging_email.py`), 6 em `TesteDeAcessoTeste` (`tests/test_messaging_lan.py`) e 2 em `tests/test_messaging_transport.py` — os dois últimos fecham o contrato da sonda padrão (quem não tem prova própria devolve a saúde do arquivo) e a resposta do `loopback`, que é a única frase de tela que não pode prometer mais do que «o arquivo diz isso».

**O Portão mediu a mesma onda no Linux.** O PR da onda (base `master`) fechou com `Portao pass` em cada ponta de documento que teve: `Ran 714 tests` em 47,6 s no commit `e4cba80` e em 44,9 s no commit `13181ba`, com `TOTAL 84%` — o relógio da suíte é o único número daqui que se move a cada push, e o que amarra o veredicto ao SHA enviado é o próprio Portão, não esta linha. Saiu também `OK (**skipped=2**)`, um pulo a mais que em Windows, diferença com nome: em `tests/test_messaging_store.py` dois casos de lista de permissões são `skipUnless(os.name == "nt")` e um de modo de arquivo é `skipIf(os.name == "nt")`, então a conta de pulos inverte entre as duas plataformas por construção. `gaspar/messaging` saiu em **94%** nos dois lados (148 sentenças de fora em Windows, 157 no Linux). As duas esteiras de pacote (`Pacote Linux`, `Pacote Windows`) não foram tocadas: o gatilho delas é etiqueta ou disparo manual, e o PR só acionou testes.

**D6:** nenhum módulo novo em `gaspar/messaging/` — os três métodos de sonda entraram em arquivos já listados nos specs, que continuam com **18** módulos, e o guardão `tests/test_packaging_manifest.py` segue verde.

**Uma fraqueza do próprio harness, achada e corrigida nesta onda.** As classes de painel abrem janelas próprias (Celular / SMS, QR, ajustes, registro de eventos) e o `tearDown` compartilhado destruía só a raiz: as janelas ficavam vivas, o coletor de lixo as encontrava depois do `root.destroy()` e o `__del__` das variáveis e imagens órfãs chamava um interpretador Tcl morto — `main thread is not in main loop`, `Tcl_AsyncDelete: async handler deleted by the wrong thread` e o processo **aborta sem imprimir o resumo da suíte** (código de saída 3: vermelho mudo, e com 93 linhas de ruído na classe nova). Com os 25 casos da tela isto deixou de ser teoria. Medido nesta árvore: a classe abortou **3 de 3** rodadas isolada; fechar a janela dos ajustes na limpeza da própria classe consertou a classe (**3/3 verde**) e **não** consertou o conjunto — a suíte completa abortou **2 de 2** execuções do gate com esse remendo dentro. A correção foi onde o defeito mora: `PainelBase._destruir()` agora destrói toda janela filha do app, larga a referência do app e roda `gc.collect()` **com o Tk vivo** antes de `root.destroy()`, o que vale para as quatro janelas e para qualquer teste de painel futuro; o remendo de classe foi apagado. Medido depois: classe 3/3, `tests.test_app` 4/4 com 129 OK e o gate de 714 acima duas vezes — **zero** linhas de ruído nas nove execuções (eram 31 na última passada vermelha do conjunto). Fica a lição em duas partes, porque a suíte tinha fechado verde em 713 testes com o vazamento já na árvore: **fechar o que abriu antes de destruir a raiz**, e o verde do conjunto inteiro não prova a saúde de uma classe isolada — a cronologia do coletor de lixo decide, e essa é a pior espécie de verde.

#### Acesso de programa na tela: a lacuna G8 medida e fechada (29/11/2026)

**Estado da onda: árvore local sobre o tronco `2480bbd` — nada commitado, nada enviado, nenhuma etiqueta, nenhum pacote.**

A porta `127.0.0.1:8767` virou uma só na onda da porta única, mas continuou sem porta de entrada humana: o par `token` + `segredo` com que uma origem assina um pedido só nascia dentro do `CredentialVault` chamado por teste ou pelo script de sondagem. O lojista não tinha como dar acesso ao PDV, ao Hub, ao Ink ou ao CSO sem editar arquivo ou rodar Python na mão.

O que existe na árvore, medido arquivo por arquivo:

| Momento | Onde | O que a tela faz |
| --- | --- | --- |
| Botão **Criar acesso de programa** (aba **Celular / SMS**) | `gaspar/app.py:684` | abre a janela, reaproveitando a que já estiver de pé (`_abrir_janela_de_acesso`, `gaspar/app.py:1515`) |
| Linha de uma origem | `_linha_de_acesso` (`gaspar/app.py:1596`) | mostra `token` e `segredo` cobertos, com revelar por campo e **Criar acesso** por origem |
| Criar | `_emitir_acesso` (`gaspar/app.py:1744`) → `_com_credenciais` (`:1478`) → `CredentialVault.issue` (`gaspar/messaging/credentials.py:77`) | emite pelo **mesmo cofre** que a API local consulta para assinar; sem cofre aberto, nada é emitido |
| Girar | a mesma janela, com confirmação | substitui o par no próprio cofre (`replace=True`), então a chave velha morre ali em vez de ficar esperando um `rotate()` que ninguém chama |
| Revogar | `_revogar_acesso` (`gaspar/app.py:1793`), com confirmação | apaga o par (`credentials.py:150`) **e** tira o canal da origem no arquivo — deixá-la apontando para um motorista sem credencial montaria um envio fadigado a falhar para sempre |
| Fechar | `_fechar_janela_de_acesso` (`gaspar/app.py:1535`) | esquece os textos das chaves; o acesso criado continua no arquivo |

Três decisões que valem registro:

- **A emissão nunca acende a barra.** Com `enabled: false` no arquivo a janela emite, grava o canal, mas o motor não sobe e nenhuma porta abre — é o padrão de fábrica do PR #5 valendo dentro da janela nova, e é caso de teste próprio.
- **Nenhuma das chaves vai para o disco, para o registro nem fica legível depois do fecho.** A asserção percorre `messaging.json`, `messaging.db` e a reserva de log exigindo os dois textos **ausentes**: o par existe em memória enquanto a janela está aberta, e é esquecido ao fechar (`test_reabrir_a_janela_mostra_o_acesso_ja_criado` amarra o contrário também — o acesso continua, o texto não).
- **Meia-volta honesta (G8.2):** `service.issue_credential` continua com **zero** chamada de produto nas duas árvores. A janela emite pelo cofre direto porque `issue()` e `rotate()` são dois caminhos para a mesma linha do mesmo cofre, e um botão que chama um deles enquanto o produto chamaria o outro é duas verdades sobre uma credencial. Quem é o emissor canônico continua decisão do dono, registrada como **G-1** na amarração do contrato.

**Prova de mordida.** Vinte e um casos em `AcessoDeProgramaTests` (`tests/test_app.py:1499`) contra dez mutações (`M1`–`M10`) em `gaspar/app.py`, cada passada rodando a classe isolada com `GASPAR_HOME` em pasta de passagem: **10/10 vermelhas**, com o arquivo devolvido byte a byte por SHA-256 antes da mutação seguinte. Uma precisa de confesso: a primeira versão de `test_o_programa_nao_repete_e_a_chave_ja_criada_continua_na_tela` ficou **verde com o M9 dentro**, porque o programa que eu acrescentei já estava na lista da janela — ela nunca remontava, e a asserção não tinha objeto. Reescrita com um código novo de verdade (`LAUDA`) mais a asserção no texto do campo, a mutação deu vermelho na classe, no caso nomeado e no log. Instrumento e relatório: `.auditoria/acesso-programa-29-11/mutacoes.py` e `mordida.txt` (fora do versionamento).

#### A caixa de e-mail tem duas chaves: «Liga fora de alcance» (29/11/2026)

**A decisão do dono que manda aqui:** não existe troca automática nem adivinhação de canal. Quem autoriza uma mensagem a sair da rede da loja é a pessoa no balcão, e a autorização fica no arquivo, não na memória de uma execução.

**Onde a chave mora, e por que não no `MessagingConfig`.** `gaspar/messaging/config.py` é um dos arquivos pinados pelo contrato do PDV; um campo novo ali obrigaria a rerastrar o `procedencia.json` por um ajuste que só diz respeito a um motorista. A chave entrou em `EmailSettings` (`gaspar/messaging/transports/smtp_email.py:170`, default **desligada**), que é lido pela fábrica como bloco do canal (`gaspar/messaging/transports/factory.py:119` → `config.settings_for(nome)`) e viaja sozinho dentro de `transport_settings` no `messaging.json`. O contrato não se moveu: `config.py` e `local_api.py` byte a byte como estavam antes da onda, e o verificador do PDV fechou **40 OK, 2 avisos, 0 falhas** depois dela.

Na ponte, a chave é a segunda das três portas que o envio tem de atravessar:

| Sítio | Linha | O que muda |
| --- | --- | --- |
| `health()` | `smtp_email.py:428` | caixa ligada sem a chave = indisponível, e o motivo cita o nome da chave na tela |
| `ligada` | `smtp_email.py:504` | as duas chaves e nenhuma credencial faltando — é isto que a fila obedece |
| `describe()` | `smtp_email.py:771` | a barra mostra `fora_do_alcance` do mesmo jeito que já mostrava o `ligada` do celular |
| `to_dict` | `smtp_email.py:255` | a escolha volta para o arquivo sem tocar em texto de senha |

No painel:

- **`Liga fora de alcance`** nasce desligada (`gaspar/app.py:700`), na faixa de ações da barra, ao lado dos botões. **Ligar pede um sim** com a frase de loja (`gaspar/app.py:1010`); **desligar nunca pergunta** — fechar a saída não é ação perigosa.
- **O disco que recusa devolve a chave** (`_gravar_fora_do_alcance`, `gaspar/app.py:975`, volta em `:990`): a mesma regra da D-2, com a tela relendo o arquivo e uma linha no registro do sistema.
- **A linha embaixo da chave diz pelo nome quem está parado** (`gaspar/app.py:1036`): com um programa na caixa e a chave fechada, `Desligado. CaraCore PDV escolheu a caixa de e-mail e esta parado: nada sai da rede da loja.`; com a chave ligada e ninguém na caixa, `Ligado. Nenhum programa escolheu a caixa de e-mail, entao nada sai por ela.`
- **Escolher a caixa de e-mail no seletor de canal oferece a chave na hora** (`gaspar/app.py:1080`), uma vez só — se ela já está ligada, nenhuma janela aparece. As duas decisões continuam separadas no disco: dizer **não** deixa o canal salvo e a saída fechada.

**Retrocompatibilidade (a regra 2026-2036).** Um `messaging.json` escrito antes desta onda continua lido: `EmailSettings.from_dict` não conhece a chave e fica com o default **falso**, então atualizar o mascote não arma nenhuma saída para a rua por conta própria — ler um arquivo antigo nunca abre o caminho. O banco não foi tocado: `SCHEMA_VERSION = 2` e `migrar()` são os mesmos, porque a chave vive no arquivo de ajustes e não numa coluna.

**Nenhuma troca automática existe, e agora tem prova no instrumento.** `service.bind_transports` (`gaspar/messaging/service.py:149`) continua mapeando uma origem a um motorista nomeado, e `dispatcher._pump` (`gaspar/messaging/dispatcher.py:88-89`) pergunta o motorista **da origem**, nunca «o próximo disponível»: retry e falha acontecem no mesmo canal. A onda amarrou isso por três lados — `test_a_chave_desligada_para_mas_nao_realoca_a_origem` (registro com dois motoristas vivos: a origem continua presa à caixa desligada e o pedido volta `indisponivel`), `test_a_chave_desligada_para_o_envio_mas_nao_realoca_o_canal` e `test_o_gaspar_nao_escolhe_canal_por_nos_quem_o_arquivo_deixa_sem_canal` (painel: o mapa do arquivo sai intacto de uma releitura).

**O que a onda cobra de teste, medido.** Sete casos na chave do lado da ponte — cinco em `ForaDeAlcanceTeste` (`tests/test_messaging_email.py:443`) e dois que mexem na rede, realocados para `ZeroConexaoTeste` (`tests/test_messaging_email.py:330`) porque é ela a dona do alarme que conta conexão — mais treze casos de tela em `ForaDoAlcancePainelTests` (`tests/test_app.py:1837`): **20 novos somados aos 21 da janela de acesso = 41 casos nesta sessão**. O recorte das três suites fechou **272 testes OK**, e **11/11 mutações vermelhas** (A1–A5 na ponte, B1–B6 no painel; `.auditoria/alcance-29-11/mutacoes.py` e `mordida.txt`), com os dois arquivos devolvidos byte a byte por SHA-256. Uma mordida não é onde se esperava: tirar a oferta do seletor deixa vermelho o caso do **sim**, não o do **não** — com a oferta ausente os dois estados do caso «não» são idênticos, e isso vai declarado em vez de emendado às pressas.

**Gate da árvore inteira (29/11/2026, `GASPAR_HOME` em pasta de passagem):** `Ran 803 tests in 164,843 s`, `OK (skipped=1)`, `TOTAL 7710 1205 84%` contra o piso de 70% do Portão (o relatório de saída fechou com zero), com `gaspar/app.py` em **89%**, `gaspar/messaging/transports/smtp_email.py` em **91%** e o pacote `gaspar/messaging` em **94%** (2650 sentenças, 155 fora da conta). O tronco `2480bbd` media 741 testes: a árvore tem **62** casos a mais, dos quais **41** são desta sessão e os **21** restantes vieram da porta única no mesmo lote. O flaky conhecido de soquete (`WinError 10053`, fila #169) não apareceu nesta passada. **Contagem superada no mesmo dia:** a régua de fim de etapa, medida às 15:34 nesta árvore, dá `Ran 834 tests in 188,908 s`, `OK (skipped=1)`, `TOTAL 7743 1203 84%` — o placar vivo está na seção *Estado de validação desta versão*, e este parágrafo continua sendo a medição da hora em que foi feita.

### Amarração com o PDV 4.1.0 e o Hub 2.2.0 GA (medido em 28/11/2026)

A barra 2.0 existe para que o lojista, o gestor do centro de distribuição e o
responsável pelo ponto de coleta **sejam avisados quando não estão no balcão**.
A ponte é local: o produto chama o Gaspar em `127.0.0.1:8767`, e o Gaspar decide
por onde a mensagem sai — o celular pareado pelo canal da rede interna
(`android_lan`, TCP 49998) ou a caixa postal (`smtp_email`). Nada do contrato
atravessa a internet, e nenhum dos dois produtos fala com o celular diretamente.

**O pedido é o mesmo nos dois lados.** `POST /v2/messages` com
`{id_externo, destino, mensagem, chave_repeticao}`, cabeçalho `X-Api-Token` e o
trio de assinatura `X-Gaspar-Timestamp` / `X-Gaspar-Nonce` /
`X-Gaspar-Signature` (HMAC-SHA256 de `MÉTODO\ncaminho\ntimestamp\nnonce\nsha256(corpo)`,
com a **chave sendo o segredo da origem**, não o token). A resposta é `202` com
`{ok, criado, pedido, aviso}` — e `202` quer dizer uma coisa só: o pedido está
guardado (`gaspar/messaging/local_api.py:331-368`). Quem acompanha a entrega é a
trilha `GET /v2/events`, não o código do POST. Os códigos que um produto precisa
saber tratar, todos medidos no servidor: `400` corpo inválido, `401` credencial
ausente ou assinatura ausente/inválida/expirada/**`pedido repetido`**, `403`
pedido vindo de fora do computador ou **`origem_diferente`**, `429` cota de
minuto (20) ou do dia (300) da origem, `500` disco e `507` fila cheia (2.000).

**Quem já chama (medido nas pontas, fora deste repositório):**

| Produto | Onde está | O que dispara | Fila e prazos próprios |
| --- | --- | --- | --- |
| **PDV v4.1.0** | `caracore-pdv-gaspar-42`, branch `feature/4.1.0-gaspar-v2` @ `c824376`; `GasparV2Client.java:57,121-174` | só **venda finalizada** (`GasparGatilhoDeVenda.java:55`, `AFTER_SUCCESS`) | fila SQLite própria, varredura a cada 30 s, lote 20, 10 tentativas, timeout 5 s |
| **Hub v2.2.0 GA** | `caracore-hub`, `master` @ `839ff83` + branch `feat/gaspar-integracao` @ `372f3e8`; `GasparClient.java:34-36`, `GasparConfig.java:52` | **`CHEGADA`** (recebimento) e **`PRONTO`** (`TipoAvisoGaspar.java:13-14`) | agenda depois do commit, `catch` largo (`GasparAvisoService.java:77-85`), disparante a cada 60 s (20 s de espera inicial), lote 20, 5 tentativas, escada 30 s → 2 min → 10 min → 1 h, timeouts 3 s/5 s/8 s |

**Amarração de data.** O build verde do PDV 4.1.0 está marcado em **24/03/2027**
(`caracore-pdv-gaspar-42: docs/arquitetura/PLANO_INTEGRACAO_GASPAR_20261121.md:1012`,
decisão D-GS-3 de 21/11/2026) e o GA do Hub 2.2.0 em **06/04/2027**
(`caracore-hub: docs/INDICE.md:76`). Os dois clientes só têm com quem falar depois
que a barra 2.0 for publicada — e ela continua retida pela bancada #171: sem
etiqueta `gaspar-v2.0`, o canal vivo de hoje anuncia apenas a 1.7.4 com pacotes de
computador.

**Lacunas nomeadas na auditoria de 28/11/2026 — G-1, G-5 e G-6 tratadas na árvore
(sem commit); G-2, G-3 e G-4 continuam decisão do dono:**

- **G-1 — resolvido na árvore em 28/11/2026: a janela de emissão existe.**
  `gaspar/app.py:659` ganha **Criar acesso de programa** na aba Celular / SMS, e o
  caminho real passa por `_com_credenciais` (`gaspar/app.py:1296`),
  `_abrir_janela_de_acesso` (`:1320`) e `_emitir_acesso` (`:1446`). Com a barra ligada a
  emissão usa o cofre vivo (`service.credentials`); desligada, abre a mesma fila por
  alguns instantes (`MessageStore(data_dir()/messaging.db, vault)`) e fecha — nenhuma
  porta de rede se abre para isso. As duas chaves aparecem **só na tela** e cobertas por
  `*`; o histórico grava «Acesso criado para CaraCore PDV», nunca o texto. Girar
  substitui o par e o token antigo para de resolver; fechar a janela esquece o texto e
  mantém o acesso válido. Doze casos em `tests/test_app.py:1483`
  (`AcessoDeProgramaTests`) travam isso, e a mordida delas foi provada por nove
  mutações unitárias em `.auditoria/mordida_g1_v2.py`: **oito acenderam exatamente o
  caso nomeado** (janela que emite sozinha, botão livre sem a caixa, par que não chega à
  tela, máscara perdida, log que grava a chave, giro que mantém o par velho, janela que
  liga o motor, emissão que ignora o cofre vivo) e **uma ficou verde por duplicação de
  defesa** — tirar o `show="*"` do widget não abre buraco porque `_emitir_acesso` repõe a
  máscara. As fontes voltaram byte a byte (`restaurado identico: True`). A frase antiga deste item — «zero chamador no
  painel, varredura por `credencial` = 0 linhas» — descrevia o `app.py` de antes desta
  onda e vale só para o tronco publicado (`2480bbd`).
- **G-2 — o meio é escolhido por origem, não por pedido.** `messaging.json` guarda
  `transports = {"PDV": ..., "HUB": ...}` (`gaspar/messaging/config.py:92`), então o
  produto não decide «este evento por SMS, aquele por e-mail». A ponte de e-mail
  existe do lado do Gaspar, e nenhum dos dois produtos a usa: o PDV tem SMTP próprio
  fora da barra, e o Hub não tem canal de e-mail nenhum.
- **G-3 — o Hub ainda não avisa retirada, expedição nem cobrança de prazo.**
  `registrarRetirada` (`PedidoService.java:97`) não agenda nada, e a lista está
  fechada no banco: `CHECK (tipo IN ('CHEGADA','PRONTO'))`
  (`V21__avisos_sms_gaspar.sql:60`).
- **G-4 — o Hub não separa PUDO Condomínio de PUDO Clássico.** `GasparAvisoService`
  nunca lê `PerfilOperacao` (`PerfilOperacao.java:23-29`); os dois modos dividem os
  mesmos dois modelos, e a cobertura do condomínio é hoje o marcador `{unidade}`.
- **G-5 — resolvido em 28/11/2026 na árvore do Hub (fora deste repositório, sem
  commit).** O stub de `GasparClientTest.java:104` devolvia **409** para nonce
  repetido; hoje devolve **401 `pedido repetido`** com o mesmo corpo `{ok:false,
  error:...}` do servidor (`gaspar/messaging/local_api.py:180`), e a string
  `origem_diferente` passa a aparecer no Java: entraram quatro casos (15 → 19
  `@Test`) — repetição do nonce pela barra, o `401` de repetição classificado como
  `AUTENTICACAO` **não** tentável, o `403 origem_diferente` como `AUTORIZACAO` não
  tentável e o `500` como `INDISPONIVEL` tentável. Os seis códigos do contrato são
  todos tratados na prova (`400 401 403 429 500 507`). Medido com `mvn clean test`
  (o `test` sozinho reusou o `.class` compilado pela IDE): `Tests run: 19,
  Failures: 0, Errors: 0, Skipped: 0` / `BUILD SUCCESS`.
- **G-6 — um pin venceu, não dois, e a tabela do PDV nasceu mista (re-medido em
  28/11/2026).** A primeira leitura deste item, escrita nesta mesma onda, dizia
  `signing.py b1faa902… → 4903efdf…` e é **erro de instrumento meu**: ela foi medida na
  *worktree* (`gaspar/sms/signing.py` com **2520** bytes e CR=92 → `4903efdf…`), enquanto
  o pin veio do checkout principal (**2428** bytes, CR=0 → `b1faa902…`). Entre os dois
  commits o arquivo nunca mudou: o blob é `b9766839` em `4cf36c6940` **e** em `2480bbd`, e
  `git log 4cf36c6940..2480bbd -- gaspar/sms/signing.py` está vazio. A tabela abaixo é a
  conta medida byte a byte nos dois refs (os seis blobs são LF, CR=0):

  | Arquivo | blob `4cf36c6` → `2480bbd` | pin do PDV | que fim de linha o pin é |
  | --- | --- | --- | --- |
  | `gaspar/sms/signing.py` | `b9766839` (igual) | `b1faa902…` | **LF** |
  | `gaspar/messaging/local_api.py` | `ffafea1d` (igual) | `845c8e4d…` | CRLF |
  | `gaspar/messaging/config.py` | `e44944e6` (igual) | `6df85253…` | CRLF |
  | `gaspar/messaging/model.py` | `4ae985c5` (igual) | `70d85aff…` | CRLF |
  | `gaspar/messaging/credentials.py` | `e97d33f2` (igual) | `61ee1f4f…` | CRLF |
  | `gaspar/messaging/service.py` | `7f8cbffe` → `8d766f98` | `e4af6801…` → `ad2937d2…` | CRLF |

  **O único pin que venceu de verdade é `service.py`**, e o delta entre os dois commits é
  prosa dentro da docstring de `montar_meios` (**+5/−3**, **+143** bytes de blob, nenhuma
  linha executável) — o commit é rotulado **docs** e contém `.py`, então a lição de
  superfície continua: globo de código tem de entrar na conta do commit só-de-docs. Os
  outros cinco batem byte a byte nos dois refs. Atualizado em `caracore-pdv-gaspar-42:
  contratos/gaspar/`: `procedencia.json` grava o commit `2480bbd4cd…` com
  `reconferido_em: 2026-11-28`, mantém `commit_anterior: 4cf36c6940…` (a sonda de 21/11
  continua onde foi medida) e ganha o bloco `reconferencia` com `pins_intactos: 5`,
  `medicao_nova: nenhuma`, a tabela `sha256_blob_lf` (a soma canônica dos blobs, que vale
  em qualquer clone) e `decisoes_pendentes_do_dono`; `signing.py` **continua** `b1faa902…`
  na lista de pins; `SHA256SUMS` (4 linhas) e o `README.md` do contrato regravados — a
  frase antiga do README, «o hash medido vale para a árvore e para o commit», estava errada
  e foi substituída pela regra de leitura; o literal duro em
  `GasparContratoOficialTest.procedencia()` acompanhou. Prova da casa: o verificador
  devolve **39 OK / 1 aviso / 0 falhas** («os 6 arquivos pinados do Gaspar estão iguais ao
  commit 2480bbd») e a classe roda **6/0** no build do PDV (`BUILD SUCCESS`,
  `EXITCODE=0`).

**Duas coisas que esta revisão abriu e a decisão é do dono.**

- **Fim de linha do repositório — fragilidade provada, não hipotética.** Os seis blobs do
  git são LF (CR=0 medido com `git cat-file`), e o `verificar_contrato_gaspar.py` compara
  os **bytes da árvore**. Na máquina do dono a árvore é mista — `signing.py` LF (2428 B) e
  `service.py` CRLF (8544 B, CR=217) — e é só por isso que os seis pins passam hoje. Numa
  worktree do mesmo repo, o mesmo `signing.py` tem 2520 B com CR=92 e soma `4903efdf…`: um
  clone inteiramente CRLF acusaria `signing.py` como «arquivo que define o contrato mudou»
  sem que uma letra do código tivesse mudado. O contorno é escolher um lado: fixar
  `* text=auto eol=lf` no repo do Gaspar, ou fazer o verificador comparar o blob do git
  (`git rev-parse <commit>:<arquivo>`) em vez do arquivo da árvore — a tabela
  `reconferencia.sha256_blob_lf` do `procedencia.json` já deixa pronta a soma canônica.
- **A docstring do `signing.py` continua mentindo.** `gaspar/sms/signing.py:3` diz que
  «a chave da assinatura e o proprio token da API»; a medição e o `signing_key()` real
  dizem **segredo da origem**. Corrigir é uma linha de prosa dentro de um arquivo
  **pinado** byte a byte pelo `verificar_contrato_gaspar.py`, então mexer nele move o
  pin e o contrato do PDV precisa ser reconfirmado do lado de lá antes — por isso ficou
  parado.

**Revalidação dos gates depois desta onda (medido em 28/11/2026, quando a árvore ainda
não era versionada sobre a branch `feat/canal-atualizacao-apk` @ `c42272f` — que desde então foi enviada ao remoto e virou o PR #21, aberto e `CONFLICTING`/`DIRTY` contra o tronco `4cb6fc2`, medido em 30/11/2026).** Os três portões foram
reexecutados um de cada vez, sem dividir a máquina:

| Portão | Comando | Veredito medido |
| --- | --- | --- |
| Python/desktop (gate da casa) | `GASPAR_HOME=<pasta de passagem> python -m coverage run --source=gaspar -m unittest discover -s tests -p "test_*.py"` | `Ran 790 tests in 113.185s` / `OK (skipped=1)` / `GATE_EXITCODE=0`, sem `WinError 10053` nem traceback no log. São 778 + **12 novos** (a janela de acesso) |
| Cobertura | `python -m coverage report` | repo **7431 stmts / 1181 miss = 84%**; `gaspar/app.py` 1715/187 = **89%**; pacote `gaspar/messaging` 2561/144 = **94%**; `gaspar/sms/signing.py` 44/2 = 95% |
| Android | `./gradlew --no-daemon --rerun-tasks :testDebugUnitTest :lintDebug :lintReportDebug` (JDK 21 + `ANDROID_HOME` do SDK) | **156 testes / 0 falhas / 0 erros / 0 pulos** em 16 arquivos de resultado, lint **0 erros e 57 avisos**, `BUILD SUCCESSFUL in 1m 28s`, `GRADLE_EXITCODE=0` |

Duas ressalvas desta revalidação, escritas onde foram medidas:

- **O primeiro gate Android desta onda falhou por erro meu de instrumento**, não por
  defeito do lote: exportei `JAVA_HOME` do JDK 25 (o que a esteira do PDV usa) e o lint do
  AGP 8.7 recusa essa máquina virtual — `BUILD FAILED in 36s` com quatro tarefas de lint
  vermelhas (`:lintAnalyzeDebug`, `:lintAnalyzeDebugUnitTest`,
  `:lintAnalyzeDebugAndroidTest` e o serviço de classe do lint), **0 testes executados**.
  Refeito com JDK 21 (o que o `config.bat` da casa procura), veio o verde acima. Fica a
  lição: `JAVA_HOME` é por projeto, e o do PDV não serve para o Gradle do celular.
- **O `--rerun-tasks` é obrigatório para contar.** Na corrida com JDK 25 a tarefa
  `:testDebugUnitTest` apareceu como *up-to-date* e não gravou nenhum XML; um placar lido
  de diretório antigo não seria prova de nada.

Integridade conferida depois de tudo: o congelado desta onda
(`.auditoria/congelado-28-11-v9.txt`, 11 arquivos) reexecutou contra o snapshot anterior e
devolveu **10 OK e 1 divergente**, e o único que se moveu é o próprio
`manual-tecnico/tecnico.md` — nenhum `.py` do lote nem dos seis pins do contrato foi
tocado depois das somas. A casa real do lojista continua intacta:
`%APPDATA%\CaraCore\Gaspar` tem os mesmos **3 arquivos de 13/11/2026**
(`cycle_log.txt`, `sms_config.json`, `update.json`), conferidos por `sha256sum -c` antes e
depois dos gates (**3 OK / 3**), e a pasta de bancada usada pelo gate foi uma pasta de
passagem no `Temp`, apontada por `GASPAR_HOME`.

**O que esta onda acrescentou do lado do Gaspar.** Nove casos novos em
`tests/test_messaging_integracao.py`, escritos do ponto de vista de quem pede: o
`POST` devolve `202` **enquanto** o meio ainda está ocupado (medido: o handler
responde em menos de 1 s com o meio dormindo 2 s dentro do `submit`), o pedido
recusado volta para a fila e se esgota sozinho sem o produto mexer, o meio que
volta mais tarde tira o pedido pendente da fila sem ninguém empurrar, um celular
lento de um lado não faz o pedido do outro lado desaparecer, e o pacote da
mensageria não contém endereço nenhum fora do próprio computador (varredura
estática das fontes + `host` torto no arquivo devolvido a `127.0.0.1`). A mordida
do primeiro caso foi provada por mutação temporária do handler (dormir 1,5 s antes
de responder): o teste ficou vermelho exatamente na asserção de tempo, e o
detector de endereço externo acusou `gaspar/updates.py:34-35` quando apontado para
fora do pacote da mensageria — prova de que o instrumento sabe dizer não.

### Fila de polimento da Fase de Validação Real em bancada



Aberta pelo dono em 21/11/2026, no fechamento da Fase Beta na `master` (`e314969`, 714 testes). A fase que vem é a prova com aparelho físico, caixa postal de verdade e QR lido pela câmera — nada disso decidível por código. Nesta fila entram só as correções pequenas de comportamento que não mexem em contrato, porta, arquivo de estado nem na fila: o dono classificou as duas primeiras como **cosméticas**. Ela é também o endereço da «fila» a que o texto da B6-A se referia — as duas fraquezas da suíte em Windows (o caso do telefone offline que estoura o tempo e o `WinError 10053` do corpo grande, medido como herdado) continuam nela, sem correção autorizada.

| Item | Onde dói | O que fazer | Como está em 21/11/2026 |
| --- | --- | --- | --- |
| **D-1** | Aba **Celular / SMS**, botão **Enviar teste** da 1.7 — rótulo em `gaspar/app.py:534`, handler `_on_test_send` em `gaspar/app.py:1405`. Não é o **Pedido de teste** do celular (`android/src/main/res/values/strings.xml:94`), que é outra tela | Consultar `_motivo_celular_reservado()` antes de enfileirar: com o celular cedido à barra 2.0, dizer isso na tela em vez de pôr o pedido na fila de uma ponte parada — ela enviaria sozinha quando a barra se desligasse, sem ninguém ter pedido de novo. | **Medido em 21/11/2026 na árvore local, então não versionada — FECHADO depois:** o lote subiu no squash do PR #16 (`234ca97`, 21/11/2026 19:26) e está no tronco de hoje. `_on_test_send` consulta a reserva antes do `enqueue` (`gaspar/app.py:1412`), e as duas provas em `CelularSmsTests` vivem em `tests/test_app.py:771` (com reserva: nada chega à fila, `enviados == []`, e o aviso nomeia a barra) e `tests/test_app.py:791` (sem reserva: o teste sai como sempre) — linhas da árvore `a4906b2`, medidas em 28/11/2026. A frase do registro continua exata no tempo passado: na `master` `e314969` o botão ia direto ao `enqueue` sem avisar — conferido linha a linha em 28/11/2026 |
| **D-2** | Janela dos ajustes da barra (`gaspar/app.py`, `_salvar_meios` em `gaspar/app.py:1244`) | Se `config.save()` falhar, devolver o `transport_settings` ao que estava no arquivo, para a memória não carregar um canal que o disco recusou — no arranque seguinte a barra montaria o que o arquivo nega e a tela releria um ajuste que nunca foi salvo. | **Medido em 21/11/2026 na mesma árvore local, então não versionada — FECHADO depois:** subiu no mesmo squash do PR #16 (`234ca97`) e está no tronco de hoje. `_salvar_meios` anota o bloco de cada canal que toca (`gaspar/app.py:1262`, `:1268`) e devolve todos quando a escrita falha (`:1271`, laço de volta em `:1274-1275`); as duas provas em `TelaDaBarraTests` vivem em `tests/test_app.py:1285` (a janela volta atrás, memória igual) e `tests/test_app.py:1306` (o mapa inteiro de volta, sem inventar canal) — linhas da árvore `a4906b2`. Passado que continua verdadeiro: na `master` `e314969` não existia o dicionário de volta — medido por `git show` daquele arquivo em 28/11/2026 |
| **D1** | Aba **Celular / SMS**, botão **Enviar teste** (`gaspar/sms/bridge.py:48` → `gaspar/app.py:1444`, linha contada na árvore `a4906b2`) | Trocar a palavra de programa pelo que o lojista faz: o campo do número está vazio, então a frase tem de dizer «digite um número antes de testar». A casa já escreve assim no botão da barra (`gaspar/app.py:1026-1049`), que explica o caminho em vez de devolver o erro cru. | **Medido em 27/11/2026 no tronco `d28d976` (laudo independente):** com a ponte ligada e o número em branco, a janela «Envio de teste» mostrou `numero ausente` — texto interno, em minúscula, sem ação. Captura fora do repositório. **Corrigido em 28/11/2026 — versionado no lote `a4906b2` da branch `fix/d1-d6-overlay-e-numero` (sobre o tronco `22deda09`, nada empurrado):** `_on_test_send` pergunta o campo antes de chamar a ponte (`gaspar/app.py:1430`) e devolve «Digite um numero de celular no campo "Celular" antes de enviar o teste» + «Nada foi enviado, e nenhum pedido entrou na fila», com linha no registro (`gaspar/app.py:1433`); o rótulo citado é o que a tela mostra (`gaspar/app.py:531`). O `InvalidMessage("numero ausente")` do validador fica intacto — quem chama a API continua recebendo a mesma palavra. Prova: `test_pedido_de_teste_com_campo_celular_vazio_diz_onde_digitar` (`tests/test_app.py:807`, linha da árvore `a4906b2`) |
| **D2** | Painel **Celular / SMS** do computador e tela de configuração do aparelho (**Token do backup**, `android/src/main/java/br/com/caracore/pdv/sms/ConfigActivity.java:270`) | Mostrar o segredo mascarado por padrão, revelar com um toque e sem deixar a janela ser capturada junto. | **Medido em 27/11/2026:** os 32 caracteres aparecem legíveis nas duas telas, com botão Copiar. Atenuante medido: a ponte 1.7 só escuta em `127.0.0.1:8766`, e no aparelho a exibição é hoje intencional — o valor é transcrito à mão no PDV. Por isso é decisão do dono, não defeito fechado |
| **D3** | Aviso de **atualização disponível** (balão de bandeja, `gaspar/app.py` → `notify` do `pystray`) | Repetir a prova visual numa estação que aceite notificações de bandeja — a bancada física serve — e registrar no manual, para o lojista, que sem balão o aviso continua aparecendo no painel. | **Superfície sem prova visual nesta estação** (Windows 11 build 26300), medido em 27/11/2026: doze capturas cronometradas da chamada do produto e duas chamadas cruas de `Shell_NotifyIconW` com `NIF_INFO` (uma com `NIF_SHOWTIP`) não pintaram nada; o registro do sistema gravou as duas entradas e nenhuma janela de aviso existiu na enumeração. A política do sistema operacional é a causa, não a chamada do programa |
| **D4** | Tela de **histórico de decisões** do aparelho (`ConfirmationStore.java:226`) | Traduzir os rótulos internos que hoje se concatenam crus na linha que o lojista lê (`expirado`, `prazo`) para frase de balcão, mantendo o dado. | **Medido em 27/11/2026 no emulador:** a linha saiu como `28/11 01:29 — desconto R$ 15,00 (TESTE-0001): expirado via prazo`. Captura fora do repositório |
| **D5** | Aprovar um pedido sem biometria nem senha cadastrada (`android/src/main/java/br/com/caracore/pdv/sms/DeviceAuth.java:33,54` → `android/src/main/res/values/strings.xml:127`) | Dar ao cancelamento uma string própria. Hoje o app reaproveita `wifi_autorizacao_cancelada`, que fala de senha de rede num assunto de desconto. | **Medido em 27/11/2026 no emulador:** ao tocar em Aprovar sem credencial cadastrada, o aviso foi «Não autorizado. A senha continua protegida.» O comportamento (não autorizar) está certo; só o texto mente sobre o contexto |
| **D6** | Overlay — pontos de repouso (`gaspar/overlay.py:142-143` e `:156-166`) | Calcular os cantos pela área útil (`SPI_GETWORKAREA`) em vez da tela inteira, ou descontar a barra de tarefas na margem. | **Medido em 27/11/2026:** área útil `[0,48,1366,768]` com a barra no topo e canto calculado em `y=18` — o mascote pode nascer com a cabeça escondida atrás da barra. Todo o resto do overlay passou: transparência real sem fundo quadrado, `always-on-top` que não rouba o foco de digitação, ocultar e reabrir responsivos. **Corrigido em 28/11/2026 — versionado no lote `a4906b2` da branch `fix/d1-d6-overlay-e-numero` (sobre o tronco `22deda09`, nada empurrado):** os cantos saem pela área útil — `_work_area()` (`gaspar/overlay.py:156`, consulta `SPI_GETWORKAREA` na linha `171`) alimenta o `_corner_positions` (`gaspar/overlay.py:180`), e fora de Windows, ou quando a consulta falha ou devolve retângulo vazio, a tela inteira continua valendo como antes. Medido nesta estação: `(0, 48, 1366, 768)` com a barra no topo, e o primeiro canto passou de `y=18` para `y=66`. Provas: `test_corner_positions_descontam_a_barra_de_tarefas` (`tests/test_core.py:528`) mais as três da reserva (fora de Windows, consulta recusada, retângulo devolvido). A asserção que fixava `(18, 18)` continua verde porque agora é pinada na tela inteira — quem não tem barra não vê mudança |
| **D7** | Leitor de QR do pareamento (`ScanSetupActivity.java:49-54`, sem trava de orientação) | Fixar a orientação do escâner, ou devolver o painel em retrato quando ele fecha. | **Medido em 27/11/2026 no emulador:** depois de abrir o escâner o aparelho ficou em paisagem e a tela de configuração voltou deitada, precisando rolar. Foi esta a causa da leitura errada («seções perdidas») que o laudo retratou — o painel sempre esteve inteiro em retrato |
| **D8** | **Menu de contexto** do overlay e das janelas — superfície que não existe (`gaspar/tray.py:24-49` é o único menu do produto) | Nada a fazer. A linha entra aqui para que a auditoria de UI não precise procurar de novo. | **Varrido em 27/11/2026:** zero `Button-3` e zero `tk_popup` em `gaspar/`; o overlay é clicável através de propósito. Os itens da bandeja foram enumerados e vistos na captura real: Abrir painel, Simulacao ativa, Gaspar flutuante, Gaspar BlackBox, Atualizacao disponivel (só quando há versão nova), Sair |
| **L1** | Porta da API local (`127.0.0.1:8767`) aceita **metade** de um emoji: a régua de 480 conta caracteres (`gaspar/messaging/model.py:98`, `MAX_TEXTO` em `:54`), e um dígito solto do par UTF-16 passa nela | Recusar par solitário (sulrogate isolado) já na validação do texto, para o caractere impreenchível nunca entrar na fila nem no banco | **Decisão do dono, adiada em 29/11/2026 — não corrigido nesta onda.** O vazamento que ele causava está fechado na única boca que sai para a rua: a cifra do e-mail devolve `rejected("a mensagem tem caracteres que o celular nao aceita")` (`gaspar/messaging/transports/smtp_email.py:555-557`), com a mesma frase do canal do celular, e o motivo ainda passa pela faxina (`:522`). Prova: `test_meio_emoji_partido_e_recusado_sem_deixar_rastro_no_motivo` (`tests/test_messaging_email.py:1105`). Mexer em `model.py` move **pin** do contrato do PDV (`contratos/gaspar/procedencia.json`) sem bancada feita — por isso a porta continua como está e a escolha fica registrada aqui |
| **L2** | A caixa de entrada **acumula de propósito**: a ponte só lê (`BODY.PEEK[]`, `gaspar/messaging/transports/smtp_email.py:847`) e não marca, não move, não apaga | Se o dono quiser, criar alavanca explícita **«Mover para Lido depois de ler»** (com pasta configurável), desligada por padrão, do lado da caixa de entrada | **Decisão do dono, adiada até a bancada #171 (29/11/2026).** O acúmulo é deliberado e está travado por teste: `test_a_ponte_nao_marca_nao_move_nao_apaga_nada_na_caixa` (`tests/test_messaging_email.py:1179`) exige que a conversa inteira seja `login/select/search/fetch/logout` e grava alarme se aparecer verbo que mexe. O que não acumula é o estado do computador: a lista de lidos tem teto de 400 (`:88`) e os recibos rolam em 200 (`:89`), provados em `tests/test_messaging_email.py:1212`. A alavanca que move recado é a única mudança que **edita a caixa postal do lojista**, e nenhuma caixa real foi aberta até hoje — por isso ela só pode nascer depois da #171 |
| **L3** | Os **480 do PDV e do aplicativo** e os **480 do Gaspar** não são a mesma régua: o Java conta unidades UTF-16 (`pdv-apps/src/main/java/br/com/caracore/pdv/integration/gaspar/GasparFilaService.java:138` e `android/src/main/java/br/com/caracore/pdv/sms/SmsDispatch.java:100`), o Python conta caracteres (`gaspar/messaging/model.py:98`) | Escolher um dono único para a barra (a mais dura é a do Java) e gravar a escolha no `procedencia.json` para o contrato dizer o que mede | **Lacuna declarada em 29/11/2026, nenhum dos lados alterado.** Medido na mesma string: 😄 vale **1** no Gaspar, **2** no PDV e no app, 4 bytes; a família 👨‍👩‍👧 vale **5** × **8** × 18. Consequência prática: um texto de 241 a 480 emojis é aceito pelo mascote e recusado antes pelo PDV — o caminho inverso não existe, porque o que passa em UTF-16 passa em caracteres. Se um cliente chamar a porta direto, o celular recusa na tela (`SendSmsActivity.java:47`) e a recusa volta como motivo da fila (`android_lan.py:470`), então nada é truncado em silêncio. A recusa do PDV já é frase de balcão («O aviso não foi guardado: … tem N caracteres», `GasparFilaService.java:139`), então o lojista não perde o texto: ele encurta. Prova da régua dos dois lados no teste `test_a_barra_dos_480_conta_caractere_de_verdade_nao_unidade_utf16` (`tests/test_messaging_email.py:1019`) |
| **L4** | Texto escrito por fora pode chegar à tela sem faxina: o motor grava `str(exc)` cru no `reference` do pedido (`gaspar/messaging/dispatcher.py:102`), na barra (`:85`) e na health (`:112`); o motorista do celular grava a fala da rede no motivo (`gaspar/messaging/transports/android_lan.py:448`) e o `error` que o celular responder (`:470`) | Decide o dono: ou se centraliza uma faxina no motor (que não conhece segredo de ninguém), ou se grava como contrato que **cada motorista limpa o texto que escreve** — como o e-mail já faz em `_razao()` (`transports/smtp_email.py:522`) | **Nenhum vazamento medido (29/11/2026).** A sonda da fila real confirmou que credencial nenhuma sai por ali: nenhum caminho do produto coloca senha ou segredo numa exceção de soquete ou num ack, o `reference` do pedido nunca é lido por tela nem pela API, e o teto de 64/80/120/200 caracteres limita o estrago. O que existe é ausência de regra: hoje a proteção de dado é por arquivo, não por contrato. Fica registrado para a banca não procurar de novo |

**De onde vêm L1 a L4, gravado em 29/11/2026.** As quatro linhas nasceram da onda que liberou **emoji no texto até 480 caracteres** e conferiu o que fica nos registros (`### Emoji, payload enxuto e o que pode ficar no registro — onda de 29/11/2026`, mais acima). Nenhuma delas é defeito aberto: as quatro são **decisão do dono** — duas por mexerem em pin do contrato ou na caixa postal real, uma por ser assimetria entre produtos que hoje se respeitam, e a última (L4) por ser escolha de arquitetura de contrato, sem vazamento medido. Fora delas, o que a onda corrigiu de verdade está no código (a senha que o servidor devolvia no erro de protocolo e o emoji partido que derrubava a cifra), e por isso não entra aqui.

**De onde vêm D1 a D8 (sem hífen), gravado em 27/11/2026.** Os oito itens acima não são da lista **D-1/D-2 (com hífen)**, aberta pelo dono em 21/11: eles vêm do **laudo de auditoria independente** do app do computador e da ponte LAN SMS do celular, medido sobre o tronco `d28d976` com o produto rodando em pasta de passagem (`GASPAR_HOME` fora do repositório) e o aparelho simulado em retrato. Cuidado com a sigla solta: `**D6:**` também aparece mais acima neste arquivo, e ali é um achado de onda de testes, não desta fila. O laudo fechou **sem achado** as duas pernas que a bancada não precisa repetir: a integridade do canal (o manifesto 1.7.4 é válido pela assinatura Ed25519 conferida com a chave que acompanha o app, e o instalador publicado tem o SHA-256 e o tamanho que o payload assinado promete) e a telemetria (o único destino externo do programa é o próprio servidor de atualização do dono, por HTTPS, sem enviar identificador de máquina ou de loja). O que a auditoria **não** tocou, e por isso continua de pé: nenhum arquivo do repositório foi alterado por ela, nada foi empurrado, etiquetado ou publicado, e a base real conferida por hash antes e depois saiu igual (`cycle_log.txt` 744 B `97d3b62c…`, `sms_config.json` 913 B `060c8dd1…`, `update.json` 64 B `beeb33bb…`). As capturas citadas vivem em pasta de passagem (`%TEMP%\gaspar-auditoria`) e envelhecem com o disco: quem retomar re-mede contra a ponta da `master`, não contra o print.

**Medida do lote local** (21/11/2026, Python 3.13, `GASPAR_HOME` em área de passagem): **718 testes OK** e 1 pulo, repositório em **84%**, `gaspar/app.py` em **89%** e `gaspar/messaging/convivencia.py` em **100%**. Os quatro casos novos são os dois de cada linha da tabela.

**Nada desta fila saiu da máquina** — assim registrado no dia 21/11/2026: sem commit, sem push, sem etiqueta e sem release, e a ponta daquela data (`e314969`) estava limpa e verde nos seus 714 testes. Handoff envelhece — quem retomar a 2.0 re-medir a árvore antes de assumir que este lote local continua onde está. **Como o lote sobe (gravado pelo dono em 21/11/2026):** D-1 e D-2 não teriam commit próprio — iriam no mesmo empacotamento das provas de bancada (aparelho físico e caixa postal de verdade), porque a fase que os julga é a mesma que os mede. **O que mudou depois (conferido em 28/11/2026):** na noite de 21/11/2026 o dono decidiu subir D-1 e D-2 antes da bancada; o lote foi commitado (`810a91a`), o Portão passou verde no próprio SHA e o merge entrou na `master` pelo squash `234ca97`. Etiqueta, release e canal continuam retidos pela bancada. A suíte da ponta não é mais 714: o Portão mediu **718 testes** em 45,7 s, `OK (skipped=2)`, `TOTAL 7245 1170 84%` no SHA `89a750b` da ponta do PR #18, cuja árvore é byte a byte a árvore de `77ea5547`. **A ponta andou mais duas vezes no mesmo dia:** o PR #5 entrou por squash em `22deda09` — a suíte subiu para **736** com a trava dos padrões desligados — e o lote da bancada D1+D6 continua fora do tronco, versionado só na branch `fix/d1-d6-overlay-e-numero`, onde a suíte é **741**.

**Lote de 28/11/2026 — D1 e D6.** Dois arquivos de código e dois de teste: `gaspar/overlay.py` (os cantos passam pela área útil) e `gaspar/app.py` (a frase do número em branco no botão **Enviar teste**). **Primeira medida, em árvore local sobre `77ea5547`:** gate **723 testes OK** e 1 pulo em 144,6 s, repositório em **84%** (`TOTAL 7268 1163`), `gaspar/app.py` **89%**, `gaspar/messaging/convivencia.py` **100%**, e **zero** linhas de ruído de Tk ou `WinError 10053` no log. A conta fechava: 718 da ponta + 5 novos. **Re-medido depois de o tronco andar (28/11/2026 às 11:45Z):** o lote entrou por `cherry-pick -x` do commit local `1188702` na branch `fix/d1-d6-overlay-e-numero`, aberta de `22deda09`, e virou `a4906b2`. Gate na árvore nova (Python 3.13, `GASPAR_HOME` em pasta de passagem): **`Ran 741 tests in 136,6 s`, `OK (skipped=1)`, `TOTAL 7281 1159 84%`** — os 736 do tronco mais os mesmos 5 novos; `gaspar/app.py` **89%**, `gaspar/sms/config.py` **91%**, `gaspar/messaging/convivencia.py` **100%**, zero `ERROR`/`FAIL`, zero ruído de Tk e zero `WinError 10053` nas duas passadas. A trava dos padrões desligados continua verde aqui: **19/19** na passada isolada e **6/6** na classe do painel. Duas declarações honestas: `gaspar/overlay.py` continua em **21%** de cobertura — os cantos e a área útil são provados chamando os métodos direto, não com um overlay vivo na tela — e a base real saiu intocada no tamanho, no hash e no `mtime` (`cycle_log.txt` 744 B `97d3b62c`, `sms_config.json` 913 B `060c8dd1`, `update.json` 64 B `beeb33bb`, os três de 13/11/2026). **Fechado em 28/11/2026:** o lote subiu na branch `fix/d1-d6-overlay-e-numero` (`a4906b2` + `740468d`), o PR #19 entrou por squash em `734909e` às 14:14Z com a mesma árvore do head (`734909e^{tree}` == `740468d^{tree}`) e o **Portão verde no SHA enviado** — run `46142458179`: `741 tests in 43,164 s`, `OK (skipped=2)`, `TOTAL 7281 1171 84%`, com `Testes (Linux)` no mesmo head (run `46142458176`: `741 in 42,750 s`, `TOTAL 7281 1175 84%`). O push da `master` reexecitou a suíte no commit mesclado (run `46153596120`: `741 in 46,011 s`, `OK (skipped=2)`, `TOTAL 7281 1171 84%`). O `skipped` de 1 no Windows contra 2 no Linux é plataforma: a classe `PermissoesDaChaveTeste` tem casos travados por sistema operacional. **O que continua em aberto:** o empacotamento ficou `skipped` e é decisão do dono, e a bancada com aparelho físico e caixa postal de verdade (#171) segue sendo o portão da publicação — nada da 2.0 foi etiquetado ou publicado por causa deste merge. **(Re-derivado em 30/11/2026:)** a frase acima vale para o merge do PR #19, não para a ponta de hoje: a etiqueta `android-v2.0` passou a existir (anotada — objeto `1b5468f`, commit `c79fa39`), a esteira rodou nela em 30/11 às 00:56Z (`completed/success`) e abriu o rascunho `App Android 2.0` com quatro ativos. **Publicado continua zero:** o rascunho está `draft=true`, `gaspar-v2.0` não existe, e a última execução do `channel.yml` é de 14/11/2026 às 00:07Z no commit `2073327`.

**A próxima etapa, com nome (gravado pelo dono em 21/11/2026).** É a **validação de bancada**: um **aparelho físico** Android pareado pelo QR da loja e uma **caixa postal Gmail de verdade** na ponte de e-mail — sem emulador, sem soquete de mentira, sem caixa de teste. Ela é que fecha o único buraco de evidência que sobrou da Fase Beta: os 714 testes provam tela, arquivo e a decisão sobre a ponte; nenhum deles viu aparelho, chip, caixa postal real ou Wi-Fi de balcão; o pareamento e a caixa dependem de material que só o dono tem na mão (aparelho, número e caixa postal). **A bancada é o portão: nada se adianta antes dela** — escrito assim em 21/11/2026 e **retoque do próprio dono na noite daquele dia**, que subiu D-1 e D-2 antes da prova física (PR #16, `234ca97`). O que continua retido pela bancada são as outras aberturas registradas acima (o motorista `usb_modem` e a publicação do app Android 2.0 com etiqueta, release e canal). Quem retomar a 2.0 começa pela bancada, reporta o que mediu no aparelho e na caixa, e só depois volta a esta tabela.

#### O roteiro da bancada (gravado em 21/11/2026, antes de qualquer execução)

**Material que só o dono tem (nada disto é comprável por código).**

Nota de 02/12/2026: o APK local de depuração citado no registro histórico abaixo foi removido após a migração.

- Celular Android com chip físico e crédito, Android 7.0 ou mais novo (`minSdk 24` em `build.gradle:23` no [repositório Android](https://github.com/chmulato/caracore-gasparzinho)).
- **O pacote 2.0 não está publicado.** A release pública para em `android-v1.7`; na árvore desta estação só existe o APK de teste `android/build/outputs/apk/debug/pdv-sms-enviar-2.0.apk`, assinado como depuração, porque a assinatura de release depende de `keystore.properties` que a máquina de build não tem (`android/build.gradle:34-50`, o bloco inteiro é condicionado por `if (hasSigning)`). Consequência medida: instalar esse pacote por cima do 1.7 publicado exige desinstalar o 1.7 antes (certificados diferentes), **e desinstalar apaga o pareamento do aparelho**. **(Re-derivado em 30/11/2026:)** a esteira **tem** os segredos e já produziu o pacote assinado — o rascunho `App Android 2.0` traz `pdv-sms-enviar-2.0-release.apk` (2.181.169 B, SHA-256 `f538042e…`), `.aab` (1.961.962 B, `7361cc7d…`), `CERT-FINGERPRINT-gaspar.txt` e `SHA256SUMS.txt`, e o APK **verifica** com `apksigner` (exit 0, esquema **v2**) sob o certificado `c2f09b23…f79ccb` (P-3). Continua valendo o que é desta máquina: o APK da variante release gerado localmente (`pdv-sms-enviar-2.0-release.apk`, 2.177.097 B, `7afbd71a…`) **não verifica** — `DOES NOT VERIFY  ERROR: Missing META-INF/MANIFEST.MF` —, ou seja, não é instalável.
- O 1.7 publicado **já escuta a 49998** (`GatewayListenerService.java:39-40,125` está na etiqueta) mas **não tem a ponte de e-mail** — a varredura da etiqueta `android-v1.7` acha zero arquivos `Email*`/`Imap*`. Então a bancada do pilar e-mail depende do pacote local não publicado; a do pilar celular pode ser feita com o app que está no ar.
- Caixa **Gmail** da loja com **senha de aplicativo** (não a senha da conta). O código selo o que receber e aceita qualquer texto (`smtp_email.py:167`); gerar a senha de app é passo do painel do Google, fora do Gaspar.

**Passos no computador (dono).**

1. Aba **Celular / SMS**, quadro **Mensagens pelo computador (barra 2.0)**, botão **Ajustar celular e caixa de e-mail**.
2. No canal do celular: **Este canal esta ligado** e, em **Segredo do pareamento**, colar a chave que o pareamento já usa — ela **não migra sozinha** do `sms_config.json` da 1.7 (`app.py:112-126` são os campos; o selo sai por `app.py:1229-1236`). **Chave do celular (vem do pareamento)** é o outro lado do mesmo segredo.
3. Na caixa de e-mail: **Esta caixa de e-mail esta ligada**, **Conta da loja** (o Gmail da loja), **Senha de app da conta**, **Servidor de saida** `smtp.gmail.com` com **Porta de saida** `465` e cifra SSL, **Servidor de entrada (le a resposta do celular)** `imap.gmail.com` (`993`), **Caixa onde o pedido entra** vazia (= a própria conta) e **Chave da ponte** com a mesma base64 dos dois lados.
4. Botão **Testar acesso** antes de ligar nada: no e-mail ele autentica no SMTP e fecha a conversa, e só sonda a entrada se o host de entrada estiver preenchido; no celular ele abre e fecha o TCP sem enviar byte (`smtp_email.py:427-485`, `android_lan.py:290-316`).
5. Ligar a caixinha **Ligar a barra de mensagens** e escolher por origem: **CaraCore PDV envia por:** celular pelo Wi-Fi, **CaraCore Hub envia por:** caixa de e-mail. Na 1.7, o botão **Parear celular** gera o QR com o endereço do computador e o segredo (`app.py:526`, payload em `sms/config.py:141-158`) — vale 15 minutos.

**Passos no aparelho (dono).**

1. Instalar o pacote, aceitar **Permissões de SMS** e notificações, e ligar **Permitir envio de SMS** (`ConfigActivity.java:196-204`).
2. Conectar no Wi-Fi da loja pelo ajuste do próprio Android. O painel do Wi-Fi do app só guarda, mostra e gera QR da rede (`WifiQr.java:13`); ele **não** conecta ninguém.
3. Ler o QR de pareamento do computador (**Configurar com QR Code**) ou colar a chave e **Salvar e iniciar gateway** — é aqui que o aparelho aprende o endereço do computador (`ScanSetupActivity.java:49-54`).
4. **Abrir painel do e-mail**: **Endereço do e-mail da loja**, **Senha do aplicativo**, e em **Mais opções (endereço dos servidores)** o servidor de entrada com `993`, o de saída com `465` e a **Caixa onde o computador escreve** (`EmailActivity.java:59-65`, rótulos em `res/values/strings.xml:173-186`). Depois **Guardar** e **Testar agora**.
5. Ligar **Receber pedidos por e-mail** e deixar o serviço vivo: ele segura uma notificação contínua e o gateway se encerra sem pareamento (`EmailPonteServico.java:71-100`, `GatewayListenerService.java:59-62`); no reboot ele volta sozinho (`BootReceiver.java:18-21`).

**O que a bancada tem de provar, com a régua de cada prova.**

| Prova | Caminho real | Fecha quando |
| --- | --- | --- |
| SMS pelo celular da loja | fila 2.0 → TCP 49998 → `SmsManager` (`PhoneRadio.java:25-36`) → recibo em `POST /api/mobile/receipt` na porta 8766 | o pedido na fila muda para `enviado` e depois `entregue` por `gaspar/messaging/comprovantes.py`, com a origem vinda da fila e não do aparelho |
| SMS pela caixa Gmail | computador escreve `GASPAR <origem> <id>` com corpo cifrado → app lê por IMAP (`UID FETCH … BODY.PEEK[]`, sem apagar) → chip envia → recibo volta pelo mesmo e-mail | idem, e a caixa continua com os recados após a leitura |
| As duas chaves da caixa de e-mail | **Esta caixa de e-mail está ligada** + **Liga fora de alcance** (`gaspar/app.py:700`), com o `messaging.json` da estação de teste | com a segunda desligada, a barra mostra a caixa indisponível citando o nome da chave e nenhum pedido sai da rede da loja; com ela ligada, o mesmo pedido passa pela caixa Gmail. **Entrou na régua em 29/11/2026 junto com a chave — ainda não medido em bancada** |
| Precedência da 49998 | barra ligada: ponte 1.7 cede; barra desligada: 1.7 retoma | `503 celular_reservado` no `POST /api/sms` da 8766 com a barra ligada, `202` com ela desligada |
| Padrão de fábrica | perfil limpo em pasta de passagem | nenhum `messaging.json` é criado — `enabled: false` vem do default do código — e nenhuma das portas 49998/49999/8766/8767 abre. **Medido em 28/11/2026: PASSA**, com a ressalva de que abrir o serviço já grava `messaging-vault.key` e `messaging.db` na pasta, com a barra desligada |

**O que a bancada não pode prometer (lacunas medidas hoje, antes de culpar o aparelho).**

- **O endereço de volta não é preenchido pelo caminho 2.0.** `base_url` existe no motorista (`android_lan.py:161`) e só vai no quadro se estiver cheio (`android_lan.py:371-372`), mas **não há campo na tela nem escritor no produto** — quem ensina o endereço ao celular hoje é o QR da 1.7 (`ScanSetupActivity.java:51`) ou o `base` do comando da ponte 1.7 (`app.py:717`, `sms/protocol.py:43-44`). Sem isso o comprovante não tem para onde voltar.
- **A emissão deixou de ser só de script, mas nenhum produto chamou a janela ainda.** **Regravado em 29/11/2026 na árvore local sobre o tronco `2480bbd` (onda da janela de acesso de programa — nada commitado):** a credencial da API 8767 sai do botão **Criar acesso de programa** da aba **Celular / SMS** (`gaspar/app.py:1744` → `CredentialVault.issue`, `gaspar/messaging/credentials.py:77`), o mesmo cofre que a API local consulta para assinar um pedido; a frase anterior — «nenhum programa do produto emite, só o script de auditoria `.auditoria/sonda_alpha.py:139-140`» — era do tronco e foi superada pela janela. Continua verdadeiro, e é o que a bancada tem de provar: **nenhum dos produtos (PDV, Hub, Ink, CSO) pediu acesso pela tela** — o trecho PDV/Hub → fila segue percorrido apenas por sonda, porque `service.issue_credential` tem **zero** chamada de produto e a janela vai pelo cofre direto (lacuna **G-1** / **G8.2**, decisão de emissor canônico ainda do dono).
- **A sonda do e-mail é cega para a leitura quando falta o host de entrada** (`smtp_email.py:457-485`): «acesso conferido» aí quer dizer SMTP autenticou, nada mais.
- **O botão Pedido de teste do app não prova canal.** Ele cria um pedido local de origem `teste` (`ConfigActivity.java:375-390`) e a resposta nem chega ao computador (`ConfirmationResponder.java:23-25`).
- **Licença não é portão de envio no app:** nenhum caminho de envio chama `isLicencaValida()`, então «enviou com licença inativa» não é defeito novo.
- **No aparelho só existe IMAP** (zero POP3 em `EmailActivity`/`EmailBridge`), enquanto o computador tem reserva POP3. Se o Gmail fechar o IMAP, a bancada trava do lado do celular.
- `usb_modem` continua sem motorista.

**O que a bancada gasta de verdade.** SMS cobrado pelo chip (o app tem teto de 300 por dia e a barra tem cota por origem e por minuto), e-mails reais entrando na caixa do Gmail, e uma autenticação real no Google a cada **Testar agora** — se o campo for preenchido com a senha da conta em vez da senha de app, o bloqueio vem do provedor, não do Gaspar. Recomendação medida pelo desenho: usar o número do próprio operador como destinatário.

**A regra do portão, repetida de propósito:** nada acima se executa antes da palavra do dono, e nada se adianta depois desta tabela sem que a bancada tenha sido feita e reportada.

### Padrões desligados: a trava de 28/11/2026

- **Tronco do dia:** `77ea5547` (PR #18, laudo da bancada na fila de polimento acima). Publicado continua `gaspar-v1.7.4` no computador e `android-v1.7` no celular — nada se moveu neste dia.
- **PR #5 reaberta:** a branch dos padrões seguros (`fix/padroes-seguros`) voltou contra o tronco de hoje no SHA `c4b575a`, com os conflitos resolvidos só em `README.md` e `docs/index.html`. Portão verde no mesmo SHA: **718 testes em 47,8 s**, `OK (skipped=2)`, `TOTAL 7245 1170 84%`, com os três empacotadores em `skipping`. **Mesclado depois, no mesmo dia (palavra do dono):** a ponta ainda ganhou a trava (`e99ed88`), o Portão reexecitou nela e o PR #5 entrou por squash em **`22deda09`** às 11:32Z — pai `77ea5547`, árvore byte a byte a do SHA medido. A branch `fix/padroes-seguros` foi mantida nos dois lados.
- **O que ela move no código:** `gaspar/config.py:31,32,33,36` (`simulate_mouse`, `press_key`, `keep_teams`, `auto_start`) e `gaspar/config.py:77` (tecla que não existe cai para `none`), `gaspar/sms/config.py:44` (a ponte 1.x nasce fechada) e cinco endereços fora de `gaspar/telemetry_hosts.py` — **34 → 29**, o número da seção do BlackBox.
- **A trava (18 casos novos, suíte 718 → 736):** `tests/test_padroes_desligados.py` (16 casos: painel, ponte 1.x e barra 2.0, cada um com o arquivo que não cita o acionamento e com a escolha gravada que prevalece), `tests/test_isolamento.py:60` (login, marketplace e gestão de nuvem fora da lista, e a contagem de 29 amarrada a este arquivo) e `tests/test_app.py:397` (com o padrão desligado, **Ativar** avisa e não inicia). Medido na árvore, passada isolada: **19/19 em 0,09 s** (arquivo da trava + isolamento) e **6/6 em 2,5 s** na classe do painel (`ConstrucaoTests`), com `GASPAR_HOME` em pasta de passagem.
- **A prova de que a trava morder (medida nesta árvore):** religar `simulate_mouse`, `press_key`, `keep_teams`, `auto_start` e `SmsConfig.enabled`, e reinserir `login.microsoftonline.com` na lista do BlackBox deu **5 falhas** nos arquivos de trava (`test_padroes_desligados` + `test_isolamento`, 19 casos) e **2 falhas** na classe do painel (`ConstrucaoTests`, 6 casos). Os três arquivos de código voltaram por cópia da pasta de passagem com o SHA-256 conferido (`037a2894…`, `af2d72f8…`, `375d40fc…`) e as duas passadas voltaram verdes: **19/19 em 0,13 s** e **6/6 em 2,9 s**. Sem essa medida a trava é só texto.
- **Achado medido ao escrever a trava e corrigido na mesma branch:** `gaspar/sms/config.py` convertia `enabled` com `bool(valor)`, então texto que nega (`"false"`, `"0"`, `"nao"`, `"off"`) **ligava** a ponte 1.x; a barra 2.0 já acertava — `_as_bool` em `gaspar/messaging/config.py:45` devolve desligado para texto que não entende. Corrigido com a mesma regra no lado da ponte: `_as_bool` em `gaspar/sms/config.py:176` chamado por `_coerce` em `:199` — sim claro liga, negação clara desliga, o resto deixa o valor de antes. Medido antes e depois: **vermelho** `Ran 16 tests … FAILED (failures=2)` (`AssertionError: True is not false` em `tests/test_padroes_desligados.py:103`), **verde** `Ran 104 tests in 12,0 s OK` na família de SMS/mensageria e `Ran 134 tests in 69,8 s OK` em `tests/test_app.py`. Os três casos que amarram isso são `tests/test_padroes_desligados.py:88`, `:95` e `:106`.
- **Gate completo na árvore (28/11/2026 às 11:02Z):** `Ran 736 tests in 129,6 s`, `OK (skipped=1)`, `TOTAL 7258 1157 84%` — os 718 versionados mais os 18 casos novos fecham exatamente em 736, e o piso do Portão (70%) está folgado. Rodado com `GASPAR_HOME` em pasta de passagem; a pasta real de dados seguiu sem arquivo alterado, e o flaky conhecido de soquete (`WinError 10053`, fila #169) não apareceu nesta passada. **Fato de 28/11/2026, depois do push autorizado:** o Portão reexecitou no SHA novo — a ponta `e99ed88`, que tem a trava, passou no Linux com **736 testes em 48,965 s**, `OK (skipped=2)`, `TOTAL 7258 1173 84%` (run `46139650231`), e o push da master mediu **736 em 46,974 s**, `TOTAL 7258 1169 84%` (run `46140333137`) no squash `22deda09`. A frase anterior — «ainda precisa reexecitar» — estava vencida pelo próprio envio; o verde de 718 era do `c4b575a`, que não tinha esta trava.
- **O que a trava não prova:** a metade de aparelho. A linha **Padrão de fábrica** da tabela de provas da bancada foi **medida em 28/11/2026** com perfil limpo em pasta de passagem e **passa**: nenhum `messaging.json` nasce (o desligado é default do código) e nenhuma porta abre. A medição ainda trocou uma palavra da linha — «`messaging.json` nascendo com `enabled: false`» — porque a construção do serviço grava a chave do cofre e o arquivo da fila antes de qualquer `start()`, com a barra desligada. O que continua sem prova aqui é o aparelho, e quem fecha isso é a bancada (#171).
- **Fora deste lote:** nada de etiqueta (`gaspar-v*` / `android-v*`), release, canal ou motorista `usb_modem`. O lote local `1188702` (cantos do overlay pela área útil e a frase do número vazio) **não** entrou no PR #5 nem no tronco: em 28/11/2026 foi isolado na branch `fix/d1-d6-overlay-e-numero` — `cherry-pick -x` sobre `22deda09`, commit `a4906b2` — onde o gate local mede **741 testes**. Continua sem push, sem PR e sem etiqueta, e o `master` local da estação segue preservado com o `1188702` por cima. **(Re-derivado em 30/11/2026:)** desta linha só a primeira frase ainda vale. O lote subiu: a branch está no remoto em `740468d`, o PR #19 entrou por squash em `734909e` com o Portão verde no SHA enviado, e o `master` local foi realinhado com o `1188702` guardado em `backup/master-1188702-28-11`. Etiquetas e release também deixaram de estar «fora»: `android-v2.0` existe desde 30/11/2026 (`c79fa39`) com rascunho assinado pela esteira. `gaspar-v2.0` não existe, o `channel.yml` não roda desde 14/11/2026 (`2073327`) e o motorista `usb_modem` **não tem código** — `gaspar/messaging/transports/factory.py:45` registra «o motorista do modem USB ainda nao foi escrito» e a pasta `gaspar/messaging/transports/` só tem `android_lan`, `loopback` e `smtp_email`.

## Canal de atualização

O Gaspar tem um canal próprio. O aplicativo consulta um único arquivo assinado,
o `latest.json`, entregue por dois endereços. Cada endereço tem **dois papéis**,
e são os papéis que nomes como `url_de_publicacao` e `url_de_gateway` guardam em
`release/channel.json` — trocá-los de lugar parece um "conserto" e quebra a prova:

- **`url_de_publicacao`** (`gaspar.caracore.com.br`) é a **origem**: onde a
  esteira `channel.yml` escreve, e o endereço em que a conferência feita logo
  depois de publicar espera o arquivo aparecer. Para o aplicativo ele é a
  **reserva**.
- **`url_de_gateway`** (`api.caracore.com.br`) é o **espelho** dessa publicação e
  o **principal** da consulta: desde a 1.7.2 o aplicativo tenta o gateway primeiro.

```text
principal  https://api.caracore.com.br/releases/gaspar/latest.json
reserva    https://gaspar.caracore.com.br/latest.json
```

Os dois endereços entregam os mesmos bytes. A assinatura é conferida em
qualquer um deles com a chave pública embutida, então a reserva não é um
caminho mais fraco: se o gateway devolver um manifesto que não confere, a
atualização não é aceita. Quando a reserva responde, o log registra
`Canal de atualizacao: respondendo pelo endereco de reserva.`; a volta ao
principal também fica registrada.

O DNS `gaspar.caracore.com.br` aponta para `chmulato.github.io`; a esteira
[`channel.yml`](../.github/workflows/channel.yml) publica o arquivo depois de
conferir a assinatura. A mesma publicação serve a página de apresentação
(`docs/index.html` e `docs/assets/`) na raiz do site, e o `latest.json` fica ao
lado dela. Não existe servidor de aplicação, banco nem chave privada na nuvem.

A fonte de publicação do Pages é **GitHub Actions**, então só essa esteira
escreve no site: uma alteração em `docs/` chega ao ar na próxima publicação do
canal, não a cada push. Antes dessa configuração, o Pages republicava a pasta
`docs/` do `master` sozinho em cada push e apagava o `latest.json` do ar até a
esteira do canal rodar de novo (medido em 12/11/2026).

O gateway `api.caracore.com.br` é o espelho dessa publicação e o endereço
principal do aplicativo: serve o **mesmo arquivo** em
`/releases/gaspar/latest.json`. Ele baixa o `latest.json` da release `gaspar-v*`
e entrega os bytes sem assinar de novo: a assinatura é conferida pelo aplicativo
com a chave pública embutida. O gateway não guarda a chave privada do Gaspar e
também é separado do produto CSO Transporte, que usa o mesmo host com regras
próprias. Ele guarda a resposta por até 5 minutos, por isso uma versão recém
publicada pode demorar alguns minutos para aparecer aos aplicativos.

A esteira [`canal-monitor.yml`](../.github/workflows/canal-monitor.yml) confere o
canal publicado a cada 6 horas, sem publicar nada: baixa os dois endereços,
valida a assinatura em cada um, exige bytes iguais, exige que a versão publicada
seja a da release mais nova (rascunhos e pré-releases não contam) e confere se os
pacotes do manifesto continuam no ar com o tamanho declarado. Qualquer desvio
falha a execução. O mesmo comando roda na mão:

```bash
python tools/gaspar_channel.py monitor
```

### Contrato do `latest.json`

O arquivo é um envelope com o manifesto em base64 e a assinatura Ed25519:

```json
{
  "payload": "<JSON compacto em base64>",
  "signature": "<assinatura Ed25519 em base64>",
  "key_id": "gaspar-2026-11",
  "appId": "gaspar",
  "version": "1.7.4",
  "downloadUrl": "https://github.com/.../GasparSetup-1.7.4.exe",
  "sha256": "...",
  "mandatory": false,
  "releaseNotes": "...",
  "assets": { "windows-setup": { "url": "...", "sha256": "...", "size": 0 } }
}
```

Os campos fora do `payload` são espelhos para leitura humana. O aplicativo
**ignora todos eles** e usa somente o que está dentro do payload assinado:

| Campo | Regra |
| --- | --- |
| `appId` | Precisa ser `gaspar`. |
| `version` | Versão publicada, comparada em partes numéricas. |
| `channel` | Precisa ser `stable`. |
| `mandatory` | Verdadeiro deixa a atualização obrigatória. |
| `min_supported` | Quem estiver abaixo também recebe a atualização como obrigatória. |
| `published_at` | Data de publicação da release. |
| `notes_url` | Página de novidades. |
| `releaseNotes` | Texto da release. |
| `assets` | Pacotes por plataforma, com `url`, `sha256` e `size`. |

O aplicativo calcula `obrigatória = mandatory OR versão_local < min_supported`.
Não existe variante separada do manifesto para atualização obrigatória.

Duas consequências desses números valem ser lidas antes de mexer no canal:

- **Não existe rollback automático.** `updates.ha_versao_nova(manifesto.versao,
  local)` só é verdadeira quando a versão publicada é **mais nova** que a
  instalada. A trava está em `tests/test_updates.py`, no caso
  `test_canal_nunca_rebaixa_a_maquina`: máquina na 2.0.0 olhando um manifesto mais
  antigo recebe "nenhuma novidade". Retirar uma versão do ar não devolve ninguém à
  anterior: quem já atualizou fica onde está. Correção de release se faz
  publicando uma versão nova por cima, nunca rebaixando o ponteiro. E a correção
  não chega na hora: o gateway segura a resposta por até 5 minutos, e o aplicativo
  não consulta de novo antes de 30 (`updates.INTERVALO_MINIMO`).
- **`min_supported` é alavanca, não rótulo.** Tudo abaixo dele passa a receber o
  aviso como obrigatório, inclusive a versão que acabou de sair. Por isso o piso
  sobe **depois** de a versão nova estar provada no canal, e nunca acima da versão
  que o próprio repositório está publicando: se isso acontecesse, o Gaspar se
  veria abaixo do próprio piso e se obrigaria a atualizar. Uma trava em
  `tests/test_channel.py` (`ConfigDoCanalTest`) recusa essa combinação.

Chaves de asset: `windows-setup` (obrigatório, nome `GasparSetup-*.exe`) e
`linux-deb` (opcional, nome `gaspar_*_amd64.deb`). A URL é montada como
`https://github.com/{repo}/releases/download/{tag}/{asset}`.

### Confiança, assinatura e limites

- A chave privada Ed25519 fica no HD removível do responsável e é lida apenas de
  `GASPAR_RELEASE_SIGNING_KEY` (PEM ou PKCS#8 em base64). Ela nunca é versionada,
  impressa ou enviada.
- A chave pública fica em `assets/gaspar-update-public.pem`, entra no repositório
  e no instalador. O aplicativo não liga o canal quando ela está ausente.
- A assinatura é conferida **antes** de interpretar o payload; qualquer campo
  fora do payload é ignorado.
- Só HTTPS; HTTP é aceito apenas em `127.0.0.1`/`localhost` para testes. O
  manifesto tem limite de 64 KB e o instalador, 256 MB.
- No Windows, o pacote precisa terminar em `.exe`; o SHA-256 assinado é
  conferido durante o download e o arquivo parcial é apagado em caso de erro.

### O portao de hosts, o redirecionamento e o piso no aplicativo Android — onda de 29/11/2026

Gravado em 2026-11-29. **Onde mora:** nada disto está no tronco `2480bbd` — o cliente de canal do celular vive na branch do PR #21 (`feat/canal-atualizacao-apk`, estação `D:\onedrive\dev\wt-mascote-canal-apk`), que segue **aberta e não mesclada**. O que esta onda fez foi alinhar as três regras que o dono apontou: de onde o celular aceita responder, o que acontece quando um desses lugares desvia para outro, e o que o `min_supported` publicado significa no aparelho.

**Antes, medido no blob commitado (`git show HEAD:`).** `TransporteDoCanal.Http` conferia só o esquema — `if (!url.startsWith("https")) throw new IOException("endereco fora do HTTPS")` (`HEAD:50`) — e deixava o `HttpURLConnection` seguir desvio sozinho: `conexao.setInstanceFollowRedirects(true)` (`HEAD:55`). Ou seja: **qualquer** servidor HTTPS respondia, e um deles podia dizer «pergunta a `https://exemplo.net`» e o aparelho ia, levando o `User-Agent` da casa no pedido; a resposta do desvio nunca era revalidada. No pacote, `DescarregaApk:91` chamava `ManifestoDoCanal.enderecoPermitido`, que era a mesma régua frouxa do computador. A assinatura Ed25519 e o SHA-256 já eram conferidos (e continuam), então o estrago estava limitado a *onde* se pede e *qual* corpo se recebe — mas corpo assinado por chave estranha era recusado, e um corpo assinado pela chave da casa servido por servidor alheio não é o canal.

**Agora: um portão só, por finalidade.** Classe nova, `android/src/main/java/br/com/caracore/pdv/sms/PortaoDeHost.java`. A lista do canal é **nominal**, não por sufixo: `CANAL = {"api.caracore.com.br", "gaspar.caracore.com.br"}` (`:23`) — os dois endereços que o computador já usa (`gaspar/updates.py:34-36`), e nada mais. `caracore.com.br` sozinho, `www.caracore.com.br`, `api.caracore.com.br.exemplo.net` e `exemplo.net/api.caracore.com.br` estão fora (provado em `PortaoDeHostTest`). HTTP continua valendo apenas para `127.0.0.1`/`localhost` (`:98`), que é como a bancada serve a resposta na própria máquina. O pacote tem portão próprio (`doPacote`, `:46`), porque a casa publica o APK no GitHub: a URL anunciada hoje mora em `github.com/chmulato/caracore-mascote` (`tools/gaspar_channel.py:258`) e responde **302 para `objects.githubusercontent.com`** — medida, não suposta. Restringir o download a `*.caracore.com.br` quebraria exatamente o fluxo publicado, então o portão do pacote aceita: host da casa (com subdomínios), `objects.githubusercontent.com`, e `github.com` **só quando o caminho começa com `chmulato/caracore-`** (`REPO_DA_CASA`, `:25`, `:129`) — repositório alheio na mesma plataforma não entra.

**Redirecionamento deixou de ser automática.** `TransporteDoCanal.Http.obter` (`:50`) agora desliga o desvio interno (`setInstanceFollowRedirects(false)`, `:83`) e salta ele mesmo, no máximo `SALTOS_MAXIMOS = 3` (`:35`), **revalidando cada destino** com o portão (`:51`). O destino é montado por `PortaoDeHost.resolve` (`:54`), que conhece as formas do cabeçalho `Location`: absoluto, relativo à pasta, `/caminho` da raiz, `//host/caminho` e `?consulta` (esta última ancorada no **caminho** da origem, não na pasta-mãe — era o defeito que a própria cartilha achou). Esquema que não é http(s) — `ftp:`, `mailto:`, `javascript:` — devolve `null` (`temEsquema`, `:66`/`:146`) em vez de virar caminho. Sem destino, sem origem ou com excesso de saltos, a recusa tem nome: «o canal desviou para fora dos hosts da casa», «o canal redireciona sem dizer para onde», «o canal redireciona demais». O mesmo laço vale para a descida do APK (`DescarregaApk:225`), com o portão do pacote, e a âncora do nome (`pdv-sms-enviar-<versionName>-release.apk`) continua recusando pacote plantado no servidor certo — a assinatura cobre o anúncio, não a identidade de um arquivo trocado.

**O piso publicado virou o que o computador já fazia.** `min_supported` é lido do payload assinado (`ManifestoDoCanal:84`, `:143`) e comparado com o **nome** da versão instalada (`BuildConfig.VERSION_NAME`, entregue em `ConfigActivity:424`), porque é nome o que a casa publica: o manifesto da 1.7.4 traz `min_supported` `1.7.0` (`src/test/resources/canal/latest-174.json:23`). Abaixo do piso, o cliente devolve o estado novo `ABAIXO_DO_PISO` (`ClienteDeCanal:54`, decidido em `:195`), a tela ganha frase própria (`config_canal_abaixo_do_piso`, `res/values/strings.xml:174`) e o botão **Depois** perde o efeito: `exigeAtualizacao()` (`:78`) faz `ConfigActivity` escondê-lo (`:537`, `:546-547`). **Nenhuma função se desliga**: envio, recebimento e a fila continuam como estavam — o piso é aviso mais forte, não trava, exatamente como o computador faz (`gaspar/updates.py:248-252` liga `obrigatoria` quando a versão local cai abaixo do piso). A ordem importa e está travada por teste: `SEM_NOVIDADE` e `SEM_PACOTE` vêm **antes** do piso, para um celular já atualizado nunca ser tomado como refém de um campo do manifesto; e o piso vem antes do «Depois».

**`key_id` é etiqueta, não decisão.** O campo fica **fora** do payload assinado (`ManifestoDoCanal:144` lê do envelope), então ele não pode participar da conferência: quem valida é o pin da chave pública compilada no app. Escrito assim na classe (`:15`) e travado em `aEtiquetaDaChaveNomeiaMasNaoDecide` — trocar `gaspar-2026-11` por `gaspar-de-2099` não muda o veredito, e um par estranho **vestindo** a etiqueta da casa continua recusado por assinatura. Consequência honesta, gravada: **rotacionar a chave do canal exige um APK novo** com a chave pública nova dentro, porque o `latest.json` não carrega chave nem existe lista de chaves aceitas; enquanto o pin é um, a etiqueta serve para o log e para a loja dizerem qual par assinou. Isso mantém compatibilidade com os manifestos publicados hoje (todos com `key_id` `gaspar-2026-11`) e não inventa confiança em campo não assinado.

**Divergências declaradas (não são defeitos escondidos).** **(a)** O celular ficou **mais duro que o computador**: `gaspar/updates.py::_permitido` (`:191-197`) aceita HTTPS em qualquer host, e o app agora não aceita. `updates.py` é superfície do Release Builder e está congelada para esta etapa — a paridade que um teste antigo assertava (`enderecoPermitidoSegueOMesmoPortaoDoComputador`) foi **substituída**, não silenciada, e o portão do celular passou a ter cartilha própria. **(b)** `NumeroDaVersao` trata segmento faltante como zero e recusa o que não é número; o comparador do Python (`:105-131`) tem regra própria para «sem segmento», então `1.7` × `1.7.0` batem no Java e não batem no Python — o caso está escrito em `NumeroDaVersaoTest.segmentoFaltanteValZero` para ninguém chamar isso de bug por acidente. **(c)** piso ausente, vazio ou não numérico = **sem piso** (`pisoAusenteOuSemNumeroDeixaOManifestoNormal`), porque recusar o manifesto inteiro por causa de um campo opcional silenciaria o aviso de atualização em quem já tem o pacote publicado. **(d)** nada aqui foi empacotado nem publicado: o APK desta árvore é de teste, e o canal vivo ainda não anuncia pacote de celular.

**Varredura de asserções, como manda a casa.** Mudou formato observável (a palavra da recusa), então `src/test` foi varrido pelo literal antigo: `ManifestoDoCanalTest` deixou de buscar `"HTTPS"` e procura `"hosts da casa"` (`:93`), `DescarregaApkTest.enderecoForaDoHttpSEErrecusado` virou `enderecoForaDosHostsDaCasaErecusado` com três variantes (http da casa, servidor alheio, `caracore.com.br.exemplo.net`) e a prova de que **nenhuma conexão é aberta** antes da recusa, e o teste do portão compartilhado com o computador saiu do meio do lote. Cartilhas novas: `PortaoDeHostTest` (9), `NumeroDaVersaoTest` (5), `TransporteDoCanalTest` (8, com uma loja falsa em `127.0.0.1` servindo os desvios na própria máquina, no mesmo espírito do `Bancada.Servidor` da ponte de e-mail).

**Portão JVM desta árvore (medido em 29/11/2026 às 15:26, relógio da estação).** `./gradlew --no-daemon --rerun-tasks testDebugUnitTest assembleDebug` na worktree do PR #21: **183 testes, 0 falhas, 0 erros, 0 pulos** em 19 classes, `BUILD SUCCESSFUL in 1m 22s`; APK de teste `pdv-sms-enviar-2.0.apk` com 2.544.196 bytes e SHA-256 começado em `2c7ac66d` — de teste, portanto sem entrada no canal. Os 14 arquivos do lote foram congelados por SHA-256 antes do disparo e reconfirmados depois (14/14 iguais). Duas asserções minhas caíram vermelhas na primeira passada e foram corrigidas **no teste, não no código**: um `Location: /outro.json` é desvio legítimo para a raiz do mesmo host (eu o listava como «sem destino»), e um manifesto **sem nenhum** `assets` é recusado antes de o piso ser lido (eu o usava como exemplo de «manifesto sem piso»). A primeira passada, com duas falhas, está no log `.prim` da estação e não vale como placar.

**Portão Python da árvore, depois do Android (medido em 29/11/2026 às 15:34, relógio da estação).** `python -m coverage run --source=gaspar -m unittest discover -s tests -p "test_*.py"` no tronco `2480bbd` com a base do Gaspar apontada para pasta temporária via `GASPAR_HOME`: **`Ran 834 tests in 188.908s`, `OK (skipped=1)`, `TOTAL 7743 1203 84%`** — os dois códigos de saída gravados no log (`EXITCODE_TESTS=0`, `COV_EXITCODE=0`) e o piso de cobertura de 70% respeitado. O pulo é o de sempre e é de plataforma: `PermissoesDaChaveTeste` tem casos travados por sistema operacional (na esteira Linux são dois). Os 26 arquivos do lote congelado (25 de código e este manual) foram reconfirmados por SHA-256 depois do run, 26/26 iguais. **O pino nomeado para esta etapa está intacto:** `gaspar/messaging/config.py` continua `5d03b2b0b5cc35cbbee211eb92cabe064c0605cce1744157c0ee17f55cbee905`, medido na árvore, e nenhuma linha desse arquivo foi escrita nesta onda — nem no Android nem no manual. A divergência **com o que o contrato do PDV tem gravado** (`cd9a74798c9e…`, seccionado acima nesta mesma data) continua aberta e é pedido à parte: o `procedencia.json`, a lista de arquivos sujos e a linha do `SHA256SUMS` moram no repositório do PDV. Nada foi escrito fora das duas árvores do Gaspar nesta etapa. Os vizinhos medidos hoje têm sujeira de outras frentes: `caracore-pdv` limpo na ponta (0 linhas sujas), `caracore-eco` com 29, `caracore-cso-quarkus` com 4 e `caracore-wiki` com 3 — e parte do `mtime` do Eco é de hoje porque outra mão trabalha ali em paralelo, o que não é prova de que eu tenha encostado lá. Nada aqui tem commit, push, etiqueta ou merge. O Gradle foi rodado antes e já tinha terminado quando o Python começou: as duas réguas nunca dividiram a mesma CPU. Como este manual está na lista congelada, a edição que grava este parágrafo move um hash: o do próprio `.md`. Os 25 arquivos de código saem `IDENTICO` na reconfirmação — o placar de 834 é o do código, e nenhuma linha de Python foi escrita por esta edição.

### Laudo do Piller — saude do pacote 2.0, placar das duas corridas e lacres — onda de 29/11/2026

Gravado em 2026-11-29 à noite. **Onde mora:** na árvore unificada `D:\onedrive\dev\wt-mascote-unificada-29-11` (detached em `2480bbd`, 62 itens no `git status --short`: 38 modificados e 24 novos), com leitura de referência no tronco `D:\onedrive\dev\caracore-mascote` e no contrato do PDV (`D:\onedrive\dev\caracore-pdv-gaspar-42`, branch `feature/4.1.0-gaspar-v2`). **Veredito: APROVADO COM RESSALVAS** para o passo seguinte — o pacote está íntegro, reproduzível e sem bug encontrado na bancada, mas tem dois bloqueios antes de qualquer instalação (#161, #243), uma decisão que é do dono (o rename de rótulos não commitado × o PR #21) e um grupo de achados de acabamento. Nada aqui é homologação pela leitura do código: cada número vem de corrida medida nesta estação.

**Placar JVM (medido 29/11/2026 às 18:37, relógio da estação).** `./gradlew --no-daemon --rerun-tasks testDebugUnitTest assembleDebug`, lido direto nos XML de `android/build/test-results/testDebugUnitTest` (mtime 18:37:55): **20 suítes, 196 testes, 0 falhas, 0 erros, 0 pulos**, `BUILD SUCCESSFUL in 46s`. A primeira tentativa **não chegou a rodar**: o Gradle pediu 400.556.032 bytes de memória commitada e o Windows recusou — `os::commit_memory(...) failed; error='O arquivo de paginação é muito pequeno' (DOS error/errno=1455)` (`piller-jvm-apk-29-11.log:24`). Isso é a máquina, não o código. A corrida boa teve teto explícito (`-Xmx512m -XX:MaxMetaspaceSize=160m -XX:ReservedCodeCacheSize=64m`), e os resultados antigos de `build/test-results` e `build/outputs/apk` foram **apagados antes do disparo** para nenhum verde ser herdado de 28/11.

**Placar Python — as duas corridas, as duas gravadas.** **(1) Vermelha:** `Ran 850 tests in 206.256s`, **`FAILED (errors=1, skipped=1)`**, `EXITCODE_TESTS=1`, `TOTAL 7743 1205 84%` (`piller-python-29-11.log:21-24,75`). O erro tem nome e linha: `test_messaging_email.ConfiguracaoTeste.test_desligada_e_a_escolha_por_padrao` cai em `gaspar/messaging/vault.py:128` com `StorageError: o Windows recusou fechar as permissoes do arquivo da chave da fila; a chave nao foi criada`. **(2) Verde, reexecução inteira do portão:** `Ran 850 tests in 204.981s`, **`OK (skipped=1)`**, `EXITCODE_TESTS=0`, `TOTAL 7743 1203 84%` (`piller-python-29-11b.log:4-7,58`). Nenhuma regra foi rebaixada para o placar fechar: o `fail_closed=True` do Vault é decisão de projeto, e o que falhou foi a chamada externa (`icacls`/`whoami`) estourando o teto de `_ACL_TIMEOUT_SECONDS = 15` sob pressão de memória — provado ao rodar a mesma classe isolada, que passa 3/3, e `owner_sid()`/`restrict_to_owner()` funcionando do Python. O pulo é o de sempre e é de plataforma. O `1203` × `1205` não é o código: é o sorteio sem semente (`gaspar/presence.py:186`) somado ao ramo que a corrida vermelha não cobriu. **A contagem confere com o portão anterior desta casa:** 834 (onda de 29/11 da manhã) + 16 casos da unificação = **850**.

**O artefato, provado no APK e não no fonte.** `android/build/outputs/apk/debug/pdv-sms-enviar-2.0.apk`, 2.550.544 bytes, mtime 18:37, SHA-256 `5aeb0e40c3738ffe1cb3e89ba9ac93e65749e5723a3ccfcb75f098caa13d469d`, **byte-idêntico** (`cmp`) à cópia guardada na quarentena (`cc-bancada/pdv-sms-enviar-2.0-unificado-29-11-final.apk`); zip íntegro, 469 membros, 3 dex somando 3.153.500 bytes. `aapt2 dump badging`: `name='br.com.caracore.pdv.sms' versionCode='9' versionName='2.0'`, `targetSdkVersion:'35'`, e as 10 permissões uma a uma — SEND_SMS, INTERNET, CAMERA, FOREGROUND_SERVICE, FOREGROUND_SERVICE_REMOTE_MESSAGING, POST_NOTIFICATIONS, RECEIVE_BOOT_COMPLETED, USE_BIOMETRIC, USE_FINGERPRINT, REQUEST_INSTALL_PACKAGES — com **`READ_SMS` ausente** (confirmado também no `AndroidManifest.xml`, que só tem as 10 linhas acima). No dex, as 12 classes do lote declaradas (`CarimboDeFormato`, `Ed25519Puro`, `ManifestoDoCanal`, `ClienteDeCanal`, `PortaoDeHost`, `NumeroDaVersao`, `TransporteDoCanal`, `DescarregaApk`, `MemoriaDoCanal`, `PreferenciasDoCanal`, `InstaladorDoApk`, `E2ECrypto`), o pin completo `0b62a165ea7c4a05…` empacotado 1× (`ManifestoDoCanal:37`), `assinaturaValida` 1×, `min_supported` 1×, `key_id` 1×, o carimbo `gk1` 1×, `canal.fileprovider` 1× e o MIME `application/vnd.android.package-archive` 1×. **Dois erros de instrumento meus, declarados:** probei uma classe `VerificadorEd25519` que **não existe** (a conferência é `Ed25519Puro.assinaturaValida`, `Ed25519Puro.java:53`, chamada em `ManifestoDoCanal.java:127` — o nome veio da tarefa #195, não do código); e contei 0 das strings `canal/` e `gaspar-2026-11` no dex, o que é esperado, porque a primeira mora em `res/xml/file_paths.xml:8` e a segunda é campo do servidor, não do app.

**Assinatura: o pacote desta máquina é de teste, e isso trava o aparelho.** `apksigner verify --print-certs`: DN `C=US, O=Android, CN=Android Debug`, certificado SHA-256 `27ffb6664017d07399ad6d3ae4f5d61ba1c69b26ac84c3dd43f2769150c97c90` — **diferente** do certificado publicado `c2f09b23…79ccb` (P-3). Consequência direta na #171: este APK não substitui a 1.7 instalada (o Android recusa por assinatura diferente) e instalar desinstalando antes perde o Keystore, o que derruba os blobs da 1.7 — exatamente o caso `CHAVE_TROCADA` que a unificação hoje nomeia na tela em vez de resolver calado. A chave de release é a #161 e a publicação é superfície do Release Builder: nada disso foi tocado, e `E:\CC_KEYS` não foi aberto. **(Re-derivado em 30/11/2026 — a frase «o pacote é de teste» não vale para todos os pacotes 2.0.)** O `pdv-sms-enviar-2.0-release.apk` do rascunho `App Android 2.0` (2.181.169 B, SHA-256 `f538042e…`, baixado com `gh release download`) **verifica**: `apksigner verify` com exit **0**, esquema **v2** (v1, v3 e v4 ausentes), DN `CN=Christian Vladimir Uhdre Mulato, OU=Cara Core Informatica, O=Cara Core Informatica, L=Campo Largo, ST=PR, C=BR` e certificado `c2f09b230c26d54411f3e4d9394737dbf6eebb073336ee7db5b27e4ae7f79ccb` — **igual** ao publicado no P-3, e os bytes baixados batem com o `SHA256SUMS.txt` do próprio rascunho. Ou seja: **a esteira já assina; a bancada local, não.** O que continua aberto na #161 é a custódia da chave e da senha, não a existência de um pacote assinado.

**Regras críticas conferidas, com arquivo:linha da árvore unificada.** **(a) Piso:** `ABAIXO_DO_PISO` (`ClienteDeCanal.java:54`, decidido em `:196`) vem depois de `SEM_NOVIDADE`/`SEM_PACOTE` e antes do «Depois»; `exigeAtualizacao()` (`:78`) faz `ConfigActivity` esconder o botão (`:591`, no ramo `:563`/`:571`) e `deixarParaDepois()` (`:604`) só grava a versão pulada — nenhuma função se desliga. **(b) `key_id` é etiqueta:** lido do envelope (`ManifestoDoCanal.java:144`), fora do payload assinado, e quem decide é o pin compilado (`:37` → `:127`). **(c) Nenhum fallback inseguro:** `E2ECrypto.ensureKeyPair` (`:71-105`) no estado `FORMATO_MAIS_NOVO` grava o aviso e **recusa** (`:81-85`, «par de ponta a ponta gravado por um app mais novo») — não apaga nem regrava; só regenera localmente em `CHAVE_TROCADA`/`DANO`. O carimbo mora em chave ao lado (`CarimboDeFormato.java:68-87`: 0 legado, 1 `gk1`, −1 mais novo) e `tentar()` nunca abre formato mais novo. **(d) Portão em todo salto:** `TransporteDoCanal.java:50-51` revalida cada destino com `SALTOS_MAXIMOS = 3` e `setInstanceFollowRedirects(false)` (`:83`), e a descida do APK repete o portão do pacote (`DescarregaApk.java:91`, `:225-238`). **(e) Leitura de cifra nunca escreve:** `EmailKeystore.java:61-125` e `WifiCredentialStore.java:94-160` grava blob + carimbo + sonda juntos, e `senha(context, autorizado)` exige autorização explícita; a tela do lojista distingue os quatro estados (`ConfigActivity.java:340-357`, `estadoDoSigilo()` `:364` dá precedência ao aviso gravado). **(f) Memória do canal:** arquivo próprio `gaspar_canal` em `MODE_PRIVATE` (`PreferenciasDoCanal.java:16`, `:22`) e texto, nunca dado da loja.

**Riscos, por classe.** **Bloqueantes antes de instalar/publicar:** **#161** (custódia da chave e da senha da assinatura de release — medido em 30/11/2026: o pacote gerado nesta máquina é debug ou nem sequer verifica, enquanto o da esteira está assinado com `c2f09b23…f79ccb`) e **#243** (pino vencido no contrato do PDV, tabela abaixo). **Decisão do dono, não minha (re-derivada em 30/11/2026 — o «só no disco» deixou de ser verdade):** quando este laudo foi gravado, o rename de rótulos do canal e a trava que o protegiam existiam só na árvore suja — `tests/test_channel.py` não estava em `2480bbd` e o tronco ainda carregava `channel_url`/`mirror_url`. **Hoje não mais:** o PR #22 trouxe a trava para o tronco `4cb6fc2`, onde `ConfigDoCanalTest` está em `tests/test_channel.py:163` e `test_os_nomes_antigos_nao_voltem_pela_metade` em `:191`; as duas strings antigas sobreviveram **dentro da própria trava** (`:169` no texto, `:192` na tupla que as recusa), que é o lugar certo. O que permanece em aberto é a **colisão com o PR #21**, re-medida em 30/11/2026 com `git merge-tree` e `git diff --name-only` sobre o ancestral comum `2480bbd`: o #21 toca **26 arquivos** (`+3460 / −28`) e a bancada, **62** sobre o mesmo ancestral (**28** sobre o tronco de hoje, `+4052 / −14`); a interseção é de **24 arquivos**, dos quais **15** têm blob diferente; **2** são só do #21 (`android/BUILD.md`, `android/STATUS_ATUAL.md`) e **38** só da bancada. Contra `4cb6fc2`, o #21 sai `CONFLICT` em `manual-tecnico/tecnico.md`, `tests/test_channel.py` e `tools/gaspar_channel.py` (saída 1), enquanto a bancada mescla **limpa**. **(Re-medido em 30/11/2026, 19:14–19:19 local, sobre a ponta já enviada.)** A árvore `7dfc0097` citada aqui era a do par `4cb6fc2 × f3277ce`; refeito como `git merge-tree --write-tree --name-only 4cb6fc2 2f13922` — os três commits só-de-docs que subiram sobre `f3277ce` — o resultado continua saída **0** com **0** arquivos conflitantes e passa a ser a árvore **`b4cd4134d9a049b5abfa9860aa4f8fd8ec3e2f42`**. A simulação contra `c42272f` reexecutada no mesmo minuto segue saída **1**, `CONFLICT` nos mesmos três caminhos (`manual-tecnico/tecnico.md`, `tests/test_channel.py`, `tools/gaspar_channel.py`), e o `c42272f` continua **não incorporado** à bancada: nenhuma linha dele entrou em `f3277ce..HEAD`. **Máquina:** DOS 1455 e o `icacls` do Vault sob pressão são a mesma família da #169 (suíte Python em Windows) — nada de produto. **Acabamento, todos nomeados:** `EmailActivity.java:160` e `WifiActivity.java:149` mostram um booleano (`temSenhaDeApp`/`temSenha`) e **colapsam** `CHAVE_TROCADA`, `DANO` e `FORMATO_MAIS_NOVO` em «nenhuma senha» — a tela do lojista já distingue as quatro, essas duas ainda não; `android:usesCleartextTraffic="true"` (`AndroidManifest.xml:29`, com `allowBackup="false"` em `:28`); a âncora do nome do pacote é conferida na URL anunciada (`DescarregaApk.java:94`) e **não** é reaplicada no endereço final depois do desvio (`:225-238` revalida host, o nome não); `deveConsultar` (`ClienteDeCanal.java:112-113`) para de disparar se o relógio do celular voltar; e o identificador torto `telaParaLiberalInstalacao` (`InstaladorDoApk.java:59`, chamado em `ConfigActivity.java:680`).

**Pinos do contrato do PDV, medidos arquivo a arquivo.** `procedencia.json` do PDV (medido em 21/11, commit `2480bbd`, gravado na estação suja `caracore-pdv-gaspar-42`):

| arquivo | `sha256` gravado | `sha256_na_arvore` gravado | disco hoje | veredito |
|---|---|---|---|---|
| `gaspar/messaging/config.py` | `6df85253…` | `cd9a7479…` | `5d03b2b0…` | **vencido — é o pino da #243** |
| `gaspar/messaging/model.py` | `70d85aff…` | `6332ad15…` | `6332ad15…` | bate com o campo de árvore |
| `gaspar/messaging/credentials.py` | `61ee1f4f…` | `77e5c81d…` | `77e5c81d…` | bate |
| `gaspar/messaging/service.py` | `ad2937d2…` | `5c321bed…` | `5c321bed…` | bate |
| `gaspar/local_api.py` | `845c8e4d…` | — | `845c8e4d…` | bate |
| `gaspar/sms/signing.py` | `b1faa902…` | — | `4903efdf…` | **só EOL, não conteúdo** |

Duas afirmações minhas ditas na entrega falada estavam **erradas** e vão corrigidas aqui: **(i)** eu chamei `model.py` de vencido — ele bate com o `sha256_na_arvore` gravado (`6332ad15…`); **(ii)** eu disse que minha medição «corrigia» o `cd9a7479` deste manual citando `6df85253` — são **dois campos diferentes** do mesmo registro (`sha256` = blob do tronco, `sha256_na_arvore` = o que estava no disco em 21/11), ambos válidos, e o manual estava certo. O `config.py` continua o único pino genuinamente vencido, e regravá-lo é tarefa do repositório do PDV (#243), não desta árvore. Sobre `signing.py`: a cópia unificada tem 2.520 bytes com 92 quebras CRLF e a do tronco 2.428 bytes com 0 CRLF; normalizado o EOL **as duas viram `b1faa902…`, 92 linhas** — conteúdo idêntico, arquivo nem está sujo no `git status` desta árvore. É o mesmo laço do «4/6 × 5/6» já registrado: o verificador do PDV compara bytes crus, então EOL de checkout vira FALHA se alguém rodar o instrumento fora do tronco.

**Só provável no aparelho (#171), sem dublê aceitável.** O QR por origem, a porta TCP 49998 real, o envio de SMS, o estado `entregue`, a caixa Gmail de verdade (senha de app digitada no painel, nunca em arquivo, log ou chat) e o caso `CHAVE_TROCADA` com Keystore físico. A bancada de 28/11 já mediu `adb devices` vazio, e esta corrida não mudou isso: nada foi instalado em celular algum.

**Impacto nos lacres.** Este manual está na lista congelada do lote — linha 48 de `260-lote-congelado.sha256`, hash `b1bffff39831773d3b5460a05910a677d81320cf890e8bb7399dbab194ba82e3`, 1.695 linhas antes desta escrita. O que foi feito aqui é **inserção pura** de uma seção nova entre `:1344` e o título `### Fluxo no aplicativo`: o arquivo foi de 1.695 para 1.730 linhas (**+35 / −0**), o título seguinte deslocou exatamente 35 linhas (de `:1346` para `:1381`) e a âncora do fluxo, que estava em `:1348`, está em `:1383`. Nenhum byte de linha existente foi reescrito. (O `git diff --numstat` do arquivo inteiro contra `2480bbd` dá `424 / 15` — os 15 são as regravações das ondas anteriores de hoje nesta mesma árvore, não desta escrita.) Então move **um** hash — o do próprio `.md` — e na reconfirmação da lista o resultado é **61 OK / 1 FAILED nomeado** (`manual-tecnico/tecnico.md` = MOVEU). As outras três listas ficam intactas: `unificada-android-src-29-11b.sha256` 106/106, `limpeza-29-11-tronco.sha256` 26/26 e `limpeza-29-11-worktree.sha256` 14/14. Nenhuma âncora desloca: a varredura por `tecnico.md:<número>` em todas as árvores devolve **0 citações com número de linha**, e nada apontava para texto abaixo de `:1346`. Como os 25 arquivos de código do lote saem `IDENTICO`, **o placar de 850 continua sendo o do código**: nenhuma linha de Python ou Java foi escrita por esta edição. `gaspar/messaging/config.py` não foi tocado (`5d03b2b0…` reconferido na árvore). O lacre novo do lote, com o hash deste arquivo já escrito, foi gravado como `cc-bancada/260-lote-pos-laudo-29-11.sha256` (62 itens, reconfirmados 62/62) para a próxima onda começar com base íntegra. **(Re-derivado em 30/11/2026 — o lacre de 29/11 está vencido, e a causa é fim de linha, não conteúdo.)** Reconfirmado hoje sobre a árvore rebasada, o `260-lote-pos-laudo-29-11.sha256` (62 itens) dá **37 OK / 25 MOVEU**. Das 25 divergências, **23 são só EOL**: a estação tem `core.autocrlf=true` e o repositório **não tem `.gitattributes`**, então o rebase recriou os arquivos com CRLF no disco enquanto o blob do git continua LF — retirado o `\r` (`sed 's/\r$//'`), os 23 batem **byte a byte** com o blob. As **2 restantes** são `docs/index.html` e `docs/atualizacao.html`: a única linha própria da bancada nelas (o rodapé de propriedade intelectual) já estava no tronco, então não é perda de trabalho — é duplicata desfeita. Instrumento: a classificação por `sha256sum -c` só ficou correta depois de tratar o marcador binário `*` que o `sha256sum` do Windows escreve antes do caminho; antes disso as 25 saíam como «OUTRA CAUSA». Este parágrafo e as regravações de `:1051`, `:1128`, `:1137`, `:1191`, `:1356` e `:1360` **reescrevem** linhas existentes (não inserem): o arquivo continua em **1.730 linhas**, então nenhuma âncora `tecnico.md:<n>` desloca — o `+35 / −0` descrito acima vale para a escrita do laudo, não para esta revisão. O placar de 850 continua sendo o do código: nenhum `.py` nem `.java` foi tocado por esta passada. O selo de cada etapa é regravado **depois** do último toque neste arquivo e nomeia a divergência por arquivo e por final de linha — os três desta onda, sobre a mesma lista de 62 caminhos (`261-lista-62.txt`, porque o denominador é a lista, não um glob): `264-lote-pos-status-bancada-30-11.sha256` (**61 `IDENTICO` / 1 `MOVEU`** contra o lacre de 29/11 — este arquivo, `4c3a6690…` cru × `669f3d63…` normalizado), `265-lote-pos-commit-dca6574-30-11.sha256` (**62/62 OK** e **62/62 `IGUAL_AO_HEAD_NORMALIZADO`**, byte-idêntico ao `264`: commitar não reescreve disco) e `266-lote-pos-commit-2f13922-30-11.sha256` (**62/62 OK**, lacre `a661fc3103359e6ddf73491edd125c169c26996c582d5f4d9b71abc2da5c86f9`, **61 `IDENTICO` / 1 `MOVEU`** contra o `265`), com o lote em **55 CRLF / 7 LF** e `classe_eol_mudou = 0` nas três leituras e no re-`sha256sum -c` feito depois do `push`. O selo desta escrita ainda não existe: ele é regravado depois do último toque, em passo próprio.

**Repouso e limpeza.** Nenhum `commit`, `push`, `etiqueta`, `merge` ou `deploy`: o `git status --short` da árvore unificada continua com os mesmos 62 itens, e o tronco `2480bbd` continua sem nada commitado por esta etapa. A base real `%APPDATA%\CaraCore\Gaspar` foi provada intocado (as duas corridas usaram `GASPAR_HOME` temporário) e `E:\CC_KEYS` não foi aberto. Depois do portão, a sujeira de execução saiu do tronco: `__pycache__`, `.pytest_cache` e `.coverage` foram removidos (8 → 0). Os `hs_err_pid*.log` que as JVMs derrubaram no tronco foram quarantados para `cc-bancada/quarentena-pillar/` e nenhum ficou na árvore. O Gradle terminou **antes** de o Python começar: as duas réguas nunca dividiram a mesma CPU. **(Re-derivado em 30/11/2026 — o parágrafo acima descreve o repouso de 29/11; três fatos dele venceram.)** Continua verdadeiro que não houve `push`, nem PR aberto por esta etapa, nem toque em etiqueta, `release/android-2.0`, rascunho `App Android 2.0`, `channel.yml` ou nas URLs do Release Builder. O que mudou: **(i)** o tronco não é mais `2480bbd` — é `4cb6fc2` (squash do PR #22, «consolida o 2.0 na oficina e alinha a copy da loja»), e as esteiras da master rodaram nele em 30/11 às 14:02Z; **(ii)** houve **`commit` local, sem `push`** — a árvore unificada foi rebasada e versionada como a branch `bancada/unificada-29-11` em `f3277ce`, **1 commit** sobre `4cb6fc2`, delta **28 arquivos / +4052 / −14**, com a ponta anterior preservada no ramo de recuperação `bancada/pre-rebase-unificada-30-11` (`b65d7e5`) e os três snapshots de 30/11 lacrados; **(iii)** os 62 itens sujos deixaram de existir — o `git status --short` medido naquela passada ainda tinha **1** item, este próprio manual. **Status da bancada depois do commit (medido em 30/11/2026, 18:01–18:06 local):** a revisão deste arquivo foi versionada em commit **local** `6ba206f` (pai `f3277ce`, **1** commit acima da bancada) e só com este caminho — `git diff --numstat f3277ce 6ba206f` dá `9 / 9` e `git diff --name-only` devolve apenas `manual-tecnico/tecnico.md` —, então o `git status --short` medido imediatamente depois do commit ficou **vazio (0 linhas)**. **Nada tinha saído da máquina naquela janela (18:01–18:06):** `bancada/unificada-29-11` estava **ausente** em `origin` (o `ls-remote --heads` trazia `master 4cb6fc2` e `release/android-2.0 c79fa39`, nenhuma bancada) e **nenhum PR** estava aberto — fato **vencido às 18:37:35** pelo envio registrado adiante nesta mesma linha —, o rascunho `App Android 2.0` segue `isDraft=true` com os mesmos quatro ativos, as 13 etiquetas locais batem com as remotas e o `master` local está `0/0` com `origin/master`. **Commit local dessa regravação (medido em 30/11/2026, 18:21 local):** ela foi versionada em **`dca6574`** (pai `6ba206f`, mensagem `docs(tecnico): registra selo pos-status e bloqueio de incorporacao do #21`, **1** arquivo, `+1 / −1`), e o `git status --short` logo depois ficou **vazio (0 linhas)**, com `f3277ce..HEAD` = **2** commits e `4cb6fc2..HEAD` = **3**. O selo pós-commit `cc-bancada/265-lote-pos-commit-dca6574-30-11.sha256` (62 itens, **62/62 OK** no `sha256sum -c`, lacrado às 18:22:19 > último toque 18:07:12) saiu **byte-idêntico** ao `264-lote-pos-status-bancada-30-11.sha256` — commitar não reescreve o disco, então os 62 conteúdos não se moveram — e o que mudou foi a relação disco × `HEAD`: **62/62 `IGUAL_AO_HEAD_NORMALIZADO`**, quando antes do commit eram 61 + 1 divergente (este arquivo, `4c3a6690…` cru × `669f3d63…` normalizado). Fim de linha do lote sem alteração: **55 CRLF / 7 LF**, `classe_eol_mudou = 0` contra a leitura anterior, sob `core.autocrlf=true` e sem `.gitattributes`. **Regra que vale daqui para frente:** toda regravação deste parágrafo vence a frase que ela mesma escreve, então o registro é sempre por **SHA datado**, nunca no presente — e o `git rev-list --count A B` desta casa exige o `..`, sem ele devolve o histórico inteiro (82) em vez da distância. `E:\CC_KEYS` continuou fechado e a base real `%APPDATA%\CaraCore\Gaspar` intocada (gate de 30/11 com `GASPAR_HOME=/tmp/cc-bancada/f3277ce-home`; último write da base real mede 13/11). **(Re-derivado em 30/11/2026, 18:37–19:20 local — a bancada deixou de ser só local.)** O `git push -u origin bancada/unificada-29-11` gravou `refs/remotes/origin/bancada/unificada-29-11` às **18:37:35** com a ponta **`2f13922`**, e `git ls-remote --heads origin bancada/unificada-29-11` devolve `2f13922b32b92468895a2c40f418e5b8df007f9a` — igual ao `HEAD`. Medido às 19:20, antes desta escrita: `2f13922..HEAD` = **0**, `f3277ce..HEAD` = **3**, `4cb6fc2..HEAD` = **4**; o commit desta regravação soma **+1** nas três (fica **1 / 4 / 5**) e isso é aritmética de ancestralidade, conferida no passo seguinte. **O `master` não foi tocado:** local e remoto seguem `4cb6fc21f95e40ac71301ed67646f307d0f5d8b7` com `master...origin/master` = **0/0**, `origin/release/android-2.0` = `c79fa39`, e nenhuma etiqueta saiu da máquina (**13** locais == **13** remotas, 0 ponteiros divergentes). **O PR #23 foi aberto às 18:55:44** ([pull/23](https://github.com/chmulato/caracore-mascote/pull/23)): `bancada/unificada-29-11` → `master`, `headRefOid` `2f13922`, **28** arquivos `+4057 / −19`, `state=OPEN`, `mergeable=MERGEABLE`, `mergeStateStatus=CLEAN`, com os quatro commits `f3277ce` + `6ba206f` + `dca6574` + `2f13922`. O **`Portao` passou no SHA do PR** (run 46521826230): **`Ran 850 tests in 48,142s`**, **`OK (skipped=2)`**, **`TOTAL 7743 1218 84%`** com `coverage report --fail-under=70`; `Testes (Linux)` (46521825989) e `Analisar, testar e empacotar` (46521825973) verdes; `Pacote Linux`, `Pacote Windows` e os dois `Rascunho de release` em **`skipping`**, que pela regra da casa **não** é pacote gerado. O `miss` do Portão (**1218**) contra o do gate local (**1210**) é o sorteio sem semente de `gaspar/presence.py:186,193,194` em código idêntico — a faixa que eu citava como «±4» já foi vista em **8**. Antes de subir, os 28 arquivos passaram por varredura de segredo: os 5 achados do padrão são texto de doc e o comentário da chave **pública** `assets/gaspar-update-public.pem`; nenhum `.pem`/`.jks`/`.keystore`/`.p12`/`.env` entra no diff; a única base64 do lote (`AFUoI7vp…BQ==`, 64 B) é a **assinatura** do fixture `android/src/test/resources/canal/latest-174.json`; os 1.624 arquivos ignorados (`android/build/`, `.auditoria/`) ficaram fora. **O `c42272f` (PR #21) continua fora da bancada:** nada dele em `f3277ce..HEAD`, as irmãs `wt-mascote-canal-apk` (`c42272f`) e `wt-mascote-179` (`234c945`) intocadas, e o #21 segue OPEN — rebasar sobre `4cb6fc2` ou fechar é decisão do dono, assim como **mesclar o #23**: a `master` é protegida (`Portao` obrigatório, `enforce_admins`, `strict`) e nada foi aprovado ou mesclado por esta etapa. O que **não** mudou é o motivo de o passo seguinte continuar parado: **#171** (aparelho físico + senha de app digitada no painel, nunca em arquivo, log ou chat) e **#161** (custódia da chave e da senha) seguem abertos. **Regra de escrita desta seção, reafirmada:** o commit desta regravação é **local** e **não tem hash conhecido no instante em que esta frase é escrita** — ele entra no registro da passada seguinte, por SHA datado, para nenhum parágrafo acordar desmentido pelo próprio commit que o grava; o envio desse commit é **pedido próprio** (o `headRefOid` do #23 só se move quando ele sobe) e o `git rev-list --count` desta casa exige o `..`, sem o que devolve o histórico inteiro (**82**) em vez da distância. **(Registro do commit acima, gravado em 30/11/2026, 19:22–19:35 local.)** A regravação das três frases ficou em **`a79f58dd1c726818035899009945a7b32c81de88`** — pai `2f13922`, autor == compositor **19:22:12 -0300**, mensagem `docs(tecnico): regrava arvore do merge-tree e o status vencido pelo push e PR 23` com **0** bytes não-ASCII, **1** arquivo `manual-tecnico/tecnico.md` em **`+3 / −3`** — e as distâncias medidas nele são `2f13922..HEAD` = **1**, `f3277ce..HEAD` = **4**, `4cb6fc2..HEAD` = **5**. Por serem regravações **em linha**, o arquivo continua em **1.730 linhas / 1730 CRLF / 0 LF solto**, `utf-8` estrito, **0** bytes `EF BF BD` e **0** CJK, e nenhuma âncora desloca: `### Laudo do Piller` segue em `:1346` e `### Fluxo no aplicativo` em `:1381`. O `git diff --name-only 2f13922 a79f58d` devolve **só** este `.md`, então o Portão do #23 continua amarrado ao `2f13922` sobre código idêntico. **Selo desta ponta:** `cc-bancada/267-lote-pos-commit-a79f58d-30-11.sha256` — 62 itens, lacre **`59c8cc4185ddbd65942422f4b762d424ed569e67247c62b96496899f76a693da`**, `sha256sum -c` com saída **0** e **62/62 OK**, lacrado às **19:33:29** com **0** arquivos tocados depois do commit (último toque 19:21:22, anterior ao commit); contra o `266` são **61 `IDENTICO` / 1 `MOVEU`** (só este manual: `d8882b1d…` → `c72a4af5…` no disco, blob `7b6b4ebd…` → `4c15e6e4…`), o lote segue **55 CRLF / 7 LF** com `classe_eol_mudou = 0`, e a medição fecha o fim de linha por completo: **os 7 arquivos byte-idênticos ao blob do `HEAD` são exatamente os 7 LF**, com **0** divergência de conteúdo. **Nada saiu da máquina neste passo:** o `ls-remote` de 19:35 ainda dá `bancada/unificada-29-11 = 2f13922` e `master = 4cb6fc2`, e o **#23 segue `OPEN`, `mergedAt = null`, `headRefOid = 2f13922`** — o que tem consequência decidível: **mesclar o #23 agora leva o manual com as três frases velhas**, então ou o `a79f58d` sobe antes (o Portão reexecuta no SHA novo com código idêntico), ou a correção do texto vai de PR depois. **O commit desta regravação é o filho de `a79f58d`, local, e repete a regra da casa:** sem hash conhecido no instante em que esta frase é escrita, ele entra no registro da passada seguinte.

### Fluxo no aplicativo

1. `updates.Vigia` consulta o canal 25–60 s depois de abrir e a cada 6 h
   (variação de ±15 min). Se a última consulta tem menos de 30 min, espera.
2. A faixa **Atualização** aparece no painel e o item correspondente no menu da
   bandeja. A notificação da bandeja é emitida uma vez por versão.
3. **Depois** grava `deferred_version` e esconde a faixa; ela não volta sozinha,
   mas continua acessível pela bandeja.
4. **Pular** grava `skipped_version` e remove o item da bandeja.
5. **Atualizar agora** (Windows) baixa para `data_dir()/updates`, confere o
   SHA-256, grava `pending_version` e dispara um PowerShell oculto que espera o
   PID atual terminar, executa o instalador com
   `/SILENT /SUPPRESSMSGBOXES /NORESTART`, grava `update-result.txt` e reabre o
   app com `--minimized`. O instalador Inno é por usuário e não tem entrada de
   `[Run]` para o modo silencioso: quem reabre é o roteiro do updater, para não
   abrir duas instâncias do Gaspar.
6. Na abertura seguinte, o app lê `update-result.txt`, registra sucesso ou falha
   e limpa `pending_version`. No Linux, o botão abre a página de download.

O estado fica em `data_dir()/update.json`:

| Campo | Uso |
| --- | --- |
| `last_check` | Última consulta bem-sucedida (epoch). |
| `skipped_version` | Versão que o usuário não quer mais ver. |
| `deferred_version` | Versão que o usuário adiou. |
| `notified_version` | Versão já notificada na bandeja. |
| `pending_version` | Versão cuja instalação foi iniciada. |

### Ferramenta e esteira

| Comando | Efeito |
| --- | --- |
| `python tools/gaspar_channel.py init-key --key <caminho>` | Gera o par; recusa caminho dentro do repositório. |
| `python tools/gaspar_channel.py sign --tag gaspar-vX.Y.Z` | Gera `dist/channel/latest.json` local. |
| `python tools/gaspar_channel.py sign --tag ... --publish` | Envia o manifesto à release, dispara `channel.yml`, acompanha e confere a URL pública. |
| `python tools/gaspar_channel.py check --expect X.Y.Z` | Consulta o canal publicado e valida a assinatura. |
| `python tools/gaspar_channel.py prova --tag gaspar-vX.Y.Z` | Repete o aceite da release no canal oficial e no espelho, baixa o instalador e confere o SHA-256. |
| `python tools/gaspar_channel.py verify --file latest.json` | Valida um arquivo local (usado pela esteira). |
| `python tools/gaspar_channel.py monitor` | Confere o canal publicado (oficial e espelho) contra a release mais nova e os pacotes no ar; é o que a esteira agendada roda. |

A configuração do canal fica em `release/channel.json` (repositório, prefixo de
etiqueta, `key_id`, `min_supported`, `notes_url`, `url_de_publicacao` — a origem
onde a esteira escreve —, `url_de_gateway` — o espelho que o aplicativo tenta
primeiro — e padrões de asset). Os dois nomes dizem **papel no ciclo de
publicação**; a ordem de consulta do aplicativo mora em `gaspar.updates`, e é a
trava `ConfigDoCanalTest` quem garante que a ficha e o código seguem apontando
para os mesmos endereços. A ferramenta importa
`gaspar.updates`, então o manifesto é provado com a mesma verificação que o
aplicativo usa.

### Publicar uma versão

Uma vez só, com o HD removível conectado, gere o par de chaves:

```bash
python tools/gaspar_channel.py init-key --key C:/caminho/seguro/gaspar-signing.pem
```

A chave privada fica fora do repositório e não pode ser recuperada: sem ela não
é possível assinar versões novas. A chave pública vai para
`assets/gaspar-update-public.pem`, entra no instalador e é versionada. Enquanto
ela não existir, o aplicativo mantém o canal desligado.

Em cada versão:

1. Suba a versão em `gaspar/__init__.py` e gere os pacotes. A esteira recusa a
   etiqueta `gaspar-vX.Y.Z` que não bata com `gaspar.__version__`.
2. Crie o rascunho da release com o `GasparSetup-X.Y.Z.exe`, o `.deb` e o texto
   das novidades. Rascunho e pré-release são recusados pela ferramenta e pela
   esteira até serem publicados.
3. **Publique a release.**
4. Com o HD removível conectado, **assine e publique o manifesto** no
   PowerShell:

   ```powershell
   $env:GASPAR_RELEASE_SIGNING_KEY = Get-Content C:\caminho\seguro\gaspar-signing.pem -Raw
   python tools/gaspar_channel.py sign --tag gaspar-vX.Y.Z --publish
   Remove-Item Env:GASPAR_RELEASE_SIGNING_KEY
   ```

   O comando envia o `latest.json` à release, dispara a esteira do Pages,
   acompanha o resultado e confere o endereço público.
5. **Rode a prova dupla:**

   ```bash
   python tools/gaspar_channel.py prova --tag gaspar-vX.Y.Z --tentativas 36
   ```

   As tentativas esperam até 6 minutos pelo cache do Pages e do gateway (o
   gateway guarda a resposta por 5 min). A prova só fecha quando:

   - o canal oficial responde a versão pedida e a assinatura confere;
   - o espelho entrega **os mesmos bytes** do canal oficial;
   - o payload assinado confere com a release (versão, `mandatory`,
     `min_supported`, notas, URLs e SHA-256 dos dois pacotes);
   - cada versão anterior publicada recebe o aviso com a obrigatoriedade certa
     (abaixo de `min_supported` a atualização é obrigatória);
   - a versão atual não recebe aviso;
   - o instalador baixado do endereço do manifesto tem o SHA-256 assinado;
   - um manifesto com a versão trocada sem assinar de novo é recusado.
6. **Deixe a vigilância assumir:**

   ```bash
   python tools/gaspar_channel.py monitor
   ```

   Ele exige que o canal publicado seja o da release mais nova e que os pacotes
   continuem no ar com o tamanho declarado. Daí em diante a esteira
   `canal-monitor.yml` repete a checagem a cada 6 horas e falha alto se algo
   mudar.

Uma linha `mandatory: true` no texto da release marca a atualização como
obrigatória; versões abaixo de `min_supported` também. Depois de publicar,
ajuste `min_supported` em `release/channel.json`: o valor entra no próximo
manifesto assinado — não no que acabou de sair. A release publicada sozinha não
mexe no canal: `channel.yml` só roda por disparo manual e publica o manifesto
**já assinado**. Enquanto o passo 4 não roda, o ar continua mostrando a versão
anterior. O `latest.json` é asset da release (medido em 28/11/2026: na
`gaspar-v1.7.4` o manifesto entrou como asset 10 segundos depois de a release ser
publicada, às 18:04:45Z).

Quem está na 1.7.0 instala a primeira versão com atualizador **uma vez, à mão**.
A partir dela o aviso passa a funcionar sozinho. O passo a passo para quem usa o
Gaspar está em [atualizacao.html](../docs/atualizacao.html).

### Repositório misto

O repositório publica o Gaspar (tags `gaspar-v*`) e o aplicativo Android (tags
`android-v*`). O canal não usa `/releases/latest`: ele aponta para o
`latest.json` da release indicada, e a ferramenta e a esteira recusam etiqueta
fora de `gaspar-v*`, para que uma release Android não vire "a mais recente" do
canal.

O selo **Latest** da vitrine do GitHub é outro assunto: é um só por repositório.
A esteira do Android cria o rascunho com `--latest=false` para o celular não
herdar o destaque do Gaspar do computador. Mas `gh release edit`, que é como o
rascunho vira publicação, não tem a opção contrária — só `--latest`. Se uma
release Android sair com número maior que a do computador, confira o selo depois
de publicar e reponha:

```bash
gh release edit gaspar-vX.Y.Z --latest
```

O selo não interfere no canal de atualização nem na assinatura do manifesto; é
só o que o visitante vê primeiro na página de downloads.

## Testes

```bash
python -m unittest discover -s tests -p "test_*.py" -v
python tests/smoke_test.py
```

Os 59 testes unitários de `tests/test_sms.py` usam apenas biblioteca padrão (mais `cryptography`) e não abrem porta fixa nem acessam a internet. Eles cobrem:

- Configuração, geração e persistência dos segredos, token de setup de uso único e validade de 15 minutos.
- Derivação de chave quando o segredo tem menos de 32 bytes.
- Cifra e decifra no formato do app Android, incluindo detecção de adulteração.
- Envelope de ponta a ponta: ida e volta, AAD amarrado ao pedido, chave efêmera por mensagem, chave pública inválida e rótulos HMAC estáveis.
- Enquadramento TCP, montagem do comando e leitura do anúncio de descoberta.
- Normalização de número e de mensagem, com recusa de entradas inválidas.
- Persistência, deduplicação por `venda_id` e restauração da fila; pedido antigo é selado antes de sair.
- Envio com sucesso, repetição com celular offline, falha definitiva, limite por minuto e fila cheia.
- Assinatura HMAC: ausência, chave errada, relógio fora da janela e nonce repetido.
- Limites por destinatário, repetição de conteúdo, modelo de mensagem e envio manual do painel.
- API local: saúde, autenticação, aceite, consulta por id, pedido inexistente, `403` fora do computador, diagnóstico de uso único e rota da chave pública.
- Comprovante: aceite e falha pelo celular, transição `enviado` → `entregue`, comprovante adulterado, pedido desconhecido e recusa sem token da API.
- Privacidade: `sms_state.json` e `sms_audit.jsonl` não contêm número nem texto; a auditoria recusa campos de conteúdo; expurgo respeita a retenção; o expurgo manual apaga os dois.
- Android: o manifesto mantém `SendSmsActivity` fechada e a permissão interna como `signature`.

Os 41 testes de `tests/test_updates.py` também usam apenas biblioteca padrão
(mais `cryptography`) e não acessam a internet nem usam chave real. Eles cobrem:

- Envelope assinado aceito; adulteração, outro `appId` e outro canal recusados.
- Campos espelho fora do payload ignorados.
- Comparação de versões, prefixo `v`, pré-release e versão abaixo do mínimo.
- Escolha do instalador por plataforma e recusa de manifesto sem pacote.
- Download local com SHA-256 correto e incorreto (arquivo parcial apagado).
- Persistência de estado e leitura do marcador de instalação.
- Ferramenta: payload com os dois pacotes, divergência entre `digest` e
  `SHA256SUMS.txt`, rascunho, pré-release, etiqueta de outro produto e release
  sem instalador recusados; o manifesto gerado passa pela verificação do app.
- Roteiro PowerShell: espera o PID, argumentos silenciosos, marcador de
  resultado e escape de apóstrofo no caminho (sintaxe validada no PowerShell).
- Canal com gateway principal e domínio antigo como reserva: ordem, reserva só
  quando o gateway falha, assinatura exigida nos dois, falha dupla com os dois
  endereços na mensagem e troca registrada uma vez no log.
- Monitor: canal saudável passa; espelho com outra versão, espelho assinado por
  outra chave, `key_id` inesperado, canal atrás da release e pacote com tamanho
  divergente são recusados; a etiqueta esperada dispensa consultar a release.

Os 12 testes de `tests/test_channel.py` provam a rotina de release sem rede e
sem chave real: espelho com bytes diferentes recusado, manifesto de outra
release recusado, `key_id` trocado recusado, canal atrasado sinalizado para
nova tentativa, versão adulterada recusada, regra de obrigatoriedade por
`min_supported` e conversão das etiquetas (`gaspar-v1.7.1`, `v1.6.0`;
`android-v1.3` é ignorada).

Os 2 testes de `tests/test_isolamento.py` falham se um domínio de pagamento ou
de nota fiscal (`api.mercadopago.com`, `api.plugnotas.com.br` e o sandbox)
aparecer na lista do BlackBox ou no código do pacote.

As ondas de 12/11/2026 fecharam o miolo sem tela, que antes não tinha teste:

- `tests/test_core.py` (45 testes): configuração, caminhos, log de eventos,
  bloco de telemetria no `hosts`, início automático, atividade (Windows e
  Linux), elevação do BlackBox e ajudantes do overlay.
- `tests/test_engine.py` (20 testes): ciclo de presença com backend falso
  (mouse, `F15`, Teams, sino, telemetria), adiamento por tela cheia e usuário
  ativo, trajeto do cursor e início/parada do motor.
- `tests/test_updates_extra.py` (29 testes): manifesto assinado contra um
  servidor HTTP local, download conferido, estado, roteiro PowerShell,
  abertura da página de notas e o monitor de canal.
- `tests/test_phone.py` (15 testes): cliente TCP contra um celular falso,
  descoberta UDP, escolha de endereço da rede e QR Code.
- `tests/test_app.py` (89 testes): painel de verdade, construído escondido com
  preferências numa pasta temporária. Cobre montagem da janela, intervalo,
  todas as opções, sobreposição, simulação, tela **Celular / SMS** (ponte,
  QR, envio de teste, apagar histórico, token), aviso de atualização (opcional,
  obrigatória, pular, adiar, download e falhas), registros, bandeja, BlackBox
  e saída. Sem display, a classe inteira é pulada; no Linux a esteira roda com
  `xvfb`.

Os testes de ponta a ponta abrem soquetes reais em `127.0.0.1`:

- `tests/test_e2e_sms.py` (6 testes): pedido assinado do PDV → servidor local →
  ponte → celular falso → envelope decifrado com a chave privada de teste →
  comprovante → `entregue`; celular offline falha sem bloquear a venda; saúde e
  token. Os três negativos: mensagem fora do modelo é recusada com `400` sem
  entrar na fila; nonce reaproveitado é recusado com `401` (`pedido repetido`);
  pedido vindo pelo endereço da rede local, e não pelo `127.0.0.1`, é recusado
  com `403`. Confere ainda que estado e auditoria não guardam número nem texto.
- `tests/test_e2e_update.py` (7 testes): manifesto Ed25519 servido por HTTP →
  consulta → download com SHA-256 → entrega ao instalador com o roteiro
  PowerShell decodificado; pacote adulterado não fica no disco; reserva
  responde quando o principal cai; `min_supported` obriga a atualização.

Cobertura medida em 12/11/2026 com `coverage` (327 testes unitários) — **tabela histórica**: o total de hoje, medido em 29/11/2026 com 834 testes, é **84%** (`TOTAL 7743 1203`):

| Camada | Cobertura |
| --- | --- |
| Núcleo sem tela (`config`, `paths`, `eventlog`, `autostart`, `telemetry_hosts`) | 82–99% |
| Motor de presença (`presence`) | 89% |
| Canal de atualização (`updates`) | 94% |
| Ponte de SMS (`sms/`) | 78–100% |
| Painel (`app`) | 89% |
| Sobreposição e bandeja (`overlay`, `tray`) | 18–23% |
| **Total** | **77%** |

A sobreposição animada e a bandeja continuam cobertas só pelo teste de fumaça:
exigem janela visível e relógio real. A esteira roda
`coverage run --source=gaspar` — no Linux sob `xvfb` — e falha abaixo de 70%.

O teste de fumaça usa uma pasta temporária via `GASPAR_HOME`, não altera o `hosts` real e cobre:

- Persistência de configuração (incluindo modo discreto e pausa em tela cheia).
- Aplicação, idempotência e remoção do bloco de telemetria em um arquivo temporário.
- Leitura de ausência e detecção de tela cheia.
- Criação do painel e do overlay reais.
- No Windows: chave de cor `#ff00ff`, opacidade 82%, clareamento para 12% perto do cursor, `WS_EX_LAYERED`, `WS_EX_TRANSPARENT`, `WS_EX_NOACTIVATE`, click-through e z-order abaixo do painel.
- Trajeto apenas entre cantos vizinhos, sem cruzar o centro.
- Sumiço e retorno durante tela cheia simulada.
- Abertura da janela **Celular / SMS** com a ponte desligada (sem abrir porta nem acionar o firewall).
- Criação do `cycle_log.txt`.

Em Linux, a parte gráfica é pulada quando não há `DISPLAY` nem `WAYLAND_DISPLAY`.

## Solução de problemas

**`pip` não é reconhecido no Windows**

Use `python -m pip install -r requirements.txt` ou adicione a pasta `Scripts` do Python ao `PATH`.

**O mascote aparece com um quadrado de fundo no Linux**

A sessão não está em X11/XWayland, ou faltam `libX11`/`libXext`. Instale as bibliotecas e entre numa sessão X11. Em Wayland puro, o recorte do X11 não funciona.

**O mouse se mexe enquanto trabalho**

Confirme que **Agir somente quando eu estiver ausente** está marcado. Em sistemas sem detecção de ausência, o app avisa no log e segue apenas o intervalo; aumente o intervalo ou desmarque **Movimentar o mouse**.

**O mascote cobre o painel**

Ele deve ficar atrás do painel enquanto a janela de configuração está aberta. Se não ficar, feche e reabra o painel; o z-order é reaplicado a cada 500 ms.

**O BlackBox não abre pelo ícone da bandeja**

Gere o build completo (Gaspar e BlackBox). No Windows, o instalador inclui os dois; no Linux, o `.deb` e o AppImage incluem os dois. O atalho **Gaspar BlackBox** do menu iniciar continua disponível.

**Antivírus ou SmartScreen bloqueia o `.exe`**

O executável não é assinado. Adicione uma exceção somente se você confia na origem e compilou a partir deste repositório.

**Nada é registrado no log**

Verifique a pasta de dados do usuário e a permissão de escrita. Em testes, defina `GASPAR_HOME` para uma pasta temporária.

**O Windows pede permissão de firewall ao ligar a ponte de SMS**

É esperado: a API precisa aceitar conexões na rede local para o PDV e o celular. Autorize somente em redes privadas. Se a porta 8766 estiver ocupada, o Gaspar avisa no registro da ponte; troque a porta na janela **Celular / SMS**.

**O celular não aparece em Procurar celular**

Confirme que o celular e o computador estão na mesma rede Wi-Fi, que o aplicativo Android está aberto e que a rede não isola os dispositivos (redes de visitante costumam bloquear). O pareamento por QR funciona mesmo sem a descoberta. Mais casos em [wiki.caracore.com.br/gaspar/sms.html](https://wiki.caracore.com.br/gaspar/sms.html).

## Migração da versão anterior

| Arquivo antigo | Novo local |
| --- | --- |
| `mascote.py` | `gaspar/app.py` + `run.py` |
| `mascote_blackbox.py` | `gaspar/blackbox.py` + `run_blackbox.py` |
| `block-telemetry-hosts.py` | `gaspar/telemetry_hosts.py` |
| `mascote_exe.py` | `packaging/windows/build_windows.py` |
| `mascote.spec` | `packaging/windows/gaspar.spec` |
| `mascote_blackbox.spec` | `packaging/windows/gaspar_blackbox.spec` |
| `mascote.gif` / `mascote.ico` / `boneco.ico` | `assets/gaspar_flutuando.gif` / `assets/gaspar.ico` / `assets/gaspar.png` |
| `README.txt` | `README.md` |
| `PIP_CONFIGURACAO.txt` | seção de solução de problemas do guia técnico |
| `BLACKBOX_AMBIENTE_DESENVOLVIMENTO.txt` | [wiki.caracore.com.br/gaspar/blackbox.html](https://wiki.caracore.com.br/gaspar/blackbox.html) |

## Regenerar os ativos

Os ativos oficiais podem ser regenerados a partir da arte original em fundo magenta:

```bash
python tools/make_assets.py caminho/para/gaspar_original.png
```

O script remove o magenta, recorta o mascote, suaviza a borda, desconta a franja magenta e grava PNG, ICO e GIF em `assets/`.

## Estado de validação desta versão

- Testes automáticos: **834 testes**, aprovados na árvore local do tronco `2480bbd` em 29/11/2026 (`OK`, 1 pulo de plataforma, 188,9 s) com cobertura de **84%** (`TOTAL 7743 1203`) e piso de 70%. A contagem cresceu desde a 1.7.4: a lista de 12/11/2026 abaixo é o histórico do dia em que foi medida, não o placar de hoje. A esteira `gaspar.yml` executa a suíte no Windows e, no Linux, sob `xvfb`, com o mesmo piso de cobertura; a esteira da etiqueta 1.7.4 passou nos dois sistemas.
- Testes automáticos em 12/11/2026 (histórico): **332 testes** — 327 unitários (89 do painel, 59 da ponte de SMS, 43 do canal, 29 de lacunas do canal, 45 do núcleo, 20 do motor, 15 de rede e QR, 12 da rotina de release, 6 de ponta a ponta da ponte, 7 de ponta a ponta do canal e 2 de isolamento) e 5 do teste de fumaça —, aprovados na árvore local em 12/11/2026 com cobertura de **77%**.
- Canal de atualização: **no ar**. O `latest.json` (3.344 bytes) da 1.7.4 foi assinado com a chave `gaspar-2026-11` e publicado na [Release 1.7.4](https://github.com/chmulato/caracore-mascote/releases/tag/gaspar-v1.7.4). Medido em 13/11/2026: o gateway `api.caracore.com.br/releases/gaspar/latest.json` e o domínio `gaspar.caracore.com.br/latest.json` entregam os mesmos 3.344 bytes, e a assinatura confere com a chave pública em `assets/gaspar-update-public.pem` (`key_id` `gaspar-2026-11`, `min_supported` 1.7.0). A chave privada fica só no HD removível do responsável; a pública está versionada e dentro dos dois pacotes. Desde a 1.7.2 o canal consulta o gateway primeiro e deixa o domínio antigo como reserva. **Re-medido em 28/11/2026:** os dois endereços entregam os mesmos 3.344 bytes (sha256 começado em `51bfdf38`), `python tools/gaspar_channel.py monitor` passa e `prova --tag gaspar-v1.7.4 --tentativas 1` sai verde — inclusive o instalador baixado do manifesto.
- Vigilância do canal: a esteira `canal-monitor.yml` roda a cada 6 horas e falha quando o canal sai do ar, perde a assinatura, diverge do espelho, fica atrás da release mais nova ou aponta para pacote ausente ou com tamanho diferente. O comando equivalente é `python tools/gaspar_channel.py monitor`; medido no ar e na esteira em 12/11/2026.
- Atualização real de ponta a ponta (baixar, instalar em silêncio e reabrir): **não concluída**. O roteiro PowerShell foi validado por análise sintática e, em seguida, disparado pelo app no sandbox — sem sucesso, pelos dois defeitos descritos abaixo. O ciclo 1.7.0 → 1.7.1 foi medido em 12/11/2026 como reinstalação manual por cima: versão final 1.7.1, preferências e token preservados, canal consultado no primeiro minuto e desinstalação limpa. O ciclo automático 1.7.1 → 1.7.2 foi medido no mesmo sandbox em 12/11/2026 e **falhou** por dois defeitos do atualizador: a pasta de download não era criada e o processo que instala era encerrado junto com o aplicativo. Os dois foram corrigidos na 1.7.3 e cobertos por teste (o teste novo falha no código antigo com o mesmo `FileNotFoundError` que o app registrou), mas o ciclo automático ainda não foi reexecutado.
- Janela **Celular / SMS**: validada no teste de fumaça com a ponte desligada; o pareamento real depende de um celular Android.
- Botão **Tirar o Gaspar da tela**: validado no teste de fumaça; o mascote some, o botão vira **Trazer o Gaspar de volta** e a simulação e a ponte continuam ativas.
- Envio real de SMS: **não executado** nesta máquina, porque depende de um celular Android pareado e de um chip com crédito. O protocolo foi validado contra o código do app Android em teste automatizado (mesma derivação de chave e mesmo formato de cifra).
- Pacotes 1.7.4: gerados pela esteira nos dois sistemas, com `SHA256SUMS.txt` conferido e publicado na Release 1.7.4 — instalador 31 MB, `.deb` 41 MB e AppImage 30 MB.
- A instalação dos pacotes 1.7.4 em Debian 12 não foi medida nesta versão; a última instalação medida (Debian 12, `.exe` empacotado e AppImage) foi a da 1.6.0, com a mesma receita de build (Inno Setup 6 na máquina de build).
- Aplicativo Android 1.4 (código 5): APK e AAB **assinados** gerados pela esteira e publicados na [Release Android 1.4](https://github.com/chmulato/caracore-mascote/releases/tag/android-v1.4) em 12/11/2026 — APK de 704 KB, com `SHA256SUMS.txt`; o APK não foi instalado em celular nesta máquina. Envia a chave pública e só aceita SMS de licença vindo do número oficial salvo na tela, o que o Gaspar 1.7.1 ou mais novo exige; o 1.2 só atende quem continua no Gaspar 1.7.0. Continua publicado, e quem já o tem pode instalar o 1.6 por cima.
- Provedor de licença do 1.4 **publicado**: está exportado e sem permissão de leitura, medido no APK baixado da release — qualquer aplicativo que consulte a authority lê os dados. A etiqueta `android-v1.4` é publicada e não se move, então o defeito não foi corrigido no lugar: a correção saiu na 1.5, que fixa `readPermission` `SMS_INTERNAL` no `LicencaContentProvider`.
- Aplicativo Android 1.5 (código 6): APK e AAB **assinados** gerados pela esteira e publicados na [Release Android 1.5](https://github.com/chmulato/caracore-mascote/releases/tag/android-v1.5) em 12/11/2026 — APK de 720.857 bytes (704 KB), AAB de 682.068 bytes e `SHA256SUMS.txt`; os três foram baixados sem autenticação (`200`) e o hash confere. Mesmo certificado do 1.4, então instala por cima sem perder o pareamento. Fecha o provedor de licença: com `readPermission` `SMS_INTERNAL`, nem o `adb shell content query` lê os dados. Medido com `aapt2 dump xmltree` no APK **publicado**: provedor com `exported=true`, `readPermission=br.com.caracore.pdv.sms.permission.SMS_INTERNAL`, `versionCode` 6 e `versionName` 1.5. Gate da árvore verde (lint, 8 testes de `LicenseSmsTest`, `assembleDebug`). O APK não foi instalado em celular nesta máquina.
- Aplicativo Android 1.6 (código 7): APK e AAB **assinados** pela esteira e publicados na [Release Android 1.6](https://github.com/chmulato/caracore-mascote/releases/tag/android-v1.6) em 13/11/2026 — APK de 2.099.052 bytes e AAB de 1.915.879 bytes, com `SHA256SUMS.txt`; os três baixados sem autenticação (`200`) e o hash confere. `apksigner verify` na esteira: esquema v2, certificado `CN=Christian Vladimir Uhdre Mulato, OU=Cara Core Informatica` (SHA-256 `c2f09b23…9ccb`), o mesmo do 1.5 — o APK de release instalou por cima do 1.5 publicado no emulador sem desinstalar. `aapt2 dump badging` no APK publicado: `versionCode=7`, `versionName=1.6` e ícone mapeado em `res/` (o 1.5 vinha com `icon=''`); o painel do emulador mostra o cabeçalho do Gaspar. Traz o painel do Wi‑Fi da loja (senha cifrada pelo Android Keystore, revelação/cópia/QR após biometria ou PIN, some em 30 s) e a confirmação de desconto/cancelamento/sangria pelo botão **Pedido de teste** — o Gaspar/PDV ainda não envia `confirmar_operacao`. Gate: 21 testes unitários e lint verdes; exercitado em emulador Android 13 (API 33), não em celular físico (SMS com chip, biometria de digital, tela bloqueada e QR pela câmera pendentes).
- Aplicativo Android 1.7 (código 8): APK e AAB **assinados** pela esteira e publicados na [Release Android 1.7](https://github.com/chmulato/caracore-mascote/releases/tag/android-v1.7) em 15/11/2026 — APK de 2.094.869 bytes (SHA-256 `aa67eba6…602a`) e AAB de 1.909.267 bytes (SHA-256 `006a41ce…cc4`), com `SHA256SUMS.txt`; os três baixados sem autenticação (`200`) e o hash confere. Certificado igual ao do 1.6, e o APK assinado instalou por cima do 1.6 publicado no emulador (código 7 → 8, alvo 27 → 35). Retira a leitura de SMS (licença digitada no painel ou pelo QR), não pede isenção da economia de bateria, exige token do PDV no aviso de backup e abre a confirmação só depois do toque na notificação. Gate local: build, 27 testes unitários (10 de confirmação, 3 de QR de Wi‑Fi, 8 da licença e 6 do token de backup) e lint verdes. O 1.6 e o 1.5 continuam publicados nas respectivas releases. Não exercitado em celular físico: SMS com chip, biometria de digital, notificação com tela bloqueada e QR pela câmera.
- Nenhum APK, keystore ou senha é versionado.
