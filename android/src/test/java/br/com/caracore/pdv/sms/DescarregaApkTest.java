package br.com.caracore.pdv.sms;

import org.junit.Test;

import java.io.ByteArrayInputStream;
import java.io.File;
import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.ArrayList;
import java.util.List;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;
import static org.junit.Assert.fail;

/**
 * A descida do pacote no celular, conferida com um arquivo da propria maquina no lugar
 * da loja. O que nao pode acontecer: instalar algo cujo SHA-256 nao e o do manifesto,
 * deixar sobra no celular quando a conta nao fecha, ou aceitar pacote com nome que o
 * build nao produz.
 */
public class DescarregaApkTest {

    /** O fluxo falso: devolve o conteudo dito e conta quantas vezes abriu. */
    private static final class Loja implements DescarregaApk.AbreFluxo {
        final List<String> aberturas = new ArrayList<>();
        byte[] conteudo;
        IOException erro;

        Loja(byte[] conteudo) {
            this.conteudo = conteudo;
        }

        @Override
        public InputStream abrir(String url) throws IOException {
            aberturas.add(url);
            if (erro != null) {
                throw erro;
            }
            return new ByteArrayInputStream(conteudo);
        }
    }

    /** Um pacote ja conferido pelo manifesto, apontando para o conteudo dito. */
    private static ManifestoDoCanal.Pacote pacote(String nome, byte[] conteudo, String url, long size) {
        return new ManifestoDoCanal.Pacote(10, nome, url, CanalDeTeste.shaDe(conteudo), size);
    }

    private static File pasta() throws IOException {
        return Files.createTempDirectory("gaspar-canal").toFile();
    }

    private static String urlDaLoja(String nome) {
        return "https://caracore.com.br/downloads/gaspar/" + DescarregaApk.nomeDoPacote(nome);
    }

    @Test
    public void baixaEGuardaComONomeQueObuildProduz() throws Exception {
        byte[] conteudo = "apk de verdade".getBytes(StandardCharsets.UTF_8);
        File pasta = pasta();
        ManifestoDoCanal.Pacote pacote = pacote("2.1", conteudo, urlDaLoja("2.1"), conteudo.length);
        File apk = DescarregaApk.baixar(pacote, pasta, new Loja(conteudo));
        assertEquals("pdv-sms-enviar-2.1-release.apk", apk.getName());
        assertTrue(apk.isFile());
        assertEquals(conteudo.length, apk.length());
        assertFalse("a sobra nao pode ficar", new File(pasta, apk.getName() + ".part").exists());
        assertTrue(DescarregaApk.confere(apk, pacote.sha256));
    }

    /** O caso pedido pelo dono: hash diferente do anunciado nao instala e nao sobra. */
    @Test
    public void shaDiferenteDoAnunciadoApagaOTrechoEBloqueiaAInstalacao() throws Exception {
        byte[] anunciado = "apk de verdade".getBytes(StandardCharsets.UTF_8);
        byte[] entregue = "apk trocado na loja".getBytes(StandardCharsets.UTF_8);
        File pasta = pasta();
        ManifestoDoCanal.Pacote pacote = pacote("2.1", anunciado, urlDaLoja("2.1"), entregue.length);
        try {
            DescarregaApk.baixar(pacote, pasta, new Loja(entregue));
            fail("pacote com outro hash nao pode ser entregue");
        } catch (DescarregaApk.Falha recusado) {
            assertTrue(recusado.getMessage(), recusado.getMessage().contains("SHA-256"));
        }
        assertFalse("nada de apk recusado no celular", new File(pasta, "pdv-sms-enviar-2.1-release.apk").exists());
        assertFalse("nada de sobra .part no celular", new File(pasta, "pdv-sms-enviar-2.1-release.apk.part").exists());
    }

    /** O nome e a ancora de identidade: a assinatura cobre o anuncio, nao o arquivo plantado. */
    @Test
    public void nomeQueObuildNAoProduzErecusadoSemAbrirAConexao() throws Exception {
        byte[] conteudo = "apk".getBytes(StandardCharsets.UTF_8);
        Loja loja = new Loja(conteudo);
        ManifestoDoCanal.Pacote pacote = new ManifestoDoCanal.Pacote(10, "2.1",
                "https://caracore.com.br/downloads/gaspar/outro-arquivo.apk", CanalDeTeste.shaDe(conteudo), 3L);
        try {
            DescarregaApk.baixar(pacote, pasta(), loja);
            fail("nome fora da ancora nao pode descer");
        } catch (DescarregaApk.Falha recusado) {
            assertTrue(recusado.getMessage(), recusado.getMessage().contains("nome"));
        }
        assertEquals("recusa antes de falar com a loja", 0, loja.aberturas.size());
    }

    @Test
    public void ancoraDoNomeAcompanhaObuildGradle() {
        assertEquals("pdv-sms-enviar-2.0-release.apk", DescarregaApk.nomeDoPacote("2.0"));
        assertTrue(DescarregaApk.nomeConferido(urlDaLoja("2.0"), "2.0"));
        assertTrue("consulta e fragmento nao mudam o nome",
                DescarregaApk.nomeConferido(urlDaLoja("2.0") + "?x=1#y", "2.0"));
        assertFalse("a 1.x nao tinha o sufixo release",
                DescarregaApk.nomeConferido("https://caracore.com.br/pdv-sms-enviar-1.7.apk", "1.7"));
        assertFalse(DescarregaApk.nomeConferido(null, "2.0"));
        assertFalse(DescarregaApk.nomeConferido(urlDaLoja("2.0"), ""));
    }

    /** Fora dos hosts da casa a loja nao e confiavel, mesmo com HTTPS e hash certo. */
    @Test
    public void enderecoForaDosHostsDaCasaErecusado() throws Exception {
        byte[] conteudo = "apk".getBytes(StandardCharsets.UTF_8);
        ManifestoDoCanal.Pacote http = new ManifestoDoCanal.Pacote(10, "2.1",
                "http://caracore.com.br/" + DescarregaApk.nomeDoPacote("2.1"), CanalDeTeste.shaDe(conteudo), 3L);
        ManifestoDoCanal.Pacote servidorAlheio = new ManifestoDoCanal.Pacote(10, "2.1",
                "https://descarga.exemplo.net/" + DescarregaApk.nomeDoPacote("2.1"),
                CanalDeTeste.shaDe(conteudo), 3L);
        ManifestoDoCanal.Pacote dominioCamuflado = new ManifestoDoCanal.Pacote(10, "2.1",
                "https://caracore.com.br.exemplo.net/" + DescarregaApk.nomeDoPacote("2.1"),
                CanalDeTeste.shaDe(conteudo), 3L);
        for (ManifestoDoCanal.Pacote pacote : new ManifestoDoCanal.Pacote[]{http, servidorAlheio, dominioCamuflado}) {
            Loja loja = new Loja(conteudo);
            try {
                DescarregaApk.baixar(pacote, pasta(), loja);
                fail("nao era para baixar de " + pacote.url);
            } catch (DescarregaApk.Falha recusado) {
                assertTrue(recusado.getMessage(), recusado.getMessage().contains("hosts da casa"));
            }
            assertEquals("recusa antes de falar com a loja", 0, loja.aberturas.size());
        }
    }

    /** O anuncio diz um tamanho e vem outro: recusa antes de entregar o arquivo. */
    @Test
    public void tamanhoQueNAoBateComAnuncioErecusado() throws Exception {
        byte[] conteudo = "apk de verdade".getBytes(StandardCharsets.UTF_8);
        ManifestoDoCanal.Pacote pacote = new ManifestoDoCanal.Pacote(10, "2.1", urlDaLoja("2.1"),
                CanalDeTeste.shaDe(conteudo), 4096L);
        try {
            DescarregaApk.baixar(pacote, pasta(), new Loja(conteudo));
            fail("vieram menos bytes do que o anuncio");
        } catch (DescarregaApk.Falha recusado) {
            assertTrue(recusado.getMessage(), recusado.getMessage().contains("download"));
        }
    }

    /** Um pacote anunciado maior que o teto do celular nem e aberto. */
    @Test
    public void pacoteAcimaDoTetoDoCelularErecusado() throws Exception {
        byte[] conteudo = "apk".getBytes(StandardCharsets.UTF_8);
        Loja loja = new Loja(conteudo);
        ManifestoDoCanal.Pacote pacote = new ManifestoDoCanal.Pacote(10, "2.1", urlDaLoja("2.1"),
                CanalDeTeste.shaDe(conteudo), DescarregaApk.LIMITE_BYTES + 1);
        try {
            DescarregaApk.baixar(pacote, pasta(), loja);
            fail("pacote gigante nao pode comecar a descer");
        } catch (DescarregaApk.Falha recusado) {
            assertTrue(recusado.getMessage(), recusado.getMessage().contains("teto"));
        }
        assertEquals(0, loja.aberturas.size());
    }

    /** A loja no ar com erro nao deixa nada para traz. */
    @Test
    public void lojaQueCaiNAoDeixaSobra() throws Exception {
        byte[] conteudo = "apk".getBytes(StandardCharsets.UTF_8);
        File pasta = pasta();
        Loja loja = new Loja(conteudo);
        loja.erro = new IOException("a loja respondeu HTTP 503");
        try {
            DescarregaApk.baixar(pacote("2.1", conteudo, urlDaLoja("2.1"), conteudo.length), pasta, loja);
            fail("sem resposta nao pode haver arquivo");
        } catch (DescarregaApk.Falha recusado) {
            assertTrue(recusado.getMessage(), recusado.getMessage().contains("503"));
        }
        assertEquals(0, pasta.list().length);
    }

    /** Apertar o botao duas vezes nao baixa de novo o pacote que ja esta conferido. */
    @Test
    public void pacoteJaBaixadoEaproveitado() throws Exception {
        byte[] conteudo = "apk de verdade".getBytes(StandardCharsets.UTF_8);
        File pasta = pasta();
        ManifestoDoCanal.Pacote pacote = pacote("2.1", conteudo, urlDaLoja("2.1"), conteudo.length);
        Loja loja = new Loja(conteudo);
        DescarregaApk.baixar(pacote, pasta, loja);
        assertEquals(1, loja.aberturas.size());
        DescarregaApk.baixar(pacote, pasta, loja);
        assertEquals("ja esta no celular conferido", 1, loja.aberturas.size());
    }

    @Test
    public void pacoteGuardadoComHashErradoEsubstituidoPeloConferido() throws Exception {
        byte[] conteudo = "apk correto".getBytes(StandardCharsets.UTF_8);
        File pasta = pasta();
        File destino = new File(pasta, DescarregaApk.nomeDoPacote("2.1"));
        Files.write(destino.toPath(), "apk antigo".getBytes(StandardCharsets.UTF_8));
        ManifestoDoCanal.Pacote pacote = pacote("2.1", conteudo, urlDaLoja("2.1"), conteudo.length);
        Loja loja = new Loja(conteudo);

        File resultado = DescarregaApk.baixar(pacote, pasta, loja);
        assertEquals(1, loja.aberturas.size());
        assertEquals(destino, resultado);
        assertTrue(DescarregaApk.confere(resultado, pacote.sha256));
    }

    /** Um pacote nulo nunca e pedido: a tela so mostra o botao com anuncio conferido. */
    @Test
    public void semPacoteNAoHaOqueBaixar() throws Exception {
        try {
            DescarregaApk.baixar(null, pasta(), new Loja(new byte[0]));
            fail("sem pacote anunciado nao pode baixar");
        } catch (DescarregaApk.Falha recusado) {
            assertTrue(recusado.getMessage(), recusado.getMessage().contains("nenhum pacote"));
        }
    }

    /** Conferir um arquivo que ja esta no celular nao exige nenhuma descida. */
    @Test
    public void confereArquivoQueJaEstaNoCelular() throws Exception {
        File pasta = pasta();
        File apk = new File(pasta, "pdv-sms-enviar-2.1-release.apk");
        byte[] conteudo = "apk de verdade".getBytes(StandardCharsets.UTF_8);
        Files.write(apk.toPath(), conteudo);
        assertTrue(DescarregaApk.confere(apk, CanalDeTeste.shaDe(conteudo)));
        assertFalse(DescarregaApk.confere(apk, CanalDeTeste.shaDe("outra coisa".getBytes(StandardCharsets.UTF_8))));
        assertFalse("arquivo que nao existe nunca confere",
                DescarregaApk.confere(new File(pasta, "nao-ha.apk"), CanalDeTeste.shaDe(conteudo)));
    }

}
