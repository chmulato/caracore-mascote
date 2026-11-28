package br.com.caracore.pdv.sms;

import org.junit.Test;

import java.nio.charset.StandardCharsets;
import java.util.Base64;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertNotNull;
import static org.junit.Assert.assertNull;
import static org.junit.Assert.assertTrue;
import static org.junit.Assert.fail;

/**
 * A leitura do manifesto assinado pelo lado do celular.
 *
 * O caso mais importante e o arquivo publicado de verdade, guardado em
 * src/test/resources/canal/latest-174.json: ele foi medido no gateway em 28/11/2026 e
 * e assinado pela chave da casa. Se a conta ou o pin da chave quebrarem, este teste
 * denuncia sem precisar de internet nem de celular.
 */
public class ManifestoDoCanalTest {

    private static final String FIXO_PUBLICADO = "/canal/latest-174.json";
    private static final CanalDeTeste.Par PAR = new CanalDeTeste.Par();

    @Test
    public void oManifestoPublicadoConfereComAChavePinada() throws Exception {
        String corpo = CanalDeTeste.recurso(FIXO_PUBLICADO);
        ManifestoDoCanal.Anuncio anuncio = ManifestoDoCanal.analisar(corpo, CanalDeTeste.BASE64);
        assertEquals("1.7.4", anuncio.versao);
        assertEquals("gaspar-2026-11", anuncio.chaveId);
        assertFalse("a 1.7.4 foi publicada sem obrigatoriedade", anuncio.obrigatoria);
        assertFalse("notas vazias nao dariam aviso na tela", anuncio.notas.isEmpty());
        assertTrue("published_at vem do payload assinado", anuncio.publicadoEm.startsWith("2026-11-"));
        assertNull("o manifesto de hoje ainda nao anuncia pacote de celular", anuncio.pacote);
    }

    /** Adulterar o payload depois de assinado e a unica tentativa que importa. */
    @Test
    public void umaLetraTrocadaNoManifestoPublicadoDerrubaAAssinatura() throws Exception {
        String corpo = CanalDeTeste.recurso(FIXO_PUBLICADO);
        org.json.JSONObject envelope = new org.json.JSONObject(corpo);
        byte[] payload = Base64.getDecoder().decode(envelope.getString("payload"));
        String original = new String(payload, StandardCharsets.UTF_8);
        assertTrue("o recorte do teste precisa achar a versao publicada", original.contains("1.7.4"));
        String texto = original.replace("1.7.4", "9.9.9");
        envelope.put("payload", Base64.getEncoder().encodeToString(texto.getBytes(StandardCharsets.UTF_8)));
        try {
            ManifestoDoCanal.analisar(envelope.toString(), CanalDeTeste.BASE64);
            fail("manifesto adulterado nao pode passar");
        } catch (ManifestoDoCanal.Falha recusado) {
            assertTrue(recusado.getMessage(), recusado.getMessage().contains("assinatura"));
        }
    }

    @Test
    public void oPacoteDoCelularVemDoAssetAnunciado() throws Exception {
        String corpo = PAR.envelope(CanalDeTeste.comApk("2.1", CanalDeTeste.apkBom(10, "2.1")));
        ManifestoDoCanal.Anuncio anuncio = ManifestoDoCanal.analisar(corpo, CanalDeTeste.BASE64, PAR.chavePublica);
        assertEquals("2.1", anuncio.versao);
        assertNotNull("o asset anunciado tem de aparecer", anuncio.pacote);
        assertEquals(10, anuncio.pacote.codigo);
        assertEquals("2.1", anuncio.pacote.nome);
        assertEquals(64, anuncio.pacote.sha256.length());
        assertTrue("o endereco tem de ser HTTPS", anuncio.pacote.url.startsWith("https://"));
        assertTrue(anuncio.pacote.maisNovoQue(9));
        assertFalse("nao ha novidade para quem ja esta acima", anuncio.pacote.maisNovoQue(10));
    }

    @Test
    public void manifestoDeOutroAplicativoOuDeOutroCanalErecusado() throws Exception {
        org.json.JSONObject deOutro = CanalDeTeste.payload("2.1");
        deOutro.put("appId", "hub");
        recusao(PAR.envelope(deOutro), "outro aplicativo");
        org.json.JSONObject deOutroCanal = CanalDeTeste.payload("2.1");
        deOutroCanal.put("channel", "beta");
        recusao(PAR.envelope(deOutroCanal), "outro canal");
    }

    /** O asset existe mas esta incompleto: melhor nao avisar nada do que apontar torto. */
    @Test
    public void pacoteMalFormadoErecusado() {
        recusao(PAR.envelope(CanalDeTeste.comApk("2.1",
                CanalDeTeste.apk(0, "2.1", "https://caracore.com.br/a.apk", CanalDeTeste.shaDe("a".getBytes()), 1))),
                "version_code");
        recusao(PAR.envelope(CanalDeTeste.comApk("2.1",
                CanalDeTeste.apk(10, "", "https://caracore.com.br/a.apk", CanalDeTeste.shaDe("a".getBytes()), 1))),
                "version_name");
        recusao(PAR.envelope(CanalDeTeste.comApk("2.1",
                CanalDeTeste.apk(10, "2.1", "http://caracore.com.br/a.apk", CanalDeTeste.shaDe("a".getBytes()), 1))),
                "HTTPS");
        recusao(PAR.envelope(CanalDeTeste.comApk("2.1",
                CanalDeTeste.apk(10, "2.1", "https://caracore.com.br/a.apk", "nao-e-hash", 1))), "sha256");
    }

    /** Assinar com outro par e o ataque do servidor comprometido: o pin nao deixa. */
    @Test
    public void assinaturaDeOutroParNaoValeNada() {
        CanalDeTeste.Par invasor = new CanalDeTeste.Par();
        String corpo = invasor.envelope(CanalDeTeste.comApk("2.1", CanalDeTeste.apkBom(10, "2.1")));
        try {
            ManifestoDoCanal.analisar(corpo, CanalDeTeste.BASE64);
            fail("manifesto assinado por outro par nao pode passar na chave da casa");
        } catch (ManifestoDoCanal.Falha recusado) {
            assertTrue(recusado.getMessage(), recusado.getMessage().contains("assinatura"));
        }
    }

    @Test
    public void respostaForaDoFormatoOuGiganteErecusada() {
        recusao(PAR.envelope(CanalDeTeste.payload("")), "sem versao");
        try {
            ManifestoDoCanal.analisar(null, CanalDeTeste.BASE64);
            fail("resposta vazia nao pode passar");
        } catch (ManifestoDoCanal.Falha recusado) {
            assertNotNull(recusado.getMessage());
        }
        try {
            StringBuilder enorme = new StringBuilder();
            for (int i = 0; i < ManifestoDoCanal.LIMITE_BYTES + 1; i++) {
                enorme.append('x');
            }
            ManifestoDoCanal.analisar(enorme.toString(), CanalDeTeste.BASE64);
            fail("manifesto maior que o teto nao pode ser lido");
        } catch (ManifestoDoCanal.Falha recusado) {
            assertTrue(recusado.getMessage(), recusado.getMessage().contains("grande demais"));
        }
        try {
            ManifestoDoCanal.analisar("isto nao e json", CanalDeTeste.BASE64);
            fail("corpo que nao abre nao pode passar");
        } catch (ManifestoDoCanal.Falha recusado) {
            assertTrue(recusado.getMessage(), recusado.getMessage().contains("JSON"));
        }
    }

    /** HTTPS vale em qualquer lugar; HTTP so na maquina, que e onde a bancada serve o arquivo. */
    @Test
    public void enderecoPermitidoSegueOMesmoPortaoDoComputador() {
        assertTrue(ManifestoDoCanal.enderecoPermitido("https://api.caracore.com.br/releases/gaspar/latest.json"));
        assertTrue(ManifestoDoCanal.enderecoPermitido("http://127.0.0.1:8000/latest.json"));
        assertTrue(ManifestoDoCanal.enderecoPermitido("http://localhost:8000/latest.json"));
        assertFalse(ManifestoDoCanal.enderecoPermitido("http://api.caracore.com.br/latest.json"));
        assertFalse(ManifestoDoCanal.enderecoPermitido("ftp://api.caracore.com.br/latest.json"));
        assertFalse(ManifestoDoCanal.enderecoPermitido(null));
    }

    private static void recusao(String corpo, String motivoEsperado) {
        try {
            ManifestoDoCanal.analisar(corpo, CanalDeTeste.BASE64, PAR.chavePublica);
            fail("era para recusar: " + motivoEsperado);
        } catch (ManifestoDoCanal.Falha recusado) {
            assertTrue("recusou por outro motivo: " + recusado.getMessage(),
                    recusado.getMessage().contains(motivoEsperado));
        }
    }
}
