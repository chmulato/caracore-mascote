package br.com.caracore.pdv.sms;

import org.junit.Test;
import org.mockito.MockedStatic;

import android.text.TextUtils;

import java.util.ArrayList;
import java.util.Calendar;
import java.util.Locale;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertNull;
import static org.junit.Assert.assertTrue;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.Mockito.mockStatic;

public class SmsPreferencesTest {

    private final PreferenciasDeTeste guarda = new PreferenciasDeTeste();
    private final SmsPreferences prefs = new SmsPreferences(guarda.contexto);

    @Test
    public void ativacaoEConfirmacaoComecamLigadasEPodemSerPausadas() {
        assertTrue(prefs.isAtivo());
        assertTrue(prefs.isConfirmacaoAtiva());
        prefs.setAtivo(false);
        prefs.setConfirmacaoAtiva(false);
        SmsPreferences depois = new SmsPreferences(guarda.contexto);
        assertFalse(depois.isAtivo());
        assertFalse(depois.isConfirmacaoAtiva());
    }

    @Test
    public void cotaDiariaAceitaTrezentosPedidosERecusaOProximo() {
        for (int i = 0; i < 300; i++) {
            assertTrue("pedido " + (i + 1), prefs.consumeSmsQuota());
        }
        assertFalse(prefs.consumeSmsQuota());
        assertFalse(new SmsPreferences(guarda.contexto).consumeSmsQuota());
    }

    @Test
    public void cotaDeOutroDiaNaoBloqueiaOPrimeiroPedidoDeHoje() {
        Calendar ontem = Calendar.getInstance();
        ontem.add(Calendar.DAY_OF_YEAR, -1);
        guarda.valores.put("quota_day", ontem.get(Calendar.YEAR) * 1000 + ontem.get(Calendar.DAY_OF_YEAR));
        guarda.valores.put("quota_count", 300);
        assertTrue(prefs.consumeSmsQuota());
        for (int i = 1; i < 300; i++) {
            assertTrue(prefs.consumeSmsQuota());
        }
        assertFalse(prefs.consumeSmsQuota());
    }

    @Test
    public void licencaDoMesAtualOuFuturoEValidaMasVencidaNao() {
        Calendar mes = Calendar.getInstance();
        prefs.setChaveLicenca(chave(mes));
        assertTrue(prefs.isLicencaValida());
        mes.add(Calendar.MONTH, 1);
        prefs.setChaveLicenca(chave(mes));
        assertTrue(prefs.isLicencaValida());
        mes.add(Calendar.MONTH, -2);
        prefs.setChaveLicenca(chave(mes));
        assertFalse(prefs.isLicencaValida());
    }

    @Test
    public void licencaAusenteOuComMesInvalidoNaoAtiva() {
        assertFalse(prefs.isLicencaValida());
        prefs.setChaveLicenca("CC-999900-deadbeef");
        assertFalse(prefs.isLicencaValida());
        prefs.setChaveLicenca("CC-999913-deadbeef");
        assertFalse(prefs.isLicencaValida());
        prefs.setChaveLicenca("licenca invalida");
        assertFalse(prefs.isLicencaValida());
    }

    @Test
    public void alterarPareamentoLimpaSequenciaEIdsMasRepetirNaoLimpa() {
        try (MockedStatic<TextUtils> texto = simularJoin()) {
            prefs.setGatewaySharedSecret(" chave ");
            prefs.setLastSequence(10);
            prefs.rememberJobId(" pedido-1 ");
            assertTrue(prefs.isKnownJobId("pedido-1"));

            prefs.setGatewaySharedSecret("chave");
            assertEquals(10L, prefs.getLastSequence());
            assertTrue(prefs.isKnownJobId("pedido-1"));

            prefs.setGatewaySharedSecret("outra");
            assertEquals(0L, prefs.getLastSequence());
            assertFalse(prefs.isKnownJobId("pedido-1"));
        }
    }

    @Test
    public void pareamentoPorOrigemSobrescreveLegadoESuaTrocaLimpaRepeticoes() {
        prefs.setGatewaySharedSecret("legado");
        prefs.setGatewaySecretFor(" pdv ", " loja ");
        assertEquals("loja", prefs.getGatewaySecretFor("PDV"));
        assertEquals("legado", prefs.getGatewaySecretFor("HUB"));
        assertNull(prefs.getGatewaySecretOf("desconhecida"));
        prefs.setLastSequence(5);
        prefs.setGatewaySecretFor("PDV", " loja ");
        assertEquals(5L, prefs.getLastSequence());
        prefs.setGatewaySecretFor("PDV", " ");
        assertEquals(0L, prefs.getLastSequence());
        assertEquals("legado", prefs.getGatewaySecretFor("PDV"));
        prefs.setGatewaySecretFor("invalida", "ignorada");
        assertNull(prefs.getGatewaySecretOf(null));
    }

    @Test
    public void sequenciaNaoAceitaValoresNaoPositivos() {
        prefs.setLastSequence(7);
        prefs.setLastSequence(0);
        prefs.setLastSequence(-1);
        assertEquals(7L, prefs.getLastSequence());
    }

    @Test
    public void historicoDeIdsLimitaCemEAtualizaARecenciaDoDuplicado() {
        try (MockedStatic<TextUtils> texto = simularJoin()) {
            for (int i = 0; i < 100; i++) {
                prefs.rememberJobId("id-" + i);
            }
            prefs.rememberJobId("id-0");
            prefs.rememberJobId("id-100");
            assertTrue(prefs.isKnownJobId("id-0"));
            assertFalse(prefs.isKnownJobId("id-1"));
            assertTrue(prefs.isKnownJobId("id-100"));
            prefs.rememberJobId(null);
            assertFalse(prefs.isKnownJobId(" "));
        }
    }

    @Test
    public void backupEEnderecoSaoNormalizadosAoSalvar() {
        prefs.setLastBackupTimestamp(" 2026_01_01_10_00_00 ");
        prefs.setLastBackupStatus(" ERRO ");
        prefs.setPdvBaseUrl(" http://localhost:8080/ ");
        assertEquals("2026_01_01_10_00_00", prefs.getLastBackupTimestamp());
        assertEquals("ERRO", prefs.getLastBackupStatus());
        assertEquals("http://localhost:8080/", prefs.getPdvBaseUrl());
        prefs.setLastBackupTimestamp(null);
        prefs.setLastBackupStatus(null);
        prefs.setPdvBaseUrl(null);
        assertNull(prefs.getLastBackupTimestamp());
        assertNull(prefs.getLastBackupStatus());
        assertNull(prefs.getPdvBaseUrl());
    }

    @Test
    public void esquecerParRemoveChavesECarimbosSemApagarAviso() {
        prefs.setE2eKeys("privada", "publica", "formato", "sonda");
        prefs.setE2eAviso("aviso");
        assertEquals("privada", prefs.getE2ePrivateKey());
        assertEquals("publica", prefs.getE2ePublicKey());
        assertEquals("formato", prefs.getE2eCarimbo());
        assertEquals("sonda", prefs.getE2eSonda());
        prefs.esquecerE2e();
        assertNull(prefs.getE2ePrivateKey());
        assertNull(prefs.getE2ePublicKey());
        assertNull(prefs.getE2eCarimbo());
        assertNull(prefs.getE2eSonda());
        assertEquals("aviso", prefs.getE2eAviso());
        prefs.setE2eAviso(null);
        assertNull(prefs.getE2eAviso());
    }

    private static MockedStatic<TextUtils> simularJoin() {
        MockedStatic<TextUtils> texto = mockStatic(TextUtils.class);
        texto.when(() -> TextUtils.join(anyString(), any(Iterable.class)))
                .thenAnswer(chamada -> {
                    ArrayList<String> itens = new ArrayList<>();
                    for (Object item : (Iterable<?>) chamada.getArgument(1)) {
                        itens.add(item.toString());
                    }
                    return String.join(chamada.getArgument(0), itens);
                });
        return texto;
    }

    private static String chave(Calendar mes) {
        return String.format(Locale.ROOT, "CC-%04d%02d-deadbeef",
                mes.get(Calendar.YEAR), mes.get(Calendar.MONTH) + 1);
    }
}
