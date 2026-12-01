from ciclobox.assinaturas.domain.assinatura import Assinatura
from ciclobox.assinaturas.ports import AssinaturaRepository
from ciclobox.shared.erros import NaoEncontradoError


def buscar_minha_assinatura(usuario_id: int, assinaturas: AssinaturaRepository) -> Assinatura:
    """HU06. A assinatura não cancelada do cliente."""
    assinatura = assinaturas.buscar_ativa_do_usuario(usuario_id)
    if assinatura is None:
        raise NaoEncontradoError("Você não tem uma assinatura")
    return assinatura
