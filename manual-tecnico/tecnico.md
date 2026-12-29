# Guia técnico do Gaspar

Documentação para quem mantém, compila ou audita o Gaspar. O guia do usuário está no [README](../README.md).

- Branch oficial: **master**
- Versão: **1.7.4** (publicada)
- Licença: **GPL-3.0-or-later**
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

O código, os builds, as versões e a documentação exclusiva do aplicativo Android ficam no [repositório Gasparzinho](https://github.com/chmulato/caracore-gasparzinho). Este guia mantém a implementação Python do Gaspar e o contrato de comunicação entre os dois projetos.

Separação concluída em 02/12/2026: este guia descreve o lado Python do Gaspar e seu contrato de conversa; os detalhes de implementação e versões do app estão na documentação do Gasparzinho.

Registro da casa: o conteúdo que este guia comprimiu em resumos no corte de 03/12/2026 foi realocado, verbatim e com a origem de cada trecho, para [registro-da-casa.md](registro-da-casa.md). Nada foi apagado; o resumo acima é o que vale como guia, e o texto anterior continua consultável ali.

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
│   ├── gaspar.yml
│   └── portao.yml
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

Antes de gravar — aplicar ou remover — a janela exibe um diálogo de confirmação com o impacto da operação, o aviso de que o `hosts` será alterado com privilégios elevados e a lista completa de domínios do bloco. Recusar não altera nada e fica registrado como cancelamento. Cada ação (aplicar, remover, flush, cancelamento e falha) é gravada com data e hora em `blackbox_log.txt`, na pasta de dados do usuário (`paths.data_dir()`).

Aviso de limpeza: desligar ou desinstalar o Gaspar **não** remove o bloco demarcado do `hosts`. Quem decidiu pelo bloqueio deve reabrir o BlackBox e usar **Remover bloqueio** antes da desinstalação; caso contrário, as linhas `0.0.0.0` continuam ativas no sistema. As demais entradas do arquivo — inclusive as criadas por Docker e WSL — nunca são tocadas: a escrita só acontece dentro dos marcadores `# BLOCK TELEMETRIA - INICIO/FIM`.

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

O aplicativo parceiro fornece a chave pública do aparelho no campo phone_public_key; o Gaspar valida a identidade pareada antes de aceitar a troca. O armazenamento e a rotação de chaves do aplicativo estão documentados no [Gasparzinho](https://github.com/chmulato/caracore-gasparzinho).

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

### Convivência entre a ponte SMS legada e a mensageria

A ponte SMS legada e o canal `android_lan` usam o mesmo celular como servidor TCP na porta 49998; mantê-los ativos ao mesmo tempo causa colisão no aparelho. Quando a mensageria está habilitada e uma origem seleciona `android_lan`, o Gaspar desliga a ponte legada. Ao liberar o celular, a ponte só volta após reinício ou ação explícita do operador.

A decisão é centralizada em `gaspar/messaging/convivencia.py`, e `tests/test_messaging_convivencia.py` cobre a reserva por origem, os estados do motor e a convivência com o painel. A configuração do canal local não migra automaticamente o segredo de pareamento de `sms_config.json`; a mesma chave precisa ser fornecida ao cofre Python.

## Motor de mensageria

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

O motorista `usb_modem` (modem USB) continua fora do escopo implementado. A ponte de e-mail (`smtp_email`) e o canal local (`android_lan`) são meios Python do Gaspar; o aplicativo móvel, seus builds e suas versões ficam exclusivamente no [repositório Gasparzinho](https://github.com/chmulato/caracore-gasparzinho). A configuração do motor continua desligada por padrão (`enabled: false`); os meios disponíveis são configurados por origem e não abrem portas quando desativados.

**Corrigido em 21/11/2026 (Onda B6-A):** desta frase continua de pé só o `usb_modem` (ainda sem motorista). O que mudou: os dois meios escritos **já são escolhíveis no `messaging.json`** — `transports` por origem e `transport_settings` por motorista, montados pela fábrica nova — e o ligamento entre o arquivo e o aplicativo existe (`gaspar/app.py` lê a configuração, liga o motor quando o arquivo manda e deixa a ponte 1.7 de fora quando o celular fica com o 2.0). Faltava o lojista fazer isso sem editar arquivo: **cumprido no mesmo dia pela Onda B6-6** (aba Celular / SMS). A descrição do caminho por arquivo está em «Ligamento por arquivo (`messaging.json`) — Onda B6-A» e a da tela em «A tela do lojista — Onda B6-6».

### Ponte de e-mail (`smtp_email`)

Gravado em 2026-11-20 (Onda B3). `gaspar/messaging/transports/smtp_email.py` traz o `EmailBridgeDriver`: em vez de contratar um gateway de operadora, o computador da loja escreve o pedido na caixa postal do próprio balcão e o celular, lendo a mesma caixa, dispara pelo chip — inclusive no 4G, fora do Wi-Fi da loja. A caixa postal é a fila.

**Chaveamento automático (Wi-Fi primeiro):** quando uma origem escolhe o canal local, o Gaspar tenta o celular pela rede da loja. Só uma falha comprovadamente anterior ao envio pode encaminhar o mesmo pedido ao e-mail, e apenas se o canal estiver configurado e autorizado; uma resposta incerta nunca é reenviada por outro canal. A próxima tentativa recomeça pelo Wi-Fi. O consumidor móvel deduplica pelo identificador do pedido; detalhes da implementação ficam na documentação do Gasparzinho.

Do lado do computador:

- **Escrever** é SMTP (`ssl` na 465, `starttls` ou `plano`), com a Senha de App sempre selada pelo `Vault` do motor. Nada de senha mestra em texto claro: `EmailSettings` só conhece `password_sealed` e `bridge_key_sealed`, e o `to_dict()` grava os dois já selados — quem escrever o `messaging.json` (Onda B6) não tem como pôr a senha aberta sem trocar o tipo. **Fechado em 21/11/2026 (Onda B6-A):** até aqui o campo em claro era ignorado em silêncio por quem lia o bloco — o lojista escrevia `password`, nada reclamava e a ponte nascia sem senha. Agora a fábrica recusa por conteúdo: um bloco que traga `password`, `bridge_key` ou `bridge_keys` em claro não monta o motorista, e a mensagem nomina o campo e o conserto (`password_sealed`) sem nunca escrever o valor no log.
- **Ler** prefere IMAP com cursor de `UID` e cai para POP3 quando só existe POP3. Cada recado já lido leva um carimbo (o `Message-ID`, ou a impressão SHA-256 do corpo quando ele falta) e o que a ponte aprendeu é pouco e limitado: 400 carimbos lidos e 200 recibos. O arquivo é o caminho que `state_path` receber — com `state_path` vazio a ponte funciona, mas esquece o cursor entre uma execução e outra. Cabe à Onda B6 apontar esse caminho para a pasta de dados do usuário. **Feito em 21/11/2026 (Onda B6-A):** sem `state_path` no bloco, a fábrica escreve `<pasta de dados do Gaspar>/bridge-smtp.state` — a mesma pasta da fila e da chave, respeitando `GASPAR_HOME`. Medido: montar a ponte e consultar a saúde dela não criam o arquivo; a primeira escrita é a barra fechando e gravando o cursor.
- **O corpo** é um envelope AES-256-GCM em base64 de uma linha só, com a chave da ponte também selada no cofre. Assunto e `Message-ID` carregam só o identificador do pedido, e o `To` é a caixa do balcão: o número do cliente não aparece em claro em nenhum byte do e-mail, e há teste para isso.
- **A chave da ponte pode ser uma ou uma por origem.** `bridge_key_sealed` é a chave única; `bridge_keys_sealed` é o mapa `origem → selo` (`{"PDV": "…", "HUB": "…"}`), que é o espelho do `segredos_por_origem_sealed` do Wi-Fi e o que o Gasparzinho 2 já faz no `EmailBridge`. **Escolha registrada em 09/12/2026:** a chave da origem vence, e a única só entra como *fallback* quando aquela origem não tem selo próprio — exigir as duas desligaria a loja que ainda está migrando, e ignorar o mapa deixaria PDV e HUB cifrando pelo mesmo segredo. As duas podem coexistir no mesmo bloco. Com o mapa montado, um envelope cifrado pela chave de outra origem não abre aqui (AES-GCM autentica), e o assunto `GASPAR <ORIGEM> <referencia>` é lido **antes** de abrir o envelope: se o corpo se anuncia outra origem, o recado fica na caixa e entra em `envelopes_de_origem_trocada`. Quem não tem selo para a origem do assunto fica em `origens_sem_pareamento` (o corpo nem é tentado), e o painel mostra `origens_com_chave` para a loja ver quem falta parear. Um recado de origem ainda não pareada continua marcado como lido — o mesmo contrato de qualquer corpo que não abre — então, depois de parear, o que já passou pela caixa não volta; isso é limitação declarada, não bug.
- **Os quatro desfechos** valem aqui, com um refinamento: a falha é classificada pela etapa. Conexão recusada, login recusado ou recusa explícita do servidor são `recusado` (nada chegou ao servidor, refazer é seguro); cair no meio do envio é `incerto` (o pedido pode ter passado, e a barra nunca reenvia sozinha). Um comprovante que chega depois pela mesma caixa resolve o `incerto` sem reenviar.
- **`health()` não abre conexão nenhuma**, de propósito: ela responde pelo estado da configuração. É por aí que o painel e o `/v2/health`, quando a ponte estiver ligada, poderão dizer se ela está de pé sem gastar uma ida ao servidor de e-mail a cada consulta.

A prova de que a ponte desligada não fala com o mundo é `tests/test_messaging_email.py`: `ZeroConexaoTeste` monta o motorista **sem** dublês — então são os caminhos reais de saída do módulo que estão na mira — com oito pontos da biblioteca padrão gravando e recusando (`smtplib.SMTP`, `smtplib.SMTP_SSL`, `imaplib.IMAP4`, `imaplib.IMAP4_SSL`, `poplib.POP3`, `poplib.POP3_SSL`, `socket.create_connection`, `socket.getaddrinfo`), e exige lista vazia depois de `health`, `submit`, `poll_inbound`, `resolve_uncertain` e `shutdown`. Um teste irmão liga a ponte e confere que o mesmo gravador registra exatamente uma tentativa, nomina o servidor e o endereço (`smtplib.SMTP_SSL smtp.test.invalid` na saída, `imaplib.IMAP4_SSL imap.test.invalid` na leitura) — sem essa contra-prova, o verde de antes poderia ser decorativo.

Cobertura medida em 09/12/2026 no gate local (Python 3.13, `GASPAR_HOME` e `.coverage` em área de passagem): **108 testes** em `test_messaging_email.py`, **899** no total, `smtp_email.py` em **92%** (631 statements, 50 misses), `factory.py` em **95%** e o repositório em **85%** (`TOTAL 7947 1226`) contra o piso de 70% do Portão. A leitura anterior — 53 testes no arquivo, 498 no total, 91% e 82% — é o histórico do dia em que foi medida (20/11/2026).

**Estado atual:** a ponte de e-mail está ligada ao motor de mensageria e ao painel, mas permanece desligada por padrão. O canal só opera após configuração e autorização explícitas. A validação com uma caixa postal real ainda está pendente.


**Ela também entrou na lista de empacotamento (D6).** Como o PR #9 já está na `master`, o guardão `tests/test_packaging_manifest.py` compara a lista dos dois specs com o conteúdo de `gaspar/messaging/` a cada Portão — um módulo novo sem linha no spec deixa o Portão vermelho. Esta onda acrescenta `gaspar.messaging.transports.smtp_email` nos dois specs: a mensageria passa de 13 para 14 módulos listados, e a varredura do arquivo gerado (o passo `Conferir os módulos da mensageria no pacote (D6)` dos dois jobs de pacote) é quem prova a presença dentro do executável, não a lista.

### Canal local (`android_lan`)

`gaspar/messaging/transports/android_lan.py` implementa o transporte Python pela rede local da loja. O consumidor móvel atende na porta TCP 49998. O enquadramento usa um prefixo de tamanho de quatro bytes e um corpo protegido por AES-256-GCM com a chave de pareamento. O pedido contém a ação, o destino ou envelope, o identificador, o horário, o endereço de retorno e a sequência. O envelope ponta a ponta usa EC P-256 efêmero e HKDF-SHA256, com o identificador da mensagem como AAD.

A sequência e o identificador permitem ao consumidor reconhecer pedidos repetidos. O motorista classifica os resultados como aceito, recusado, incerto ou indisponível; um resultado incerto nunca é reenviado automaticamente, para evitar duplicar uma mensagem que talvez já tenha sido enviada. Os comprovantes retornam pela API local e atualizam a fila sem reenviar o pedido. A consulta de saúde lê apenas a configuração e não abre conexão nem faz descoberta.

`tests/test_messaging_lan.py` exercita o protocolo com um receptor TCP simulado em loopback, incluindo cifra, resposta, duplicidade e estados incertos. Isso não substitui teste em aparelho físico. A implementação e as instruções do consumidor móvel estão no [repositório Gasparzinho](https://github.com/chmulato/caracore-gasparzinho).

### Emoji, payload enxuto e o que pode ficar no registro — onda de 29/11/2026

Gravado em 2026-11-29. A pergunta da onda cabe numa frase do balcão: **o lojista pode escrever emoji na mensagem?** Pode, até 480, e nada do protocolo quebra — isso foi medido antes de mexer em qualquer arquivo (sonda em `.auditoria/emoji-480-29-11/sonda.py`). O que se mudou depois foi o que a medição achou de verdade: duas saídas por onde a frase de um servidor de e-mail podia levar um segredo para a tela, e o estouro cru de um emoji escrito pela metade.

**Limite de texto no contrato Python/Java.** O Gaspar conta code points de Python; os consumidores Java do PDV e do Gasparzinho contam unidades UTF-16. Por isso, uma mensagem com muitos emojis pode passar pela validação Python e ser recusada pelo consumidor antes do envio. O Python não a trunca silenciosamente, e a diferença permanece registrada como decisão de contrato.

**Re-derivado em 29/11/2026: a recusa do consumidor volta escrita.** O motorista transforma o campo `error` do ACK em resultado recusado e o registra na fila. Assim, texto acima do limite não é truncado silenciosamente pelo canal local; a tesoura de 480 existe apenas na leitura de e-mail.

**Mensagens para o limite de texto.** O Gaspar e seus consumidores podem apresentar frases diferentes ao usuário quando o limite é excedido. O limite funcional é o mesmo; detalhes de telas e mensagens do aplicativo móvel ficam na documentação do Gasparzinho.

**O emoji não vai cru para a internet.** No caminho de e-mail, o corpo é o envelope AES-256-GCM em base64 de uma linha só — ASCII puro por construção — e o assunto é `GASPAR <ORIGEM> <id do pedido>`. Medido **com o construtor do próprio produto** (`_corpo_do_pedido` → `selar_envelope` → `_mensagem().as_bytes()`) num pedido de 480 emojis: envelope de 2.792 bytes, recado inteiro de **3.087 bytes** na fita, `isascii()` verdadeiro, assunto `GASPAR PDV <id>` — e nem o número do cliente nem o texto aparecem em nenhum byte. No caminho do celular, o quadro é `_quadro()` do motorista: **2.065 bytes** com o texto inline (sem envelope) e **2.936 bytes** com o envelope ponta a ponta, contra um `MAX_FRAME` de 65.536 — folga de mais de 62 mil bytes. Os dois números oscilam alguns bytes a cada passada (carimbo de tempo, nonce da cifra); o que não oscila é a ordem de grandeza. **Correção declarada:** esta seção dizia 3.145 bytes no e-mail e 1.960 bytes no celular; os dois eram de uma sonda que montava o JSON e o MIME à mão, sem chamar `_mensagem`/`_quadro` — os valores acima são os que o produto produz. No `gaspar/sms/audit.py` nada muda: a trilha continua com a lista nominal de campos, o conteúdo proibido continua proibido e todo valor escrito é truncado a 64.

**O corte de leitura não parte emoji no meio.** Como a régua é por caractere, a tesoura só cai entre caracteres: 700 emojis viram exatamente os 480 primeiros, ainda encodáveis em UTF-8. O caso feio — a barra caindo dentro de uma família ligada por ZWJ — foi escrito como teste: sai texto válido de 480 caracteres com um glifo incompleto no fim, nunca estouro. É limitação declarada de exibição, não de protocolo.

**Achado e corrigido: emoji partido ao meio estourava cru.** Um sobrogate solto (o que um JSON escrito com `\ud83d` devolve) passava pela porta e estourava em `selar_envelope` com `UnicodeEncodeError`; o texto do estouro — `surrogates not allowed`, com o pedaço do emoji dentro — era o que ia para o motivo da fila e para o log. Agora o e-mail recusa com a **mesma frase** do canal do celular (`a mensagem tem caracteres que o celular nao aceita`, `transports/smtp_email.py:557`), o motivo sai em ASCII e nada meio-emoji sai pela caixa. Provado por teste e por mutação (trocar a frase ou deixar o estouro voltar acende dois casos). **O que não mudou de propósito:** a porta (`normalizar_texto`, `model.py:98`) continua aceitando o sobrogate solto — a régua dela é o tamanho, e o caractere impreenchível só é barrado na saída, com motivo limpo e sem rastro. Fechar a porta mexe nos pins `model.py`/`local_api.py` do contrato do PDV, então é **decisão do dono**: entrou na fila de polimento como **L1**.

**Achado e corrigido: o servidor podia ecoar a senha de app no motivo.** `smtplib` e `imaplib` colocam a resposta do servidor no texto da exceção, e alguns servidores devolvem no erro o que receberam na autenticação. Esse texto era escrito cru em `ultimo_erro` → `health()` → painel, e no motivo do `recusado`/`incerto` que vai para a fila e para o log. Entrou um dono único para isso: `_razao()` (`transports/smtp_email.py:522`), aplicado em `submit`, `testar_acesso`, `_sondar_leitura` e `poll_inbound`. Ela tira os dois valores selados, a senha como foi digitada **e** a senha em base64, troca por `***`, escapa o que não tem como virar UTF-8 e corta a 200. Prova: dublês que respondem com a sentinela da senha no login, na recusa, no meio da entrega e na leitura — a senha não aparece em `motivo`, `ultimo_erro`, `health().reason`, `describe()` nem na sonda de acesso (mutação que desliga a faxina acende três casos).

**Registros do lado Python.** A ponte 1.x usa identificadores opacos nos logs; o motor de mensageria limita os textos de erro devolvidos por cada transporte, e a ponte de e-mail remove credenciais antes de expor motivos. Os testes de mensageria verificam que o corpo e os segredos não aparecem nos registros. A política interna de logs do aplicativo móvel está no [repositório Gasparzinho](https://github.com/chmulato/caracore-gasparzinho).

**A prova que faltava: a fila de verdade, não o motorista sozinho.** Sondado em `.auditoria/emoji-480-29-11/` com `MessageStore` real, `Dispatcher` real e um servidor de mentirinha que devolve a senha no erro: a linha do pedido, o rastro (`events.motivo`), o `motivo` que a API devolve ao produto (`Message.to_public_dict`) e a frase da barra saem sem a senha crua, sem a senha em base64 e sem os dois valores selados; o arquivo `messaging.db` (e o `-wal`) não contém a senha, **nem o número do cliente, nem o texto do recado** — os dois continuam selados no cofre da fila, e o diagnóstico («credencial») continua legível no disco. O achado da sonda não foi um vazamento: foi que essa cadeia inteira **não tinha teste**. Entrou como grupo novo `FilaNaoGuardaSegredoTeste` (`tests/test_messaging_email.py:1232`), quatro casos: recusa que ecoa a senha, dúvida no meio da entrega, o arquivo da fila limpo, e o recado com emoji que volta inteiro do selo (480 emojis passam por `enqueue` → cofre → fila → motorista sem perder peça). Mutação que esvazia o `_razao()` (lista de segredos trocada por lista vazia) acende **3 dos 4** — o quarto é o do emoji, que não depende da faxina, e por isso continua verde. Arquivo restaurado byte por byte e conferido com `cmp`.

**Como a ponte trata o que já foi lido — e o que ela deliberadamente não faz.** A leitura é sempre `SELECT` + `UID SEARCH` + `UID FETCH (BODY.PEEK[])` + `LOGOUT` (`smtp_email.py:847`). `BODY.PEEK[]` é o verbo que **não** marca como lido no servidor, e não existe um único `STORE`, `COPY`, `MOVE`, `APPEND` ou `EXPUNGE` em `gaspar/` (varrido por grep: zero ocorrências). Consequência honesta, escrita sem maquiagem: **a caixa postal do balcão acumula** — os recados ficam lá com a marca de não-lidos, porque a prova do que o celular respondeu continua disponível e o programa do lojista não mexe nos dados dele. O que a ponte guarda para não reler é pouco e tem teto: o cursor de UID, 400 carimbos de `Message-ID` (`LIMITE_LIDOS`, `smtp_email.py:88`) e 200 recibos (`LIMITE_RECIBOS`, `:89`); o carimbo mais antigo sai da lista e, se um recado velhíssimo aparecer de novo, ele pode ser lido duas vezes — o teto é o preço de não crescer para sempre. O arquivo de estado guarda só o carimbo opaco: número do cliente, endereço do celular e endereço da loja não entram (teste que abre o JSON gravado e procura os três).
**Alavanca que não existe hoje, e por quê:** um botão opcional "mover para *Lido*/arquivo depois de conferir o carimbo" manteria a caixa limpa no provedor, mas escreve na caixa do operador e não tem como ser medido sem a caixa Gmail real da bancada #171. Virou a linha **L2** da fila de polimento, com nome de decisão do dono, não como item já feito.

**Prova desta onda.** `tests/test_messaging_email.py` foi de **63 casos no tronco para 91 na árvore**: 20 são desta onda — 16 no grupo `EmojiEProtecaoTeste` (`tests/test_messaging_email.py:1004`) e 4 no grupo novo `FilaNaoGuardaSegredoTeste` (`:1232`) —, e os 8 restantes vieram da onda da chave horas antes (5 em `ForaDeAlcanceTeste`, 2 realocados em `ZeroConexaoTeste`, 1 em `EnvioTeste`) — contagem medida por `grep -c "    def test_"` no blob do tronco contra a árvore, classe por classe. Os 20 novos cobrem: a barra por code point (480 passa, 481 recusa, família conta por peça), a fita ASCII sem número nem texto, os oito porteiros do payload, o corte que não quebra UTF-8, a recusa do meio emoji com a frase par do celular, os três ecos de senha, a caixa que nunca recebe verbo de mudança, e a fila real que grava motivo limpo e arquivo sem dado pessoal. Os dublês ganharam guarda: `ServidorIMAP` agora nomeia o verbo (`store`, `expunge`, `copy`, `move`, `delete`) em vez de estourar com `AttributeError`, grava o item pedido no FETCH e o `ServidorPOP3` recusa `dele`. Sonda de mutação em `.auditoria/emoji-480-29-11/mutantes.py`: **8/8 vermelhas** (faxina do motivo desligada, meio emoji estourando, corte passando da barra, assunto carregando o texto, porteiro de dado pessoal a mais, teto de lidos removido, `expunge()` na leitura, barra da porta em 481), cada uma restaurada por byte e conferida.

**Gate medido no recongelado (29/11 às 08:03Z).** Os 24 arquivos do lote foram congelados por SHA-256 e a régua rodou nessa árvore: `Ran 823 tests in 188,111 s`, `OK (skipped=1)`, `EXITCODE_TESTS=0`; o `coverage report --fail-under=70` fechou em `TOTAL 7732 1203 84%` com `EXITCODE_COVERAGE=0`. Zero `WinError 10053` no log da passada. O pacote `gaspar/messaging` está em **2.672 sentenças / 153 de fora = 94%**; `smtp_email.py` em 560/47 = 92% e `model.py` em 127/3 = 98%. A contagem bate com a previsão da onda: 819 + os 4 casos novos da fila = **823**. Duas ressalvas declaradas: **(a)** o placar de 819, medido às 07:46, foi vencido pela própria onda (a árvore mudou depois dele) e não vale como prova; **(b)** estes números são gravados dentro deste `tecnico.md`, que é um dos 24 congelados — a soma deste arquivo muda depois do gate, os outros 23 permanecem byte a byte iguais ao congelado, e nenhum teste lê este manual (`tests/test_isolamento.py` e `tests/test_padroes_desligados.py` só citam o caminho em mensagem de asserção), então o placar continua sendo o da árvore de código que foi testada.

**Contrato externo do PDV.** A validação do contrato do consumidor e seus resultados pertencem à documentação e aos testes do próprio PDV. Neste repositório, os testes Python cobrem os campos, limites e respostas que o Gaspar produz; nenhum código do PDV ou do aplicativo móvel é mantido aqui.
### Rodamapa de configuração: o que uma versão mais nova não apaga — onda de 29/11/2026

Gravado em 2026-11-29. A pergunta da onda: **se o balcão instalar a 2.0 e depois voltar para a versão anterior, o arquivo de ajuste sobrevive?** A medição respondeu que não — e respondeu antes de qualquer mudança. Os três carregadores de preferência faziam a mesma coisa: liam o JSON, copiavam para o objeto **só o que a lista de campos da própria versão conhece** e, ao regravar, escreviam essa lista (`gaspar/config.py:62`, `gaspar/sms/config.py:199-218`, `gaspar/messaging/config.py:239-242`). Uma chave escrita por uma versão mais nova — ou por alguém à mão — era lida, ignorada e **excluída do arquivo** na primeira gravação. Na ponte de SMS era pior que um esquecimento: `load_config()` termina em `config.save(target)` (`gaspar/sms/config.py:266-267`), então o simples abrir do programa reescrevia `sms_config.json` sem o que não constava da lista. Efeito prático no rollback: o primeiro campo novo que a 2.x acrescentar a um desses arquivos é apagado pela versão antiga na primeira inicialização dela, sem aviso e sem rastro — e o usuário não tem como saber que perdeu um ajuste.

**O que mudou.** Cada um dos três objetos ganhou um bolso chamado `desconhecidas` (`gaspar/config.py:41`, `gaspar/sms/config.py:74`, `gaspar/messaging/config.py:98`) que guarda o que a versão não conhece e devolve igual ao regravar. A mesclagem é `{**extras, **conhecidos}` — **o campo conhecido sempre vence** uma chave de mesmo nome, para um arquivo torto não conseguir trocar um valor do programa por fora. `to_dict()` da barra continua puro (não injeta o bolso no contrato), o bolso nunca vai para o arquivo como chave literal e um arquivo que não tem nada de estranho continua saindo byte a byte como saía antes. Nenhum campo antigo foi removido, renomeado ou reordenado; nenhuma chave existente deixou de ser lida.

**Prova, do vermelho ao verde.** Cartilha nova: `tests/test_preserva_chaves_alheias.py`, **11 casos** em três grupos (um por arquivo). Contra o código **sem** a mudança: `Ran 11 tests in 0,220 s` / `FAILED (errors=5)`, e os cinco erros são a mesma coisa — `KeyError: 'ajuste_de_versao_futura'` no `json.loads` do arquivo regravado (log em `.auditoria/rodamap-29-11/vermelho.log`): a chave alheia foi destruída, exatamente como a auditoria previa. Contra o código corrigido: `Ran 11 tests in 0,185 s` / `OK` (`verde-cartilha.log`). Os casos cobrem também o que não pode quebrar: arquivo limpo não ganha a chave nova; regravar duas vezes dá o mesmo byte; campo conhecido vence a chave de mesmo nome; arquivo torto continua caindo no padrão desligado; o `load_config()` da ponte — que é o que regrava sozinho — preserva; e os blocos de motorista (`transports`, `transport_settings`) voltam inteiros.

**Gate da casa na árvore desta onda.** `Ran 834 tests in 302,616 s`, `OK (skipped=1)`, `GATE_EXITCODE=0`; `coverage report --fail-under=70` fechou `TOTAL 7743 1203 84%` com `COV_EXITCODE=0` (log `.auditoria/rodamap-29-11/gate-pos-correcao.log`). A conta fecha: 823 da onda anterior + os 11 novos = **834**. Cobertura dos três arquivos tocados: `gaspar/config.py` **99%**, `gaspar/messaging/config.py` **95%**, `gaspar/sms/config.py` **91%**. Zero `WinError 10053`. Duas declarações: **(a)** os 302 s **não são comparáveis** aos 188 s da onda anterior — duas varreduras no repositório do PDV rodaram em paralelo e comeram disco; contagem e placar são de outra régua que o tempo; **(b)** o `1203` de sentenças fora é o valor mais frequente de um sorteio sem semente em `gaspar/presence.py:186` — medidas 53 passadas do pacote, a faixa é **1203 (61,5%) / 1206 (18,3%) / 1207 (20,3%)**, então ±4 é ruído do instrumento, não do produto; ligar a semente ou dublar o sorteio é decisão do dono.

**O que deliberadamente não se mexeu nesta onda.** `messaging.db` continua em `SCHEMA_VERSION = 2` com o `CHECK` de origem fora do `_CREATE_TABLES` (`gaspar/messaging/store.py:115`, `:198`): rebaixar o arquivo para a 1ª leitura é suportado porque as colunas novas têm valor padrão e os seletores usam `SELECT *` com índice por nome (`_row_to_message`, `:137`), e uma fila com coluna que a versão não conhece **recusa** em vez de adivinhar (`StorageError("fila com colunas desconhecidas")`, `:223`). O rotulador da fila já foi regravado uma vez, de `tag-v1` para `gaspar-messaging-tag-v2` (`vault.py:42`), e o `tag-v1` **nunca saiu do banco de desenvolvimento** — a primeira etiqueta do pacote da 2.0 ainda não existe —, então não há instalado que rebaixar. `bridge-smtp.state` criado com a ponte desligada (**A2**) e o `host = "0.0.0.0"` da ponte 1.x (`gaspar/sms/server.py:35`, nunca passado por ninguém: `gaspar/app.py:747`/`:808` constroem o servidor sem endereço) ficam como estão: a barra 2.0 é loopback por construção (`gaspar/messaging/config.py:101-105`) e a 1.x precisa da rede local para ver o celular, então **A1 é decisão do dono**, não ajuste de código. No aplicativo Android nada foi tocado — as mudanças da 2.0 do celular moram na branch do PR #21, noutra estação de trabalho, e o aparelho físico da bancada #171 não está ligado; o diagnóstico e o plano exato estão na seção acima e na fila.

**Colisão declarada: esta onda moveu um pino do contrato do PDV.** O manual já avisava, na seção da chave «Liga fora de alcance», que `gaspar/messaging/config.py` é um dos arquivos pinados e que um campo novo ali obrigaria a rerastrar o `procedencia.json` — foi exatamente o que aconteceu. Medido: a soma da árvore desse arquivo era `cd9a74798c9e…` quando o contrato realinhou às 08:03Z e é `5d03b2b0b5cc…` agora (blob do tronco `2480bbd`: `ffa39f0c356d…`). A regra do verificador só tolera divergência **nomeada com a soma certa** (`caracore-pdv-gaspar-42/scripts/contratos/verificar_contrato_gaspar.py:265-272`), então, do jeito está, o instrumento do PDV devolve **FALHA** neste pino — «o Gaspar mudou os arquivos que definem o contrato» — até que se regrave `sha256_na_arvore` de `config.py`, se atualize a lista `arquivos_sujos_medidos_2026_11_29` (24 arquivos registrados contra os **30** de agora: 29 alterados + o teste novo) e se reescreva a linha da procedência no `SHA256SUMS`. Os outros três pinos sujos continuam batendo com o gravado (`model.py` `6332ad15b97b`, `credentials.py` `77e5c81d1e15`, `service.py` `5c321bedc84a`) e os dois intactos também. **Nada disso foi editado aqui**: o contrato mora no repositório do PDV, fora do escopo pedido nesta etapa, e entra como pedido à parte.

### Segredos no aplicativo Gasparzinho

A implementação de armazenamento seguro, pareamento e recuperação de credenciais do aplicativo móvel está na [documentação técnica do Gasparzinho](https://github.com/chmulato/caracore-gasparzinho/blob/master/docs/tecnico.md). Este manual mantém os detalhes do cofre e dos canais Python do Gaspar.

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
      "imap_host": "imap.gmail.com", "bridge_key_sealed": "…",
      "bridge_keys_sealed": { "PDV": "…", "HUB": "…" }
    }
  }
}
```

Os nomes de campo são os dos `dataclass` de cada motorista (`LanSettings` usa `ligada`, `EmailSettings` usa `enabled`, `fora_do_alcance` e `user`), e o que a fábrica não conhece fica de fora da leitura. Os dois campos de chave são opcionais entre si: uma loja com um segredo só de ponte escreve apenas `bridge_key_sealed`; uma loja que separou PDV de HUB escreve `bridge_keys_sealed` — e os dois no mesmo bloco significam «o mapa manda, a única atende quem não está no mapa».

- **A caixa de e-mail tem duas chaves, e nenhuma delas é do programa.** `enabled` diz que a caixa está em uso; `fora_do_alcance` é o operador subindo a chave **«Liga fora de alcance»** na tela para autorizar a mensagem a passar pela internet. Com uma das duas desligada o motorista monta, responde `ligada: false`, recusa enviar e não toca na caixa — o motivo na tela cita o nome da chave. Escrito à mão no arquivo sem `fora_do_alcance`, o canal fica parado pela mesma razão: ler um arquivo antigo nunca arma a saída para a rua. Registrada em 29/11/2026 (onda «Liga fora de alcance»).

- **`transports` é por origem**, como pediu o dono: cada sistema escolhe o seu meio, e a origem que não cita nada fica desligada. `""` vale como «sem meio».
- **`transport_settings` é por motorista**, e isso é uma escolha registrada. Ler os ajustes também por origem permitiria escrever «PDV numa caixa postal, HUB em outra» — e o resultado seria **dois `EmailBridgeDriver` lendo a mesma caixa e cada um comendo os comprovantes do outro**, porque cada um tem seu cursor de `UID` lido. Um motorista por tipo é o que o resto do motor já assume (as credenciais, a fila e o `/v2/health` separam por origem; o aparelho e a caixa postal são um só). A partilha está gravada como teste, `test_duas_origens_no_mesmo_motorista_compartilham_uma_soa_caixa`, que exige `assertIs` entre os motoristas das duas origens.
- **Os dois exemplos do dono funcionam.** Hub no e-mail e PDV na LAN: os dois blocos acima. Ambos compartilhando a mesma caixa postal: `"transports": { "PDV": "smtp_email", "HUB": "smtp_email" }` com um bloco só de ajustes — que é exatamente o comportamento certo, uma caixa = um cursor.
- **O que ainda não é expressável:** duas caixas postais *diferentes* para PDV e HUB. Enquanto houver um motorista por tipo, isso não entra no arquivo. O que **já** é expressável é a separação do segredo dentro da mesma caixa: no Wi-Fi `segredos_por_origem_sealed` (contorno que veio antes) e, desde 09/12/2026, no e-mail `bridge_keys_sealed` — os dois com a mesma regra de precedência.
- **De onde vêm os dois campos do Wi-Fi.** `segredo` é a `shared_secret_b64` e `chave_celular` é a `phone_public_key_b64` do `sms_config.json` da 1.7. O primeiro é segredo e por isso só entra selado; o segundo é chave pública e pode ir em claro. Faltando a `chave_celular` com `exigir_e2e: true` (o padrão), o motorista monta mas fica indisponível — «celular sem chave de criptografia; pareie o celular de novo» — e a origem não envia. Medido com o exemplo acima escrito sem esse campo.

#### Segredo só selado

A recusa é do tipo que não deixa o vício entrar: o bloco que trouxer `segredo`/`segredos_por_origem` (Wi-Fi) ou `password`/`bridge_key`/`bridge_keys` (e-mail) em texto aberto **não monta o motorista**. A mensagem nomina o campo e o conserto (`segredo_sealed`), nunca o valor — quem lê o log não vê segredo. Os selos são abertos em memória na montagem e gravados de volta só selados; um selo de outra máquina falha com «não abriu com a chave desta máquina; pareie de novo ou resele».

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

Fora da conta da B6, continua aberto o motorista usb_modem; a validação real também depende de aparelho físico e caixa de e-mail de verdade.

**Medido no gate local** (Python 3.13, `GASPAR_HOME` em área de passagem): 645 testes OK e 1 pulo, repositório em **83%** e `gaspar/messaging` em **94%** contra o piso de 70% do Portão; os dois módulos novos em `convivencia.py` **100%** e `transports/factory.py` **97%**. Os 55 testes novos são 31 em `tests/test_messaging_factory.py`, 12 em `tests/test_messaging_convivencia.py` e 12 em `BarraMensagens20Tests` (`tests/test_app.py`). Um dos 31 (`test_o_exemplo_do_manual_monta_os_dois_motoristas`) grava o JSON de exemplo desta seção — os blocos de `PDV` no celular e de `HUB` no e-mail —, monta os dois meios e exige os dois disponíveis: se um campo mudar de nome, o exemplo publicado fica vermelho aqui antes de enganar alguém na mão. **D6:** `gaspar.messaging.convivencia` e `gaspar.messaging.transports.factory` entraram nos dois specs, que vão de 15 para 17 módulos listados; o guardão compara a lista com `gaspar/messaging/` a cada Portão.

Fica um ponto de honestidade sobre a máquina de medição: a suíte Python em Windows tem as duas fraquezas já registradas (o caso do telefone offline que estoura o tempo da suíte e o 413 do `_read_body` que derruba o soquete com `WinError 10053`). Nesta onda o segundo apareceu em **3 das 5 execuções completas** nesta máquina e em **1 de 6 execuções isoladas do mesmo caso sobre o `763d010`** — o commit da `master` sem nenhuma linha desta onda —, então é herdado, não introduzido aqui, e continua medido sem correção deliberada (as duas fraquezas da suíte em Windows seguem na fila). O verde de 645 testes acima é de uma execução completa sem o tropeço; o Portão roda em `ubuntu-latest`, e nos Portões verdes desta fase (PR #10, #11 e #12) nenhum dos dois casos apareceu.

### Recebimento de comprovantes

`gaspar/messaging/comprovantes.py` aplica os comprovantes à fila. O identificador aponta para a mensagem original e a origem é consultada no banco do Gaspar, nunca escolhida pelo cliente. Estados terminais não são reabertos, um comprovante repetido não duplica a transição e o recebimento nunca reenfileira ou reenvia a mensagem.

A ponte local existente recebe os retornos em `/api/mobile/receipt` na porta 8766. O endereço de retorno é informado no pareamento e pode ser atualizado pelo campo `base` do comando. O Gaspar compartilha essa rota entre a ponte legada e o motor de mensageria para não exigir um segundo servidor.

### Configuração da mensageria no painel

Na aba **Celular / SMS**, o quadro **Mensagens pelo computador** permite ligar a barra, selecionar um canal por origem e ajustar os canais disponíveis:

| Configuração Python | Nome apresentado no painel |
| --- | --- |
| `android_lan` | Celular pela rede da loja |
| `loopback` | Ensaio neste computador |
| `smtp_email` | Caixa de e-mail da loja |
| `usb_modem` | Indisponível: motorista ainda não implementado |

A autorização `fora_do_alcance` é separada da configuração da caixa e nasce desligada; ela permite o fallback por e-mail quando as condições do transporte local indicam falha anterior ao envio. Resultado incerto não é encaminhado por outro canal. A seleção de origem e os ajustes são persistidos em `messaging.json`.

O botão **Testar acesso** verifica a conectividade sem enviar uma mensagem. No canal local, abre e fecha a conexão TCP; no e-mail, autentica no servidor de saída e só consulta a entrada quando ela foi configurada. As senhas e chaves são seladas pelo cofre Python e não voltam à tela em texto aberto. Testes automatizados usam dublês; aparelho físico e caixa postal real ainda precisam de validação.

As telas, permissões e serviços móveis são documentados no [repositório Gasparzinho](https://github.com/chmulato/caracore-gasparzinho).

### Contrato Python com PDV, Hub e Gasparzinho

O Gaspar implementa os canais `android_lan` e `smtp_email` em `gaspar/messaging/`. A seleção e os ajustes ficam em `messaging.json`, com a barra desligada por padrão. O canal local usa a rede da loja; o canal de e-mail depende de configuração e autorização explícita. A fábrica, os formatos de transporte, a fila e os recibos pertencem ao código Python deste repositório. As telas e os serviços do aplicativo móvel estão no [Gasparzinho](https://github.com/chmulato/caracore-gasparzinho).

Os testes Python de mensageria usam servidores e dispositivos simulados. Eles não comprovam a comunicação com um aparelho físico nem a operação em uma caixa de e-mail real; esses cenários continuam pendentes de validação.

### Fila de polimento da mensageria Python

- A barra de mensagens permanece desligada por padrão; cada origem usa somente o canal configurado.
- A troca entre Wi-Fi local e e-mail não é inferida automaticamente: o canal e a autorização de e-mail são escolhas explícitas do operador.
- O motorista `usb_modem` ainda não foi implementado.
- A cobertura automatizada usa dublês. A validação de ponta a ponta ainda requer um aparelho Android físico e uma caixa postal real.

O contrato, a fila, a deduplicação e os limites dos transportes são testados em `tests/test_messaging_*.py`. A documentação de implementação e versões do aplicativo está no [repositório Gasparzinho](https://github.com/chmulato/caracore-gasparzinho).

### Fila do validador — ressalvas da rodada automatizada de 13/12/2026

Registrado em 2026-12-13 pelo validador independente, a pedido do dono, **sem commit e sem push**. A rodada foi toda por script em pasta de passagem (`%TEMP%/cc-valid-13-12`), sem clique humano: o comando da casa `python -m coverage run --source=gaspar -m unittest discover -s tests -p "test_*.py"` com `COVERAGE_FILE` fora da árvore, varredura de layout em Tk invisível lançado fora da tela, sondas `GET` nas portas vivas e `adb` de leitura no Moto G50 5G. Placar medido nesta árvore (tronco `be4008c` com o lote de i18n no disco): **973 testes em 168,432 s, `OK (skipped=1)`, 170,4 s de parede, `TOTAL 8742 1296` (85%)** — `app.py` 89%, `config.py` 99%, `i18n.py` 100%, `updates.py` 94%, `gaspar/messaging/*` 94% (18 arquivos) e `gaspar/sms/*` 89% (15 arquivos). Os 1.296 de fora contra os 1.292 da Etapa 4 do mesmo dia são a banda ±4 do sorteio sem semente em `gaspar/presence.py:189`, não regressão. Este arquivo não entra nos 8.742 statements nem em nenhum teste: o placar é da árvore de código medida.

| # | Ressalva | Onde | Prova medida e o que fecha |
| --- | --- | --- | --- |
| R-1 | **Médio, fora do código.** A saída SMTP da rede do balcão não sobe, então a contingência por e-mail continua sem poder ser homologada de ponta a ponta. | `gaspar/app.py:139-151` (`PROVEDORES_DE_EMAIL`: `smtp.uhserver.com:465` / `imap.uhserver.com:993`) | **Medido em 13/12/2026:** TCP+TLS para `smtp.uhserver.com:465` **recusa em 9.181 ms** (`TimeoutError`) e para `imap.uhserver.com:993` **abre em 101 ms** — o mesmo par medido na Etapa 3 antes da queda do Wi-Fi, ou seja, a falha é da rede e não do aparelho. **Premissa corrigida:** o host `smtps.uhserver.com` tem **0 ocorrências** no repositório; o que existe é `smtp.uhserver.com:465`. Fecha liberando a saída 465 na rede do balcão ou trocando a caixa para 587/STARTTLS; nada disso é ajuste de código. |
| R-2 | **Médio, dado ausente.** A chave da ponte de e-mail nunca foi selada na base da loja, e sem ela não existe envelope para o celular ler. | `%APPDATA%\CaraCore\Gaspar\messaging.json` → `transport_settings.smtp_email.bridge_key_sealed` / `bridge_keys_sealed` | **Medido em 13/12/2026:** `bridge_key_sealed` **AUSENTE** e `bridge_keys_sealed` **vazio**, com a caixa ligada (`enabled=True`, `fora_do_alcance=True`) e a senha da caixa selada (presente). A fábrica já recusa a chave em claro e a tela já sela a senha — falta o campo da chave da ponte. Fecha selando a chave pelo painel na estação da loja; é o único dos quatro bloqueios da Etapa 3 que depende de digitação. |
| R-3 | **Leve, produto.** Um rótulo de widget não passa pelo catálogo, então fica em português com o painel em inglês. | `gaspar/app.py:3511` — `self.update_now_button.configure(text="Abrir download")` | **Medido em 13/12/2026:** é o único literal de widget fora de `t()` que a varredura achou no arquivo; o catálogo está em paridade exata (257 chaves × 2 idiomas, 0 faltantes, 0 vazias, 0 placeholders divergentes, 0 chaves citadas e ausentes). Fecha com a chave nos dois idiomas do catálogo e o botão passando por `t()`. |
| R-4 | **Leve, convenção da casa.** O balcão lê português sem acento. | `gaspar/i18n.py` (catálogo `pt-BR`) | **Medido em 13/12/2026:** **0 de 257** textos `pt-BR` do catálogo têm caractere acentuado — `Operacao`, `Simulacao`, `Proximo` —, porque a casa mantém os `.py` em ASCII (o rodapé é o único literal acentuado, e a suíte está verde com ele). Não é defeito, é escolha; fecha com decisão do dono: catálogo em UTF-8 como estão os documentos, ou manter ASCII e aceitar como está. |
| R-5 | **Leve, automação.** Abrir a janela **Canais** com a barra 2.0 desmontada abre diálogo modal, e qualquer suíte não interativa congela ali. | `gaspar/app.py:2141-2144` — `messagebox.showinfo(...)` seguido de `return` | **Medido em 13/12/2026:** na rodada 1 a varredura parou **19 minutos** nesse ponto e o teto do dispatcher é que matou o processo; na rodada 2, com o `messagebox` interceptado por gravador, a mesma janela abriu e foi varrida em 2,6 s (31 textos × 3 tamanhos × 2 idiomas, **0 cortes**) e nenhum diálogo foi preciso. Para o lojista o aviso é correto; fecha tornando o `messagebox` injetável/stub nos testes de painel, como já se faz com as janelas em `tests/test_app.py`. |
| R-6 | **Fato novo, a favor.** O canal do celular entrou nos dois sistemas da loja durante a medição, por ação de uma pessoa no painel real — não por esta bancada. | `%APPDATA%\CaraCore\Gaspar\cycle_log.txt` (14:03–14:47) e `messaging.json` → `transports` | **Medido em 13/12/2026:** 29 linhas novas no log, com `QR de pareamento exibido`, `Novo token da API gerado`, `Celular pareado: SMS ok` e `Ajustes dos canais salvos`; `transports` saiu de `loopback` e está em `{'HUB': 'android_lan', 'PDV': 'android_lan'}`, com o motor `enabled=True porta=8767`. Caiu um dos quatro bloqueios da Etapa 3. **Não prova envio:** `command_sequence` continuou em 3, `/api/health` em `pending: 0` e a trilha do aparelho seguiu com 1 entrada, canal `wifi`. |
| R-7 | **Leve, produto.** O status calculado não reacende depois do pareamento. É o `R-1` do laudo da Etapa 4, reconfirmado. | `gaspar/sms/server.py:401` e `gaspar/sms/bridge.py:225`/`:370` — a rota que registra a chave do celular nunca chama `_mark_online` | **Medido em 13/12/2026:** `/api/health` devolve `{"ok": true, "phone_online": false, "pending": 0}` com o pareamento refeito às 14:12 e `wlan0` em `192.168.15.22/24`; a barra periódica se adia com `usuario ativo no computador`, então nada reconsulta. Fecha chamando a marcação de online na rota de registro da chave, ou aceitando o atraso até o próximo ciclo. |
| R-8 | **Instrumento do validador, declarado.** Três sinais da rodada eram falsos positivos do meu próprio script e foram re-medidos; uma prova ficou de fora por proibição do despacho. | `tests/test_app.py:322` (o fixture remapeia `GASPAR_HOME`) | **Re-medido em 13/12/2026:** (a) a guarda de entradas sujas usava `count("\n")+1` e contava a linha em branco final — a contagem correta dá **4** entradas, exatamente o lote; (b) o `config.json` do idioma foi procurado na pasta errada — no caminho real do fixture a persistência está **provada** (`language="en"` gravado na troca e `"pt-BR"` na volta, 15 chaves, nenhum campo de segredo); (c) o regex de `ServiceRecord` não achou o serviço do celular, que está rodando (`GatewayListenerService`, processo do app vivo, notificação em andamento). **Fora desta rodada:** `POST /api/sms` não foi reexecutado porque o despacho proíbe envio — o `503 celular_reservado` continua carga da rodada anterior, não medição de hoje. |

**Cercas desta rodada.** Nada foi editado, criado ou removido dentro do repositório além desta seção; nenhum commit, push, etiqueta ou release; o painel (`PID 28420`, portas 8766 e 8767) e o túnel (`PID 11588`, porta 49998) seguem vivos e os três continuam donos das mesmas portas; nenhum SMS ou e-mail foi enviado; `E:\` e `E:\CC_KEYS` não foram lidos. Depois da gravação desta fila, o índice segue com cinco entradas — as quatro do lote (`gaspar/app.py` `2e89ba374db1`, `gaspar/config.py` `5a5d01d28c99`, `tests/test_app.py` `1db98fda3b01`, `gaspar/i18n.py` `e1743c7a7f7e`) mais este `manual-tecnico/tecnico.md` —, `git diff --check` limpo, os 38 repositórios vizinhos do workspace com zero arquivos sujos e zero segredo vivo em claro em qualquer arquivo das bancadas de passagem.

**Numeração.** O `R-1` desta tabela é a porta 465 da rede; o status que não reacende — chamado `R-1` no laudo da Etapa 4 do mesmo dia — está aqui como `R-7`.

### Desvio de sincronizacao do pareamento (bancada, 2026-12-13)

**Medido e registrado em 2026-12-13 pelo Gaspar Builder, a pedido do dono, sem commit e sem push.** Depois da troca do build de depuracao pelo pacote assinado 2.0 no Moto G50 5G (`0076468070`) e de um pareamento novo via QR concluido as 16:12:42 (`cycle_log.txt`: `pareamento concluido com chave 817152dabf9e03fb`), a chave publica do celular foi gravada apenas no `sms_config.json` (`phone_public_key_b64` e `phone_key_updated_at`). O `messaging.json` continuou com a chave do pareamento anterior em `transport_settings.android_lan.chave_celular`, e a janela `Gaspar - canais de envio da barra 2.0` reabriu com esse valor antigo preenchido no campo `Chave do celular (vem do pareamento)`, sem nenhum aviso de divergencia.

**Onde esta o desvio.** A rota que conclui o pareamento (`gaspar/sms/server.py`) escreve somente a configuracao da ponte 1.7; o motor 2.0 le a chave do proprio bloco do canal (`gaspar/app.py:207`, campo `chave_celular`; `gaspar/messaging/transports/android_lan.py:160`) e a usa para selar o envelope (`:404`). Nenhum caminho de codigo copia uma configuracao para a outra. Sem atualizacao manual na janela de canais, o motor 2.0 segue selando a mensagem para a chave antiga, enquanto o caminho 1.7 continua funcionando porque le a chave nova do `sms_config.json`. O sintoma no painel e o canal `Celular pela rede da loja` seguir como `ainda nao esta pronto` mesmo com o pareamento novo concluido.

**O que fecha.** Ao concluir o pareamento, copiar `phone_public_key_b64` para `android_lan.chave_celular` e registrar o ajuste no log; ou marcar o campo como pendente quando a chave do canal divergir da ponte. Enquanto isso nao existir, a troca da chave na janela de canais e passo obrigatorio depois de todo re-pareamento, e o teste de guarda deve comparar as duas fontes depois de um diagnostico simulado.

### Corte 2.0: a casa arrumada (2026-12-13)

**Medido e registrado em 2026-12-13 pelo Gaspar Builder, a pedido do dono, sem commit e sem push.** O lote no disco e o corte do Gaspar 2.0: uma unica porta local, fluxo so de ida e nenhuma amarra presa a produto da Cara Core. Medido com `git diff --stat`: **46 arquivos rastreados, +4.085 / -12.423 linhas**, mais o modulo novo `gaspar/i18n.py` (701 linhas, ainda fora do indice) e o teste novo `tests/test_pareamento_http.py`.

**Porta de entrada unica.** `gaspar/messaging/local_api.py` atende `POST /v2/mensagem` (e o alias `/v2/messages`), `GET /v2/status?id_externo=` e `GET /v2/health`; a identidade vem da credencial (`X-Api-Token` ou `Bearer`), nunca do corpo. Sem token: 401. Fora de `127.0.0.1`: 403. O pedido volta 202 com textura de fila e o meio fisico responde depois - o produto nao espera o celular. Nenhuma rota escolhe ou filtra por PDV, Hub, CSO ou Ink: qualquer programa que apresente uma credencial entra pela mesma porta.

**Removido do produto.** `gaspar/messaging/comprovantes.py` e `gaspar/messaging/convivencia.py` (fluxo de ida e volta e regras por produto); `gaspar/sms/audit.py`, `bridge.py`, `client.py`, `signing.py`, `store.py` e `templates.py` (ponte e assinatura do 1.7). O que sobrou de `gaspar/sms/` e o pareamento 2.0: QR, descoberta na rede, criptografia e o servidor HTTP que recebe o diagnostico e entrega o preset de e-mail.

**Removido dos testes.** `test_sms.py`, `test_e2e_sms.py`, `test_messaging_legado.py`, `test_messaging_comprovantes.py` e `test_messaging_convivencia.py`, todos presos ao caminho antigo. Quatro guardas do painel que pinavam nomes de produto na copia da tela foram reescritos para a copia generica ("qualquer programa da loja", "unica porta local") e passaram a **proibir** `PDV`, `Hub`, `CSO` e `Ink Agenda` nos textos de apresentacao.

**Prova nova do pareamento.** Os testes apagados eram os unicos que exercitavam as rotas do servidor de pareamento; `tests/test_pareamento_http.py` (14 casos, porta efemera em `127.0.0.1`) cobre: o QR com seis campos e token valido por 15 minutos; o diagnostico com o token gravando a chave publica e devolvendo o preset `smtps.uhserver.com:465` / `imap.uhserver.com:993`; token errado sem gravar nada; chave ausente ou invalida recusada com texto; `GET /api/health` dizendo se ha pareamento; recibo e confirmacao voltando 202 e sendo descartados; a chave entregue em envelope do segredo; envelope de terceiro recusado; segunda chave sem pareamento novo em 409; corpo torto ou vazio em 400; rota desconhecida em 404.

**Placar da arvore no disco** (`GASPAR_HOME` e `COVERAGE_FILE` fora da arvore, `python -m coverage run --source=gaspar -m unittest discover -s tests -p "test_*.py"`): **632 testes em 98,898 s, `OK (skipped=1)`, `TOTAL 6595 1297` (80%)**, contra o piso de 70%. Este numero supera os 973 da ressalva do validador acima como placar da arvore no disco. `gaspar/app.py` 83%, `gaspar/sms/server.py` 88% (era 19% antes do teste novo), `gaspar/messaging/*` entre 84% e 99%. A queda de 85% para 80% contra os 8.742 statements do registro do validador acima e aritmetica do corte: a base caiu para 6.595 statements porque sairam modulos bem cobertos (ponte, assinatura, comprovantes), e as superficies pouco cobertas que ja existiam (`overlay.py` 21%, `activity.py` 26%, `tray.py` 23%) passaram a pesar mais. Nenhum caso aprovado deixou de passar: 632 de 632, com um pulo de plataforma. O aviso `invalid command name ... after` que aparecia no log era o timer do ciclo do celular vivo depois do teardown; agora e cancelado antes do `root.destroy()` (`tests/test_app.py`, `_destruir`), e a corrida seguinte saiu sem nenhum aviso.

**Texto em ASCII.** Varredura por byte nos arquivos tocados: `gaspar/i18n.py`, `tests/test_app.py`, `gaspar/app.py` e `gaspar/config.py` so tem caractere nao-ASCII na linha do copyright da casa (`Informática`, padrao dos 80 cabecalhos), e `config.py` mantem o rotulo `Espaço` que ja existia antes deste lote; o teste novo saiu com 0 linhas nao-ASCII.

**Cercas.** Nada foi commitado, empurrado, etiquetado ou publicado; o manual, o `gaspar/i18n.py` e o teste novo seguem no disco. Os processos protegidos nao foram tocados: na entrega, o tunel segue de pe (`PID 11588`, `adb.exe`, porta 49998 em `LISTENING`) e o painel `PID 28420` ja nao estava em execucao, com 8766 e 8767 fechadas - nao foi reiniciado. Nenhum SMS ou e-mail foi enviado; `E:\` e `E:\CC_KEYS` nao foram lidos; nenhum segredo foi escrito em claro.

### Ressalvas P1 da auditoria da Sprint 1 (2026-12-13)

**Medido e registrado em 2026-12-13 pelo Gaspar Builder, a pedido do dono, sem commit e sem push.** As seis ressalvas da auditoria foram tratadas sem tocar na arquitetura agnostica e unidirecional: a porta `/v2/mensagem` (alias `/v2/messages`), o estado em `/v2/status`, a saude em `/v2/health`, o preset `smtps.uhserver.com:465` / `imap.uhserver.com:993` e o "Avancado" recolhido continuam como estavam.

- **P1-1 (segredo em claro e sem prazo).** O `sms_config.json` nao guarda mais `shared_secret_b64` em texto aberto: o segredo mora selado em `shared_secret_sealed`, cifrado pelo mesmo cofre da fila (`messaging-vault.key` ao lado do arquivo), e a leitura o abre so em memoria. Arquivo antigo em claro e migrado na primeira leitura e o texto aberto some do disco. Enquanto nao ha celular pareado, o segredo nasce junto com o token do QR e vale o mesmo prazo de 15 minutos: um QR fotografado numa sessao nao serve na sessao seguinte. Com celular pareado o segredo nao roda, para nao derrubar a ligacao existente. Sem o cofre da maquina, o selo antigo nao abre e o QR seguinte renova - o pareamento se refaz, nada fica em claro. O arquivo real desta bancada foi migrado: o segredo foi preservado, o selo abre no cofre e a chave do celular e o ligamento ficaram iguais.
- **P1-2 (selos do pareamento).** Conferido o caminho: `segredo_sealed` (Wi-Fi) e `bridge_key_sealed` (e-mail) sao gravados com `Vault.seal` e abertos pela fabrica so em memoria; nenhum dos dois vai ao arquivo em claro. O pareamento passou a reescrever a chave da ponte de e-mail com o segredo que o celular aprendeu no QR (antes so preenchia se estivesse vazia), e um caso do painel prova que um selo de ligacao anterior e renovado. Na base real desta bancada, os tres selos medidos (`sms_config`, Wi-Fi e e-mail) nao conferem entre si - estado de restauros da bancada, nao do codigo; o proximo pareamento pelo QR reescreve os dois canais com o segredo que o celular aprendeu.
- **P1-3 (saude na rede).** `GET /api/health` responde 200 so para o proprio computador; de qualquer outro endereco volta 403. A porta de pareamento continua ligada em `0.0.0.0` porque e por ela que o celular entrega o diagnostico e a chave - a restricao e da rota de estado, nao do servidor. O predicado cobre IPv4, IPv6 e IPv4 escrito como IPv6 (`::ffff:127.0.0.1`), com casos proprios; a recusa 403 de um cliente real da LAN nao foi forcada nesta bancada.
- **P1-4 (arquivos residuais).** Removidos da pasta base `%APPDATA%\CaraCore\Gaspar` o `sms_audit.jsonl` (1.198 B) e o `bridge-smtp.state` (45 B), ambos sem nenhuma referencia no codigo depois do corte (o modulo de auditoria e a ponte do 1.7 sairam); as portas 8766, 8767 e 49998 estavam fechadas na hora.
- **P1-5 (cobertura).** Casos novos: 6 do cofre do segredo (`tests/test_sms_cofre.py`), 12 do formato de fio (`tests/test_protocolo.py`), 2 da guarda de saude e 1 do pareamento no painel. `gaspar/sms/protocol.py` subiu de 53% para **96%**; `gaspar/sms/config.py` **92%**, `gaspar/sms/server.py` **88%**, `gaspar/app.py` **83%**. Nada de teste artificial para a interface: o ganho veio das regras novas e do contrato de fio.
- **P1-6 (fim de linha).** O lote que estava em LF foi normalizado para CRLF, que e como o checkout da casa aparece (`core.autocrlf=true`, sem `.gitattributes`); 15 arquivos precisaram de conversao e a varredura por LF solto fechou em zero, sem aviso do Git e sem mudar o indice. O padrao ASCII nao mudou: CR e LF sao bytes ASCII.

**Placar da arvore final** (`GASPAR_HOME` e `COVERAGE_FILE` fora da arvore): **653 testes em 94,063 s, `OK (skipped=1)`, `TOTAL 6636 1280` (81%)**, contra os 632 / `TOTAL 6595 1297` (80%) do corte 2.0; os 21 casos novos explicam a diferenca e nenhum caso anterior deixou de passar. O log saiu sem o aviso `invalid command name`. O lote mede **46 arquivos rastreados, +4.203 / -12.418 linhas (com este registro)**, mais os quatro arquivos novos fora do indice (`gaspar/i18n.py`, `tests/test_pareamento_http.py`, `tests/test_sms_cofre.py`, `tests/test_protocolo.py`). O backup `sms_config.json.bak-bancada-2026-12-13` da pasta base ainda guarda o formato aberto e ficou intocado por ser copia do dono; apagar ou selar esse backup e pedido proprio.

### Padrões desligados

A configuração Python mantém a barra de mensagens e a ponte SMS 1.x desligadas por padrão. Sem habilitação explícita, o Gaspar não inicia os transportes nem expõe as respectivas portas. `usb_modem` permanece indisponível porque ainda não existe implementação. Os testes `tests/test_padroes_desligados.py` e `tests/test_isolamento.py` protegem esses padrões.

### Registro do mesclado do PR #27 — 03/12/2026

- **O que entrou no produto:** o e-mail de reserva quando o celular não responde no Wi-Fi da loja. Em `gaspar/messaging/dispatcher.py`, uma recusa por alcance perdida no motorista `android_lan` faz a mensagem subir para o `smtp_email` (`_falha_de_alcance_wifi`), e só nesse caso: recusa de negócio e resultado incerto não trocam de canal. A autorização continua sendo escolha do operador, conferida em `factory.email_fallback_autorizado()` (motor ligado, alguma origem no canal do celular, consentimento `fora_do_alcance` e caixa configurada). O `TransportRegistry` ganhou `driver_named(transport)`, que é como o dispatcher acha o motorista nomeado na mensagem. No painel, a opção passou a se chamar "Autoriza e-mail quando o celular nao responder no Wi-Fi da loja" e o status da reserva tem três estados: pronta, incompleta, ou nenhuma origem no canal do celular. Nove casos novos cobrem prioridade do Wi-Fi, consentimento, recusa de negócio, resultado incerto e a trilha com o meio que entregou, e um caso antigo foi substituído (`test_a_chave_ligada_sem_programa_na_caixa_diz_que_nada_sai_por_ela` virou `test_a_chave_ligada_sem_caixa_completa_avisa_que_reserva_nao_esta_pronta`, porque o texto da janela mudou): os `def test_` declarados em `tests/` passaram de 860 para 868 entre `655a42f` e `5d69962`, e a suíte executada fechou em **879** casos nas três corridas abaixo.
- **Como subiu:** o PR foi rebasado sobre `655a42f` (o mesclado do PR #28) porque os dois tocavam as mesmas linhas deste guia. A ponta antes do rebase era `248c615`, guardada na ref local `backup/pr27-248c615-03-12`, e o rebase foi enviado com `git push --force-with-lease`. Ponta rebasada: `5d69962`. Mesclado por squash em `6467455` às 10:51:59Z, com a árvore do mesclado idêntica à da ponta enviada (`6467455^{tree}` == `5d69962^{tree}` == `aad199af…`); o `5d69962` não é ancestral da `master` porque squash reescreve a história. A `master` local foi realinhada com `git merge --ff-only`, e a ponta anterior ficou em `backup/master-655a42f-03-12`.
- **Corte de leitura realocado, não apagado:** o corte removeu **619** linhas deste guia entre `655a42f` e `5d69962` e acrescentou 61 (medido com `git diff --numstat`). O conteúdo removido está em [registro-da-casa.md](registro-da-casa.md) — 920 linhas, 46 blocos com a origem de cada trecho. A prova por multiset de linhas não triviais (mais de 8 caracteres, separadores de tabela fora) foi reexecutada com este lote e cobre **1.218 de 1.218** linhas do tronco `655a42f` na união manual + registro, zero ausentes. A mensagem do commit mesclado cita 617 linhas e 1.240 de cobertura porque mediu com outros cortes de filtragem: os números descrevem a mesma árvore, e o instrumento está no parágrafo anterior.
- **Placar medido:** no SHA enviado `5d69962`, o `Portao` (run `47088791349`) passou em 1m29s com `Ran 879 tests in 61,212 s`, `OK (skipped=2)` e `TOTAL 7871 1232` (84%), e o job `Testes (Linux)` do PR (run `47088791335`) passou em 1m22s com `Ran 879 tests in 54,050 s` e `TOTAL 7871 1236` (84%); `Pacote Linux`, `Pacote Windows` e `Rascunho de release` ficaram em `skipping`. Na mesma árvore, nesta máquina: 879 testes em 138,317 s, `OK (skipped=1)`, `TOTAL 7871 1220` (85%), teste de fumaça verde. Depois do mesclado, o push da `master` reexecitou no commit mesclado (run `47090311147`): 879 em 57,338 s, `OK (skipped=2)`, `TOTAL 7871 1235` (84%). As quatro corridas têm os mesmos 7.871 statements: os misses variam de 1.220 a 1.236 (0,4 ponto percentual) e nenhuma das quatro cai perto do piso de 70%.
- **Nada publicado:** nenhuma etiqueta criada ou movida (25 refs de etiqueta no remoto, `android-v2.0` continua no objeto anotado `1b5468f` → commit `c79fa39`, `git tag --points-at 6467455` = 0) e nenhuma release nova (`Gaspar 1.7.4` segue `Latest`, `App Android 2.0` segue `Draft`). `release/channel.json` e `tests/test_canal_apk.py`, tocados pelo commit original, ficaram idênticos ao tronco depois do rebase e por isso não aparecem no mesclado.
- **O que continua em aberto:** a rota `POST /api/mobile/confirmacao` ainda não tem emissor no aplicativo do celular; o motorista `usb_modem` não existe; a validação de ponta a ponta da mensageria pede aparelho físico e caixa de e-mail real; a custódia da chave de release e o registro no Google Play seguem bloqueando a etiqueta `android-v2.0` e qualquer release da 2.0.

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

### Aplicativo Android Gasparzinho

A implementação Android, sua validação de atualização e os artefatos de versão são mantidos no [repositório Gasparzinho](https://github.com/chmulato/caracore-gasparzinho), com documentação em [docs/tecnico.md](https://github.com/chmulato/caracore-gasparzinho/blob/master/docs/tecnico.md) e [arquivo de versões](https://github.com/chmulato/caracore-gasparzinho/blob/master/docs/arquivo-de-versoes-android.md). A seção seguinte descreve o atualizador Python do Gaspar para computador.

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

### Separação dos canais de versão

As releases do Gaspar para computador pertencem a este repositório; as releases
do aplicativo Android pertencem ao
[repositório Gasparzinho](https://github.com/chmulato/caracore-gasparzinho).
O `tools/gaspar_channel.py` continua consultando a release Android pela etiqueta
exata configurada em `release/channel.json`, para compor o contrato de
atualização compartilhado. A consulta não depende de `/releases/latest`, então
uma publicação de um lado não altera a versão escolhida pelo outro.

## Testes

```bash
python -m unittest discover -s tests -p "test_*.py" -v
python tests/smoke_test.py
```

Os 59 testes unitários de `tests/test_sms.py` usam apenas biblioteca padrão (mais `cryptography`) e não abrem porta fixa nem acessam a internet. Eles cobrem:

- Configuração, geração e persistência dos segredos, token de setup de uso único e validade de 15 minutos.
- Derivação de chave quando o segredo tem menos de 32 bytes.
- Cifra e decifra no formato de transporte compartilhado com o cliente móvel, incluindo detecção de adulteração.- Envelope de ponta a ponta: ida e volta, AAD amarrado ao pedido, chave efêmera por mensagem, chave pública inválida e rótulos HMAC estáveis.
- Enquadramento TCP, montagem do comando e leitura do anúncio de descoberta.
- Normalização de número e de mensagem, com recusa de entradas inválidas.
- Persistência, deduplicação por `venda_id` e restauração da fila; pedido antigo é selado antes de sair.
- Envio com sucesso, repetição com celular offline, falha definitiva, limite por minuto e fila cheia.
- Assinatura HMAC: ausência, chave errada, relógio fora da janela e nonce repetido.
- Limites por destinatário, repetição de conteúdo, modelo de mensagem e envio manual do painel.
- API local: saúde, autenticação, aceite, consulta por id, pedido inexistente, `403` fora do computador, diagnóstico de uso único e rota da chave pública.
- Comprovante: aceite e falha pelo celular, transição `enviado` → `entregue`, comprovante adulterado, pedido desconhecido e recusa sem token da API.
- Privacidade: `sms_state.json` e `sms_audit.jsonl` não contêm número nem texto; a auditoria recusa campos de conteúdo; expurgo respeita a retenção; o expurgo manual apaga os dois.
- As permissões e telas do aplicativo móvel são testadas no [repositório Gasparzinho](https://github.com/chmulato/caracore-gasparzinho); esta suíte cobre somente o lado Python e o contrato de mensageria.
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
etiqueta de outro produto é ignorada).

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

Cobertura medida em 12/11/2026 com `coverage` (327 testes unitários) — **tabela histórica**: o total medido em 03/12/2026 no tronco `6467455`, com **879 testes**, é **84%** (`TOTAL 7871 1235`); a medição de 29/11/2026 (834 testes, `TOTAL 7743 1203`) também é histórica. A tabela abaixo é o dia em que foi medida, não o placar atual:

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

- Chave da ponte de e-mail por origem (**09/12/2026**, supera a linha de 879 abaixo como placar da árvore atual): `EmailSettings` passou a aceitar `bridge_keys_sealed` (mapa `origem → selo`) ao lado de `bridge_key_sealed`, com a mesma precedência do Wi-Fi (`LanSettings.segredo_para`) e do celular (`SmsPreferences.getGatewaySecretFor`, em `caracore-gasparzinho` `src/main/java/br/com/caracore/pdv/sms/SmsPreferences.java:200`, chamado por `EmailPreferencias.chaveDaPonte` `:112` e `EmailBridge.cifrarDe` `:322`). A origem lida no assunto antes de abrir o envelope (`origem_no_assunto`, espelho de `EmailEnvelope.origemNoAssunto`), um envelope que se anuncia de outra origem fica na caixa e conta em `envelopes_de_origem_trocada`, e origem sem selo próprio conta em `origens_sem_pareamento` sem nem tentar abrir. A reserva de e-mail do Wi-Fi (`email_fallback_autorizado`) passou a aceitar o mapa como prova de chave, e a fábrica recusa `bridge_keys` em claro. `_razao` agora esconde também a chave aberta e o base64 dela, não só o selo. **Escolha registrada:** o mapa vence e a única é *fallback*; exigir os dois desligaria a loja em migração. **Medido localmente** (Python 3.13, `GASPAR_HOME` fora da árvore): `Ran 899 tests in 215,463 s`, `OK (skipped=1)`, `TOTAL 7947 1226` (85%), `smtp_email.py` 92%, `factory.py` 95% — 20 casos novos (17 em `ChavePorOrigemTeste`, 3 na fábrica), incluindo a independência entre PDV e HUB (a chave de uma não abre o envelope da outra) e o *fallback* de chave única. **Nada disso foi provado contra caixa Gmail real nem contra o APK** (#171, pendente); a primeira corrida desta mesma árvore levou o flake herdado `WinError 10053` em `test_messaging_api` (#169, sem correção, fora de escopo) — o módulo sozinho saiu 55/55 e a corrida completa seguinte saiu `OK`. **Limitação declarada:** um recado de origem ainda não pareada continua sendo marcado como lido (é o contrato de qualquer corpo que não abre), então o que passou pela caixa antes do pareamento não volta depois dele.
- Testes automáticos: **879 testes**, aprovados no tronco `6467455` em 03/12/2026. Na esteira do push da `master` (run `47090311147`, job `Testes (Linux)`, sob `xvfb`): `Ran 879 tests in 57,338 s`, `OK (skipped=2)` e cobertura de **84%** (`TOTAL 7871 1235`) contra o piso de 70%. Na mesma árvore, medido nesta máquina Windows pouco antes do envio: `Ran 879 tests in 138,317 s`, `OK (skipped=1)`, `TOTAL 7871 1220` (85%). São os mesmos 7.871 statements nas duas corridas; a diferença de 15 misses (0,2 ponto percentual) é ruído do ambiente, não do código: os casos travados por sistema operacional mudam de um lado para o outro (1 pulo aqui, 2 na esteira) e a suíte tem sorteio sem semente em `gaspar/presence.py:186`. O teste de fumaça passou nas duas. A contagem cresceu desde a 1.7.4: a lista de 12/11/2026 abaixo é o histórico do dia em que foi medida, não o placar atual. A esteira `gaspar.yml` executa a suíte no Windows e, no Linux, sob `xvfb`, com o mesmo piso de cobertura; a esteira da etiqueta 1.7.4 passou nos dois sistemas.
- Testes automáticos em 12/11/2026 (histórico): **332 testes** — 327 unitários (89 do painel, 59 da ponte de SMS, 43 do canal, 29 de lacunas do canal, 45 do núcleo, 20 do motor, 15 de rede e QR, 12 da rotina de release, 6 de ponta a ponta da ponte, 7 de ponta a ponta do canal e 2 de isolamento) e 5 do teste de fumaça —, aprovados na árvore local em 12/11/2026 com cobertura de **77%**.
- Canal de atualização: **no ar**. O `latest.json` (3.344 bytes) da 1.7.4 foi assinado com a chave `gaspar-2026-11` e publicado na [Release 1.7.4](https://github.com/chmulato/caracore-mascote/releases/tag/gaspar-v1.7.4). Medido em 13/11/2026: o gateway `api.caracore.com.br/releases/gaspar/latest.json` e o domínio `gaspar.caracore.com.br/latest.json` entregam os mesmos 3.344 bytes, e a assinatura confere com a chave pública em `assets/gaspar-update-public.pem` (`key_id` `gaspar-2026-11`, `min_supported` 1.7.0). A chave privada fica só no HD removível do responsável; a pública está versionada e dentro dos dois pacotes. Desde a 1.7.2 o canal consulta o gateway primeiro e deixa o domínio antigo como reserva. **Re-medido em 28/11/2026:** os dois endereços entregam os mesmos 3.344 bytes (sha256 começado em `51bfdf38`), `python tools/gaspar_channel.py monitor` passa e `prova --tag gaspar-v1.7.4 --tentativas 1` sai verde — inclusive o instalador baixado do manifesto.
- Vigilância do canal: a esteira `canal-monitor.yml` tem gatilho de agenda a cada 6 horas (`cron: '23 */6 * * *'`) e falha quando o canal sai do ar, perde a assinatura, diverge do espelho, fica atrás da release mais nova ou aponta para pacote ausente ou com tamanho diferente. O comando equivalente é `python tools/gaspar_channel.py monitor`; medido no ar e na esteira em 12/11/2026. **Lacuna de agenda de 29/11 a 03/12/2026, encerrada:** medido em 03/12/2026, o ritmo não era o do cron — a execução agendada mais recente era o run `46299745421`, de 29/11/2026 19:14:11Z sobre o commit `2480bbd` (sucesso), e as duas anteriores 29/11 01:32:22Z e 28/11 01:35:31Z; havia 3 dias e 17 horas sem nenhuma quando conferido (03/12/2026 às 12:38Z). A ficha do workflow seguia `state=active` (id `416071316`) e o gatilho continuava no tronco; o **motivo da ausência não foi medido** — atraso ou pulo de execução agendada era hipótese, não fato. **A agenda voltou em 03/12/2026 20:16:46Z**, já com o gateway respondendo HTTP 404: os 11 runs de 03/12 20:16:46Z a 06/12 07:33:13Z saíram vermelhos (o primeiro é o `47194218127`, com o mesmo `ERRO: espelho no gateway (https://api.caracore.com.br/releases/gaspar/latest.json): canal respondeu HTTP 404` conferido nos runs `47408394890`, `47463528717` e `47623429661`). A primeira verde é de 06/12 13:20:03Z e, de lá até 09/12 14:01:52Z, são 13 execuções seguidas de sucesso sobre o commit `2615099`, incluindo os runs `48206764132` (01:40:05Z), `48258569230` (08:11:40Z) e `48318958087` (14:01:52Z), separados por 6 h31 e 5 h50. A lacuna de 29/11 a 03/12 fica como histórico sem causa medida; o comando `monitor` não tem defeito — foi ele quem denunciou o 404 do gateway (investigação no item seguinte).
- Gateway: o 404 de 03 a 06/12/2026, investigado em 09/12/2026. **Medido:** (1) é erro de aplicação com o serviço no ar — os 11 runs receberam HTTP 404, não 502/503; (2) o host `api.caracore.com.br` responde `/health` com `{"status":"ok","version":"2.0.4"}` e entrega o canal pelo código do gateway (`caracore-api`, canônico, e o espelho `caracore-cso-quarkus`): monta o manifesto e o envelope `latest.json` a partir da release e responde 404 `no_release` quando o app está desligado (repo vazio) ou quando não consegue ler release ou envelope no GitHub e não há cache (TTL de 15 min, `caracore.api.github.ttl`); (3) o publicado estava intacto — a release `gaspar-v1.7.4` e todos os assets estão inalterados desde 13/11/2026 (`latest.json` de 3.344 bytes, sha256 começado em `51bfdf38`), nenhuma etiqueta ou release do mascote foi criada na janela e nenhum commit do mascote tocou no canal; (4) nenhum incidente público do GitHub cobre a janela — os de 02 a 04/12/2026 são de Actions, Copilot e webhooks, em janelas curtas, e o de 07/12 é posterior; (5) o CI do espelho rodou verde em 03/12 17:22Z (`9808a9c`), 04/12 05:22Z (`6260f4b`) e 06/12 10:08Z (`71287b6`), e o primeiro canal verde veio 3 h depois do último. **Não medido:** as variáveis do serviço no Railway (`CARACORE_API_APPS_GASPAR_REPO`, `GITHUB_PAT`) e os logs do serviço; o acesso ao Railway está fora do escopo desta bancada. A janela contínua — 11 runs sem nenhum sucesso intermediário, com cache de 15 min — e a ausência de incidente externo aproximam a causa de app desligado por variável vazia ou de credencial inválida no serviço; é hipótese nomeada, não fato. Fecha com os logs do serviço ou com a conferência dessas variáveis no painel do Railway.
- Esteiras sob Node.js 24: medido em 03/12/2026, os quatro arquivos de `.github/workflows/` (`gaspar.yml`, `portao.yml`, `canal-monitor.yml`, `channel.yml`) usam o major mais baixo de cada ação que já roda em Node.js 24 e ainda recebe correção — `actions/checkout@v5`, `actions/cache@v5`, `actions/setup-python@v6`, `actions/upload-artifact@v7`, `actions/download-artifact@v8`, `actions/configure-pages@v6`, `actions/upload-pages-artifact@v5`, `actions/deploy-pages@v5`. O Node.js 20 saiu dos executores hospedados do GitHub em 23/09/2026. A régua foi lida no `action.yml` de cada etiqueta, não deduzida da numeração: `upload-artifact` v5/v6 e `download-artifact` v5/v6/v7 ainda são `node20`, e `upload-pages-artifact` é ação composta — o v3 chama `upload-artifact@v4` e o v4 pinna `v4.6.2`, ambos `node20`; só o v5 pinna `# v7.0.0`. A etiqueta avulsa `deploy-pages v3.0.2-node.24` foi recusada por ser backport pontual, não major mantido. Tudo o que mudou foram valores de `uses` e comentário de cabeçalho: gatilhos, jobs, permissões, `concurrency`, `runs-on`, `if` e `needs` continuam os do tronco anterior, provado por comparação estrutural do YAML com os `uses` mascarados. Subiram em dois despachos: PR #30 (só `gaspar.yml`, +14/−9) mesclado por squash em `b0a8f19` às 11:54:18Z, e PR #31 (os outros três, 8 `uses`, +19/−8) mesclado por squash em `cc3bb10` às 12:25:41Z; a varredura das quatro fichas em `cc3bb10` não acha nenhuma referência ao runtime aposentado. **Prova em vivo do que rodou:** o `Portao` do PR #31 (run `47103910350`) executou o `portao.yml` já migrado e passou em 1m27s com `Ran 879 tests in 62,347 s`, `OK (skipped=2)` e `TOTAL 7871 1232` (84%), com **0** ocorrências do aviso de descontinuidade num log de 448 linhas — o run do `Portao` no tronco antigo tinha 1; o push do mesclado do PR #30 (run `47100387628`) também saiu com 0 avisos, e o `cache@v5` restaurou a mesma chave criada pelo v4, ou seja, o bump não esfriou o cache. **Prova que ainda não existe:** os dois mesclados geraram **0** execuções de esteira (o `paths` do `gaspar.yml` não cobre os outros três arquivos e o `portao.yml` não tem gatilho de `push`), então as pernas de empacotamento do `gaspar.yml` — `setup-python@v6`, `upload-artifact@v7`, `download-artifact@v8` — só serão conferidas na próxima etiqueta ou num disparo manual, que é frente do Release Builder; o `channel.yml` migrado só roda por disparo, pelo mesmo motivo. **O `canal-monitor.yml` migrado rodou em vivo desde 03/12 20:16Z** (os 11 vermelhos do 404 e os 13 verdes): as execuções agendadas sobre `2615099` (item acima) usam o arquivo do bump, byte a byte — o blob `921e3376` é o mesmo em `cc3bb10`, `2615099` e no tronco `062c2a6`; o log do run `48318958087` (09/12, `success`) registra `Download action repository 'actions/checkout@v5'` e `Run actions/checkout@v5`, com **0** linhas de aviso de descontinuidade do Node 20.
- Atualização real de ponta a ponta (baixar, instalar em silêncio e reabrir): **não concluída**. O roteiro PowerShell foi validado por análise sintática e, em seguida, disparado pelo app no sandbox — sem sucesso, pelos dois defeitos descritos abaixo. O ciclo 1.7.0 → 1.7.1 foi medido em 12/11/2026 como reinstalação manual por cima: versão final 1.7.1, preferências e token preservados, canal consultado no primeiro minuto e desinstalação limpa. O ciclo automático 1.7.1 → 1.7.2 foi medido no mesmo sandbox em 12/11/2026 e **falhou** por dois defeitos do atualizador: a pasta de download não era criada e o processo que instala era encerrado junto com o aplicativo. Os dois foram corrigidos na 1.7.3 e cobertos por teste (o teste novo falha no código antigo com o mesmo `FileNotFoundError` que o app registrou), mas o ciclo automático ainda não foi reexecutado.
- Janela **Celular / SMS**: validada no teste de fumaça com a ponte desligada; o pareamento real depende de um celular Android.
- Botão **Tirar o Gaspar da tela**: validado no teste de fumaça; o mascote some, o botão vira **Trazer o Gaspar de volta** e a simulação e a ponte continuam ativas.
- Envio real de SMS: **não executado** nesta máquina, porque depende de um celular Android pareado e de um chip com crédito. O protocolo foi validado contra o código do app Android em teste automatizado (mesma derivação de chave e mesmo formato de cifra).
- Pacotes 1.7.4: gerados pela esteira nos dois sistemas, com `SHA256SUMS.txt` conferido e publicado na Release 1.7.4 — instalador 31 MB, `.deb` 41 MB e AppImage 30 MB.
- A instalação dos pacotes 1.7.4 em Debian 12 não foi medida nesta versão; a última instalação medida (Debian 12, `.exe` empacotado e AppImage) foi a da 1.6.0, com a mesma receita de build (Inno Setup 6 na máquina de build).
- O arquivo histórico das versões Android 1.2 a 2.0, com APK/AAB e checksums, está no [repositório Gasparzinho](https://github.com/chmulato/caracore-gasparzinho/blob/master/docs/arquivo-de-versoes-android.md). A seção 2.0 está marcada como rascunho; este guia mantém somente o contrato e a integração Python.
- Nenhum APK, keystore ou senha é versionado.
