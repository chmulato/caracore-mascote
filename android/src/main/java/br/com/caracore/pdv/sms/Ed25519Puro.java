package br.com.caracore.pdv.sms;

import java.math.BigInteger;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.Arrays;

/**
 * Conferencia de assinatura Ed25519 feita em Java puro, sem provedor criptografico
 * do Android.
 *
 * O celular desta loja ainda pode rodar Android 7 (API 24, o {@code minSdk} do app),
 * e o {@code Signature.getInstance("Ed25519")} da plataforma so existe do API 26 para
 * cima. Como o manifesto do canal e assinado com Ed25519, a conta acontece aqui.
 *
 * Este arquivo so verifica: nada aqui assina e nenhuma chave privada passa por ele.
 * A conta e a do RFC 8032, secao 7.1, em coordenadas estendidas (X:Y:Z:T), que somam
 * e dobram sem divisao modular e por isso valem para qualquer ponto da curva. As
 * constantes saem das proprias formulas, nao de numeros copiados.
 */
public final class Ed25519Puro {

    private static final BigInteger PRIMO =
            BigInteger.ONE.shiftLeft(255).subtract(BigInteger.valueOf(19));
    private static final BigInteger ORDEM = BigInteger.ONE.shiftLeft(252)
            .add(new BigInteger("27742317777372353535851937790883648493"));
    private static final BigInteger UM = BigInteger.ONE;
    private static final BigInteger DOIS = BigInteger.valueOf(2);
    private static final BigInteger D;
    private static final BigInteger RAIZ_DE_MENOS_UM;
    /** O ponto base, resolvido do y = 4/5 e do x par, como define o RFC 8032. */
    private static final Ponto BASE;

    static {
        D = BigInteger.valueOf(-121665)
                .multiply(BigInteger.valueOf(121666).modInverse(PRIMO))
                .mod(PRIMO);
        RAIZ_DE_MENOS_UM = DOIS.modPow(PRIMO.subtract(UM).shiftRight(2), PRIMO);
        BigInteger y = BigInteger.valueOf(4)
                .multiply(BigInteger.valueOf(5).modInverse(PRIMO))
                .mod(PRIMO);
        BASE = pontoDaCurva(y, false);
    }

    private Ed25519Puro() {
    }

    /**
     * true somente quando a assinatura vale para aquela mensagem e aquela chave
     * publica de 32 bytes. Formato errado, ponto fora da curva, codificacao nao
     * canonica ou conta que nao fecha dao todas false: quem chama decide o aviso.
     */
    public static boolean assinaturaValida(byte[] mensagem, byte[] assinatura, byte[] chavePublica) {
        if (mensagem == null || assinatura == null || chavePublica == null
                || assinatura.length != 64 || chavePublica.length != 32) {
            return false;
        }
        try {
            byte[] rCru = Arrays.copyOfRange(assinatura, 0, 32);
            Ponto r = pontoDaCodificacao(rCru);
            BigInteger s = pequenoInteiro(Arrays.copyOfRange(assinatura, 32, 64));
            if (s.compareTo(ORDEM) >= 0) {
                return false;
            }
            Ponto a = pontoDaCodificacao(chavePublica);
            MessageDigest digest = MessageDigest.getInstance("SHA-512");
            digest.update(rCru);
            digest.update(chavePublica);
            digest.update(mensagem);
            BigInteger h = pequenoInteiro(digest.digest()).mod(ORDEM);
            // [s]B == R + [h]A, conferido em coordenadas, sem reescrever ponto nenhum.
            Ponto lado = somar(multiplicar(BASE, s), inverter(multiplicar(a, h)));
            return igual(lado, r);
        } catch (RuntimeException naoConfere) {
            return false;
        } catch (NoSuchAlgorithmException semSha512) {
            return false;
        }
    }

    /** Os 32 bytes crus da chave publica, que vem no fim do DER SubjectPublicKeyInfo. */
    public static byte[] chavePublicaDoSpki(byte[] spki) {
        if (spki == null || spki.length < 32) {
            throw new IllegalArgumentException("spki curto demais");
        }
        return Arrays.copyOfRange(spki, spki.length - 32, spki.length);
    }

    // ------------------------------------------------------------- curva

    /** Ponto em coordenadas estendidas: x = X/Z, y = Y/Z, x*y = T/Z. */
    static final class Ponto {
        final BigInteger x;
        final BigInteger y;
        final BigInteger z;
        final BigInteger t;

        Ponto(BigInteger x, BigInteger y, BigInteger z, BigInteger t) {
            this.x = x;
            this.y = y;
            this.z = z;
            this.t = t;
        }
    }

    private static final Ponto NEUTRO = new Ponto(BigInteger.ZERO, UM, UM, BigInteger.ZERO);

    /** Recupera (x, y) a partir do y e do sinal do x; lanca quando nao esta na curva. */
    private static Ponto pontoDaCurva(BigInteger y, boolean sinalDoX) {
        if (y.signum() < 0 || y.compareTo(PRIMO) >= 0) {
            throw new IllegalArgumentException("y fora do corpo");
        }
        BigInteger y2 = y.multiply(y).mod(PRIMO);
        BigInteger numerador = y2.subtract(UM).mod(PRIMO);
        BigInteger denominador = D.multiply(y2).add(UM).mod(PRIMO);
        BigInteger x2 = numerador.multiply(denominador.modInverse(PRIMO)).mod(PRIMO);
        if (x2.signum() == 0) {
            if (sinalDoX) {
                throw new IllegalArgumentException("x zero com sinal um");
            }
            return new Ponto(BigInteger.ZERO, y, UM, BigInteger.ZERO);
        }
        BigInteger x = x2.modPow(PRIMO.add(BigInteger.valueOf(3)).shiftRight(3), PRIMO);
        if (!x.multiply(x).mod(PRIMO).equals(x2)) {
            x = x.multiply(RAIZ_DE_MENOS_UM).mod(PRIMO);
            if (!x.multiply(x).mod(PRIMO).equals(x2)) {
                throw new IllegalArgumentException("ponto fora da curva");
            }
        }
        if (x.testBit(0) != sinalDoX) {
            x = PRIMO.subtract(x);
        }
        return new Ponto(x, y, UM, x.multiply(y).mod(PRIMO));
    }

    /** Decodifica os 32 bytes little-endian do RFC 8032 e re-confere a codificacao. */
    private static Ponto pontoDaCodificacao(byte[] trintaEDoisBytes) {
        if (trintaEDoisBytes.length != 32) {
            throw new IllegalArgumentException("ponto precisa de 32 bytes");
        }
        byte[] semSinal = trintaEDoisBytes.clone();
        boolean sinalDoX = (semSinal[31] & 0x80) != 0;
        semSinal[31] &= 0x7f;
        Ponto p = pontoDaCurva(pequenoInteiro(semSinal), sinalDoX);
        if (!Arrays.equals(codificacao(p), trintaEDoisBytes)) {
            throw new IllegalArgumentException("codificacao nao canonica");
        }
        return p;
    }

    /** A volta do ponto aos 32 bytes, inclusive o bit de sinal do x. */
    private static byte[] codificacao(Ponto p) {
        BigInteger inverso = p.z.modInverse(PRIMO);
        BigInteger x = p.x.multiply(inverso).mod(PRIMO);
        BigInteger y = p.y.multiply(inverso).mod(PRIMO);
        byte[] saida = bytesLittle(y, 32);
        if (x.testBit(0)) {
            saida[31] = (byte) (saida[31] | 0x80);
        }
        return saida;
    }

    /** add-2008-hwcd: soma completa, vale tambem quando os pontos se repetem. */
    private static Ponto somar(Ponto p1, Ponto p2) {
        BigInteger a = p1.y.subtract(p1.x).multiply(p2.y.subtract(p2.x)).mod(PRIMO);
        BigInteger b = p1.y.add(p1.x).multiply(p2.y.add(p2.x)).mod(PRIMO);
        BigInteger c = p1.t.multiply(p2.t).multiply(DOIS).multiply(D).mod(PRIMO);
        BigInteger d = p1.z.multiply(p2.z).multiply(DOIS).mod(PRIMO);
        BigInteger e = b.subtract(a);
        BigInteger f = d.subtract(c);
        BigInteger g = d.add(c);
        BigInteger h = b.add(a);
        return new Ponto(e.multiply(f).mod(PRIMO), g.multiply(h).mod(PRIMO),
                f.multiply(g).mod(PRIMO), e.multiply(h).mod(PRIMO));
    }

    /** dbl-2008-hwcd. */
    private static Ponto dobrar(Ponto p) {
        BigInteger a = p.x.multiply(p.x).mod(PRIMO);
        BigInteger b = p.y.multiply(p.y).mod(PRIMO);
        BigInteger c = DOIS.multiply(p.z).multiply(p.z).mod(PRIMO);
        BigInteger d = PRIMO.subtract(a);
        BigInteger e = p.x.add(p.y).multiply(p.x.add(p.y)).subtract(a).subtract(b).mod(PRIMO);
        BigInteger g = d.add(b);
        BigInteger f = g.subtract(c);
        BigInteger h = d.subtract(b);
        return new Ponto(e.multiply(f).mod(PRIMO), g.multiply(h).mod(PRIMO),
                f.multiply(g).mod(PRIMO), e.multiply(h).mod(PRIMO));
    }

    private static Ponto multiplicar(Ponto base, BigInteger escalar) {
        Ponto resultado = NEUTRO;
        Ponto corrente = base;
        BigInteger resto = escalar;
        while (resto.signum() > 0) {
            if (resto.testBit(0)) {
                resultado = somar(resultado, corrente);
            }
            corrente = dobrar(corrente);
            resto = resto.shiftRight(1);
        }
        return resultado;
    }

    private static Ponto inverter(Ponto p) {
        return new Ponto(PRIMO.subtract(p.x).mod(PRIMO), p.y, p.z,
                PRIMO.subtract(p.t).mod(PRIMO));
    }

    private static boolean igual(Ponto p1, Ponto p2) {
        return p1.x.multiply(p2.z).mod(PRIMO).equals(p2.x.multiply(p1.z).mod(PRIMO))
                && p1.y.multiply(p2.z).mod(PRIMO).equals(p2.y.multiply(p1.z).mod(PRIMO));
    }

    // ------------------------------------------------------------- miudezas

    /** Inteiro little-endian sem sinal, como o RFC 8032 le os escalares. */
    static BigInteger pequenoInteiro(byte[] dados) {
        return new BigInteger(1, invertidos(dados));
    }

    private static byte[] invertidos(byte[] dados) {
        byte[] saida = new byte[dados.length];
        for (int i = 0; i < dados.length; i++) {
            saida[i] = dados[dados.length - 1 - i];
        }
        return saida;
    }

    private static byte[] bytesLittle(BigInteger valor, int largura) {
        byte[] saida = new byte[largura];
        BigInteger resto = valor;
        BigInteger oitoBits = BigInteger.valueOf(0xff);
        for (int i = 0; i < largura; i++) {
            saida[i] = (byte) resto.and(oitoBits).intValue();
            resto = resto.shiftRight(8);
        }
        return saida;
    }
}
