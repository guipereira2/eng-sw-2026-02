from decimal import Decimal
from uuid import uuid4

from ciclobox.pagamentos.domain.pagamento import FormaPagamento


class GatewaySimulado:
    """Implementa `ciclobox.pagamentos.ports.GatewayDePagamento`. Sempre aprova (HU19)."""

    def autorizar(self, forma: FormaPagamento, valor: Decimal) -> str:
        return f"SIM-{uuid4().hex[:12].upper()}"
