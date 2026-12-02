from decimal import Decimal

from ciclobox.pagamentos.domain.pagamento import (
    FormaPagamento,
    OrigemPagamento,
    Pagamento,
    validar_valor,
)
from ciclobox.pagamentos.ports import GatewayDePagamento, PagamentoRepository


def registrar_pagamento(
    *,
    usuario_id: int,
    origem: OrigemPagamento,
    origem_id: int,
    forma: FormaPagamento,
    valor: Decimal,
    gateway: GatewayDePagamento,
    pagamentos: PagamentoRepository,
) -> Pagamento:
    """HU19. Valida o valor, cobra no gateway e grava a cobrança aprovada."""
    validar_valor(valor)
    codigo = gateway.autorizar(forma, valor)
    return pagamentos.salvar(
        Pagamento(
            usuario_id=usuario_id,
            origem=origem,
            origem_id=origem_id,
            forma=forma,
            valor=valor,
            codigo_autorizacao=codigo,
        )
    )
