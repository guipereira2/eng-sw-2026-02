"""Ações do assinante sobre a própria assinatura (HU07 a HU11).

As ações agem sobre a assinatura não cancelada do usuário. Sem ela, `buscar_minha_assinatura`
responde 404. Cada ação que muda a assinatura fica registrada no histórico (HU11), que é o da
assinatura mais recente, mesmo cancelada.
"""

from datetime import date

from ciclobox.assinaturas.application.buscar_minha_assinatura import buscar_minha_assinatura
from ciclobox.assinaturas.domain.assinatura import AcaoHistorico, Assinatura, RegistroHistorico
from ciclobox.assinaturas.domain.plano import CodigoPlano
from ciclobox.assinaturas.ports import AssinaturaRepository, HistoricoAssinaturaRepository
from ciclobox.shared.erros import NaoEncontradoError


def _salvar_e_registrar(
    assinatura: Assinatura,
    acao: AcaoHistorico,
    assinaturas: AssinaturaRepository,
    historico: HistoricoAssinaturaRepository,
) -> Assinatura:
    salva = assinaturas.salvar(assinatura)
    assert salva.id is not None  # noqa: S101 - o repositório sempre devolve com id
    historico.registrar(salva.id, acao)
    return salva


def pausar_assinatura(
    usuario_id: int, assinaturas: AssinaturaRepository, historico: HistoricoAssinaturaRepository
) -> Assinatura:
    """HU07."""
    assinatura = buscar_minha_assinatura(usuario_id, assinaturas)
    assinatura.pausar()
    return _salvar_e_registrar(assinatura, AcaoHistorico.PAUSOU, assinaturas, historico)


def retomar_assinatura(
    usuario_id: int,
    hoje: date,
    assinaturas: AssinaturaRepository,
    historico: HistoricoAssinaturaRepository,
) -> Assinatura:
    """HU07."""
    assinatura = buscar_minha_assinatura(usuario_id, assinaturas)
    assinatura.retomar(hoje)
    return _salvar_e_registrar(assinatura, AcaoHistorico.RETOMOU, assinaturas, historico)


def pular_caixa(
    usuario_id: int, assinaturas: AssinaturaRepository, historico: HistoricoAssinaturaRepository
) -> Assinatura:
    """HU08."""
    assinatura = buscar_minha_assinatura(usuario_id, assinaturas)
    assinatura.pular_caixa()
    return _salvar_e_registrar(assinatura, AcaoHistorico.PULOU_CAIXA, assinaturas, historico)


def trocar_plano(
    usuario_id: int,
    novo_plano: CodigoPlano,
    assinaturas: AssinaturaRepository,
    historico: HistoricoAssinaturaRepository,
) -> Assinatura:
    """HU09."""
    assinatura = buscar_minha_assinatura(usuario_id, assinaturas)
    assinatura.trocar_plano(novo_plano)
    return _salvar_e_registrar(assinatura, AcaoHistorico.TROCOU_PLANO, assinaturas, historico)


def cancelar_assinatura(
    usuario_id: int, assinaturas: AssinaturaRepository, historico: HistoricoAssinaturaRepository
) -> Assinatura:
    """HU10. Depois disso, a assinatura não é mais "a minha": o cliente pode assinar de novo."""
    assinatura = buscar_minha_assinatura(usuario_id, assinaturas)
    assinatura.cancelar()
    return _salvar_e_registrar(assinatura, AcaoHistorico.CANCELOU, assinaturas, historico)


def listar_historico(
    usuario_id: int, assinaturas: AssinaturaRepository, historico: HistoricoAssinaturaRepository
) -> list[RegistroHistorico]:
    """HU11. O histórico da assinatura mais recente do usuário, mesmo cancelada.

    Assim o "cancelou" aparece depois de cancelar. Quem assina de novo começa um histórico novo.
    """
    assinatura = assinaturas.buscar_ultima_do_usuario(usuario_id)
    if assinatura is None or assinatura.id is None:
        raise NaoEncontradoError("Você não tem uma assinatura")
    return historico.listar(assinatura.id)
