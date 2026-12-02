from collections.abc import Iterable
from decimal import Decimal
from typing import Protocol

from ciclobox.pedidos.domain.carrinho import ProdutoParaVenda
from ciclobox.pedidos.domain.compra_programada import CompraProgramada
from ciclobox.pedidos.domain.pedido import FormaPagamento, Pedido


class CatalogoPort(Protocol):
    """Preço, nome e elegibilidade dos produtos. Quem responde é o módulo catalogo."""

    def buscar_produtos(self, produto_ids: Iterable[int]) -> dict[int, ProdutoParaVenda]: ...


class ClubePort(Protocol):
    """Se o cliente é membro do Clube. Quem responde é o módulo assinaturas."""

    def eh_membro(self, usuario_id: int) -> bool: ...


class PagamentosPort(Protocol):
    """Registra a cobrança do pedido. Quem responde é o módulo pagamentos (HU19)."""

    def registrar_pagamento(
        self, usuario_id: int, pedido_id: int, forma: FormaPagamento, valor: Decimal
    ) -> None: ...


class PedidoRepository(Protocol):
    def salvar(self, pedido: Pedido) -> Pedido: ...

    def buscar_por_id(self, pedido_id: int) -> Pedido | None: ...

    def listar_do_usuario(self, usuario_id: int) -> list[Pedido]: ...


class CompraProgramadaRepository(Protocol):
    def salvar(self, compra: CompraProgramada) -> CompraProgramada: ...

    def buscar_por_id(self, compra_id: int) -> CompraProgramada | None: ...

    def listar_do_usuario(self, usuario_id: int) -> list[CompraProgramada]: ...
