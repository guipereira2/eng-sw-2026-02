from datetime import date

from fastapi import APIRouter, status
from sqlalchemy.orm import Session

from ciclobox.assinaturas.adapters.assinatura_repository import SqlAlchemyAssinaturaRepository
from ciclobox.assinaturas.adapters.historico_repository import (
    SqlAlchemyHistoricoAssinaturaRepository,
)
from ciclobox.assinaturas.adapters.integracoes import PagamentosViaFachada
from ciclobox.assinaturas.adapters.schemas import (
    AssinaturaEntrada,
    AssinaturaResposta,
    HistoricoResposta,
    PlanoResposta,
    SimulacaoEntrada,
    SimulacaoResposta,
    TrocarPlanoEntrada,
)
from ciclobox.assinaturas.application.assinar import assinar
from ciclobox.assinaturas.application.avancar_entrega import avancar_entrega
from ciclobox.assinaturas.application.buscar_minha_assinatura import buscar_minha_assinatura
from ciclobox.assinaturas.application.gerenciar_assinatura import (
    cancelar_assinatura,
    listar_historico,
    pausar_assinatura,
    pular_caixa,
    retomar_assinatura,
    trocar_plano,
)
from ciclobox.assinaturas.domain.plano import PLANOS
from ciclobox.assinaturas.domain.simulacao import simular_assinatura
from ciclobox.contas.facade import UsuarioLogado
from ciclobox.shared.database import Sessao

router = APIRouter(prefix="/api", tags=["assinaturas"])


def _repositorios(
    session: Session,
) -> tuple[SqlAlchemyAssinaturaRepository, SqlAlchemyHistoricoAssinaturaRepository]:
    return SqlAlchemyAssinaturaRepository(session), SqlAlchemyHistoricoAssinaturaRepository(session)


@router.get("/planos")
def listar_planos() -> list[PlanoResposta]:
    return [
        PlanoResposta(
            codigo=plano.codigo,
            nome=plano.nome,
            preco_caixa=plano.preco_caixa,
            caixas_por_cobranca=plano.caixas_por_cobranca,
            frete_gratis=plano.frete_gratis,
        )
        for plano in PLANOS.values()
    ]


@router.post("/assinaturas/simulacao")
def simular(corpo: SimulacaoEntrada) -> SimulacaoResposta:
    simulacao = simular_assinatura(corpo.pet, corpo.porte, corpo.plano, corpo.cupom)
    return SimulacaoResposta(
        valor_por_caixa=simulacao.valor_por_caixa,
        caixas_por_cobranca=simulacao.caixas_por_cobranca,
        subtotal=simulacao.subtotal,
        frete=simulacao.frete,
        desconto_cupom=simulacao.desconto_cupom,
        total=simulacao.total,
    )


@router.post("/assinaturas", status_code=status.HTTP_201_CREATED)
def criar_assinatura(
    corpo: AssinaturaEntrada, session: Sessao, usuario_id: UsuarioLogado
) -> AssinaturaResposta:
    assinatura = assinar(
        usuario_id=usuario_id,
        pet=corpo.pet,
        porte=corpo.porte,
        plano=corpo.plano,
        cupom=corpo.cupom,
        cep=corpo.cep,
        forma_pagamento=corpo.pagamento.forma,
        hoje=date.today(),
        assinaturas=SqlAlchemyAssinaturaRepository(session),
        pagamentos=PagamentosViaFachada(session),
        historico=SqlAlchemyHistoricoAssinaturaRepository(session),
    )
    return AssinaturaResposta.de(assinatura)


@router.get("/assinaturas/minha")
def ver_minha_assinatura(session: Sessao, usuario_id: UsuarioLogado) -> AssinaturaResposta:
    assinatura = buscar_minha_assinatura(usuario_id, SqlAlchemyAssinaturaRepository(session))
    return AssinaturaResposta.de(assinatura)


@router.post("/assinaturas/minha/avancar-entrega")
def avancar_entrega_da_caixa(session: Sessao, usuario_id: UsuarioLogado) -> AssinaturaResposta:
    assinatura = avancar_entrega(usuario_id, SqlAlchemyAssinaturaRepository(session))
    return AssinaturaResposta.de(assinatura)


@router.post("/assinaturas/minha/pausar")
def pausar(session: Sessao, usuario_id: UsuarioLogado) -> AssinaturaResposta:
    assinatura = pausar_assinatura(usuario_id, *_repositorios(session))
    return AssinaturaResposta.de(assinatura)


@router.post("/assinaturas/minha/retomar")
def retomar(session: Sessao, usuario_id: UsuarioLogado) -> AssinaturaResposta:
    assinatura = retomar_assinatura(usuario_id, date.today(), *_repositorios(session))
    return AssinaturaResposta.de(assinatura)


@router.post("/assinaturas/minha/pular")
def pular(session: Sessao, usuario_id: UsuarioLogado) -> AssinaturaResposta:
    assinatura = pular_caixa(usuario_id, *_repositorios(session))
    return AssinaturaResposta.de(assinatura)


@router.post("/assinaturas/minha/trocar-plano")
def trocar_de_plano(
    corpo: TrocarPlanoEntrada, session: Sessao, usuario_id: UsuarioLogado
) -> AssinaturaResposta:
    assinatura = trocar_plano(usuario_id, corpo.plano, *_repositorios(session))
    return AssinaturaResposta.de(assinatura)


@router.post("/assinaturas/minha/cancelar")
def cancelar(session: Sessao, usuario_id: UsuarioLogado) -> AssinaturaResposta:
    assinatura = cancelar_assinatura(usuario_id, *_repositorios(session))
    return AssinaturaResposta.de(assinatura)


@router.get("/assinaturas/minha/historico")
def ver_historico(session: Sessao, usuario_id: UsuarioLogado) -> list[HistoricoResposta]:
    registros = listar_historico(usuario_id, *_repositorios(session))
    return [HistoricoResposta.de(registro) for registro in registros]
