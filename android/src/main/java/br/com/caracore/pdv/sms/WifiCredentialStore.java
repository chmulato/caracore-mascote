package br.com.caracore.pdv.sms;

import android.content.Context;
import android.content.SharedPreferences;
import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;
import android.util.Base64;

import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.security.KeyStore;

import javax.crypto.Cipher;
import javax.crypto.KeyGenerator;
import javax.crypto.SecretKey;
import javax.crypto.spec.GCMParameterSpec;

/**
 * Guarda o nome e a senha da rede da loja cifrados por uma chave do Android Keystore.
 * A senha só é devolvida quando a tela confirma que o dono do celular autorizou.
 */
public final class WifiCredentialStore {

    private static final String PREFS = "pdv_wifi_prefs";
    private static final String KEY_SSID = "wifi_ssid_enc";
    private static final String KEY_SENHA = "wifi_senha_enc";
    private static final String KEYSTORE = "AndroidKeyStore";
    private static final String ALIAS = "gaspar_wifi_key";
    private static final String ALG = "AES/GCM/NoPadding";
    private static final int IV_LEN = 12;

    private WifiCredentialStore() {
    }

    /** A cifra desta casa, entregue ao carimbo para ele nomear o que nao abre. */
    private static final CarimboDeFormato.Cifra CIFRA = new CarimboDeFormato.Cifra() {
        @Override
        public String cifrar(String texto) throws Exception {
            return WifiCredentialStore.cifrar(texto);
        }

        @Override
        public String decifrar(String blob) throws Exception {
            return WifiCredentialStore.decifrar(blob);
        }
    };

    private static SharedPreferences prefs(Context context) {
        return context.getApplicationContext().getSharedPreferences(PREFS, Context.MODE_PRIVATE);
    }

    private static SecretKey chave() throws Exception {
        KeyStore ks = KeyStore.getInstance(KEYSTORE);
        ks.load(null);
        if (ks.containsAlias(ALIAS)) {
            KeyStore.Entry entry = ks.getEntry(ALIAS, null);
            if (entry instanceof KeyStore.SecretKeyEntry) {
                return ((KeyStore.SecretKeyEntry) entry).getSecretKey();
            }
        }
        KeyGenerator kg = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, KEYSTORE);
        kg.init(new KeyGenParameterSpec.Builder(ALIAS,
                KeyProperties.PURPOSE_ENCRYPT | KeyProperties.PURPOSE_DECRYPT)
                .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
                .setKeySize(256)
                .build());
        return kg.generateKey();
    }

    private static String cifrar(String texto) throws Exception {
        Cipher c = Cipher.getInstance(ALG);
        c.init(Cipher.ENCRYPT_MODE, chave());
        byte[] iv = c.getIV();
        byte[] dados = c.doFinal(texto.getBytes(StandardCharsets.UTF_8));
        ByteBuffer out = ByteBuffer.allocate(iv.length + dados.length);
        out.put(iv);
        out.put(dados);
        return Base64.encodeToString(out.array(), Base64.NO_WRAP);
    }

    private static String decifrar(String b64) throws Exception {
        byte[] bruto = Base64.decode(b64, Base64.NO_WRAP);
        ByteBuffer buf = ByteBuffer.wrap(bruto);
        byte[] iv = new byte[IV_LEN];
        buf.get(iv);
        byte[] dados = new byte[buf.remaining()];
        buf.get(dados);
        Cipher c = Cipher.getInstance(ALG);
        c.init(Cipher.DECRYPT_MODE, chave(), new GCMParameterSpec(128, iv));
        return new String(c.doFinal(dados), StandardCharsets.UTF_8);
    }

    public static boolean guardar(Context context, String ssid, String senha) {
        if (ssid == null || ssid.trim().isEmpty() || senha == null || senha.isEmpty()) {
            return false;
        }
        try {
            String rede = cifrar(ssid.trim());
            String secredo = cifrar(senha);
            String sonda = CarimboDeFormato.selar(CIFRA);
            prefs(context).edit()
                    .putString(KEY_SSID, rede)
                    .putString(KEY_SENHA, secredo)
                    .putString(CarimboDeFormato.chaveCarimbo(KEY_SSID), CarimboDeFormato.NOSSO)
                    .putString(CarimboDeFormato.chaveCarimbo(KEY_SENHA), CarimboDeFormato.NOSSO)
                    .putString(CarimboDeFormato.chaveSonda(KEY_SSID), sonda)
                    .putString(CarimboDeFormato.chaveSonda(KEY_SENHA), sonda)
                    .apply();
            return true;
        } catch (Exception e) {
            PdvSmsLogger.i("WifiStore", "nao foi possivel guardar: " + e.getClass().getSimpleName());
            return false;
        }
    }

    public static boolean temRede(Context context) {
        return estado(context, KEY_SSID) == CarimboDeFormato.Estado.ABRE;
    }

    /** Nome da rede guardada; não é segredo e pode ser mostrado no painel. */
    public static String ssid(Context context) {
        return abrir(context, KEY_SSID).texto;
    }

    public static boolean temSenha(Context context) {
        return estado(context, KEY_SENHA) == CarimboDeFormato.Estado.ABRE;
    }

    /**
     * O que a senha guardada desta rede esta dizendo: nada, aberta, chave trocada,
     * conteudo danificado ou gravada por um app mais novo. A tela usa isto para nao
     * deixar o envio sair em claro sem que o lojista veja.
     */
    public static CarimboDeFormato.Estado estadoSenha(Context context) {
        return estado(context, KEY_SENHA);
    }

    /** Só devolve a senha com autorização explícita da tela. */
    public static String senha(Context context, boolean autorizado) {
        if (!autorizado) return null;
        return abrir(context, KEY_SENHA).texto;
    }

    private static CarimboDeFormato.Estado estado(Context context, String chave) {
        return abrir(context, chave).estado;
    }

    /** Abre o que esta guardado e, quando nao abre, nomeia o motivo sem tocar no conteudo. */
    private static CarimboDeFormato.Abertura abrir(Context context, String chave) {
        SharedPreferences saved = prefs(context);
        CarimboDeFormato.Abertura tentativa = CarimboDeFormato.tentar(
                saved.getString(chave, null),
                saved.getString(CarimboDeFormato.chaveCarimbo(chave), null),
                saved.getString(CarimboDeFormato.chaveSonda(chave), null),
                CIFRA);
        if (!tentativa.abriu() && tentativa.estado != CarimboDeFormato.Estado.NENHUM) {
            PdvSmsLogger.i("WifiStore", "rede indisponivel: " + tentativa.estado);
        }
        return tentativa;
    }
}
