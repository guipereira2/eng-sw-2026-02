"""Formato do JSON de saída das rotas do catálogo (ver docs/backlog.md)."""

from decimal import Decimal

from pydantic import BaseModel

from ciclobox.catalogo.domain.produto import Produto


class ProdutoResposta(BaseModel):
    id: int
    nome: str
    pet: str
    categoria: str
    preco: Decimal
    aceita_programada: bool

    @classmethod
    def de(cls, produto: Produto) -> "ProdutoResposta":
        assert produto.id is not None  # noqa: S101 - veio do banco
        return cls(
            id=produto.id,
            nome=produto.nome,
            pet=produto.pet.value,
            categoria=produto.categoria.value,
            preco=produto.preco,
            aceita_programada=produto.aceita_programada,
        )
