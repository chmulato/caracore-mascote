## Onda B2 da Fase Beta: ressalvas D1 a D5 fechadas

Segunda onda do plano aprovado (endurecimento e empacotamento). Fecha os cinco
requisitos de dureza do motor que a auditoria da Fase Alpha (PR #6) registrou. O
seisto, **D6 (empacotamento), está no PR #9**, verde, à espera da sua palavra para
mesclar.

Branch aberta a partir da `master` publicada (`7bb2ec7`), sem o conteúdo do PR #9.

## O que mudou

**D1 — nenhum `id` abre a linha do vizinho** (`gaspar/messaging/store.py`)
`mark`, `resolve_uncertain` e `get_inbound` passam a receber a `origem`, e o
`UPDATE` leva `AND origem = ?`. O `_message_from_id` (leitura sem origem) sumiu:
a leitura agora acontece dentro da transação, pela mesma linha já filtrada.
Chamadores ajustados em `dispatcher.py` e `local_api.py`. Medido na `master`
antes do código: o `id` de um pedido do PDV entregue ao HUB mudava a linha,
escrevia evento na trilha do PDV e o HUB ficava com o estado que não era seu.

**D2 — `/v2/health` deixou de ser um ping anônimo** (`local_api.py`)
Sem credencial cai com `401`. Autenticada, a resposta traz a própria `origem` e
só o meio dela. Para isso o `TransportRegistry` ganhou `health_for(origem)`, que
reusa o cache da sonda geral em vez de interpelar o motorista outra vez. Medido
no teste com um meio-espião: quando o PDV pergunta, o motorista do HUB é
chamado **0** vezes.

**D3 — janela móvel de 60 segundos por origem** (`store.py`, `config.py`, `local_api.py`)
`minute_count(origem)` ao lado de `day_count(origem)`, e
`per_minute_limit_per_origin` (padrão 20, teto nunca acima da cota do dia),
cobrado antes da cota diária com `429`. O pedido recusado não entra na fila.

**D4 — o rótulo virou HMAC com subchave própria** (`vault.py`)
Antes: `SHA-256(domínio + valor + _aead_key)` — um resumo com a chave concatenada
na ponta que usava **a mesma subchave que cifra o conteúdo**. Agora:
`HMAC-SHA256(chave_derivada, tag-v2 + domínio + valor)`, truncado em 12 bytes,
com `_derive()` dando uma subchave por ofício. Vetores fixos no teste. A chave da
cifra (`_aead_key`) **não** mudou de fórmula de propósito: o que já está
cifrado na máquina do lojista tem de continuar abrindo.

**D5 — a chave da fila nasce fechada no Windows** (`vault.py`, `service.py`)
`icacls <arquivo> /inheritance:r /grant:r *<SID>:F`, executado no arquivo
temporário **antes** do `os.replace`, sem shell (caminho com espaço, ponto e
vírgula vai como argumento). Medido nesta máquina: um arquivo de chave criado em
pasta temporária tinha **3 acessos herdados** (sistema, administradores e
direitos do proprietário) e passa a ter **1**, o do dono da conta. Na criação,
recusar o fechamento significa chave que não nasce e nenhum arquivo sobrando;
numa chave que já estava lá o reaperto é brando, e o resultado aparece no
`status()` como `chave_restrita_ao_dono` — letra da D5, para a recusa não sumir
dentro de um `chmod` que o Windows ignora.

**Detalhe do `icacls` que custou uma rodada de 35 erros de teste:** o SID precisa
ir com `*` na frente. Com o SID puro o `icacls` procura um nome de conta, responde
`Não foi feito mapeamento entre os nomes de conta` e sai com código **1332** — e o
arquivo continua aberto. Está escrito na docstring de `icacls_arguments`.

## Correção de registro no manual

A linha D1 gravada pelo PR #8 citava `find_inbound`, função que **não existe** no
motor. Os buracos reais eram `mark`, `resolve_uncertain` e `get_inbound`. O manual
foi corrigido com a nota datada, e as seis linhas D1–D6 passaram a dizer o que foi
medido (D6 continua como está no PR #9).

## Prova

| Medição | Resultado |
| --- | --- |
| Vermelho (testes desta onda sobre a `master` sem o código) | **89 testes, 4 falhas e 5 erros** |
| Verde (árvore deste commit, `b4c005f`) | **465 testes OK**, 1 pulo |
| Cobertura | **81%** contra o piso de 70% |
| Arquivos do motor | `store.py` 97%, `service.py` 96%, `config.py` 91%, `local_api.py` 90%, `vault.py` 84% |
| Guarda de chave privada | sem achado |
| `%APPDATA%\CaraCore\Gaspar` | intata (gate rodou com `GASPAR_HOME` em pasta de trabalho; listagem conferida antes e depois, diff vazio) |

O 1 pulo é o caso do modo de arquivo POSIX, que o Windows não executa.

## Ressalvas honestas

- **Assimetria da D5 entre plataformas.** Os dois casos que leem a ACL de verdade
  (`skipUnless(os.name == "nt")`) só rodam no Windows e **pulam no Portão**. O que
  o Portão prova da D5 são cinco casos independentes de plataforma (formato do
  comando, leitura do SID, recusa simulada sem resíduo, reaperto brando) mais o do
  modo 0600. A prova da ACL real fica nesta máquina até existir um executor
  Windows na esteira.
- **A troca do D4 muda o rótulo.** Uma fila de teste criada com o código antigo
  para de casar resposta (rótulo antigo ≠ novo). Isso estava previsto na própria
  linha D1–D6 e vale porque nenhuma fila desse motor existiu num balcão: o motor
  está desligado por padrão e ainda não é publicado.
- **`mark()` agora exige `origem`.** Quem chamar a função de fora tem de passar a
  origem. Hoje só `dispatcher.py` e `local_api.py` chamam, e nenhum produto externo
  usa o pacote — a barreira continua sem ligação com o painel.
- **Conflito conhecido com o PR #9** em `manual-tecnico/tecnico.md`: os dois mexem
  na mesma tabela. Conferido com `git merge-tree` (1 arquivo em conflito). Quem
  entrar por segundo resolve mantendo as duas notas — a da B1 (D6) e a da B2
  (D1–D5). Não há conflito em código.

## Fora do escopo

Nada de etiqueta, release, assinatura ou publicação. `smtp_email` (B3),
`android_lan` (B4), APK 2.0 (B5) e o ligamento no painel (B6) vêm depois. O
mascote, a presença, o anti-bloqueio e a bandeja continuam intocados: nenhum
módulo do `gaspar/` importa `gaspar/messaging`, e `messaging.json` nasce com
`enabled: false`.
