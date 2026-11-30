package br.com.caracore.pdv.sms;

import org.junit.Test;

import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;

import javax.crypto.Cipher;
import javax.crypto.spec.GCMParameterSpec;
import javax.crypto.spec.SecretKeySpec;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertNull;
import static org.junit.Assert.assertTrue;

/**
 * A banca do carimbo de formato. Uma cifra AES-GCM do JVM faz o papel da chave do
 * Android Keystore: o que se confere aqui e a fala sobre o blob (abre, chave trocada,
 * conteudo danificado, formato mais novo), e nao o Keystore de verdade, que so existe
 * no celular. A cifra e a mesma forma da producao: IV de 12 bytes na frente, GCM de
 * 128 bits no fim, tudo em base64.
 */
public class CarimboDeFormatoTest {

    private static final class CifraDaBanca implements CarimboDeFormato.Cifra {
        private final SecretKeySpec chave;
        private int tentativas;

        CifraDaBanca(String segredo) {
            byte[] bruto = segredo.getBytes(StandardCharsets.UTF_8);
            byte[] dezesseis = new byte[16];
            System.arraycopy(bruto, 0, dezesseis, 0, Math.min(bruto.length, 16));
            this.chave = new SecretKeySpec(dezesseis, "AES");
        }

        @Override
        public String cifrar(String texto) throws Exception {
            byte[] iv = new byte[12];
            iv[11] = 7;
            Cipher cifra = Cipher.getInstance("AES/GCM/NoPadding");
            cifra.init(Cipher.ENCRYPT_MODE, chave, new GCMParameterSpec(128, iv));
            byte[] dados = cifra.doFinal(texto.getBytes(StandardCharsets.UTF_8));
            byte[] saida = new byte[iv.length + dados.length];
            System.arraycopy(iv, 0, saida, 0, iv.length);
            System.arraycopy(dados, 0, saida, iv.length, dados.length);
            return java.util.Base64.getEncoder().encodeToString(saida);
        }

        @Override
        public String decifrar(String blob) throws Exception {
            tentativas++;
            byte[] bruto = java.util.Base64.getDecoder().decode(blob);
            ByteBuffer buf = ByteBuffer.wrap(bruto);
            byte[] iv = new byte[12];
            buf.get(iv);
            byte[] dados = new byte[buf.remaining()];
            buf.get(dados);
            Cipher cifra = Cipher.getInstance("AES/GCM/NoPadding");
            cifra.init(Cipher.DECRYPT_MODE, chave, new GCMParameterSpec(128, iv));
            return new String(cifra.doFinal(dados), StandardCharsets.UTF_8);
        }
    }

    private static final CifraDaBanca CASA = new CifraDaBanca("chave-do-aparelho");
    private static final CifraDaBanca OUTRA = new CifraDaBanca("outra-chave-agora");

    // ------------------------------------------------------------------ o carimbo

    @Test
    public void semCarimboEFormatoDeVersaoAnterior() {
        assertEquals(0, CarimboDeFormato.formato(null));
        assertEquals(0, CarimboDeFormato.formato(""));
        assertEquals(0, CarimboDeFormato.formato("   "));
        assertTrue("a versao anterior tem que continuar legivel", CarimboDeFormato.legivel(null));
    }

    @Test
    public void carimboDaCasaEOLadoNuncaDentroDoBlob() {
        assertEquals(1, CarimboDeFormato.formato(CarimboDeFormato.NOSSO));
        assertTrue(CarimboDeFormato.legivel(CarimboDeFormato.NOSSO));
        assertEquals("seg_senha_app.carimbo", CarimboDeFormato.chaveCarimbo("seg_senha_app"));
        assertEquals("seg_senha_app.sonda", CarimboDeFormato.chaveSonda("seg_senha_app"));
        assertEquals("e2e_private.carimbo", CarimboDeFormato.chaveCarimbo("e2e_private"));
    }

    @Test
    public void formatoMaisNovoNuncaEAbertoPorEstaVersao() throws Exception {
        CifraDaBanca conta = new CifraDaBanca("chave-do-aparelho");
        String blob = conta.cifrar("senha-da-loja");
        CarimboDeFormato.Abertura tentativa = CarimboDeFormato.tentar(blob, "gk2", null, conta);
        assertEquals(CarimboDeFormato.Estado.FORMATO_MAIS_NOVO, tentativa.estado);
        assertFalse(tentativa.abriu());
        assertTrue("a cifra nao pode ser chamada num formato que a versao nao conhece",
                conta.tentativas == 0);
    }

    // ------------------------------------------------------------------ a sonda

    @Test
    public void sondaDizSeAChaveAindaEaMesma() throws Exception {
        String selada = CarimboDeFormato.selar(CASA);
        assertTrue("com a mesma chave a sonda tem que abrir", CarimboDeFormato.confere(CASA, selada));
        assertFalse("com outra chave ela nao pode abrir", CarimboDeFormato.confere(OUTRA, selada));
        assertFalse("sem sonda nao ha o que conferir", CarimboDeFormato.confere(CASA, null));
    }

    @Test
    public void selarNaoEstouraQuandoACifraRecusa() {
        CarimboDeFormato.Cifra recusa = new CarimboDeFormato.Cifra() {
            @Override
            public String cifrar(String texto) {
                throw new IllegalStateException("sem keystore");
            }

            @Override
            public String decifrar(String blob) {
                throw new IllegalStateException("sem keystore");
            }
        };
        assertNull(CarimboDeFormato.selar(recusa));
    }

    // ------------------------------------------------------------------ as leituras

    @Test
    public void blobDeHojeAbreESeuTextoVolta() throws Exception {
        String blob = CASA.cifrar("senha-da-loja");
        CarimboDeFormato.Abertura tentativa = CarimboDeFormato.tentar(
                blob, CarimboDeFormato.NOSSO, CarimboDeFormato.selar(CASA), CASA);
        assertTrue(tentativa.abriu());
        assertEquals(CarimboDeFormato.Estado.ABRE, tentativa.estado);
        assertEquals("senha-da-loja", tentativa.texto);
    }

    @Test
    public void blobGravadoPelaVersaoAnteriorContinuaAbrindo() throws Exception {
        // o caso do rollback: o blob nao tem carimbo nem sonda porque quem gravou nao os conhecia
        String legado = CASA.cifrar("senha-de-antes");
        CarimboDeFormato.Abertura tentativa = CarimboDeFormato.tentar(legado, null, null, CASA);
        assertTrue("voltar atras nao pode custar a senha digitada", tentativa.abriu());
        assertEquals("senha-de-antes", tentativa.texto);
    }

    @Test
    public void chaveTrocadaDoAparelhoDizChaveTrocada() throws Exception {
        String blob = CASA.cifrar("senha-da-loja");
        String sonda = CarimboDeFormato.selar(CASA);
        CarimboDeFormato.Abertura tentativa =
                CarimboDeFormato.tentar(blob, CarimboDeFormato.NOSSO, sonda, OUTRA);
        assertFalse(tentativa.abriu());
        assertEquals(CarimboDeFormato.Estado.CHAVE_TROCADA, tentativa.estado);
        assertNull(tentativa.texto);
    }

    @Test
    public void blobDanificadoComChaveBoaDizDano() throws Exception {
        String blob = CASA.cifrar("senha-da-loja");
        byte[] bruto = java.util.Base64.getDecoder().decode(blob);
        bruto[bruto.length - 1] ^= 0x01;
        String torto = java.util.Base64.getEncoder().encodeToString(bruto);
        assertFalse("o blob trocado nao pode ser o mesmo", blob.equals(torto));
        CarimboDeFormato.Abertura tentativa = CarimboDeFormato.tentar(
                torto, CarimboDeFormato.NOSSO, CarimboDeFormato.selar(CASA), CASA);
        assertEquals("a chave confere, entao o estrago e no conteudo",
                CarimboDeFormato.Estado.DANO, tentativa.estado);
    }

    @Test
    public void semSondaONomeEChaveTrocadaPoisORemedioEoMesmo() throws Exception {
        String blob = CASA.cifrar("senha-da-loja");
        CarimboDeFormato.Abertura tentativa =
                CarimboDeFormato.tentar(blob, CarimboDeFormato.NOSSO, null, OUTRA);
        assertEquals(CarimboDeFormato.Estado.CHAVE_TROCADA, tentativa.estado);
    }

    @Test
    public void nadaGuardadoDizNenhum() {
        assertEquals(CarimboDeFormato.Estado.NENHUM,
                CarimboDeFormato.tentar(null, null, null, CASA).estado);
        assertEquals(CarimboDeFormato.Estado.NENHUM,
                CarimboDeFormato.tentar("   ", CarimboDeFormato.NOSSO, null, CASA).estado);
    }

    // ------------------------------------------------------------------ o que a tela faz com o nome

    @Test
    public void reconfigurarEOPedidoDosDoisMotivosDeBlobQueNaoAbre() {
        assertTrue(CarimboDeFormato.pedeReconfiguracao(CarimboDeFormato.Estado.CHAVE_TROCADA));
        assertTrue(CarimboDeFormato.pedeReconfiguracao(CarimboDeFormato.Estado.DANO));
        assertFalse(CarimboDeFormato.pedeReconfiguracao(CarimboDeFormato.Estado.ABRE));
        assertFalse(CarimboDeFormato.pedeReconfiguracao(CarimboDeFormato.Estado.NENHUM));
        assertFalse("formato mais novo pede aplicativo atualizado, nao senha digitada de novo",
                CarimboDeFormato.pedeReconfiguracao(CarimboDeFormato.Estado.FORMATO_MAIS_NOVO));
    }

    @Test
    public void motivoNomeiaOFormatoMesmoAntesDeOlharASonda() {
        assertEquals(CarimboDeFormato.Estado.FORMATO_MAIS_NOVO,
                CarimboDeFormato.motivo("gk2", "qualquer-sonda", true));
        assertEquals(CarimboDeFormato.Estado.DANO,
                CarimboDeFormato.motivo(CarimboDeFormato.NOSSO, "sonda", true));
        assertEquals(CarimboDeFormato.Estado.CHAVE_TROCADA,
                CarimboDeFormato.motivo(CarimboDeFormato.NOSSO, "sonda", false));
        assertEquals(CarimboDeFormato.Estado.CHAVE_TROCADA,
                CarimboDeFormato.motivo(null, null, false));
    }
}
