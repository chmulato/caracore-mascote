package br.com.caracore.pdv.sms;

import android.Manifest;
import android.app.Activity;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.os.Build;
import android.os.Bundle;
import android.provider.Settings;
import android.view.View;
import android.widget.Button;
import android.widget.EditText;
import android.widget.RadioGroup;
import android.widget.Switch;
import android.widget.TextView;
import android.widget.Toast;

import java.io.File;

/**
 * Painel administrativo CaraCore PDV - Envio SMS.
 * Ativa ou pausa o envio de SMS; exibe status da licença Premium e verifica conexão USB.
 * Componente do Enlace de Contingência (operação sem internet) do CaraCore-PDV.
 */
public class ConfigActivity extends Activity {

    private static final int REQ_SMS = 1001;
    private static final int REQ_NOTIFICACOES = 1002;

    private SmsPreferences prefs;
    private Switch switchAtivo;
    private TextView textStatus;
    private TextView textPareamento;
    private TextView textStatusCifra;
    private TextView textStatusLicenca;
    private TextView textStatusBackupCard;
    private TextView textDataHoraBackupCard;

    private MemoriaDoCanal memoriaCanal;
    private ClienteDeCanal canal;
    private Switch switchCanal;
    private TextView textCanalEstado;
    private View cardCanalNovidade;
    private TextView textCanalNovidade;
    private Button btnCanalDepois;
    /** O ultimo resultado conferido, para o botao "Baixar" nao ir atras de outra conta. */
    private ClienteDeCanal.Verificacao ultimoCanalVisto;
    private boolean consultaEmAndamento;
    private boolean descidaEmAndamento;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        try {
            super.onCreate(savedInstanceState);
            setContentView(R.layout.activity_config);

            prefs = new SmsPreferences(this);
            textStatus = findViewById(R.id.textStatus);
            textPareamento = findViewById(R.id.textPareamento);
            textStatusCifra = findViewById(R.id.textStatusCifra);
            switchAtivo = findViewById(R.id.switchAtivo);
            textStatusLicenca = findViewById(R.id.textStatusLicenca);
            textStatusBackupCard = findViewById(R.id.textStatusBackupCard);
            textDataHoraBackupCard = findViewById(R.id.textDataHoraBackupCard);

            solicitarPermissoesSms();
            if (checkSelfPermission(Manifest.permission.SEND_SMS) == PackageManager.PERMISSION_GRANTED) {
                solicitarPermissaoNotificacoes();
            }

            switchAtivo.setChecked(prefs.isAtivo());
            atualizarStatus();
            atualizarPareamento();
            atualizarStatusCifra();
            atualizarStatusLicenca();
            atualizarStatusBackup();

            switchAtivo.setOnCheckedChangeListener((buttonView, isChecked) -> {
                prefs.setAtivo(isChecked);
                atualizarStatus();
                PdvSmsLogger.i("Config.switchAtivo", "App ativo=" + isChecked);
                Toast.makeText(ConfigActivity.this,
                        isChecked ? R.string.config_app_ativo_toast_ativado : R.string.config_app_ativo_toast_desativado,
                        Toast.LENGTH_SHORT).show();
            });

            Button btnUsb = findViewById(R.id.btnVerificarUsb);
            if (btnUsb != null) {
                btnUsb.setOnClickListener(v -> verificarConexaoUsb());
            }
            EditText editGatewaySecret = findViewById(R.id.editGatewaySecret);
            RadioGroup radioGatewayOrigem = findViewById(R.id.radioGatewayOrigem);
            mostrarChaveDaOrigem();
            if (radioGatewayOrigem != null) {
                radioGatewayOrigem.setOnCheckedChangeListener((grupo, marcado) -> mostrarChaveDaOrigem());
            }
            Button btnGatewayStart = findViewById(R.id.btnGatewayStart);
            if (btnGatewayStart != null) {
                btnGatewayStart.setOnClickListener(v -> salvarChaveGateway());
            }
            Button btnSetupQr = findViewById(R.id.btnSetupQr);
            if (btnSetupQr != null) {
                btnSetupQr.setOnClickListener(v -> startActivity(new Intent(ConfigActivity.this, ScanSetupActivity.class)));
            }
            Button btnWifiManage = findViewById(R.id.btnWifiManage);
            if (btnWifiManage != null) {
                btnWifiManage.setOnClickListener(v -> startActivity(new Intent(ConfigActivity.this, WifiActivity.class)));
            }
            Button btnEmailManage = findViewById(R.id.btnEmailManage);
            if (btnEmailManage != null) {
                btnEmailManage.setOnClickListener(v -> startActivity(new Intent(ConfigActivity.this, EmailActivity.class)));
            }
            Button btnMaisOpcoes = findViewById(R.id.btnMaisOpcoes);
            View maisOpcoes = findViewById(R.id.maisOpcoes);
            if (btnMaisOpcoes != null && maisOpcoes != null) {
                btnMaisOpcoes.setOnClickListener(v -> {
                    boolean aberto = maisOpcoes.getVisibility() != View.VISIBLE;
                    maisOpcoes.setVisibility(aberto ? View.VISIBLE : View.GONE);
                    btnMaisOpcoes.setText(aberto ? R.string.config_menos_opcoes : R.string.config_mais_opcoes);
                });
            }
            Switch switchConfirmacao = findViewById(R.id.switchConfirmacao);
            if (switchConfirmacao != null) {
                switchConfirmacao.setChecked(prefs.isConfirmacaoAtiva());
                switchConfirmacao.setOnCheckedChangeListener((buttonView, isChecked) -> {
                    prefs.setConfirmacaoAtiva(isChecked);
                    atualizarStatusConfirmacao();
                });
            }
            Button btnHistorico = findViewById(R.id.btnConfirmacaoHistorico);
            if (btnHistorico != null) {
                btnHistorico.setOnClickListener(v -> mostrarHistoricoConfirmacao());
            }
            Button btnTeste = findViewById(R.id.btnConfirmacaoTeste);
            if (btnTeste != null) {
                btnTeste.setOnClickListener(v -> abrirPedidoDeTeste());
            }
            atualizarStatusConfirmacao();
            configurarCanal();
            Button btnBateria = findViewById(R.id.btnBateria);
            if (btnBateria != null) {
                btnBateria.setOnClickListener(v -> pedirBateriaLivre());
            }
            EditText editChaveLicenca = findViewById(R.id.editChaveLicenca);
            if (editChaveLicenca != null) {
                String chave = prefs.getChaveLicenca();
                if (chave != null) {
                    editChaveLicenca.setText(chave);
                }
            }
            Button btnSalvarChave = findViewById(R.id.btnSalvarChave);
            if (btnSalvarChave != null) {
                btnSalvarChave.setOnClickListener(v -> salvarChaveLicenca());
            }
            garantirBackupToken();
            Button btnCopiarToken = findViewById(R.id.btnCopiarToken);
            if (btnCopiarToken != null) {
                btnCopiarToken.setOnClickListener(v -> copiarBackupToken());
            }

            TextView textVersao = findViewById(R.id.textVersao);
            try {
                String v = BuildConfig.VERSION_NAME != null ? BuildConfig.VERSION_NAME : "?";
                textVersao.setText(getString(R.string.config_versao, v));
            } catch (Exception e) {
                ErrorReporter.log("Config.versao", e);
                textVersao.setText(getString(R.string.config_versao, "1.0"));
            }
        } catch (Exception e) {
            ErrorReporter.show(this, "Config.onCreate", e);
            finish();
        }
    }

    @Override
    protected void onResume() {
        super.onResume();
        atualizarStatusLicenca();
        atualizarStatusWifi();
        atualizarStatusConfirmacao();
        atualizarPareamento();
        atualizarStatusEmail();
        if (new PareamentoPorOrigem(prefs::getGatewaySecretFor, new B64DoAparelho()).pareado()) {
            startService(new Intent(this, GatewayListenerService.class));
        }
        atualizarStatusCifra();
        mostrarCanalDaGuarda();
        if (memoriaCanal != null && memoriaCanal.estaLigado()) {
            consultarCanal(false);
        }
    }

    @Override
    public void onRequestPermissionsResult(int requestCode, String[] permissions, int[] grantResults) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults);
        if (requestCode == REQ_SMS) {
            if (grantResults != null && grantResults.length > 0) {
                for (int r : grantResults) {
                    if (r != PackageManager.PERMISSION_GRANTED) {
                        Toast.makeText(this, getString(R.string.config_sms_permission_negada), Toast.LENGTH_LONG).show();
                        break;
                    }
                }
            }
            // Uma caixa de permissão por vez: a de notificações só abre depois desta.
            solicitarPermissaoNotificacoes();
            return;
        }
        if (requestCode == REQ_NOTIFICACOES && grantResults != null && grantResults.length > 0
                && grantResults[0] != PackageManager.PERMISSION_GRANTED) {
            Toast.makeText(this, getString(R.string.config_notificacao_negada), Toast.LENGTH_LONG).show();
        }
    }

    private void solicitarPermissoesSms() {
        if (Build.VERSION.SDK_INT < 23) return;
        if (checkSelfPermission(Manifest.permission.SEND_SMS) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(new String[]{Manifest.permission.SEND_SMS}, REQ_SMS);
        }
    }

    private void solicitarPermissaoNotificacoes() {
        if (Build.VERSION.SDK_INT < 33) return;
        if (checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS}, REQ_NOTIFICACOES);
        }
    }

    private void atualizarStatus() {
        if (textStatus != null) {
            textStatus.setText(prefs.isAtivo() ? R.string.config_status_ativo : R.string.config_status_inativo);
        }
    }

    private void atualizarStatusLicenca() {
        if (textStatusLicenca == null) return;
        boolean valida = prefs.isLicencaValida();
        textStatusLicenca.setText(valida ? R.string.config_licenca_ativa : R.string.config_licenca_inativa);
        textStatusLicenca.setTextColor(getResources().getColor(valida ? R.color.licenca_ativa : R.color.licenca_inativa, getTheme()));
    }

    private void atualizarStatusBackup() {
        if (textStatusBackupCard == null || textDataHoraBackupCard == null) return;
        String timestamp = prefs.getLastBackupTimestamp();
        String status = prefs.getLastBackupStatus();
        if (timestamp == null || timestamp.isEmpty()) {
            textStatusBackupCard.setText(R.string.config_backup_status_nenhum);
            textDataHoraBackupCard.setText(R.string.config_backup_data_hora_nd);
            return;
        }
        if ("OK".equalsIgnoreCase(status)) {
            textStatusBackupCard.setText(R.string.config_backup_status_ok);
        } else {
            textStatusBackupCard.setText(R.string.config_backup_status_erro);
        }
        textDataHoraBackupCard.setText(getString(R.string.config_backup_data_hora, timestamp));
    }

    private void pedirBateriaLivre() {
        if (Build.VERSION.SDK_INT < 23 || SetupDiagnosticHelper.checkBatteryOptimizationIgnored(this)) {
            Toast.makeText(this, R.string.config_bateria_ja, Toast.LENGTH_LONG).show();
            return;
        }
        try {
            startActivity(new Intent(Settings.ACTION_IGNORE_BATTERY_OPTIMIZATION_SETTINGS));
            Toast.makeText(this, R.string.config_bateria_pedido, Toast.LENGTH_LONG).show();
        } catch (Exception e) {
            Toast.makeText(this, R.string.config_bateria_sem_tela, Toast.LENGTH_LONG).show();
        }
    }

    private void salvarChaveLicenca() {
        EditText edit = findViewById(R.id.editChaveLicenca);
        if (edit == null) return;
        String chave = LicenseSms.chaveDe(edit.getText().toString());
        if (chave == null) {
            Toast.makeText(this, R.string.config_licenca_chave_invalida, Toast.LENGTH_LONG).show();
            return;
        }
        prefs.setChaveLicenca(chave);
        edit.setText(chave);
        atualizarStatusLicenca();
        Toast.makeText(this, R.string.config_licenca_chave_salva, Toast.LENGTH_LONG).show();
        PdvSmsLogger.i("Config.chaveLicenca", "Chave de licença salva.");
    }

    private void garantirBackupToken() {
        String token = prefs.getBackupToken();
        if (token == null || token.isEmpty()) {
            token = BackupToken.gerar();
            prefs.setBackupToken(token);
        }
        TextView textToken = findViewById(R.id.textBackupToken);
        if (textToken != null) {
            textToken.setText(getString(R.string.config_backup_token, token));
        }
    }

    private void copiarBackupToken() {
        String token = prefs.getBackupToken();
        if (token == null || token.isEmpty()) return;
        ClipboardManager clipboard = (ClipboardManager) getSystemService(CLIPBOARD_SERVICE);
        if (clipboard == null) return;
        clipboard.setPrimaryClip(ClipData.newPlainText("token-backup", token));
        Toast.makeText(this, R.string.config_backup_token_copiado, Toast.LENGTH_LONG).show();
    }

    private void verificarConexaoUsb() {
        int v = Settings.Global.getInt(getContentResolver(), "adb_enabled", 0);
        boolean adbAtiva = (v == 1);
        Toast.makeText(this, adbAtiva ? R.string.config_usb_ativa : R.string.config_usb_inativa, Toast.LENGTH_LONG).show();
    }

    private void atualizarStatusWifi() {
        TextView textWifiRede = findViewById(R.id.textWifiRede);
        if (textWifiRede == null) return;
        String ssid = WifiCredentialStore.ssid(this);
        if (ssid == null) {
            textWifiRede.setText(R.string.config_wifi_rede_nenhuma);
        } else {
            textWifiRede.setText(getString(R.string.config_wifi_rede_guardada, ssid));
        }
    }

    /** Quem esta pareado neste celular, dito em linguagem de balcao. */
    private void atualizarPareamento() {
        if (textPareamento == null) return;
        String pareadas = new PareamentoPorOrigem(prefs::getGatewaySecretFor, new B64DoAparelho())
                .origensPareadas();
        textPareamento.setText(pareadas.isEmpty() ? getString(R.string.config_pareado_nenhum)
                : getString(R.string.config_pareado_com, pareadas.replace(" ", " e ")));
    }

    /**
     * O sigilo das ordens entre o computador e este celular, dito em linguagem de balcao.
     * A tela nunca mostra segredo nenhum: so diz se ele esta de pe, ou o que fazer com ele.
     */
    private void atualizarStatusCifra() {
        if (textStatusCifra == null) return;
        CarimboDeFormato.Estado estado = estadoDoSigilo();
        if (estado == CarimboDeFormato.Estado.ABRE) {
            textStatusCifra.setText(R.string.config_cifra_ok);
            textStatusCifra.setTextColor(getResources().getColor(R.color.status_on, getTheme()));
            return;
        }
        if (estado == CarimboDeFormato.Estado.FORMATO_MAIS_NOVO) {
            textStatusCifra.setText(R.string.config_cifra_app_mais_novo);
        } else if (estado == CarimboDeFormato.Estado.NENHUM) {
            textStatusCifra.setText(R.string.config_cifra_sem_pareamento);
        } else {
            textStatusCifra.setText(R.string.config_cifra_refazer);
        }
        if (estado != CarimboDeFormato.Estado.NENHUM) {
            textStatusCifra.setTextColor(getResources().getColor(R.color.status_off, getTheme()));
        }
    }

    /**
     * O retrato do sigilo. O aviso que a ultima fala deixou pesa mais que o estado de agora:
     * o par de chaves do celular se refaz sozinho, mas o pareamento com o computador nao.
     */
    private CarimboDeFormato.Estado estadoDoSigilo() {
        String gravado = prefs.getE2eAviso();
        if (gravado != null) {
            try {
                return CarimboDeFormato.Estado.valueOf(gravado);
            } catch (IllegalArgumentException deOutraVersao) {
                return CarimboDeFormato.Estado.FORMATO_MAIS_NOVO;
            }
        }
        return E2ECrypto.estado(this);
    }

    private void atualizarStatusEmail() {
        TextView text = findViewById(R.id.textEmailPainel);
        if (text == null) return;
        EmailPreferencias ponte = new EmailPreferencias(this);
        if (!ponte.estaAtiva()) {
            text.setText(R.string.config_email_off);
        } else if (!ponte.estaConfigurada()) {
            text.setText(R.string.config_email_sem_dados);
        } else {
            text.setText(getString(R.string.config_email_on, ponte.usuario()));
        }
    }

    private String origemSelecionada() {
        RadioGroup grupo = findViewById(R.id.radioGatewayOrigem);
        return grupo != null && grupo.getCheckedRadioButtonId() == R.id.radioGatewayHub
                ? PareamentoPorOrigem.HUB : PareamentoPorOrigem.PDV;
    }

    /** A chave guardada para o programa escolhido na tela. */
    private void mostrarChaveDaOrigem() {
        EditText edit = findViewById(R.id.editGatewaySecret);
        if (edit == null) return;
        String chave = prefs.getGatewaySecretFor(origemSelecionada());
        edit.setText(chave != null ? chave : "");
    }

    private void salvarChaveGateway() {
        EditText edit = findViewById(R.id.editGatewaySecret);
        String secret = edit != null ? edit.getText().toString().trim() : "";
        String origem = origemSelecionada();
        prefs.setGatewaySecretFor(origem, secret.isEmpty() ? null : secret);
        if (secret.isEmpty()) {
            Toast.makeText(this, R.string.config_gateway_apagada, Toast.LENGTH_LONG).show();
        } else {
            startService(new Intent(this, GatewayListenerService.class));
            Toast.makeText(this, R.string.config_gateway_iniciado, Toast.LENGTH_LONG).show();
        }
        atualizarPareamento();
        PdvSmsLogger.i("Config.gateway", "Chave guardada para a origem " + origem + ".");
    }

    private void atualizarStatusConfirmacao() {
        TextView text = findViewById(R.id.textConfirmacaoStatus);
        if (text == null) return;
        boolean ativa = prefs.isConfirmacaoAtiva();
        text.setText(ativa ? R.string.config_confirmacao_status_on : R.string.config_confirmacao_status_off);
        text.setTextColor(getResources().getColor(ativa ? R.color.status_on : R.color.status_off, getTheme()));
    }

    private void mostrarHistoricoConfirmacao() {
        java.util.List<String> linhas = ConfirmationStore.historicoFormatado(this);
        String texto = linhas.isEmpty()
                ? getString(R.string.config_confirmacao_historico_vazio)
                : android.text.TextUtils.join("\n\n", linhas);
        new android.app.AlertDialog.Builder(this)
                .setTitle(R.string.config_confirmacao_historico_titulo)
                .setMessage(texto)
                .setPositiveButton(R.string.confirm_fechar, null)
                .show();
    }

    private void abrirPedidoDeTeste() {
        if (!prefs.isConfirmacaoAtiva()) {
            Toast.makeText(this, R.string.config_confirmacao_status_off, Toast.LENGTH_LONG).show();
            return;
        }
        long agora = System.currentTimeMillis();
        String id = "teste" + agora;
        ConfirmationRequest pedido = new ConfirmationRequest(id,
                ConfirmationRequest.TIPO_DESCONTO, "TESTE-0001", 1500L,
                "Pedido de teste gerado no próprio celular", agora + 120_000L, agora, "teste");
        ConfirmationStore.enfileirar(this, pedido);
        ConfirmationNotifier.notificar(this, pedido);
        Intent intent = new Intent(this, ConfirmationActivity.class);
        intent.putExtra(ConfirmationActivity.EXTRA_ID, id);
        startActivity(intent);
    }

    // ------------------------------------------------------- canal de atualizacao

    /**
     * Monta o cliente do canal e prende a tela na memoria. Nada aqui abre conexao:
     * a checagem nasce desligada e so pergunta quando a pessoa liga o botao.
     */
    private void configurarCanal() {
        switchCanal = findViewById(R.id.switchCanalAvisa);
        textCanalEstado = findViewById(R.id.textCanalEstado);
        cardCanalNovidade = findViewById(R.id.cardCanalNovidade);
        textCanalNovidade = findViewById(R.id.textCanalNovidade);
        memoriaCanal = new MemoriaDoCanal(new PreferenciasDoCanal(this));
        canal = new ClienteDeCanal(new TransporteDoCanal.Http(ManifestoDoCanal.LIMITE_BYTES),
                memoriaCanal, new B64DoAparelho(), BuildConfig.VERSION_CODE, BuildConfig.VERSION_NAME);

        if (switchCanal != null) {
            switchCanal.setChecked(memoriaCanal.estaLigado());
            switchCanal.setOnCheckedChangeListener((botao, marcado) -> escolherChecagem(marcado));
        }
        Button btnVerificar = findViewById(R.id.btnCanalVerificar);
        if (btnVerificar != null) {
            btnVerificar.setOnClickListener(v -> consultarCanal(true));
        }
        Button btnBaixar = findViewById(R.id.btnCanalBaixar);
        if (btnBaixar != null) {
            btnBaixar.setOnClickListener(v -> baixarPacoteDoCanal());
        }
        Button btnDepois = findViewById(R.id.btnCanalDepois);
        btnCanalDepois = btnDepois;
        if (btnDepois != null) {
            btnDepois.setOnClickListener(v -> deixarParaDepois());
        }
        mostrarCanalDaGuarda();
    }

    /** A escolha da pessoa fica gravada antes de qualquer conversa com a loja. */
    private void escolherChecagem(boolean ligado) {
        memoriaCanal.ligar(ligado);
        ultimoCanalVisto = null;
        PdvSmsLogger.i("Config.canal", "Checagem de atualizacao " + (ligado ? "ligada" : "desligada") + ".");
        if (!ligado) {
            if (textCanalEstado != null) {
                textCanalEstado.setText(R.string.config_canal_off);
            }
            esconderNovidade();
            return;
        }
        consultarCanal(true);
    }

    /**
     * Manda o celular conferir a loja em linha propria. A tela nao espera: enquanto
     * a resposta nao vem, o que aparece e o que ja esta conferido na memoria.
     */
    private void consultarCanal(boolean forcando) {
        if (canal == null || consultaEmAndamento) {
            return;
        }
        consultaEmAndamento = true;
        if (textCanalEstado != null) {
            textCanalEstado.setText(R.string.config_canal_consultando);
        }
        canal.consultarAssincrono(forcando, verificacao -> {
            runOnUiThread(() -> {
                consultaEmAndamento = false;
                if (isFinishing()) {
                    return;
                }
                ultimoCanalVisto = verificacao;
                mostrarVerificacao(verificacao);
            });
        });
    }

    /** A tela reabre com o que a memoria ja conferiu, sem esperar a loja responder. */
    private void mostrarCanalDaGuarda() {
        if (textCanalEstado == null || memoriaCanal == null || canal == null) {
            return;
        }
        if (!memoriaCanal.estaLigado()) {
            textCanalEstado.setText(R.string.config_canal_off);
            esconderNovidade();
            return;
        }
        ClienteDeCanal.Verificacao guardado = canal.daGuarda();
        ultimoCanalVisto = guardado;
        mostrarVerificacao(guardado);
    }

    private void mostrarVerificacao(ClienteDeCanal.Verificacao verificacao) {
        if (textCanalEstado == null) {
            return;
        }
        if (verificacao.estado == ClienteDeCanal.Estado.DESLIGADO) {
            textCanalEstado.setText(R.string.config_canal_off);
            esconderNovidade();
            return;
        }
        if (verificacao.estado == ClienteDeCanal.Estado.CEDO_DEMAIS) {
            // A memoria acabou de falar: a linha conta a cadencia e o aviso que esta
            // na tela fica como esta, porque ele ja passou pela escolha do "Depois".
            textCanalEstado.setText(getString(R.string.config_canal_cedo, ClienteDeCanal.descreveIntervalo()));
            return;
        }
        if (verificacao.estado == ClienteDeCanal.Estado.SEM_PACOTE) {
            textCanalEstado.setText(R.string.config_canal_sem_pacote);
        } else if (verificacao.estado == ClienteDeCanal.Estado.RECUSADO) {
            textCanalEstado.setText(R.string.config_canal_recusado);
        } else if (verificacao.estado == ClienteDeCanal.Estado.ABAIXO_DO_PISO) {
            textCanalEstado.setText(R.string.config_canal_abaixo_do_piso);
        } else if (verificacao.estado == ClienteDeCanal.Estado.PACOTE_NOVO) {
            textCanalEstado.setText(R.string.config_canal_nova_disponivel);
        } else {
            textCanalEstado.setText(R.string.config_canal_sem_novidade);
        }
        if (verificacao.mostraAviso()) {
            mostrarNovidade(verificacao.anuncio, verificacao.exigeAtualizacao());
        } else {
            esconderNovidade();
        }
    }

    /**
     * Mostra o cartao da novidade. Com {@code exige} nao se oferece o "Depois": quem esta
     * abaixo do piso do canal ou com aviso obrigatorio nao tem para onde escolher ficar.
     */
    private void mostrarNovidade(ManifestoDoCanal.Anuncio anuncio, boolean exige) {
        if (cardCanalNovidade == null || textCanalNovidade == null
                || anuncio == null || anuncio.pacote == null) {
            return;
        }
        String notas = anuncio.notas == null ? "" : anuncio.notas.trim();
        if (exige) {
            notas = getString(R.string.config_canal_obrigatoria) + notas;
        }
        if (btnCanalDepois != null) {
            btnCanalDepois.setVisibility(exige ? View.GONE : View.VISIBLE);
        }
        textCanalNovidade.setText(getString(R.string.config_canal_novidade, anuncio.pacote.nome, notas));
        cardCanalNovidade.setVisibility(View.VISIBLE);
    }

    private void esconderNovidade() {
        if (cardCanalNovidade != null) {
            cardCanalNovidade.setVisibility(View.GONE);
        }
    }

    /** "Depois" anota a versao recusada: ela so volta a aparecer quando houver outra. */
    private void deixarParaDepois() {
        ClienteDeCanal.Verificacao visto = ultimoCanalVisto;
        if (visto != null && visto.anuncio != null && visto.anuncio.pacote != null) {
            memoriaCanal.pularVersao(visto.anuncio.pacote.nome);
        }
        esconderNovidade();
        if (textCanalEstado != null) {
            textCanalEstado.setText(R.string.config_canal_sem_novidade);
        }
        PdvSmsLogger.i("Config.canal", "A pessoa pediu para ver a novidade depois.");
    }

    /**
     * Desce o APK do canal no cache do app. A instalacao so e oferecida depois que o
     * SHA-256 do arquivo fecha com o do manifesto assinado, e nada aqui instala: o
     * que abre e a tela do proprio Android.
     */
    private void baixarPacoteDoCanal() {
        final ClienteDeCanal.Verificacao visto = ultimoCanalVisto;
        if (visto == null || visto.anuncio == null || visto.anuncio.pacote == null) {
            Toast.makeText(this, R.string.config_canal_sem_loja, Toast.LENGTH_LONG).show();
            return;
        }
        if (descidaEmAndamento) {
            return;
        }
        descidaEmAndamento = true;
        final ManifestoDoCanal.Pacote pacote = visto.anuncio.pacote;
        if (textCanalEstado != null) {
            textCanalEstado.setText(getString(R.string.config_canal_baixando, pacote.nome));
        }
        Thread linha = new Thread(() -> {
            File apk = null;
            String motivo = null;
            try {
                apk = DescarregaApk.baixar(pacote, InstaladorDoApk.diretorioDoApk(ConfigActivity.this),
                        new DescarregaApk.Http());
                apk = InstaladorDoApk.paraInstalar(ConfigActivity.this, apk, pacote.sha256);
            } catch (DescarregaApk.Falha naoDesceu) {
                motivo = falaDe(naoDesceu);
            } catch (InstaladorDoApk.Falha naoConfere) {
                motivo = falaDe(naoConfere);
            } catch (RuntimeException caiu) {
                ErrorReporter.log("Config.canal.baixar", caiu);
                motivo = falaDe(caiu);
            }
            final File pronto = apk;
            final String erro = motivo;
            runOnUiThread(() -> aoTerminarDescida(pronto, erro));
        }, "gaspar-canal-baixar");
        linha.setDaemon(true);
        linha.start();
    }

    private void aoTerminarDescida(File apk, String erro) {
        descidaEmAndamento = false;
        if (isFinishing()) {
            return;
        }
        if (apk == null) {
            mostrarCanalDaGuarda();
            boolean hashDivergente = erro != null && erro.contains("SHA-256");
            Toast.makeText(this, hashDivergente ? R.string.config_canal_hash_divergente
                    : R.string.config_canal_sem_loja, Toast.LENGTH_LONG).show();
            PdvSmsLogger.i("Config.canal", "Descida do pacote nao aconteceu: " + (erro == null ? "arquivo ausente" : erro));
            return;
        }
        abrirInstalacao(apk);
    }

    private void abrirInstalacao(File apk) {
        if (!InstaladorDoApk.podePedirInstalacao(this)) {
            Toast.makeText(this, R.string.config_canal_precisa_liberar, Toast.LENGTH_LONG).show();
            PdvSmsLogger.i("Config.canal", "O celular ainda nao deixa instalar deste app.");
            if (Build.VERSION.SDK_INT >= 26) {
                try {
                    startActivity(InstaladorDoApk.telaParaLiberalInstalacao(this));
                } catch (Exception semTela) {
                    ErrorReporter.log("Config.canal.ajustes", semTela);
                }
            }
            return;
        }
        try {
            startActivity(InstaladorDoApk.intentDeInstalacao(this, apk));
            if (textCanalEstado != null) {
                textCanalEstado.setText(R.string.config_canal_baixado);
            }
            PdvSmsLogger.i("Config.canal", "Pacote conferido entregue ao Android para instalar.");
        } catch (Exception androidNaoAbre) {
            ErrorReporter.log("Config.canal.instalar", androidNaoAbre);
            Toast.makeText(this, R.string.config_canal_sem_loja, Toast.LENGTH_LONG).show();
        }
    }

    private static String falaDe(Exception erro) {
        String texto = erro.getMessage();
        return texto == null || texto.isEmpty() ? erro.getClass().getSimpleName() : texto;
    }
}
