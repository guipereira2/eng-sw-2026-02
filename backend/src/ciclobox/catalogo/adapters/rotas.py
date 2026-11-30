from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ciclobox.catalogo.adapters.produto_repository import SqlAlchemyProdutoRepository
from ciclobox.catalogo.adapters.schemas import ProdutoResposta
from ciclobox.catalogo.application.buscar_produto import buscar_produto
from ciclobox.catalogo.application.listar_produtos import listar_produtos
from ciclobox.catalogo.domain.produto import Categoria, Pet
from ciclobox.shared.database import get_session

router = APIRouter(prefix="/api", tags=["catalogo"])

Sessao = Annotated[Session, Depends(get_session)]


@router.get("/produtos")
def listar(
    session: Sessao,
    pet: Annotated[
        Literal["cao", "gato"] | None,
        Query(description="Produtos de `ambos` aparecem nos dois filtros"),
    ] = None,
    categoria: Categoria | None = None,
) -> list[ProdutoResposta]:
    produtos = listar_produtos(
        SqlAlchemyProdutoRepository(session),
        pet=Pet(pet) if pet is not None else None,
        categoria=categoria,
    )
    return [ProdutoResposta.de(produto) for produto in produtos]


@router.get("/produtos/{produto_id}")
def detalhar(produto_id: int, session: Sessao) -> ProdutoResposta:
    return ProdutoResposta.de(buscar_produto(produto_id, SqlAlchemyProdutoRepository(session)))
