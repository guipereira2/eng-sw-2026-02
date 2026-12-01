"""O que outros módulos podem pedir a `assinaturas`."""

from sqlalchemy.orm import Session

from ciclobox.assinaturas.adapters.assinatura_repository import SqlAlchemyAssinaturaRepository


def eh_membro(session: Session, usuario_id: int) -> bool:
    """Membro do Clube é quem tem uma assinatura não cancelada (ativa ou pausada)."""
    return SqlAlchemyAssinaturaRepository(session).buscar_ativa_do_usuario(usuario_id) is not None
