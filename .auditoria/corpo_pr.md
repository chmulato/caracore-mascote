## O que é isto

As seis ressalvas da auditoria da Fase Alpha (PR #6, parecer **APROVADO COM RESSALVAS**) viram **requisitos obrigatórios de partida da Fase Beta**, gravados no lugar onde quem for executar vai procurar: o manual técnico e os dois arquivos de empacotamento que a D6 aponta.

| Arquivo | Mudança |
| --- | --- |
| `manual-tecnico/tecnico.md` | Seção nova «Motor de mensageria 2.0» (17 linhas): o que a Fase Alpha é, o que ainda não está ligado e a tabela D1–D6 com requisito / onde / prova. |
| `packaging/windows/gaspar.spec` | Nota D6 (6 linhas) acima da lista fixa de `hiddenimports`. |
| `packaging/linux/gaspar.spec` | Mesma nota, no mesmo lugar. |
| `.gitignore` | `.auditoria/` passa a material local de conferência (3 linhas), no espírito de `vibe_images/`. |

**32 inserções, 0 remoções, nenhuma linha de código do produto tocada.**

## As seis ressalvas, em uma linha cada

- **D1** — leitura e mutação da fila pelo `id` também filtram por `origem`, para o isolamento PDV/HUB não depender só da camada de API.
- **D2** — `/v2/health` deixa de responder sem credencial e mostra só o motorista da origem que pediu.
- **D3** — cota por janela móvel de 60 segundos ao lado da diária, que hoje vira à meia-noite local do balcão.
- **D4** — o rótulo que casa a resposta do cliente passa a HMAC-SHA256 truncado, em vez de `SHA-256(domínio + valor + chave)`.
- **D5** — a chave da fila nasce com ACL restrita no Windows e a falha de restringir aparece no estado, em vez de sumir no `chmod` que o sistema ignora.
- **D6** — os submódulos de `gaspar.messaging` entram na lista fixa dos specs e a presença deles é provada **no pacote**, não na árvore de código.

## Por que a nota mora dentro dos specs

A D6 é a única que bloqueia a Beta, e ela é invisível do lado errado: o import da barreira vai cair dentro de um `try` que apenas desliga a peça (`SMS_AVAILABLE` já funciona assim na 1.7). Um executável construído sem `gaspar.messaging` passa no Portão — que roda do código-fonte — e chega ao balcão com a mensageria apagada, sem nenhum erro na tela. Por isso o lembrete fica colado na lista de `hiddenimports`, junto do comentário que explica por que a lista existe.

## Gate medido antes do commit

- `python -m unittest discover -s tests -p "test_*.py"` com `GASPAR_HOME` em pasta local: **Ran 445 tests … OK** (55 s).
- Guarda de chave privada do Portão, no comando exato dele (`git grep -I -n -E -- '-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----'`): **0 ocorrências**, exit 1.
- Os dois specs continuam compilando como Python e permanecem ASCII puro.
- Fim de linha medido antes e depois de cada edição: specs LF (89→95 e 87→93 linhas), `tecnico.md` com 946 CRLF e 0 LF isolado, `.gitignore` com 179 CRLF e 0 LF isolado; nenhum BOM. O commit é 32/0 — nenhuma linha existente reescrita.

## O que este PR não faz

Não toca em `gaspar/`, `tests/`, `android/`, `docs/` (a loja publicada) nem nas esteiras. Não abre a Fase Beta: registra o que a Beta tem de fechar antes de começar.
