package br.com.caracore.pdv.sms;

import org.junit.Test;

import java.util.List;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;

public class ConfirmationStoreTest {

    private final PreferenciasDeTeste guarda = new PreferenciasDeTeste();

    private static ConfirmationRequest pedido(String id, String origem) {
        return new ConfirmationRequest(id, "desconto", "VENDA-1", 100L, "",
                1_800_000_000_000L, 1_700_000_000_000L, origem);
    }

    @Test
    public void pedidoDuplicadoNaoEntraNovamenteNemDepoisDaDecisao() {
        ConfirmationRequest pedido = pedido("p1", "PDV");
        assertTrue(ConfirmationStore.enfileirar(guarda.contexto, pedido));
        assertFalse(ConfirmationStore.enfileirar(guarda.contexto, pedido));
        ConfirmationStore.decidir(guarda.contexto, "p1", "aprovado", "biometria");
        assertFalse(ConfirmationStore.enfileirar(guarda.contexto, pedido));
        assertTrue(ConfirmationStore.pendentesIds(guarda.contexto).isEmpty());
        assertEquals(1, ConfirmationStore.filaDeEnvio(guarda.contexto).size());
    }

    @Test
    public void filaDePendentesGuardaOsVinteMaisRecentes() {
        for (int i = 0; i < 21; i++) {
            assertTrue(ConfirmationStore.enfileirar(guarda.contexto, pedido("p" + i, "PDV")));
        }
        List<String> ids = ConfirmationStore.pendentesIds(guarda.contexto);
        assertEquals(20, ids.size());
        assertEquals("p20", ids.get(0));
        assertFalse(ids.contains("p0"));
        assertTrue(ids.contains("p1"));
    }

    @Test
    public void decisaoAguardaEnvioEEnviadaNaoEReenfileirada() {
        ConfirmationStore.enfileirar(guarda.contexto, pedido("p1", "PDV"));
        ConfirmationStore.decidir(guarda.contexto, "p1", "negado", "manual");
        List<ConfirmationStore.Envio> fila = ConfirmationStore.filaDeEnvio(guarda.contexto);
        assertEquals(1, fila.size());
        assertEquals("p1", fila.get(0).pedido.id);
        assertEquals("negado", fila.get(0).status);
        assertEquals("manual", fila.get(0).metodo);
        ConfirmationStore.marcarEnviado(guarda.contexto, "p1");
        assertTrue(ConfirmationStore.marcadoEnviado(guarda.contexto, "p1"));
        assertTrue(ConfirmationStore.filaDeEnvio(guarda.contexto).isEmpty());
        assertTrue(ConfirmationStore.conhecido(guarda.contexto, "p1"));
    }

    @Test
    public void pedidoDeTesteFicaNoHistoricoMasNaoVaiParaOComputador() {
        ConfirmationStore.enfileirar(guarda.contexto, pedido("teste-1", "teste"));
        ConfirmationStore.decidir(guarda.contexto, "teste-1", "aprovado", "biometria");
        assertTrue(ConfirmationStore.conhecido(guarda.contexto, "teste-1"));
        assertTrue(ConfirmationStore.filaDeEnvio(guarda.contexto).isEmpty());
    }

    @Test
    public void historicoConservaAsCemDecisoesMaisRecentes() {
        for (int i = 0; i < 101; i++) {
            String id = "p" + i;
            ConfirmationStore.enfileirar(guarda.contexto, pedido(id, "PDV"));
            ConfirmationStore.decidir(guarda.contexto, id, "expirado", "");
        }
        assertEquals(100, ConfirmationStore.filaDeEnvio(guarda.contexto).size());
        assertFalse(ConfirmationStore.conhecido(guarda.contexto, "p0"));
        assertTrue(ConfirmationStore.conhecido(guarda.contexto, "p1"));
        assertTrue(ConfirmationStore.conhecido(guarda.contexto, "p100"));
    }
}
