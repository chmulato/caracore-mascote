# Cenarios canonicos das regras Android

Esta matriz desdobra os 45 itens do inventario anterior em regras de decisao
independentes. O identificador `RN-xx[a...]` conserva o numero do item original;
os sufixos distinguem decisoes que antes estavam agrupadas. Cada linha e o
unico cenario canonico daquela RN: suas variacoes compartilham um unico
oraculo (resultado observavel). Testes de outras regras podem aparecer no
mesmo fluxo, mas nao sao responsaveis pelo oraculo desta linha.

**Estado**:

* **Implementado**: existem testes especificos para as variacoes descritas.
* **Parcial**: ha teste especifico para parte das variacoes; as faltantes sao
  indicadas na propria linha.
* **Pendente**: nao ha teste especifico para o oraculo descrito; nao significa
  que a funcionalidade esteja ausente.

O estado avalia somente as variacoes e o oraculo especificados, nao a
validacao de plataforma real nem a independencia dos metodos: um metodo pode
conter assercoes para varias RNs. Os metodos citados existem no codigo local;
sua presenca nao implica que tenham sido executados nesta revisao. Testes com servidor local, mocks ou preferencias
simuladas nao comprovam comportamento em aparelho ou servidor real. Testes
ponta a ponta e instrumentados sao **complementares**: nao substituem os testes
especificos indicados abaixo. Cobertura JaCoCo de linhas nao prova cobertura
de decisoes ou de regras de negocio; veja [BUILD.md](BUILD.md).

## Estado da bancada em 2026-12-01

* A suite `testDebugUnitTest`, executada em copia isolada sem configuracao de
  assinatura, terminou com **241 testes, nenhuma falha e nenhum ignorado**.
* O relatorio JaCoCo unitario registrou **1884 de 3913 linhas (48,147202%)**.
  A verificacao de cobertura falhou corretamente: o alvo e **mais de 80%**.
  As classes Java de producao debug compoem o denominador; testes
  instrumentados nao fazem parte desta medicao.
* Esta matriz registra 90 cenarios: 35 implementados, 29 parciais e 26
  pendentes, no escopo dos oraculos e variacoes declarados. Esses numeros
  nao sao uma medicao de cobertura de linhas ou uma garantia de integracao.
* Proximos passos: completar as variacoes parciais e os cenarios pendentes,
  sobretudo servicos e telas Android; acrescentar testes em aparelho para
  permissoes, radio, biometria, Keystore e instalador; executar novamente a
  suite completa e o gate JaCoCo sem excluir classes para atingir a meta.
* Para reproduzir, consultar [BUILD.md](BUILD.md). Como a configuracao Gradle
  pode ler dados locais de assinatura, a validacao acima usou uma copia isolada
  dos arquivos versionados e dos testes, sem configuracao ou chaves de
  assinatura. Nenhum APK foi gerado nessa validacao.

## Ativacao, pareamento e diagnostico

| RN | Cenario canonico: condicoes e variacoes | Oraculo exclusivo | Estado e teste especifico |
|---|---|---|---|
| RN-01a | Preferencia de envio ausente, ativada ou pausada | Valor de ativacao lido apos salvar | Implementado: [SmsPreferencesTest](src/test/java/br/com/caracore/pdv/sms/SmsPreferencesTest.java) `ativacaoEConfirmacaoComecamLigadasEPodemSerPausadas` |
| RN-01b | Preferencia de confirmacao ausente, ativada ou pausada | Valor de confirmacao lido apos salvar | Implementado: [SmsPreferencesTest](src/test/java/br/com/caracore/pdv/sms/SmsPreferencesTest.java) `ativacaoEConfirmacaoComecamLigadasEPodemSerPausadas` |
| RN-02a | Permissao SMS concedida ou negada ao abrir configuracao | Solicitacao de permissao SMS somente quando necessaria | Pendente |
| RN-02b | Resultado da permissao SMS e permissao de notificacao | Fluxo de solicitacao de notificacao apos SMS | Pendente |
| RN-03a | Aparelho com ou sem recurso de telefonia | Instalabilidade conforme requisito do manifesto | Pendente |
| RN-03b | Aparelho com ou sem camera | Instalabilidade conforme camera opcional no manifesto | Pendente |
| RN-04 | Ajuste de economia de bateria solicitado | Acao Android de ajuste apresentada | Pendente |
| RN-05a | Boot com gateway pareado e ativo ou sem uma dessas condicoes | Inicializacao do servico gateway | Pendente |
| RN-05b | Boot com ponte de e-mail ativa ou inativa | Inicializacao do servico da ponte | Pendente |
| RN-06 | Chaves e origens PDV/HUB pareadas, ausentes ou trocadas | Aceitacao do comando apenas pelo pareamento autorizado | Parcial: [PareamentoPorOrigemTest](src/test/java/br/com/caracore/pdv/sms/PareamentoPorOrigemTest.java) `cadaProdutoAbreComaSuaChave`, `origemTrocadaNaoChegaAoRadio`; entrada real pelo servico nao exercitada |
| RN-07a | Chave especifica ausente ou presente com chave legada configurada | Chave escolhida para a origem | Implementado: [SmsPreferencesTest](src/test/java/br/com/caracore/pdv/sms/SmsPreferencesTest.java) `pareamentoPorOrigemSobrescreveLegadoESuaTrocaLimpaRepeticoes` |
| RN-07b | Comando sem origem declarada usa chave que abriu o envelope | Origem atribuida ao comando pelo gateway | Pendente: `PareamentoPorOrigemTest` verifica autorizacao sem origem, nao a atribuicao pelo servico |
| RN-08 | Descoberta UDP com mensagem reconhecida ou alheia | Resposta de descoberta somente para mensagem reconhecida | Pendente |
| RN-09a | Quadro TCP com tamanho zero, negativo, ate 65536 ou maior | Aceitacao ou descarte do quadro pelo gateway | Pendente |
| RN-09b | Recepcao TCP interrompida ou com timeout | Encerramento do atendimento sem despachar comando incompleto | Pendente |
| RN-09c | Envelope de gateway com chave correta, errada ou conteudo alterado | Resultado da autenticacao e abertura da cifra | Parcial: [BridgeCryptoVectorsTest](src/test/java/br/com/caracore/pdv/sms/BridgeCryptoVectorsTest.java) `abreOMesmoPedidoQueOGasparEscreveu`, `chaveDeOutroPareamentoNaoAbreONossoEnvelope`; adulteracao do blob nao exercitada aqui |
| RN-10 | QR de setup com campos obrigatorios validos, ausentes ou porta nao numerica; licenca opcional | Payload interpretado ou `null` | Implementado: [SetupPayloadTest](src/test/java/br/com/caracore/pdv/sms/SetupPayloadTest.java) `aceitaPareamentoComLicencaEFormaEnderecoDoPdv`, `aceitaPareamentoSemLicenca`, `recusaFormatoIncompletoOuDadosObrigatoriosAusentes`; o codigo nao valida faixa de IP nem porta |
| RN-11 | Aplicacao de QR valido ou invalido na tela | Alteracao das preferencias somente para payload aceito | Pendente |
| RN-12a | Diagnostico sem URL ou token, ou com ambos | Aceitacao ou recusa dos dados antes da requisicao | Parcial: [ComunicacaoPdvTest](src/test/java/br/com/caracore/pdv/sms/ComunicacaoPdvTest.java) `diagnosticoRecusaDadosAusentesSemChamarPdv`; campos validos sao exercitados em fluxo integrado |
| RN-12b | PDV responde 2xx, erro HTTP ou falha de rede ao diagnostico | Resultado devolvido pelo diagnostico | Parcial: [ComunicacaoPdvTest](src/test/java/br/com/caracore/pdv/sms/ComunicacaoPdvTest.java) `diagnosticoEnviaCamposEPropagaRespostaDoPdv`; falha de rede pendente |
| RN-13a | Texto de licenca em formatos aceitos, vazio ou invalido | Chave extraida ou ausencia de chave | Parcial: [LicenseSmsTest](src/test/java/br/com/caracore/pdv/sms/LicenseSmsTest.java) `chavePuraEhAceita`, `smsInteiroEhAceito`, `formatoErradoEhRecusado` |
| RN-13b | Licenca ausente, formato ou mes invalido, mes vencido, atual ou futuro | Validade mensal informada | Implementado: [SmsPreferencesTest](src/test/java/br/com/caracore/pdv/sms/SmsPreferencesTest.java) `licencaDoMesAtualOuFuturoEValidaMasVencidaNao`, `licencaAusenteOuComMesInvalidoNaoAtiva` |

## Despacho e comprovantes SMS

| RN | Cenario canonico: condicoes e variacoes | Oraculo exclusivo | Estado e teste especifico |
|---|---|---|---|
| RN-14 | Despacho com app ativo ou inativo | Resultado do portao de ativacao | Implementado: [SmsDispatchTest](src/test/java/br/com/caracore/pdv/sms/SmsDispatchTest.java) `recusaComAppInativo`, `aceitaPedidoValidoEPassaORadioLimpo`; a validade da licenca nao e consultada por esse portao |
| RN-15a | Identificador SMS vazio, nulo ou nao vazio | Aceitacao ou recusa do identificador | Parcial: [SmsDispatchTest](src/test/java/br/com/caracore/pdv/sms/SmsDispatchTest.java) `recusaPedidoSemIdentificador`, `aceitaPedidoValidoEPassaORadioLimpo`; nulo pendente |
| RN-15b | Numero apos limpeza com menos de 10, de 10 a 15 ou mais de 15 caracteres | Aceitacao ou recusa do destino | Implementado: [SmsDispatchTest](src/test/java/br/com/caracore/pdv/sms/SmsDispatchTest.java) `recusaNumeroForaDaFaixaOuSemDigito`, `aceitaLimitesDeNumeroETexto` |
| RN-15c | Texto nulo, ate 480 ou acima de 480 caracteres | Aceitacao ou recusa do texto | Parcial: [SmsDispatchTest](src/test/java/br/com/caracore/pdv/sms/SmsDispatchTest.java) `recusaPedidoIncompleto`, `recusaTextoAcimaDoLimite`, `aceitaLimitesDeNumeroETexto`; texto vazio nao exercitado |
| RN-16a | ID ja conhecido ou novo | Status de repeticao sem novo envio para ID conhecido | Implementado: [SmsDispatchTest](src/test/java/br/com/caracore/pdv/sms/SmsDispatchTest.java) `reenviarPedidoAceitoNaoConsomeNovaCotaNemAcionaRadio`, `aceitaPedidoValidoEPassaORadioLimpo` |
| RN-16b | Sequencia positiva menor, igual ou maior que a ultima, ou nao positiva | Aceitacao ou recusa pela sequencia | Parcial: [SmsDispatchTest](src/test/java/br/com/caracore/pdv/sms/SmsDispatchTest.java) `sequenciaAntigaDeOutroPedidoNaoDisparaSms`, `recusaSequenciaRepisada`, `pedidoSemSequenciaNaoTropecaNaTrava`, `aceitaPedidoValidoEPassaORadioLimpo`; sequencia negativa pendente |
| RN-16c | Historico de IDs com repeticao e acima de 100 registros | IDs retidos e ordem de descarte | Implementado: [SmsPreferencesTest](src/test/java/br/com/caracore/pdv/sms/SmsPreferencesTest.java) `historicoDeIdsLimitaCemEAtualizaARecenciaDoDuplicado` |
| RN-16d | Pareamento substituido ou mantido | Preservacao ou limpeza da sequencia e dos IDs | Implementado: [SmsPreferencesTest](src/test/java/br/com/caracore/pdv/sms/SmsPreferencesTest.java) `alterarPareamentoLimpaSequenciaEIdsMasRepetirNaoLimpa` |
| RN-17a | Cota diaria antes e apos o limite de 300, inclusive mudanca de dia | Aceitacao do consumo da cota | Implementado: [SmsPreferencesTest](src/test/java/br/com/caracore/pdv/sms/SmsPreferencesTest.java) `cotaDiariaAceitaTrezentosPedidosERecusaOProximo`, `cotaDeOutroDiaNaoBloqueiaOPrimeiroPedidoDeHoje` |
| RN-17b | Radio aceita ou falha apos cota liberada | Consumo de uma unidade por tentativa | Implementado: [SmsDispatchTest](src/test/java/br/com/caracore/pdv/sms/SmsDispatchTest.java) `radioQuebradoNaoRegistraOPedido`, `depoisDeFalhaNoRadioMesmoPedidoPodeSerTentadoNovamente` |
| RN-18a | Permissao SMS presente ou negada | Resultado do portao de permissao | Parcial: [SmsDispatchTest](src/test/java/br/com/caracore/pdv/sms/SmsDispatchTest.java) `recusaSemPermissaoDeSms`; permissao real Android pendente |
| RN-18b | Radio aceita ou lanca falha | Registro do pedido apenas apos envio aceito | Implementado: [SmsDispatchTest](src/test/java/br/com/caracore/pdv/sms/SmsDispatchTest.java) `aceitaPedidoValidoEPassaORadioLimpo`, `radioQuebradoNaoRegistraOPedido` |
| RN-19a | Estado do radio traduzido para comprovante de e-mail | Estado traduzido da ponte | Parcial: [EmailEnvelopeTest](src/test/java/br/com/caracore/pdv/sms/EmailEnvelopeTest.java) `traduzOAEstadoDoRadioParaOAEstadoDaPonte`; callbacks reais pendentes |
| RN-19b | Callback de envio ou entrega bem-sucedido ou com erro | Status de SMS registrado pelo receptor Android | Pendente |
| RN-20a | Comprovante LAN sem dados necessarios ou com dados validos | Aceitacao do envio do comprovante | Parcial: [ComunicacaoPdvTest](src/test/java/br/com/caracore/pdv/sms/ComunicacaoPdvTest.java) `comprovanteCifradoRepeteUmaVezEEnviaOsCampos`; recusas por dados ausentes pendentes |
| RN-20b | Primeira tentativa de comprovante falha e segunda tem sucesso ou falha | Numero de tentativas | Parcial: [ComunicacaoPdvTest](src/test/java/br/com/caracore/pdv/sms/ComunicacaoPdvTest.java) `comprovanteCifradoRepeteUmaVezEEnviaOsCampos`; duas falhas pendentes |
| RN-21 | Pedido com trilha Wi-Fi ou e-mail e endereco de retorno presente ou ausente | Canal escolhido para retorno | Parcial: [TrilhaDoPedidoTest](src/test/java/br/com/caracore/pdv/sms/TrilhaDoPedidoTest.java) `oComprovanteVoltaPeloEmailSoQuandoHaParaQuem`; entrega real pendente |

## Confirmacao de operacao

| RN | Cenario canonico: condicoes e variacoes | Oraculo exclusivo | Estado e teste especifico |
|---|---|---|---|
| RN-22a | ID de confirmacao vazio, valido, longo ou com caracteres proibidos | Resultado de validacao do ID | Parcial: [ConfirmationRequestTest](src/test/java/br/com/caracore/pdv/sms/ConfirmationRequestTest.java) `respeitaLimitesDeIdentificadorReferenciaEMotivo`, `recusaIdentificadorComCaracteresInvalidos`; ID vazio pendente |
| RN-22b | Tipo desconto, cancelamento, sangria ou desconhecido | Resultado de validacao do tipo | Implementado: [ConfirmationRequestTest](src/test/java/br/com/caracore/pdv/sms/ConfirmationRequestTest.java) `aceitaLimitesDePrazoEValorParaTodosOsTipos`, `recusaTipoDesconhecido` |
| RN-22c | Referencia vazia, de 1 a 64 caracteres ou acima de 64 | Resultado de validacao da referencia | Implementado: [ConfirmationRequestTest](src/test/java/br/com/caracore/pdv/sms/ConfirmationRequestTest.java) `respeitaLimitesDeIdentificadorReferenciaEMotivo`, `recusaReferenciaVazia` |
| RN-22d | Valor abaixo de zero, nos limites de 0 a 10.000.000 centavos ou acima | Resultado de validacao do valor | Implementado: [ConfirmationRequestTest](src/test/java/br/com/caracore/pdv/sms/ConfirmationRequestTest.java) `aceitaLimitesDePrazoEValorParaTodosOsTipos`, `recusaValorNegativoEPrazosForaDosLimites`, `recusaValorAcimaDoTeto` |
| RN-22e | Motivo com ate 200 ou mais caracteres | Resultado de validacao do motivo | Implementado: [ConfirmationRequestTest](src/test/java/br/com/caracore/pdv/sms/ConfirmationRequestTest.java) `respeitaLimitesDeIdentificadorReferenciaEMotivo` |
| RN-22f | Prazo abaixo de 30, de 30 a 900 ou acima de 900 segundos | Resultado de validacao do prazo | Implementado: [ConfirmationRequestTest](src/test/java/br/com/caracore/pdv/sms/ConfirmationRequestTest.java) `aceitaLimitesDePrazoEValorParaTodosOsTipos`, `recusaValorNegativoEPrazosForaDosLimites` |
| RN-23a | ID de confirmacao novo ou ja presente na fila ou historico | Aceitacao de enfileiramento | Implementado: [ConfirmationStoreTest](src/test/java/br/com/caracore/pdv/sms/ConfirmationStoreTest.java) `pedidoDuplicadoNaoEntraNovamenteNemDepoisDaDecisao` |
| RN-23b | Mais de 20 confirmacoes pendentes | IDs mantidos na fila | Implementado: [ConfirmationStoreTest](src/test/java/br/com/caracore/pdv/sms/ConfirmationStoreTest.java) `filaDePendentesGuardaOsVinteMaisRecentes` |
| RN-23c | Mais de 100 decisoes registradas | IDs mantidos no historico | Implementado: [ConfirmationStoreTest](src/test/java/br/com/caracore/pdv/sms/ConfirmationStoreTest.java) `historicoConservaAsCemDecisoesMaisRecentes` |
| RN-24a | Aprovacao com autenticacao bem-sucedida ou cancelada | Decisao de aprovacao somente apos sucesso | Pendente |
| RN-24b | Negacao confirmada ou cancelada pelo usuario | Registro da decisao de negacao | Pendente |
| RN-24c | Relogio antes, no instante ou apos a expiracao | Indicacao de expiracao | Parcial: [ConfirmationRequestTest](src/test/java/br/com/caracore/pdv/sms/ConfirmationRequestTest.java) `expiraNoPrazo`; instante posterior e registro automatico na tela pendentes |
| RN-25a | Decisao comum ainda nao enviada ou marcada enviada | Presenca na fila de envio | Implementado: [ConfirmationStoreTest](src/test/java/br/com/caracore/pdv/sms/ConfirmationStoreTest.java) `decisaoAguardaEnvioEEnviadaNaoEReenfileirada` |
| RN-25b | Decisao de pedido de teste ou de pedido comum | Inclusao na fila de envio | Implementado: [ConfirmationStoreTest](src/test/java/br/com/caracore/pdv/sms/ConfirmationStoreTest.java) `pedidoDeTesteFicaNoHistoricoMasNaoVaiParaOComputador`, `decisaoAguardaEnvioEEnviadaNaoEReenfileirada` |

## Ponte de e-mail

| RN | Cenario canonico: condicoes e variacoes | Oraculo exclusivo | Estado e teste especifico |
|---|---|---|---|
| RN-26a | Preferencia de ponte ausente, ligada ou desligada | Estado de ativacao lido | Implementado: [EmailPreferenciasTest](src/test/java/br/com/caracore/pdv/sms/EmailPreferenciasTest.java) `ponteIniciaDesligadaEAtivacaoPersiste` |
| RN-26b | Hosts, usuario e senha disponiveis ou ausentes | Indicacao de configuracao completa | Parcial: [EmailPreferenciasTest](src/test/java/br/com/caracore/pdv/sms/EmailPreferenciasTest.java) `configuracaoExigeHostsUsuarioESenhaDisponivel`; senha real do Keystore nao exercitada |
| RN-27a | Senha de e-mail ausente, com formato futuro ou nao decifravel | Estado da senha no cofre de e-mail | Pendente: testes de `CarimboDeFormato` isoladamente nao exercitam o cofre |
| RN-27b | Senha valida gravada e lida no mesmo aparelho | Texto recuperado somente por decifragem do cofre | Pendente |
| RN-28 | Consulta IMAP apos ultimo UID, sem marcar ou apagar mensagens | Comandos IMAP emitidos para leitura | Parcial: [EmailClientsTest](src/test/java/br/com/caracore/pdv/sms/EmailClientsTest.java) `leOsRecadosNovosSemTirarNinguemDaCaixaDeNaoLidos`; servidor real e TLS pendentes |
| RN-29a | Assunto com marca e origem conhecida ou texto alheio | Reconhecimento da origem pelo assunto | Parcial: [EmailEnvelopeTest](src/test/java/br/com/caracore/pdv/sms/EmailEnvelopeTest.java) `reconheceOAssuntoDaPonteEaSuaOrigem` |
| RN-29b | Envelope valido, malformado ou cifrado com outra chave | Resultado da abertura do envelope | Parcial: [EmailEnvelopeTest](src/test/java/br/com/caracore/pdv/sms/EmailEnvelopeTest.java) `leOPedidoQueOGasparEscreveuNoComputador`, `recusaCorpoVazioOuQueNaoEBase64`, `recusaEnvelopeQueNAoAbreComEstaChave` |
| RN-30 | UID de recado recusado seguido de outra leitura | Proximo UID consultado | Parcial: [EmailBridgeTest](src/test/java/br/com/caracore/pdv/sms/EmailBridgeTest.java) `parearDepoisNaoReprocessaEmailCujoUidJaFoiAvancado`; persistencia Android real pendente |
| RN-31a | Comprovantes da mesma referencia em estados sucessivos | Estado conservado na fila | Implementado: [EmailMemoriaTest](src/test/java/br/com/caracore/pdv/sms/EmailMemoriaTest.java) `oEstadoMaisNovoDoMesmoPedidoEoQueFicaNaFila` |
| RN-31b | Fila de comprovantes acima do limite | Comprovantes retidos | Implementado: [EmailMemoriaTest](src/test/java/br/com/caracore/pdv/sms/EmailMemoriaTest.java) `aFilaParaNoLimiteSegurandoOsMaisNovos` |
| RN-31c | Memoria de mensagens lidas acima do limite | Carimbos retidos | Implementado: [EmailMemoriaTest](src/test/java/br/com/caracore/pdv/sms/EmailMemoriaTest.java) `osCarimbosMaisVelhosSaoOsPrimeirosACairem` |
| RN-32 | Volta da ponte com sucesso, falhas consecutivas ou comprovante pendente | Intervalo de espera calculado | Pendente |
| RN-33a | SMTP recusa o comprovante | Permanencia na fila para nova tentativa | Parcial: [EmailBridgeTest](src/test/java/br/com/caracore/pdv/sms/EmailBridgeTest.java) `recusaDoServidorMantemOComprovanteNaFila`; servidor real pendente |
| RN-33b | Conexao SMTP cai apos DATA sem confirmacao | Comprovante nao reenviado automaticamente | Parcial: [EmailBridgeTest](src/test/java/br/com/caracore/pdv/sms/EmailBridgeTest.java) `quedaDepoisDoDataNaoReenviaONemContaComoEnviado`; servidor real pendente |
| RN-34 | Confirmacao de operacao processada pela ponte de e-mail | Ausencia de envio da confirmacao por SMTP | Pendente |

## Wi-Fi, backup e atualizacao

| RN | Cenario canonico: condicoes e variacoes | Oraculo exclusivo | Estado e teste especifico |
|---|---|---|---|
| RN-35 | SSID vazio ou preenchido e senha abaixo de 8, entre 8 e 63, ou acima de 63 caracteres | Aceitacao pela tela de Wi-Fi | Pendente |
| RN-36a | Senha Wi-Fi ausente, em formato futuro ou nao decifravel | Estado da senha no cofre Wi-Fi | Pendente: testes de `CarimboDeFormato` isoladamente nao exercitam o cofre |
| RN-36b | Tentativa de revelar, copiar ou mostrar QR com autenticacao aceita ou cancelada | Execucao da acao somente apos autorizacao | Pendente |
| RN-37a | Conteudo QR Wi-Fi com caracteres normais ou reservados | Payload QR escapado | Implementado: [WifiQrTest](src/test/java/br/com/caracore/pdv/sms/WifiQrTest.java) `payloadSimples`, `escapaCaracteresReservados` |
| RN-37b | Senha revelada e relogio ultrapassa 30 segundos | Senha deixa de ser exibida | Pendente |
| RN-37c | Senha copiada permanece ou e substituida antes de 60 segundos | Limpeza da area de transferencia somente se ainda contem a senha | Pendente |
| RN-38 | Teste TCP ao PDV com conexao bem-sucedida, recusada ou timeout | Estado apresentado na tela | Pendente |
| RN-39a | Broadcast de backup com token ausente, incorreto ou valido | Aceitacao da atualizacao de backup | Implementado: [BackupUpdateReceiverTest](src/test/java/br/com/caracore/pdv/sms/BackupUpdateReceiverTest.java) `ignoraAvisoSemAcaoOuTokenCorreto`, `tokenValidoAtualizaBackupEStatusPadrao` |
| RN-39b | Backup aceito com status ausente, vazio ou informado | Status persistido, `OK` se ausente ou vazio | Parcial: [BackupUpdateReceiverTest](src/test/java/br/com/caracore/pdv/sms/BackupUpdateReceiverTest.java) `tokenValidoAtualizaBackupEStatusPadrao`, `tokenValidoPreservaStatusDeErro`; status vazio pendente |
| RN-40 | Canal desligado ou ligado ao consultar | Abertura de conexao somente com canal ligado | Parcial: [ClienteDeCanalTest](src/test/java/br/com/caracore/pdv/sms/ClienteDeCanalTest.java) `desligadoNaoAbreNenhumaConexao`; estado inicial persistido nao exercitado diretamente |
| RN-41 | Consulta automatica antes ou no limite de 30 minutos e consulta manual forcada dentro do intervalo | Decisao de consultar | Implementado: [ClienteDeCanalTest](src/test/java/br/com/caracore/pdv/sms/ClienteDeCanalTest.java) `duasVoltasSeguidasSaoUmaSoConexao`, `oBotaoForcaUmaVoltaEOPisoValeParaAproxima` |
| RN-42a | Manifesto com assinatura valida, alterada ou de outra chave | Aceitacao da assinatura | Implementado: [ManifestoDoCanalTest](src/test/java/br/com/caracore/pdv/sms/ManifestoDoCanalTest.java) `oManifestoPublicadoConfereComAChavePinada`, `umaLetraTrocadaNoManifestoPublicadoDerrubaAAssinatura`, `assinaturaDeOutroParNaoValeNada` |
| RN-42b | Manifesto valido com ou sem pacote Android | Estado da consulta quanto a disponibilidade do pacote | Parcial: [ClienteDeCanalTest](src/test/java/br/com/caracore/pdv/sms/ClienteDeCanalTest.java) `manifestoPublicadoSemPacoteDoCelularNaoEErro`, `pacoteMaisNovoVemComEnderecoDaLojaEHash`; canal real pendente |
| RN-43a | Pacote com codigo de versao igual, inferior ou superior ao instalado | Indicacao de novidade | Parcial: [ClienteDeCanalTest](src/test/java/br/com/caracore/pdv/sms/ClienteDeCanalTest.java) `quemJaEstaNaVersaoDoCanalNaoRecebeAviso`, `pacoteMaisNovoVemComEnderecoDaLojaEHash`; codigo inferior pendente |
| RN-43b | Versao instalada abaixo, no piso ou acima dele, com pacote novo | Indicacao de atualizacao exigida | Parcial: [ClienteDeCanalTest](src/test/java/br/com/caracore/pdv/sms/ClienteDeCanalTest.java) `versaoAbaixoDoPisoExigeAtualizacao`, `quemEstaNoPisoRecebeOAvisoComum`; acima do piso pendente |
| RN-43c | Versao ignorada pelo usuario com anuncio obrigatorio ou opcional | Indicacao de aviso para a versao ignorada | Implementado: [ClienteDeCanalTest](src/test/java/br/com/caracore/pdv/sms/ClienteDeCanalTest.java) `aPessoaPodePedirParaNaoLembrarDestaVersao`, `anuncioObrigatorioNaoOuveOPedidoParaCalar` |
| RN-44a | URL de origem permitida ou externa para manifesto e pacote | Decisao do portao de host | Parcial: [PortaoDeHostTest](src/test/java/br/com/caracore/pdv/sms/PortaoDeHostTest.java) `oManifestoSoVemDosEnderecosDaCasa`, `oPacotePodeVirDaLojaDaCasaOuDosHostsDoGithub`, `servidorAlheioOuHttpDeForaERrecusado` |
| RN-44b | Redirecionamento permitido, externo, invalido ou acima do teto | Aceitacao do proximo destino | Implementado: [TransporteDoCanalTest](src/test/java/br/com/caracore/pdv/sms/TransporteDoCanalTest.java) `desvioDentroDaCasaESegueAteOFim`, `desvioParaHostDeForaERecusado`, `desvioSemDestinoOuComEsquemaEstranhaORrecusado`, `excessoDeDesviosParaSemChamarDeNovo` |
| RN-44c | Nome de APK permitido ou invalido | Aceitacao do nome para download | Implementado: [DescarregaApkTest](src/test/java/br/com/caracore/pdv/sms/DescarregaApkTest.java) `baixaEGuardaComONomeQueObuildProduz`, `nomeQueObuildNAoProduzErecusadoSemAbrirAConexao` |
| RN-44d | Tamanho do APK igual ou diferente do anunciado, ou acima do teto | Aceitacao do tamanho baixado | Parcial: [DescarregaApkTest](src/test/java/br/com/caracore/pdv/sms/DescarregaApkTest.java) `tamanhoQueNAoBateComAnuncioErecusado`, `pacoteAcimaDoTetoDoCelularErecusado`, `baixaEGuardaComONomeQueObuildProduz`; limite exato pendente |
| RN-44e | Hash do APK baixado ou local igual ou diferente do anunciado | Aceitacao da integridade do arquivo | Implementado: [DescarregaApkTest](src/test/java/br/com/caracore/pdv/sms/DescarregaApkTest.java) `shaDiferenteDoAnunciadoApagaOTrechoEBloqueiaAInstalacao`, `confereArquivoQueJaEstaNoCelular`; a conferencia final do antigo item 45 pertence a esta mesma RN |
| RN-45 | Instalacao com permissao Android concedida ou negada | Abertura do instalador ou solicitacao de permissao | Pendente |

## Evidencia complementar de fluxos

Estes testes percorrem varias regras ou componentes; nao mudam o estado das
RNs acima nem substituem casos especificos:

* [EmailBridgeTest](src/test/java/br/com/caracore/pdv/sms/EmailBridgeTest.java)
  `leOPedidoDaCaixaDevolveOComprovantePelaSaida`: fluxo com servidores simulados.
* [ComunicacaoPdvTest](src/test/java/br/com/caracore/pdv/sms/ComunicacaoPdvTest.java)
  `decisaoFicaPendenteSePdvRecusarEEnviadaAposSucesso`: reenvio com servidor local.
* [ComunicacaoPdvTest](src/test/java/br/com/caracore/pdv/sms/ComunicacaoPdvTest.java)
  `pedidoDeTesteNaoEnviaDadosParaPdv`: fluxo de resposta de teste.

Nao foi identificada uma suite instrumentada em `android/src/androidTest` nesta
arvore. Validacao em aparelho, radio, biometria, Keystore, permissoes,
instalador e interoperabilidade com servicos reais permanece complementar e
pendente; nao ha afirmacao de execucao ponta a ponta neste documento.
