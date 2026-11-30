package br.com.caracore.pdv.sms;

/**
 * O carimbo de formato que acompanha cada blob cifrado escrito neste aparelho.
 *
 * Um blob que nao abre pode ter duas causas opostas: a chave do Android Keystore mudou
 * (o que acontece quando o APK e reinstalado com outra assinatura) ou quem gravou usou um
 * formato mais novo que este app (o que acontece depois de um rollback). Por fora as duas
 * sao o mesmo erro de autenticacao, e antes daqui o app resolvia calado: dizia que nao
 * havia segredo nenhum, regravava na primeira chance e o lojista perdia a protegao de
 * ponta a ponta sem ver nada na tela.
 *
 * O carimbo mora numa chave AO LADO do blob, e nao na frente dele: assim a versao
 * anterior do app continua lendo o que esta versao gravou e voltar atras nao custa o
 * segredo digitado. Um formato mais novo nunca e aberto por esta versao, porque o
 * conteudo pode ter outro desenho e seria lido torto.
 *
 * Nada aqui decifra segredo de verdade: a classe recebe a cifra e nomeia o que o
 * carimbo e a sonda dizem. Por isso da para conferir na maquina de testes, sem celular.
 */
final class CarimboDeFormato {

    /** O formato de blob que esta versao sabe escrever. */
    static final String NOSSO = "gk1";

    /** Texto curto e fixo, cifrado com a chave de agora: prova de que a chave ainda e a mesma. */
    private static final String SONDA = "gaspar-carimbo-v1";

    private CarimboDeFormato() {
    }

    /** O que ha guardado neste aparelho, dito sem expor conteudo nenhum. */
    enum Estado {
        /** Nada foi gravado: o lojista ainda nao configurou esta parte. */
        NENHUM,
        /** Abre com a chave deste aparelho. */
        ABRE,
        /** A chave do aparelho nao e mais a mesma de quem gravou: digite de novo. */
        CHAVE_TROCADA,
        /** A chave confere e o blob nao abre: o que esta guardado se danificou. */
        DANO,
        /** Gravado por um app mais novo: esta versao nao interpreta o conteudo. */
        FORMATO_MAIS_NOVO
    }

    /** A cifra do segredo entra aqui: em producao e a do Keystore, no teste e uma do JVM. */
    interface Cifra {
        String cifrar(String texto) throws Exception;

        String decifrar(String blob) throws Exception;
    }

    /** O resultado de uma leitura: o texto aberto, ou o motivo de nao ter aberto. */
    static final class Abertura {
        final String texto;
        final Estado estado;

        private Abertura(String texto, Estado estado) {
            this.texto = texto;
            this.estado = estado;
        }

        boolean abriu() {
            return estado == Estado.ABRE;
        }
    }

    static String chaveCarimbo(String nome) {
        return nome + ".carimbo";
    }

    static String chaveSonda(String nome) {
        return nome + ".sonda";
    }

    /** 0 = gravado antes de existir carimbo, 1 = o formato desta versao, -1 = mais novo. */
    static int formato(String carimbo) {
        if (carimbo == null || carimbo.trim().isEmpty()) {
            return 0;
        }
        return NOSSO.equals(carimbo.trim()) ? 1 : -1;
    }

    /** Esta versao pode tentar abrir o blob? Um formato mais novo, nunca. */
    static boolean legivel(String carimbo) {
        return formato(carimbo) >= 0;
    }

    /** A sonda selada com a cifra de agora, para a proxima leitura conferir. */
    static String selar(Cifra cifra) {
        try {
            return cifra.cifrar(SONDA);
        } catch (Exception naoFoi) {
            // sem sonda a proxima leitura nao consegue separar chave trocada de conteudo torto
            return null;
        }
    }

    static boolean confere(Cifra cifra, String sonda) {
        if (sonda == null) {
            return false;
        }
        try {
            return SONDA.equals(cifra.decifrar(sonda));
        } catch (Exception naoAbre) {
            return false;
        }
    }

    /**
     * Abre o que esta guardado nomeando o motivo quando nao abre.
     *
     * @param blob    o cifrado como veio; null quando nao ha nada
     * @param carimbo o formato gravado ao lado do blob; null = veio de versao anterior
     * @param sonda   a sonda selada gravada junto; null = versao anterior nao gravava
     */
    static Abertura tentar(String blob, String carimbo, String sonda, Cifra cifra) {
        if (blob == null || blob.trim().isEmpty()) {
            return new Abertura(null, Estado.NENHUM);
        }
        if (!legivel(carimbo)) {
            return new Abertura(null, Estado.FORMATO_MAIS_NOVO);
        }
        try {
            return new Abertura(cifra.decifrar(blob), Estado.ABRE);
        } catch (Exception naoAbre) {
            return new Abertura(null, motivo(carimbo, sonda, confere(cifra, sonda)));
        }
    }

    /**
     * O nome do fracasso. Com carimbo desta casa (ou de casa nenhuma) e sonda que nao abre,
     * a chave do aparelho e outra. Com a sonda abrindo, a chave e a mesma e o estrago e no blob.
     * Sem sonda nada prova a chave, entao o remedio dito ao lojista e o mesmo: digitar de novo.
     */
    static Estado motivo(String carimbo, String sonda, boolean sondaAbre) {
        if (formato(carimbo) < 0) {
            return Estado.FORMATO_MAIS_NOVO;
        }
        if (sonda == null) {
            return Estado.CHAVE_TROCADA;
        }
        return sondaAbre ? Estado.DANO : Estado.CHAVE_TROCADA;
    }

    /** true quando o que a tela deve pedir e o segredo digitado de novo. */
    static boolean pedeReconfiguracao(Estado estado) {
        return estado == Estado.CHAVE_TROCADA || estado == Estado.DANO;
    }
}
