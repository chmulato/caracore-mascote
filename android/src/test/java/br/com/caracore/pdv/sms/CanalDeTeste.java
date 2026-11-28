package br.com.caracore.pdv.sms;

import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.security.KeyPair;
import java.security.KeyPairGenerator;
import java.security.MessageDigest;
import java.security.Signature;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

import static org.junit.Assert.assertNotNull;

/**
 * Material de bancada do canal no celular: um par Ed25519 que assina (so na maquina de
 * testes, porque o app apenas confere), o envelope no formato do computador e um
 * transporte que responde o que o teste mandar, contando as vezes que foi chamado.
 *
 * Nada aqui toca a rede. A fala com o mundo entra por costura, como na ponte de e-mail.
 */
final class CanalDeTeste {

    static final B64 BASE64 = new Bancada.B64DaMaquina();
    static final String GATEWAY = ClienteDeCanal.URL_PRINCIPAL;
    static final String RESERVA = ClienteDeCanal.URL_RESERVA;

    private CanalDeTeste() {
    }

    /** O par de testes; a metade crua de 32 bytes e o que o app conhece. */
    static final class Par {
        final KeyPair keyPair;
        final byte[] chavePublica;

        Par() {
            try {
                KeyPairGenerator gerador = KeyPairGenerator.getInstance("Ed25519");
                keyPair = gerador.generateKeyPair();
                byte[] der = keyPair.getPublic().getEncoded();
                chavePublica = Arrays.copyOfRange(der, der.length - 32, der.length);
            } catch (Exception naoTem) {
                throw new AssertionError("a maquina de testes precisa de Ed25519 para assinar: " + naoTem);
            }
        }

        /** Assina o corpo e devolve o envelope cru, igual ao que o computador escreve. */
        String envelope(JSONObject payload) {
            try {
                byte[] corpo = payload.toString().getBytes(StandardCharsets.UTF_8);
                Signature assinante = Signature.getInstance("Ed25519");
                assinante.initSign(keyPair.getPrivate());
                assinante.update(corpo);
                JSONObject envelope = new JSONObject();
                envelope.put("payload", BASE64.codificar(corpo));
                envelope.put("signature", BASE64.codificar(assinante.sign()));
                envelope.put("key_id", "gaspar-teste");
                return envelope.toString();
            } catch (Exception naoAssinou) {
                throw new AssertionError("nao deu para assinar o manifesto de teste: " + naoAssinou);
            }
        }
    }

    /** O payload de um anuncio do Gaspar, com o campo que o celular le. */
    static JSONObject payload(String versao) {
        JSONObject dado = new JSONObject();
        poe(dado, "appId", ManifestoDoCanal.APP_ID);
        poe(dado, "channel", ManifestoDoCanal.CANAL);
        poe(dado, "version", versao);
        poe(dado, "mandatory", false);
        poe(dado, "releaseNotes", "Ajustes de bancada.");
        poe(dado, "notes_url", "https://caracore.com.br/gaspar/atualizacao.html");
        poe(dado, "published_at", "2026-11-28T12:00:00Z");
        return dado;
    }

    /** O asset android-apk que a ferramenta do canal vai passar a escrever. */
    static JSONObject apk(int codigo, String nome, String url, String sha256, long bytes) {
        JSONObject pacote = new JSONObject();
        poe(pacote, "version_code", codigo);
        poe(pacote, "version_name", nome);
        poe(pacote, "url", url);
        poe(pacote, "sha256", sha256);
        poe(pacote, "size", bytes);
        return pacote;
    }

    static JSONObject comApk(String versao, JSONObject apk) {
        JSONObject dado = payload(versao);
        Map<String, Object> nomes = new HashMap<>();
        nomes.put("android-apk", apk);
        poe(dado, "assets", new JSONObject(nomes));
        return dado;
    }

    /**
     * Escreve um campo sem discutir excecao. No android.jar, que e o compila dos
     * testes do Gradle, org.json.JSONException herda de Exception (verificado); no
     * frasco puro que a sonda javac usa, herda de RuntimeException. Pegar Exception
     * fecha os dois caminhos, e nenhum dos campos acima e recusado por JSONObject.
     */
    private static void poe(JSONObject dado, String chave, Object valor) {
        try {
            dado.put(chave, valor);
        } catch (Exception impossivel) {
            throw new AssertionError("o anuncio de teste nao e montavel: " + impossivel);
        }
    }

    /** O conteudo combinado do pacote de teste, para o download achar o hash certo. */
    static byte[] conteudoDoPacote(String nome) {
        return ("pacote-" + nome).getBytes(StandardCharsets.UTF_8);
    }

    /** O pacote de exemplo, com o nome que o build produz e o hash do conteudo dito. */
    static JSONObject apkBom(int codigo, String nome) {
        byte[] conteudo = conteudoDoPacote(nome);
        return apk(codigo, nome, "https://caracore.com.br/downloads/gaspar/"
                + DescarregaApk.nomeDoPacote(nome), shaDe(conteudo), conteudo.length);
    }

    // ---------------------------------------------------------------- transporte

    /** Responde por endereco base (sem a consulta) e conta cada chamada recebida. */
    static final class Transporte implements TransporteDoCanal {
        final Map<String, String> corpos = new LinkedHashMap<>();
        final Map<String, String> erros = new LinkedHashMap<>();
        final List<String> chamadas = new ArrayList<>();

        Transporte responder(String origem, String corpo) {
            corpos.put(origem, corpo);
            return this;
        }

        Transporte falhar(String origem, String motivo) {
            erros.put(origem, motivo);
            return this;
        }

        int chamadas() {
            return chamadas.size();
        }

        @Override
        public TransporteDoCanal.Resposta obter(String url) throws IOException {
            chamadas.add(url);
            String base = url;
            int interroga = base.indexOf('?');
            if (interroga >= 0) {
                base = base.substring(0, interroga);
            }
            if (erros.containsKey(base)) {
                throw new IOException(erros.get(base));
            }
            String corpo = corpos.get(base);
            if (corpo == null) {
                throw new IOException("o teste nao combinou de responder " + base);
            }
            return new TransporteDoCanal.Resposta(200, corpo.getBytes(StandardCharsets.UTF_8));
        }
    }

    // ---------------------------------------------------------------- miudezas

    /** O contrato do SharedPreferences sobre um mapa, como nos testes da ponte. */
    static final class Guarda implements ChaveValor {
        final Map<String, String> valores = new HashMap<>();
        int escritas;

        @Override
        public String texto(String chave) {
            return valores.get(chave);
        }

        @Override
        public void gravarTexto(String chave, String valor) {
            escritas++;
            if (valor == null) {
                valores.remove(chave);
            } else {
                valores.put(chave, valor);
            }
        }
    }

    static MemoriaDoCanal memoria() {
        return new MemoriaDoCanal(new Guarda());
    }

    /** Le um arquivo que esta no pacote de testes, como o manifesto publicado de verdade. */
    static String recurso(String caminho) throws IOException {
        InputStream entrada = CanalDeTeste.class.getResourceAsStream(caminho);
        assertNotNull("falta o arquivo de teste " + caminho, entrada);
        ByteArrayOutputStream saida = new ByteArrayOutputStream();
        byte[] bloco = new byte[8 * 1024];
        int lidos;
        try {
            while ((lidos = entrada.read(bloco)) > 0) {
                saida.write(bloco, 0, lidos);
            }
        } finally {
            entrada.close();
        }
        return new String(saida.toByteArray(), StandardCharsets.UTF_8);
    }

    static String shaDe(byte[] dados) {
        try {
            byte[] digest = MessageDigest.getInstance("SHA-256").digest(dados);
            StringBuilder saida = new StringBuilder();
            for (byte b : digest) {
                int valor = b & 0xFF;
                if (valor < 16) {
                    saida.append('0');
                }
                saida.append(Integer.toHexString(valor));
            }
            return saida.toString().toLowerCase(Locale.US);
        } catch (Exception naoTem) {
            throw new AssertionError("a maquina de testes precisa de SHA-256: " + naoTem);
        }
    }
}
