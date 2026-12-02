from sqlalchemy.orm import Session

from ciclobox.pagamentos.adapters.models import PagamentoModel
from ciclobox.pagamentos.domain.pagamento import FormaPagamento, OrigemPagamento, Pagamento


class SqlAlchemyPagamentoRepository:
    """Implementa `ciclobox.pagamentos.ports.PagamentoRepository` com Postgres."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def salvar(self, pagamento: Pagamento) -> Pagamento:
        model = PagamentoModel(
            usuario_id=pagamento.usuario_id,
            origem=pagamento.origem.value,
            origem_id=pagamento.origem_id,
            forma=pagamento.forma.value,
            valor=pagamento.valor,
            codigo_autorizacao=pagamento.codigo_autorizacao,
        )
        self._session.add(model)
        self._session.flush()
        return Pagamento(
            id=model.id,
            usuario_id=model.usuario_id,
            origem=OrigemPagamento(model.origem),
            origem_id=model.origem_id,
            forma=FormaPagamento(model.forma),
            valor=model.valor,
            codigo_autorizacao=model.codigo_autorizacao,
            criado_em=model.criado_em,
        )
