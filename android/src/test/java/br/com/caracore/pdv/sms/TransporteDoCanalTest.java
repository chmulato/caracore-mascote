package br.com.caracore.pdv.sms;

import org.junit.Test;

import java.io.BufferedInputStream;
import java.io.ByteArrayOutputStream;
import java.io.Closeable;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.InetAddress;
import java.net.ServerSocket;
import java.net.Socket;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.atomic.AtomicInteger;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertTrue;
import static org.junit.Assert.fail;

/**
 * O transporte de verdade, medido contra uma loja de verdade na propria maquina: um
 * servidor HTTP de bancada em 127.0.0.1 que responde o que o teste manda, na ordem, e
 * conta quantas vezes foi procurado.
 *
 * E aqui que se prova o portao de hosts no caminho real, com redirecionamento: o celular
 * tem de obedecer ao desvio enquanto ele fica na casa e parar quando ele sai, sem abrir
 * conexao com o host de fora. Nada deste arquivo fala com a internet.
 */
public class TransporteDoCanalTest {

    @Test
    public void aRespostaDaLojaVolheInteira() throws Exception {
        try (Loja loja = new Loja(resposta200("{\"ok\":1}"))) {
            TransporteDoCanal.Resposta r = new TransporteDoCanal.Http(4096)
                    .obter(loja.url("/latest.json"));
            assertEquals(200, r.status);
            assertEquals("{\"ok\":1}", new String(r.corpo, StandardCharsets.UTF_8));
            assertEquals("uma chamada", 1, loja.pedidos());
        }
    }

    /** O desvio dentro da casa e seguido, inclusive quando o destino vem escrito so como caminho. */
    @Test
    public void desvioDentroDaCasaESegueAteOFim() throws Exception {
        try (Loja loja = new Loja(
                resposta302("/manifesto-assinado.json"),
                resposta200("{\"seguiu\":1}"))) {
            TransporteDoCanal.Resposta r = new TransporteDoCanal.Http(4096).obter(loja.url("/latest.json"));
            assertEquals("{\"seguiu\":1}", new String(r.corpo, StandardCharsets.UTF_8));
            assertEquals("o segundo pedido foi o destino do desvio", 2, loja.pedidos());
            assertTrue(loja.caminho(1).startsWith("GET /manifesto-assinado.json"));
        }
    }

    /** O desvio para fora da casa morre antes de falar com o host estranho. */
    @Test
    public void desvioParaHostDeForaERecusado() throws Exception {
        try (Loja loja = new Loja(
                resposta302("https://descarga.exemplo.net/latest.json"),
                resposta200("nao era para chegar aqui"))) {
            try {
                new TransporteDoCanal.Http(4096).obter(loja.url("/latest.json"));
                fail("desvio para fora dos hosts da casa nao pode ser seguido");
            } catch (IOException recusado) {
                assertTrue(recusado.getMessage(), recusado.getMessage().contains("desviou para fora"));
            }
            assertEquals("o host de fora nunca foi chamado", 1, loja.pedidos());
        }
    }

    @Test
    public void desvioSemDestinoOuComEsquemaEstranhaORrecusado() throws Exception {
        try (Loja sem = new Loja("HTTP/1.1 302 Found\r\nConnection: close\r\nContent-Length: 0\r\n\r\n")) {
            try {
                new TransporteDoCanal.Http(4096).obter(sem.url("/latest.json"));
                fail("302 sem Location nao tem para onde ir");
            } catch (IOException recusado) {
                assertTrue(recusado.getMessage(), recusado.getMessage().contains("sem dizer para onde"));
            }
        }
        try (Loja esquisita = new Loja(resposta302("ftp://api.caracore.com.br/latest.json"),
                resposta200("nao"))) {
            try {
                new TransporteDoCanal.Http(4096).obter(esquisita.url("/latest.json"));
                fail("esquema que nao e http nao e destino");
            } catch (IOException recusado) {
                assertTrue(recusado.getMessage(), recusado.getMessage().contains("sem dizer para onde"));
            }
        }
    }

    /** Saltar demais e parada, nao espera infinita. */
    @Test
    public void excessoDeDesviosParaSemChamarDeNovo() throws Exception {
        List<String> rodando = new ArrayList<>();
        for (int i = 0; i < 8; i++) {
            rodando.add(resposta302("/volta" + i + ".json"));
        }
        try (Loja loja = new Loja(rodando.toArray(new String[0]))) {
            try {
                new TransporteDoCanal.Http(4096).obter(loja.url("/latest.json"));
                fail("o loop de desvios tem de parar");
            } catch (IOException recusado) {
                assertTrue(recusado.getMessage(), recusado.getMessage().contains("redireciona demais"));
            }
            assertEquals("o teto de saltos e o numero de pedidos",
                    PortaoDeHost.SALTOS_MAXIMOS + 1, loja.pedidos());
        }
    }

    @Test
    public void erroDaLojaOuCorpoAcimaDoTetoSaoRecusados() throws Exception {
        try (Loja caiu = new Loja("HTTP/1.1 503 Servico fora\r\nConnection: close\r\nContent-Length: 0\r\n\r\n")) {
            try {
                new TransporteDoCanal.Http(4096).obter(caiu.url("/latest.json"));
                fail("503 nao e resposta do canal");
            } catch (IOException recusado) {
                assertTrue(recusado.getMessage(), recusado.getMessage().contains("HTTP 503"));
            }
        }
        byte[] enorme = new byte[4096];
        try (Loja gorda = new Loja(resposta200(new String(enorme, StandardCharsets.UTF_8)))) {
            try {
                new TransporteDoCanal.Http(100).obter(gorda.url("/latest.json"));
                fail("corpo acima do teto nao pode ser lido inteiro");
            } catch (IOException recusado) {
                assertTrue(recusado.getMessage(), recusado.getMessage().contains("maior que o teto"));
            }
        }
    }

    /** O endereco de partida fora da casa nem e aberto: o portao vale antes da conexao. */
    @Test
    public void enderecoDeForaNaoEAberto() {
        try {
            new TransporteDoCanal.Http(4096).obter("https://descarga.exemplo.net/latest.json");
            fail("fora dos hosts da casa nao se abre conexao");
        } catch (IOException recusado) {
            assertTrue(recusado.getMessage(), recusado.getMessage().contains("fora dos hosts do canal"));
        } catch (Exception outra) {
            fail("era para o portao ter barrado antes da rede: " + outra);
        }
    }

    /** A mesma guarda vale para a descida do pacote, que tem o seu proprio Http. */
    @Test
    public void aLojaDoPacoteTambemNaoSaiDaCasa() throws Exception {
        try (Loja loja = new Loja(
                resposta302("https://descarga.exemplo.net/pdv-sms-enviar-2.1-release.apk"),
                resposta200("nao era para chegar aqui"))) {
            ManifestoDoCanal.Pacote pacote = new ManifestoDoCanal.Pacote(10, "2.1",
                    loja.url("/gaspar/" + DescarregaApk.nomeDoPacote("2.1")),
                    CanalDeTeste.shaDe("nada".getBytes(StandardCharsets.UTF_8)), 3L);
            java.io.File pasta = new java.io.File(System.getProperty("java.io.tmpdir"),
                    "gaspar-transporte-" + System.nanoTime());
            assertTrue(pasta.mkdirs());
            try {
                DescarregaApk.baixar(pacote, pasta, new DescarregaApk.Http());
                fail("pacote desviado para fora da casa nao pode ser aceito");
            } catch (DescarregaApk.Falha recusado) {
                assertTrue(recusado.getMessage(), recusado.getMessage().contains("desviou para fora"));
            } finally {
                new java.io.File(pasta, DescarregaApk.nomeDoPacote("2.1") + ".part").delete();
                assertTrue(pasta.delete());
            }
            assertEquals(1, loja.pedidos());
        }
    }

    // ------------------------------------------------------------- material de bancada

    private static String resposta200(String corpo) {
        byte[] bytes = corpo.getBytes(StandardCharsets.UTF_8);
        return "HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: " + bytes.length
                + "\r\nConnection: close\r\n\r\n" + corpo;
    }

    private static String resposta302(String para) {
        return "HTTP/1.1 302 Found\r\nLocation: " + para + "\r\nContent-Length: 0\r\nConnection: close\r\n\r\n";
    }

    /** A loja que atende na propria maquina, respondendo na ordem em que os itens foram dados. */
    private static final class Loja implements Closeable {
        private final ServerSocket escuta;
        private final String[] respostas;
        private final List<String> pedidos = new ArrayList<>();
        private final AtomicInteger atendidas = new AtomicInteger();
        private final Thread linha;
        private volatile boolean aberta = true;

        Loja(String... respostas) throws IOException {
            this.respostas = respostas;
            escuta = new ServerSocket(0, 16, InetAddress.getByName("127.0.0.1"));
            linha = new Thread(this::atender, "gaspar-loja-de-teste");
            linha.setDaemon(true);
            linha.start();
        }

        String url(String caminho) {
            return "http://127.0.0.1:" + escuta.getLocalPort() + caminho;
        }

        int pedidos() {
            return atendidas.get();
        }

        String caminho(int qual) {
            synchronized (pedidos) {
                return pedidos.get(qual);
            }
        }

        private void atender() {
            while (aberta) {
                try {
                    tratar(escuta.accept());
                } catch (IOException fechou) {
                    return;
                }
            }
        }

        private void tratar(Socket cliente) throws IOException {
            try {
                cliente.setSoTimeout(5000);
                BufferedInputStream entrada = new BufferedInputStream(cliente.getInputStream());
                String linha = leLinha(entrada);
                String pedido = linha == null ? "" : linha;
                linha = leLinha(entrada);
                while (linha != null && !linha.isEmpty()) {
                    linha = leLinha(entrada);
                }
                int qual = atendidas.getAndIncrement();
                String resposta = qual < respostas.length ? respostas[qual] : respostas[respostas.length - 1];
                synchronized (pedidos) {
                    pedidos.add(pedido);
                }
                OutputStream saida = cliente.getOutputStream();
                saida.write(resposta.getBytes(StandardCharsets.UTF_8));
                saida.flush();
            } finally {
                cliente.close();
            }
        }

        @Override
        public void close() {
            aberta = false;
            try {
                escuta.close();
            } catch (IOException fechou) {
                // servidor de bancada: fechar nao decide nada
            }
        }
    }

    private static String leLinha(InputStream entrada) throws IOException {
        ByteArrayOutputStream saida = new ByteArrayOutputStream();
        int c;
        while ((c = entrada.read()) >= 0) {
            if (c == '\n') {
                break;
            }
            if (c != '\r') {
                saida.write(c);
            }
        }
        if (c < 0 && saida.size() == 0) {
            return null;
        }
        return saida.toString("US-ASCII");
    }
}
