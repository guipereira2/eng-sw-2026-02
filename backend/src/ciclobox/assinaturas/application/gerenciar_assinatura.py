"""Ações do assinante sobre a própria assinatura (HU07 e HU08).

Todas agem sobre a assinatura não cancelada do usuário. Sem ela, `buscar_minha_assinatura`
responde 404.
"""

from datetime import date

from ciclobox.assinaturas.application.buscar_minha_assinatura import buscar_minha_assinatura
from ciclobox.assinaturas.domain.assinatura import Assinatura
from ciclobox.assinaturas.ports import AssinaturaRepository


def pausar_assinatura(usuario_id: int, assinaturas: AssinaturaRepository) -> Assinatura:
    """HU07."""
    assinatura = buscar_minha_assinatura(usuario_id, assinaturas)
    assinatura.pausar()
    return assinaturas.salvar(assinatura)


def retomar_assinatura(
    usuario_id: int, hoje: date, assinaturas: AssinaturaRepository
) -> Assinatura:
    """HU07."""
    assinatura = buscar_minha_assinatura(usuario_id, assinaturas)
    assinatura.retomar(hoje)
    return assinaturas.salvar(assinatura)


def pular_caixa(usuario_id: int, assinaturas: AssinaturaRepository) -> Assinatura:
    """HU08."""
    assinatura = buscar_minha_assinatura(usuario_id, assinaturas)
    assinatura.pular_caixa()
    return assinaturas.salvar(assinatura)
