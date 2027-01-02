<p align="center">
  <img src="assets/gaspar.png" alt="Gaspar, o mascote da Cara Core">
</p>

# Gaspar - Mascote Cara Core

O mascote oficial da **Cara Core Informática**: um fantasminha verde-limão que
flutua no canto da tela, pode manter o seu status ativo no Teams e no Slack quando
você liga a simulação, e leva até o celular os SMS pedidos pelo caixa da loja (PDV).

Ele foi feito para ser **discreto**. Não abre janelas por cima do seu trabalho,
não rouba o foco do teclado, não bloqueia cliques e não mexe no mouse enquanto
você está usando o computador. No dia a dia, você mal percebe que ele está lá —
e é assim mesmo.

> **Quer ver por dentro?** Para detalhes técnicos, hashes, verificação e histórico
> de releases, veja o [README_NERD.md](README_NERD.md). Esta página continua sendo
> o guia de uso; a outra é o caderno de transparência do projeto.

|  |  |
| --- | --- |
| Página oficial do projeto | esta página (branch **master**) |
| Versão vigente e recomendada | **1.7.6**, publicada em **30 de dezembro de 2026** |
| Aplicativo do celular | **Gasparzinho**, mantido em repositório separado |
| Código e informações do Gasparzinho | [Repositório do aplicativo](https://github.com/chmulato/caracore-gasparzinho) |
| Download | [Release 1.7.6](https://github.com/chmulato/caracore-mascote/releases/tag/gaspar-v1.7.6) |
| Licença | **GPL-3.0-or-later**, só para o código desta página — os instaladores da linha 1.7 têm licença própria, explicada no [README_NERD.md](README_NERD.md) |
| Plataformas | **Windows 10/11** e **Linux** |
| Empresa | **Cara Core Informática** |
| Titularidade | **Christian Vladimir Uhdre Mulato** e **Cara Core Informática** — marca, mascote, arte e textos com todos os direitos reservados; personagens e artes fora da licença do código, registrados em [NOTICE](NOTICE) |

## O que você baixa hoje

Está publicado e funcionando agora:

- **Gaspar 1.7.6** no computador — Windows, Linux Debian/Ubuntu/Mint e a versão que
  roda sem instalar nada.
- **Aplicativo do celular:** o Gaspar conversa com o Gasparzinho, mantido e
  atualizado em [repositório próprio](https://github.com/chmulato/caracore-gasparzinho).

A **1.7.5 foi apenas um rascunho**: ela ficou pronta na oficina, mas nunca chegou a
ser publicada e foi substituída pela 1.7.6. Se alguém ofereceu a você um instalador
"1.7.5", use a 1.7.6 no lugar.

## Baixar

Escolha o arquivo do sistema que você usa. O download começa ao clicar no link.

| Seu sistema | Arquivo | Baixar |
| --- | --- | --- |
| Windows 10 ou 11 | `GasparSetup-1.7.6.exe` (31 MB) | [Baixar para Windows](https://github.com/chmulato/caracore-mascote/releases/download/gaspar-v1.7.6/GasparSetup-1.7.6.exe) |
| Debian, Ubuntu, Mint e derivados | `gaspar_1.7.6_amd64.deb` (41 MB) | [Baixar para Linux](https://github.com/chmulato/caracore-mascote/releases/download/gaspar-v1.7.6/gaspar_1.7.6_amd64.deb) |
| Qualquer outra distribuição Linux | `Gaspar-1.7.6-amd64.AppImage` (30 MB) | [Baixar a versão sem instalar](https://github.com/chmulato/caracore-mascote/releases/download/gaspar-v1.7.6/Gaspar-1.7.6-amd64.AppImage) |
| Celular Android | Aplicativo Gasparzinho | [Ver o repositório do aplicativo](https://github.com/chmulato/caracore-gasparzinho) |

Os arquivos ficam na página da
[Release 1.7.6](https://github.com/chmulato/caracore-mascote/releases/tag/gaspar-v1.7.6).
A página também traz a lista de conferência dos arquivos: se você não precisa
conferir um download, pode ignorá-la — quem quiser conferir, encontra o passo a
passo no [README_NERD.md](README_NERD.md).

## O que há de novo na 1.7.6

- **O BlackBox conversa antes de mexer:** ao aplicar ou remover o bloqueio de
  vigilância, ele mostra a lista completa de endereços, pede a sua confirmação
  antes de qualquer mudança e avisa que vai pedir permissão de administrador.
- **Registro com data e hora:** cada uso do BlackBox (aplicar, remover, limpar a
  cache, cancelar, falhar) fica anotado em um arquivo de registro na pasta do
  Gaspar, só no seu computador.
- **Aviso de limpeza:** o BlackBox lembra você de remover o bloqueio antes de
  desinstalar o Gaspar, para não deixar sobras para trás.
- **Avisos de atualização mais claros:** quando existe versão nova, o Gaspar mostra
  o tamanho do pacote e as novidades antes de você decidir baixar — e o download só
  começa se você clicar.

O uso de todo dia não mudou: presença discreta, mascote flutuante, aviso de versão
nova e ponte de SMS seguem como sempre.

## Instalar

### Windows

1. Baixe o instalador e dê dois cliques: **Avançar**, **Instalar**, **Concluir**.
2. Abra o Gaspar pelo atalho da Área de Trabalho ou pelo menu Iniciar.
3. Na primeira vez, o painel de configuração abre junto. Ajuste o que quiser e
   clique em **Ocultar** para deixar só o mascote na tela.
4. Para encerrar de verdade, clique com o botão direito no ícone perto do
   relógio e escolha **Sair**.

Se o Windows mostrar o aviso azul, clique em **Mais informações** e depois em
**Executar assim mesmo**. É esperado: o programa vem direto da Cara Core, sem o
selo pago de editor que a Microsoft costuma exigir de quem distribui por fora.

### Linux com gerenciador de pacotes (Debian, Ubuntu, Mint e derivados)

1. Baixe o arquivo e dê dois cliques nele.
2. Confirme a instalação pelo gerenciador de aplicativos do seu sistema.
3. Abra **Gaspar** pelo menu de aplicativos. O **Gaspar BlackBox** aparece no
   mesmo menu.

### Linux em qualquer distribuição, sem instalar

1. Baixe o arquivo, clique com o botão direito, abra **Propriedades**, vá em
   **Permissões** e marque **Permitir executar**.
2. Dê dois cliques no arquivo.

O Gaspar precisa de uma sessão gráfica **X11** (também funciona em **XWayland**).
Em Wayland puro, o mascote pode aparecer com um fundo quadrado e o clique pode
não atravessar.

> Prefere seguir com telas e a lista de arquivos dos dois lados? A
> [página de instalação](https://wiki.caracore.com.br/gaspar/instalacao.html)
> é o guia oficial.

## O que ele faz por você

- **Dá vida à tela:** o mascote flutua e se movimenta suavemente entre os cantos.
- **Mantém seu status ativo, quando você liga a simulação:** Teams e Slack param
  de mostrar você como ausente.
- **Respeita sua ausência:** só age depois de 60 segundos sem mouse ou teclado.
- **Registra o que aconteceu:** você abre os registros pelo botão **Abrir logs**.
- **Envia SMS pelo celular, quando você liga a ponte:** o caixa pede, o Gaspar
  entrega ao celular e o aparelho dispara a mensagem.
- **Desliga a vigilância, se você quiser (opcional):** o BlackBox silencia um
  conjunto de endereços de rastreamento da Microsoft. Ele mostra a lista completa,
  pergunta antes de mexer, anota o que fez e é totalmente reversível.

## O que ele não faz

| Proteção | O que isso significa no dia a dia |
| --- | --- |
| Não rouba o foco | Você continua digitando na janela em que estava. |
| Não bloqueia cliques | Clicar na área do mascote atravessa para o que está atrás dele. |
| Não atrapalha quem está trabalhando | Ele espera você ficar ausente antes de agir. |
| Não mexe no seu mouse | Quando age, faz movimentos curtos e devolve o cursor ao lugar original. |
| Não cobre o painel | Enquanto a janela de configuração está aberta, o mascote fica atrás dela. |
| Não aparece em tela cheia | Em vídeos, jogos e apresentações, ele se esconde e as ações pausam. |
| Não torna a tela ilegível | Ele fica quase transparente quando o cursor se aproxima. |
| Não some sem aviso | Ao fechar o painel, ele continua perto do relógio; só sai quando você escolhe **Sair**. |
| Só pergunta sobre versão nova | O Gaspar consulta o canal oficial da Cara Core para saber se existe atualização. Nenhum dado seu, de venda ou de mensagem sai do computador. |
| Não mexe em outros sistemas | Ele não conversa com Mercado Pago, PlugNotas nem com o caixa da loja; só recebe pedidos de SMS no próprio computador. |

## SMS pelo celular

O Gaspar também faz a ponte entre o caixa da loja (PDV) e um celular Android.
Funciona assim:

1. O caixa pede a mensagem ao Gaspar, no mesmo computador.
2. O Gaspar entrega o pedido ao celular pela rede Wi-Fi da loja.
3. O celular dispara pelo chip e avisa quando o chip aceitou e quando a
   operadora confirmou a entrega.

Na janela **Celular / SMS** você pareia o aparelho lendo um código QR na tela, faz
um envio de teste e acompanha os últimos resultados, com a marca de **enviado** (o
chip aceitou) e **entregue** (a operadora confirmou). O texto da mensagem viaja
fechado: só o computador da loja e o celular pareado conseguem abrir.

Para usar, são três coisas:

1. **Gaspar instalado** no computador.
2. **Gasparzinho instalado** — siga as instruções do próprio aplicativo para
   concluir o pareamento e autorizar o envio de SMS.
3. **Celular e computador na mesma rede Wi-Fi**, com o Gaspar aberto.

Depois disso: abra **Celular / SMS**, marque **Ponte ativa**, clique em
**Parear celular** e leia o QR com o aplicativo do celular. A ponte começa
desligada: a porta do computador só abre depois que você marca **Ponte ativa**.
O pedido só é aceito quando vem do próprio computador, e há limite de mensagens
por número e por dia.

O uso no dia a dia e os limites estão em
[SMS no dia a dia](https://wiki.caracore.com.br/gaspar/sms.html), e o cuidado com
os dados em [Segurança e privacidade](https://wiki.caracore.com.br/gaspar/privacidade.html).

## Conhecendo o painel

O painel é rolável e se ajusta à altura da tela.

### Liga e desliga

| Controle | O que faz |
| --- | --- |
| **Ativar** / **Parar** | Começa ou interrompe as ações do mascote. Vem desligado, e **Ativar** só funciona depois que você escolhe ao menos uma ação (mouse, tecla ou Teams/Slack). |
| **Iniciar simulação ao abrir** | Começa automaticamente quando o app abre. Vem desligado. |
| **Movimentar o mouse** | Liga ou desliga o deslocamento suave do cursor. Vem desligado. |
| **Sinal sonoro** | Toca um som ao final de cada ciclo. Vem desligado. |
| **Gaspar flutuante** | Mostra ou esconde o mascote. |
| **Manter Teams/Slack ativo** | Além da tecla, manda um pequeno sinal de atividade. Vem desligado. |
| **Iniciar com o sistema** | Abre o Gaspar junto com o Windows ou com a sessão Linux, já minimizado. |

### Discrição

| Controle | O que faz |
| --- | --- |
| **Agir somente quando eu estiver ausente** | Recomendado. Espera 60 segundos sem mouse ou teclado. |
| **Pausar em tela cheia** | Esconde o mascote e pausa as ações em vídeos, jogos e apresentações. |
| **Intervalo** | Tempo entre uma ação e outra. Vai de 10 segundos a 1 hora. |
| **Tecla** | Nenhuma (padrão), F15 (recomendada), Shift ou Espaço. Escolha uma tecla ou o mouse para o **Ativar** ter o que fazer. |
| **Opacidade do Gaspar** | De 50% a 100%. O padrão dá o efeito translúcido. |

### Botões

| Botão | O que faz |
| --- | --- |
| **Ocultar** | Esconde o painel e deixa o app perto do relógio. |
| **Tirar o Gaspar da tela** | Remove o mascote da tela. O que estiver ligado continua funcionando. O botão vira **Trazer o Gaspar de volta**. |
| **Celular / SMS** | Abre a ponte de SMS: pareamento, teste e acompanhamento. |
| **BlackBox** | Abre a ferramenta opcional de bloqueio de vigilância. |
| **Abrir logs** | Abre os registros do Gaspar e a pasta onde eles ficam. |
| **Sair** | Encerra o Gaspar de verdade. |

A área de **Status** mostra se o mascote está agindo, quanto falta para a próxima
vez e quantas vezes ele já agiu.

## O ícone perto do relógio

O ícone oferece **Abrir painel**, **Simulação ativa**, **Gaspar flutuante** e
**Sair**. Fechar o painel pelo botão da janela **não encerra o app**: ele
continua ali, com o mascote na tela. Use **Sair** para encerrar de verdade.

## Seus arquivos e sua privacidade

- Configurações e registros ficam **somente no seu computador**.
- O Gaspar consulta apenas o canal oficial de atualização, para saber se existe
  versão nova. Nenhum dado seu, de venda ou de mensagem é enviado.
- As mensagens de SMS circulam entre o seu computador e o seu celular, pela rede
  da loja.
- Se você usar o BlackBox, o registro das operações (com data e hora) fica em um
  arquivo na pasta do Gaspar, também só no seu computador.
- A pasta de dados guarda a chave que pareia o celular: **não compartilhe essa
  pasta** com ninguém.

## Transparência técnica: o BlackBox e o bloqueio de telemetria

O BlackBox é a ferramenta opcional que vem no instalador. Como ele mexe numa
configuração do sistema, a explicação aqui é direta — em tom de manual, sem
eufemismo e sem alarme.

**O que o BlackBox é.** Um utilitário local de conveniência e privacidade, sem
comportamento oculto: não instala serviço, não cria tarefa agendada, não abre
porta de rede, não se copia para fora da pasta do programa, não coleta dado
nenhum e não faz nenhuma requisição de rede por conta própria. O executável
nasce do código aberto deste repositório (`gaspar/blackbox.py` e
`gaspar/telemetry_hosts.py`), auditável linha a linha sob GPL-3.0.

**O mecanismo real.** Ao clicar em "Aplicar bloqueio", ele grava no arquivo
`hosts` do sistema (`C:\Windows\System32\drivers\etc\hosts` no Windows,
`/etc/hosts` no Linux) um único bloco demarcado, entre os marcadores
`# BLOCK TELEMETRIA - INICIO (Cara Core Black-Box)` e `# BLOCK TELEMETRIA - FIM`.
Dentro do bloco, cada linha aponta um endereço de telemetria da Microsoft para
`0.0.0.0` — 34 domínios, o mesmo conjunto na 1.7.4 e na 1.7.6 publicadas; na
linha trunk/v2.0 em oficina a lista já está reduzida para 29. Fora do bloco, o restante do arquivo não é
tocado: reaplicar não duplica e "Remover bloqueio" devolve o conteúdo anterior.
O botão "Atualizar cache DNS" executa `ipconfig /flushdns` (ou o comando
equivalente no Linux) somente quando você clica.

**Quando ele age.** Só por opt-in manual. Nada do BlackBox roda no boot, no
agendador ou durante a instalação — o instalador apenas copia o programa e cria
o atalho de menu. Para gravar, o Windows exige "Sim" na tela oficial do UAC (no
Linux, o `pkexec`); se você recusar, nada muda. Quanto ao escopo do celular: o
app Gasparzinho (repositório `caracore-gasparzinho`) não altera o arquivo
`hosts` do PC, não executa nada por conta própria no computador e não faz
coleta nem bloqueio silencioso de tráfego — ele apenas recebe as mensagens do
computador pareado.

**Dívida da v1.7.4 quitada na 1.7.6.** A 1.7.4 publicada tinha três pontos que
não existiam e ficaram documentados como dívida explícita, não como detalhe
escondido. Desde a 1.7.6 — publicada em 30 de dezembro de 2026 — os três foram
consertados, medidos no código do ramo que gerou o instalador:

1. Hoje há confirmação **antes** da gravação: um diálogo pergunta antes de
   mexer no `hosts`, tanto para aplicar quanto para remover (na 1.7.4 o aviso
   só vinha depois do clique).
2. A janela e a confirmação mostram a lista completa dos 34 endereços, não só a
   contagem — a relação segue em `gaspar/telemetry_hosts.py` e no guia do wiki.
3. Cada ação (aplicar, remover, atualizar cache, cancelar, falhar) fica gravada
   com data e hora em `blackbox_log.txt` na pasta de dados, e a janela lembra de
   remover o bloco ao desligar ou desinstalar.

**Natureza e responsabilidade.** O BlackBox é um utilitário local de
conveniência e privacidade, usado sob responsabilidade de quem o aplica, em
máquina própria ou devidamente autorizada. Ele não constitui garantia legal,
consultoria jurídica, nem isenção de conformidade de terceiros: obrigações da
LGPD, do GDPR ou de políticas corporativas da rede onde o Gaspar roda continuam
valendo e podem exigir autorização do dono da rede antes de qualquer alteração
de configuração.

**Roteiro planejado (sem promessa vinculante de entrega).**

- **O lote de manutenção anunciado como v1.7.5 virou a 1.7.6:** diálogo de
  confirmação antes de gravar, domínios-alvo exibidos na própria janela, log
  datado por ação e aviso de limpeza — tudo já publicado em 30 de dezembro de
  2026. A 1.7.5 nunca foi publicada: não existe nem existirá instalador com
  esse número.
- **v2.0 (prevista para 18 de junho de 2027):** marco futuro e distinto da
  1.7.6 — revisão arquitetural do fluxo e dos controles de telemetria, com
  aviso prévio ao usuário antes de qualquer alteração. A data é planejamento
  editorial do roteiro, não compromisso de entrega.

Este texto descreve o comportamento medido na 1.7.6 publicada e no código do
tronco em oficina. Se o código mudar, a seção muda junto — a lista efetiva de
domínios é sempre a da versão ou fonte auditada no momento (1.7.4: 34;
1.7.6: 34; trunk/v2.0: 29), não o texto deste README.

## O que vem por aí

O que ainda **não** está nos instaladores publicados:

- **Chamada automática do PDV:** o caixa pedir a mensagem ao Gaspar sozinho, ao
  fechar a venda. Hoje o envio parte do painel do Gaspar ou de quem integra o
  caixa.

A próxima grande versão do Gaspar (a **2.0**) está em preparo, com janela prevista
para **18 de junho de 2027**. É planejamento, não promessa: se a data mudar, aviso
prévio vem antes, e enquanto isso a linha 1.7 continua recebendo cuidado. A 1.7.6
não é "versão de transição": ela é a versão vigente e recomendada.

Para atualizar, baixe o instalador novo na página de
[Releases](https://github.com/chmulato/caracore-mascote/releases) e execute por
cima: suas preferências são mantidas.

## Perguntas frequentes

**Ele vai mexer no meu mouse enquanto eu trabalho?**
Não. Com **Agir somente quando eu estiver ausente** marcado, ele espera 60
segundos sem mouse ou teclado. Mesmo quando age, o movimento é curto e o cursor
volta para onde estava.

**Ele aparece durante uma reunião, vídeo ou jogo?**
Não. Com **Pausar em tela cheia** marcado, o mascote se esconde e as ações param
enquanto a tela cheia estiver ativa.

**Como faço para ele sumir da tela?**
Clique em **Tirar o Gaspar da tela**. O mascote some, mas o app continua
funcionando e o que estiver ligado segue ativo. Para voltar, clique em **Trazer o
Gaspar de volta**.

**O Gaspar usa a internet?**
Só para perguntar ao canal oficial se existe versão nova. Nada seu, de venda ou
de mensagem sai do computador, e as mensagens de SMS circulam pela rede da loja.

**Ele mexe nas conexões do Mercado Pago ou do PlugNotas?**
Não. O Gaspar não conversa com esses serviços, não intercepta nada da sua
internet e não altera as configurações de rede do computador.

**O que é o BlackBox? Preciso ser administrador para usar o Gaspar?**
O BlackBox é uma ferramenta opcional que silencia endereços de rastreamento da
Microsoft e do Application Insights. Desde a 1.7.6, ele mostra a lista completa
de endereços, pede a sua confirmação antes de mexer e guarda um registro datado
de cada operação. O bloqueio é reversível e fica só nesses destinos: não inclui
login da Microsoft, loja de extensões nem os sistemas do caixa. Só ele pede
permissão de administrador; o mascote e a ponte de SMS não. A explicação
completa do mecanismo e as ressalvas conhecidas da v1.7.4 estão na seção
**Transparência técnica**, acima. Detalhes em
[BlackBox](https://wiki.caracore.com.br/gaspar/blackbox.html).

**Existe uma versão 1.7.5? Devo instalar?**
Não. A 1.7.5 foi o corte de preparo que virou a 1.7.6: ela nunca foi publicada e
foi substituída. A versão para usar é a **1.7.6**. O histórico completo das
releases está no [README_NERD.md](README_NERD.md).

**Por que o antivírus ou o Windows reclamam?**
O Gaspar não tem o selo pago de editor que o Windows espera ver, e o aviso aparece
por causa disso — não por causa do que o programa faz. Se você baixou o arquivo da
nossa página de download, pode liberar. Se recebeu o arquivo por outro caminho,
não execute.

**Como o Gaspar se atualiza?**
Ele avisa quando existe versão nova e mostra **Atualizar agora**, **Depois**,
**Pular esta versão** e **Ver novidades**, explicando o tamanho do pacote antes de
qualquer download. Nada é instalado sem a sua permissão.
O passo a passo está em [Atualização do Gaspar](https://gaspar.caracore.com.br/atualizacao.html).

**Como desinstalar?**
No Windows, use **Aplicativos instalados** e remova **Gaspar - Mascote Cara
Core**. No Linux, desinstale pelo gerenciador de aplicativos. Se você usa a
versão que não instala nada, basta apagar o arquivo baixado. Se você usa o
BlackBox, abra-o antes de desinstalar e clique em **Remover bloqueio**: o Gaspar
não tira essas entradas sozinho.

## Deu problema

| O que aparece | O que fazer |
| --- | --- |
| O mascote tem um quadrado de fundo no Linux | Sua sessão não é X11. Entre numa sessão X11 ou XWayland. |
| O mouse se mexe enquanto você trabalha | Confirme **Agir somente quando eu estiver ausente**. Se ainda incomodar, desmarque **Movimentar o mouse**. |
| O mascote cobre o painel | Feche e reabra o painel: ele volta para trás. |
| O BlackBox não abre | Use o instalador completo, que traz o Gaspar e o BlackBox. Ele também aparece no menu iniciar. |
| O celular não aparece na janela **Celular / SMS** | Confira a rede Wi-Fi, se o aplicativo está aberto e a bateria do aparelho. O guia de instalação tem o passo a passo. |

## Precisa de ajuda

- **Site oficial:** [gaspar.caracore.com.br](https://gaspar.caracore.com.br/)
- **Instalação no computador e no celular:** [página de instalação](https://wiki.caracore.com.br/gaspar/instalacao.html)
- **SMS no dia a dia:** [guia de SMS](https://wiki.caracore.com.br/gaspar/sms.html)
- **Segurança e privacidade do SMS:** [guia de privacidade](https://wiki.caracore.com.br/gaspar/privacidade.html)
- **Atualização:** [página oficial](https://gaspar.caracore.com.br/atualizacao.html)
- **BlackBox e vigilância:** [guia do BlackBox](https://wiki.caracore.com.br/gaspar/blackbox.html)
- **Detalhes técnicos do projeto:** [README_NERD.md](README_NERD.md) e [guia técnico](manual-tecnico/tecnico.md)

## Licença e Propriedade Intelectual

O **Gaspar** é o utilitário local do computador (nó desktop) da **Cara Core
Informática**: o mascote que mantém o status ativo no Teams e no Slack quando a
simulação é ligada e leva até o celular os SMS pedidos pelo PDV, por meio do
**Gasparzinho**.

O código desta página (branch master, linha 2.0 em desenvolvimento) é distribuído
sob a licença **GNU General Public License, versão 3 (GPL-3.0-or-later)**.
Consulte [LICENSE](LICENSE). Qualquer redistribuição ou modificação distribuída
deve manter o código-fonte aberto sob a mesma licença. Os instaladores publicados
da linha 1.7 (incluindo a 1.7.6) saem de uma linha de manutenção paralela
distribuída sob a licença **MIT** — o quadro completo está no
[README_NERD.md](README_NERD.md).

Desenvolvido e mantido por **Cara Core Informática**.

Vitrine oficial de downloads: [https://download.caracore.com.br](https://download.caracore.com.br)

A marca **Gaspar**, o desenho do mascote, a identidade visual da casa e os textos
desta vitrine e desta documentação são propriedade intelectual exclusiva de
**Christian Vladimir Uhdre Mulato** e da **Cara Core Informática**, com todos os
direitos reservados, protegidos pela Lei de Software (Lei nº 9.609/1998) e pela
Lei de Direitos Autorais (Lei nº 9.610/1998). As licenças do código (GPL na master,
MIT na linha 1.7) alcançam o software; não alcançam a marca, o logotipo, o desenho
do mascote nem os textos.

> **Aviso de Marca:** *CaraCore Gaspar* é uma denominação de software utilitário
> desenvolvida e mantida pela **Cara Core Informática**. O projeto, seu nome e
> sua identidade visual (mascote verde-limão translúcido) são criações próprias
> voltadas à tecnologia local-first e não possuem qualquer vínculo, afiliação,
> endosso ou relação com personagens, obras audiovisuais ou marcas registradas
> de terceiros.

- **Cara Core Informática**
- Autor: Christian Vladimir Uhdre Mulato
- Campo Largo, Paraná - Brasil
- 2026
