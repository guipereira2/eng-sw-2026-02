"""Ligações de assinaturas com outros módulos, sempre pela fachada deles."""

from decimal import Decimal

from ciclobox.assinaturas.domain.assinatura import FormaPagamento


class PagamentosProvisorio:
    """Implementa `ciclobox.assinaturas.ports.PagamentosPort` enquanto a HU19 não existe.

    PROVISÓRIO: não grava nada, a cobrança é só simulada. Quando a HU19 publicar
    `pagamentos.facade.registrar_pagamento`, trocar por uma classe que chame a fachada,
    com `origem="assinatura"`.
    """

    def registrar_pagamento(
        self, usuario_id: int, assinatura_id: int, forma: FormaPagamento, valor: Decimal
    ) -> None:
        return None
