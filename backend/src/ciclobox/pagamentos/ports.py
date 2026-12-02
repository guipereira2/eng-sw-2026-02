from decimal import Decimal
from typing import Protocol

from ciclobox.pagamentos.domain.pagamento import FormaPagamento, Pagamento


class GatewayDePagamento(Protocol):
    def autorizar(self, forma: FormaPagamento, valor: Decimal) -> str:
        """Cobra o valor e devolve o código de autorização da transação."""
        ...


class PagamentoRepository(Protocol):
    def salvar(self, pagamento: Pagamento) -> Pagamento: ...
