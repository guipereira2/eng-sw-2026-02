from datetime import date

from ciclobox.assinaturas.domain.assinatura import AcaoHistorico, Assinatura, FormaPagamento
from ciclobox.assinaturas.domain.pet import PetDoClube, Porte
from ciclobox.assinaturas.domain.plano import CodigoPlano
from ciclobox.assinaturas.domain.simulacao import simular_assinatura
from ciclobox.assinaturas.ports import (
    AssinaturaRepository,
    HistoricoAssinaturaRepository,
    PagamentosPort,
)
from ciclobox.shared.erros import RegraDeNegocioError


def assinar(
    *,
    usuario_id: int,
    pet: PetDoClube,
    porte: Porte | None,
    plano: CodigoPlano,
    cupom: str | None,
    cep: str,
    forma_pagamento: FormaPagamento,
    hoje: date,
    assinaturas: AssinaturaRepository,
    pagamentos: PagamentosPort,
    historico: HistoricoAssinaturaRepository,
) -> Assinatura:
    """HU06. Cria a assinatura e cobra o valor calculado na simulação (HU05)."""
    simulacao = simular_assinatura(pet, porte, plano, cupom)

    if assinaturas.buscar_ativa_do_usuario(usuario_id) is not None:
        raise RegraDeNegocioError("Você já tem uma assinatura")

    assinatura = Assinatura.criar(usuario_id, pet, porte, plano, cep, cupom, hoje)
    assinatura = assinaturas.salvar(assinatura)
    assert assinatura.id is not None  # noqa: S101 - o repositório sempre devolve com id

    pagamentos.registrar_pagamento(usuario_id, assinatura.id, forma_pagamento, simulacao.total)
    historico.registrar(assinatura.id, AcaoHistorico.ASSINOU)
    return assinatura
