package br.com.caracore.pdv.sms;

import org.junit.Test;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertNull;
import static org.junit.Assert.assertTrue;

/**
 * O portao dos enderecos: de onde o celular aceita ouvir o canal e de onde aceita baixar
 * pacote. A regra antiga era "https em qualquer lugar", que valia para um manifesto
 * assinado pela chave da casa mandar o celular baixar de servidor alheio.
 *
 * As URLs de verdade medidas na loja publicada estao aqui como casos: o manifesto nos dois
 * enderecos da casa e o pacote na release do GitHub, que e onde a ferramenta do canal
 * escreve hoje.
 */
public class PortaoDeHostTest {

    // -------------------------------------------------------------- o canal

    @Test
    public void oManifestoSoVemDosEnderecosDaCasa() {
        assertTrue(PortaoDeHost.doCanal(ClienteDeCanal.URL_PRINCIPAL));
        assertTrue(PortaoDeHost.doCanal(ClienteDeCanal.URL_RESERVA));
        assertTrue("a bancada serve na propria maquina",
                PortaoDeHost.doCanal("http://127.0.0.1:8000/latest.json"));
        assertTrue(PortaoDeHost.doCanal("http://localhost:8000/latest.json"));
    }

    /** Outro host da casa, ou outro subdominio, nao e o canal: a lista e nominal. */
    @Test
    public void hostDaCasaQueNaoEOCanalNaoOuveOManifesto() {
        assertFalse(PortaoDeHost.doCanal("https://caracore.com.br/latest.json"));
        assertFalse(PortaoDeHost.doCanal("https://www.caracore.com.br/latest.json"));
        assertFalse(PortaoDeHost.doCanal("https://api.caracore.com.br.exemplo.net/latest.json"));
        assertFalse(PortaoDeHost.doCanal("https://exemplo.net/api.caracore.com.br/latest.json"));
    }

    // -------------------------------------------------------------- o pacote

    @Test
    public void oPacotePodeVirDaLojaDaCasaOuDosHostsDoGithub() {
        assertTrue(PortaoDeHost.doPacote("https://caracore.com.br/downloads/gaspar/pdv-sms-enviar-2.0-release.apk"));
        assertTrue(PortaoDeHost.doPacote("https://download.caracore.com.br/gaspar/apk.apk"));
        assertTrue("a release do repositorio da casa e onde a ferramenta publica hoje",
                PortaoDeHost.doPacote("https://github.com/chmulato/caracore-mascote/releases/download/"
                        + "android-v2.0/pdv-sms-enviar-2.0-release.apk"));
        assertTrue("para la que o github.com manda o arquivo",
                PortaoDeHost.doPacote("https://objects.githubusercontent.com/gaso/proxy/x/apk"));
    }

    /** github.com so vale para o repositorio da casa: release alheia nao e nossa loja. */
    @Test
    public void githubDeOutroDonoNaoEFiavel() {
        assertFalse(PortaoDeHost.doPacote("https://github.com/fulano/caracore-mascote/releases/download/x/a.apk"));
        assertFalse(PortaoDeHost.doPacote("https://github.com/evil/repo/releases/download/x/a.apk"));
        assertFalse(PortaoDeHost.doPacote("https://github.com/"));
    }

    @Test
    public void servidorAlheioOuHttpDeForaERrecusado() {
        assertFalse(PortaoDeHost.doPacote("https://descarga.exemplo.net/apk.apk"));
        assertFalse(PortaoDeHost.doPacote("https://caracore.com.br.exemplo.net/apk.apk"));
        assertFalse("http so na propria maquina", PortaoDeHost.doPacote("http://caracore.com.br/a.apk"));
        assertFalse("esquema que nao e http nao entra", PortaoDeHost.doPacote("ftp://caracore.com.br/a.apk"));
        assertFalse(PortaoDeHost.doPacote("file:///c:/windows/temp/a.apk"));
        assertFalse(PortaoDeHost.doPacote(null));
        assertFalse(PortaoDeHost.doCanal(""));
        assertFalse("sem host nao ha decisao", PortaoDeHost.doPacote("https://"));
    }

    /** Maiusculas e espaco nao enganam o portao. */
    @Test
    public void oPortaoNaoDependeDeMaiusculas() {
        assertTrue(PortaoDeHost.doCanal("https://API.Caracore.com.br/releases/gaspar/latest.json"));
        assertTrue(PortaoDeHost.doPacote("HTTPS://caracore.com.br:443/downloads/gaspar/a.apk"));
    }

    // -------------------------------------------------------------- desvio

    @Test
    public void oDestinoDoDesvioSaiAbsoluto() {
        String base = "https://api.caracore.com.br/releases/gaspar/latest.json";
        assertEquals("https://api.caracore.com.br/outro.json",
                PortaoDeHost.resolve(base, "/outro.json"));
        assertEquals("https://api.caracore.com.br/releases/gaspar/outra.json",
                PortaoDeHost.resolve(base, "outra.json"));
        assertEquals("https://gaspar.caracore.com.br/latest.json",
                PortaoDeHost.resolve(base, "https://gaspar.caracore.com.br/latest.json"));
        assertEquals("https://gaspar.caracore.com.br/latest.json",
                PortaoDeHost.resolve(base, "//gaspar.caracore.com.br/latest.json"));
        assertEquals("https://api.caracore.com.br/releases/gaspar/latest.json?x=1",
                PortaoDeHost.resolve(base, "?x=1"));
    }

    /** O que nao da para usar como endereco vem null, e nao se chuta destino. */
    @Test
    public void desvioSemDestinoUsavelENull() {
        String base = "https://api.caracore.com.br/releases/gaspar/latest.json";
        assertNull(PortaoDeHost.resolve(base, null));
        assertNull(PortaoDeHost.resolve(base, "   "));
        assertNull(PortaoDeHost.resolve(base, "ftp://api.caracore.com.br/latest.json"));
        assertNull("sem origem nao ha como absolver um caminho relativo",
                PortaoDeHost.resolve(null, "/outro.json"));
    }

    /** O numero de saltos e pequeno e unico: o mesmo para o canal e para a loja. */
    @Test
    public void haUmTetoDeSaltos() {
        assertTrue("um teto maior que cinco ja e jornada demais", PortaoDeHost.SALTOS_MAXIMOS <= 5);
        assertTrue(PortaoDeHost.SALTOS_MAXIMOS >= 1);
    }
}
