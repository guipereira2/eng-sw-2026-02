"""O que outros módulos podem pedir a `pagamentos`."""

from decimal import Decimal

from sqlalchemy.orm import Session

from ciclobox.pagamentos.adapters.gateway_simulado import GatewaySimulado
from ciclobox.pagamentos.adapters.pagamento_repository import SqlAlchemyPagamentoRepository
from ciclobox.pagamentos.application.registrar_pagamento import (
    registrar_pagamento as registrar,
)
from ciclobox.pagamentos.domain.pagamento import FormaPagamento, OrigemPagamento
from ciclobox.shared.erros import DadoInvalidoError


def registrar_pagamento(
    session: Session, usuario_id: int, origem: str, origem_id: int, forma: str, valor: Decimal
) -> int:
    """HU19. Cobra pelo gateway simulado e devolve o id do pagamento.

    `origem` é `pedido` ou `assinatura`. `forma` é `pix`, `cartao` ou `boleto`.
    """
    try:
        origem_do_pagamento = OrigemPagamento(origem)
        forma_do_pagamento = FormaPagamento(forma)
    except ValueError as erro:
        raise DadoInvalidoError(f"Pagamento inválido: {erro}") from None
    pagamento = registrar(
        usuario_id=usuario_id,
        origem=origem_do_pagamento,
        origem_id=origem_id,
        forma=forma_do_pagamento,
        valor=valor,
        gateway=GatewaySimulado(),
        pagamentos=SqlAlchemyPagamentoRepository(session),
    )
    assert pagamento.id is not None  # noqa: S101 - o repositório sempre devolve com id
    return pagamento.id
