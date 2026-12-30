> **Este PR está aberto só para a validação da esteira.** Não mesclar: a etiqueta `android-v2.0`, o merge na `master` e a release continuam retidos pela palavra do dono.

## O que entra

Primeira fatia da Onda B6 da Fase Beta (RFC aprovada): **o motor 2.0 passa a existir no aplicativo pelo arquivo**, e a escolha do motorista por origem deixa de ser uma linha de código que ninguém escreve. Antes deste PR o `TransportRegistry` só era preenchido por teste — nenhum balcão acionava nada.

- `gaspar/messaging/transports/factory.py` (193 linhas) — a **fábrica**: lê o `messaging.json`, monta `android_lan`, `loopback` e `smtp_email`, recusa segredo em texto claro, selado e resele pelo `Vault`, e aponta o estado da ponte de e-mail para a pasta de dados.
- `gaspar/messaging/convivencia.py` (65 linhas) — a **regra de precedência da 49998** como predicado puro de configuração, sem tocar em soquete.
- `gaspar/messaging/config.py` (+47) — `transport_settings`, `meios_citados`, `settings_for`, `set_settings`, `to_dict`.
- `gaspar/messaging/service.py` (+21) — `montar_meios()` no `__init__` e no `start()`; um registry injetado (teste) não é montado por cima.
- `gaspar/messaging/transports/android_lan.py` (+15) — `LanSettings.from_dict`, o leitor tolerante dos ajustes do celular.
- `gaspar/app.py` (+76/−1) — `_init_messaging` / `_start_messaging` / `_stop_messaging` e o early-return na ponte 1.7 (`gaspar/app.py:534`), com o aviso ao lojista no lugar do token (`gaspar/app.py:596`). Import opcional protegido, como no resto da casa.
- `packaging/windows/gaspar.spec` e `packaging/linux/gaspar.spec` (+2 cada) — os dois módulos novos entram na lista do **guardão D6**, que vai de 15 para 17 módulos.
- `manual-tecnico/tecnico.md` (+106/−6) e `android/STATUS_ATUAL.md` (+1/−11) — duas seções novas e as notas datadas que estavam desatualizadas.
- `tests/test_messaging_factory.py` (31), `tests/test_messaging_convivencia.py` (12) e `BarraMensagens20Tests` em `tests/test_app.py` (12) — **55 testes novos**.

## As três definições do dono, como entraram

**1. Precedência na porta 49998.** Feita como estava escrita: com `messaging.enabled = true` e alguma origem apontada para `android_lan`, a ponte 1.7 cede o celular; com `enabled = false` (o default), a 1.7 opera exatamente como hoje. O motivo aparece na aba Celular no lugar do token de pareamento. Quem decide é `convivencia.py`, e o `app.py` para de ligar a 1.7 antes de abrir porta — não há corrida entre as duas.

Três limites da regra, gravados no técnico para ninguém descobrir por fora:

- **Ceder não se desfaz sozinho**: a 1.7 só volta na próxima abertura do programa ou desligando o motor 2.0.
- **A reserva olha a escolha, não a saúde do motorista montado.** Ligar `android_lan` sem segredo de pareamento selado reserva a porta e deixa o 2.0 indisponível — os dois motores fora até parear. O contorno é a B6-6 (tela); hoje é arquivo.
- **O segredo de pareamento da 1.7 não migra sozinho** para o bloco do 2.0. É uma linha a mais escrita à mão (a receita está no técnico), de propósito: migrar sozinho colocaria em disco, sem pedido, uma credencial que hoje mora no arquivo da 1.7.

**2. Estrutura do `messaging.json` por origem.** `transports` é por origem (`{"PDV": "android_lan", "HUB": "smtp_email"}`), como o dono pediu, e os dois exemplos citados funcionam: Hub no e-mail com PDV na LAN, e os dois compartilhando a mesma caixa postal.

Uma escolha que precisa ficar explícita porque é uma leitura do pedido, não o pedido literal: **os ajustes (`transport_settings`) ficaram chaveados no nome do motorista, não na origem.** Motivo medido: quando PDV e Hub escolhem `smtp_email`, os dois precisam do **mesmo** `EmailBridgeDriver` — duas pontas sobre a mesma caixa postal disputariam o cursor de leitura e releriam recado alheio. O teste que trava isso é `test_duas_origens_no_mesmo_motorista_compartilham_uma_soa_caixa` (`assertIs`). Ou seja: a *escolha* é por origem, o *bloco de ajustes* é por motorista, e cada motorista lê os campos que lhe dizem respeito.

**3. Escopo.** B6-1 (fábrica), B6-2 (estrutura do arquivo), B6-3 (ajustes por motorista com segredo selado e estado na pasta de dados) e B6-4 (ligamento no `app.py` + specs/D6). **B6-5 e B6-6 ficaram fora**, como combinado.

## Política de segredo (B6-3)

Segredo de pareamento e senha de caixa postal **só entram por campo `*_sealed`**, cifrado pelo `Vault` da máquina (`messaging-vault.key`). Se aparecer `segredo`, `segredos_por_origem`, `password` ou `bridge_key` em claro, a fábrica recusa o motorista com o nome do campo e o nome do campo selado que deveria substituí-lo — nunca com o valor. O erro é a prova de que o claro não chegou ao registro. A chave de outra máquina não abre o bloco: o motivo diz "pareie de novo ou resele", e o `Vault` continua fail-closed no ACL de arquivo.

## Medido antes do commit

| Item | Resultado |
| --- | --- |
| Suíte Python (`GASPAR_HOME` em área de passagem) | **645 testes, OK, 1 pulado** em 65,8 s |
| Cobertura do repositório | **83%** (piso do Portão: 70%) |
| Cobertura de `gaspar/messaging` | **94%** |
| Módulos novos | `convivencia.py` **100%** · `transports/factory.py` **97%** · `config.py` **93%** |
| Guardão D6 | 17 módulos nos dois specs, conferidos contra `gaspar/messaging/` (`tests/test_packaging_manifest.py`) |
| Default do motor | `enabled: bool = False` continua intacto (`gaspar/messaging/config.py:79`) |
| Testes vizinhos | `android_lan` (66), `smtp_email`, `service`, `store` e o guardão D6 (6) reexecutados **sem nenhuma edição** e verdes; em `tests/test_app.py` as 172 linhas são acréscimo puro — a classe nova mais um passo no teste de sair, que passa a conferir a barra de mensagens |
| Dados reais | nenhum acesso: medição com `GASPAR_HOME` em diretório de passagem; `%APPDATA%\CaraCore` não foi lido nem escrito |

Um dos 31 testes de fábrica (`test_o_exemplo_do_manual_monta_os_dois_motoristas`) grava o JSON de exemplo do técnico, monta os dois meios e exige os dois disponíveis. O exemplo publicado passou a ser executado: campo que muda de nome quebra aqui, não na mão do lojista.

## Intermitência medida nesta máquina Windows (nada escondido)

`test_corpo_vazio_ou_enorme_ou_fora_de_json` (`WinError 10053`) apareceu em **3 das 5 execuções completas** desta onda e em **1 de 6 execuções isoladas do mesmo caso sobre o `763d010`** — o commit da `master` sem nenhuma linha daqui. É herdado: o `_read_body()` responde 413 sem drenar o corpo acima de 64 KiB e fecha a conexão com 70 KiB em voo. O verde de 645 acima é de uma execução completa sem o tropeço, e o Portão roda em `ubuntu-latest`, onde nenhum dos Portões verdes desta fase (PR #10, #11, #12) viu os dois casos.

Continua na fila, sem correção deliberada neste PR, a fraqueza de tempo de suíte em Windows (`test_offline_phone_fails_without_blocking_the_sale`, medida na onda anterior: a porta efêmera silencia o SYN em vez de recusar). **Nenhum arquivo já validado foi mexido para o gate ficar verde.**

## O que **não** está aqui

- **B6-6 (tela):** o lojista ainda edita `messaging.json` à mão, inclusive para selar o segredo. É o contorno das limitações declaradas acima, e a onda seguinte.
- **B6-5 (rota do comprovante):** `abrir_comprovante()` continua sem chamador em produção — só nos testes da B4.
- **`usb_modem`:** sem motorista. A fábrica devolve "o motorista do modem USB ainda nao foi escrito" em vez de inventar meio.
- **Validação real:** caixa de e-mail de verdade, QR carregando a origem e aparelho físico continuam pendentes. Nada neste PR foi exercitado contra provedor externo.
- **Publicação:** sem etiqueta `android-v2.0`, sem APK assinado, sem release, sem merge — e o `enabled` continua `false`, então nenhum balcão é afetado por este código antes da decisão do dono.
- **Custódia da chave de assinatura do APK:** segue travando a publicação da 2.0.

## Higiene conferida no commit `b0c7957`

- 13 arquivos, **+1.247 / −18**; nenhum binário, nenhum artefato de build, nenhum `keystore`/`.jks`/`.pem`.
- Varredura das linhas adicionadas: **zero** bloco `BEGIN … PRIVATE KEY` e **zero** credencial real. As senhas que aparecem são fixtures sintéticas nomeadas (`SEGREDO = "segredo-do-pareamento-que-nao-pode-sair-do-envelope"`, `CHAVE_HUB`, `"chave-da-ponte"`) e o endereço do exemplo do manual (`balcao@exemplo.com.br`).
- Segredo em claro não chega ao disco em nenhum dos caminhos: os testes de ida e volta conferem que o arquivo gravado não contém o texto original.
- Código novo em **ASCII sem acentos**; acentos só na documentação, onde a casa já usa. EOL dos blobs conferido (`CR=0`).

## Como conferir

```bash
export GASPAR_HOME="$(mktemp -d)"
python -m coverage run --source=gaspar -m unittest discover -s tests -p "test_*.py"
python -m coverage report --fail-under=70

python -m unittest tests.test_messaging_factory tests.test_messaging_convivencia tests.test_app.BarraMensagens20Tests -v
python -m unittest tests.test_packaging_manifest -v
```
