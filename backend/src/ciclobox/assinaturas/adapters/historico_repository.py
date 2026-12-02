from sqlalchemy import select
from sqlalchemy.orm import Session

from ciclobox.assinaturas.adapters.models import HistoricoAssinaturaModel
from ciclobox.assinaturas.domain.assinatura import AcaoHistorico, RegistroHistorico


class SqlAlchemyHistoricoAssinaturaRepository:
    """Implementa `ciclobox.assinaturas.ports.HistoricoAssinaturaRepository` com Postgres."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def registrar(self, assinatura_id: int, acao: AcaoHistorico) -> None:
        self._session.add(HistoricoAssinaturaModel(assinatura_id=assinatura_id, acao=acao.value))
        self._session.flush()

    def listar(self, assinatura_id: int) -> list[RegistroHistorico]:
        consulta = (
            select(HistoricoAssinaturaModel)
            .where(HistoricoAssinaturaModel.assinatura_id == assinatura_id)
            # O id desempata ações gravadas na mesma transação (mesmo now() do Postgres).
            .order_by(HistoricoAssinaturaModel.criado_em, HistoricoAssinaturaModel.id)
        )
        return [
            RegistroHistorico(acao=AcaoHistorico(model.acao), data=model.criado_em)
            for model in self._session.scalars(consulta)
        ]
