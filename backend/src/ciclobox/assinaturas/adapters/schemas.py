"""Formato do JSON de entrada e saída das rotas de assinaturas (ver docs/backlog.md)."""

from decimal import Decimal

from pydantic import BaseModel

from ciclobox.assinaturas.domain.plano import CodigoPlano
from ciclobox.assinaturas.domain.simulacao import PetDoClube, Porte


class PlanoResposta(BaseModel):
    codigo: str
    nome: str
    preco_caixa: Decimal
    caixas_por_cobranca: int
    frete_gratis: bool


class SimulacaoEntrada(BaseModel):
    pet: PetDoClube
    porte: Porte | None = None
    plano: CodigoPlano
    cupom: str | None = None


class SimulacaoResposta(BaseModel):
    valor_por_caixa: Decimal
    caixas_por_cobranca: int
    subtotal: Decimal
    frete: Decimal
    desconto_cupom: Decimal
    total: Decimal
