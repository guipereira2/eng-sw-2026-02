from ciclobox.catalogo.domain.produto import Categoria, Pet, Produto, pets_que_aparecem_no_filtro
from ciclobox.catalogo.ports import ProdutoRepository


def listar_produtos(
    produtos: ProdutoRepository, pet: Pet | None = None, categoria: Categoria | None = None
) -> list[Produto]:
    """HU03. Sem filtro, vem tudo. Com filtro de pet, os produtos de `ambos` vêm junto."""
    pets = pets_que_aparecem_no_filtro(pet) if pet is not None else None
    return produtos.listar(pets, categoria)
