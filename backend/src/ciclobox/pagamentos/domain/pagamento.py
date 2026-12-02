from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import StrEnum

from ciclobox.shared.erros import DadoInvalidoError


class OrigemPagamento(StrEnum):
    PEDIDO = "pedido"
    ASSINATURA = "assinatura"


class FormaPagamento(StrEnum):
    PIX = "pix"
    CARTAO = "cartao"
    BOLETO = "boleto"


def validar_valor(valor: Decimal) -> None:
    if valor <= 0:
        raise DadoInvalidoError("O valor do pagamento precisa ser maior que zero")


@dataclass
class Pagamento:
    """HU19. Uma cobrança aprovada pelo gateway, ligada ao pedido ou à assinatura que a gerou."""

    usuario_id: int
    origem: OrigemPagamento
    origem_id: int
    forma: FormaPagamento
    valor: Decimal
    codigo_autorizacao: str
    id: int | None = None
    criado_em: datetime | None = None
    """Preenchido pelo banco ao salvar."""

    def __post_init__(self) -> None:
        validar_valor(self.valor)
