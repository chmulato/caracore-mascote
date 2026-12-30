# Registro de bancada #171 — medido em 28/11/2026, tronco `734909e`

Snapshot datado. Nada aqui e estado permanente: quem religar o Gaspar re-mede. As linhas
sem aparelho foram medidas nesta estacao, em pasta de passagem; as linhas de aparelho e
de caixa Gmail estao marcadas como nao medidas, com a acao que falta.

> **Abrir assim, na proxima execucao da #171:** comecar pela secao
> «Alerta de abertura — o que falta fechar (gravado em 28/11/2026)», no fim deste
> arquivo, e anunciar ao dono os itens abertos **antes** de qualquer outra acao.
> Atualizado em 28/11/2026 15:53Z, depois do merge do PR #20: os itens abertos para anunciar
> sao **aparelho fisico (moto g(50) 5G), caixa Gmail com senha de app, #179 e #161** —
> #190 e #191 estao fechados no tronco `2480bbd`.

## Ambiente da medicao

- Estacao: Windows 10.0.26300, repo `D:\onedrive\dev\caracore-mascote`.
- Refs no momento da medicao: HEAD local `1188702` (ahead 1, behind 2) e `origin/master` `734909e`.
  `git status --short` vazio antes e depois de tudo; nenhuma linha rastreada foi tocada.
- `adb devices -l` (SDK em `C:\Users\chmul\AppData\Local\Android\Sdk\platform-tools`): **lista
  vazia**, conferido duas vezes (11:2x e 11:38). Nenhum aparelho fisico na USB nesta sessao.
- Base real `%APPDATA%\CaraCore\Gaspar` (somente leitura, sha256 truncado):
  `cycle_log.txt=97d3b62cee6a`, `sms_config.json=060c8dd1a4fb`, `update.json=beeb33bb0b0d`
  — **identicos antes e depois** de cada sonda.
- Toda execucao usou `GASPAR_HOME` em `C:\Users\chmul\AppData\Local\Temp\gaspar-*`.
- Census de porta pelo `netstat -ano` (a lista autoritativa), nao por tentativa de conexao.

## Linha 1 — Padrao de fabrica (medida hoje): PASSA com duas ressalvas de texto

Perfil limpo em pasta de passagem, sequencia identica ao boot do painel
(`gaspar/app.py:842-848`: `load_messaging_config()` → se `enabled`, `_start_messaging()`):

| o que se mediu | resultado |
|---|---|
| `messaging.json` existe num perfil limpo? | **nao** (`default_config_path().exists() == False`) |
| valores efetivos sem arquivo | `enabled=False`, `host=127.0.0.1`, `porta=8767`, `transports={}`, `require_signed_requests=True` |
| arquivos apos `load_config()` | pasta vazia |
| arquivos apos `MessagingService.from_config()` | `messaging-vault.key`, `messaging.db`, `messaging.db-shm`, `messaging.db-wal` |
| `montar_meios()` com o motor desligado | `[]` (nenhum motorista montado) |
| portas 49998 / 49999 / 8766 / 8767 | **nenhuma** no netstat antes, com o servico montado, nem depois de `close()` |

Ressalvas (viraram a tarefa #191): a tabela do manual diz «`messaging.json` nasce com
`enabled: false`» — o arquivo nao nasce, o desligado vem do default do codigo; e o docstring
de `montar_meios()` promete «nenhum arquivo de estado e criado», o que e verdadeiro para o
montar, mas a construcao do servico ja criou quatro arquivos.

## Linha 2 — Regra da 49998 (medida hoje, so configuracao): PASSA

Lidas do arquivo `messaging.json` pelo `load_config()` real, sem abrir conexao (a regra e de
configuracao por desenho, `gaspar/messaging/convivencia.py:19-21`):

| arquivo | `celular_reservado` | origens com celular |
|---|---|---|
| padrao (sem arquivo) | `False` | `()` |
| `enabled:true` + `PDV`/`HUB` em `android_lan` | `True` | `('PDV','HUB')` |
| `enabled:true` + `PDV` em `email` | `False` | `()` |
| `enabled:false` + `PDV` em `android_lan` | `False` | `()` |

Frase medida: «Motor 2.0 ativo com o celular pelo Wi-Fi (origem PDV, HUB): a ponte 1.7 cede a
porta 49998.». O `503 celular_reservado` × `202` pelo HTTP da ponte 1.x depende de aparelho
pareado — nao medido.

## Linha 3 — Contrato 2.0 + fila + volta, pelo HTTP de verdade (medido hoje): PASSA

Motor ligado em pasta de passagem com o motorista de referencia (`loopback`), ronda bombada a
mao (`start(start_round=False)`, parametro do proprio produto):

| o que se bateu | resultado |
|---|---|
| `GET /v2/health` sem credencial | `401 credencial invalida ou ausente` |
| `POST /v2/messages` sem assinatura | `401` (assinatura ausente) |
| `POST /v2/messages` assinado (HMAC, token, nonce) | `202 criado=True status=fila` |
| mesmo nonce repetido | 1º `202`, 2º `401 pedido repetido` |
| credencial do PDV declarando `origem: HUB` | `403 origem_diferente` |
| token inexistente | `401` |
| `run_once()` | tratou 1; `enviado=1`, `fila=0`, `duvidas_na_volta=0` |
| volta pelo `drain_inbound()` | recolheu 1 e **atribuiu ao `id_mensagem` certo** (`399b6ff7…`), origem `PDV` |
| `messaging_audit.jsonl` | 2 linhas, chaves `evento,id,motivo,origem,status,tentativa,ts` — **sem texto da mensagem e sem o numero inteiro** |
| porta 8767 | `LISTENING` com o motor ligado; ausente depois de `close()` |

Nao medido: o estado `entregue`, que so chega pelo recibo cifrado do celular na porta 8766.

## Linha 4 — Estado do produto que a bancada ainda cobra (medido no codigo do tronco)

- Meios que a fabrica monta hoje: `('android_lan', 'loopback', 'smtp_email')` — `usb_modem`
  segue sem motorista (motivo no proprio `factory.py:45`).
- `issue_credential` continua sem chamada em codigo de produto (so testes e a sonda
  nao versionada): quem poe pedido na fila 2.0 hoje e script de bancada, nao o PDV/Hub.
- `android_lan.py:161` (`base_url: str = ""`) e `:371-372` (so manda `base` se preenchido):
  o caminho 2.0 nao preenche o endereco de volta — lacuna #179 segue de pe.
- Licenca digitada nao aparece em `SmsDispatch`/`PhoneRadio`: nao e porta de envio (lacuna
  registrada na rodada de 21/11 segue valendo).
- Âncoras do roteiro (`app.py:112-126`, `:526`, `:717`, `:1229-1236`, `smtp_email.py:167` e
  `:427`, `android_lan.py:290`, `ScanSetupActivity.java:49-54`, `ConfigActivity.java:196-204`,
  `build.gradle:23` minSdk 24) foram re-abertas hoje: **todas batem com o que o roteiro diz**.

## Pacote Android para a bancada

- APK reconstruido hoje do arvore do tronco (`./gradlew clean assembleDebug`, com
  `ANDROID_HOME` apontando para o SDK): `android/build/outputs/apk/debug/pdv-sms-enviar-2.0.apk`,
  **2.513.228 B**, sha256 `44c717f8e8ee8f3e963360f84cb8ba64d9bb78315bd0992f75af3881bec2b629`.
- Manifesto medido no proprio APK (`aapt2 dump badging`): `br.com.caracore.pdv.sms`,
  `versionCode 9`, `versionName 2.0`, `targetSdk 35`, minSdk 24 (`android/build.gradle:23`),
  9 permissoes (`SEND_SMS`, `INTERNET`, `CAMERA`, `FOREGROUND_SERVICE`,
  `FOREGROUND_SERVICE_REMOTE_MESSAGING`, `POST_NOTIFICATIONS`, `RECEIVE_BOOT_COMPLETED`,
  `USE_BIOMETRIC`, `USE_FINGERPRINT`) — sem `READ_SMS`.
- Assinatura medida (`apksigner verify --print-certs`): `CN=Android Debug`,
  SHA-256 `27ffb666…c97c90` — **continua debug**; a chave de release
  (`gaspar-release.jks`) nao foi usada porque `android/keystore.properties` nao existe (P-3, #161).
- O APK de 20/11 22:15 (`2.948.982 B`, sha256 `4fe511ad…`) foi **preservado** em
  `%TEMP%\cc-bancada\pdv-sms-enviar-2.0.apk.20-11-2026`. Os dois tem o mesmo conteudo
  descompactado (468 entradas, 4.223.576 B, mesmas classes `EmailPonteServico`,
  `Comprovantes`, `EmailBridge`, `ScanSetupActivity`, `GatewayListenerService`); o tamanho
  comprimido muda por config de empacotamento, nao por codigo.
- Testes do Android reexecutados a força hoje (`./gradlew testDebugUnitTest --rerun-tasks`,
  `BUILD SUCCESSFUL in 50s`): **109 testes em 12 arquivos, 0 falhas, 0 pulos** — o mesmo
  placar registrado na onda B5.

## O que depende de mao do dono (nada disso foi tentado)

1. **Aparelho fisico com chip** na USB (hoje `adb devices` vazio). Sem ele: pareamento por QR,
   `Testar acesso` do celular, TCP 49998 de verdade, SMS real e o recibo que fecha `entregue`.
2. **Caixa Gmail com senha de app** (gerada no painel da Google, que so o dono abre) para a
   linha «SMS pela caixa Gmail» e o `UID FETCH … BODY.PEEK[]` que nao apaga recado.
3. **Instalar o APK 2.0 por cima do 1.7** apaga o pareamento (o pacote 2.0 ainda nao foi
   publicado); a decisao de desinstalar o 1.7 e do dono.
4. Custo real: SMS sai do chip da loja e e-mail sai da caixa — a tabela do manual ja cobra isso.
5. Regra do portao gravada em 21/11: nada da bancada se executa antes da palavra do dono.

## Erros do meu instrumento na primeira passada (declarados)

- Census de porta por `socket.connect()`: as quatro portas deram `timeout` nesta estacao em vez
  de recusa. Trocado por `netstat -ano -p tcp/udp`, que e a lista autoritativa.
- Reserva testada com chaves `pdv`/`hub` minusculas → `celular_reservado=False` falso. As
  origens reais sao `PDV`/`HUB` (`gaspar/messaging/model.py:14-16`).
- Pedido lido como `pedido["id"]` → vazio. O contrato devolve `id_mensagem`
  (`local_api.py`), e o id existiu o tempo todo.

## Instrumentos desta rodada (fora do versionamento)

`.auditoria/` esta no `.gitignore:179`, entao nada disso entra em commit:

- `sonda_padrao_de_fabrica.py` — v1, com os dois erros de instrumento acima.
- `sonda_padrao_de_fabrica_v2.py` — linha 1 e linha 2 corrigidas.
- `emissor_fila_2_0.py` — fecha a tarefa #178: emissor assinado da fila 2.0.
- `sonda_referencia_volta.py` — atribuicao da volta pelo `id_mensagem`.

## Como o dono roda a bancada na estacao (PowerShell)

```powershell
cd D:\onedrive\dev\caracore-mascote
$env:GASPAR_HOME = "$env:TEMP\gaspar-bancada"
New-Item -ItemType Directory -Force -Path $env:GASPAR_HOME | Out-Null
python .auditoria\bancada-28-11\emissor_fila_2_0.py 2>&1 | Tee-Object -FilePath "$env:TEMP\gaspar-bancada\emissor.log"
python -m gaspar --minimized
```

---

## Alerta de abertura — o que falta fechar (gravado em 28/11/2026)

Quem retomar a **#171** anuncia estes quatro blocos ao dono **na primeira mensagem** da
execução, antes de mexer em código ou rodar sonda. Estado de cada um medido hoje.

> **Marcador de superação (28/11/2026 15:53Z):** o bloco **C** abaixo foi gravado antes do
> envio. **#190 e #191 já saíram como PR #20 e foram mesclados por squash no tronco
> `2480bbd`** — ver a última seção deste arquivo. O que continua aberto na #171 é o **aparelho
> físico (A)**, a **caixa Gmail (B)**, **#179** e **#161**. As linhas do bloco C ficam como
> registro do que estava vencido.

### A. Aparelho fisico — Motorola moto g(50) 5G (modelo informado pelo dono em 28/11/2026)

Medida que abre a rodada: `adb devices -l` com o cabo na USB e a depuração ativa.
Hoje: **vazio em duas checagens** — nenhum aparelho na estacao.

| o que só o aparelho fecha | âncora no código (re-aberta hoje) |
|---|---|
| pareamento pelo QR da loja | `ScanSetupActivity.java:48-54` — `applyAndReport` sela a chave do gateway, o endereco de volta e a licenca |
| descoberta UDP 49999 e comando TCP 49998 | `GatewayListenerService.java:31-32` e `:40` (`COMMAND_PORT = 49998`) |
| envio real pelo chip | `PhoneRadio.java:25` (`SmsManager.getDefault()`) |
| recibo que muda o pedido para `entregue` | `POST /api/mobile/receipt` na 8766 → `gaspar/messaging/comprovantes.py` |

**Nada se presume do modelo:** na primeira conexao medir
`adb shell getprop ro.build.version.release` e `ro.build.version.sdk`. O minSdk e 24
(`android/build.gradle:23`) e a permissao de notificacao so e pedida em API 33
(`ConfigActivity.java:201-205`) — se aquela linha aparece na tela e consequencia da medicao,
nao do rotulo da caixa.

### B. Caixa postal Gmail com senha de app

- A senha de app nasce no painel da Google, que **so o dono abre** (regra da casa: em portal
  de provedor quem clica e o dono).
- Ela entra **digitada na janela do painel do Gaspar**, que sela por `Vault.seal`; no disco
  fica apenas `password_sealed` (`gaspar/messaging/transports/smtp_email.py:167-168`). Sem ela
  o motorista recusa e nomeia «senha selada» como faltante (`:236-237`), e o texto claro so
  existe no instante do login (`_senha()`, `:491-492`).
- **Contrato de sigilo desta bancada:** o segredo nao vai para arquivo, log, print,
  REGISTRO, memoria nem chat. O que se registra e o campo selado e o veredito.
- A linha fecha quando: `UID FETCH … BODY.PEEK[]`
  (`android/src/main/java/br/com/caracore/pdv/sms/ImapClient.java:93`) ler o recado, o chip
  enviar, o recibo voltar pelo mesmo e-mail **e a caixa continuar com a mensagem** depois da
  leitura.

### C. Pendencias de codigo/documentacao da linha 2.0

- **#190** — `manual-tecnico/tecnico.md:815` (tronco `734909e`) ainda diz «O que este
  paragrafo ainda nao tem: push, PR e Portao no Linux». O PR #19 mesclado em `734909e` matou
  a frase. Regravar.
- **#191** — duas frases vencidas, ambas achadas por medicao em 28/11, nao por leitura:
  - `tecnico.md:851` promete «`messaging.json` nasce com `enabled: false`» → o arquivo **nao
    nasce** (`default_config_path().exists() == False`); o default vem do codigo
    (`gaspar/paths.py:29`).
  - `gaspar/messaging/service.py:133-134` promete «nenhum arquivo de estado e criado» →
    `from_config()` (`service.py:71-72`) cria `messaging-vault.key`, `messaging.db`,
    `messaging.db-shm`, `messaging.db-wal` com o motor **desligado**. O comportamento esta
    certo (nenhuma porta, nenhum motorista); a frase esta errada.
  - Trilha obrigatoria: branch nova **a partir de `734909e`**, PR, `Portao` verde no SHA
    enviado, squash so com autorizacao — o `master` protegido recusa push direto.
- **#179** — `android_lan.py:161` (`base_url: str = ""`) e `:371-372` (so manda `base` se
  preenchido): o caminho 2.0 nao preenche o endereco de volta do comprovante.
- **#161 (P-3)** — confirmacao de custodia da `gaspar-release.jks` (copia unica em
  `Documents\caracore-chaves\`, fora do `CC_KEYS`) **pelo dono**, antes de assinar APK de
  release e abrir canal de atualizacao. Hoje o APK da bancada e `CN=Android Debug`
  (`27ffb666…`): sem a chave nao ha manifesto assinado nem canal.
- Fora da bancada, seguem abertos: #142, #150, #168, #169, #184.

### D. Premissa que a proxima leitura nao deve herdar

O app Android **nao** e `br.com.caracore.mascote`: e **`br.com.caracore.pdv.sms`** — namespace
`android/build.gradle:18`, applicationId `:22`, e a unica arvore de fontes existente e
`android/src/main/java/br/com/caracore/pdv/sms/`. O pacote Python do desktop e `gaspar`.
«mascote» e o nome do repositorio, nao do app.

### Ordem de abertura (medir nao espera autorizacao; mudar, espera)

1. `adb devices -l` + os dois `getprop` do item A → reportar o veredito cru.
2. Aparelho na linha: QR → `Testar acesso` → 49998 → SMS real → recibo 8766 → `entregue` na fila.
3. Caixa Gmail com o dono digitando a senha de app → `BODY.PEEK[]` → chip → recibo → recado
   continua na caixa.
4. Regravar a tabela de provas (`tecnico.md:848-851`) com os numeros da rodada e abrir a
   branch do item C (#190/#191) com o registro da bancada versionado junto, se o dono autorizar.
   **Fecho parcial em 28/11/2026 15:53Z:** a parte de #190/#191 saiu como PR #20 e foi mesclada
   por squash no tronco `2480bbd` (as seis frases vencidas ja estao regravadas no que esta no ar).
   Falta regravar a
   tabela com os numeros das linhas de aparelho e de caixa Gmail, que ainda nao foram medidas.
5. **So depois de 1–4:** `android-v2.0`, `gaspar-v2.0`, release e canal — e a decisao de ligar
   o motor, que hoje nasce desligado.

### Guarda que nao se negocia na retomada

- `GASPAR_HOME` em pasta de passagem; base real conferida por sha256 antes e depois
  (`97d3b62c` / `060c8dd1` / `beeb33bb`) e declarada igual.
- Sem `git push` na `master`, sem etiqueta `*2.0*`, sem release, sem tocar
  `caracore-eco`, `caracore-pdv`, `caracore-hub`, `caracore-ink`, `caracore-loja`,
  `caracore-site`.
- O lote local `1188702` (ahead 1, behind 2 no momento da medicao; **behind 3 depois do merge do
  PR #20 em `2480bbd`**) nao se move sem confirmacao do dono.

## PR #20 mesclado por squash — prova do que ficou na `master` (28/11/2026 15:53Z)

- **Squash merge autorizado pelo dono** (`gh pr merge 20 --squash`): `state=MERGED`,
  `mergedAt=2026-11-28T15:53:04Z`, head `3810e31`, **novo tronco `2480bbd4cd7bb1409083fc68dadf3a6c5ccd5968`**.
  Mensagem do commit em ASCII (grep `[^\x00-\x7F]` vazio) e carrega o veredito verde do Portao
  literal: `run 46161430427` — «Ran 741 tests in 45,515 s, OK (skipped=2), TOTAL 7281 1175 84%»,
  `--fail-under=70` com exit 0 —, o `Testes (Linux)` `46161430380`, o gate local, e o aviso de que
  **#179, #161 e as linhas de aparelho/Gmail seguem abertas**.
- **Ponta remota medida:** `git ls-remote origin refs/heads/master` = `2480bbd4cd7b…`; **pai do
  squash = `734909e`** (o tronco anterior). Arvore do squash == arvore do head do PR:
  `2480bbd^{tree}` == `3810e31^{tree}` == `5db12aa`.
- **Recorte do que entrou na `master`:** `git diff --name-only 734909e 2480bbd` devolve **so**
  `gaspar/messaging/service.py` (+5/-3) e `manual-tecnico/tecnico.md` (+6/-6).
- **Esteira reexecitou no commit mesclado:** run `46162199694` (`Gaspar`, disparado pelo push na
  master) **success** — `Testes (Linux)` `Ran 741 tests in 44,959 s`, `OK (skipped=2)`,
  `TOTAL 7281 1171 84%`; `Pacote Windows`, `Pacote Linux` e `Rascunho de release`: **skipped**.
- **Prova do conteudo servido** (raw com SHA pinado, porque o `…/master/…` atrasa): os dois
  arquivos batem byte a byte com o blob do commit —
  `tecnico.md` sha256 `0e52ba076687f347…9c95fae9` e `service.py` sha256
  `cc8fcd423db60afc…2a70933c` (blob == servido nos dois). As frases velhas
  («ainda não tem: push, PR e Portão», «nenhum arquivo de estado é criado») retornam **0**
  ocorrencias no que esta no ar; as novas («Re-derivado em 28/11/2026» x2, a frase do construtor)
  estao la. A ponta `master` ja serve o `service.py` com o mesmo hash.
- **Nada publicado:** etiquetas seguem **12** (`grep -c "2\.0"` = **0**), releases **12** e a
  `gaspar-v1.7.4` segue `latest=true`; a mais nova criada e `android-v1.7` (15/11), nenhuma de hoje.
- **Governanca preservada:** a branch remota `docs/frases-vencidas-190-191` foi **mantida**
  (`ls-remote` devolve `3810e31`); `master` local continua `1188702` (ahead 1, behind 3) e **nao**
  foi realinhada nem empurrada; `git status --porcelain -uno` vazio. Worktree
  `D:\onedrive\dev\wt-mascote-190-191` fica de pe ate o dono decidir.
- **Consequencia para as proximas trilhas:** toda branch nova da bancada sai de **`2480bbd`**, nao
  mais de `734909e`. Correcao desta propria secao (medido no checkout de hoje, nao presumido): o
  `tecnico.md` trocou 6 linhas por 6, entao **as âncoras `:511`, `:528`, `:582`, `:815`, `:851`,
  `:876` continuam valendo na arvore nova** (provado por `grep -n 28/11/2026`). Quem muda de
  posicao e o `gaspar/messaging/service.py`: o docstring de `montar_meios()` cresceu 2 linhas
  (`def` segue em `:130`, a frase nova cai em `:135`), entao toda âncora depois de `:138` sobe 2.

---

## PR #20 — #190 e #191 enviados ( snapshot 28/11/2026 15:45Z, nao mesclo sem autorizacao)

- Branch `docs/frases-vencidas-190-191`, saida de `734909e`, commit **`3810e31`**; remoto
  provado `git ls-remote` == HEAD. Recorte: `git diff --name-only 734909e HEAD` devolve **so**
  `gaspar/messaging/service.py` (+5/-3, docstring) e `manual-tecnico/tecnico.md` (+6/-6).
- Seis frases re-derivadas: `tecnico.md:511`, `:528`, `:582`, `:815` (#190), `:851`, `:876` e o
  docstring de `montar_meios()`. As duas unicas mencoes que ainda citam os literais velhos
  estao entre aspas, como citacao historica de «o que estava vencido».
- **Gate local nesta arvore:** `Ran 741 tests in 216,176 s`, `OK (skipped=1)`,
  `TOTAL 7281 1169 84%`, `--fail-under=70` com exit 0. Congelado (`ad2937d2…` / `5a39a53a…`)
  reconferido com `sha256sum -c` depois do run: nenhum toque no meio do gate.
- **Portao no SHA enviado (run `46161430427`):** `Ran 741 tests in 45,515 s`, `OK (skipped=2)`,
  `TOTAL 7281 1175 84%` — **SUCCESS**. `Testes (Linux)` (run `46161430380`): `741 in 47,706 s`,
  `OK (skipped=2)`, `TOTAL 7281 1174 84%`. `Pacote Linux`, `Pacote Windows` e `Rascunho de
  release`: **SKIPPED** — nada foi empacotado nem publicado.
- **Prova de que nenhuma linha executavel mudou:** o total de sentencas do coverage e **7281**,
  identico ao do tronco, com `Ran 741` igual.
- **Base real confirmada no caminho certo:** `%APPDATA%\CaraCore\Gaspar` — e isso o que
  `gaspar/paths.py:34` resolve, nao `CaraCore` direto. Os tres arquivos continuaram com os
  hashes `97d3b62cee6a` / `060c8dd1a4fb` / `beeb33bb0b0d`, tamanhos 744/913/64 B e `mtime` de
  13/11/2026; nenhum arquivo `messaging.*` existe la.
- Ruido declarado: duas linhas `X connection error received` do Tk aparecem no log do Portao
  **depois** do `OK (skipped=2)` e nao afetam o veredito.
- **O que o PR nao fecha:** #179, #161, e as linhas de aparelho/Gmail da #171 continuam nao
  medidas. Itens **#190/#191** ficam pendentes ate o merge.
  **Superado em 28/11/2026 15:53Z:** o merge aconteceu por autorizacao do dono (`2480bbd`); #190 e
  #191 estao fechados no tronco. A frase anterior fica como estava, por ser snapshot datado.

---

## Master local realinhada no tronco mesclado (28/11/2026 16:22Z = 13:22 local, sob autorizacao)

Ordem executada: **backup antes**, depois `reset --hard`, depois as provas.

1. `git status --porcelain` (incluindo nao rastreados) **vazio antes**; `HEAD == 1188702cd550…`.
2. `git branch backup/master-1188702-28-11 1188702` — o ref existe (`git show-ref` confirma) e
   aponta para `1188702cd550e9a5d2c4b94c6bde69c2fd6bec1f`, arvore `9aefbad3b7ba…`.
3. `git reset --hard 2480bbd4cd7bb1409083fc68dadf3a6c5ccd5968`.
4. Depois: `HEAD == 2480bbd`, arvore `5db12aa` (igual a do tronco), `git status --porcelain` vazio,
   `git rev-list --left-right --count HEAD...origin/master` = **0 / 0** (nem a frente, nem atras).

### Prova de que `1188702` continua recuperavel

- **Ref proprio:** `git branch --all --contains 1188702` devolve **`backup/master-1188702-28-11`**.
- **Objeto valido:** `git cat-file -t 1188702` = `commit`, pai `77ea5547`, mensagem original
  preservada; `git diff --stat 1188702^ 1188702` reconstroi o lote (5 arquivos, +142/-14).
- **Nao esta orfao:** o `git fsck --connectivity-only` lista **10 dangling commits** (restos de
  rebase/cherry-pick das ondas anteriores) e **`1188702` nao esta entre eles** (contagem = 0).
- **Blob lido de volta pelo backup:** `git show backup/master-1188702-28-11:gaspar/overlay.py` e
  `git show 1188702:gaspar/overlay.py` dao o mesmo sha256 `8b558c425eb8…`.
- **Segunda porta de volta:** o reflog do `master` guarda `reset: moving to 2480bbd…` com o valor
  anterior `1188702` logo abaixo. **Desfazer:** `git reset --hard backup/master-1188702-28-11`.

### Por que nao havia trabalho unico no local

- `gaspar/app.py` e `gaspar/overlay.py` ja eram **identicos** entre `1188702` e o tronco — o D1/D6
  entrou pela PR #19 (`734909e`).
- O so existia no local eram as camadas antigas que a PR #5 (`22deda09`, «Padroes seguros»)
  substituiu de proposito, e ela e ancestral de `2480bbd`: 3 linhas de teste com os padroes velhos
  (`key_var == "F15"`, `var_mouse` ligado, `press_key == "f15"`) e 5 dominios de telemetria
  (`vscode.dev`, `marketplace.visualstudio.com`, `login.microsoftonline.com`,
  `management.azure.com`, `global.azure.microsoft.com`).

### Ruido do checkout, medido e declarado

- Os arquivos do disco tem hash **diferente** do blob: `tecnico.md` disco `5a39a53a…` vs blob
  `0e52ba07…`; `service.py` disco `ad2937d2…` vs blob `cc8fcd42…`. **E so final de linha** —
  `tr -d '\r'` no arquivo do disco reproduz exatamente o hash do blob (e o do raw servido).
  Mecanismo: `core.autocrlf=true` no `.git/config` deste repo (nao global) e **ausencia** de
  `.gitattributes`. Os hashes congelados do gate (`5a39a53a…`/`ad2937d2…`) sao os do disco, como ja
  registrado.
- Achado **pre-existente** (mtime `11/11 12:44`; nao foi este reset): `refs/remotes/origin/HEAD`
  apontava para `refs/remotes/origin/main`, aposentada na renomeacao para `master`, e o `fsck` reclamava
  `invalid sha1 pointer 0000…`. **Reparado a pedido do dono na sequencia** — ver a secao
  «origin/HEAD reparado» abaixo.
- As tres worktrees continuam de pe: `wt-mascote-190-191` (`3810e31`), `wt-mascote-bancada`
  (`740468d`), `wt-mascote-pr5` (`e99ed88`). Nenhuma foi apagada, e o `git push` do `master` local
  nao se executou (a ponta ja era `2480bbd` pelo merge do PR).

> **Estado das referencias para a proxima execucao (28/11/2026 16:22Z):** tronco publicado ==
> `2480bbd`; master local == `2480bbd` (0/0 com o remoto); backup do lote antigo em
> `backup/master-1188702-28-11` (= `1188702`); branch remota `docs/frases-vencidas-190-191`
> mantida em `3810e31`.

---

## origin/HEAD reparado (28/11/2026, pedido do dono) — metadata local, nada publicado

- **Antes:** `git symbolic-ref refs/remotes/origin/HEAD` = `refs/remotes/origin/main`, e
  `git ls-remote origin refs/heads/main` = **0** (a branch nao existe mais desde a renomeacao).
  `git fsck --connectivity-only` acusava `error: refs/remotes/origin/HEAD: invalid sha1 pointer 0000…`.
- **Comando:** `git remote set-head origin --auto` (le a ponta no remoto e reescreve **so** o
  symbolic-ref local `.git/refs/remotes/origin/HEAD`; nao escreve no remoto, nao faz push).
  Saida do proprio git: `'origin/HEAD' has changed from 'main' and now points to 'master'`, exit 0.
- **Prova do ref depois:** `git symbolic-ref refs/remotes/origin/HEAD` =
  **`refs/remotes/origin/master`**; o arquivo contem `ref: refs/remotes/origin/master`;
  `git branch -r` mostra `origin/HEAD -> origin/master`; `git rev-parse origin/HEAD` =
  **`2480bbd`** == `origin/master` == `HEAD`.
- **Prova de que o erro sumiu e de que mais nada mudou:** contagem de `invalid sha1 pointer` no
  `fsck` = **0** (antes: 1); dangling commits **10** antes e **10** depois (inalterado);
  `git status --porcelain` vazio; `HEAD...origin/master` = **0/0**; backup segue em `1188702`;
  `ls-remote refs/heads/master` = `2480bbd4cd7b…` e etiquetas = **12** (zero `*2.0*`).
- **Como desfazer:** `git symbolic-ref refs/remotes/origin/HEAD refs/remotes/origin/main` — nao ha
  por que: o alvo velho e uma branch inexistente.

## #179 aberto: branch criada e recorte medido ANTES de mexer (28/11/2026, pedido do dono)

- **Branch:** `fix/bancada-179-endereco-de-volta` criada em `D:/onedrive/dev/wt-mascote-179`,
  saindo de **`2480bbd`** (prova: `git rev-parse HEAD` = `2480bbd4cd7bb1409083fc68dadf3a6c5ccd5968`,
  identico a `git rev-parse 2480bbd`; `git status --porcelain` vazio). **Zero arquivos tocados.**
  O `master` local e o remoto continuam em `2480bbd`; nenhuma outra branch moveu.
- **A cadeia, medida no tronco (as âncoras sao da arvore `2480bbd`):**
  - Campo existe: `gaspar/messaging/transports/android_lan.py:161` (`base_url: str = ""`),
    normalizado em `:176`, publicado em `to_dict` `:228`, lido por `from_dict` `:232-245`
    (aceita qualquer campo conhecido do dataclass) => **`base_url` escrito a mao no
    `messaging.json` ja e obedecido hoje**.
  - Consumidor: `android_lan.py:371-372` poe `base` no quadro so quando o campo esta cheio.
  - Fabrica: `gaspar/messaging/transports/factory.py:147-150` (`_montar_android_lan`) monta as
    opcoes a partir do bloco, com os selos abertos; quem chama e
    `gaspar/messaging/service.py:141` (`montar_meios`).
  - Tela: `gaspar/app.py:119-126` lista os seis campos do canal do celular e **`base_url` nao esta
    la**. `gaspar/app.py:1212-1242` (`_colher_canal`) colhe so o que a lista declara, mas comeca de
    `dict(guardados)`: o que foi editado a mao no arquivo **sobrevive** a janela, nunca e criado.
  - Comparacao com a 1.7: `gaspar/app.py:717` + `:720-724` (`_base_url_da_ponte` =
    `http://{lan_ip()}:{porta da ponte}`) e `gaspar/sms/protocol.py:43-44`.
  - Android: `ScanSetupActivity.java:51` (`setPdvBaseUrl` vindo do QR) e
    `GatewayListenerService.java:195`/`:211-213` (cada comando pode atualizar a base). O QR que
    ensina o endereco e so o da 1.7: `gaspar/sms/config.py:141-158` (formato
    `CARACORE-SETUP|ip|porta|chave|token|licenca`, porta 8766).
  - Documento que afirma a lacuna no presente: `manual-tecnico/tecnico.md:855`.
- **As tres saidas (P-3 da bancada), com o recorte de cada uma — nenhuma escolhida ainda:**
  - **(a) Declarar dependencia do pareamento 1.7.** Recorte: `manual-tecnico/tecnico.md:855`
    regrava (1 linha) + nota na secao da volta (`:666`). Fora: todo codigo e todo teste.
    Prova nomeada: `TOTAL` de declaracoes do gate inalterado (7281) e o texto novo batendo com as
    âncoras medidas. Limitacao que fica escrita: celular **novo**, pareado so pela tela 2.0, nao tem
    quem lhe diga o endereco => o comprovante nao volta.
  - **(b) Abrir campo na janela de ajustes.** Recorte: `gaspar/app.py` ganha **1 linha** em
    `:119-126`; `tests/test_app.py` ganha o caso (campo aparece, valor vai para o bloco, em branco
    mantem o do arquivo); `manual-tecnico/tecnico.md:855` regrava. Fora: `factory.py`,
    `android_lan.py`, `service.py` — nada le nem escreve segredo, entao o cofre nao entra.
    Riscos medidos: **nenhum teste pina os rotulos da janela** (`grep` por
    "Endereco do celular"/"Procurar o celular"/"Chave do celular" em `tests/` = 0) e as linhas do
    quadro sao geradas por `enumerate` (`app.py:1148-1151`), com janela em `560x660` (`app.py:1119`)
    => a setima linha cabe, mas a altura e a unica coisa a conferir na bancada visual.
  - **(c) Preencher sozinho a partir do endereco local.** Recorte maior: alem de (b) sem o campo,
    exige levar a porta dos comprovates ate a fabrica — `service.py:141-147`,
    `factory.py:100`/`:147-150` e o ponto que conhece a porta (`app.py:741-778`). Toca o contrato
    assinado pela B6-A e pela trava dos desligados (PR #5, #185): `tests/test_messaging_factory.py`
    chama `montar_registry(registry, config, vault=, home=)` em `:240` e `:322`, entao **parâmetro
    novo tem de ser opcional** ou os dois casos caem.
- **Retido:** nenhuma edicao antes da palavra do dono sobre (a)/(b)/(c), como ja estava na propria
  tarefa. Nada vai para o remoto sem PR + Portao; `master` nao se toca.

## #179 executado + contrato re-derivado (#192) + checklist (#193) — 28/11/2026 17:2xZ

**Opção escolhida pelo dono (palavra dele: «configuravel e nao se perca»):** (b) — campo na
janela de ajustes, sem preenchimento automatico, sem tocar na fabrica.

**Recorte executado (branch `fix/bancada-179-endereco-de-volta`, pai `2480bbd`):**
- `gaspar/app.py` +6: linha `base_url` em `_campos_dos_canais` (`:126`, funcao em `:107`).
- `tests/test_app.py` +32: `:1402` (digitado -> arquivo -> motorista) e `:1419` (relê o gravado).
- `gaspar/sms/signing.py` +8/-3 (so docstring): chave = **segredo da origem**, nao o token.
- `tests/test_messaging_api.py` +25: `:653` token->401 com fila vazia, segredo->202.
- `manual-tecnico/tecnico.md` +43/-1: linha `:855` regravada + duas secoes novas
  («O contrato com o PDV v4.1.0 e o Hub v2.2.0» e «Checklist de assinatura de release»).

**Medidas da rodada (fora do gate):** `contratos/gaspar/procedencia.json` do PDV re-derivado
contra `2480bbd` -> 5/6 blobs identicos, 6º (`service.py`) so docstring +5/-3; 4/4 vetores
dourados de assinatura reproduzidos pelo `gaspar.sms.signing` desta arvore (arranjo em
`$TEMP/cc-179/vetores.py`). Hub: cliente na `master` (`GasparSigner`/`GasparClient`, 3s/5s/8s,
catch-all; `AppConfig.java:659` = `http://127.0.0.1:8767`). PDV: cliente so em
`feature/4.1.0-gaspar-{sms,v2}`, **nao** na `master` (pom 4.1.0, describe `v4.0.0-rc6-178-ga70e899`).
Segredos da esteira Android: os 4 nomes registrados (`gh secrets list`). Keystore: **so `stat`**
(`Documents\caracore-chaves\gaspar-release.jks`, 2.840 B, 11/11/2026 16:48).

**Dois erros meus, declarados:**
1. Passei de sanidade com `tests.test_messaging_api.ContratoAssinaturaTeste` — classe que **nao
   existe**; o erro era do comando, nao do codigo. Reexecutado com o nome certo
   (`ContratoLocalTeste`): **34/34 OK em 10,589 s**.
2. Escrevi no tecnico.md que «`_init_sms` monta a ponte de comprovantes sempre que a 1.7 esta de
   pe». Medido: `_init_sms` (`app.py:670-685`) monta a **bridge** e so liga os servicos se
   `sms_config.enabled` (`:679-680`); quem abre a porta e `_ligar_porta_de_comprovantes()`
   (`:747-780`), que **reaproveita o servidor vivo** (`:756-759`) ou **monta um** (`:764-771`),
   com `OSError` logado e sem derrubar nada (`:774-780`). Frase sera corrigida no commit
   so-de-docs (editar durante o gate anularia a mediacao); o placar fica sendo do codigo.

**Congelado antes do disparo:** `.auditoria/bancada-28-11/179/congelado-antes-do-gate.txt`
(17:28:57Z; mtimes 14:17-14:28, todos anteriores). Base real antes do gate:
`.auditoria/bancada-28-11/179/base-real-antes.txt` — os tres arquivos seguem nos hashes de 27/11
(`97d3b62c…`, `060c8dd1…`, `beeb33bb…`). Gate: `.auditoria/bancada-28-11/179/gate-28-11.log`.

**Fechar do lote (28/11/2026 17:3xZ).** Gate na arvore congelada:
`Ran 744 tests in 147,551 s` / `OK (skipped=1)` / `TOTAL 7281 1169 84%`,
`EXITCODEunittest=0` e `EXITCODEcoverage=0` (lidos no log, nao na notificacao), zero
ocorrencias de 10053, base real com os mesmos tres hashes depois do run.
`sha256sum -c` do congelado: **5/5 OK** com os mtimes identicos aos de antes.
**Commits locais:** `36fa184` (codigo + testes + manual, a arvore medida) e `7d7ef29`
(so `manual-tecnico/tecnico.md`: porta de comprovantes re-derivada + registro do gate).
Prova de que o placar e do codigo: `git diff 36fa184..HEAD -- gaspar tests` = **vazio**.
**Governanca:** 12 etiquetas e nenhuma `*2.0*`, `origin/master` ainda em `2480bbd`,
branch sem upstream, `git status --short` limpo. Nada publicado.

## Re-check de integridade antes da abertura (29/11/2026, medido, nada alterado)

- **Mascote (`D:\onedrive\dev\caracore-mascote`)**: `master` == `origin/master` == `2480bbd` (0/0), 6 arquivos
  modificados e nao commitados (`manual-tecnico/tecnico.md` +45/-8, `release/channel.json` +2/-2,
  `tools/gaspar_channel.py` +12/-10, `tests/test_channel.py` +44, `tests/test_packaging_manifest.py` +70,
  `tests/test_updates.py` +7), 0 stash, 12 etiquetas e nenhuma `*2.0*`. `.auditoria/` continua ignorada
  (`.gitignore:179`): 93 arquivos, 8,7 MB, nada disso entra em commit.
- **PDV (`D:\onedrive\dev\caracore-pdv-gaspar-42`)**: `feature/4.1.0-gaspar-v2` == `e74c37d` (ahead 1, nada
  empurrado), 9 arquivos modificados + `?? .auditoria/`. **Achado de limpeza:** o `.gitignore` do PDV **nao**
  cita `.auditoria` (0 ocorrencias), entao um `git add -A` levaria os 6 arquivos de bancada (149 KB) para o
  commit — a casa nao usa `git add -A` por isso. 2 stashes preexistentes de outros trabalhos (`27402fc`
  master WIP, `upgrade/spring-boot-3-prep`) — nao sao meus e continuam intactos.
- **Contrato re-conferido hoje**: `scripts/contratos/verificar_contrato_gaspar.py` → **40 OK, 1 aviso,
  0 falha**, `EXITCODE=0` (log em `.auditoria/verificador_2911_integridade.log`). Os 6 pins do checkout batem
  e os 7 prefixos LF de 16 hex batem com os blobs. O aviso continua sendo a docstring do `signing.py`
  (descreve a ponte 1.x), que ja esta no registro do contrato.
- **Congelado reaberto hoje**: `sha256sum -c` do `congelado_final_2811.txt` → **9/9 OK** (medido da raiz do
  repo; da primeira vez rodei de dentro de `.auditoria` e os 9 caminhos deram falso `FAILED open or read`).
- **Cadeia de carimbo que amarra o veredicto 93/0 aos bytes de hoje**: ultimo toque no codigo
  `19:51:10.977` (`GasparFilaProcessor.java`) → lista congelada `19:51:20.631` → gate
  `Tests run: 93, Failures: 0, Errors: 0, Skipped: 0`, `BUILD SUCCESS`, `Finished at 19:53:06`, `EXITCODE=0`.
- **Maquina de hoje**: nenhum aparelho (`adb devices -l` vazio), `ANDROID_HOME` vazio, nenhuma porta
  8766/8767/49998/49999 escutando, base real `%APPDATA%\CaraCore\Gaspar` parada em 13/11 (744/913/64 B).
  Canal vivo nos dois ponta: 200 / 3.344 B, `version=1.7.4`, `min_supported=1.7.0`, `mandatory=False`,
  assets `['linux-deb','windows-setup']` → **nenhum pacote de celular no ar**. PR #21 `OPEN/MERGEABLE` em
  `c42272f`. `wt-mascote-179`, `wt-mascote-190-191`, `wt-mascote-bancada`, `wt-mascote-pr5` limpas (0 linhas);
  `wt-mascote-canal-apk` carrega 5 linhas do lote do contrato (`M gaspar/app.py`, `M manual-tecnico/tecnico.md`
  +191/-1, `M android/STATUS_ATUAL.md`, `M tests/test_app.py`, `?? tests/test_messaging_integracao.py`) —
  e aonde mora a §Amarração com G-1..G-6 (`manual-tecnico/tecnico.md:792`), fora do tronco.
- **Nota medida sobre G-1**: o emissor do painel existe na árvore do contrato (`gaspar/app.py:659` →
  `_emitir_acesso` em `:1446` → `cofre.issue(origem)`, `gaspar/messaging/credentials.py:77`). Ja o
  `service.issue_credential` (`gaspar/messaging/service.py:167`) segue com **zero** chamada de produto em
  qualquer das duas arvores: as chamadas sao 6 em `tests/test_messaging_api.py` e 2 sondas nao versionadas.
