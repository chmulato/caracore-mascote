# Como contribuir com o Gaspar

Contribuições chegam por pull request. A branch `master` é protegida e recebe
código só por revisão. Este projeto adota o mesmo modelo de certificação de
origem do kernel Linux: o **Developer Certificate of Origin (DCO) 1.1**.

**Vigência:** a regra do DCO vale para todo commit enviado a partir de
**13 de dezembro de 2026** (data de referência `2026-12-13`).

## Regra do DCO (assinatura obrigatória)

Todo commit enviado ao repositório precisa carregar a assinatura do autor:

    git commit -s -m "area: resumo curto da mudanca"

O `-s` acrescenta automaticamente ao fim da mensagem a linha:

    Signed-off-by: Nome Completo <email@exemplo.com>

Ao assinar, a pessoa declara que tem o direito de enviar aquela contribuição
sob a licença do projeto (**GPL-3.0-or-later**) e que cumpriu as regras do DCO 1.1,
descritas em <https://developercertificate.org/>.

Commit sem a linha `Signed-off-by` não é aceito. A assinatura acompanha todo
commit, inclusive os de documentação.

## Regras curtas

- Um assunto por commit, com mensagem que explique o porquê.
- O código-fonte entra sob `SPDX-License-Identifier: GPL-3.0-or-later`, com a linha
  de copyright da Cara Core Informática no topo do arquivo.
- Rode a suíte de testes antes de abrir o pull request.
- Descreva no pull request o que muda para quem usa o Gaspar e o Gasparzinho, e o
  que fica fora daquele envio.

## Licença e titularidade

O código é distribuído sob a **GNU General Public License v3.0
(GPL-3.0-or-later)**. Quem redistribui ou distribui uma modificação mantém o
código-fonte aberto sob a mesma licença. A marca, o mascote, as artes e os
textos não são cobertos pela licença do código — ver [NOTICE](NOTICE).
