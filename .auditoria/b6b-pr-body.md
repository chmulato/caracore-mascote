## O que este PR fecha

Fechamento da Beta pedido pelo dono em 21/11/2026: **B6-5** (dar a `abrir_comprovante` um chamador em produção) e **B6-6** (seletor por origem, caixa postal/Wi-Fi, *Testar acesso*, status em linguagem de loja). Nada é publicado por aqui: nenhuma etiqueta, nenhuma release, nenhum APK assinado.

### B6-5 - a volta do celular chega à fila 2.0

`gaspar/messaging/comprovantes.py` liga a porta local **8766** (a mesma que a ponte 1.7 já usa) ao `abrir_comprovante` da fila: o comprovante que o Android devolve reconcilia o pedido na fila, **por origem**. Com o celular nas mãos da barra, a 1.7 cede **o aparelho**, não a porta - 8766 continua de pé pelos ganchos `on_receipt` / `send_blocker`, e o `base_url` vazio do motorista legado é o marcador disso.

### B6-6 - a tela do lojista

Quadro **Mensagens pelo computador (barra 2.0)** dentro da aba **Celular / SMS**: um seletor por origem (CaraCore PDV / CaraCore Hub), uma linha de status por origem lida no motor vivo, botão **Testar acesso** e a janela **Ajustar celular e caixa de e-mail**. O vocabulário da tela é este: `Sem canal (este programa nao envia)` / `Celular pela rede da loja` / `Ensaio neste computador (nada sai para a rua)` / `Caixa de e-mail da loja`. Nenhuma linha mostra a palavra "motorista", o nome do arquivo ou um número de porta.

A janela de ajustes **escreve por cima, não do zero**: parte do bloco já gravado em `transport_settings` e só por cima põe o que a tela mostra, porque reconstruir o bloco apagaria `porta`, `timeout`, `mailbox`, `state_path`, `max_poll_messages` e o `segredos_por_origem_sealed`. Cada caixa de marcar usa o `padrao` do próprio motorista - por isso `descobrir` e `exigir_e2e` não nascem desligados. O segredo entra sempre vazio na tela, em branco significa «não mexi aqui», digitado é selado pelo `Vault` da fila antes de qualquer escrita, e selo vazio não é gravado.

### `SmsTransportDriver.testar_acesso()`

Não é abstrato **de propósito**: o padrão devolve a saúde que a configuração diz, porque há meio sem o que conferir de fora (`loopback`) e meio cujo teste honesto só poderia ser um envio - que chegaria ao cliente. `android_lan` abre o soquete no endereço que usaria para enviar e fecha sem empurrar um quadro (e gira pela lista descoberta se o endereço fixo falhou com a descoberta ligada). `smtp_email` autentica na saída e dá `quit`; na entrada, se configurada, faz `login`/`logout` (IMAP) ou `USER`/`PASS`/`QUIT` (POP3) - **nunca** `SELECT`, `SEARCH` ou `FETCH`: ler a caixa da loja não é papel de um botão de teste. A sonda reusa o motorista vivo quando a barra está de pé, e monta um canal igualzinho a partir do arquivo quando a barra está desligada, para o lojista conferir antes de ligar nada.

### Alargamento de comportamento a ler com atenção

`_start_sms_services()` e `_start_messaging()` deixaram de ser só «liga na inicialização»: agora reanexam e desanexam a ponte 1.7 conforme a escolha do lojista (`_devolver_a_ponte_antiga()`), e `_ligar_porta_de_comprovantes()` monta um `SmsHttpServer` real quando a barra está com o celular e ainda não há porta levantada. Com o arquivo como vem de fábrica (`enabled: false`) nada disso é acionado.

### Definições do dono aplicadas

- Merge do PR anterior na `master` e branch remota apagada: feito antes deste lote.
- Workspace limpo: a pasta temporária de auditoria saiu (e continua coberta por `.gitignore`).
- **Manual técnico:** nenhum caminho de unidade removível aparece no repositório; o exemplo gravado é `C:\caminho\seguro\pdv-sms-release.keystore`.
- `enabled: false` permanece o padrão de fábrica, sem etiqueta `android-v2.0` e sem release.

## Medido antes do commit

Gate canônico (`GASPAR_HOME` em área de passagem, Python 3.13):

| Lote | SHA medido | Suíte | Cobertura |
| --- | --- | --- | --- |
| B6-5 | `93b1db3` | 671 OK, 1 pulo | repo 83%, `gaspar/messaging` 94% |
| B6-6 | `438970a` | **714 OK, 1 pulo** (reconfirmado no commit, 98 s) | repo **84%**, `gaspar/messaging` **94%** (2.561 sentenças; 148 de fora em Windows, 157 no Linux) |

Detalhe do lote da B6-6: `messaging/transport.py` 100%, `transports/android_lan.py` 99% (366 sentenças), `transports/smtp_email.py` 91%, `gaspar/app.py` 89% (era 88%). Os 43 testes novos são 25 em `TelaDaBarraTests` (`tests/test_app.py`, de 104 para 129), 10 em `SondaDeAcessoTeste` (`tests/test_messaging_email.py`), 6 em `TesteDeAcessoTeste` (`tests/test_messaging_lan.py`) e 2 em `tests/test_messaging_transport.py` (a sonda padrão e a resposta do ensaio). **Nenhum deles viu um aparelho ou uma caixa postal de verdade**: soquete e conexão são de mentira, e a tela é Tk escondido.

Os commits seguintes (`e4cba80`, `13181ba` e `b9c5fbd`) são **só documento** - `git diff 438970a HEAD -- gaspar tests` sai vazio, então o placar acima é o código desta ponta.

### O Portão mediu a ponta enviada

`Portao pass` no SHA desta ponta (`b9c5fbd`): `Ran 714 tests in 47,3 s`, `OK (skipped=2)`, `TOTAL 7234  1174  84%`. `Testes (Linux)` e `Analisar, testar e empacotar` também passaram; `Pacote Linux`, `Pacote Windows` e `Rascunho de release` ficaram em `skipping` - nenhuma esteira de empacotamento foi acionada por este PR. Os dois pulos a mais contra o `skipped=1` de Windows têm nome: em `tests/test_messaging_store.py` dois casos de lista de permissões são `skipUnless(os.name == "nt")` e um de modo de arquivo é `skipIf(os.name == "nt")`.

Correção honesta de cronologia: o primeiro `Portao pass` foi medido em `e4cba80`; a commitada só de documento que corrigiu a conta da cobertura (`2.709` estava errado, o número certo são **2.561** sentenças em `gaspar/messaging`) mudou a ponta, e o Portão voltou a rodar em cada push - `47,6 s` em `e4cba80`, `44,9 s` em `13181ba`, `47,3 s` em `b9c5fbd`. Os três dão `Ran 714 tests` e `84%`; as sentenças de fora oscilam (1.170 e 1.174 em duas execuções do mesmo código) e uma conta que depende de tempo de execução não tem causa nomeada aqui. O que amarra o veredicto ao SHA enviado é o log do Portão, não esta linha.

## Fraquezas de teste em Windows, nomeadas

1. **Herdada, não entra aqui.** A suíte às vezes aborta com `WinError 10053` quando o servidor local responde antes de o corpo ser lido. Provado no commit pai, em worktree limpo (sem nenhuma linha deste PR): a mesma classe falhou 2 de 4 e 3 de 3 execuções, em casos diferentes a cada rodada - assinatura de corrida, não de contrato errado.
2. **Achada e corrigida neste PR.** As classes de painel deixavam janelas `Toplevel` vivas; o `__del__` das variáveis e imagens caía depois do `root.destroy()` e o processo abortava **sem imprimir o resumo da suíte** (saída 3: vermelho mudo). O primeiro remendo - fechar a janela na limpeza da classe nova - consertou a classe (3/3) e **não** consertou o conjunto: o gate abortou 2 de 2 execuções com ele dentro. A correção foi onde o defeito mora, no `tearDown` compartilhado: `PainelBase._destruir()` destrói as janelas filhas e roda `gc.collect()` com o Tk vivo, e o remendo de classe foi apagado. Medido depois: classe 3/3, `tests.test_app` 4/4 com 129 OK, gate completo 2/2, **zero** linhas de ruído (eram 31).

## O que **não** está aqui

- Etiqueta, release ou APK assinado - nada muda para quem usa o 1.7.4 hoje.
- **Migração do pareamento da 1.7.** `shared_secret_b64` e a chave pública do celular continuam no `sms_config.json`, e a janela não lê o arquivo de outro produto: decisão registrada, não esquecimento. Sem o segredo no campo **Segredo do pareamento**, o canal do celular fica indisponível com o motivo dito na tela.
- **Prova de entrega.** «Acesso conferido» quer dizer «dá para falar com o servidor/celular agora», não «o SMS chegou».
- **Um motorista por tipo.** PDV e Hub no mesmo celular usam um canal só; duas caixas postais diferentes continuam fora de escopo - os ajustes são por canal, não por origem.
- **Validação real** contra caixa postal de verdade e aparelho físico, que continua aberta com nome.
- `usb_modem` segue sem motorista e **não aparece** no seletor; o ajuste fino (`porta`, os três tempos do Wi-Fi, `mailbox`, `imap_port`, `pop3_port`, `max_poll_messages`, `state_path`, `segredos_por_origem_sealed`) continua sendo edição de arquivo - e sobrevive intacto à janela.

## Higiene

ASCII em todos os `.py` (acento só em `.md`). Dos 17 arquivos que este PR toca, 14 chegam à árvore de Windows com CRLF em 100% das linhas - conferido linha a linha contra a `master`: 2.162/2.162 (`gaspar/app.py`), 1.723/1.723 (`tests/test_app.py`), 1.233/1.233 (`manual-tecnico/tecnico.md`), 993/993 (`tests/test_messaging_lan.py`), 860/860 (`tests/test_messaging_email.py`), 842/842 (`transports/smtp_email.py`), 592/592 (`tests/test_messaging_transport.py`), 586/586 (`transports/android_lan.py`), 413/413 (`gaspar/sms/server.py`), 374/374 (`android/STATUS_ATUAL.md`), 215/215 (`messaging/service.py`), 154/154 (`messaging/transport.py`), 123/123 (`packaging/windows/gaspar.spec`), 121/121 (`packaging/linux/gaspar.spec`). Os outros três estão LF na árvore e LF no repositório, que é o que `core.autocrlf=true` grava de qualquer jeito: `tools/gaspar_channel.py` (já era LF na `master`, duas linhas tocadas) e os dois `.py` novos da onda (`gaspar/messaging/comprovantes.py`, `tests/test_messaging_comprovantes.py`). **Um módulo novo** entra com este PR: `gaspar.messaging.comprovantes`, listado nos dois specs, que vão de 17 para **18** linhas de mensageria; o guardão `tests/test_packaging_manifest.py` compara a lista dos specs com `gaspar/messaging/` a cada Portão e segue verde. Nenhuma chave privada, segredo ou caminho de unidade removível no conteúdo - o próprio Portão grep-a `BEGIN ... PRIVATE KEY`.

## Como conferir

```bash
export GASPAR_HOME="$(mktemp -d)"
python -m coverage run --source=gaspar -m unittest discover -s tests -p "test_*.py"
python -m coverage report --fail-under=70
```

Na tela: painel do Gaspar - aba **Celular / SMS** - quadro **Mensagens pelo computador (barra 2.0)**. Com o arquivo de fábrica a linha diz «a barra esta desligada, nada sai». Escolher um canal grava `messaging.json` na hora (e um arquivo que recuse a escrita reverte a caixinha, em vez de fingir que salvou); **Testar acesso** responde em uma linha, com hora e o endereço da casa, e grava o motivo completo no registro de eventos sem enviar mensagem a ninguém.
