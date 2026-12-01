from decimal import Decimal
from typing import Protocol

from ciclobox.assinaturas.domain.assinatura import Assinatura, FormaPagamento


class AssinaturaRepository(Protocol):
    def salvar(self, assinatura: Assinatura) -> Assinatura: ...

    def buscar_ativa_do_usuario(self, usuario_id: int) -> Assinatura | None:
        """A assinatura não cancelada do usuário (ativa ou pausada), se tiver."""
        ...


class PagamentosPort(Protocol):
    """Registra a cobrança da assinatura. Quem responde é o módulo pagamentos (HU19)."""

    def registrar_pagamento(
        self, usuario_id: int, assinatura_id: int, forma: FormaPagamento, valor: Decimal
    ) -> None: ...
