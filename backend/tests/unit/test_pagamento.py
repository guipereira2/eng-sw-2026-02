from decimal import Decimal

import pytest

from ciclobox.pagamentos.application.registrar_pagamento import registrar_pagamento
from ciclobox.pagamentos.domain.pagamento import FormaPagamento, OrigemPagamento, Pagamento
from ciclobox.shared.erros import DadoInvalidoError


class GatewayFalso:
    def __init__(self) -> None:
        self.cobrancas: list[tuple[FormaPagamento, Decimal]] = []

    def autorizar(self, forma: FormaPagamento, valor: Decimal) -> str:
        self.cobrancas.append((forma, valor))
        return "AUT-123"


class RepositorioEmMemoria:
    def __init__(self) -> None:
        self.salvos: list[Pagamento] = []

    def salvar(self, pagamento: Pagamento) -> Pagamento:
        pagamento.id = len(self.salvos) + 1
        self.salvos.append(pagamento)
        return pagamento


def registrar(valor: Decimal, gateway: GatewayFalso, repositorio: RepositorioEmMemoria):
    return registrar_pagamento(
        usuario_id=5,
        origem=OrigemPagamento.PEDIDO,
        origem_id=10,
        forma=FormaPagamento.PIX,
        valor=valor,
        gateway=gateway,
        pagamentos=repositorio,
    )


def test_cobra_no_gateway_e_grava_com_o_codigo_de_autorizacao():
    gateway, repositorio = GatewayFalso(), RepositorioEmMemoria()

    pagamento = registrar(Decimal("198.18"), gateway, repositorio)

    assert gateway.cobrancas == [(FormaPagamento.PIX, Decimal("198.18"))]
    assert repositorio.salvos == [pagamento]
    assert pagamento.codigo_autorizacao == "AUT-123"
    assert (pagamento.origem, pagamento.origem_id, pagamento.usuario_id) == (
        OrigemPagamento.PEDIDO,
        10,
        5,
    )


@pytest.mark.parametrize("valor", [Decimal("0"), Decimal("-1.00")])
def test_valor_sem_ser_positivo_nao_chega_ao_gateway(valor: Decimal):
    gateway, repositorio = GatewayFalso(), RepositorioEmMemoria()

    with pytest.raises(DadoInvalidoError, match="maior que zero"):
        registrar(valor, gateway, repositorio)
    assert gateway.cobrancas == []
    assert repositorio.salvos == []
