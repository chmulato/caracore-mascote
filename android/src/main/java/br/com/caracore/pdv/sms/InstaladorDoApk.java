package br.com.caracore.pdv.sms;

import android.content.Context;
import android.content.Intent;
import android.net.Uri;
import android.os.Build;
import android.provider.Settings;

import androidx.core.content.FileProvider;

import java.io.File;

/**
 * A entrega do APK conferido ao Android, para a pessoa instalar.
 *
 * O arquivo nunca sai do cache do proprio app e nunca e oferecido por caminho
 * puro: desde o API 24, que e o minimo desta casa, o Android recusa file:// numa
 * intent de instalacao e exige um URI do FileProvider com leitura concedida so
 * para esta entrega. É por isso que o AndroidManifest declara um provider com a
 * mesma AUTORIDADE daqui e a mesma pasta de {@link #diretorioDoApk}.
 *
 * Instalar um pacote de fora da loja e escolha da pessoa, nunca do app: por isso
 * a permissao REQUEST_INSTALL_PACKAGES nao e pedida sozinha nem negada em
 * silencio. Quem aperta "Baixar" e levado ao ajuste do sistema quando o celular
 * ainda nao deixa, e a decisao continua sendo dela.
 */
public final class InstaladorDoApk {

    /** Precisa bater no android:authorities do provider do AndroidManifest.xml. */
    public static final String AUTORIDADE = "br.com.caracore.pdv.sms.canal.fileprovider";

    /** Pasta do cache onde o APK baixado mora; precisa bater no res/xml/file_paths.xml. */
    public static final String PASTA_NO_CACHE = "canal";

    private InstaladorDoApk() {
    }

    public static File diretorioDoApk(Context contexto) {
        return new File(contexto.getCacheDir(), PASTA_NO_CACHE);
    }

    /**
     * true quando o celular ja admite que este app abra a tela de instalacao. Antes
     * do API 26 nao existia a verificacao por app, e quem decide e o proprio Android
     * no momento em que a intent abre.
     */
    public static boolean podePedirInstalacao(Context contexto) {
        if (Build.VERSION.SDK_INT < 26) {
            return true;
        }
        try {
            return contexto.getPackageManager().canRequestPackageInstalls();
        } catch (RuntimeException naoSabe) {
            return false;
        }
    }

    /** A tela do Android onde a pessoa libera instalar apps deste app (API 26+). */
    public static Intent telaParaLiberalInstalacao(Context contexto) {
        return new Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES,
                Uri.parse("package:" + contexto.getPackageName()));
    }

    /**
     * A intent de instalacao do APK ja baixado e conferido. O re-conferir o
     * SHA-256 aqui nao e luxo: e a ultima olhada antes de o Android abrir o
     * pacote, e pega o arquivo que mudou de disco entre a descida e o toque.
     */
    public static File paraInstalar(Context contexto, File apk, String sha256DoManifesto) throws Falha {
        if (apk == null || !apk.isFile()) {
            throw new Falha("o arquivo baixado nao esta mais no celular");
        }
        if (!DescarregaApk.confere(apk, sha256DoManifesto)) {
            apk.delete();
            throw new Falha("o arquivo baixado nao confere com o do manifesto");
        }
        return apk;
    }

    public static Intent intentDeInstalacao(Context contexto, File apk) {
        Uri uri = FileProvider.getUriForFile(contexto, AUTORIDADE, apk);
        Intent intent = new Intent(Intent.ACTION_VIEW);
        intent.setDataAndType(uri, "application/vnd.android.package-archive");
        intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
        intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        return intent;
    }

    /** O motivo de a instalacao nao ter aberto, dito em linguagem de balcao. */
    public static final class Falha extends Exception {
        Falha(String motivo) {
            super(motivo);
        }
    }
}
