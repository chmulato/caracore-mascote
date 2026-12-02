package br.com.caracore.pdv.sms;

import org.junit.Test;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertNotNull;
import static org.junit.Assert.assertNull;

public class SetupPayloadTest {

    @Test
    public void aceitaPareamentoComLicencaEFormaEnderecoDoPdv() {
        SetupPayload payload = SetupPayload.parse(
                " CARACORE-SETUP| 192.168.0.10 | 8766 | chave | token | licenca ");

        assertNotNull(payload);
        assertEquals("http://192.168.0.10:8766", payload.baseUrl());
        assertEquals("chave", payload.keyBase64);
        assertEquals("token", payload.setupToken);
        assertEquals("licenca", payload.licenseToken);
    }

    @Test
    public void aceitaPareamentoSemLicenca() {
        SetupPayload semCampo = SetupPayload.parse("CARACORE-SETUP|localhost|80|chave|token");
        SetupPayload campoVazio = SetupPayload.parse("CARACORE-SETUP|localhost|80|chave|token|  ");

        assertNotNull(semCampo);
        assertNull(semCampo.licenseToken);
        assertNotNull(campoVazio);
        assertNull(campoVazio.licenseToken);
    }

    @Test
    public void recusaFormatoIncompletoOuDadosObrigatoriosAusentes() {
        assertNull(SetupPayload.parse(null));
        assertNull(SetupPayload.parse("OUTRO|localhost|80|chave|token"));
        assertNull(SetupPayload.parse("CARACORE-SETUP|localhost|80|chave"));
        assertNull(SetupPayload.parse("CARACORE-SETUP| |80|chave|token"));
        assertNull(SetupPayload.parse("CARACORE-SETUP|localhost|porta|chave|token"));
        assertNull(SetupPayload.parse("CARACORE-SETUP|localhost|80| |token"));
        assertNull(SetupPayload.parse("CARACORE-SETUP|localhost|80|chave| "));
    }
}
