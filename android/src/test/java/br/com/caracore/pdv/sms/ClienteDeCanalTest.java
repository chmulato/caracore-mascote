package br.com.caracore.pdv.sms;

import org.junit.Test;

import java.util.List;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertNotNull;
import static org.junit.Assert.assertNull;
import static org.junit.Assert.assertTrue;

/**
 * O comportamento de quem vai ao canal no celular: so fala quando a pessoa ligou a
 * checagem, nao fala duas vezes seguidas, tenta a reserva quando o gateway cai, guarda
 * o que conferiu e nunca transforma uma falha em popup.
 *
 * O transporte aqui responde na propria maquina e conta cada chamada, entao a prova de
 * "zero conexao" e medida, nao jurada.
 */
public class ClienteDeCanalTest {

    private static final CanalDeTeste.Par PAR = new CanalDeTeste.Par();
    private static final int CODIGO_LOCAL = 9;
    private static final String NOME_LOCAL = "1.9";
    private static final long AGORA = 1764331200L;

    private static ClienteDeCanal cliente(TransporteDoCanal transporte, MemoriaDoCanal memoria) {
        return new ClienteDeCanal(transporte, memoria, CanalDeTeste.BASE64, CODIGO_LOCAL, NOME_LOCAL,
                PAR.chavePublica);
    }

    /** O cliente como a tela monta: sem chave dita, vale o pin da casa. */
    private static ClienteDeCanal clienteComAPinDaCasa(TransporteDoCanal transporte, MemoriaDoCanal memoria) {
        return new ClienteDeCanal(transporte, memoria, CanalDeTeste.BASE64, CODIGO_LOCAL, NOME_LOCAL);
    }

    private static String anuncioNovo(int codigoDoPacote, String nome) {
        return PAR.envelope(CanalDeTeste.comApk(nome, CanalDeTeste.apkBom(codigoDoPacote, nome)));
    }

    /** O mesmo anuncio com piso: quem esta abaixo nao pode escolher ficar. */
    private static String anuncioComPiso(int codigoDoPacote, String nome, String piso) throws Exception {
        org.json.JSONObject payload = CanalDeTeste.comApk(nome, CanalDeTeste.apkBom(codigoDoPacote, nome));
        payload.put("min_supported", piso);
        return PAR.envelope(payload);
    }

    private static MemoriaDoCanal memoriaLigada() {
        MemoriaDoCanal memoria = CanalDeTeste.memoria();
        memoria.ligar(true);
        return memoria;
    }

    // ------------------------------------------------------------- o portao

    /** Desligado, o celular nao abre conexao nenhuma: e o padrao da casa. */
    @Test
    public void desligadoNaoAbreNenhumaConexao() {
        CanalDeTeste.Transporte transporte = new CanalDeTeste.Transporte();
        MemoriaDoCanal memoria = CanalDeTeste.memoria();
        assertFalse("a checagem comeca desligada", memoria.estaLigado());
        ClienteDeCanal.Verificacao v = cliente(transporte, memoria).consultar(true, AGORA);
        assertEquals(ClienteDeCanal.Estado.DESLIGADO, v.estado);
        assertEquals("zero chamadas de rede", 0, transporte.chamadas());
        assertFalse(v.mostraAviso());
    }

    @Test
    public void desligarAChecagemApagaOanuncioGuardado() {
        CanalDeTeste.Transporte transporte = new CanalDeTeste.Transporte();
        transporte.responder(ClienteDeCanal.URL_PRINCIPAL, anuncioNovo(10, "2.1"));
        MemoriaDoCanal memoria = memoriaLigada();
        cliente(transporte, memoria).consultar(true, AGORA);
        assertNotNull(memoria.anuncioDaGuarda(CanalDeTeste.BASE64, PAR.chavePublica));
        memoria.ligar(false);
        assertNull("desligou: a guarda nao pode mais virar aviso", memoria.anuncioDaGuarda(CanalDeTeste.BASE64, PAR.chavePublica));
        assertEquals(ClienteDeCanal.Estado.DESLIGADO, cliente(transporte, memoria).consultar(true, AGORA).estado);
        assertEquals("desligado nao fala mais", 1, transporte.chamadas());
    }

    // ------------------------------------------------------------- novidades

    @Test
    public void pacoteMaisNovoVemComEnderecoDaLojaEHash() {
        CanalDeTeste.Transporte transporte = new CanalDeTeste.Transporte();
        transporte.responder(ClienteDeCanal.URL_PRINCIPAL, anuncioNovo(10, "2.1"));
        ClienteDeCanal.Verificacao v = cliente(transporte, memoriaLigada()).consultar(true, AGORA);
        assertEquals(ClienteDeCanal.Estado.PACOTE_NOVO, v.estado);
        assertTrue(v.mostraAviso());
        assertNotNull(v.anuncio.pacote);
        assertEquals("https://caracore.com.br/downloads/gaspar/pdv-sms-enviar-2.1-release.apk",
                v.anuncio.pacote.url);
        assertEquals(64, v.anuncio.pacote.sha256.length());
        assertEquals("uma chamada basta", 1, transporte.chamadas());
    }

    /** O pedido leva so a versao instalada e o canal: nada que aponte para a pessoa. */
    @Test
    public void oPedidoLevaSoVersaoECanal() {
        CanalDeTeste.Transporte transporte = new CanalDeTeste.Transporte();
        transporte.responder(ClienteDeCanal.URL_PRINCIPAL, anuncioNovo(10, "2.1"));
        cliente(transporte, memoriaLigada()).consultar(true, AGORA);
        List<String> chamadas = transporte.chamadas;
        assertEquals(1, chamadas.size());
        assertEquals(ClienteDeCanal.URL_PRINCIPAL + "?app=gaspar&channel=stable&version_code=9",
                chamadas.get(0));
    }

    @Test
    public void quemJaEstaNaVersaoDoCanalNaoRecebeAviso() {
        CanalDeTeste.Transporte transporte = new CanalDeTeste.Transporte();
        transporte.responder(ClienteDeCanal.URL_PRINCIPAL, anuncioNovo(9, "2.0"));
        ClienteDeCanal.Verificacao v = cliente(transporte, memoriaLigada()).consultar(true, AGORA);
        assertEquals(ClienteDeCanal.Estado.SEM_NOVIDADE, v.estado);
        assertFalse(v.mostraAviso());
    }

    /** O manifesto assinado de hoje nao tem asset de celular: isso nao e erro. */
    @Test
    public void manifestoPublicadoSemPacoteDoCelularNaoEErro() throws Exception {
        CanalDeTeste.Transporte transporte = new CanalDeTeste.Transporte();
        transporte.responder(ClienteDeCanal.URL_PRINCIPAL, CanalDeTeste.recurso("/canal/latest-174.json"));
        ClienteDeCanal.Verificacao v = clienteComAPinDaCasa(transporte, memoriaLigada()).consultar(true, AGORA);
        assertEquals(ClienteDeCanal.Estado.SEM_PACOTE, v.estado);
        assertFalse(v.mostraAviso());
        assertEquals("1.7.4", v.anuncio.versao);
        assertTrue("o publicado de hoje passa na chave pinada: " + v.detalhe,
                v.detalhe.contains("nao anuncia pacote de celular"));
    }

    @Test
    public void aPessoaPodePedirParaNaoLembrarDestaVersao() {
        CanalDeTeste.Transporte transporte = new CanalDeTeste.Transporte();
        transporte.responder(ClienteDeCanal.URL_PRINCIPAL, anuncioNovo(10, "2.1"));
        MemoriaDoCanal memoria = memoriaLigada();
        ClienteDeCanal cliente = cliente(transporte, memoria);
        assertEquals(ClienteDeCanal.Estado.PACOTE_NOVO, cliente.consultar(true, AGORA).estado);
        memoria.pularVersao("2.1");
        assertEquals(ClienteDeCanal.Estado.SEM_NOVIDADE, cliente.consultar(true, AGORA + 3600L).estado);
    }

    /** Obrigatoria nao se manda calar: o "Depois" nao cobre um aviso obrigatorio. */
    @Test
    public void anuncioObrigatorioNaoOuveOPedidoParaCalar() throws Exception {
        CanalDeTeste.Transporte transporte = new CanalDeTeste.Transporte();
        org.json.JSONObject payload = CanalDeTeste.comApk("2.1", CanalDeTeste.apkBom(10, "2.1"));
        payload.put("mandatory", true);
        transporte.responder(ClienteDeCanal.URL_PRINCIPAL, PAR.envelope(payload));
        MemoriaDoCanal memoria = memoriaLigada();
        memoria.pularVersao("2.1");
        ClienteDeCanal.Verificacao v = cliente(transporte, memoria).consultar(true, AGORA);
        assertEquals(ClienteDeCanal.Estado.PACOTE_NOVO, v.estado);
        assertTrue("aviso obrigatorio nao pode oferecer o Depois", v.exigeAtualizacao());
    }

    // ------------------------------------------------------------- piso de versao

    /** Abaixo do piso publicado, o estado muda e o "Depois" perde a vez. */
    @Test
    public void versaoAbaixoDoPisoExigeAtualizacao() throws Exception {
        CanalDeTeste.Transporte transporte = new CanalDeTeste.Transporte();
        transporte.responder(ClienteDeCanal.URL_PRINCIPAL, anuncioComPiso(10, "2.1", "2.0"));
        MemoriaDoCanal memoria = memoriaLigada();
        ClienteDeCanal.Verificacao v = cliente(transporte, memoria).consultar(true, AGORA);
        assertEquals(ClienteDeCanal.Estado.ABAIXO_DO_PISO, v.estado);
        assertTrue(v.mostraAviso());
        assertTrue(v.exigeAtualizacao());
        memoria.pularVersao("2.1");
        assertEquals("o Depois nao cobre quem esta abaixo do piso", ClienteDeCanal.Estado.ABAIXO_DO_PISO,
                cliente(transporte, memoria).consultar(true, AGORA + 3600L).estado);
    }

    /** No piso, ou acima dele, a vida segue normal e o Depois continua valendo. */
    @Test
    public void quemEstaNoPisoRecebeOAvisoComum() throws Exception {
        CanalDeTeste.Transporte transporte = new CanalDeTeste.Transporte();
        transporte.responder(ClienteDeCanal.URL_PRINCIPAL, anuncioComPiso(10, "2.1", "1.9"));
        ClienteDeCanal.Verificacao v = cliente(transporte, memoriaLigada()).consultar(true, AGORA);
        assertEquals(ClienteDeCanal.Estado.PACOTE_NOVO, v.estado);
        assertFalse("fora do piso e sem mandatory, a pessoa pode pedir Depois", v.exigeAtualizacao());
    }

    /** O piso que o canal nao publicou, ou que nao e numero, nao inventa trava. */
    @Test
    public void pisoAusenteOuSemNumeroDeixaOManifestoNormal() throws Exception {
        CanalDeTeste.Transporte semPiso = new CanalDeTeste.Transporte();
        semPiso.responder(ClienteDeCanal.URL_PRINCIPAL, anuncioComPiso(10, "2.1", ""));
        assertEquals(ClienteDeCanal.Estado.PACOTE_NOVO,
                cliente(semPiso, memoriaLigada()).consultar(true, AGORA).estado);
        CanalDeTeste.Transporte pisoSemNumero = new CanalDeTeste.Transporte();
        pisoSemNumero.responder(ClienteDeCanal.URL_PRINCIPAL, anuncioComPiso(10, "2.1", "beta"));
        assertEquals(ClienteDeCanal.Estado.PACOTE_NOVO,
                cliente(pisoSemNumero, memoriaLigada()).consultar(true, AGORA).estado);
    }

    /** Quem ja esta na versao do canal nao vira refem do piso: nao ha o que baixar. */
    @Test
    public void abaixoDoPisoSemPacoteMaisNovoNaoAvisa() throws Exception {
        CanalDeTeste.Transporte transporte = new CanalDeTeste.Transporte();
        org.json.JSONObject payload = CanalDeTeste.comApk("1.9", CanalDeTeste.apkBom(9, "1.9"));
        payload.put("min_supported", "2.0");
        transporte.responder(ClienteDeCanal.URL_PRINCIPAL, PAR.envelope(payload));
        ClienteDeCanal.Verificacao v = cliente(transporte, memoriaLigada()).consultar(true, AGORA);
        assertEquals(ClienteDeCanal.Estado.SEM_NOVIDADE, v.estado);
        assertFalse(v.mostraAviso());
    }

    // ------------------------------------------------------------- cadencia

    @Test
    public void duasVoltasSeguidasSaoUmaSoConexao() {
        CanalDeTeste.Transporte transporte = new CanalDeTeste.Transporte();
        transporte.responder(ClienteDeCanal.URL_PRINCIPAL, anuncioNovo(10, "2.1"));
        ClienteDeCanal cliente = cliente(transporte, memoriaLigada());
        assertEquals(ClienteDeCanal.Estado.PACOTE_NOVO, cliente.consultar(true, AGORA).estado);
        assertEquals(ClienteDeCanal.Estado.CEDO_DEMAIS, cliente.consultar(false, AGORA + 60L).estado);
        assertEquals("a segunda volta nao falou com ninguem", 1, transporte.chamadas());
        assertEquals(ClienteDeCanal.Estado.PACOTE_NOVO,
                cliente.consultar(false, AGORA + ClienteDeCanal.INTERVALO_MINIMO_SEGUNDOS).estado);
        assertEquals(2, transporte.chamadas());
    }

    /** O botao da tela pode passar por cima do piso, mas o piso volta depois dele. */
    @Test
    public void oBotaoForcaUmaVoltaEOPisoValeParaAproxima() {
        CanalDeTeste.Transporte transporte = new CanalDeTeste.Transporte();
        transporte.responder(ClienteDeCanal.URL_PRINCIPAL, anuncioNovo(10, "2.1"));
        ClienteDeCanal cliente = cliente(transporte, memoriaLigada());
        cliente.consultar(true, AGORA);
        cliente.consultar(true, AGORA + 90L);
        assertEquals("o botao forcado fala mesmo assim", 2, transporte.chamadas());
        assertEquals(ClienteDeCanal.Estado.CEDO_DEMAIS, cliente.consultar(false, AGORA + 100L).estado);
    }

    // ------------------------------------------------------------- queda

    /** Gateway fora do ar: a reserva responde e o veredito e o mesmo. */
    @Test
    public void gatewayForaDoArUsaAreserva() {
        CanalDeTeste.Transporte transporte = new CanalDeTeste.Transporte();
        transporte.falhar(ClienteDeCanal.URL_PRINCIPAL, "sem rota para o gateway");
        transporte.responder(ClienteDeCanal.URL_RESERVA, anuncioNovo(10, "2.1"));
        MemoriaDoCanal memoria = memoriaLigada();
        ClienteDeCanal.Verificacao v = cliente(transporte, memoria).consultar(true, AGORA);
        assertEquals(ClienteDeCanal.Estado.PACOTE_NOVO, v.estado);
        assertEquals(2, transporte.chamadas());
        assertTrue("a guarda diz de onde veio", memoria.origem().startsWith(ClienteDeCanal.URL_RESERVA));
        assertEquals("", memoria.ultimoErro());
    }

    @Test
    public void semInternetNenhumAvisoNovoEMotivoFicaGuardado() {
        CanalDeTeste.Transporte transporte = new CanalDeTeste.Transporte();
        transporte.falhar(ClienteDeCanal.URL_PRINCIPAL, "sem internet");
        transporte.falhar(ClienteDeCanal.URL_RESERVA, "sem internet");
        MemoriaDoCanal memoria = memoriaLigada();
        ClienteDeCanal.Verificacao v = cliente(transporte, memoria).consultar(true, AGORA);
        assertEquals(ClienteDeCanal.Estado.RECUSADO, v.estado);
        assertFalse(v.mostraAviso());
        assertNull(v.anuncio);
        assertTrue(memoria.ultimoErro(), memoria.ultimoErro().contains("sem internet"));
        assertTrue("o piso de meia hora vale ate para a tentativa que falhou",
                !cliente(transporte, memoria).deveConsultar(AGORA + 120L));
    }

    /** A guarda antiga continua valendo depois de uma volta em que nada respondeu. */
    @Test
    public void aQuedaNaoApagaOanuncioJaConferido() {
        CanalDeTeste.Transporte transporte = new CanalDeTeste.Transporte();
        transporte.responder(ClienteDeCanal.URL_PRINCIPAL, anuncioNovo(10, "2.1"));
        MemoriaDoCanal memoria = memoriaLigada();
        ClienteDeCanal cliente = cliente(transporte, memoria);
        assertEquals(ClienteDeCanal.Estado.PACOTE_NOVO, cliente.consultar(true, AGORA).estado);
        transporte.falhar(ClienteDeCanal.URL_PRINCIPAL, "caiu");
        transporte.falhar(ClienteDeCanal.URL_RESERVA, "caiu");
        ClienteDeCanal.Verificacao segunda =
                cliente.consultar(true, AGORA + ClienteDeCanal.INTERVALO_MINIMO_SEGUNDOS);
        assertEquals(ClienteDeCanal.Estado.RECUSADO, segunda.estado);
        assertNotNull("o aviso que ja foi conferido permanece", segunda.anuncio);
        assertEquals("2.1", segunda.anuncio.pacote.nome);
    }

    /** Um manifesto assinado por outro par nunca entra na guarda. */
    @Test
    public void manifestoForjadoNaoEntraNaGuarda() {
        CanalDeTeste.Transporte transporte = new CanalDeTeste.Transporte();
        CanalDeTeste.Par invasor = new CanalDeTeste.Par();
        transporte.responder(ClienteDeCanal.URL_PRINCIPAL, invasor.envelope(
                CanalDeTeste.comApk("9.9", CanalDeTeste.apkBom(99, "9.9"))));
        MemoriaDoCanal memoria = memoriaLigada();
        ClienteDeCanal.Verificacao v = cliente(transporte, memoria).consultar(true, AGORA);
        assertEquals(ClienteDeCanal.Estado.RECUSADO, v.estado);
        assertNull(memoria.anuncioDaGuarda(CanalDeTeste.BASE64, PAR.chavePublica));
    }

    /** Um transporte que estoura fora do roteiro nao derruba a volta inteira. */
    @Test
    public void transporteQueEstouraNaoDerrubaOaplicativo() {
        TransporteDoCanal estoura = new TransporteDoCanal() {
            @Override
            public TransporteDoCanal.Resposta obter(String url) {
                throw new IllegalStateException("exploracao nula de proposito");
            }
        };
        MemoriaDoCanal memoria = memoriaLigada();
        ClienteDeCanal.Verificacao v = cliente(estoura, memoria).consultar(true, AGORA);
        assertEquals(ClienteDeCanal.Estado.RECUSADO, v.estado);
        assertTrue(memoria.ultimoErro(), memoria.ultimoErro().contains("exploracao nula"));
    }

    // ------------------------------------------------------------- memoria

    /** A tela reabre sem falar com ninguem e mostra o que ja foi conferido. */
    @Test
    public void aTelaReabreSemNenhumaConexaNova() {
        CanalDeTeste.Transporte transporte = new CanalDeTeste.Transporte();
        transporte.responder(ClienteDeCanal.URL_PRINCIPAL, anuncioNovo(10, "2.1"));
        MemoriaDoCanal memoria = memoriaLigada();
        cliente(transporte, memoria).consultar(true, AGORA);
        int chamadas = transporte.chamadas();
        assertEquals(ClienteDeCanal.Estado.PACOTE_NOVO, cliente(transporte, memoria).daGuarda().estado);
        assertEquals("reabrir a tela nao fala com ninguem", chamadas, transporte.chamadas());
    }

    /** Mexer na guarda a mao nao fabrica aviso: a assinatura e reconferida na leitura. */
    @Test
    public void guardaAdulteradaNaoViraAviso() {
        CanalDeTeste.Guarda guarda = new CanalDeTeste.Guarda();
        MemoriaDoCanal memoria = new MemoriaDoCanal(guarda);
        memoria.ligar(true);
        CanalDeTeste.Transporte transporte = new CanalDeTeste.Transporte();
        transporte.responder(ClienteDeCanal.URL_PRINCIPAL, anuncioNovo(10, "2.1"));
        cliente(transporte, memoria).consultar(true, AGORA);
        CanalDeTeste.Par invasor = new CanalDeTeste.Par();
        guarda.valores.put("gaspar.canal.envelope",
                invasor.envelope(CanalDeTeste.comApk("9.9", CanalDeTeste.apkBom(99, "9.9"))));
        assertEquals(ClienteDeCanal.Estado.SEM_NOVIDADE, cliente(transporte, memoria).daGuarda().estado);
        assertFalse("a linha forjada sai da guarda",
                guarda.valores.containsKey("gaspar.canal.envelope"));
    }

    /** Quem consulta de tempos em tempos usa a cadencia de seis horas. */
    @Test
    public void aCadenciaNormalEDeSeisHoras() {
        assertEquals(6 * 3600, ClienteDeCanal.INTERVALO_CONSULTA_SEGUNDOS);
        assertEquals(30 * 60, ClienteDeCanal.INTERVALO_MINIMO_SEGUNDOS);
    }

    // ------------------------------------------------------------- linha

    /** A linha roda e devolve o resultado sem travar quem chamou. */
    @Test
    public void aConsultaAssincronaDevolveONumeroDaVolta() throws Exception {
        CanalDeTeste.Transporte transporte = new CanalDeTeste.Transporte();
        transporte.responder(ClienteDeCanal.URL_PRINCIPAL, anuncioNovo(10, "2.1"));
        final java.util.concurrent.CountDownLatch chegou = new java.util.concurrent.CountDownLatch(1);
        final java.util.concurrent.atomic.AtomicReference<ClienteDeCanal.Estado> visto =
                new java.util.concurrent.atomic.AtomicReference<>();
        cliente(transporte, memoriaLigada()).consultarAssincrono(true, new ClienteDeCanal.Ouvinte() {
            @Override
            public void aoTerminar(ClienteDeCanal.Verificacao verificacao) {
                visto.set(verificacao.estado);
                chegou.countDown();
            }
        });
        assertTrue("a consulta nao devolveu o resultado", chegou.await(5, java.util.concurrent.TimeUnit.SECONDS));
        assertEquals(ClienteDeCanal.Estado.PACOTE_NOVO, visto.get());
    }
}
