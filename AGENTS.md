# Gaspar 2.0 - memoria de negocio e produto (Gaspar Builder)

Escopo consolidado ate 14/12/2026. Este arquivo e a memoria de orientacao do
repositorio `caracore-mascote`. Regras permanentes de UX ficam na skill
`.qoder/skills/gaspar-autoconfig-leiga/SKILL.md`; aqui fica o "o que e o produto".

## O que e

- Produto **desktop** da Cara Core, **open source** (GPL-3.0-or-later).
- **100% agnostico**: zero menciona a PDV, Hub ou "programa da loja" na interface
  e no fluxo. Qualquer origem pareada e tratada como "Acesso {n}".
- **Sem retrocompatibilidade com o 1.7.4**: a 2.0 nao conversa com o protocolo do
  app antigo. Quem migra refaz o pareamento.

## Como conversa

- **Porta local unica `8767`** para falar, de forma **unidirecional** e agnostica,
  com o **Gasparzinho 2.0** (o app do celular). Nao ha canal de retorno complexo:
  o Gaspar manda, o celular entrega; a volta e o comprovante, nao um dialogo.
- Pareamento sempre por **QR com o Gasparzinho**, com prazo de 15 minutos.
- Envio na hora pelo celular; **e-mail como reserva** quando o celular nao esta na
  rede.

## Configuracao enxuta para leigo

- Entrada minima de **4 campos**: `e-mail`, `senha`, `telefone` e `rede`. O resto
  e preenchido sozinho.
- **Autodescoberta de e-mail** estilo Outlook/Thunderbird, em
  `gaspar/email_auto.py` (funcao `descobrir(endereco)`), nesta ordem:
  `presets` conhecidos -> `Autoconfig`/`Autodiscover` HTTPS com timeout curto ->
  `DNS SRV/MX` -> fallback manual recolhido em "Mostrar opcoes avancadas".
- **A senha nunca entra na descoberta** nem e gravada ou exibida em texto claro;
  a cadeia so recebe o endereco. Toda falha de rede vira aviso simples, nunca
  traceback.

## Linha de manutencao 1.7.5 (lote R-1 do BlackBox, registrada em 29/12)

- Correcoes pontuais da linha publicada 1.7, cortadas a partir da tag
  `gaspar-v1.7.4`, sem relacao com a reescrita 2.0: confirmacao previa (opt-in
  explicito) antes de gravar ou remover o bloco no hosts, lista completa dos
  dominios na janela e na confirmacao, log datado por acao em
  `blackbox_log.txt` e aviso de limpeza ao desligar/desinstalar.
- Estado: implementado na oficina deste tronco; empacotamento, tag
  `gaspar-v1.7.5` e release continuam sendo do Release Builder.
- O tronco do repositorio mantem `__version__ = "2.0.0"` (linha 2.0 em
  desenvolvimento, Sprint 4). O marco publicado da linha 2.0 registrado pelo
  dono e 18/06/2027 (planejamento, nao promessa), separado do corte 1.7.5:
  sinalizar o lote R-1 como "2.0" contraria o codigo real.

## Proximo passo de UX antes de 30/12

- Barra de progresso **autoconfigurante em 3 etapas**, detectando o que falta e
  corrigindo sem formularios tecnicos expostos:
  1. `Etapa 1: Servico e Rede Local`
  2. `Etapa 2: Celular Gasparzinho`
  3. `Etapa 3: E-mail de Reserva & Verificacao Final`
  - Ao concluir: `Configurado - OK verde`.

## Backlog pos-30/12 (v2.1+)

- Migracao **apenas da camada visual** para **PySide6** (contornos arredondados,
  visual moderno). Mantida **fora do escopo de 30/12** para evitar ruido e
  regressoes. Quando acontecer, deve preservar intactas a autodescoberta, a
  entrada minima e-mail + senha e as telas sem jargao (regra 1 e 2 da skill
  `gaspar-autoconfig-leiga`).

## Cercas do repositorio

- Codigo, comentarios, docs e mensagens de commit em **ASCII puro** (unica
  excecao: a linha de cabecalho SPDX de copyright ja presente nos arquivos).
- Gate da casa antes de entregar: `GASPAR_HOME=<sandbox> python -m coverage run
  --source=gaspar -m unittest discover -s tests -p "test_*.py"` + `coverage
  report --fail-under=70`. Fumaca: `python tests/smoke_test.py` (usa o catalogo
  `gaspar/i18n.py`, nao literal de tela).
- Tags `gaspar-v*` e `android-v*`, releases e canal de atualizacao sao do
  **Release Builder**; vitrine (`docs/`, `*.caracore.com.br`) e do **Site
  Builder**. Gaspar Builder nao mexe nesses superficies.
- `gaspar-v2.0.0` fica para a Sprint 4: sem tag, sem release, sem push alem do
  pedido.

## Referencias

- Skill de UX: `.qoder/skills/gaspar-autoconfig-leiga/SKILL.md`.
- Autodescoberta: `gaspar/email_auto.py`.
- Janela e rotulos agnosticos: `gaspar/app.py` (`_montar_caixa_de_email`,
  `_detectar_servidor_email`, `_aplicar_descoberta`, `_rotulo_origem`).
- Textos de tela: `gaspar/i18n.py` (pt sem acento + espelho en).
- Manual tecnico: `manual-tecnico/tecnico.md`.
