## Onda B1 da Fase Beta: ressalva D6 fechada

Primeira onda do plano aprovado (endurecimento e empacotamento). Fecha a **D6** da
auditoria da Fase Alpha, que era a unica que bloqueava a abertura da Beta.

## O que mudou

- `packaging/windows/gaspar.spec` e `packaging/linux/gaspar.spec`: os 13 modulos de
  `gaspar.messaging` entram na lista fixa de `hiddenimports`.
- `packaging/verifica_pacote.py` (novo): abre o PYZ dentro do executavel gerado, lista
  os modulos congelados e compara com o conteudo real de `gaspar/messaging/` no codigo.
  Sai 1 se faltar qualquer um.
- `.github/workflows/gaspar.yml`: passo novo **nos dois jobs de pacote** ("Conferir os
  modulos da mensageria no pacote (D6)"), logo depois de empacotar. Roda onde o pacote
  nasce, entao a prova vale na hora de publicar, nao so na minha maquina.
- `tests/test_packaging_manifest.py` (novo, 6 casos): amarra a lista dos specs ao pacote
  real a cada Portao, exige que os dois specs digam a mesma coisa e recusa nome que nao
  existe mais no codigo. Inclui uma prova negativa (spec falso com um modulo a menos e
  denunciado), senao o teste passaria mesmo com o parser quebrado.
- `manual-tecnico/tecnico.md`: linha do D6 marcada como cumprida, com os numeros.

## Medidas no artefato, nao na arvore

| Pacote | Modulos congelados | Do Gaspar | Da mensageria |
| --- | --- | --- | --- |
| `gaspar.exe` da `master` (sem a lista) | 629 | 26 | **0 de 13** |
| `gaspar.exe` com esta mudanca | 646 | 39 | **13 de 13** |

Diferenca conferida conjunto por conjunto: **0 modulos perdidos**, 17 ganhos (os 13 da
mensageria + `sqlite3`, `sqlite3.__main__`, `sqlite3.dbapi2`, `sqlite3.dump`). A 1.7 nunca
precisou de SQLite congelado porque a fila dela e JSON; a fila do 2.0 e SQLite, entao essa
dependencia passou a ser obrigatoria no pacote e estava implicita.

Gate local, na arvore deste commit: guarda de chave privada sem achado, **451 testes OK**
(445 da Alpha + 6 novos), cobertura **81%** contra o piso de 70%.

## Correcao de registro que este PR traz

A nota original do D6 dizia que o `try` de `gaspar/app.py` escondia o modulo do
PyInstaller. **Nao esconde**: a analise estatica enxerga `import` ate dentro de funcao, e a
prova esta no pacote da 1.7.4, que congela `gaspar.sms.audit`, `.e2e`, `.signing` e
`.templates` sem que nenhum deles esteja na lista dos specs. O motivo real de a mensageria
nao estar no pacote e outro: hoje nenhum arquivo de `gaspar/` importa `gaspar/messaging`.
O texto do manual e o comentario dos dois specs foram reescritos com o mecanismo correto.

## Fora do escopo

- Gaspar BlackBox: o entry point e `run_blackbox.py`, que so importa `gaspar.blackbox` e nao
  carrega SMS nem mensageria. Conferido, nao omitido.
- D1 a D5 vao na onda B2, `usb_modem` so na GA, nada de etiqueta, release ou assinatura aqui.
- A barreira continua desligada: `enabled=False` por omissao e nenhum modulo do Gaspar importa
  `gaspar/messaging`. Este PR muda o que vai para o pacote, nao o que roda no balcao.
