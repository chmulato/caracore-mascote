# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Cara Core Informática - Christian Vladimir Uhdre Mulato

"""Camada de mensageria do Gaspar 2.0.

O Gaspar e a unica dona da fila. As aplicacoes clientes nao importam codigo
deste pacote: elas escrevem na porta local (``/v2/mensagem``), autenticadas por
uma credencial propria.

Pecas:

- porta unica autenticada em ``/v2``;
- fila SQLite isolada por cliente;
- credenciais separadas por cliente;
- interface ``SmsTransportDriver`` para os motoristas de envio.

O fluxo e unidirecional: sai do Gaspar e vai para o Gasparzinho, que dispara o
SMS. Nao ha resposta de cliente nem comprovante de entrega.
"""

from __future__ import annotations

PHASE = "2.0"
