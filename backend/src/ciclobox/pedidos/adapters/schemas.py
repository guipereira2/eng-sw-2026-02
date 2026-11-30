"""Formato do JSON de entrada e saída das rotas de pedidos (ver docs/backlog.md)."""

from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

from ciclobox.pedidos.domain.carrinho import QUANTIDADE_MAXIMA
from ciclobox.pedidos.domain.compra_programada import CompraProgramada
from ciclobox.pedidos.domain.pedido import Pedido


def _para_utc_sem_microssegundos(momento: datetime) -> datetime:
    """Sai no JSON como "2026-11-30T14:00:00Z"."""
    return momento.astimezone(UTC).replace(microsecond=0)


class ItemCarrinhoEntrada(BaseModel):
    produto_id: int
    quantidade: int = Field(gt=0, le=QUANTIDADE_MAXIMA)
    frequencia_dias: Literal[30, 45, 60] | None = None


class CarrinhoEntrada(BaseModel):
    itens: list[ItemCarrinhoEntrada] = Field(min_length=1)


class FinalizarPedidoEntrada(CarrinhoEntrada):
    cep: str = Field(pattern=r"^\d{8}$", description="Só os 8 dígitos, sem traço")
    forma_pagamento: Literal["pix", "cartao", "boleto"]


class TrocarFrequenciaEntrada(BaseModel):
    frequencia_dias: Literal[30, 45, 60]


class TotaisResposta(BaseModel):
    subtotal: Decimal
    desconto_programada: Decimal
    desconto_membro: Decimal
    frete: Decimal
    total: Decimal
    membro: bool


class ItemPedidoResposta(BaseModel):
    produto_id: int
    nome: str
    quantidade: int
    preco_unitario: Decimal
    frequencia_dias: int | None


class PedidoResposta(BaseModel):
    id: int
    status: str
    criado_em: datetime
    itens: list[ItemPedidoResposta]
    subtotal: Decimal
    desconto_programada: Decimal
    desconto_membro: Decimal
    frete: Decimal
    total: Decimal

    @classmethod
    def de(cls, pedido: Pedido) -> "PedidoResposta":
        assert pedido.id is not None and pedido.criado_em is not None  # noqa: S101 - já salvo
        return cls(
            id=pedido.id,
            status=pedido.status.value,
            criado_em=_para_utc_sem_microssegundos(pedido.criado_em),
            itens=[
                ItemPedidoResposta(
                    produto_id=item.produto_id,
                    nome=item.nome_produto,
                    quantidade=item.quantidade,
                    preco_unitario=item.preco_unitario,
                    frequencia_dias=item.frequencia_dias,
                )
                for item in pedido.itens
            ],
            subtotal=pedido.totais.subtotal,
            desconto_programada=pedido.totais.desconto_programada,
            desconto_membro=pedido.totais.desconto_membro,
            frete=pedido.totais.frete,
            total=pedido.totais.total,
        )


class CompraProgramadaResposta(BaseModel):
    id: int
    produto_id: int
    nome_produto: str
    quantidade: int
    frequencia_dias: int
    status: str
    proxima_entrega: date

    @classmethod
    def de(cls, compra: CompraProgramada) -> "CompraProgramadaResposta":
        assert compra.id is not None  # noqa: S101 - já salva
        return cls(
            id=compra.id,
            produto_id=compra.produto_id,
            nome_produto=compra.nome_produto,
            quantidade=compra.quantidade,
            frequencia_dias=compra.frequencia_dias,
            status=compra.status.value,
            proxima_entrega=compra.proxima_entrega,
        )
