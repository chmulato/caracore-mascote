# Bancada #171 - trilha real do nucleo (29/11/2026)

Executada na estacao do dono, na arvore de `D:\onedrive\dev\caracore-mascote`
(HEAD `2480bbd`, 27 arquivos modificados, nada commitado). Instrumentos:
`trilha_171.py` (v4) e `sonda_disco_e_porta.py`, ambos fora do versionamento.
Nenhum commit, push, etiqueta ou merge. Base real `%APPDATA%\CaraCore\Gaspar`
intacta: `cycle_log.txt=4c6f67206465`, `sms_config.json=7b0d0a202022`,
`update.json=7b0d0a202022` antes e depois, byte por byte.

## Pré-requisitos físicos (medidos, não supostos)

- `adb devices` -> **vazio**. O `adb` existe em
  `C:\Users\chmul\AppData\Local\Android\Sdk\platform-tools\adb.exe`, mas nao ha
  aparelho; `ANDROID_HOME` esta **vazio** na estacao.
- USB presente: VID_0C45 e VID_04CA (webcam/periferico). **Nenhum VID Motorola**
  (`2E04`/`22B8`). O cabo/parelho nao estava na maquina no momento da trilha.

## O que a trilha mediu de verdade (soquete real, zero duble no nucleo)

| bloco | medido |
|---|---|
| padrao de fabrica | `enabled=False host=127.0.0.1 porta=8767`, `meios_citados=()`, `montar_registry` -> `[]`, **nenhum arquivo criado**, portas 8766/8767/49998 fechadas |
| fabrica recusa | `android_lan` segredo em claro -> cita `segredo_sealed`; `smtp_email` `password` -> cita `password_sealed`; `usb_modem` -> "motorista ainda nao foi escrito"; `bluetooth` -> "meio desconhecido; sei montar android_lan, loopback, smtp_email" |
| contrato HTTP | `GET /v2/health` sem credencial **401**; `POST` sem assinatura **401**; `POST` assinado **202** `criado=True status=fila` |
| fio do celular | quadro real sobre TCP **127.0.0.1:49998**, **481 bytes**, campos `action, base, envelope, id, origem, seq, ts` - **sem numero e sem texto** |
| envelope E2E | abriu do lado do celular com `id_externo, message, number, origem` |
| fila | `fila -> enviado` (motivo "pedido entregue ao celular", meio `android_lan`) `-> entregue` (motivo "comprovante do celular") - `run_once()` em 0,01 s |
| volta do comprovante | `POST /api/mobile/receipt` na porta real **202** `{"destino": "barra de mensagens 2.0"}` |
| historia | `GET /v2/events` devolve os 3 eventos (seq 1 criada / 2 enviada / 3 entregue); `GET /v2/replies` 200 vazio |
| descoberta | sem aparelho: `testar_acesso()` 1,69 s -> "o celular nao apareceu na rede da loja"; `submit()` 1,64 s -> "celular nao encontrado na rede" |
| portao do e-mail | desligada a chave -> "ligue a chave 'Liga fora de alcance' no painel"; ligada sem campos -> "falta conta, senha selada, chave da ponte selada". **Nenhuma conexao de saida tentativa** |
| alcance do Gmail | `smtp.gmail.com:465` e `imap.gmail.com:993` fecham **TLSv1.3** (Google Trust Services) em 0,19 s / 0,17 s, **sem nenhuma tentativa de login** |
| disco | `messaging.db` 69.632 B com `recipient_enc` 55 B / `text_enc` 114 B / `external_id_enc` 40 B, `recipient_tag=7XRUmyGarsk8zSrT` (opaco); credencial com `secret_enc` 95 B + salt 32 B; `messaging_audit.jsonl` 1 linha. **Numero e texto crus: zero ocorrencia em qualquer arquivo da pasta** |
| fechamento | portas 8766/8767/49998 voltam a **fechada**; segredo nunca aparece em claro no `messaging.json` |

## Achados novos (registrados, nada corrigido nesta rodada)

- **A1** - `SmsHttpServer` montado como o painel monta (`gaspar/app.py:808`, sem
  argumento `host`) nasce em **`0.0.0.0`** (medido no netstat: `0.0.0.0:60788`).
  As rotas `/api/sms*` exigem loopback + token + assinatura, mas
  `/api/mobile/receipt`, `/api/mobile/key` e `/api/health` nao tem o gate de
  endereco na frente: a porta fica visivel na rede da loja e a defesa e a cifra
  (ou o token, onde existe). Decisao de fechar em loopback e do dono - nao editei.
- **A2** - a ponte de e-mail **desligada** cria `bridge-smtp.state` (45 B, estado
  vazio) no `shutdown()` (`smtp_email.py:815`). Nenhum dado pessoal entra, mas o
  arquivo aparece sem a ponte ter sido usada nunca.
- **A3** - a arvore se moveu depois do meu ultimo toque: `README.md` (09:27:41),
  `docs/atualizacao.html` (09:26:51) e `docs/index.html` (09:26:26) - superficie do
  **Site Builder**, nao editei. O lote que era 24 arquivos passou a **27**, entao o
  numero gravado hoje no `procedencia.json` do contrato do PDV
  (`arquivos_sujos_medidos_2026_11_29`) esta vencido. Nenhum `.py` mudou depois do
  gate de 823 testes.

## Confirmacao do gate na mesma arvore (29/11 as 12:47, `gate-29-11.log`)

Rodei o comando da esteira (`python -m coverage run --source=gaspar -m unittest
discover -s tests` + `coverage report --fail-under=70`) depois da trilha, para
reconfirmar que nada do que a trilha tocou mexeu no placar:

- `Ran 823 tests in 179,247 s`, `OK (skipped=1)`, **`EXITCODE=0`**
- `TOTAL 7732 1207 84%`, **`COV_EXIT=0`** (piso da casa: 70%)
- zero `WinError 10053` e zero `ERROR:`/`FAIL:` no log da passada
- `gaspar/messaging`: somando a tabela, **2672 sentencas / 153 fora = 94%** - igual
  ao gravado as 08:03Z. `smtp_email.py` 560/47 = 92% e `model.py` 127/3 = 98%
  tambem batem arquivo por arquivo.
- **Divergencia declarada:** o `TOTAL` de sentencas e identico (7732), mas o de
  nao cobertas foi de 1203 para **1207** (+4). O delta nao esta no pacote
  `messaging`, que bate igual modulo por modulo; nao tenho a tabela da corrida da
  manha em disco para apontar os 4 arquivos, entao registro como diferenca medida
  e nao explicada. O percentual continua 84%.
- Arvore depois do run: `HEAD=2480bbd remoto=2480bbd sujos=27 tags=12`, base real
  byte identica (`cycle_log.txt` 744 B `4c6f67206465`, `sms_config.json` 913 B
  `7b0d0a202022`, `update.json` 64 B `7b0d0a202022`). O unico arquivo novo do run e
  `.coverage`, ignorado pelo `.gitignore:60`.

## Continua nao medido (e o que destrava cada um)

- SMS real da operadora, `entregue` vindo do modem, QR na tela do celular e o
  pareamento por origem: exige o **Motorola na USB com depuracao**.
- IMAP/SMTP de verdade (ler a caixa do lojista, mandar recado): exige a **senha de
  app digitada por voce no painel** - nunca em arquivo, log ou chat.
- APK assinado no aparelho: depende de **#161** (custodia da chave).

## Erros do meu instrumento (corrigidos durante a rodada, para nao repetir)

1. `bytes(lista_de_bytes)` no leitor do par -> `TypeError`; o produto usa
   `b"".join`. 2. Consulta `GET /v2/messages` sem `id_externo` devolve **400** e a
   chave do pedido e `id_mensagem`, nao `id`. 3. Host `smtps.google.com` inventado
   por mim (nao resolve); o nome do Gmail e `smtp.gmail.com`. 4. Driver de
   descoberta montado sem `chave_celular`, recusava antes de alcancar a 49999.
