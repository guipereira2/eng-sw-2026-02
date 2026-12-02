"""Ligações de pedidos com outros módulos, sempre pela fachada deles."""

from collections.abc import Iterable
from decimal import Decimal

from sqlalchemy.orm import Session

from ciclobox.assinaturas import facade as assinaturas
from ciclobox.catalogo import facade as catalogo
from ciclobox.pagamentos import facade as pagamentos
from ciclobox.pedidos.domain.carrinho import ProdutoParaVenda
from ciclobox.pedidos.domain.pedido import FormaPagamento


class CatalogoViaFachada:
    """Implementa `ciclobox.pedidos.ports.CatalogoPort` chamando a fachada do catálogo."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def buscar_produtos(self, produto_ids: Iterable[int]) -> dict[int, ProdutoParaVenda]:
        return {
            produto_id: ProdutoParaVenda(
                id=produto.id,
                nome=produto.nome,
                preco=produto.preco,
                aceita_programada=produto.aceita_programada,
            )
            for produto_id, produto in catalogo.buscar_produtos(self._session, produto_ids).items()
        }


class ClubeViaFachada:
    """Implementa `ciclobox.pedidos.ports.ClubePort` chamando a fachada de assinaturas."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def eh_membro(self, usuario_id: int) -> bool:
        return assinaturas.eh_membro(self._session, usuario_id)


class PagamentosViaFachada:
    """Implementa `ciclobox.pedidos.ports.PagamentosPort` chamando a fachada de pagamentos."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def registrar_pagamento(
        self, usuario_id: int, pedido_id: int, forma: FormaPagamento, valor: Decimal
    ) -> None:
        pagamentos.registrar_pagamento(
            self._session, usuario_id, "pedido", pedido_id, forma.value, valor
        )
