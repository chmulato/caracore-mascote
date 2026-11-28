package br.com.caracore.pdv.sms;

/**
 * O que o celular lembra da ultima vez que olhou o canal, guardado em texto sobre
 * {@link ChaveValor}, do mesmo jeitao da ponte de e-mail (EmailMemoria).
 *
 * Sao quatro coisas: se a pessoa ligou a checagem, quando foi a ultima consulta, o
 * envelope assinado que veio por ultimo e qual versao a pessoa mandou não lembrar mais.
 *
 * O envelope continua guardado cru, e so vale depois de reabrir e reconferir a
 * assinatura (anuncioDaGuarda). Assim uma guarda mexida a mao, ou um backup trazido
 * de outro celular, nunca vira aviso na tela por si so.
 */
public final class MemoriaDoCanal {

    static final String CHAVE_LIGADO = "gaspar.canal.ligado";
    static final String CHAVE_ULTIMA = "gaspar.canal.ultima";
    static final String CHAVE_ENVELOPE = "gaspar.canal.envelope";
    static final String CHAVE_ORIGEM = "gaspar.canal.origem";
    static final String CHAVE_PULADA = "gaspar.canal.pulada";
    static final String CHAVE_ERRO = "gaspar.canal.erro";

    private final ChaveValor store;

    public MemoriaDoCanal(ChaveValor store) {
        this.store = store;
    }

    // ---------------------------------------------------------------- escolha

    /** A checagem so acontece se a pessoa ligou: o padrao da casa e nao falar para fora. */
    public boolean estaLigado() {
        return "sim".equals(store.texto(CHAVE_LIGADO));
    }

    public void ligar(boolean ligado) {
        store.gravarTexto(CHAVE_LIGADO, ligado ? "sim" : null);
        if (!ligado) {
            store.gravarTexto(CHAVE_ENVELOPE, null);
            store.gravarTexto(CHAVE_ORIGEM, null);
            store.gravarTexto(CHAVE_ERRO, null);
        }
    }

    // ---------------------------------------------------------------- cadencia

    /** Segundos da ultima tentativa boa; zero quando nunca consultou. */
    public long ultimaConsulta() {
        return numero(store.texto(CHAVE_ULTIMA));
    }

    public void marcarConsulta(long agoraEmSegundos) {
        store.gravarTexto(CHAVE_ULTIMA, String.valueOf(agoraEmSegundos));
    }

    // ---------------------------------------------------------------- anuncio

    /** Guarda o envelope assinado que passou na conferencia, com a origem que respondeu. */
    public void guardarEnvelope(String corpo, String origem) {
        store.gravarTexto(CHAVE_ENVELOPE, corpo);
        store.gravarTexto(CHAVE_ORIGEM, origem);
        store.gravarTexto(CHAVE_ERRO, null);
    }

    /**
     * Reabre e reconferi a assinatura do que esta guardado. Null quando nao ha guarda,
     * quando ela nao abre ou quando a assinatura nao bate: o aviso entao e como se nao
     * houvesse novidade, nunca como se houvesse.
     */
    public ManifestoDoCanal.Anuncio anuncioDaGuarda(B64 base64) {
        return anuncioDaGuarda(base64, ManifestoDoCanal.chaveDaCasa());
    }

    /** A mesma guarda, conferida contra a chave que quem chama indica. */
    public ManifestoDoCanal.Anuncio anuncioDaGuarda(B64 base64, byte[] chavePublica) {
        String corpo = store.texto(CHAVE_ENVELOPE);
        if (corpo == null || corpo.isEmpty()) {
            return null;
        }
        try {
            return ManifestoDoCanal.analisar(corpo, base64, chavePublica);
        } catch (ManifestoDoCanal.Falha rejeitado) {
            limparGuarda();
            return null;
        }
    }

    /** De qual endereco veio o envelope guardado. */
    public String origem() {
        return textoOuVazio(store.texto(CHAVE_ORIGEM));
    }

    private void limparGuarda() {
        store.gravarTexto(CHAVE_ENVELOPE, null);
        store.gravarTexto(CHAVE_ORIGEM, null);
    }

    // ---------------------------------------------------------------- preferencias

    /** Nome da versao que a pessoa mandou nao lembrar mais (o "Depois" da tela). */
    public String versaoPulada() {
        return textoOuVazio(store.texto(CHAVE_PULADA));
    }

    public void pularVersao(String nomeVersao) {
        store.gravarTexto(CHAVE_PULADA, nomeVersao);
    }

    /** Por que a ultima tentativa falhou, em linguagem curta; null quando deu certo. */
    public String ultimoErro() {
        return textoOuVazio(store.texto(CHAVE_ERRO));
    }

    public void anotarErro(String motivo) {
        store.gravarTexto(CHAVE_ERRO, motivo);
    }

    // ---------------------------------------------------------------- miudezas

    private static String textoOuVazio(String valor) {
        return valor == null ? "" : valor;
    }

    private static long numero(String texto) {
        if (texto == null) {
            return 0L;
        }
        try {
            return Math.max(0L, Long.parseLong(texto.trim()));
        } catch (RuntimeException invalido) {
            return 0L;
        }
    }
}
