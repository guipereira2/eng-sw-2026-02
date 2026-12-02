"""Formato do JSON de entrada e saída das rotas de assinaturas (ver docs/backlog.md)."""

from datetime import date
from decimal import Decimal
from typing import Annotated, Self

from pydantic import BaseModel, Field, StringConstraints, model_validator

from ciclobox.assinaturas.domain.assinatura import Assinatura, FormaPagamento
from ciclobox.assinaturas.domain.pet import PetDoClube, Porte
from ciclobox.assinaturas.domain.plano import CodigoPlano

# Simples de propósito: algo@algo.algo, sem espaço (o mesmo formato do cadastro).
FORMATO_EMAIL = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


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


class PagamentoEntrada(BaseModel):
    forma: FormaPagamento
    numero_cartao: str | None = Field(default=None, pattern=r"^\d{16}$")

    @model_validator(mode="after")
    def cartao_precisa_do_numero(self) -> Self:
        if self.forma == FormaPagamento.CARTAO and self.numero_cartao is None:
            raise ValueError("Informe o número do cartão")
        return self


class AssinaturaEntrada(SimulacaoEntrada):
    """Os dados da simulação mais os do cliente e do pagamento.

    Nome, e-mail e número do cartão só são conferidos, não são guardados.
    """

    nome: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
    email: Annotated[str, StringConstraints(strip_whitespace=True, pattern=FORMATO_EMAIL)]
    cep: str = Field(pattern=r"^\d{8}$", description="Só os 8 dígitos, sem traço")
    pagamento: PagamentoEntrada


class EntregaAtualResposta(BaseModel):
    status: str


class AssinaturaResposta(BaseModel):
    id: int
    status: str
    pet: str
    porte: str | None
    plano: str
    valor_por_caixa: Decimal
    proxima_entrega: date | None
    entrega_atual: EntregaAtualResposta

    @classmethod
    def de(cls, assinatura: Assinatura) -> "AssinaturaResposta":
        assert assinatura.id is not None  # noqa: S101 - já salva
        return cls(
            id=assinatura.id,
            status=assinatura.status.value,
            pet=assinatura.pet.value,
            porte=assinatura.porte.value if assinatura.porte else None,
            plano=assinatura.plano.value,
            valor_por_caixa=assinatura.valor_por_caixa,
            proxima_entrega=assinatura.proxima_entrega,
            entrega_atual=EntregaAtualResposta(status=assinatura.status_entrega.value),
        )
