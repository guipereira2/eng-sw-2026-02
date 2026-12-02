from datetime import date

import pytest

from ciclobox.pedidos.domain.compra_programada import CompraProgramada, StatusCompraProgramada
from ciclobox.shared.erros import DadoInvalidoError, RegraDeNegocioError

HOJE = date(2026, 12, 1)


def compra(
    frequencia: int = 30,
    proxima_entrega: date = date(2026, 12, 30),
    status: StatusCompraProgramada = StatusCompraProgramada.ATIVA,
) -> CompraProgramada:
    return CompraProgramada(
        id=1,
        usuario_id=5,
        produto_id=1,
        pedido_origem_id=10,
        nome_produto="Ração cães adultos 10 kg",
        quantidade=1,
        frequencia_dias=frequencia,
        proxima_entrega=proxima_entrega,
        status=status,
    )


def test_aumentar_soma_a_diferenca():
    c = compra(frequencia=30, proxima_entrega=date(2026, 12, 30))

    c.trocar_frequencia(45, HOJE)

    assert c.frequencia_dias == 45
    assert c.proxima_entrega == date(2027, 1, 14)


def test_diminuir_subtrai_a_diferenca():
    c = compra(frequencia=60, proxima_entrega=date(2027, 1, 30))

    c.trocar_frequencia(30, HOJE)

    assert c.frequencia_dias == 30
    assert c.proxima_entrega == date(2026, 12, 31)


@pytest.mark.parametrize("proxima_entrega", [date(2026, 12, 10), date(2026, 12, 31)])
def test_diminuir_nunca_deixa_a_entrega_antes_de_amanha(proxima_entrega: date):
    c = compra(frequencia=60, proxima_entrega=proxima_entrega)

    c.trocar_frequencia(30, HOJE)

    assert c.proxima_entrega == date(2026, 12, 2)


def test_mesma_frequencia_nao_muda_nada():
    c = compra(frequencia=30, proxima_entrega=date(2026, 12, 30))

    c.trocar_frequencia(30, HOJE)

    assert c.frequencia_dias == 30
    assert c.proxima_entrega == date(2026, 12, 30)


def test_pausada_continua_pausada():
    c = compra(status=StatusCompraProgramada.PAUSADA)

    c.trocar_frequencia(45, HOJE)

    assert c.status is StatusCompraProgramada.PAUSADA
    assert c.frequencia_dias == 45


def test_cancelada_nao_troca_frequencia():
    c = compra(status=StatusCompraProgramada.CANCELADA)

    with pytest.raises(RegraDeNegocioError, match="cancelada"):
        c.trocar_frequencia(45, HOJE)
    assert c.frequencia_dias == 30


@pytest.mark.parametrize("frequencia", [0, 15, 31, 90])
def test_frequencia_fora_da_lista_e_invalida(frequencia: int):
    with pytest.raises(DadoInvalidoError, match="30, 45 ou 60"):
        compra().trocar_frequencia(frequencia, HOJE)
