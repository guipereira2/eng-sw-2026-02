from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum

from ciclobox.assinaturas.domain.plano import PLANOS, CodigoPlano
from ciclobox.shared.dinheiro import arredondar
from ciclobox.shared.erros import DadoInvalidoError


class PetDoClube(StrEnum):
    CAO = "cao"
    GATO = "gato"


class Porte(StrEnum):
    PEQUENO = "pequeno"
    MEDIO = "medio"
    GRANDE = "grande"


ADICIONAL_POR_PORTE: dict[Porte, Decimal] = {
    Porte.PEQUENO: Decimal("0.00"),
    Porte.MEDIO: Decimal("5.00"),
    Porte.GRANDE: Decimal("10.00"),
}
FRETE_POR_CAIXA = Decimal("9.90")
CUPOM_PRIMEIRA_CAIXA = "PRIMEIRA10"
DESCONTO_DO_CUPOM = Decimal("0.10")
ZERO = Decimal("0.00")


@dataclass(frozen=True)
class Simulacao:
    valor_por_caixa: Decimal
    caixas_por_cobranca: int
    subtotal: Decimal
    frete: Decimal
    desconto_cupom: Decimal
    total: Decimal


def simular_assinatura(
    pet: PetDoClube, porte: Porte | None, codigo_plano: CodigoPlano, cupom: str | None
) -> Simulacao:
    """Calcula o valor da assinatura antes de assinar (HU05).

    1. Valor por caixa: preço do plano + adicional de porte (só para cão).
    2. Subtotal: valor por caixa x caixas por cobrança.
    3. Frete: R$ 9,90 por caixa, grátis no plano que tem frete grátis.
    4. Cupom PRIMEIRA10: 10% de uma caixa.
    5. Total: subtotal - desconto do cupom + frete.

    Cada valor é arredondado logo depois da conta.
    """
    if pet == PetDoClube.CAO and porte is None:
        raise DadoInvalidoError("Informe o porte do cão")

    codigo_cupom = (cupom or "").strip().upper()
    if codigo_cupom and codigo_cupom != CUPOM_PRIMEIRA_CAIXA:
        raise DadoInvalidoError("Cupom não encontrado")

    plano = PLANOS[codigo_plano]
    adicional = ADICIONAL_POR_PORTE[porte] if pet == PetDoClube.CAO and porte else ZERO

    valor_por_caixa = arredondar(plano.preco_caixa + adicional)
    subtotal = arredondar(valor_por_caixa * plano.caixas_por_cobranca)
    frete = ZERO if plano.frete_gratis else arredondar(FRETE_POR_CAIXA * plano.caixas_por_cobranca)
    desconto_cupom = arredondar(valor_por_caixa * DESCONTO_DO_CUPOM) if codigo_cupom else ZERO

    return Simulacao(
        valor_por_caixa=valor_por_caixa,
        caixas_por_cobranca=plano.caixas_por_cobranca,
        subtotal=subtotal,
        frete=frete,
        desconto_cupom=desconto_cupom,
        total=arredondar(subtotal - desconto_cupom + frete),
    )
