from sqlalchemy import select
from sqlalchemy.orm import Session

from ciclobox.contas.adapters.models import UsuarioModel
from ciclobox.contas.domain.usuario import Usuario


class SqlAlchemyUsuarioRepository:
    """Implementa `ciclobox.contas.ports.UsuarioRepository` com Postgres."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def salvar(self, usuario: Usuario) -> Usuario:
        model = UsuarioModel(
            id=usuario.id,
            nome=usuario.nome,
            email=usuario.email,
            senha_hash=usuario.senha_hash,
        )
        model = self._session.merge(model)
        self._session.flush()
        return _para_entidade(model)

    def buscar_por_email(self, email: str) -> Usuario | None:
        model = self._session.scalars(
            select(UsuarioModel).where(UsuarioModel.email == email)
        ).one_or_none()
        return _para_entidade(model) if model else None

    def buscar_por_id(self, usuario_id: int) -> Usuario | None:
        model = self._session.get(UsuarioModel, usuario_id)
        return _para_entidade(model) if model else None


def _para_entidade(model: UsuarioModel) -> Usuario:
    return Usuario(id=model.id, nome=model.nome, email=model.email, senha_hash=model.senha_hash)
