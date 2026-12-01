from ciclobox.assinaturas.application.buscar_minha_assinatura import buscar_minha_assinatura
from ciclobox.assinaturas.domain.assinatura import Assinatura
from ciclobox.assinaturas.ports import AssinaturaRepository


def avancar_entrega(usuario_id: int, assinaturas: AssinaturaRepository) -> Assinatura:
    """HU15. Avança o status da caixa atual do Clube, para simular a entrega."""
    assinatura = buscar_minha_assinatura(usuario_id, assinaturas)
    assinatura.avancar_entrega()
    return assinaturas.salvar(assinatura)
