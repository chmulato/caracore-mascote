package br.com.caracore.pdv.sms;

import org.junit.Test;

import java.nio.charset.StandardCharsets;
import java.security.KeyPairGenerator;
import java.security.Signature;
import java.util.Arrays;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;

/**
 * A conta do Ed25519 do celular, conferida contra o que o RFC 8032 publica e contra o
 * Java da propria maquina. O app Android roda do API 24 para cima e a plataforma so
 * tem Ed25519 do 26 em diante, entao a conferencia e nossa e precisa valer sozinha.
 *
 * Os tres primeiros casos sao os vetores oficiais do RFC 8032, secao 7.1. Eles nao
 * dependem de nenhuma implementacao nossa: o par de chaves, a mensagem e a assinatura
 * estao escritos no documento.
 */
public class Ed25519PuroTest {

    private static byte[] hex(String texto) {
        byte[] saida = new byte[texto.length() / 2];
        for (int i = 0; i < saida.length; i++) {
            saida[i] = (byte) Integer.parseInt(texto.substring(i * 2, i * 2 + 2), 16);
        }
        return saida;
    }

    @Test
    public void vetorUmDoRfc8032MensagemVazia() {
        assertTrue(Ed25519Puro.assinaturaValida(new byte[0],
                hex("e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e06522490155"
                        + "5fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b"),
                hex("d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a")));
    }

    @Test
    public void vetorDoisDoRfc8032MensagemDeUmByte() {
        assertTrue(Ed25519Puro.assinaturaValida(hex("72"),
                hex("92a009a9f0d4cab8720e820b5f642540a2b27b5416503f8fb3762223ebdb69da"
                        + "085ac1e43e15996e458f3613d0f11d8c387b2eaeb4302aeeb00d291612bb0c00"),
                hex("3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c")));
    }

    @Test
    public void vetorTresDoRfc8032MensagemDeDoisBytes() {
        assertTrue(Ed25519Puro.assinaturaValida(hex("af82"),
                hex("6291d657deec24024827e69c3abe01a30ce548a284743a445e3680d7db5ac3ac"
                        + "18ff9b538d16f290ae67f760984dc6594a7c15e9716ed28dc027beceea1ec40a"),
                hex("fc51cd8e6218a1a38da47ed00230f0580816ed13ba3303ac5deb911548908025")));
    }

    @Test
    public void umBitTrocadoEmQualquerParteDaAssinaturaJaNaoVale() throws Exception {
        byte[] mensagem = "gaspar 2.0".getBytes(StandardCharsets.UTF_8);
        byte[][] material = chaveEAssinatura(mensagem);
        byte[] assinatura = material[1];
        for (int i = 0; i < 64; i++) {
            byte[] adulterada = assinatura.clone();
            adulterada[i] ^= 0x01;
            assertFalse("bit " + i + " da assinatura nao deveria mudar o veredito",
                    Ed25519Puro.assinaturaValida(mensagem, adulterada, material[0]));
        }
    }

    @Test
    public void mensagemOuChaveTrocadasJaNaoValem() throws Exception {
        byte[] mensagem = "gaspar 2.0".getBytes(StandardCharsets.UTF_8);
        byte[][] material = chaveEAssinatura(mensagem);
        assertFalse(Ed25519Puro.assinaturaValida("gaspar 2.1".getBytes(StandardCharsets.UTF_8),
                material[1], material[0]));
        byte[][] outro = chaveEAssinatura(mensagem);
        assertFalse(Ed25519Puro.assinaturaValida(mensagem, material[1], outro[0]));
    }

    /**
     * O par a par com o Java da maquina, em mensagens de tamanhos que mudam o padding
     * do SHA-512. Se a conta divergir do provedor criptografico, o teste denuncia.
     */
    @Test
    public void confereComOEd25519DoJavaDaMaquinaEmMuitasMensagens() throws Exception {
        KeyPairGenerator gerador = KeyPairGenerator.getInstance("Ed25519");
        int[] tamanhos = {0, 1, 2, 3, 63, 64, 65, 127, 128, 129, 1000};
        for (int tamanho : tamanhos) {
            java.security.KeyPair kp = gerador.generateKeyPair();
            byte[] mensagem = new byte[tamanho];
            for (int i = 0; i < tamanho; i++) {
                mensagem[i] = (byte) (i * 31 + tamanho);
            }
            Signature assinante = Signature.getInstance("Ed25519");
            assinante.initSign(kp.getPrivate());
            assinante.update(mensagem);
            byte[] assinatura = assinante.sign();
            byte[] publica = Ed25519Puro.chavePublicaDoSpki(kp.getPublic().getEncoded());
            assertEquals("a chave publica do DER precisa ter 32 bytes", 32, publica.length);
            assertTrue("tamanho " + tamanho, Ed25519Puro.assinaturaValida(mensagem, assinatura, publica));
            assinante.initVerify(kp.getPublic());
            assinante.update(mensagem);
            assertTrue("o Java da maquina tambem tem de aceitar", assinante.verify(assinatura));
        }
    }

    @Test
    public void formatosTrocadosSaoRecusadosSemEstourar() {
        byte[] chave = hex("d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a");
        byte[] assinatura = hex("e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e06522490155"
                + "5fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b");
        assertTrue(Ed25519Puro.assinaturaValida(new byte[0], assinatura, chave));
        assertFalse(Ed25519Puro.assinaturaValida(null, assinatura, chave));
        assertFalse(Ed25519Puro.assinaturaValida(new byte[0], null, chave));
        assertFalse(Ed25519Puro.assinaturaValida(new byte[0], assinatura, null));
        assertFalse(Ed25519Puro.assinaturaValida(new byte[0],
                Arrays.copyOfRange(assinatura, 0, 63), chave));
        assertFalse(Ed25519Puro.assinaturaValida(new byte[0], assinatura,
                Arrays.copyOfRange(chave, 0, 31)));
    }

    /** Um ponto que nao esta na curva nunca passa, por mais bem formado que pareca. */
    @Test
    public void chaveForaDaCurvaErecusada() {
        byte[] mensagem = new byte[0];
        byte[] assinatura = new byte[64];
        byte[] chave = new byte[32];
        for (int i = 0; i < 32; i++) {
            chave[i] = (byte) i;
        }
        assertFalse(Ed25519Puro.assinaturaValida(mensagem, assinatura, chave));
    }

    /** O DER SubjectPublicKeyInfo guarda os 32 bytes no fim; o resto e cabecalho. */
    @Test
    public void spkiSoTiraOsTrintaEDoisBytesDoFim() {
        byte[] spki = hex("302a300506032b6570032100"
                + "0b62a165ea7c4a05a2183aa13c954a22df0bb75dd128e0f5d2a04c7493a94731");
        assertEquals(ManifestoDoCanal.CHAVE_PUBLICA_HEX,
                paraHex(Ed25519Puro.chavePublicaDoSpki(spki)));
    }

    private static String paraHex(byte[] dados) {
        StringBuilder saida = new StringBuilder();
        for (byte b : dados) {
            int valor = b & 0xFF;
            if (valor < 16) {
                saida.append('0');
            }
            saida.append(Integer.toHexString(valor));
        }
        return saida.toString();
    }

    /** [0] chave publica crua, [1] assinatura da mensagem dita. */
    private static byte[][] chaveEAssinatura(byte[] mensagem) throws Exception {
        KeyPairGenerator gerador = KeyPairGenerator.getInstance("Ed25519");
        java.security.KeyPair par = gerador.generateKeyPair();
        Signature assinante = Signature.getInstance("Ed25519");
        assinante.initSign(par.getPrivate());
        assinante.update(mensagem);
        return new byte[][] {Ed25519Puro.chavePublicaDoSpki(par.getPublic().getEncoded()),
                assinante.sign()};
    }
}
