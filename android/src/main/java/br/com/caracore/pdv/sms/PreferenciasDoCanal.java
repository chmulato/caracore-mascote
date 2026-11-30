package br.com.caracore.pdv.sms;

import android.content.Context;
import android.content.SharedPreferences;

/**
 * A memoria do canal de atualizacao escrita nas preferencias do app.
 *
 * guarda texto, nada de dado da loja: o envelope conferido, o carimbo da ultima
 * consulta e a escolha da pessoa. O texto do envelope e o anuncio ja assinado que
 * o celular leu, e ele so vale depois de re-conferido na volta, porque a firma
 * cobre o conteudo e nao a memoria do celular.
 */
public final class PreferenciasDoCanal implements ChaveValor {

    private static final String ARQUIVO = "gaspar_canal";

    private final SharedPreferences prefs;

    public PreferenciasDoCanal(Context context) {
        prefs = context.getApplicationContext()
                .getSharedPreferences(ARQUIVO, Context.MODE_PRIVATE);
    }

    @Override
    public String texto(String chave) {
        return prefs.getString(chave, null);
    }

    @Override
    public void gravarTexto(String chave, String valor) {
        if (valor == null) {
            prefs.edit().remove(chave).apply();
        } else {
            prefs.edit().putString(chave, valor).apply();
        }
    }
}
