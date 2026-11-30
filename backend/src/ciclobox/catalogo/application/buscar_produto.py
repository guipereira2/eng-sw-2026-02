from ciclobox.catalogo.domain.produto import Produto
from ciclobox.catalogo.ports import ProdutoRepository
from ciclobox.shared.erros import NaoEncontradoError


def buscar_produto(produto_id: int, produtos: ProdutoRepository) -> Produto:
    """HU03. Produto inexistente vira `404`."""
    produto = produtos.buscar_por_id(produto_id)
    if produto is None:
        raise NaoEncontradoError("Produto não encontrado")
    return produto
