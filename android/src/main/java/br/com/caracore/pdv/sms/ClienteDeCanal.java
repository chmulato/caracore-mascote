package br.com.caracore.pdv.sms;

import java.io.IOException;
import java.util.Locale;

/**
 * Quem vai ao canal, confere e diz o que a tela deve fazer. Espelho do Vigia do
 * computador (gaspar/updates.py), com tres cuidados proprios do celular:
 *
 * 1. So fala para fora se a pessoa ligou a checagem. Desligado, nenhuma conexao e
 *    aberta, e isto e provado em teste.
 * 2. Nada bloqueia a tela: a consulta roda em linha propria e devolve o resultado
 *    depois. Quem recebe decide como voltar para a interface.
 * 3. Sem internet, endereco fora e manifesto recusado sao a mesma coisa na pratica:
 *    o app segue funcionando e o aviso fica como estava. O motivo vai para o log,
 *    nunca para um popup.
 *
 * O pedido leva so o numero da versao instalada e o nome do canal. Nao sai do celular
 * nada que aponte para a pessoa ou para a loja dela.
 *
 * O piso publicado no manifesto (min_supported) e comparado com o nome da versao
 * instalada. Abaixo dele, a tela deixa de oferecer o "Depois", mas nenhuma funcao do app
 * se desliga: o aviso e a acao, nao a trava.
 */
public final class ClienteDeCanal {

    /** O mesmo arquivo que o computador ja le; o pacote do celular esta dentro dele. */
    public static final String URL_PRINCIPAL = "https://api.caracore.com.br/releases/gaspar/latest.json";
    /** A reserva antiga, ainda no ar, para o caso de o gateway principal falhar. */
    public static final String URL_RESERVA = "https://gaspar.caracore.com.br/latest.json";

    /** Piso entre duas tentativas, mesmo que a pessoa aperte o botao da tela. */
    public static final int INTERVALO_MINIMO_SEGUNDOS = 30 * 60;
    /** Cadencia normal, para quem chama de tempos em tempos. */
    public static final int INTERVALO_CONSULTA_SEGUNDOS = 6 * 3600;

    private static final String[] ORIGENS = {URL_PRINCIPAL, URL_RESERVA};

    public enum Estado {
        /** A checagem esta desligada na tela: nenhuma conexao foi aberta. */
        DESLIGADO,
        /** A ultima tentativa e muito recente para outra. */
        CEDO_DEMAIS,
        /** Conferiu e nao ha pacote mais novo que este. */
        SEM_NOVIDADE,
        /** O manifesto assinado ainda nao anuncia pacote de celular. */
        SEM_PACOTE,
        /** Ha pacote mais novo, conferido e assinado: a tela pode avisar. */
        PACOTE_NOVO,
        /**
         * Ha pacote mais novo e esta versao caiu abaixo do piso que o canal publicou
         * (min_supported): o aviso deixa de ser opcional e o "Depois" nao vale.
         */
        ABAIXO_DO_PISO,
        /** Nada conferiu: nem rede, nem assinatura. A guarda antiga continua valendo. */
        RECUSADO
    }

    /** O resultado de uma volta de consulta. */
    public static final class Verificacao {
        public final Estado estado;
        public final ManifestoDoCanal.Anuncio anuncio;
        /** Frase curta para o log e para o "por que" discreto da tela. */
        public final String detalhe;

        Verificacao(Estado estado, ManifestoDoCanal.Anuncio anuncio, String detalhe) {
            this.estado = estado;
            this.anuncio = anuncio;
            this.detalhe = detalhe == null ? "" : detalhe;
        }

        public boolean mostraAviso() {
            return estado == Estado.PACOTE_NOVO || estado == Estado.ABAIXO_DO_PISO;
        }

        /** true quando a tela nao pode oferecer o "Depois": o proprio manifesto manda. */
        public boolean exigeAtualizacao() {
            return estado == Estado.ABAIXO_DO_PISO || (anuncio != null && anuncio.obrigatoria);
        }
    }

    /** Devolve o resultado na linha que rodou a consulta, nao na da tela. */
    public interface Ouvinte {
        void aoTerminar(Verificacao verificacao);
    }

    private final TransporteDoCanal transporte;
    private final MemoriaDoCanal memoria;
    private final B64 base64;
    private final int codigoLocal;
    /** O nome da versao instalada, para comparar com o piso que o canal publica. */
    private final String nomeLocal;
    /** No celular e o pin da casa; a bancada passa a dela para assinar o proprio manifesto. */
    private final byte[] chavePublica;

    public ClienteDeCanal(TransporteDoCanal transporte, MemoriaDoCanal memoria, B64 base64, int codigoLocal,
            String nomeLocal) {
        this(transporte, memoria, base64, codigoLocal, nomeLocal, ManifestoDoCanal.chaveDaCasa());
    }

    public ClienteDeCanal(TransporteDoCanal transporte, MemoriaDoCanal memoria, B64 base64, int codigoLocal,
            String nomeLocal, byte[] chavePublica) {
        this.transporte = transporte;
        this.memoria = memoria;
        this.base64 = base64;
        this.codigoLocal = codigoLocal;
        this.nomeLocal = nomeLocal == null ? "" : nomeLocal;
        this.chavePublica = chavePublica;
    }

    /** true quando a cadencia ja permite uma tentativa nova. */
    public boolean deveConsultar(long agoraEmSegundos) {
        return agoraEmSegundos - memoria.ultimaConsulta() >= INTERVALO_MINIMO_SEGUNDOS;
    }

    /**
     * Vai ao canal e diz o que viu. Com {@code forcando} a tela manda ignorar o piso de
     * meia hora; o restante das regras e o mesmo.
     */
    public Verificacao consultar(boolean forcando, long agoraEmSegundos) {
        if (!memoria.estaLigado()) {
            return new Verificacao(Estado.DESLIGADO, null, "a checagem esta desligada");
        }
        if (!forcando && !deveConsultar(agoraEmSegundos)) {
            ClienteDeCanal.Verificacao guardado = daGuarda();
            return new Verificacao(Estado.CEDO_DEMAIS, guardado.anuncio,
                    "a ultima checagem ainda e muito recente");
        }
        String motivos = "";
        for (String origem : ORIGENS) {
            String endereco = comConsulta(origem);
            try {
                TransporteDoCanal.Resposta resposta = transporte.obter(endereco);
                String corpo = new String(resposta.corpo, java.nio.charset.StandardCharsets.UTF_8);
                ManifestoDoCanal.Anuncio anuncio = ManifestoDoCanal.analisar(corpo, base64, chavePublica);
                memoria.marcarConsulta(agoraEmSegundos);
                memoria.guardarEnvelope(corpo, endereco);
                return decidir(anuncio, "");
            } catch (IOException rede) {
                motivos = junta(motivos, nomeDaOrigem(origem) + ": " + mensagem(rede));
            } catch (ManifestoDoCanal.Falha recusado) {
                motivos = junta(motivos, nomeDaOrigem(origem) + ": " + recusado.getMessage());
            } catch (RuntimeException inesperado) {
                // um transporte mal comportado nao pode derrubar o app inteiro
                motivos = junta(motivos, nomeDaOrigem(origem) + ": " + mensagem(inesperado));
            }
        }
        memoria.marcarConsulta(agoraEmSegundos);
        memoria.anotarErro(motivos);
        return new Verificacao(Estado.RECUSADO, daGuarda().anuncio, motivos);
    }

    /** O que a guarda diz agora, sem abrir nenhuma conexao. */
    public Verificacao daGuarda() {
        ManifestoDoCanal.Anuncio anuncio = memoria.anuncioDaGuarda(base64, chavePublica);
        if (anuncio == null) {
            return new Verificacao(Estado.SEM_NOVIDADE, null, "nenhum anuncio conferido na memoria");
        }
        return decidir(anuncio, "vem da memoria");
    }

    /** Roda {@link #consultar} em linha propria e devolve o resultado depois. */
    public void consultarAssincrono(final boolean forcando, final Ouvinte ouvinte) {
        final long agora = System.currentTimeMillis() / 1000L;
        Thread linha = new Thread(new Runnable() {
            @Override
            public void run() {
                Verificacao verificacao;
                try {
                    verificacao = consultar(forcando, agora);
                } catch (RuntimeException caiu) {
                    verificacao = new Verificacao(Estado.RECUSADO, null, mensagem(caiu));
                }
                ouvinte.aoTerminar(verificacao);
            }
        }, "gaspar-canal");
        linha.setDaemon(true);
        linha.start();
    }

    // ------------------------------------------------------------------ miudezas

    private Verificacao decidir(ManifestoDoCanal.Anuncio anuncio, String sufixo) {
        if (anuncio.pacote == null) {
            return new Verificacao(Estado.SEM_PACOTE, anuncio,
                    junta(sufixo, "o canal ainda nao anuncia pacote de celular"));
        }
        if (!anuncio.pacote.maisNovoQue(codigoLocal)) {
            return new Verificacao(Estado.SEM_NOVIDADE, anuncio,
                    junta(sufixo, "o celular ja esta na versao do canal"));
        }
        // O piso vem antes do "Depois": quem esta abaixo do que a casa ainda suporta nao
        // pode escolher ficar. E so um aviso mais forte na tela, nunca um bloqueio do
        // envio e do recebimento que ja estao configurados.
        if (NumeroDaVersao.anterior(nomeLocal, anuncio.piso)) {
            return new Verificacao(Estado.ABAIXO_DO_PISO, anuncio,
                    junta(sufixo, "esta instalada a versao " + nomeLocal + ", o canal suporta a partir da "
                            + anuncio.piso));
        }
        if (!anuncio.obrigatoria && anuncio.pacote.nome.equals(memoria.versaoPulada())) {
            return new Verificacao(Estado.SEM_NOVIDADE, anuncio,
                    junta(sufixo, "a pessoa pediu para nao lembrar desta versao"));
        }
        return new Verificacao(Estado.PACOTE_NOVO, anuncio, junta(sufixo, "ha pacote novo conferido"));
    }

    /** O pedido informa a versao instalada e o canal; so isso. */
    private String comConsulta(String origem) {
        return origem + "?app=" + ManifestoDoCanal.APP_ID + "&channel=" + ManifestoDoCanal.CANAL
                + "&version_code=" + codigoLocal;
    }

    private static String nomeDaOrigem(String origem) {
        return URL_RESERVA.equals(origem) ? "reserva" : "gateway";
    }

    private static String mensagem(Exception erro) {
        String texto = erro.getMessage();
        return texto == null || texto.isEmpty() ? erro.getClass().getSimpleName() : texto;
    }

    private static String junta(String antes, String depois) {
        if (antes == null || antes.isEmpty()) {
            return depois;
        }
        if (depois == null || depois.isEmpty()) {
            return antes;
        }
        return antes + " | " + depois;
    }

    /** Usado por quem mostra a cadencia na tela, em minutos, sem contar segundos a toa. */
    public static String descreveIntervalo() {
        return String.format(Locale.US, "%d horas", INTERVALO_CONSULTA_SEGUNDOS / 3600);
    }
}
