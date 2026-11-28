# Status atual - PDV Enviar SMS

Documento de acompanhamento do estado da aplicação e da evolução. Atualizado conforme mudanças relevantes.

> **Medido em 28/11/2026 (onda do canal; versionado so na branch de trabalho
> `feat/canal-atualizacao-apk`, sobre o tronco `2480bbd` — sem push, sem etiqueta, sem
> release):** o
> APK passa a **perguntar à loja se existe versão mais nova** e a baixar o pacote
> dela, no mesmo `latest.json` assinado que o computador já lê. Oito classes novas
> (`Ed25519Puro`, `ManifestoDoCanal`, `TransporteDoCanal`, `MemoriaDoCanal`,
> `ClienteDeCanal`, `DescarregaApk`, `PreferenciasDoCanal`, `InstaladorDoApk`), um
> cartão na tela principal e o `AndroidManifest.xml` com **10 permissões** (entra
> `REQUEST_INSTALL_PACKAGES`, só para o botão "Baixar agora" abrir a tela de
> instalação do Android) e um FileProvider que empresta **apenas** `cacheDir/canal`.
> A checagem **nasce desligada** (o `sim` vem do toque) e, desligada, nenhuma conexão
> é aberta. **Executado nesta onda:** o gate oficial do Android saiu verde — `gradlew
> --no-daemon --rerun-tasks test lintDebug assembleDebug` **BUILD SUCCESSFUL em 1m 33s**:
> `testDebugUnitTest` e `testReleaseUnitTest` com **156 testes, 0 falhas, 0 erros,
> 0 pulados** cada variante (16 classes de resultado), lint com **0 erros** (57
> avisos) e APK debug `build\outputs\apk\debug\pdv-sms-enviar-2.0.apk`,
> 2.541.284 B (SHA-256 `cff9677c…7eb36ff`), **28.056 B maior** que o da bancada de
> 28/11. O daemon do Gradle continua sem subir nesta máquina (arquivo de paginado),
> por isso o `--no-daemon`; as duas sondas `javac` (66 arquivos de `src/main/java`
> contra o `android.jar` do SDK 35, `EXITCODE=0`, 111 classes, e os **47 casos do
> canal** em JUnit puro, `OK (47 tests)`) rodam junto como instrumento de bolso.
> **Foi o gate oficial que achou o defeito que a sonda não via:** no `android.jar`
> dos testes do Gradle, `org.json.JSONException` herda de `Exception` (verificado),
> enquanto no frasco puro do cache herda de `RuntimeException` — materializar o
> anúncio de teste estourava em 13 erros de compilação. Corrigido no ajudante
> (`CanalDeTeste.poe`) e reexecutado. Do lado do computador, `python -m unittest
> tests.test_channel tests.test_canal_apk` saiu **24 + 16 verdes** e a ferramenta
> `tools/gaspar_channel.py` ganhou `sign --android-tag android-vX.Y`.
> **Não exercitado:** a faixa na tela, o toque que abre a instalação, o download
> real e o SHA-256 divergente num aparelho de verdade — é bancada #171. O APK desta
> rodada é **debug**: o `latest.json` que está no ar hoje (medido: os dois endereços
> respondem 200 com o anúncio `gaspar 1.7.4 stable`) **não anuncia pacote de
> celular**, só `windows-setup` e `linux-deb`. E há uma limitação estrutural: **o
> aviso só existe a partir deste APK**, então um celular na 1.7 nunca o vê; a
> primeira 2.0 continua entrando por USB ou pela loja.

> **Medido em 20/11/2026 (naquela data a obra estava só na árvore de trabalho; re-medido
> em 28/11/2026: o código entrou no tronco pelo commit `763d010` do PR #12, em
> 2026-11-21, e `763d010` é ancestral de `2480bbd`):** a versão em
> desenvolvimento é a **2.0 (código 9)** e **não está publicada** — o que está no
> ar continua sendo a 1.7 (código 8). Gate local verde: build, **109 testes
> unitários** (12 classes, 0 falhas, 0 erros, 0 pulados) e lint sem erros.
> APK debug `build\outputs\apk\debug\pdv-sms-enviar-2.0.apk`, 2.948.982 B,
> SHA-256 `4fe511ad…59fc2c3`; manifesto medido no APK: versionCode 9, versão
> 2.0, minSdk 24, targetSdk 35, 9 permissões (nenhuma nova em relação à 1.7).
> **Exercitado em emulador Android 13 (API 33), APK 2.0 instalado** — a tela do
> lojista e as duas portas de pareamento: painel inicial sem jargão (Licença,
> Gateway e Backup escondidos atrás de **Mais opções**, que vira **Menos
> opções**), a linha de pareamento mudando de fato ("Nenhum computador está
> ligado a este celular ainda" → "Este celular atende: HUB" → "Este celular
> atende: PDV e HUB"), o par de chaves **por programa** gravado em sítios
> separados (`gateway_shared_secret_pdv` e `gateway_shared_secret_hub`) e o
> campo da chave mostrando a chave do programa escolhido no botão de opção,
> serviço de rede iniciado com a porta TCP 49998 escutando, os pedidos de
> permissão de SMS e de notificações **um depois do outro** em instalação nova,
> e o painel do e-mail: recusa ligar sem dados, gravação dos servidores e da
> caixa, senha do aplicativo guardada no Keystore (o campo volta mascarado e
> vazio, e a senha **sobrevive à reinstalação do APK**), "Testar agora"
> respondendo "Não consegui entrar na caixa de entrada
> (imap.exemplo.invalid:993)…" **sem mandar nada ao rádio**, aviso em
> primeiro plano "Gaspar está escutando o computador / Pedidos por e-mail:
> ligado", o laço da ponte tentando de novo com espera dobrada (duas tentativas
> a 60 s de intervalo, nenhuma mensagem enviada) e o desligar tirando o serviço
> da lista.
> Ficam **não exercitados** nesta versão: caixa de e-mail real (o teste foi
> contra endereço que não existe, de propósito), envio real de SMS com chip,
> biometria de digital, notificação com a tela bloqueada, QR lido pela câmera e
> o lado do computador (a ponte de e-mail do Gaspar está escrita e testada com
> dublês, mas nada na configuração do computador a escolhe, então nenhum pedido
> real sai dele para a caixa; `confirmar_operacao` também não é enviado).
>
> **Medido em 15/11/2026:** a **1.7 (código 8)** está **publicada** na
> [Release Android 1.7](https://github.com/chmulato/caracore-mascote/releases/tag/android-v1.7):
> APK assinado de 2.094.869 B (SHA-256 `aa67eba6…602a`) e AAB de 1.909.267 B
> (SHA-256 `006a41ce…cc4`), conferidos pelo `apksigner`, com as somas do
> `SHA256SUMS.txt` e baixados da release sem autenticação. O certificado é o
> mesmo da 1.6, e o APK assinado foi instalado por cima do 1.6 publicado no
> emulador (código 7 → 8, alvo 27 → 35).
> Gate local verde: build, 27 testes unitários (10 de confirmação, 3 de QR de
> Wi‑Fi, 8 da licença e 6 do token de backup) e lint sem erros. APK debug
> `build\outputs\apk\debug\pdv-sms-enviar-1.7.apk`, 2.456.228 B, SHA-256
> `249244a5…99673a`; manifesto medido no APK: versionCode 8, versão 1.7,
> targetSdk 35 e 9 permissões (sem `RECEIVE_SMS`, sem
> `REQUEST_IGNORE_BATTERY_OPTIMIZATIONS`, sem `USE_FULL_SCREEN_INTENT`).
> **Exercitado em emulador Android 13 (API 33)**: instalação e abertura, licença
> digitada (chave inválida recusada; chave válida → "Licença Premium Ativa"),
> pedido de permissão de SMS seguido do de notificações **um depois do outro**,
> aviso de backup aceito com o token certo e ignorado com token errado ou sem
> token, pedido de confirmação chegando só como aviso e abrindo a tela ao toque
> (sem abrir sozinho e sem abrir por cima da tela bloqueada), botão de bateria
> abrindo a lista do sistema (app não isento) e versão "1.7" no painel.
> O envio de SMS, a biometria de digital, a notificação com a tela bloqueada, o
> QR lido pela câmera e o lado do computador seguem **não exercitados**.

---

## Propósito

Celular de envio do PDV pela ponte local do Gaspar. O app escuta a rede Wi-Fi
(`GatewayListenerService`), recebe o pedido **cifrado de ponta a ponta**, abre
com a chave privada que só ele tem, dispara o SMS pelo chip e devolve o
comprovante ao Gaspar. O acionamento por intent/ADB foi encerrado: a activity de
envio não é exportada e exige permissão interna de assinatura.

O mesmo celular também guarda a senha do Wi‑Fi da loja e serve como
**confirmação de operações sensíveis** do PDV (desconto, cancelamento e sangria),
com digital, rosto ou senha do aparelho.

A partir da 2.0 o celular tem **duas portas** para escutar o computador — a rede
Wi‑Fi da loja e a **caixa de e-mail da loja** (quando o celular está no 4G, em
casa, ou fora da rede) — e atende **dois programas**, o PDV e o Hub, cada um com
a sua chave. As duas portas entram pelo mesmo portão de regras, e o aviso do
rádio volta pelo caminho por onde o pedido chegou — regra que fica escrita na
trilha do pedido (`TrilhaDoPedido`), não na boa vontade de quem atende.

---

## Funcionalidades atuais

- **Pareamento por QR**: `ScanSetupActivity` lê o código do Gaspar, aplica IP,
  porta, segredo e licença, cria o par de chaves EC P-256 e manda o diagnóstico
  com a chave pública (`SetupDiagnosticHelper`).
- **Envelope de ponta a ponta**: `E2ECrypto` (ECDH P-256, HKDF-SHA256,
  AES-256-GCM, chave privada protegida pelo Android Keystore) e `E2EKeySender`
  (publica a chave em `POST /api/mobile/key` quando o celular já está pareado).
- **Envio**: `GatewayListenerService` (UDP 49999 para descoberta, TCP 49998 para
  comando) decifra o envelope, valida número/mensagem, respeita o switch do app,
  o limite diário de 300 SMS, o `id` repetido e a sequência, e chama o
  `SmsManager`.
- **Comprovante**: `SmsStatusReceiver` devolve "aceito" e "entregue" e
  `SmsReceiptSender` envia ao Gaspar cifrado com o segredo do pareamento.
- **Ponte de e-mail** (`EmailBridge` + `ImapClient`/`SmtpClient` +
  `EmailPonteServico`): para a loja funcionar quando o celular sai da rede do
  Wi‑Fi (4G, casa). O computador escreve o pedido cifrado na caixa de e-mail da
  loja e o celular lê de lá a cada 30 s, em qualquer rede; o pedido entra pelo
  **mesmo portão** do pedido do Wi‑Fi (`EmailDespacho` → `SmsDispatch`): mesma
  licença, mesmo teto de 300 SMS do dia, mesma conferência de repetição. O
  aviso do rádio volta cifrado para o mesmo servidor de saída e fica em fila no
  aparelho até o computador responder (`EmailMemoria`, teto de 200). Nada é
  lido fora da caixa que o dono indicar, a senha do aplicativo mora no Android
  Keystore e o serviço é de primeiro plano, reaberto pelo `BootReceiver`.
- **Uma chave por programa** (`PareamentoPorOrigem`): o celular guarda o
  segredo do PDV e o do Hub em sítios separados (`gateway_shared_secret_pdv` /
  `_hub`), abertos um a um — a chave que abre o recado é a autora, e a origem
  declarada dentro do pedido ainda tem de bater com ela. O pareamento antigo,
  de chave única, continua aceito (limitação declarada: nesse caso a origem é
  a que o comando diz). A mesma chave vale para as duas portas, Wi‑Fi e e-mail,
  então parear uma vez não cria duas verdades.
- **Painel Wi‑Fi da loja** (`WifiActivity`): guarda nome e senha da rede da loja
  cifrados por chave do Android Keystore (`WifiCredentialStore`); mostra e copia
  a senha somente depois da confirmação do dono (digital/rosto ou PIN do
  aparelho, `DeviceAuth` + `androidx.biometric`); a senha na tela some em 30 s e
  a cópia em 60 s; gera QR no formato `WIFI:` (`WifiQr`) para outro aparelho
  entrar; testa se o computador do PDV responde (TCP no host/porta do
  pareamento). Não altera o roteador.
- **Confirmação no celular** (`ConfirmationActivity`): o comando
  `confirmar_operacao` na porta 49998 aceita desconto, cancelamento e sangria
  (`ConfirmationRequest`), com prazo de 30 a 900 s, valor até R$ 100.000,00 e
  identificador único (anti-repetição em `ConfirmationStore`); mostra um aviso
  de alta prioridade **sem abrir a tela sozinho** (`ConfirmationNotifier`, sem
  `fullscreenIntent`) e a tela abre quando o dono toca no aviso; aprova com
  biometria/PIN e nega com confirmação; registra histórico no aparelho; devolve
  a decisão cifrada em `POST /api/mobile/confirmacao`
  (`ConfirmationResponder`), com reenvio automático quando o computador volta a
  responder. O switch "Receber pedidos de confirmação" liga/desliga o recurso; o
  botão **Pedido de teste** exercita a tela sem o computador.
- **Atualização do app pelo canal oficial** (`ClienteDeCanal` + `ManifestoDoCanal` +
  `MemoriaDoCanal` + `DescarregaApk` + `InstaladorDoApk`): o celular pergunta à loja,
  de tempos em tempos, se saiu versão mais nova deste app. O pedido leva só
  `app`, `channel` e o `version_code` instalado — nenhum dado da loja, nenhum número
  de telefone. O endereço é o mesmo do computador
  (`api.caracore.com.br/releases/gaspar/latest.json`, com `gaspar.caracore.com.br`
  como reserva), o pacote é o `assets["android-apk"]` do **mesmo manifesto assinado**
  e a assinatura Ed25519 é conferida em Java puro (`Ed25519Puro`) contra a chave
  pinada, porque o `minSdk 24` é anterior à API `Signature("Ed25519")`. Cadência de
  6 h com piso de 30 min mesmo para o botão, consulta em linha própria (a tela nunca
  espera), cache do envelope cru re-conferido na leitura e **nenhum popup**: sem
  resposta, assinatura que não fecha ou anúncio recusado, o aviso fica como estava e
  o motivo vai para o log (`config_canal_recusado`). A checagem nasce **desligada** e
  só liga por escolha na tela. **Baixar agora** desce para `cacheDir/canal`, cobra o
  SHA-256 assinado e o `size` anunciado, apaga o arquivo se divergir e só então abre a
  tela de instalação do Android; nada instala sozinho. **Depois** esconde o aviso e
  não lembra daquela versão (exceto se ela for marcada como obrigatória).
- Painel de controle (launcher): `ConfigActivity` com cabeçalho do mascote
  Gaspar e verde da marca, texto em linguagem simples, a linha de quem está
  pareado ("Este celular atende: PDV e HUB", sem nunca mostrar a chave), switch
  para ativar/pausar o envio, cartões de **Wi‑Fi da loja**, de **pedidos por
  e-mail** e de **confirmação pelo celular** e, escondidos atrás de
  **Mais opções**, o que só quem configura mexe: status da licença
  (vermelho/verde) com campo para digitar a chave e botão "Salvar chave",
  "Verificar Conexão USB", o gateway com o par de botões PDV/Hub para a chave de
  pareamento e o QR, e o cartão de backup do banco de dados com o token. A tela
  principal não tem jargão.
- Licença Premium **digitada no painel**: a chave é colada ou digitada no campo
  e salva pelo botão; `LicenseSms.chaveDe` normaliza e confere o formato
  CC-AAAAmm-{hex8} e `isLicencaValida()` exige mês atual ou futuro. O app **não
  lê mais SMS** e a permissão `RECEIVE_SMS` foi removida; o receptor de SMS de
  licença (`SMSReceiver`) também. Quem já tinha licença salva continua com ela.
  O pareamento por QR continua podendo levar a chave.
- **Aviso de backup protegido por token**: `BackupUpdateReceiver` só grava
  `last_backup_timestamp`/`last_backup_status` quando o aviso chega
  **endereçado ao app** (`-p br.com.caracore.pdv.sms`) e traz o token mostrado no
  painel (`BackupToken`, 32 caracteres hexadecimais, comparado com
  `MessageDigest.isEqual`). Token errado ou ausente não grava nada.
- Exposição para o PDV: `LicencaContentProvider` (authority
  `br.com.caracore.pdv.sms.licenca`) com `hardware_id` (ANDROID_ID), `chave`,
  `valida` e `mes_ano`. Protegido por `readPermission` de assinatura
  (`SMS_INTERNAL`) — só app assinado com a mesma chave lê, e o
  `adb shell content query` deixa de responder. O PDV 4.1.0 não consulta o
  provedor; o plano dele vem de `LicencaPro`.
- **Sem acionamento externo**: `SendSmsActivity` é interna (`exported=false` +
  permissão de assinatura) e o serviço de rede não é exportado. `WifiActivity` e
  `ConfirmationActivity` também não são exportadas.
- Permissões: SEND_SMS (envio), INTERNET, CAMERA (QR), FOREGROUND_SERVICE,
  FOREGROUND_SERVICE_REMOTE_MESSAGING, POST_NOTIFICATIONS (pedida no Android 13+,
  uma caixa por vez, depois da de SMS), RECEIVE_BOOT_COMPLETED, USE_BIOMETRIC,
  USE_FINGERPRINT e REQUEST_INSTALL_PACKAGES (só para o botão "Baixar agora" poder
  abrir a tela de instalação do Android — o app nunca instala sozinho). **Não** pede
  isenção de bateria e **não** usa aviso de tela cheia.
- Tratamento de exceções: `PdvSmsLogger` (tag PdvSms), `ErrorReporter`,
  `AppExceptionHandler`; exceções de domínio em `SmsSendException`,
  `SmsPermissionException`, `SmsDisabledException`, `SmsValidationException` e
  `PdvSmsException`.
- Ícone: mascote Gaspar em `mipmap-*` (legado, redondo e adaptativo) e skin
  clara com verde da marca (`AppTheme`). Label: "CaraCore PDV - Envio SMS".
- Build: Gradle (AGP 8.7.3, Gradle 8.9), saída em `build\`; `config.bat` procura
  JDK 17+; `build.bat` aceita debug, `release`, `bundle`/`aab`, `clean`;
  `instalar-gradle-wrapper.bat` monta o wrapper a partir do Gradle 8.9.
- Instalação: `publicar-celular.bat`. Verificação: `verificar-app.bat`
  (dispositivo, app e SEND_SMS; o teste de envio é feito no Gaspar). Assinatura:
  `criar-keystore.bat`, `verificar-keystore.bat`, `recriar-keystore.bat`.

---

## Pilha técnica

- Android: minSdk 24, targetSdk 35, compileSdk 35. Versão 2.0 (código 9) na
  árvore; a 1.7 (código 8) é a publicada.
- Java 8 (source/target). JDK 17 para o build (AGP 8.7.3).
- Gradle 8.9, Android Gradle Plugin 8.7.3.
- Janela normal (não ocupa as bordas da tela) mesmo com alvo 35
  (`tools:targetApi="35"` no tema).
- Dependências: `androidx.core:core:1.6.0`,
  `androidx.biometric:biometric:1.1.0`,
  `com.journeyapps:zxing-android-embedded:4.3.0`, `junit:junit:4.13.2` (teste) e
  `org.json:json:20240303` (só teste: o `android.jar` dos testes traz esqueletos
  que estouram, e a leitura do envelope da ponte precisa do `org.json` de
  verdade). Nenhuma biblioteca entra no APK que não entrasse na 1.7, e nada de
  Play Services/Firebase.
- Declara que precisa de telefonia (`android.hardware.telephony`,
  `required=true`), então aparelhos sem chip não veem o app nas lojas.
- Atividades: `ConfigActivity` (MAIN/LAUNCHER), `WifiActivity`, `EmailActivity`
  (painel da ponte de e-mail), `ConfirmationActivity`, `ScanSetupActivity` (QR),
  `SendSmsActivity` (interna, não exportada). `PdvSmsApp` como Application.
- Componentes: `GatewayListenerService` (UDP 49999 + TCP 49998),
  `EmailPonteServico` (IMAP/SMTP em primeiro plano, 30 s com dobra até 300 s),
  `SmsStatusReceiver` (aceito/entregue), `BootReceiver`,
  `BackupUpdateReceiver`, `LicencaContentProvider` (autoridade
  `br.com.caracore.pdv.sms.licenca`) e o `FileProvider` do canal (autoridade
  `br.com.caracore.pdv.sms.canal.fileprovider`, que empresta **só** a pasta
  `cacheDir/canal` via `res/xml/file_paths.xml`).
- Criptografia: `GatewayCrypto` (canal AES-GCM com o segredo do pareamento),
  `PareamentoPorOrigem` (uma chave por programa, PDV e HUB, com o pareamento
  único antigo ainda aceito), `E2ECrypto` (envelope por pedido),
  `WifiCredentialStore` e `EmailKeystore` (AES-GCM com chave do Android Keystore
  para a senha do Wi‑Fi e para a senha do aplicativo), `Ed25519Puro` +
  `ManifestoDoCanal` (assinatura do manifesto verificada em Java puro contra a
  chave pública pinada em `ClienteDeCanal`, porque o `minSdk 24` não tem
  `Signature("Ed25519")`).
- Permissões (10): SEND_SMS, INTERNET, CAMERA, FOREGROUND_SERVICE,
  FOREGROUND_SERVICE_REMOTE_MESSAGING, POST_NOTIFICATIONS,
  RECEIVE_BOOT_COMPLETED, USE_BIOMETRIC, USE_FINGERPRINT e
  REQUEST_INSTALL_PACKAGES (desde a onda do canal — abre a tela de instalação do
  Android, nunca instala sozinha).

---

## Build e implantação

- Desenvolvimento: `build.bat` (debug), `build.bat release` (com keystore.properties). `build.bat bundle` ou `build.bat aab` (AAB para Play Store). `build.bat clean` para limpar e evitar AccessDenied em .dex. Combinações: `build.bat clean release`, `build.bat clean bundle`.
- APK debug: `build\outputs\apk\debug\pdv-sms-enviar-2.0.apk`. APK release: `build\outputs\apk\release\pdv-sms-enviar-2.0-release.apk`. O nome acompanha a
  `versionName`, então o pacote da 1.7 publicada continua com o nome antigo. AAB: `build\outputs\bundle\release\pdv-sms-enviar-release.aab`.
- Instalação em dispositivo: `publicar-celular.bat`. Requer ANDROID_HOME, adb, dispositivo em state=device, API >= 24. Na primeira execução, aceitar as permissões de SMS e, no Android 13+, as de notificações.
- Assinatura release e AAB: `criar-keystore.bat` gera `pdv-sms-release.keystore` e alias `pdv-sms`. `keystore.properties` (storeFile, storePassword, keyAlias, keyPassword). `verificar-keystore.bat` valida a senha com keytool -list. `recriar-keystore.bat` renomeia o keystore antigo para .bak e chama `criar-keystore.bat`; usar apenas para app novo, não para atualização na loja.
- Android SDK: `sdkmanager "platform-tools" "platforms;android-35" "build-tools;35.0.0"`.

---

## Limitações conhecidas

- **O aviso não alcança quem ainda está na 1.7 (ovo-e-galinha):** a checagem do
  canal nasce neste APK, então um celular na 1.7 nunca vê o aviso de que existe
  uma 2.0. A primeira entrada na 2.0 continua sendo manual — USB, ou baixando o
  pacote da release e instalando. Só a partir da 2.0 instalada o celular passa a
  se atualizar sozinho pelo canal.
- **Canal do celular nunca visto num aparelho:** a faixa, o toque que abre a
  tela de instalação do Android, o download real e o SHA-256 divergente estão
  escritos, passaram no gate oficial (156 testes, lint sem erros) e na sonda JUnit,
  mas **nenhum deles foi exercitado num celular de verdade** — é bancada #171. E o
  canal só responde depois de a ferramenta assinar com `--android-tag`: sem isso o
  `latest.json` não anuncia pacote de celular, e o app trata a ausência como
  "novidade nenhuma", não como erro.
- **O APK desta rodada é debug:** o `assembleDebug` não assina com a chave oficial,
  então o pacote que a sonda produziu (2.541.284 B, SHA-256 `cff9677c…7eb36ff`)
  **não pode entrar no canal** — um APK assinado com chave de teste não instala por
  cima do publicado e não serve de fonte para o `sha256` anunciado. O pacote que o
  manifesto há de anunciar sai da esteira com a chave do dono (custódia em aberto).
- **Medido em emulador, não em celular real**: a 1.7 foi exercitada em emulador
  Android 13 (licença digitada, permissões, aviso de backup com token,
  confirmação só ao toque e painel) e verificada por compilação, 27 testes
  unitários, lint e inspeção do APK. Ficam pendentes de aparelho físico: envio
  real de SMS com chip, biometria de digital, notificação com a tela bloqueada e
  leitura do QR pela câmera.
- **Ponte de e-mail provada contra caixa que não existe**: a tela, o serviço em
  segundo plano, a dobra de espera, a senha no Keystore, a recusa de ligar sem
  dados e o botão "Testar agora" foram exercitados no emulador com host
  propositadamente inválido (`imap.exemplo.invalid` / `smtp.exemplo.invalid`).
  Nenhuma caixa real foi aberta e nenhum recado de provedor de verdade foi lido.
  Os dois lados combinam no papel (o mesmo marcador de assunto `GASPAR` e o
  mesmo envelope cifrado), mas isso é leitura de código: **nunca um recado
  atravessou uma caixa real entre o computador e o celular**. TLS do provedor,
  senha de app, tempo de resposta e limites da caixa seguem por conhecer.
- **O QR de pareamento não carrega a origem**: o código que o computador gera
  traz uma chave só, sem dizer se é do PDV ou do Hub. A separação por origem no
  celular depende de quem configura digitar as duas chaves em **Mais opções**.
  Enquanto o QR for a porta de entrada, a chave única (que atende as duas
  origens) continua sendo o caminho mais curto — e é ela que o pareamento antigo
  já tem.
- **Do lado do computador a escolha passou a existir no arquivo, não na tela.** Até a Onda B5, `smtp_email` e `android_lan` existiam com testes e o `TransportRegistry` sabia ligar cada origem a um motorista, mas ele nasce vazio e nada fora do pacote `gaspar/messaging` o construía: o `state_path` da ponte vinha vazio de fábrica e `MessagingService` não era iniciado por nada do app do mascote. **Corrigido em 2026-11-21 (Onda B6-A):** `gaspar/messaging/transports/factory.py` monta o motorista que o `messaging.json` escolher por origem (`transports`), com os ajustes do motorista em `transport_settings`; sem `state_path` no bloco, o estado da ponte de e-mail vai para `<pasta de dados>/bridge-smtp.state`; e `gaspar/app.py` lê o arquivo e liga a barra quando `enabled: true`. Continua valendo desta nota: o segredo de pareamento não migra sozinho do `sms_config.json` da 1.7, o Gaspar/PDV ainda não envia `confirmar_operacao` nem recebe `/api/mobile/confirmacao`, e enquanto o QR for a porta de entrada a chave única (que atende as duas origens) continua sendo o caminho mais curto. **Deixou de valer nesta parte:** «nenhuma tela faz isso ainda» — desde a **Onda B6-6 (21/11/2026)** a aba **Celular / SMS** do mascote tem o seletor por origem, a janela que sela a senha com o cofre da fila e o botão **Testar acesso**; o lojista não precisa mais editar `messaging.json` (ver «A tela do lojista — Onda B6-6» no guia técnico). Enquanto isso, a confirmação pratica só o fluxo local pelo botão **Pedido de teste**; o teste de ligação do painel Wi‑Fi só mede alcance TCP até o endereço do pareamento. Regra de convivência gravada: com o motor 2.0 ligado e uma origem em `android_lan`, a ponte 1.7 cede o celular — ver «Convivência com o motor 2.0 (a porta 49998)» no [guia técnico](../manual-tecnico/tecnico.md).
- **PDV precisa mandar o token do backup**: o aviso de backup da 1.7 só é
  aceito quando chega endereçado ao app (`-p br.com.caracore.pdv.sms`) e com o
  token do painel. Um PDV antigo continua funcionando com a 1.6 publicada, mas
  na 1.7 o aviso dele é recusado até o PDV ser atualizado (projeto separado,
  `AdbSmsProvider.sendBackupUpdateBroadcast`).
- **Proteção da senha do Wi‑Fi**: o texto fica cifrado por chave do Keystore, e o
  app só a devolve depois da confirmação do dono (`senha(context, true)`), mas a
  trava é de tela: um aparelho sem PIN/senha/biometria não é aceito para revelar
  a senha. Não há vínculo de hardware exigindo autenticação a cada leitura.
- AccessDenied em .dex no Windows: em alguns ambientes (antivírus, IDE) o erro pode ocorrer. Mitigações: `build.bat clean`, fechar o Android Studio, `--max-workers=1`, `org.gradle.workers.max=1`. Como último recurso, o administrador da máquina libera a pasta do projeto no painel do antivírus; o repositório não traz script que altere o antivírus.
- Envio depende de chip/SIM e permissão SEND_SMS. O switch **App ativo** é
  checado no serviço de rede; pedido com o app pausado é recusado com aviso.
- Sem o Gaspar pareado e com chave registrada, o celular não recebe pedido: o
  Gaspar recusa enfileirar (`e2e_required`).
- Play Protect pode bloquear instalação via adb (INSTALL_FAILED_VERIFICATION_FAILURE). Contornar: desativar temporariamente ou instalar o APK manualmente.
- Sem ofuscação nem minify no release (minifyEnabled false).
- `allowBackup="false"` no manifest: as preferências não vão para o backup do
  Google. A chave privada do envelope fica presa ao Keystore e não funciona em
  outro aparelho; o segredo do pareamento deve ser trocado pareando de novo.

---

## Possível evolução

- Implementar no Gaspar/PDV o envio de `confirmar_operacao` e a rota
  `/api/mobile/confirmacao`, com prazo e trilha de auditoria no computador, e o
  envio do token no aviso de backup.
- Testar em aparelho real: biometria, PIN, SMS com chip, QR lido por outro
  celular, notificação com tela bloqueada e reenvio da decisão com o PC
  desligado.
- Logs opcionais em arquivo (sem número nem texto) para diagnóstico em campo.
- Ofuscação/minify no release e testes instrumentados (AndroidJUnitRunner) para
  o envelope e o fluxo de envio.
- Publicação em loja, se houver, ajustando o que a política exigir.

---

## Histórico de alterações (resumo)

- **2.0 (código 9, em desenvolvimento — NÃO publicada):** o celular passa a
  escutar o computador por duas portas. **Ponte de e-mail**
  (`EmailBridge` + `ImapClient`/`SmtpClient` + `EmailPonteServico`): a loja
  funciona com o celular fora do Wi‑Fi, o pedido entra pelo mesmo portão do
  pedido do Wi‑Fi (`EmailDespacho` → `SmsDispatch`) com a mesma licença, o mesmo
  teto de 300 SMS e a mesma conferência de repetição, e o aviso do rádio volta
  cifrado e fica em fila no aparelho (`EmailMemoria`, teto de 200). **Uma chave
  por programa** (`PareamentoPorOrigem`): o segredo do PDV e o do Hub em sítios
  separados, abertos um a um, com a origem declarada conferida contra a chave que
  abriu; o pareamento antigo de chave única continua aceito. **Senha do
  aplicativo no Android Keystore** (`EmailKeystore`), sobrevivendo à
  reinstalação do APK, e **tela do lojista sem jargão**: o painel conta o que o
  celular está fazendo em linguagem de loja, esconde licença/gateway/backup
  atrás de **Mais opções** e tem em "Testar agora" uma prova de ligação que abre
  a caixa, fala com a saída e fecha sem ler recado nenhum nem mandar nada ao
  rádio. Nenhuma biblioteca nova no APK (Java 8 puro, sem Play Services/
  Firebase; só os testes ganharam `org.json`), nenhuma permissão nova. Gate
  local: build, **109 testes unitários** (12 classes, 0 falhas) e lint verdes;
  APK debug 2.948.982 B (SHA-256
  `4fe511ad…59fc2c3`) exercitado em emulador Android 13. Naquela data nada era
  versionado; **re-medido em 28/11/2026:** o código está no tronco desde `763d010`
  (PR #12, 2026-11-21), e continuam sem existir etiqueta da 2.0 — `git tag -l` dá 12
  nomes, nenhum com `2.0`, e a mais nova de celular é `android-v1.7` (código 8) —
  nem release da 2.0: a etiqueta e a publicação esperam a bancada e a palavra do dono.
- **Onda do canal de atualização (28/11/2026, sobre a 2.0 da nota acima, commit local na
  branch de trabalho e nada enviado ao remoto):** o celular passa a consultar a loja e a baixar o pacote da versão
  mais nova pelo mesmo `latest.json` assinado do computador, com aviso na tela
  que não bloqueia nada e entrega da instalação ao Android depois de conferir o
  SHA-256. São **oito classes novas** e a lista de permissões foi de **9 para 10**
  (entra `REQUEST_INSTALL_PACKAGES`); o `AndroidManifest.xml` ganhou um
  `FileProvider` que só empresta `cacheDir/canal`. A suíte passou de **109 para
  156 testes** (16 classes) e o gate oficial rodou: **156 verdes** em cada variante,
  **lint sem erros** e APK debug 2.541.284 B (SHA-256 `cff9677c…7eb36ff`), com
  `gradlew --no-daemon` porque o daemon não hospeda nesta máquina. Nada exercitado
  em aparelho, nenhuma etiqueta, nenhuma release: a publicação espera a bancada
  #171 e a palavra do dono. O pacote anunciado no `latest.json` continua sendo só
  o do computador até a ferramenta assinar com `--android-tag`.

- **1.7 (código 8, publicada em 15/11/2026):** licença digitada
  no painel em vez de lida por SMS (permissão e receptor de SMS removidos);
  isenção de bateria deixada de pedir (o botão abre a lista do sistema); aviso
  de backup só aceito com token e endereçado ao app; confirmação de operações
  chegando só como aviso e abrindo a tela ao toque (sem tela cheia por cima do
  bloqueio); alvo Android atualizado para 35 (AGP 8.7.3, Gradle 8.9, JDK 17).
  Corrigido no caminho: os pedidos de permissão de SMS e de notificações
  concorriam, e o Android 13 descartava o segundo — agora são sequenciais. Gate
  local: build, 27 testes unitários (10 de confirmação, 3 de QR de Wi‑Fi,
  8 da licença e 6 do token de backup) e lint verdes; APK debug 2.456.228 B
  (SHA-256 `249244a5…99673a`) provado em emulador Android 13. APK assinado
  (2.094.869 B, SHA-256 `aa67eba6…602a`) e AAB (1.909.267 B, SHA-256
  `006a41ce…cc4`) publicados na Release Android 1.7; o APK assinado instalou
  por cima do 1.6 publicado e abriu com "Versão 1.7".

- **1.6 (código 7, publicado em 13/11/2026):** ícone do mascote
  Gaspar (legado, redondo e adaptativo) e skin clara com verde da marca; painel
  Wi‑Fi da loja com senha cifrada no Keystore, revelação/cópia/QR protegidos por
  digital ou PIN e teste de ligação com o computador; confirmação de desconto,
  cancelamento e sangria no celular, com prazo, anti-repetição, histórico,
  notificação de tela cheia e devolução cifrada da decisão. Gate local: build,
  21 testes e lint verdes; APK debug medido e exercitado em emulador Android 13,
  que apontou e já corrigiu dois acabamentos: valor em pt‑BR (R$ 15,00) e
  registro do método efetivo de aprovação no histórico (PIN × biometria). APK
  assinado (2.099.052 B, SHA-256 `76acbc6b…7ad1`) e AAB (1.915.879 B, SHA-256
  `b2a9b4e3…c89a`) publicados na Release Android 1.6; o APK de release instalou
  por cima do 1.5 e repetiu a aprovação por PIN.

- **1.5 (código 6, publicado):** trava do provedor de licença. O
  `LicencaContentProvider` passa a exigir a permissão de assinatura
  `SMS_INTERNAL` (`readPermission`), então nem o `adb shell content query` lê os
  dados. APK e AAB assinados pela esteira na
  [Release Android 1.5](https://github.com/chmulato/caracore-mascote/releases/tag/android-v1.5),
  com o mesmo certificado do 1.4, então instala por cima. O 1.4, também
  publicado, ficou com o provedor exportado e sem permissão de leitura.

- **1.4 (código 5, publicado):** filtro do SMS de licença
  corrigido. Antes o número oficial nunca era preenchido, então qualquer SMS com
  o prefixo gravava a chave; agora `LicenseSms` recusa tudo enquanto o número não
  for salvo no painel, confere o remetente e exige o formato da chave.
  `ConfigActivity` ganhou o campo "Número que envia a licença". Primeiros testes
  automatizados do app (`LicenseSmsTest`, 8 casos, JUnit 4).

- **Ponte com o Gaspar + ponta a ponta (versão em desenvolvimento):**
  `GatewayListenerService` (UDP/TCP), `GatewayCrypto`, `E2ECrypto`,
  `E2EKeySender`, `SmsReceiptSender`, `ScanSetupActivity`, `SetupPayload`,
  `SetupDiagnosticHelper`, `SmsStatusReceiver`, `BootReceiver`; `SendSmsActivity`
  deixou de ser exportada e exige permissão de assinatura; limite de 300 SMS por
  dia no aparelho; logs sem número nem texto. Guia em
  [README-PDV-SMS.md](README-PDV-SMS.md); termo em
  [wiki.caracore.com.br/gaspar/privacidade.html](https://wiki.caracore.com.br/gaspar/privacidade.html).

- Alinhamento com CaraCore-PDV (v1.1): marca "CaraCore PDV - Envio SMS"; descrição "o que faz" em linguagem de operação sem internet; cores do header em verde (#059669) alinhadas ao portal; README e STATUS referem Enlace de Contingência; strings e comentários em pt-BR.
- Licença Premium: `SMSReceiver` (CC-LICENSE/CARACORE-KEY, filtro por número oficial), `SmsPreferences` (chave, número oficial, `isLicencaValida()`), `LicencaContentProvider` (hardware_id, chave, valida, mes_ano). `ConfigActivity`: status da licença (vermelho/verde), botão "Verificar Conexão USB". Permissões RECEIVE_SMS e SEND_SMS no Manifest e em runtime.
- Build em `build\` no projeto; `gradle.properties` e `-Dorg.gradle.vfs.watch=false` para reduzir AccessDenied. A pasta do projeto já cobre `build\`.
- `config.bat`: detecção de JDK 11+ (Java, Adoptium, Microsoft, Corretto) e fallback para JDK 8 com aviso.
- `ConfigActivity` como launcher com painel "CaraCore PDV - Envio SMS"; `SendSmsActivity` para intent de envio; `PdvSmsLogger`, `ErrorReporter`, `AppExceptionHandler`; exceções de domínio; ícone padrão; `SmsPreferences` para ativo/pausado.
- `build.bat`: suporte a `bundle` e `aab` (AAB para Play Store), `clean release`, `clean bundle`; correção de erro "foi inesperado neste momento" no CMD (ajustes em echo e em textos com parênteses dentro de blocos if). AAB renomeado para `pdv-sms-enviar-release.aab` em `build\outputs\bundle\release\`.
- Scripts de keystore: `verificar-keystore.bat` (valida senha com keytool -list); `recriar-keystore.bat` (backup do keystore e criação de novo).
- `BackupUpdateReceiver` no Manifest (intent BACKUP_UPDATE).
- Remoção de `android.enableR8` do `gradle.properties` global do Gradle (AGP 7+ tornou a opção obsoleta; R8 é o padrão).
