# Gaspar — README_NERD (transparência técnica do repositório público)

Este é o caderno técnico do [README.md](README.md): estado das releases, códigos de
conferência (hashes), como verificar um download, o que protege as etiquetas e os
canais de atualização, e o mapa das licenças por linha do projeto. Nada aqui muda o
guia de uso — quem só quer instalar e usar pode ficar no README.md.

Todos os números abaixo foram medidos em **30/12/2026** contra o GitHub
(`chmulato/caracore-mascote`) e contra as etiquetas git. Se uma release nova sair
depois desta data, o [quadro de releases](https://github.com/chmulato/caracore-mascote/releases)
é a fonte viva.

## 1. Estado das releases

| Versão | Estado | Data | Etiqueta | Aponta para |
| --- | --- | --- | --- | --- |
| **Gaspar 1.7.6** | **Publicada** (marca "Latest") | 30/12/2026 | `gaspar-v1.7.6` | commit `37a23a9053b03c90a7f4430e92230fb47a0f4ce3` |
| Gaspar 1.7.5 | **Rascunho — nunca publicada**, substituída pela 1.7.6 | criada 29/12/2026 | `gaspar-v1.7.5` | commit `945da8a068f2bdf94b4bd5ddad0209cdbe76dc1f` |
| Gaspar 1.7.4 | Publicada (anterior vigente até 30/12) | 13/11/2026 | `gaspar-v1.7.4` | corte da linha 1.7 sem o lote R-1 |
| Tronco `master` | **2.0.0 em desenvolvimento** — sem instalador publicado | — | — | versão vigente do código da página inicial |

A linha 1.7 (cortes de manutenção) vive na branch `release/gaspar-1.7.x`; o tronco
`master` é a linha 2.0 em oficina. **A diferença de código entre o corte 1.7.5 e a
1.7.6 publicada é pequena e auditável:** `git log 945da8a..37a23a9` devolve exatamente
dois commits — `5def6fd` (o aviso de versão nova mostra o hash e mantém a página
aberta quando o canal não responde) e `37a23a9` (bump de versão). Os binários do
rascunho 1.7.5 **não devem ser distribuídos**; a única release vigente é a 1.7.6.

## 2. Artefatos da 1.7.6 e códigos de conferência

Publicados na [página da release](https://github.com/chmulato/caracore-mascote/releases/tag/gaspar-v1.7.6):

| Arquivo | Tamanho | SHA-256 |
| --- | --- | --- |
| `GasparSetup-1.7.6.exe` (Windows) | 32.711.716 B | `87c6b5e02a0393626f1bacc5d0682b51d7cac400b30febc77b7827e6308f33c6` |
| `gaspar_1.7.6_amd64.deb` (Debian/Ubuntu/Mint) | 43.284.912 B | `1d179c211a9f210433ef70715b2fd84b9c36f7d187731395528f8edfea0dda76` |
| `Gaspar-1.7.6-amd64.AppImage` (qualquer Linux) | 31.582.712 B | `c7ccaf79f559aa6b35c40b49c81a53e7871bcf0265cd49c66fc226b2aa42a0ca` |
| `SHA256SUMS.txt` (lista de conferência) | 271 B | `da17a10766dd697580d463ad8e0a171230155f8d506c84b9b6526adab7a88388` |
| `latest.json` (manifesto do canal de atualização) | 6.164 B | `b7c3cc01d03051cef84a9add6e31ba29390992b9146a938d5f2c347a4a08de9c` |
| `SHA256SUMS.txt.sig` | 89 B | `b607930b98d55d633935e164bed21a5cf0853781413935643969dc9c29ebc922` |
| `SHA256SUMS.txt.sig.gaspar-release-2026-b` | 89 B | `22ee10ca55df73aa3114c7b163372385b4b8dae60985984d23cb3652324ae0aa` |

A esteira que gerou estes pacotes foi a execução
[`52719093386`](https://github.com/chmulato/caracore-mascote/actions/runs/52719093386)
(push do corte 1.7.6), concluída com sucesso nos dois sistemas.

O rascunho 1.7.5 tem quatro anexos próprios (instalador, `.deb`, AppImage e
`SHA256SUMS.txt`) que permanecem no GitHub apenas enquanto o rascunho existir. Eles
não são canal de distribuição e não entram no contador de downloads oficiais.

## 3. Como verificar um download

1. Baixe o instalador **somente** da página da release 1.7.6 acima.
2. Calcule o código do arquivo baixado:
   - Windows (PowerShell): `certutil -hashfile GasparSetup-1.7.6.exe SHA256`
     — ou, em Windows 11, `Get-FileHash GasparSetup-1.7.6.exe -Algorithm SHA256`.
   - Linux/macOS: `sha256sum gaspar_1.7.6_amd64.deb`
3. Compare o resultado com a tabela deste arquivo **e** com o `SHA256SUMS.txt` que
   acompanha a release. Os três devem bater caractere por caractere.

Se qualquer um dos três divergir, não execute o arquivo e avise pelos canais
oficiais.

### Assinaturas: o que existe e o que ainda não está publicado aqui

- O manifesto do canal de atualização (`latest.json`) é assinado com **Ed25519** e o
  próprio Gaspar confere essa assinatura ao verificar atualizações, usando a chave
  pública **versionada neste repositório** em `assets/gaspar-update-public.pem`
  (ver `gaspar/updates.py`). A esteira do canal (`channel.yml`) só publica um
  manifesto cuja assinatura já confira com essa chave — a chave privada nunca passa
  pela nuvem.
- Ao lado do `SHA256SUMS.txt` a release traz duas assinaturas desanexadas
  (`.sig` e `.sig.gaspar-release-2026-b`, identificando a chave de release
  `gaspar-release-2026-b`). **A parte pública dessa chave de release não está
  versionada neste repositório**, então a conferência dela por terceiros ainda não
  é reproduzível só com o que está aqui — quem precisar validar a assinatura de
  release deve solicitar a chave pública pelos canais oficiais. Este documento
  descreve os arquivos medidos; não afirma que a verificação de terceiros foi
  executada.

## 4. Canal de atualização (o que o app consulta)

- Configuração versionada: `release/channel.json` — canal `stable`, versão mínima
  atendida `1.7.0`, identificador de chave `gaspar-2026-11`.
- Endereços públicos do manifesto: `https://gaspar.caracore.com.br/latest.json`
  (site) e `https://api.caracore.com.br/releases/gaspar/latest.json` (espelho/gateway).
- A esteira `canal-monitor.yml` confere a cada ~6 horas, sem publicar nada, se o
  site e o espelho respondem, entregam os mesmos bytes assinados e apontam para a
  release mais nova. Quando algo sai disso, a verificação falha e o GitHub avisa.
- O download de atualização só começa com clique do usuário; o aviso mostra tamanho
  e código do pacote antes (reforço da 1.7.6: se o canal não responder, o botão vira
  "Abrir página de download" em vez de sumir sem explicação).

## 5. BlackBox — o que cada linha faz

O BlackBox é a ferramenta opcional que silencia endereços de rastreamento da
Microsoft e do Application Insights escrevendo um **bloco demarcado** no arquivo de
`hosts` do sistema — ele não toca em nenhuma outra linha (inclusive preserva
entradas de Docker/WSL) e é reversível pelo próprio botão "Remover bloqueio".

| | Linha 1.7 (instaladores publicados, inclusive 1.7.6) | Tronco `master` (2.0 em oficina) |
| --- | --- | --- |
| Domínios no bloco | **34** (medido na etiqueta `gaspar-v1.7.6`) | **29** (medido em `origin/master`) |
| Confirmação prévia com a lista completa | **Sim** (lote R-1, desde a 1.7.6) | Ainda não portado |
| Registro datado por operação (`blackbox_log.txt` na pasta de dados) | **Sim** | Ainda não portado |
| Aviso de limpeza antes de desinstalar | **Sim** (janela + manual) | Ainda não portado |

Natureza e responsabilidade (registrada também no roteiro da release): o BlackBox é
utilitário local de conveniência e privacidade, operado por escolha e sob
responsabilidade de quem o usa; não é garantia legal, consultoria jurídica, nem
substitui políticas corporativas ou obrigações de conformidade (LGPD/GDPR) de
softwares de terceiros.

## 6. Guardas do repositório (medidas, não prometidas)

- **Etiquetas de release protegidas** — ruleset
  [`27309988` "Etiquetas de release"](https://github.com/chmulato/caracore-mascote/rules/27309988),
  ativo desde 15/11/2026 sobre `refs/tags/gaspar-v*` e `refs/tags/android-v*`:
  proíbe apagar, reescrever ou mover estas etiquetas, sem lista de exceções.
- **Portão único da master** — `.github/workflows/portao.yml` roda em **todo** pull
  request para a master, sem filtro de caminho: varredura por chave privada no
  conteúdo rastreado, suíte de testes unitários com tela simulada e teto de
  cobertura mínima de 70%. A regra de proteção da master espera exatamente este
  check.
- Esteiras de produto: `gaspar.yml` (empacotamento do desktop nos dois sistemas) e,
  no repositório separado do celular, a esteira do Gasparzinho (código em
  [caracore-gasparzinho](https://github.com/chmulato/caracore-gasparzinho)).

## 7. Licenças por linha (quadro completo)

- **Tronco `master` (2.0 em desenvolvimento):** código sob **GPL-3.0-or-later**
  (relicença registrada em 13/12/2026, commit `255386b`; ver [LICENSE](LICENSE),
  [CONTRIBUTING.md](CONTRIBUTING.md) com DCO e [NOTICE](NOTICE)).
- **Linha 1.7 (todas as releases publicadas de instalador, inclusive a 1.7.6):**
  cortada a partir da 1.7.4, quando o repositório distribuía sob **MIT** — a
  etiqueta `gaspar-v1.7.6` carrega o `LICENSE` MIT, e o metadados do executável
  (`version_info.txt` do instalador) declara "MIT License - Cara Core Informática".
- **Em ambas as linhas:** marca, logotipo, desenho do mascote e textos estão **fora**
  da licença de código (reserva em [NOTICE](NOTICE)).

## 8. Trilha de auditoria

- [Página de releases](https://github.com/chmulato/caracore-mascote/releases) — 1.7.6
  publicada, 1.7.5 em rascunho, anteriores datadas.
- Etiquetas: [`gaspar-v1.7.6`](https://github.com/chmulato/caracore-mascote/tree/gaspar-v1.7.6)
  e [`gaspar-v1.7.5`](https://github.com/chmulato/caracore-mascote/tree/gaspar-v1.7.5).
- [Esteira do corte 1.7.6](https://github.com/chmulato/caracore-mascote/actions/runs/52719093386)
  — sucesso, testes verdes nos dois sistemas.
- [Pull request #47](https://github.com/chmulato/caracore-mascote/pull/47) —
  atualização do README na própria branch do corte 1.7.6 (andamento paralelo a este
  documento).
- Wiki oficial: [instalação](https://wiki.caracore.com.br/gaspar/instalacao.html) ·
  [SMS](https://wiki.caracore.com.br/gaspar/sms.html) ·
  [privacidade](https://wiki.caracore.com.br/gaspar/privacidade.html) ·
  [BlackBox](https://wiki.caracore.com.br/gaspar/blackbox.html).
- Guia técnico do tronco: [manual-tecnico/tecnico.md](manual-tecnico/tecnico.md).

---

*Mantido por Cara Core Informática — Christian Vladimir Uhdre Mulato, Campo Largo,
Paraná, Brasil. Documentos públicos com data de medição declarada no topo; números
mudam com cada release e a fonte viva é o próprio repositório.*
