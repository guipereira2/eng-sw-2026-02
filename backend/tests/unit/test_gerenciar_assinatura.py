from datetime import date

import pytest

from ciclobox.assinaturas.domain.assinatura import Assinatura, StatusAssinatura
from ciclobox.assinaturas.domain.pet import PetDoClube, Porte
from ciclobox.assinaturas.domain.plano import CodigoPlano
from ciclobox.shared.erros import RegraDeNegocioError

HOJE = date(2026, 11, 24)


def assinatura(
    status: StatusAssinatura = StatusAssinatura.ATIVA,
    proxima_entrega: date | None = date(2026, 12, 24),
) -> Assinatura:
    return Assinatura(
        usuario_id=42,
        pet=PetDoClube.CAO,
        porte=Porte.MEDIO,
        plano=CodigoPlano.TRIMESTRAL,
        cep="37500000",
        cupom=None,
        proxima_entrega=proxima_entrega,
        status=status,
    )


# HU07: pausar e retomar


def test_pausar_ativa_fica_pausada_sem_mudar_a_data():
    a = assinatura()

    a.pausar()

    assert a.status is StatusAssinatura.PAUSADA
    assert a.proxima_entrega == date(2026, 12, 24)


@pytest.mark.parametrize("status", [StatusAssinatura.PAUSADA, StatusAssinatura.CANCELADA])
def test_so_pausa_assinatura_ativa(status: StatusAssinatura):
    a = assinatura(status)

    with pytest.raises(RegraDeNegocioError, match="Só é possível pausar uma assinatura ativa"):
        a.pausar()

    assert a.status is status


def test_retomar_antes_da_data_mantem_a_proxima_entrega():
    a = assinatura(StatusAssinatura.PAUSADA, proxima_entrega=date(2026, 12, 24))

    a.retomar(HOJE)

    assert a.status is StatusAssinatura.ATIVA
    assert a.proxima_entrega == date(2026, 12, 24)


def test_retomar_no_dia_da_entrega_mantem_a_data():
    a = assinatura(StatusAssinatura.PAUSADA, proxima_entrega=HOJE)

    a.retomar(HOJE)

    assert a.proxima_entrega == HOJE


def test_retomar_depois_da_data_passa_a_entrega_para_daqui_a_um_mes():
    a = assinatura(StatusAssinatura.PAUSADA, proxima_entrega=date(2026, 10, 24))

    a.retomar(HOJE)

    assert a.status is StatusAssinatura.ATIVA
    assert a.proxima_entrega == date(2026, 12, 24)


@pytest.mark.parametrize("status", [StatusAssinatura.ATIVA, StatusAssinatura.CANCELADA])
def test_so_retoma_assinatura_pausada(status: StatusAssinatura):
    a = assinatura(status)

    with pytest.raises(RegraDeNegocioError, match="Só é possível retomar uma assinatura pausada"):
        a.retomar(HOJE)

    assert a.status is status


# HU08: pular a próxima caixa


def test_pular_ativa_avanca_a_entrega_um_mes():
    a = assinatura(proxima_entrega=date(2026, 12, 24))

    a.pular_caixa()

    assert a.status is StatusAssinatura.ATIVA
    assert a.proxima_entrega == date(2027, 1, 24)


def test_pular_no_fim_do_mes_usa_o_ultimo_dia_do_mes_seguinte():
    a = assinatura(proxima_entrega=date(2027, 1, 31))

    a.pular_caixa()

    assert a.proxima_entrega == date(2027, 2, 28)


@pytest.mark.parametrize("status", [StatusAssinatura.PAUSADA, StatusAssinatura.CANCELADA])
def test_so_pula_caixa_de_assinatura_ativa(status: StatusAssinatura):
    a = assinatura(status)

    with pytest.raises(
        RegraDeNegocioError, match="Só é possível pular a caixa de uma assinatura ativa"
    ):
        a.pular_caixa()

    assert a.proxima_entrega == date(2026, 12, 24)
