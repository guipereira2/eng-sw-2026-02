from datetime import date

import pytest

from ciclobox.pedidos.domain.compra_programada import CompraProgramada, StatusCompraProgramada
from ciclobox.shared.erros import RegraDeNegocioError

ATIVA = StatusCompraProgramada.ATIVA
PAUSADA = StatusCompraProgramada.PAUSADA
CANCELADA = StatusCompraProgramada.CANCELADA
HOJE = date(2026, 12, 1)


def compra(
    status: StatusCompraProgramada = ATIVA, proxima_entrega: date = date(2026, 12, 30)
) -> CompraProgramada:
    return CompraProgramada(
        id=1,
        usuario_id=5,
        produto_id=1,
        pedido_origem_id=10,
        nome_produto="Ração cães adultos 10 kg",
        quantidade=1,
        frequencia_dias=30,
        proxima_entrega=proxima_entrega,
        status=status,
    )


def test_pausar_ativa():
    c = compra()

    c.pausar()

    assert c.status is PAUSADA
    assert c.proxima_entrega == date(2026, 12, 30)


@pytest.mark.parametrize("status", [PAUSADA, CANCELADA])
def test_so_pausa_ativa(status: StatusCompraProgramada):
    with pytest.raises(RegraDeNegocioError, match="pausar"):
        compra(status).pausar()


def test_retomar_mantem_entrega_que_ainda_nao_venceu():
    c = compra(PAUSADA, proxima_entrega=date(2026, 12, 30))

    c.retomar(HOJE)

    assert c.status is ATIVA
    assert c.proxima_entrega == date(2026, 12, 30)


def test_retomar_mantem_entrega_que_vence_hoje():
    c = compra(PAUSADA, proxima_entrega=HOJE)

    c.retomar(HOJE)

    assert c.proxima_entrega == HOJE


def test_retomar_com_entrega_vencida_recalcula_a_partir_de_hoje():
    c = compra(PAUSADA, proxima_entrega=date(2026, 11, 20))

    c.retomar(HOJE)

    assert c.status is ATIVA
    assert c.proxima_entrega == date(2026, 12, 31)


@pytest.mark.parametrize("status", [ATIVA, CANCELADA])
def test_so_retoma_pausada(status: StatusCompraProgramada):
    with pytest.raises(RegraDeNegocioError, match="retomar"):
        compra(status).retomar(HOJE)


def test_pular_soma_a_frequencia_na_proxima_entrega():
    c = compra(proxima_entrega=date(2026, 12, 30))

    c.pular()

    assert c.status is ATIVA
    assert c.proxima_entrega == date(2027, 1, 29)


@pytest.mark.parametrize("status", [PAUSADA, CANCELADA])
def test_so_pula_ativa(status: StatusCompraProgramada):
    c = compra(status)

    with pytest.raises(RegraDeNegocioError, match="pular"):
        c.pular()
    assert c.proxima_entrega == date(2026, 12, 30)


@pytest.mark.parametrize("status", [ATIVA, PAUSADA])
def test_cancelar_ativa_ou_pausada(status: StatusCompraProgramada):
    c = compra(status)

    c.cancelar()

    assert c.status is CANCELADA


def test_cancelada_nao_cancela_de_novo():
    with pytest.raises(RegraDeNegocioError, match="já foi cancelada"):
        compra(CANCELADA).cancelar()
