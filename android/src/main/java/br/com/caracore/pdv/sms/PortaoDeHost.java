package br.com.caracore.pdv.sms;

import java.util.Locale;

/**
 * Os enderecos por onde o canal pode andar. A regra antiga era "https em qualquer
 * lugar", que deixava um manifesto assinado apontar o download para servidor nenhum
 * nosso. Aqui o host passa a ter nome.
 *
 * A medida e por finalidade, porque os dois lados tem hosts diferentes de verdade:
 *
 * - o manifesto so vem dos dois enderecos da casa (gateway e reserva);
 * - o pacote pode vir de qualquer host da casa, do GitHub da loja (com o caminho do
 *   repositorio da casa) e do host para onde o proprio GitHub manda o arquivo;
 * - http continua valendo so para a propria maquina, que e onde roda a bancada.
 *
 * Nao ha nada de Android aqui: so texto entra e decisao sai, para dar para conferir a
 * lista inteira sem celular.
 */
final class PortaoDeHost {

    /** Os dois enderecos que o cliente consulta, copiados de ClienteDeCanal. */
    static final String[] CANAL = {"api.caracore.com.br", "gaspar.caracore.com.br"};
    /** O dono dos repositorios da casa no GitHub; o caminho do repo comeca aqui. */
    static final String REPO_DA_CASA = "chmulato/caracore-";
    /** Para onde o github.com/{repo}/releases/download manda o arquivo de verdade. */
    static final String[] HOST_DO_ARQUIVO_NO_GITHUB = {"objects.githubusercontent.com"};

    private static final String HTTPS = "https://";
    private static final String HTTP = "http://";
    private static final String DOMINIO_DA_CASA = "caracore.com.br";
    private static final char[] FIM_DO_HOST = {'/', '?', '#', '\\'};

    /** Quantos pulos de redirecionamento se aceita antes de desistir. */
    static final int SALTOS_MAXIMOS = 3;

    private PortaoDeHost() {
    }

    /** O endereco de onde o manifesto pode vir. */
    static boolean doCanal(String url) {
        return permite(url, true);
    }

    /** O endereco de onde o pacote do celular pode vir. */
    static boolean doPacote(String url) {
        return permite(url, false);
    }

    /**
     * O destino de um redirecionamento, ja absoluto. Null quando nao da para usar: sem
     * endereco, sem host de origem ou em esquema que nao seja http(s).
     */
    static String resolve(String base, String localizacao) {
        if (localizacao == null) {
            return null;
        }
        String alvo = localizacao.trim();
        if (alvo.isEmpty()) {
            return null;
        }
        String minusculo = alvo.toLowerCase(Locale.US);
        if (minusculo.startsWith(HTTPS) || minusculo.startsWith(HTTP)) {
            return alvo;
        }
        if (temEsquema(alvo)) {
            // ftp:, mailto:, javascript: e companhia nao sao enderecos que se possa abrir
            return null;
        }
        String origem = base == null ? "" : base.trim();
        String esquema = esquemaDe(origem);
        if (esquema == null) {
            return null;
        }
        if (minusculo.startsWith("//")) {
            return esquema + ":" + alvo;
        }
        String autoridade = autoridadeDe(origem);
        if (autoridade == null) {
            return null;
        }
        if (alvo.startsWith("?") || alvo.startsWith("#")) {
            return semConsultaEFragmento(origem) + alvo;
        }
        if (alvo.startsWith("/")) {
            return esquema + "://" + autoridade + alvo;
        }
        int barra = origem.lastIndexOf('/');
        int inicioDoCaminho = origem.indexOf('/');
        if (barra <= inicioDoCaminho) {
            return esquema + "://" + autoridade + "/" + alvo;
        }
        return origem.substring(0, barra + 1) + alvo;
    }

    // ------------------------------------------------------------------ miudezas

    private static boolean permite(String url, boolean soCanal) {
        if (url == null) {
            return false;
        }
        String texto = url.toLowerCase(Locale.US);
        String esquema = esquemaDe(texto);
        if (esquema == null) {
            return false;
        }
        String host = hostDe(texto);
        if (host == null) {
            return false;
        }
        if ("http".equals(esquema)) {
            return "127.0.0.1".equals(host) || "localhost".equals(host);
        }
        if (soCanal) {
            return contem(CANAL, host);
        }
        if (host.equals(DOMINIO_DA_CASA) || host.endsWith("." + DOMINIO_DA_CASA)) {
            return true;
        }
        if (contem(HOST_DO_ARQUIVO_NO_GITHUB, host)) {
            return true;
        }
        return "github.com".equals(host) && caminhoDaLoja(texto);
    }

    /** O github.com so vale para o repositorio da casa, nao para qualquer release alheia. */
    private static boolean caminhoDaLoja(String texto) {
        int barra = texto.indexOf('/', texto.indexOf("://") + 3);
        return barra >= 0 && texto.substring(barra + 1).startsWith(REPO_DA_CASA);
    }

    /** Host sem porta e sem consulta; null quando o endereco nem comeca com http(s). */
    private static String hostDe(String texto) {
        String autoridade = autoridadeDe(texto);
        if (autoridade == null) {
            return null;
        }
        int doisPontos = autoridade.lastIndexOf(':');
        if (doisPontos >= 0) {
            autoridade = autoridade.substring(0, doisPontos);
        }
        return autoridade.isEmpty() ? null : autoridade;
    }

    /** true quando o texto comeca com um esquema ("ftp:", "mailto:") antes de qualquer caminho. */
    private static boolean temEsquema(String alvo) {
        for (int i = 1; i < alvo.length(); i++) {
            char c = alvo.charAt(i);
            if (c == '/' || c == '?' || c == '#') {
                return false;
            }
            if (c == ':') {
                return true;
            }
            boolean nome = (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9')
                    || c == '+' || c == '-' || c == '.';
            if (!nome) {
                return false;
            }
        }
        return false;
    }

    /** O endereco sem a consulta e o fragmento da frente, para montar "?x=1" em cima dele. */
    private static String semConsultaEFragmento(String url) {
        int corte = url.length();
        int interroga = url.indexOf('?');
        if (interroga >= 0) {
            corte = interroga;
        }
        int almofada = url.indexOf('#');
        if (almofada >= 0 && almofada < corte) {
            corte = almofada;
        }
        return url.substring(0, corte);
    }

    private static String esquemaDe(String url) {
        String texto = url == null ? "" : url;
        if (texto.startsWith(HTTPS)) {
            return "https";
        }
        return texto.startsWith(HTTP) ? "http" : null;
    }

    private static String autoridadeDe(String url) {
        String texto = url == null ? "" : url;
        String esquema = esquemaDe(texto);
        if (esquema == null) {
            return null;
        }
        String resto = texto.substring(esquema.length() + 3);
        int corte = resto.length();
        for (char marcador : FIM_DO_HOST) {
            int achado = resto.indexOf(marcador);
            if (achado >= 0 && achado < corte) {
                corte = achado;
            }
        }
        String autoridade = resto.substring(0, corte);
        return autoridade.isEmpty() ? null : autoridade;
    }

    private static boolean contem(String[] lista, String host) {
        for (String item : lista) {
            if (item.equals(host)) {
                return true;
            }
        }
        return false;
    }
}
