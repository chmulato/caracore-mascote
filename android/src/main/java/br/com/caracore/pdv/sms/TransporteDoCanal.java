package br.com.caracore.pdv.sms;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;

/**
 * A ida ao canal e ao endereco do pacote, atras de uma costura unica para que os
 * testes sirvam a resposta na propria maquina, como a ponte de e-mail faz com a
 * caixa postal falsa (Bancada.Servidor).
 *
 * Nao ha nada aqui de Android: quem implementa so abre a conexao, le o teto de bytes
 * e devolve o que veio.
 */
public interface TransporteDoCanal {

    /** O codigo HTTP e o corpo ja limitado. */
    final class Resposta {
        public final int status;
        public final byte[] corpo;

        public Resposta(int status, byte[] corpo) {
            this.status = status;
            this.corpo = corpo == null ? new byte[0] : corpo;
        }
    }

    /** Busca o conteudo de um endereco, sem seguir para fora do permitido. */
    Resposta obter(String url) throws IOException;

    /** O transporte de verdade: HTTPS curto, com teto de bytes no corpo. */
    final class Http implements TransporteDoCanal {

        private static final String AGENTE = "GasparCelular";
        private static final int ESPERA_CONEXAO_MS = 4000;
        private static final int ESPERA_LEITURA_MS = 6000;
        private static final int BLOCO = 16 * 1024;

        private final int limiteBytes;

        public Http(int limiteBytes) {
            this.limiteBytes = limiteBytes;
        }

        @Override
        public Resposta obter(String url) throws IOException {
            String endereco = url;
            for (int tentativa = 0; tentativa <= PortaoDeHost.SALTOS_MAXIMOS; tentativa++) {
                if (!PortaoDeHost.doCanal(endereco)) {
                    throw new IOException(tentativa == 0
                            ? "endereco fora dos hosts do canal"
                            : "o canal desviou para fora dos hosts da casa");
                }
                HttpURLConnection conexao = abre(endereco);
                try {
                    int status = conexao.getResponseCode();
                    if (status >= 300 && status < 400) {
                        String para = PortaoDeHost.resolve(endereco, conexao.getHeaderField("Location"));
                        if (para == null) {
                            throw new IOException("o canal redireciona sem dizer para onde");
                        }
                        endereco = para;
                        continue;
                    }
                    if (status != HttpURLConnection.HTTP_OK) {
                        throw new IOException("canal respondeu HTTP " + status);
                    }
                    return new Resposta(status, ler(conexao.getInputStream()));
                } finally {
                    conexao.disconnect();
                }
            }
            throw new IOException("o canal redireciona demais");
        }

        /** A conexao nua, sem seguir desvio sozinho: quem salta e confere o destino e a casa. */
        private HttpURLConnection abre(String endereco) throws IOException {
            HttpURLConnection conexao = (HttpURLConnection) new URL(endereco).openConnection();
            conexao.setConnectTimeout(ESPERA_CONEXAO_MS);
            conexao.setReadTimeout(ESPERA_LEITURA_MS);
            conexao.setInstanceFollowRedirects(false);
            conexao.setRequestProperty("User-Agent", AGENTE);
            conexao.setRequestProperty("Accept", "application/json");
            conexao.setRequestProperty("Cache-Control", "no-cache");
            return conexao;
        }

        private byte[] ler(InputStream entrada) throws IOException {
            ByteArrayOutputStream saida = new ByteArrayOutputStream();
            byte[] bloco = new byte[BLOCO];
            int total = 0;
            int lidos;
            try {
                while ((lidos = entrada.read(bloco)) > 0) {
                    total += lidos;
                    if (total > limiteBytes) {
                        throw new IOException("resposta maior que o teto do canal");
                    }
                    saida.write(bloco, 0, lidos);
                }
            } finally {
                entrada.close();
            }
            return saida.toByteArray();
        }
    }
}
