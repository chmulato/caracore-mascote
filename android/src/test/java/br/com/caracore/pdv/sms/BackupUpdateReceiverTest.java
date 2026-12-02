package br.com.caracore.pdv.sms;

import android.content.Intent;

import org.junit.Test;
import org.mockito.MockedStatic;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertNull;
import static org.mockito.Mockito.CALLS_REAL_METHODS;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.mockStatic;
import static org.mockito.Mockito.when;

public class BackupUpdateReceiverTest {
    private final PreferenciasDeTeste guarda = new PreferenciasDeTeste();
    private final SmsPreferences prefs = new SmsPreferences(guarda.contexto);
    private final BackupUpdateReceiver receptor = mock(BackupUpdateReceiver.class, CALLS_REAL_METHODS);

    @Test
    public void ignoraAvisoSemAcaoOuTokenCorreto() {
        prefs.setBackupToken("token-ficticio");
        try (MockedStatic<PdvSmsLogger> logs = mockStatic(PdvSmsLogger.class)) {
            receptor.onReceive(guarda.contexto, null);
            Intent outro = aviso("outra-acao", "token-ficticio", "data", "ERRO");
            receptor.onReceive(guarda.contexto, outro);
            receptor.onReceive(guarda.contexto,
                    aviso(BackupUpdateReceiver.ACTION_BACKUP_UPDATE, "incorreto", "data", "ERRO"));
            receptor.onReceive(guarda.contexto,
                    aviso(BackupUpdateReceiver.ACTION_BACKUP_UPDATE, null, "data", "ERRO"));
        }
        assertNull(prefs.getLastBackupTimestamp());
        assertNull(prefs.getLastBackupStatus());
    }

    @Test
    public void tokenValidoAtualizaBackupEStatusPadrao() {
        prefs.setBackupToken("token-ficticio");
        try (MockedStatic<PdvSmsLogger> logs = mockStatic(PdvSmsLogger.class)) {
            receptor.onReceive(guarda.contexto,
                    aviso(BackupUpdateReceiver.ACTION_BACKUP_UPDATE, " token-ficticio ",
                            " 2026_01_01_10_00_00 ", null));
        }
        assertEquals("2026_01_01_10_00_00", prefs.getLastBackupTimestamp());
        assertEquals("OK", prefs.getLastBackupStatus());
    }

    @Test
    public void tokenValidoPreservaStatusDeErro() {
        prefs.setBackupToken("token-ficticio");
        try (MockedStatic<PdvSmsLogger> logs = mockStatic(PdvSmsLogger.class)) {
            receptor.onReceive(guarda.contexto,
                    aviso(BackupUpdateReceiver.ACTION_BACKUP_UPDATE, "token-ficticio", "data", "ERRO"));
        }
        assertEquals("data", prefs.getLastBackupTimestamp());
        assertEquals("ERRO", prefs.getLastBackupStatus());
    }

    private static Intent aviso(String acao, String token, String timestamp, String status) {
        Intent intent = mock(Intent.class);
        when(intent.getAction()).thenReturn(acao);
        when(intent.getStringExtra(BackupUpdateReceiver.EXTRA_TOKEN)).thenReturn(token);
        when(intent.getStringExtra(BackupUpdateReceiver.EXTRA_TIMESTAMP)).thenReturn(timestamp);
        when(intent.getStringExtra(BackupUpdateReceiver.EXTRA_STATUS)).thenReturn(status);
        return intent;
    }
}
