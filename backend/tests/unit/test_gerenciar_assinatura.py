from datetime import date
from decimal import Decimal

import pytest

from ciclobox.assinaturas.domain.assinatura import Assinatura, StatusAssinatura, StatusEntrega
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


# HU09: trocar de plano


@pytest.mark.parametrize("status", [StatusAssinatura.ATIVA, StatusAssinatura.PAUSADA])
def test_trocar_plano_muda_so_o_plano_e_o_valor(status: StatusAssinatura):
    a = assinatura(status)

    a.trocar_plano(CodigoPlano.ANUAL)

    assert a.plano is CodigoPlano.ANUAL
    assert a.valor_por_caixa == Decimal("74.90")
    assert (a.status, a.proxima_entrega) == (status, date(2026, 12, 24))


def test_trocar_para_o_mesmo_plano_e_recusado():
    a = assinatura()

    with pytest.raises(RegraDeNegocioError, match="A assinatura já está nesse plano"):
        a.trocar_plano(CodigoPlano.TRIMESTRAL)


def test_assinatura_cancelada_nao_troca_de_plano():
    a = assinatura(StatusAssinatura.CANCELADA)

    with pytest.raises(RegraDeNegocioError, match="cancelada"):
        a.trocar_plano(CodigoPlano.ANUAL)

    assert a.plano is CodigoPlano.TRIMESTRAL


# HU10: cancelar


@pytest.mark.parametrize("status", [StatusAssinatura.ATIVA, StatusAssinatura.PAUSADA])
def test_cancelar_tira_a_proxima_entrega_e_mantem_a_caixa_atual(status: StatusAssinatura):
    a = assinatura(status)
    a.status_entrega = StatusEntrega.ENVIADO

    a.cancelar()

    assert a.status is StatusAssinatura.CANCELADA
    assert a.proxima_entrega is None
    assert a.status_entrega is StatusEntrega.ENVIADO


def test_cancelar_de_novo_e_recusado():
    a = assinatura(StatusAssinatura.CANCELADA, proxima_entrega=None)

    with pytest.raises(RegraDeNegocioError, match="A assinatura já está cancelada"):
        a.cancelar()
