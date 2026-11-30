package br.com.caracore.pdv.sms;

import org.junit.Test;

import static org.junit.Assert.assertArrayEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertNull;
import static org.junit.Assert.assertTrue;

/**
 * A conta por tras do piso de versao. O computador compara versoes em
 * gaspar/updates.py::_anterior; aqui so se compara os inteiros, que e o caso do piso que
 * a casa publica (min_supported vem numerico: "1.7.0" no manifesto medido em 28/11/2026).
 *
 * Duas diferencas em relacao ao computador ficam provadas aqui, nao escondidas:
 * o computador trata segmento faltante como "qualquer digito deixa a outra frente", e o
 * celular trata como zero; e o que nao e inteiro o celular nao ordena, em vez de chutar.
 */
public class NumeroDaVersaoTest {

    @Test
    public void aCasaComparaNumerosNaoTexto() {
        assertTrue("2 vem antes de 10, texto diria o contrario",
                NumeroDaVersao.anterior("2", "10"));
        assertFalse(NumeroDaVersao.anterior("1.10", "1.9"));
        assertTrue(NumeroDaVersao.anterior("1.9", "1.10"));
    }

    @Test
    public void noPisoOUAcimaDeleNaoHAAlarme() {
        assertFalse("acima do piso esta quem pode", NumeroDaVersao.anterior("2.0", "1.7.0"));
        assertFalse("igual ao piso nao e abaixo", NumeroDaVersao.anterior("1.7.0", "1.7.0"));
        assertTrue("um digito abaixo ja e abaixo", NumeroDaVersao.anterior("1.6.9", "1.7.0"));
        assertTrue(NumeroDaVersao.anterior("1.6", "1.7.0"));
    }

    @Test
    public void oVDeFrenteENEspacoNaoMudamAConta() {
        assertTrue(NumeroDaVersao.anterior("v1.6", "1.7.0"));
        assertTrue(NumeroDaVersao.anterior(" V1.6 ", "1.7.0"));
        assertArrayEquals(new int[]{1, 7, 0}, NumeroDaVersao.ler("v1.7.0"));
    }

    /** O segmento que falta vale zero: 1.7 e a mesma versao de 1.7.0. */
    @Test
    public void segmentoFaltanteValZero() {
        assertFalse("aqui o celular difere do computador, que diria anterior",
                NumeroDaVersao.anterior("1.7", "1.7.0"));
        assertFalse(NumeroDaVersao.anterior("1.7.0", "1.7"));
        assertArrayEquals(new int[]{1, 7}, NumeroDaVersao.ler("1.7"));
    }

    /** Sem numero nao ha ordem: nem piso inventado, nem falso alarme. */
    @Test
    public void oQueNaoENumeroNaoOrdena() {
        assertFalse(NumeroDaVersao.anterior("1.6", "beta"));
        assertFalse(NumeroDaVersao.anterior("1.6", "1.7.0-rc1"));
        assertFalse(NumeroDaVersao.anterior("", "1.7.0"));
        assertFalse(NumeroDaVersao.anterior(null, "1.7.0"));
        assertFalse(NumeroDaVersao.anterior("1.6", ""));
        assertFalse(NumeroDaVersao.anterior("1.6", null));
        assertNull(NumeroDaVersao.ler("1.7.x"));
        assertNull(NumeroDaVersao.ler(""));
        assertNull("numero grande demais para caber com seguranca", NumeroDaVersao.ler("999999999999"));
    }
}
