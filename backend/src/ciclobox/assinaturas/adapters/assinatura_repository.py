from sqlalchemy import select
from sqlalchemy.orm import Session

from ciclobox.assinaturas.adapters.models import AssinaturaModel
from ciclobox.assinaturas.domain.assinatura import Assinatura, StatusAssinatura, StatusEntrega
from ciclobox.assinaturas.domain.pet import PetDoClube, Porte
from ciclobox.assinaturas.domain.plano import CodigoPlano


class SqlAlchemyAssinaturaRepository:
    """Implementa `ciclobox.assinaturas.ports.AssinaturaRepository` com Postgres."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def salvar(self, assinatura: Assinatura) -> Assinatura:
        if assinatura.id is None:
            model = _novo_model(assinatura)
            self._session.add(model)
        else:
            # Depois de criada, a assinatura só muda de status, de data e de plano (HU07 a HU10).
            model = self._session.get_one(AssinaturaModel, assinatura.id)
            model.plano = assinatura.plano.value
            model.status = assinatura.status.value
            model.status_entrega = assinatura.status_entrega.value
            model.proxima_entrega = assinatura.proxima_entrega
        self._session.flush()
        return _para_entidade(model)

    def buscar_ativa_do_usuario(self, usuario_id: int) -> Assinatura | None:
        consulta = select(AssinaturaModel).where(
            AssinaturaModel.usuario_id == usuario_id,
            AssinaturaModel.status != StatusAssinatura.CANCELADA.value,
        )
        model = self._session.scalars(consulta).one_or_none()
        return _para_entidade(model) if model else None

    def buscar_ultima_do_usuario(self, usuario_id: int) -> Assinatura | None:
        consulta = (
            select(AssinaturaModel)
            .where(AssinaturaModel.usuario_id == usuario_id)
            .order_by(AssinaturaModel.id.desc())
            .limit(1)
        )
        model = self._session.scalars(consulta).one_or_none()
        return _para_entidade(model) if model else None


def _novo_model(assinatura: Assinatura) -> AssinaturaModel:
    return AssinaturaModel(
        usuario_id=assinatura.usuario_id,
        pet=assinatura.pet.value,
        porte=assinatura.porte.value if assinatura.porte else None,
        plano=assinatura.plano.value,
        status=assinatura.status.value,
        cep=assinatura.cep,
        cupom=assinatura.cupom,
        proxima_entrega=assinatura.proxima_entrega,
        status_entrega=assinatura.status_entrega.value,
    )


def _para_entidade(model: AssinaturaModel) -> Assinatura:
    return Assinatura(
        id=model.id,
        usuario_id=model.usuario_id,
        pet=PetDoClube(model.pet),
        porte=Porte(model.porte) if model.porte else None,
        plano=CodigoPlano(model.plano),
        cep=model.cep,
        cupom=model.cupom,
        proxima_entrega=model.proxima_entrega,
        status=StatusAssinatura(model.status),
        status_entrega=StatusEntrega(model.status_entrega),
        criado_em=model.criado_em,
    )
