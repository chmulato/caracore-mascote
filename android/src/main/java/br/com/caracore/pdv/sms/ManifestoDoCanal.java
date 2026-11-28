package br.com.caracore.pdv.sms;

import org.json.JSONObject;

import java.nio.charset.StandardCharsets;
import java.util.Locale;

/**
 * O manifesto do canal de atualizacao: um JSON assinado com Ed25519 que diz qual e a
 * versao mais nova do Gaspar e onde baixar cada pacote.
 *
 * A regra e a mesma do computador (gaspar/updates.py): nada do que esta fora do
 * payload assinado manda em nada. O envelope so empresta o carimbo da chave, que
 * serve para nomear a chave no log e nao tem forca de decisao.
 *
 * O celular le o mesmo arquivo do mesmo endereco que o computador ja usa e procura o
 * pacote dele em {@code assets.android-apk}. Enquanto o manifesto nao trouxer esse
 * pacote, ele nao e um erro: e um anuncio que ainda nao existe para o celular.
 */
public final class ManifestoDoCanal {

    /** O mesmo teto do computador: um manifesto gigante e recusa, nao espera. */
    public static final int LIMITE_BYTES = 64 * 1024;
    public static final String APP_ID = "gaspar";
    public static final String CANAL = "stable";
    /** O nome do pacote do celular dentro do manifesto. */
    public static final String ASSET = "android-apk";

    /**
     * A metade publica do par que assina o canal, crua em hexadecimal. O par inteiro
     * mora fora do repositorio; o DER correspondente esta em
     * assets/gaspar-update-public.pem, e o gate do computador confere que este pin e
     * aquele arquivo sao a mesma chave.
     */
    public static final String CHAVE_PUBLICA_HEX =
            "0b62a165ea7c4a05a2183aa13c954a22df0bb75dd128e0f5d2a04c7493a94731";
    private static final byte[] CHAVE_DA_CASA = decodificarHex(CHAVE_PUBLICA_HEX);

    private ManifestoDoCanal() {
    }

    /** A chave pinada, ja em bytes, para quem precisa passar a conferencia adiante. */
    public static byte[] chaveDaCasa() {
        return CHAVE_DA_CASA;
    }

    /** Falha esperada do canal. A mensagem vai para o log; nunca para um popup. */
    public static final class Falha extends Exception {
        private static final long serialVersionUID = 1L;

        Falha(String mensagem) {
            super(mensagem);
        }
    }

    /** O pacote do celular, como anunciado dentro do payload assinado. */
    public static final class Pacote {
        public final int codigo;
        public final String nome;
        public final String url;
        public final String sha256;
        public final long bytes;

        Pacote(int codigo, String nome, String url, String sha256, long bytes) {
            this.codigo = codigo;
            this.nome = nome;
            this.url = url;
            this.sha256 = sha256;
            this.bytes = bytes;
        }

        /** true quando o celular esta atras deste pacote. */
        public boolean maisNovoQue(int codigoLocal) {
            return codigo > codigoLocal;
        }
    }

    /** O anuncio ja conferido. {@code pacote} pode ser null: manifesto sem apk. */
    public static final class Anuncio {
        public final String versao;
        public final boolean obrigatoria;
        public final String notas;
        public final String notesUrl;
        public final String publicadoEm;
        public final String chaveId;
        public final Pacote pacote;

        Anuncio(String versao, boolean obrigatoria, String notas, String notesUrl,
                String publicadoEm, String chaveId, Pacote pacote) {
            this.versao = versao;
            this.obrigatoria = obrigatoria;
            this.notas = notas;
            this.notesUrl = notesUrl;
            this.publicadoEm = publicadoEm;
            this.chaveId = chaveId;
            this.pacote = pacote;
        }
    }

    /** Confere a assinatura e devolve o que estava dentro dela. */
    public static Anuncio analisar(String corpo, B64 base64) throws Falha {
        return analisar(corpo, base64, CHAVE_DA_CASA);
    }

    static Anuncio analisar(String corpo, B64 base64, byte[] chavePublica) throws Falha {
        if (corpo == null) {
            throw new Falha("resposta do canal vazia");
        }
        if (corpo.length() > LIMITE_BYTES) {
            throw new Falha("manifesto grande demais");
        }
        JSONObject envelope = abrir(corpo);
        byte[] payload = base64.decodificar(texto(envelope, "payload"));
        byte[] assinatura = base64.decodificar(texto(envelope, "signature"));
        if (payload == null || payload.length == 0 || payload.length > LIMITE_BYTES) {
            throw new Falha("payload do manifesto fora do tamanho");
        }
        if (assinatura == null || assinatura.length != 64) {
            throw new Falha("assinatura do manifesto fora do tamanho");
        }
        if (!Ed25519Puro.assinaturaValida(payload, assinatura, chavePublica)) {
            throw new Falha("assinatura do manifesto nao confere");
        }
        JSONObject dado = abrir(new String(payload, StandardCharsets.UTF_8));
        if (!APP_ID.equals(texto(dado, "appId"))) {
            throw new Falha("manifesto de outro aplicativo");
        }
        if (!CANAL.equals(texto(dado, "channel"))) {
            throw new Falha("manifesto de outro canal");
        }
        String versao = texto(dado, "version");
        if (versao.isEmpty()) {
            throw new Falha("manifesto sem versao");
        }
        Pacote pacote = lerPacote(dado.optJSONObject("assets"));
        return new Anuncio(versao, dado.optBoolean("mandatory", false),
                texto(dado, "releaseNotes"), texto(dado, "notes_url"),
                texto(dado, "published_at"), texto(envelope, "key_id"), pacote);
    }

    /**
     * O pacote do celular, ou null quando o manifesto ainda nao o anuncia. Um asset
     * presente e mal formado e recusa: melhor nao avisar nada do que apontar para um
     * pacote que nao se pode conferir.
     */
    private static Pacote lerPacote(JSONObject assets) throws Falha {
        if (assets == null) {
            throw new Falha("manifesto sem assets");
        }
        JSONObject bruto = assets.optJSONObject(ASSET);
        if (bruto == null) {
            return null;
        }
        int codigo = bruto.optInt("version_code", 0);
        if (codigo <= 0) {
            throw new Falha("pacote do celular sem version_code");
        }
        String nome = texto(bruto, "version_name");
        if (nome.isEmpty()) {
            throw new Falha("pacote do celular sem version_name");
        }
        String url = texto(bruto, "url");
        if (!enderecoPermitido(url)) {
            throw new Falha("pacote do celular fora do HTTPS");
        }
        String sha = texto(bruto, "sha256").toLowerCase(Locale.US);
        if (sha.length() != 64 || !hexadecimal(sha)) {
            throw new Falha("pacote do celular sem sha256 verificavel");
        }
        long bytes = bruto.optLong("size", 0L);
        if (bytes < 0) {
            bytes = 0L;
        }
        return new Pacote(codigo, nome, url, sha, bytes);
    }

    /** HTTPS em qualquer lugar; HTTP so na propria maquina, que e onde roda a bancada. */
    static boolean enderecoPermitido(String url) {
        if (url == null) {
            return false;
        }
        String texto = url.toLowerCase(Locale.US);
        if (texto.startsWith("https://") && texto.length() > "https://".length()) {
            return true;
        }
        if (!texto.startsWith("http://")) {
            return false;
        }
        String resto = texto.substring("http://".length());
        int corte = resto.indexOf('/');
        String host = corte < 0 ? resto : resto.substring(0, corte);
        int porta = host.indexOf(':');
        if (porta >= 0) {
            host = host.substring(0, porta);
        }
        return "127.0.0.1".equals(host) || "localhost".equals(host);
    }

    static byte[] decodificarHex(String hex) {
        if (hex == null || hex.length() != 64) {
            throw new IllegalArgumentException("chave publica em hexadecimal precisa de 64 digitos");
        }
        byte[] saida = new byte[32];
        for (int i = 0; i < 32; i++) {
            int alto = "0123456789abcdef".indexOf(Character.toLowerCase(hex.charAt(i * 2)));
            int baixo = "0123456789abcdef".indexOf(Character.toLowerCase(hex.charAt(i * 2 + 1)));
            if (alto < 0 || baixo < 0) {
                throw new IllegalArgumentException("hexadecimal invalido");
            }
            saida[i] = (byte) ((alto << 4) | baixo);
        }
        return saida;
    }

    private static boolean hexadecimal(String valor) {
        for (int i = 0; i < valor.length(); i++) {
            char c = valor.charAt(i);
            boolean digito = c >= '0' && c <= '9';
            boolean letra = c >= 'a' && c <= 'f';
            if (!digito && !letra) {
                return false;
            }
        }
        return true;
    }

    private static JSONObject abrir(String corpo) throws Falha {
        try {
            return new JSONObject(corpo);
        } catch (Exception naoAbriu) {
            // no android.jar (que e o compila dos testes do Gradle) o JSONException e
            // verificado; no frasco puro de maquina ele e de execucao. Exception cobre os dois.
            throw new Falha("manifesto nao e JSON");
        }
    }

    private static String texto(JSONObject objeto, String campo) {
        Object valor = objeto.opt(campo);
        return valor == null ? "" : String.valueOf(valor).trim();
    }
}
