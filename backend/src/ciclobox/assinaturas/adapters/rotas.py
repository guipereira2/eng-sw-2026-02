from fastapi import APIRouter

from ciclobox.assinaturas.adapters.schemas import (
    PlanoResposta,
    SimulacaoEntrada,
    SimulacaoResposta,
)
from ciclobox.assinaturas.domain.plano import PLANOS
from ciclobox.assinaturas.domain.simulacao import simular_assinatura

router = APIRouter(prefix="/api", tags=["assinaturas"])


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
