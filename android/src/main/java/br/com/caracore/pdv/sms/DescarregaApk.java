package br.com.caracore.pdv.sms;

import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.security.MessageDigest;
import java.util.Locale;

/**
 * Baixa o pacote anunciado pelo canal e so entrega o arquivo depois de conferir o
 * SHA-256 que estava dentro do manifesto assinado.
 *
 * Tres regras mandam aqui:
 *
 * - O hash e calculado enquanto o arquivo desce, em pedaços, porque o APK tem megabytes
 *   e nao cabe na memoria do celular junto com o resto.
 * - O nome do arquivo tem de ser o que o proprio build produz
 *   ({@code pdv-sms-enviar-<versao>-release.apk}, android/build.gradle:71). Pacote com
 *   outro nome, apontando para o servidor certo, e recusa: a assinatura do manifesto
 *   cobre o anuncio, mas nao o conteudo de um arquivo plantado em outro caminho.
 * - O que nao confere nao fica no celular: o trecho parcial e apagado na hora, igual ao
 *   computador (gaspar/updates.py, baixar_instalador).
 */
public final class DescarregaApk {

    /** Teto do pacote no celular: um APK maior que isto nao e nosso. */
    public static final long LIMITE_BYTES = 64L * 1024 * 1024;
    public static final String PREFIXO = "pdv-sms-enviar-";
    public static final String SUFIXO = "-release.apk";

    private static final int BLOCO = 64 * 1024;
    private static final int ESPERA_CONEXAO_MS = 8000;
    private static final int ESPERA_LEITURA_MS = 15000;

    private DescarregaApk() {
    }

    /** Falha esperada do download. Vai para o log; a tela mostra uma frase curta. */
    public static final class Falha extends Exception {
        private static final long serialVersionUID = 1L;

        Falha(String mensagem) {
            super(mensagem);
        }
    }

    /** Abre a leitura de um endereco. Nos testes entra um arquivo da maquina. */
    public interface AbreFluxo {
        InputStream abrir(String url) throws IOException;
    }

    /** O nome que o build produz para esta versao. */
    public static String nomeDoPacote(String versionName) {
        return PREFIXO + versionName + SUFIXO;
    }

    /**
     * true quando o ultimo trecho do endereco e exatamente o nome que o build produz
     * para a versao anunciada.
     */
    public static boolean nomeConferido(String url, String versionName) {
        if (url == null || versionName == null || versionName.isEmpty()) {
            return false;
        }
        String caminho = url;
        int corte = caminho.indexOf('#');
        if (corte >= 0) {
            caminho = caminho.substring(0, corte);
        }
        int interroga = caminho.indexOf('?');
        if (interroga >= 0) {
            caminho = caminho.substring(0, interroga);
        }
        int barra = caminho.lastIndexOf('/');
        String nome = barra >= 0 ? caminho.substring(barra + 1) : caminho;
        return nome.equals(nomeDoPacote(versionName));
    }

    /**
     * Busca o pacote no endereco anunciado, conferindo o SHA-256 durante a descida.
     * Devolve o arquivo ja com o nome do pacote, dentro de {@code diretorio}.
     */
    public static File baixar(ManifestoDoCanal.Pacote pacote, File diretorio, AbreFluxo fluxo) throws Falha {
        if (pacote == null) {
            throw new Falha("nenhum pacote anunciado");
        }
        if (!PortaoDeHost.doPacote(pacote.url)) {
            throw new Falha("o endereco do pacote nao esta nos hosts da casa");
        }
        if (!nomeConferido(pacote.url, pacote.nome)) {
            throw new Falha("o nome do pacote no endereco nao e o do build");
        }
        File destino = new File(diretorio, nomeDoPacote(pacote.nome));
        if (destino.exists() && confere(destino, pacote.sha256)) {
            return destino;
        }
        File parcial = new File(diretorio, nomeDoPacote(pacote.nome) + ".part");
        String calculado;
        try {
            calculado = descer(pacote, fluxo, parcial);
        } catch (IOException rede) {
            parcial.delete();
            throw new Falha("o download nao completou: " + texto(rede));
        } catch (RuntimeException caiu) {
            parcial.delete();
            throw new Falha("o download parou: " + texto(caiu));
        }
        if (!calculado.equals(pacote.sha256.toLowerCase(Locale.US))) {
            parcial.delete();
            destino.delete();
            throw new Falha("o SHA-256 do arquivo baixado nao confere com o do manifesto");
        }
        if (destino.exists() && !destino.delete()) {
            parcial.delete();
            throw new Falha("nao deu para trocar o arquivo antigo");
        }
        if (!parcial.renameTo(destino)) {
            parcial.delete();
            throw new Falha("nao deu para guardar o pacote no lugar");
        }
        return destino;
    }

    /** Confere um arquivo que ja esta no celular, sem baixar nada. */
    public static boolean confere(File arquivo, String sha256Esperado) {
        if (arquivo == null || !arquivo.isFile() || sha256Esperado == null) {
            return false;
        }
        InputStream entrada = null;
        try {
            entrada = new java.io.FileInputStream(arquivo);
            return sha256(entrada).equals(sha256Esperado.toLowerCase(Locale.US));
        } catch (IOException naoLeu) {
            return false;
        } finally {
            fecha(entrada);
        }
    }

    // ------------------------------------------------------------------ descida

    private static String descer(ManifestoDoCanal.Pacote pacote, AbreFluxo fluxo, File parcial)
            throws IOException {
        if (pacote.bytes > LIMITE_BYTES) {
            throw new IOException("o pacote anunciado e maior que o teto do celular");
        }
        InputStream entrada = fluxo.abrir(pacote.url);
        OutputStream saida = null;
        try {
            saida = new FileOutputStream(parcial);
            MessageDigest digest = MessageDigest.getInstance("SHA-256");
            byte[] bloco = new byte[BLOCO];
            long total = 0L;
            int lidos;
            while ((lidos = entrada.read(bloco)) > 0) {
                total += lidos;
                if (total > LIMITE_BYTES) {
                    throw new IOException("o pacote passou do teto do celular");
                }
                digest.update(bloco, 0, lidos);
                saida.write(bloco, 0, lidos);
            }
            saida.flush();
            if (pacote.bytes > 0L && total != pacote.bytes) {
                throw new IOException("vieram " + total + " bytes, o anuncio dizia " + pacote.bytes);
            }
            return hexadecimal(digest.digest());
        } catch (java.security.NoSuchAlgorithmException nuncaAcontece) {
            throw new IOException("a maquina nao tem SHA-256");
        } finally {
            fecha(entrada);
            fecha(saida);
        }
    }

    private static String sha256(InputStream entrada) throws IOException {
        try {
            MessageDigest digest = MessageDigest.getInstance("SHA-256");
            byte[] bloco = new byte[BLOCO];
            int lidos;
            while ((lidos = entrada.read(bloco)) > 0) {
                digest.update(bloco, 0, lidos);
            }
            return hexadecimal(digest.digest());
        } catch (java.security.NoSuchAlgorithmException nuncaAcontece) {
            throw new IOException("a maquina nao tem SHA-256");
        }
    }

    private static String hexadecimal(byte[] dados) {
        StringBuilder saida = new StringBuilder(dados.length * 2);
        for (int i = 0; i < dados.length; i++) {
            int valor = dados[i] & 0xFF;
            if (valor < 16) {
                saida.append('0');
            }
            saida.append(Integer.toHexString(valor));
        }
        return saida.toString();
    }

    private static String texto(Exception erro) {
        return erro.getMessage() == null ? erro.getClass().getSimpleName() : erro.getMessage();
    }

    private static void fecha(java.io.Closeable closable) {
        if (closable != null) {
            try {
                closable.close();
            } catch (IOException ignore) {
                // fechar nao decide nada aqui
            }
        }
    }

    /** O fluxo de verdade, para quem chama de fora (a tela) nao precisar saber de rede. */
    public static final class Http implements AbreFluxo {
        @Override
        public InputStream abrir(String url) throws IOException {
            String endereco = url;
            for (int tentativa = 0; tentativa <= PortaoDeHost.SALTOS_MAXIMOS; tentativa++) {
                if (!PortaoDeHost.doPacote(endereco)) {
                    throw new IOException(tentativa == 0
                            ? "a loja esta fora dos hosts da casa"
                            : "a loja desviou para fora dos hosts da casa");
                }
                HttpURLConnection conexao = (HttpURLConnection) new URL(endereco).openConnection();
                conexao.setConnectTimeout(ESPERA_CONEXAO_MS);
                conexao.setReadTimeout(ESPERA_LEITURA_MS);
                conexao.setInstanceFollowRedirects(false);
                conexao.setRequestProperty("User-Agent", "GasparCelular");
                int status = conexao.getResponseCode();
                if (status >= 300 && status < 400) {
                    String para = PortaoDeHost.resolve(endereco, conexao.getHeaderField("Location"));
                    conexao.disconnect();
                    if (para == null) {
                        throw new IOException("a loja redireciona sem dizer para onde");
                    }
                    endereco = para;
                    continue;
                }
                if (status != HttpURLConnection.HTTP_OK) {
                    conexao.disconnect();
                    throw new IOException("a loja respondeu HTTP " + status);
                }
                long anunciado = conexao.getContentLengthLong();
                if (anunciado > LIMITE_BYTES) {
                    conexao.disconnect();
                    throw new IOException("a loja anuncia um pacote maior que o teto do celular");
                }
                return conexao.getInputStream();
            }
            throw new IOException("a loja redireciona demais");
        }
    }
}
