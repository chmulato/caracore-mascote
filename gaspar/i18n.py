# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Cara Core Informática - Christian Vladimir Uhdre Mulato

"""Textos da interface do Gaspar em portugues (pt-BR) e ingles (en).

A lingua de fabrica e o portugues do Brasil e todo texto ausente cai de volta
para ele, chave por chave. Chave que nao existe em nenhum catalogo devolve a
propria chave: a tela mostra um rotulo estranho, nunca derruba o painel.

Os textos ficam sem acento de proposito: o repositorio e ASCII puro, e e o mesmo
padrao que as telas ja usavam antes do catalogo.
"""

from __future__ import annotations

IDIOMA_PADRAO = "pt-BR"
IDIOMA_INGLES = "en"
IDIOMAS = (IDIOMA_PADRAO, IDIOMA_INGLES)

#: rotulos da caixa de escolha do idioma; o valor e a chave do catalogo.
ROTULOS_DE_IDIOMA = {
    IDIOMA_PADRAO: "Portugues (Brasil)",
    IDIOMA_INGLES: "English",
}


CATALOGOS: dict[str, dict[str, str]] = {
    IDIOMA_PADRAO: {
        # cabecalho, menu e abas
        "app.brand": "Gaspar 2.0",
        "app.papel": "Protetor de tela da Cara Core",
        "app.dependencia": (
            "Presenca ativa e protetor de tela, com uma porta local de mensagens para "
            "qualquer programa. Pelo celular, o envio precisa do Gasparzinho instalado "
            "e pareado no aparelho."
        ),
        "menu.label": "Menu",
        "menu.inicio": "Inicio - protetor de tela e canais",
        "menu.celular": "Celular e pareamento",
        "menu.email": "Caixa de e-mail",
        "menu.canais": "Canais e permissoes",
        "menu.diagnostico": "Diagnostico",
        "tabs.operacao": "Operacao",
        "tabs.ajustes": "Ajustes",
        # primeira dobra (CTA)
        "hero.titulo": "Comece por aqui",
        "hero.protetor.titulo": "Protetor de tela da Cara Core",
        "hero.cta_texto": (
            "O Gaspar e o protetor de tela da Cara Core Informatica e tambem recebe "
            "mensagens de qualquer programa por uma unica porta local. Para o "
            "envio pelo celular, o Gasparzinho precisa estar instalado e pareado no "
            "celular."
        ),
        "hero.cta_botao": "Abrir celular e pareamento",
        "hero.pdv.titulo": "Seus programas",
        "hero.pdv_texto": (
            "Qualquer programa pede a mensagem ao Gaspar no proprio computador, "
            "por uma unica porta local. Aqui voce abre o celular e o pareamento; os "
            "acessos e as permissoes ficam no menu."
        ),
        "hero.pdv_botao": "Ver canais e permissoes",
        # status e botoes da operacao
        "status.titulo": "Status",
        "status.simulacao": "Simulacao",
        "status.proxima": "Proxima acao",
        "status.ciclos": "Ciclos",
        "status.parada": "Parada",
        "status.ativa": "Ativa",
        "screen.aviso": "A simulacao e a ponte de SMS continuam funcionando sem o mascote na tela.",
        "overlay.tirar": "Tirar o Gaspar da tela",
        "overlay.trazer": "Trazer o Gaspar de volta",
        # ajustes
        "settings.titulo": "Configuracao",
        "settings.intervalo": "Intervalo",
        "settings.segundos": "segundos",
        "settings.tecla": "Tecla",
        "settings.opacidade": "Opacidade do Gaspar",
        "settings.opcao.mouse": "Movimentar o mouse",
        "settings.opcao.som": "Sinal sonoro",
        "settings.opcao.overlay": "Gaspar flutuante",
        "settings.opcao.keep": "Manter Teams/Slack ativo",
        "settings.opcao.system": "Registrar uso de CPU e memoria (local)",
        "settings.opcao.auto": "Iniciar simulacao ao abrir",
        "settings.opcao.idle": "Agir somente quando eu estiver ausente",
        "settings.opcao.fullscreen": "Pausar em tela cheia",
        "settings.opcao.startup": "Iniciar com o sistema",
        "settings.idioma": "Idioma do painel",
        "settings.idioma.dica": (
            "A troca vale na hora para esta janela. A escolha fica guardada e vale "
            "nas proximas aberturas do Gaspar."
        ),
        "update.titulo": "Atualizacao",
        "update.agora": "Atualizar agora",
        "update.depois": "Depois",
        "update.pular": "Pular esta versao",
        "update.novidades": "Ver novidades",
        # acoes e barra da janela
        "actions.ativar": "Ativar",
        "actions.desativar": "Desativar",
        "windowbar.recolher": "Recolher",
        "windowbar.maximizar": "Maximizar",
        "windowbar.restaurar": "Restaurar",
        "windowbar.ocultar": "Ocultar",
        "windowbar.sair": "Sair",
        "windowbar.dica": "O botao X oculta o Gaspar; use Sair para encerrar de vez.",
        # status rapido do cabecalho
        "quick.juncao": "{celular} - {canal}",
        "quick.celular.confirmar": "Celular: a confirmar",
        "quick.celular.desligada": "Celular: pareamento desligado",
        "quick.celular.pareado": "Celular pareado ({host})",
        "quick.celular.aguardando": "Celular: aguardando pareamento",
        "quick.canal.ligado": "Canal 2.0: porta local {porta}",
        "quick.canal.desconhecido": "Canal 2.0: ligado",
        "quick.canal.desligado": "Canal 2.0: desligado",
        # janela dos canais (celular pela rede + caixa de e-mail)
        "canais.titulo_janela": "Gaspar - canais de envio da barra 2.0",
        "canais.titulo_aviso": "Ajustes dos canais",
        "canais.sem_barra": "A barra de mensagens nao esta disponivel neste computador.",
        "canais.rodape": (
            "A senha digitada aqui fica guardada cifrada neste computador e nao aparece "
            "de novo na tela.\n"
            "Deixar a senha em branco mantem a que ja esta guardada.\n"
            "Porta em branco usa a do provedor; servidor de entrada em branco vira o "
            "mesmo nome do servidor que envia, trocando 'smtp' por 'imap'."
        ),
        "canais.provedor_label": "Provedor do e-mail (preenche os servidores para voce)",
        "canais.avancado_mostrar": "Mostrar opcoes avancadas",
        "canais.avancado_ocultar": "Ocultar opcoes avancadas",
        "canais.avancado_titulo": "Opcoes avancadas (raramente precisam de ajuste)",
        "canais.salvar": "Salvar",
        "canais.fechar": "Fechar",
        "canais.campo.ja_guardada": "{rotulo} (ja guardada: deixe em branco para manter)",
        "canais.titulo_erro": "Canais de envio",
        "canais.sem_cofre": (
            "Sem o cofre deste computador nao da para guardar a senha digitada.\n\n"
            "Confira se a pasta de dados do Gaspar esta disponivel e tente de novo. "
            "Nada foi alterado."
        ),
        "testar.titulo": "Testar acesso",
        "testar.sem_barra": "A barra de mensagens nao esta disponivel neste computador.",
        "testar.escolha": "Escolha primeiro por onde cada programa vai enviar as mensagens.",
        "logs.titulo": "Abrir logs",
        "logs.erro": "Nao foi possivel abrir a pasta:\n{erro}",
        "blackbox.titulo": "Gaspar BlackBox",
        "blackbox.sem_exe": "O executavel do BlackBox nao foi encontrado nesta instalacao.",
        "blackbox.erro": "Nao foi possivel abrir o BlackBox:\n{erro}",
        "sim.titulo": "Nada para simular",
        "sim.texto": "Ative ao menos o movimento do mouse ou uma tecla de atividade.",
        "intervalo.titulo": "Intervalo invalido",
        "intervalo.texto": "Informe um numero entre {minimo} e {maximo} segundos.",
        "startup.titulo": "Inicializacao automatica",
        # proximo passo da caixa de e-mail
        "email.falta.user": "digite o e-mail da loja",
        "email.falta.password": "digite a senha de aplicativo que o seu e-mail criou para programas",
        "email.falta.smtp": "digite o e-mail completo acima: eu procuro o servidor sozinho",
        "email.como.funciona": (
            "Como funciona: os programas deste computador falam com o Gaspar por uma "
            "unica porta local. Com o celular na rede, o Gasparzinho entrega a mensagem "
            "na hora; sem o celular, a caixa de e-mail funciona de reserva. Aqui voce "
            "so liga a caixa e digita o e-mail com a senha de aplicativo: o Gaspar "
            "procura o servidor do provedor sozinho e preenche o resto."
        ),
        "email.busca": "Procurando o servidor do seu e-mail...",
        "email.encontrado": "Servidor encontrado: {provedor}",
        "email.nao_encontrado": (
            "O servidor nao veio sozinho. Abra as opcoes avancadas, escolha o provedor "
            "ou preencha os enderecos."
        ),
        "email.invalido": "Digite um e-mail completo (ex.: loja@empresa.com.br) para eu procurar o servidor.",
        "email.falta.imap": "preencha o servidor que recebe para o celular conseguir responder",
        "email.falta.bridge": "traga a chave da ponte do celular pareado, em opcoes avancadas",
        "email.falta.prefixo": "A caixa de e-mail ainda precisa de um ajuste: ",
        "email.falta.sufixo": (
            ". O que voce ja digitou continua guardado; complete e clique em Salvar de novo."
        ),
        # rotulos dos campos dos dois canais
        "campo.ligada": "Este canal esta ligado",
        "campo.host": "Endereco do celular na rede (vazio = procurar)",
        "campo.porta": "Porta do celular na rede (vazio = a do pareamento)",
        "campo.descobrir": "Procurar o celular na rede da loja",
        "campo.exigir_e2e": "So enviar mensagem que apenas o celular sabe abrir",
        "campo.chave_celular": "Chave do celular (vem do pareamento)",
        "campo.segredo": "Segredo do pareamento",
        "campo.enabled": "Esta caixa de e-mail esta ligada",
        "campo.user": "E-mail da loja (a conta que o celular tambem vai ler)",
        "campo.password": "Senha de aplicativo (a que o seu e-mail cria para programas)",
        "campo.smtp_host": "Servidor que envia (saida)",
        "campo.smtp_port": "Porta do servidor que envia (vazio = a do provedor)",
        "campo.imap_host": "Servidor que recebe as respostas (entrada)",
        "campo.imap_port": "Porta do servidor que recebe (vazio = a do provedor)",
        "campo.smtp_security": "Como a conversa com o servidor e protegida",
        "campo.queue_address": "Caixa onde o pedido entra (vazio = a propria conta)",
        "campo.bridge_key": "Chave da ponte",
        # janela do celular / SMS
        "sms.titulo": "Gaspar - Celular / SMS",
        "sms.verificando": "Verificando o pareamento do celular...",
        "sms.ponte_ativa": "Pareamento ativo",
        "sms.cta": (
            "Gaspar e o protetor de tela da Cara Core. Para um programa enviar "
            "pelo celular, instale o Gasparzinho no celular e pareie com este computador. "
            "O segredo e a chave do celular ficam guardados no cofre na hora do pareamento."
        ),
        "sms.procurar": "Procurar celular",
        "sms.parear": "Parear Gasparzinho",
        "sms.avancado_mostrar": "Mostrar ajustes tecnicos",
        "sms.avancado_ocultar": "Ocultar ajustes tecnicos",
        "sms.avancado_titulo": "Ajustes tecnicos do celular",
        "sms.avancado_dica": (
            "So mexa aqui se a rede da loja exigir. O pareamento preenche estes campos "
            "sozinho; a porta em branco usa a do proprio Gasparzinho."
        ),
        "sms.salvar_avancado": "Salvar ajustes tecnicos",
        "sms.porta_invalida": (
            "A porta do celular precisa ser um numero entre 1 e 65535.\n\n"
            "Nada foi alterado."
        ),
        "sms.ultimos_envios": (
            "Ultimos envios  |  enviado  .  falhou  .  em duvida"
        ),
        "sms.fechar": "Fechar",
        "sms.rodape": (
            "O conteudo vai cifrado de ponta a ponta e a fila guarda so o necessario."
        ),
        "sms.sem_ponte": "Pareamento do celular indisponivel",
        "sms.dependencia_ausente": "Dependencia ausente: {erro}",
        "sms.nenhum_envio": "Nenhum envio registrado.",
        "sms.procurando": "Procurando celular na rede...",
        "sms.encontrado": "Celular encontrado em {host}.",
        "sms.nao_encontrado": "Celular nao encontrado. Confira o app e a rede Wi-Fi.",
        "sms.status_desligada": "Pareamento do celular desligado",
        "sms.status_pareado": "Celular pareado - {host}",
        "sms.rede_local": "rede local",
        "sms.status_sem_pareamento": "Celular ainda nao pareado",
        "sms.det_fila": "fila {n}",
        "sms.det_enviados": "enviados {n}",
        "sms.det_incertos": "em duvida {n}",
        "sms.det_falhas": "falhas {n}",
        "sms.det_pareado": "pareado {quando} ({sms}, {bateria})",
        "sms.sms_ok": "SMS ok",
        "sms.sms_negado": "SMS negado",
        "sms.bateria_ok": "bateria ok",
        "sms.bateria_otimizada": "bateria otimizada",
        "sms.e2e": "cifrado ponta a ponta ({fingerprint})",
        "sms.sem_chave_celular": "sem chave do celular",
        # barra 2.0 dentro da aba do celular
        "msg.titulo": "Mensagens pelo computador (barra 2.0)",
        "msg.indisponivel": "Indisponivel neste computador: {erro}",
        "msg.dependencia": (
            "Qualquer programa envia por este computador quando o canal "
            "escolhido esta ligado. Pelo celular, o envio so funciona com o Gasparzinho "
            "instalado e pareado no celular."
        ),
        "msg.ligar": "Ligar a barra de mensagens",
        "msg.testar": "Testar acesso",
        "msg.criar": "Criar acesso de programa",
        "msg.ajustar": "Ajustar celular e caixa de e-mail",
        "msg.sem_teste": "Nenhum teste de acesso ainda. Ele nao envia mensagem nenhuma a ninguem.",
        "msg.envia_por": "{origem} envia por:",
        "msg.lendo": "{origem}: ainda lendo os ajustes da barra.",
        "msg.sem_canal": "{origem} nao envia mensagens.",
        "msg.linha": "{origem} por {meio}: ",
        "msg.barra_desligada": "a barra esta desligada, nada sai.",
        "msg.barra_nao_subiu": "a barra nao conseguiu subir (veja o registro de eventos).",
        "msg.pronto": "pronto para enviar",
        "msg.nao_pronto": "ainda nao esta pronto: {motivo}",
        "msg.sem_motivo": "sem motivo informado",
        "msg.motivo_nao_informado": "motivo nao informado",
        "msg.ultimo_teste": "Ultimo teste de acesso - {partes}",
        "msg.conferindo": "conferindo {meio}...",
        "msg.conferindo_agora": "{origem} por {meio}: conferindo agora...",
        "msg.acesso_conferido": "acesso conferido",
        "msg.sem_acesso": "sem acesso: {motivo}",
        "msg.sonda_canal_nao_montou": "nao deu para preparar o canal com os ajustes salvos",
        "msg.sonda_falhou": "a verificacao nao terminou: {erro}",
        # janela do QR de pareamento
        "qr.titulo": "Parear celular",
        "qr.instrucoes": (
            "1. No celular, abra o Gasparzinho.\n"
            "2. Toque no botao de leitura de QR.\n"
            "3. Aponte para o codigo abaixo.\n"
            "O celular cria a propria chave e o conteudo passa a ir cifrado.\n"
            "Sem o Gasparzinho instalado e pareado, o envio nao funciona."
        ),
        "qr.gerando": "Gerando QR...",
        "qr.validade": "O codigo vale por 15 minutos.",
        "qr.gerar_novo": "Gerar novo QR",
        "qr.fechar": "Fechar",
        "qr.erro": "Nao foi possivel gerar o QR:\n{erro}",
        # dialogos da janela do celular
        "dlg.celular": "Celular",
        "dlg.sem_ponte": "O pareamento do celular nao esta disponivel.",
        "dlg.pareamento": "Pareamento",
        "dlg.ligue_para_parear": "Ligue o pareamento do celular antes de parear o Gasparzinho.",
        # janela de acesso de programa
        "acesso.titulo": "Acesso de programa",
        "acesso.janela": "Gaspar - acesso de programa",
        "acesso.sem_barra": "A barra de mensagens nao esta disponivel neste computador.",
        "acesso.explicacao": (
            "Esta chave e o que o programa mostra ao Gaspar.\n"
            "Ela aparece uma unica vez, aqui na tela: o Gaspar nao guarda o texto dela."
        ),
        "acesso.fechar": "Fechar",
        "acesso.chave_id": "Chave do programa",
        "acesso.mostrar": "mostrar",
        "acesso.copiar": "Copiar",
        "acesso.confirmar": "Vou copiar a chave agora, na hora.",
        "acesso.criar": "Criar acesso",
        "acesso.revogar": "Revogar acesso",
        "acesso.cadastro": "Programa fora da lista",
        "acesso.codigo": "Codigo do programa:",
        "acesso.acrescentar": "Acrescentar",
        "acesso.cadastro_dica": (
            "Para um programa que o Gaspar ainda nao conhece: de 1 a 32 caracteres, "
            "comeca com letra ou digito e aceita letras, digitos, ponto, hifen ou _ "
            "(ex.: balcao)."
        ),
        "acesso.codigo_invalido": (
            "Esse codigo nao serve para a barra de mensagens.\n\n"
            "Use de 1 a 32 caracteres: comece com letra ou digito e siga com letras, "
            "digitos, ponto, hifen ou _ (ex.: balcao)."
        ),
        "acesso.ja_na_lista": "{nome} ja esta na lista desta janela.",
        "acesso.nao_gravou": (
            "{nome} nao foi acrescentado: o Gaspar nao conseguiu gravar os ajustes."
        ),
        "acesso.estado_criado": "{nome}: acesso criado em {hora}.",
        "acesso.estado_sem_acesso": "{nome}: ainda nao tem acesso criado.",
        "acesso.precisa_confirmar": (
            "Marque primeiro a caixa que diz que voce vai copiar a chave agora."
        ),
        "acesso.girar": (
            "{nome} ja tem um acesso criado.\n\n"
            "Criar de novo troca a chave: o programa que usa a chave antiga "
            "para de funcionar ate receber a nova.\n\nCriar um acesso novo mesmo assim?"
        ),
        "acesso.manter": (
            "{nome} manteve o acesso que ja existia. Nenhuma chave foi criada."
        ),
        "acesso.fila_nao_abriu": "O acesso nao foi criado: a fila da barra nao abriu.",
        "acesso.criado_agora": (
            "{nome}: acesso criado em {hora}. Copie a chave agora e feche esta janela."
        ),
        "acesso.revogar_pergunta": (
            "Revogar tirara {nome} do ar: a chave atual passa a ser recusada.\n\n"
            "Revogar agora?"
        ),
        "acesso.revogar_fila": "O acesso nao foi revogado: a fila da barra nao abriu.",
        "acesso.nada_copiar": "Nada para copiar ainda: crie o acesso primeiro.",
        "acesso.clipboard": (
            "A area de transferencia deste computador nao respondeu. Digite a chave no programa."
        ),
        "acesso.copiada": (
            "Chave {tipo} copiada. Cole no programa e feche esta janela depois."
        ),
        "acesso.tipo_id": "do programa",
        "acesso.apelido": "Acesso {n}",
        "acesso.agora": "agora",
        # janela de registros
        "logs.janela": "Gaspar - Registros",
        "logs.eventos": "Eventos",
        "logs.sistema": "Sistema",
        "logs.abrir_pasta": "Abrir pasta de dados",
        "logs.fechar": "Fechar",
    },
    IDIOMA_INGLES: {
        "app.brand": "Gaspar 2.0",
        "app.papel": "Cara Core screen protector",
        "app.dependencia": (
            "Keeps presence active and protects the screen, with a local message port "
            "for any program. Through the phone, sending needs Gasparzinho "
            "installed and paired on the device."
        ),
        "menu.label": "Menu",
        "menu.inicio": "Home - screen protector and channels",
        "menu.celular": "Phone and pairing",
        "menu.email": "Mailbox",
        "menu.canais": "Channels and permissions",
        "menu.diagnostico": "Diagnostics",
        "tabs.operacao": "Operation",
        "tabs.ajustes": "Settings",
        "hero.titulo": "Start here",
        "hero.protetor.titulo": "Cara Core screen protector",
        "hero.cta_texto": (
            "Gaspar is the Cara Core screen protector and also receives messages from "
            "any program through a single local port. To send through the phone, "
            "Gasparzinho must be installed and paired on the phone."
        ),
        "hero.cta_botao": "Open phone and pairing",
        "hero.pdv.titulo": "Your programs",
        "hero.pdv_texto": (
            "Any program asks Gaspar for the message on this computer, through a "
            "single local port. Here you open the phone and the pairing; the access "
            "entries and the permissions stay in the menu."
        ),
        "hero.pdv_botao": "See channels and permissions",
        "status.titulo": "Status",
        "status.simulacao": "Simulation",
        "status.proxima": "Next action",
        "status.ciclos": "Cycles",
        "status.parada": "Stopped",
        "status.ativa": "Running",
        "screen.aviso": "The simulation and the SMS bridge keep working without the mascot on screen.",
        "overlay.tirar": "Take Gaspar off the screen",
        "overlay.trazer": "Bring Gaspar back",
        "settings.titulo": "Settings",
        "settings.intervalo": "Interval",
        "settings.segundos": "seconds",
        "settings.tecla": "Key",
        "settings.opacidade": "Gaspar opacity",
        "settings.opcao.mouse": "Move the mouse",
        "settings.opcao.som": "Sound alert",
        "settings.opcao.overlay": "Floating Gaspar",
        "settings.opcao.keep": "Keep Teams/Slack active",
        "settings.opcao.system": "Record CPU and memory usage (local)",
        "settings.opcao.auto": "Start simulation when opening",
        "settings.opcao.idle": "Act only when I am away",
        "settings.opcao.fullscreen": "Pause in full screen",
        "settings.opcao.startup": "Start with the system",
        "settings.idioma": "Panel language",
        "settings.idioma.dica": (
            "The change applies to this window right away. The choice is saved and "
            "applies the next time Gaspar opens."
        ),
        "update.titulo": "Update",
        "update.agora": "Update now",
        "update.depois": "Later",
        "update.pular": "Skip this version",
        "update.novidades": "See what's new",
        "actions.ativar": "Activate",
        "actions.desativar": "Deactivate",
        "windowbar.recolher": "Minimize",
        "windowbar.maximizar": "Maximize",
        "windowbar.restaurar": "Restore",
        "windowbar.ocultar": "Hide",
        "windowbar.sair": "Exit",
        "windowbar.dica": "The X button hides Gaspar; use Exit to close it for good.",
        "quick.juncao": "{celular} - {canal}",
        "quick.celular.confirmar": "Phone: to be confirmed",
        "quick.celular.desligada": "Phone: pairing off",
        "quick.celular.pareado": "Phone paired ({host})",
        "quick.celular.aguardando": "Phone: waiting for pairing",
        "quick.canal.ligado": "Channel 2.0: local port {porta}",
        "quick.canal.desconhecido": "Channel 2.0: on",
        "quick.canal.desligado": "Channel 2.0: off",
        "canais.titulo_janela": "Gaspar - sending channels of bar 2.0",
        "canais.titulo_aviso": "Channel settings",
        "canais.sem_barra": "The messaging bar is not available on this computer.",
        "canais.rodape": (
            "The password typed here is stored encrypted on this computer and never "
            "shows on screen again.\n"
            "Leaving the password blank keeps the one already stored.\n"
            "A blank port uses the provider's; a blank incoming server becomes the same "
            "name as the outgoing one, with 'smtp' replaced by 'imap'."
        ),
        "canais.provedor_label": "E-mail provider (fills the servers for you)",
        "canais.avancado_mostrar": "Show advanced options",
        "canais.avancado_ocultar": "Hide advanced options",
        "canais.avancado_titulo": "Advanced options (rarely need changes)",
        "canais.salvar": "Save",
        "canais.fechar": "Close",
        "canais.campo.ja_guardada": "{rotulo} (already stored: leave blank to keep it)",
        "canais.titulo_erro": "Sending channels",
        "canais.sem_cofre": (
            "Without this computer's vault the typed password cannot be stored.\n\n"
            "Check that the Gaspar data folder is available and try again. "
            "Nothing was changed."
        ),
        "testar.titulo": "Test access",
        "testar.sem_barra": "The messaging bar is not available on this computer.",
        "testar.escolha": "First choose where each program will send its messages.",
        "logs.titulo": "Open logs",
        "logs.erro": "Could not open the folder:\n{erro}",
        "blackbox.titulo": "Gaspar BlackBox",
        "blackbox.sem_exe": "The BlackBox executable was not found in this installation.",
        "blackbox.erro": "Could not open BlackBox:\n{erro}",
        "sim.titulo": "Nothing to simulate",
        "sim.texto": "Turn on at least the mouse movement or an activity key.",
        "intervalo.titulo": "Invalid interval",
        "intervalo.texto": "Enter a number between {minimo} and {maximo} seconds.",
        "startup.titulo": "Automatic startup",
        "email.falta.user": "enter the store e-mail",
        "email.falta.password": "enter the app password your e-mail created for programs",
        "email.falta.smtp": "enter the full e-mail above: I will find the server myself",
        "email.como.funciona": (
            "How it works: programs on this computer talk to Gaspar through a single "
            "local port. With the phone on the network, Gasparzinho delivers the "
            "message right away; without the phone, the e-mail box works as the "
            "backup. Here you only switch the box on and type the e-mail with the "
            "app password: Gaspar finds the provider server and fills in the rest."
        ),
        "email.busca": "Looking for your e-mail server...",
        "email.encontrado": "Server found: {provedor}",
        "email.nao_encontrado": (
            "The server did not come on its own. Open the advanced options, pick the "
            "provider or fill in the addresses."
        ),
        "email.invalido": "Type a full e-mail (e.g. store@company.com) so I can find the server.",
        "email.falta.imap": "fill the incoming server so the phone can reply",
        "email.falta.bridge": "bring the bridge key from the paired phone, under advanced options",
        "email.falta.prefixo": "The mailbox still needs one adjustment: ",
        "email.falta.sufixo": (
            ". Everything you typed is still saved; complete it and click Save again."
        ),
        "campo.ligada": "This channel is on",
        "campo.host": "Phone address on the network (blank = search)",
        "campo.porta": "Phone port on the network (blank = the one from pairing)",
        "campo.descobrir": "Search for the phone on the store network",
        "campo.exigir_e2e": "Only send messages that just the phone can open",
        "campo.chave_celular": "Phone key (comes from pairing)",
        "campo.segredo": "Pairing secret",
        "campo.enabled": "This mailbox is on",
        "campo.user": "Store e-mail (the account the phone will also read)",
        "campo.password": "App password (the one your e-mail creates for programs)",
        "campo.smtp_host": "Server that sends (outgoing)",
        "campo.smtp_port": "Port of the sending server (blank = the provider's)",
        "campo.imap_host": "Server that receives replies (incoming)",
        "campo.imap_port": "Port of the receiving server (blank = the provider's)",
        "campo.smtp_security": "How the conversation with the server is protected",
        "campo.queue_address": "Mailbox where the request arrives (blank = the account itself)",
        "campo.bridge_key": "Bridge key",
        "sms.titulo": "Gaspar - Phone / SMS",
        "sms.verificando": "Checking the phone pairing...",
        "sms.ponte_ativa": "Pairing on",
        "sms.cta": (
            "Gaspar is the Cara Core screen protector. For a program to send "
            "through the phone, install Gasparzinho on the phone and pair it with this "
            "computer. The secret and the phone key are stored in the vault during pairing."
        ),
        "sms.procurar": "Find phone",
        "sms.parear": "Pair Gasparzinho",
        "sms.avancado_mostrar": "Show technical settings",
        "sms.avancado_ocultar": "Hide technical settings",
        "sms.avancado_titulo": "Technical phone settings",
        "sms.avancado_dica": (
            "Only touch this if the store network requires it. Pairing fills these "
            "fields by itself; a blank port uses the one from Gasparzinho itself."
        ),
        "sms.salvar_avancado": "Save technical settings",
        "sms.porta_invalida": (
            "The phone port must be a number between 1 and 65535.\n\n"
            "Nothing was changed."
        ),
        "sms.ultimos_envios": (
            "Recent sends  |  sent  .  failed  .  in doubt"
        ),
        "sms.fechar": "Close",
        "sms.rodape": (
            "The content travels end-to-end encrypted and the queue keeps only what is needed."
        ),
        "sms.sem_ponte": "Phone pairing unavailable",
        "sms.dependencia_ausente": "Missing dependency: {erro}",
        "sms.nenhum_envio": "No send recorded.",
        "sms.procurando": "Looking for the phone on the network...",
        "sms.encontrado": "Phone found at {host}.",
        "sms.nao_encontrado": "Phone not found. Check the app and the Wi-Fi network.",
        "sms.status_desligada": "Phone pairing off",
        "sms.status_pareado": "Phone paired - {host}",
        "sms.rede_local": "local network",
        "sms.status_sem_pareamento": "Phone not paired yet",
        "sms.det_fila": "queued {n}",
        "sms.det_enviados": "sent {n}",
        "sms.det_incertos": "in doubt {n}",
        "sms.det_falhas": "failures {n}",
        "sms.det_pareado": "paired {quando} ({sms}, {bateria})",
        "sms.sms_ok": "SMS ok",
        "sms.sms_negado": "SMS denied",
        "sms.bateria_ok": "battery ok",
        "sms.bateria_otimizada": "battery optimized",
        "sms.e2e": "end-to-end encrypted ({fingerprint})",
        "sms.sem_chave_celular": "no phone key",
        "msg.titulo": "Messages through the computer (2.0 bar)",
        "msg.indisponivel": "Unavailable on this computer: {erro}",
        "msg.dependencia": (
            "Any program sends through this computer when the chosen channel is "
            "on. Through the phone, sending only works with Gasparzinho installed and "
            "paired on the phone."
        ),
        "msg.ligar": "Turn on the message bar",
        "msg.testar": "Test access",
        "msg.criar": "Create program access",
        "msg.ajustar": "Adjust phone and mailbox",
        "msg.sem_teste": "No access test yet. It does not send any message to anyone.",
        "msg.envia_por": "{origem} sends through:",
        "msg.lendo": "{origem}: still reading the bar settings.",
        "msg.sem_canal": "{origem} does not send messages.",
        "msg.linha": "{origem} through {meio}: ",
        "msg.barra_desligada": "the bar is off, nothing leaves.",
        "msg.barra_nao_subiu": "the bar could not start (see the event log).",
        "msg.pronto": "ready to send",
        "msg.nao_pronto": "not ready yet: {motivo}",
        "msg.sem_motivo": "no reason informed",
        "msg.motivo_nao_informado": "reason not given",
        "msg.ultimo_teste": "Last access test - {partes}",
        "msg.conferindo": "checking {meio}...",
        "msg.conferindo_agora": "{origem} through {meio}: checking now...",
        "msg.acesso_conferido": "access confirmed",
        "msg.sem_acesso": "no access: {motivo}",
        "msg.sonda_canal_nao_montou": "could not prepare the channel with the saved settings",
        "msg.sonda_falhou": "the check did not finish: {erro}",
        "qr.titulo": "Pair phone",
        "qr.instrucoes": (
            "1. On the phone, open Gasparzinho.\n"
            "2. Tap the QR reading button.\n"
            "3. Point at the code below.\n"
            "The phone creates its own key and the content starts traveling encrypted.\n"
            "Without Gasparzinho installed and paired, sending does not work."
        ),
        "qr.gerando": "Generating QR...",
        "qr.validade": "The code is valid for 15 minutes.",
        "qr.gerar_novo": "Generate new QR",
        "qr.fechar": "Close",
        "qr.erro": "Could not generate the QR:\n{erro}",
        "dlg.celular": "Phone",
        "dlg.sem_ponte": "The phone pairing is not available.",
        "dlg.pareamento": "Pairing",
        "dlg.ligue_para_parear": "Turn on the phone pairing before pairing Gasparzinho.",
        "acesso.titulo": "Program access",
        "acesso.janela": "Gaspar - program access",
        "acesso.sem_barra": "The message bar is not available on this computer.",
        "acesso.explicacao": (
            "This key is what the program shows to Gaspar.\n"
            "It appears only once, here on screen: Gaspar does not keep its text."
        ),
        "acesso.fechar": "Close",
        "acesso.chave_id": "Program key",
        "acesso.mostrar": "show",
        "acesso.copiar": "Copy",
        "acesso.confirmar": "I will copy the key right now.",
        "acesso.criar": "Create access",
        "acesso.revogar": "Revoke access",
        "acesso.cadastro": "Program outside the list",
        "acesso.codigo": "Program code:",
        "acesso.acrescentar": "Add",
        "acesso.cadastro_dica": (
            "For a program Gaspar does not know yet: 1 to 32 characters, start with a "
            "letter or digit and use letters, digits, dot, hyphen or _ (e.g. counter)."
        ),
        "acesso.codigo_invalido": (
            "That code does not work for the message bar.\n\n"
            "Use 1 to 32 characters: start with a letter or digit and continue with "
            "letters, digits, dot, hyphen or _ (e.g. counter)."
        ),
        "acesso.ja_na_lista": "{nome} is already in the list of this window.",
        "acesso.nao_gravou": (
            "{nome} was not added: Gaspar could not save the settings."
        ),
        "acesso.estado_criado": "{nome}: access created on {hora}.",
        "acesso.estado_sem_acesso": "{nome}: no access created yet.",
        "acesso.precisa_confirmar": (
            "First check the box that says you will copy the key right now."
        ),
        "acesso.girar": (
            "{nome} already has an access created.\n\n"
            "Creating again swaps the key: the program using the old key stops "
            "working until it receives the new one.\n\nCreate a new access anyway?"
        ),
        "acesso.manter": (
            "{nome} kept the access that already existed. No key was created."
        ),
        "acesso.fila_nao_abriu": "The access was not created: the bar queue did not open.",
        "acesso.criado_agora": (
            "{nome}: access created on {hora}. Copy the key now and close this window."
        ),
        "acesso.revogar_pergunta": (
            "Revoking will take {nome} off the air: the current key starts being refused.\n\n"
            "Revoke now?"
        ),
        "acesso.revogar_fila": "The access was not revoked: the bar queue did not open.",
        "acesso.nada_copiar": "Nothing to copy yet: create the access first.",
        "acesso.clipboard": (
            "The clipboard of this computer did not respond. Type the key in the program."
        ),
        "acesso.copiada": (
            "Key {tipo} copied. Paste it in the program and close this window afterwards."
        ),
        "acesso.tipo_id": "of the program",
        "acesso.apelido": "Access {n}",
        "acesso.agora": "now",
        "logs.janela": "Gaspar - Records",
        "logs.eventos": "Events",
        "logs.sistema": "System",
        "logs.abrir_pasta": "Open data folder",
        "logs.fechar": "Close",
    },
}


class Tradutor:
    """Resolve uma chave no idioma pedido com queda segura para o pt-BR."""

    def __init__(self, catalogos: dict[str, dict[str, str]] | None = None, idioma: str = IDIOMA_PADRAO):
        self._catalogos = catalogos if catalogos is not None else CATALOGOS
        self.idioma = self._normalizar(idioma)

    @staticmethod
    def _normalizar(idioma: object) -> str:
        texto = str(idioma or "").strip()
        return texto if texto in IDIOMAS else IDIOMA_PADRAO

    def definir_idioma(self, idioma: object) -> str:
        self.idioma = self._normalizar(idioma)
        return self.idioma

    def texto(self, chave: str, **valores: object) -> str:
        base = self._catalogos.get(IDIOMA_PADRAO, {})
        escolhido = self._catalogos.get(self.idioma, {})
        modelo = escolhido.get(chave)
        if modelo is None:
            modelo = base.get(chave, chave)
        if not valores:
            return modelo
        try:
            return modelo.format(**valores)
        except (KeyError, IndexError, ValueError):
            return modelo


TRADUTOR = Tradutor()


def definir_idioma(idioma: object) -> str:
    """Troca o idioma do catalogo em uso e devolve o idioma que ficou valendo."""
    return TRADUTOR.definir_idioma(idioma)


def idioma_atual() -> str:
    return TRADUTOR.idioma


def t(chave: str, **valores: object) -> str:
    return TRADUTOR.texto(chave, **valores)
