# Porta única de mensageria local — especificação do protocolo neutro (rascunho de 29/11/2026)

**Status:** desenho, **sem edição em arquivo versionado, sem commit, sem push, sem etiqueta, sem merge.**
Base medida: tronco do Gaspar `2480bbd` e o contrato congelado em
`D:\onedrive\dev\caracore-pdv-gaspar-42\contratos\gaspar\` (verificador de hoje: 40 OK · 1 aviso · 0 falha).

## 1. O que já é neutro (não precisa mudar nada)

| superfície | prova medida |
| --- | --- |
| Rotas: `/v2/health`, `/v2/messages`, `/v2/messages/{id}`, `/v2/messages/{id}/confirm`, `/v2/events`, `/v2/replies`, `/v2/replies/{id}/assign` | `gaspar/messaging/local_api.py:209-299`, `contratos/gaspar/README.md:92-108` |
| Corpo do pedido: `origem`, `id_externo`, `destino`, `mensagem`, `chave_repeticao` | `local_api.py:346-349` |
| Resposta pública: `id_mensagem`, `origem`, `status`, `motivo`, `transporte`, `dispositivo`, `tentativas`, `destino` mascarado, 4 carimbos de tempo | `model.py:126-142` |
| Assinatura: HMAC-SHA256 sobre `MÉTODO \n caminho \n timestamp \n nonce \n sha256hex(corpo)` com **o segredo da origem** como chave | `local_api.py:87` (`signing_key(origem)`), `contratos/gaspar/README.md:45-77` |
| Isolamento por origem: `UNIQUE (origem, idempotency_key)` e os três índices por origem | `store.py:81-85` |
| Cotas **por origem**: 20/min, 300/dia, fila de 2.000 | `config.py:87-91`, `README.md:121-133` |
| Vocabulário de estados: `fila/enviando/enviado/entregue/falhou/incerto`; o `confirm` só aceita `entregue|falhou` | `model.py:18-35`, `local_api.py:379-382` |
| Resposta sem dono entra por `id_externo`, nunca por suposição | `model.py:183-219`, `local_api.py:398-404` |
| Rótulo de tela cai no código cru quando não há apelido | `app.py:88-89` |

**Nenhum campo de venda, PUDO, agendamento ou frota existe no protocolo.** As palavras "venda/cliente"
que aparecem no pacote são prosa de docstring e LGPD (`local_api.py:5`, `store.py:9,136`), não campos.

## 2. O que ainda amarra a porta a PDV e Hub (bloqueios, com a medida)

| # | acoplamento | medida |
| --- | --- | --- |
| B1 | `ORIGENS = ("PDV","HUB")` fecha o vocabulário | `model.py:14-16`; chamado medido hoje: `validar_origem('INK')` → `ValueError: origem desconhecida: use PDV ou HUB` |
| B2 | O banco recusa origem nova | `store.py:67` `CHECK (origem IN ('PDV','HUB'))`; inserido no `_SCHEMA` real em SQLite `:memory:`: **PDV/HUB aceito, INK/CSO → `CHECK constraint failed`**. É o **único** `CHECK` de origem nas quatro tabelas: `events` (`:92`), `counters` (`:104`) e `inbounds` (`:117`) aceitam `INK` (provado) — a migração toca só a tabela `messages` |
| B3 | Não há caminho de migração | `SCHEMA_VERSION = 1` (`store.py:52`) é **gravado** (`:164`) e nunca lido; `CREATE TABLE IF NOT EXISTS` (`:65`, `:90`, `:103`, `:108`) faz o `CHECK` velho sobreviver para sempre em qualquer fila já criada. Regra de longevidade violada: config aceita, INSERT estoura |
| B4 | A tela só enumera duas origens | `app.py:79` (`ORIGEM_APELIDO`) e os **quatro** loops `for origem in ORIGENS` / `o in ORIGENS` (`:632`, `:993`, `:1023`, `:1034`) |
| B5 | O `messaging.json` escrito à mão com origem nova **some em silêncio** | `config.py:124-129`: `_clean_transports` faz `try: validar_origem(key) / except ValueError: continue` → o bloco `{"INK": "loopback"}` é descartado **sem aviso e sem erro**; `transport_for` (`:149-153`) também engole a exceção e devolve `""`, enquanto `set_transport` (`:156`) **estoura**. `origins_with_transport` (`:165`) e a serialização (`:206`) só percorrem `ORIGENS` |
| B6 | O app do celular só conhece duas origens | `android/src/main/java/br/com/caracore/pdv/sms/PareamentoPorOrigem.java:24-26` — «o que não está aqui não tem fila nem cota» |
| B7 | As provas hoje **exigem** a lista fechada | `tests/test_messaging_store.py:112` (`LOJA` → `InvalidRequest`), `test_messaging_lan.py:439` e `test_messaging_email.py:598` (`LOJA`/`BALCAO` → `recusado`), `test_messaging_api.py:84,111,120-121` (`LOJA` some do `transports`), `test_messaging_lan.py:236` |
| B8 | A janela de credencial não existe no tronco | G-1: no tronco nenhum caminho do painel emite chave; na árvore do contrato existe `app.py:659` → `_emitir_acesso` (`:1446`) → `cofre.issue` (`credentials.py:77`). `service.issue_credential` (`service.py:167`) tem **0** chamada de produto nas duas árvores (6 em `tests/test_messaging_api.py`, 2 sondas não versionadas) |

## 3. Especificação do protocolo único (v1, alvo PDV · HUB · INK · CSO)

### 3.1 Identidade de origem

- **Formato:** `^[A-Z][A-Z0-9_]{1,11}$`, sempre canônico em maiúsculas no ar. Erro de validação diz o
  formato, nunca uma lista de produtos: `origem invalida: use 2 a 12 caracteres, letra maiuscula, digitos ou _`.
- **Conhecidas:** `PDV`, `HUB`, `INK`, `CSO` entram com apelido de tela. **Desconhecida bem-formada é aceita**
  e aparece na tela com o código cru — é assim que um produto novo entra sem esperar release do Gaspar.
- Persistência: nada de `CHECK` de origem no DDL. A barreira é a **credencial**: sem chave emitida para a
  origem, o `401`/`sem_credenciais` já fecha a porta.

### 3.2 Pedido (entrada)

```
POST /v2/messages            Authorization: X-Api-Token: <token da origem>
                             X-Timestamp: <epoch s>   X-Nonce: <novo a cada chamada>
                             X-Signature: hex(hmac_sha256(segredo_da_origem, cadeia))
{ "origem": "INK", "id_externo": "agr-2291", "destino": "+5511999998888",
  "mensagem": "Seu horário foi confirmado...", "chave_repeticao": "agr-2291-1" }
```

| campo | obr. | limite | neutro porque |
| --- | --- | --- | --- |
| `origem` | não (vem da credencial) | 12 | se vier diferente da credencial → **403** `origem_diferente` |
| `id_externo` | sim | 64 | é a chave do produto, o Gaspar só guarda e devolve |
| `chave_repeticao` | sim | 96 | idempotência por `(origem, chave_repeticao)` |
| `destino` | sim | E.164, 10–15 dígitos | normalizado, mascarado em toda leitura |
| `mensagem` | sim | 480 caracteres | texto pronto; o Gaspar não conhece domínio de ninguém |

Idempotência: a mesma `chave_repeticao` devolve **202 com `criado:false` e o mesmo `id_mensagem`**. O
`nonce` repetido devolve **401 `pedido repetido`** — é defeito daquele pedido, não do canal (política que o
PDV já aplica em `GasparFilaProcessor.paradaDeCanal:152-160`: queima uma tentativa, não para a rodada).

### 3.3 Códigos de retorno (catálogo para os quatro Builders)

| estado | quando | o que o produto faz |
| --- | --- | --- |
| **202** | aceito na fila (`criado` true/false) | acompanha por `/v2/events` |
| **200** | leitura, `confirm` | atualiza a tela |
| **400** | `corpo invalido`, `destino invalido`, `mensagem longa demais`, falta `id_externo` | **não reenvia**: corrija o dado |
| **401** | sem assinatura · assinatura inválida · relógio fora · `pedido repetido` | `pedido repetido` = queima 1 tentativa; os outros = para a rodada |
| **403** | `origem_diferente` | para a rodada, alerta o lojista (chave errada na config) |
| **404** | `pedido nao encontrado` · `rota desconhecida` | não reenvia |
| **409** | fora de `incerto` no `confirm` · resposta já roteada | reconcilia por `/v2/events` |
| **429** | `limite por minuto desta origem` · `cota diaria desta origem esgotada` | adia (backoff), não queima a venda |
| **500** | `StorageError` (disco) | para a rodada |
| **507** | `fila cheia` | para a rodada até resolver pendências |

Os rótulos de balcão do PDV (`MensagensGaspar.java:24-43`, prefixo **`GA-*`**, 20 códigos) são o modelo a
copiar: cada produto tem o próprio catálogo `GA-*` com o mesmo significado, e a chave de tradução é o
`codigo` do corpo + o estado HTTP, nunca o texto livre.

### 3.4 Modelo de chaves por produto

- **Quatro pares independentes** (`token` público, `secret` de 32 B): `PDV`, `HUB`, `INK`, `CSO`, cada um
  emitido e girado numa linha própria da janela **Acesso de programa** do painel. Nenhum produto lê a chave
  do outro: o cofre é indexado por origem (`credentials.py:33` `origem TEXT PRIMARY KEY`).
- O `secret` é mostrado **uma vez**, selado no disco (`password_sealed`) e usado como chave HMAC; o `token`
  só identifica a origem.
- O celular guarda **uma chave por origem** (`PareamentoPorOrigem`), então quatro produtos no mesmo balcão
  significam quatro pareamentos, cada um com sua fila e sua cota.
- Emitir sem tela (headless/bancada) continua proibido por padrão: quem emite é o lojista no painel.

## 4. Arquivos que mudam (e o que cada um custa)

**Gaspar — tronco:**

1. `gaspar/messaging/model.py` — `ORIGENS_CONHECIDAS` + padrão aceito, mensagem de erro neutra.
   **Este arquivo é pinado no contrato do PDV** (4º pin) → move `SHA256SUMS` linha 5 e `procedencia.json`.
2. `gaspar/messaging/store.py` — `CHECK` fora do `_SCHEMA` novo **e** `migrar()` idempotente: ler
   `PRAGMA user_version`, `version=1` → reconstruir `messages` sem o CHECK (`ALTER TABLE RENAME` +
   `CREATE` + `INSERT ... SELECT` sob o mesmo lock) + `user_version=2`. **Não é pinado.**
3. `gaspar/app.py` — apelidos `INK`/`CSO`, janela enumerando as origens registradas (não a tupla fixa).
   **Não é pinado.**
4. `gaspar/messaging/config.py` — **uma linha**: a serialização (`:206`) percorre `ORIGENS`, então um meio
   apontado para origem nova é **descartado na gravação**. Trocando `for origem in ORIGENS` por
   `for origem in self.transports`, o `messaging.json` passa a guardar qualquer origem. **É pinado (3º)** →
   regravar junto com o `model.py`, na mesma onda.
   - `_clean_transports` (`:126`) e `transport_for` (`:151`) chamam o mesmo `validar_origem`: **se resolven
     sozinhos** quando o item 1 abrir o padrão, sem tocar neste arquivo.
   - `origins_with_transport` (`:165`) tem **0 chamadores em produção** (só `tests/test_messaging_api.py:85`);
     a fábrica usa `meios_citados` (`:174` → `transports/factory.py:114`), que já percorre o dicionário e é
     **neutral por construção**.
5. `android/.../PareamentoPorOrigem.java:24-26` — lista do celular; fora do contrato do PDV.
6. Testes (B7): trocar os 4–6 casos de «origem desconhecida» por «origem malformada» (`""`, `"1PDV"`,
   `"pdv loja"`, 13 caracteres) e acrescentar positivos para `INK`/`CSO` + 1 teste de migração em SQLite
   real de pasta de passagem. A contagem do gate sobe; o piso de 70% não se move.

**Contrato do PDV** (`caracore-pdv-gaspar-42`): `contratos/gaspar/SHA256SUMS` + `procedencia.json`
(re-medir `model.py`), `README.md` (linha de reconferência + §«Origens») e a tabela de blobs do
`GasparContratoOficialTest.java` (a linha do `model.py` precisa continuar existindo — é a asserção
`tabelaDeBlobsTemForma:212`). Os 4 vetores dourados **não mudam**: assinam caminho e corpo, não o nome da origem.

**Hub / Ink / CSO:** nada no código deles muda para a porta. O que cada Builder faz é (a) escolher o
código de origem, (b) pedir o par na janela do painel, (c) implementar a cadeia de assinatura e (d) traduzir
`GA-*` na tela. O Hub já tem os quatro passos (`GasparSigner`, `GasparClient:34-36`, `:77-80`); o CSO que
existe hoje é o **servidor do canal de atualização** (`caracore-cso-quarkus/src/main/java/br/com/caracore/api/update/`),
não um cliente de mensagens; o Ink tem **zero** arquivos de Gaspar.

## 5. Prova de não-regressão (antes de qualquer commit)

- Mascote: `python -m coverage run --source=gaspar -m unittest discover -s tests -p "test_*.py"` +
  `python -m coverage report --fail-under=70` → hoje **752 testes / 84%**; o veredito se lê do `Ran N`/`EXITCODE=` do log.
- PDV: `mvn -pl pdv-apps -am test -Dtest='*Gaspar*'` → hoje **93/0/0/0**. Vermelho esperado e nomeado até a
  reconferência: `GasparContratoOficialTest.hashesDoContrato:136` (pin do `model.py`).
- Congelar os hashes **depois** do último toque e **antes** de disparar os gates; banco de teste em pasta de
  passagem, base real `%APPDATA%\CaraCore\Gaspar` conferida por sha256 antes e depois.
- Esteira: o lote de código vai por branch + PR com `Portao` verde no SHA (push direto na `master` é
  recusado). Nada de etiqueta `*2.0*`, release ou canal antes da bancada #171.
