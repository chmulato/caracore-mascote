## O que este PR fecha

Os dois reparos que a onda B6-B deixou registrados na **fila de polimento da Fase de Validação Real em bancada** (`manual-tecnico/tecnico.md`), ambos de comportamento e nenhum de arquitetura:

- **D-1 - o `Envio de teste` da ponte 1.7 obedece à reserva do celular.** Com a barra 2.0 segurando o aparelho, o botão de teste da 1.7 enfileirava um pedido numa ponte parada: o pedido saía sozinho mais tarde, quando a barra se desligasse, sem ninguém ter voltado a pedir. Agora o teste é recusado **antes** de enfileirar, com uma caixa de diálogo que diz o motivo, o que a barra informa e o caminho para testar por ali (desligar a barra no quadro **Mensagens pelo computador (barra 2.0)** da mesma aba), e o mesmo texto vai para o registro de eventos.
- **D-2 - a janela de ajustes volta atrás quando o disco recusa.** Ela colhia os canais na memória, gravava no arquivo e, se a escrita falhasse, devolvia o mapa inteiro ao estado guardado antes de sair. Sem isso, a memória ficava com um canal que o arquivo nega: no próximo arranque a barra montaria outro canal, e a tela seguiria mostrando o ajuste que nunca foi salvo.

Nada é publicado por aqui: nenhuma etiqueta, nenhuma release, nenhum APK assinado, e `gaspar/messaging/config.py` continua com `enabled: bool = False` como padrão de fábrica.

## Como este lote chegou aqui

O commit `810a91a` foi feito direto na `master` local. A `master` remota é protegida com o **Portão obrigatório, sem filtro de caminho e `enforce_admins` ligado**, então o push direto foi recusado (`[remote rejected] ... (protected branch hook declined)`), que é o comportamento esperado da casa. Esta branch é a mesma ponta: **`origin/master` (`4cf36c6`) + um commit**, sem nada de fora.

## Medido no SHA desta ponta

Gate canônico (`GASPAR_HOME` em área de passagem, Python 3.13.14, Windows), rodado **depois** do commit e no SHA `810a91a`:

| Grandeza | Medido |
| --- | --- |
| Suíte | **718 testes OK**, 1 pulo, 113,9 s |
| Repositório | **84%** (7.245 sentenças, 1.165 fora da conta) contra o piso de 70% |
| `gaspar/app.py` | **89%** (1.561 sentenças, 169 fora) |
| `gaspar/messaging` | **94%** (2.561 sentenças, 148 fora) |
| Ruído de Tk no log | **zero** linhas (`Tcl_AsyncDelete` / `not in main loop` / `Traceback`) |

Os quatro testes novos, todos em `tests/test_app.py`: `test_pedido_de_teste_nao_enfileira_com_o_celular_cedido` e `test_pedido_de_teste_livre_quando_o_celular_nesta_fora_do_meio` (o portão do D-1, nas duas direções - barrou quando tinha de barrar e **não** barrou quando não tinha), `test_a_janela_de_ajustes_que_nao_consegue_salvar_volta_atras` (o disco recusa e a memória devolve o que tinha) e `test_a_janela_devolve_o_mapa_inteiro_sem_inventar_canal` (o rollback restitui o mapa inteiro, sem deixar canal que não existia). **Nenhum aparelho, nenhuma caixa postal e nenhuma mensagem de verdade**: a recusa de escrita é um disco de mentira e a reserva do celular é o marcador de `base_url` vazio do motorista legado.

### O Portão mediu esta ponta no Linux

`Portao pass` (1m13s) no SHA `810a91a`: `Ran 718 tests in 48,7 s`, `OK (skipped=2)`, `TOTAL 7245 1174 84%`. `Testes (Linux)` passou (1m19s); `Pacote Linux`, `Pacote Windows` e `Rascunho de release` ficaram em `skipping` - nenhuma esteira de custo foi acionada. Os dois pulos contra o `skipped=1` de Windows são por construção: em `tests/test_messaging_store.py` dois casos de lista de permissões são `skipUnless(os.name == "nt")` e um de modo de arquivo é `skipIf(os.name == "nt")`. A cobertura do repositório é 84% nos dois lados; as sentenças de fora oscilam entre as execuções (1.165 na árvore em Windows, 1.174 no Linux) e essa oscilação não tem causa nomeada aqui.

## O que **não** está aqui

- **Validação de bancada** (aparelho físico + caixa postal de verdade), que continua aberta como o portão desta fase.
- Etiqueta `android-v2.0`, APK assinado, release e canal de atualização.
- `usb_modem` segue sem motorista e fora do seletor; o ajuste fino continua sendo edição de arquivo.
- Migração do pareamento da 1.7 (`shared_secret_b64` e chave pública continuam no `sms_config.json`) - decisão registrada, não esquecimento.

## Higiene

Numstat contra a `origin/master`: `gaspar/app.py` +29/−3, `tests/test_app.py` +84/0, `manual-tecnico/tecnico.md` +66/−2 - nenhum arquivo de `android/`, de esteira ou de spec tocado. CRLF conferido linha a linha na árvore: `gaspar/app.py` 2.188/2.188, `tests/test_app.py` 1.807/1.807, `manual-tecnico/tecnico.md` 1.297/1.297. Nenhum segredo, chave privada ou caminho de unidade removível no conteúdo - o Portão grep-a `BEGIN ... PRIVATE KEY`; `gaspar/messaging/` continua com os mesmos 18 módulos listados nos dois specs.

**Uma ressalva de convenção, medida e não escondida:** a casa escreve `.py` em ASCII, e este lote traz **11 linhas com acento** em `tests/test_app.py` (docstrings e mensagens de asserção dos quatro testes novos - `gaspar/app.py` tem **0**). O `tests/test_app.py` da `master` tinha uma única linha fora do ASCII (`"Espaço"`, nome de tecla). Não mexi aqui porque o pedido foi sincronizar, não reescrever o lote; trocar vira um commit à parte com o gate reexecutado.

## Como conferir

```bash
export GASPAR_HOME="$(mktemp -d)"
python -m coverage run --source=gaspar -m unittest discover -s tests -p "test_*.py"
python -m coverage report --fail-under=70
```

Na tela, com a barra 2.0 ligada no celular: aba **Celular / SMS** → **Enviar teste** na parte de baixo. A resposta é uma caixa que explica por que não saiu e como sair, em vez de um pedido que aparece sozinho minutos depois.
