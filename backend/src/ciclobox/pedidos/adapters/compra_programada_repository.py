from sqlalchemy import select
from sqlalchemy.orm import Session

from ciclobox.pedidos.adapters.models import CompraProgramadaModel
from ciclobox.pedidos.domain.compra_programada import CompraProgramada, StatusCompraProgramada


class SqlAlchemyCompraProgramadaRepository:
    """Implementa `ciclobox.pedidos.ports.CompraProgramadaRepository` com Postgres."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def salvar(self, compra: CompraProgramada) -> CompraProgramada:
        model = CompraProgramadaModel(
            id=compra.id,
            usuario_id=compra.usuario_id,
            produto_id=compra.produto_id,
            pedido_origem_id=compra.pedido_origem_id,
            nome_produto=compra.nome_produto,
            quantidade=compra.quantidade,
            frequencia_dias=compra.frequencia_dias,
            status=compra.status.value,
            proxima_entrega=compra.proxima_entrega,
        )
        model = self._session.merge(model)
        self._session.flush()
        return _para_entidade(model)

    def buscar_por_id(self, compra_id: int) -> CompraProgramada | None:
        model = self._session.get(CompraProgramadaModel, compra_id)
        return _para_entidade(model) if model else None

    def listar_do_usuario(self, usuario_id: int) -> list[CompraProgramada]:
        consulta = (
            select(CompraProgramadaModel)
            .where(CompraProgramadaModel.usuario_id == usuario_id)
            .order_by(CompraProgramadaModel.id)
        )
        return [_para_entidade(model) for model in self._session.scalars(consulta)]


def _para_entidade(model: CompraProgramadaModel) -> CompraProgramada:
    return CompraProgramada(
        id=model.id,
        usuario_id=model.usuario_id,
        produto_id=model.produto_id,
        pedido_origem_id=model.pedido_origem_id,
        nome_produto=model.nome_produto,
        quantidade=model.quantidade,
        frequencia_dias=model.frequencia_dias,
        status=StatusCompraProgramada(model.status),
        proxima_entrega=model.proxima_entrega,
    )
