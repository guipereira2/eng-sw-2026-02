from collections.abc import Collection, Iterable
from decimal import Decimal

import pytest

from ciclobox.catalogo.application.buscar_produto import buscar_produto
from ciclobox.catalogo.application.listar_produtos import listar_produtos
from ciclobox.catalogo.domain.produto import (
    Categoria,
    Pet,
    Produto,
    pets_que_aparecem_no_filtro,
)
from ciclobox.shared.erros import NaoEncontradoError


class RepositorioEmMemoria:
    """Segue `ProdutoRepository` sem banco, para testar os casos de uso."""

    def __init__(self, *produtos: Produto) -> None:
        self._produtos = list(produtos)

    def buscar_por_id(self, produto_id: int) -> Produto | None:
        return next((p for p in self._produtos if p.id == produto_id), None)

    def buscar_por_ids(self, produto_ids: Iterable[int]) -> list[Produto]:
        ids = set(produto_ids)
        return [p for p in self._produtos if p.id in ids]

    def listar(
        self, pets: Collection[Pet] | None = None, categoria: Categoria | None = None
    ) -> list[Produto]:
        return [
            p
            for p in self._produtos
            if (pets is None or p.pet in pets) and (categoria is None or p.categoria == categoria)
        ]

    def salvar(self, produto: Produto) -> Produto:
        self._produtos.append(produto)
        return produto


def produto(id: int, pet: Pet, categoria: Categoria = Categoria.HIGIENE) -> Produto:
    return Produto(id=id, nome=f"Produto {id}", pet=pet, categoria=categoria, preco=Decimal("10"))


RACAO_CAO = produto(1, Pet.CAO, Categoria.ALIMENTACAO)
AREIA_GATO = produto(2, Pet.GATO)
SHAMPOO_AMBOS = produto(3, Pet.AMBOS)
REPOSITORIO = RepositorioEmMemoria(RACAO_CAO, AREIA_GATO, SHAMPOO_AMBOS)


@pytest.mark.parametrize("pet", [Pet.CAO, Pet.GATO])
def test_filtro_de_pet_inclui_ambos(pet: Pet):
    assert pets_que_aparecem_no_filtro(pet) == {pet, Pet.AMBOS}


def test_sem_filtro_vem_tudo():
    assert listar_produtos(REPOSITORIO) == [RACAO_CAO, AREIA_GATO, SHAMPOO_AMBOS]


def test_filtro_de_cao_traz_ambos_e_nao_traz_gato():
    assert listar_produtos(REPOSITORIO, pet=Pet.CAO) == [RACAO_CAO, SHAMPOO_AMBOS]


def test_filtro_de_gato_traz_ambos_e_nao_traz_cao():
    assert listar_produtos(REPOSITORIO, pet=Pet.GATO) == [AREIA_GATO, SHAMPOO_AMBOS]


def test_filtros_de_pet_e_categoria_juntos():
    assert listar_produtos(REPOSITORIO, pet=Pet.CAO, categoria=Categoria.HIGIENE) == [SHAMPOO_AMBOS]


def test_buscar_produto_existente():
    assert buscar_produto(2, REPOSITORIO) == AREIA_GATO


def test_buscar_produto_inexistente_vira_nao_encontrado():
    with pytest.raises(NaoEncontradoError, match="Produto não encontrado"):
        buscar_produto(404, REPOSITORIO)
