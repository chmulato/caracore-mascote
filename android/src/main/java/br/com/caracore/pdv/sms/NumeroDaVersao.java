package br.com.caracore.pdv.sms;

/**
 * Comparar numero de versao do Gaspar, do mesmo jeito que o computador compara
 * (gaspar/updates.py::_anterior): segmentos separados por ponto, "v" da frente fora,
 * faltante vale zero.
 *
 * So se comparam os inteiros. O que nao e inteiro (um sufixo de teste, um "beta") nao
 * tem ordem aqui: o celular recusa a ideia em vez de chutar, e devolve false. O piso
 * publicado pela casa e numerico (min_supported), entao nada do que existe hoje depende
 * desse caso.
 */
final class NumeroDaVersao {

    private NumeroDaVersao() {
    }

    /** true quando {@code atual} fica abaixo de {@code referencia}. */
    static boolean anterior(String atual, String referencia) {
        int[] agora = ler(atual);
        int[] piso = ler(referencia);
        if (agora == null || piso == null) {
            return false;
        }
        int casas = Math.max(agora.length, piso.length);
        for (int i = 0; i < casas; i++) {
            int a = i < agora.length ? agora[i] : 0;
            int b = i < piso.length ? piso[i] : 0;
            if (a != b) {
                return a < b;
            }
        }
        return false;
    }

    /** Os segmentos inteiros da versao; null quando algum deles nao e inteiro. */
    static int[] ler(String versao) {
        String texto = limpa(versao);
        if (texto.isEmpty()) {
            return null;
        }
        String[] partes = texto.split("\\.", -1);
        int[] saida = new int[partes.length];
        for (int i = 0; i < partes.length; i++) {
            String parte = partes[i];
            if (parte.isEmpty() || !todosDigitos(parte)) {
                return null;
            }
            int valor = 0;
            for (int d = 0; d < parte.length(); d++) {
                valor = valor * 10 + (parte.charAt(d) - '0');
                if (valor > 1_000_000_000) {
                    return null;
                }
            }
            saida[i] = valor;
        }
        return saida;
    }

    private static String limpa(String versao) {
        String texto = versao == null ? "" : versao.trim();
        if (texto.startsWith("v") || texto.startsWith("V")) {
            texto = texto.substring(1).trim();
        }
        return texto;
    }

    private static boolean todosDigitos(String parte) {
        for (int i = 0; i < parte.length(); i++) {
            char c = parte.charAt(i);
            if (c < '0' || c > '9') {
                return false;
            }
        }
        return true;
    }
}
