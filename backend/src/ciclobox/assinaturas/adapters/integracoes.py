"""Ligações de assinaturas com outros módulos, sempre pela fachada deles."""

from decimal import Decimal

from sqlalchemy.orm import Session

from ciclobox.assinaturas.domain.assinatura import FormaPagamento
from ciclobox.pagamentos import facade as pagamentos


class PagamentosViaFachada:
    """Implementa `ciclobox.assinaturas.ports.PagamentosPort` chamando a fachada de pagamentos."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def registrar_pagamento(
        self, usuario_id: int, assinatura_id: int, forma: FormaPagamento, valor: Decimal
    ) -> None:
        pagamentos.registrar_pagamento(
            self._session, usuario_id, "assinatura", assinatura_id, forma.value, valor
        )
