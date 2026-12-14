---
name: gaspar-autoconfig-leiga
description: Regra permanente de negocio e UX do Gaspar 2.0 - o leigo configura com apenas e-mail e senha (autodescoberta em gaspar/email_auto.py), a interface nao expoe jargao tecnico nem menciona programas de origem, e qualquer troca visual futura preserva isso. Usar ao mexer em gaspar/app.py, gaspar/email_auto.py, gaspar/i18n.py, na janela de e-mail/canais/acessos, em qualquer texto de interface, ou ao redesenhar a UI (inclusive a migracao pos-30/12 para PySide6).
---

# Gaspar 2.0: configuracao auto e tela para leigos

## Overview

O Gaspar "se vira sozinho" na configuracao: o usuario leigo digita apenas o e-mail e a
senha de aplicativo, e a interface nunca vira manual tecnico. Estas tres regras sao
permanentes e vencem qualquer refactor visual.

## 1. Configuracao de e-mail estilo Outlook/Thunderbird

Entrada minima: **e-mail + senha**. A cadeia de autodescoberta vive em
`gaspar/email_auto.py` (funcao `descobrir(endereco)`) e nesta ordem:

1. **Presets conhecidos** (`PRESETS` / `DOMINIOS`): Gmail, UOL Host
   (`smtps.uhserver.com:465` ssl + `imap.uhserver.com:993`), Outlook/Hotmail,
   Yahoo, iCloud, BOL, IG. Sem tocar a rede.
2. **Autoconfig/Autodiscover por HTTPS** (`_buscar_autoconfig`): os tres URLs do
   padrao Mozilla/Outlook, timeout curto `HTTP_TIMEOUT = 3.0` s, corpo limitado a
   64 KB, somente HTTPS.
3. **DNS SRV/MX** (`descobrir_srv` / `descobrir_mx`): `_submissions`/`_imaps`
   (ssl) e, na falta, `_smtp`/`_imap` (starttls); MX de provedor conhecido vira
   preset. Timeout `DNS_TIMEOUT = 2.0` s; sem dnspython instalado, passa adiante
   em silencio.
4. **Fallback manual**: nada encontrado (`origem = "nenhuma"`) -> os campos de
   servidor continuam disponiveis, recolhidos atras de "Mostrar opcoes avancadas".

Proibido:

- Enviar, gravar ou ecoar a **senha** em qualquer etapa da descoberta - a cadeia
  so recebe o endereco. Toda falha de rede vira aviso simples na tela, nunca
  traceback.
- Criar nova pergunta obrigatoria fora da area avancada. A avancada serve so para
  diagnostico tecnico; nao e o caminho feliz.

## 2. Tela enxuta para usuario leigo

- A caixa de e-mail faz no maximo **tres perguntas** visiveis: ligar a caixa,
  e-mail, senha de aplicativo. O resto a autodescoberta preenche e a tela conta o
  que achou (status `email.encontrado` / `email.nao_encontrado`).
- A tela explica o fluxo em linguagem simples (chave `email.como.funciona`):
  os programas deste computador falam com o Gaspar por **uma unica porta local
  (8767)**; com o celular na rede, o **Gasparzinho** entrega a mensagem na hora;
  sem celular, a caixa de e-mail funciona de **reserva**.
- Pareamento sempre via **QR com o Gasparzinho** (prazo de 15 minutos).
- Vocabulario proibido em qualquer tela, titulo, botao ou log visivel: nomes de
  programas de origem ("PDV", "Hub", "programa da loja") e jargao de infraestrutura
  (SMTP, IMAP, porta, token, cofre) fora da area avancada. Cada origem aparece como
  **"Acesso {n}"** (chave `acesso.apelido`), e **desenhar uma linha nunca abre o
  cofre** - o rotulo vem so dos dados ja em memoria da tela.
- Todo texto de interface vive em `gaspar/i18n.py` (pt sem acento + espelho en);
  nada de literal de tela solto no codigo.

## 3. Agnosticismo e evolucao futura

- Zero mencao a PDV/Hub ou a qualquer programa especifico na UI. A ponte aceita
  qualquer origem pareada; a arquitetura e agnostica e **unidirecional** (o Gaspar
  nunca liga para o programa da origem).
- Qualquer modernizacao visual - inclusive o card pos-30/12 em PySide6 ou troca de
  toolkit - deve preservar **intactas** as regras 1 e 2: mesma cadeia de
  autodescoberta, mesma entrada minima e-mail + senha, mesmas telas sem jargao.
- A face estavel da descoberta e o contrato `descobrir -> {"origem", "provedor",
  "campos"}` com `origem` em `preset`/`autoconfig`/`dns`/`nenhuma`. Mudar a
  implementacao sem romper essa face exige atualizar `tests/test_email_auto.py`
  na mesma onda.

## Cercas de manutencao

- Codigo, comentarios e docs deste repositorio em **ASCII puro** (unica excecao:
  a linha de cabecalho SPDX de copyright, que ja existe nos arquivos).
- Antes de entregar qualquer mudanca coberta por esta skill, rodar o gate da casa:
  `GASPAR_HOME=<sandbox> python -m coverage run --source=gaspar -m unittest
  discover -s tests -p "test_*.py"` + `coverage report --fail-under=70`.
- As travas da skill em teste: `tests/test_email_auto.py` (cadeia completa e
  silencio do fracasso) e `tests/test_app.py` (tres perguntas visiveis, avancado
  escondido ate o clique, status "Servidor encontrado", rotulos "Acesso N").

## Prova rapida de conformidade

- `grep -in` por "PDV", "Hub", "programa da loja" nos textos de tela em
  `gaspar/i18n.py`: zero ocorrencias em chaves desenhadas na janela.
- `_email_avancado_frame.winfo_manager() == ""` ate o usuario clicar em "Mostrar
  opcoes avancadas".
- A assinatura da descoberta continua `descobrir(endereco)`: nenhum caminho chama
  com senha.
