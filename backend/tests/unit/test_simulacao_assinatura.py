from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from ciclobox.assinaturas.domain.pet import PetDoClube, Porte
from ciclobox.assinaturas.domain.plano import CodigoPlano
from ciclobox.assinaturas.domain.simulacao import simular_assinatura
from ciclobox.main import create_app
from ciclobox.shared.erros import DadoInvalidoError


@pytest.mark.parametrize(
    ("plano", "porte", "valor_esperado"),
    [
        (CodigoPlano.MENSAL, Porte.PEQUENO, "89.90"),
        (CodigoPlano.MENSAL, Porte.MEDIO, "94.90"),
        (CodigoPlano.MENSAL, Porte.GRANDE, "99.90"),
        (CodigoPlano.TRIMESTRAL, Porte.PEQUENO, "79.90"),
        (CodigoPlano.ANUAL, Porte.GRANDE, "79.90"),
    ],
)
def test_valor_por_caixa_do_cao_soma_o_adicional_de_porte(
    plano: CodigoPlano, porte: Porte, valor_esperado: str
):
    simulacao = simular_assinatura(PetDoClube.CAO, porte, plano, cupom=None)

    assert simulacao.valor_por_caixa == Decimal(valor_esperado)


def test_gato_nao_paga_adicional_de_porte_mesmo_se_vier_porte():
    simulacao = simular_assinatura(PetDoClube.GATO, Porte.GRANDE, CodigoPlano.MENSAL, cupom=None)

    assert simulacao.valor_por_caixa == Decimal("89.90")


def test_gato_no_mensal_sem_cupom():
    simulacao = simular_assinatura(PetDoClube.GATO, None, CodigoPlano.MENSAL, cupom=None)

    assert simulacao.subtotal == Decimal("89.90")
    assert simulacao.frete == Decimal("9.90")
    assert simulacao.desconto_cupom == Decimal("0.00")
    assert simulacao.total == Decimal("99.80")


def test_exemplo_do_backlog_cao_medio_trimestral_com_cupom():
    simulacao = simular_assinatura(
        PetDoClube.CAO, Porte.MEDIO, CodigoPlano.TRIMESTRAL, cupom="PRIMEIRA10"
    )

    assert simulacao.valor_por_caixa == Decimal("84.90")
    assert simulacao.caixas_por_cobranca == 3
    assert simulacao.subtotal == Decimal("254.70")
    assert simulacao.frete == Decimal("29.70")
    assert simulacao.desconto_cupom == Decimal("8.49")
    assert simulacao.total == Decimal("275.91")


def test_anual_tem_frete_gratis_e_cupom_vale_uma_caixa_so():
    simulacao = simular_assinatura(PetDoClube.CAO, Porte.GRANDE, CodigoPlano.ANUAL, "PRIMEIRA10")

    assert simulacao.subtotal == Decimal("958.80")
    assert simulacao.frete == Decimal("0.00")
    assert simulacao.desconto_cupom == Decimal("7.99")
    assert simulacao.total == Decimal("950.81")


def test_cupom_aceita_letra_minuscula_e_espacos():
    simulacao = simular_assinatura(PetDoClube.GATO, None, CodigoPlano.MENSAL, " primeira10 ")

    assert simulacao.desconto_cupom == Decimal("8.99")


def test_cupom_vazio_e_o_mesmo_que_sem_cupom():
    simulacao = simular_assinatura(PetDoClube.GATO, None, CodigoPlano.MENSAL, cupom="")

    assert simulacao.desconto_cupom == Decimal("0.00")


def test_cupom_inexistente_nao_e_aceito():
    with pytest.raises(DadoInvalidoError, match="Cupom não encontrado"):
        simular_assinatura(PetDoClube.GATO, None, CodigoPlano.MENSAL, cupom="QUALQUER")


def test_cao_sem_porte_nao_e_aceito():
    with pytest.raises(DadoInvalidoError, match="porte"):
        simular_assinatura(PetDoClube.CAO, None, CodigoPlano.MENSAL, cupom=None)


def test_rota_devolve_a_simulacao_no_formato_do_backlog():
    corpo = {"pet": "cao", "porte": "medio", "plano": "trimestral", "cupom": "PRIMEIRA10"}

    response = TestClient(create_app()).post("/api/assinaturas/simulacao", json=corpo)

    assert response.status_code == 200
    assert response.json() == {
        "valor_por_caixa": "84.90",
        "caixas_por_cobranca": 3,
        "subtotal": "254.70",
        "frete": "29.70",
        "desconto_cupom": "8.49",
        "total": "275.91",
    }


def test_rota_responde_422_com_cupom_inexistente():
    corpo = {"pet": "gato", "plano": "mensal", "cupom": "QUALQUER"}

    response = TestClient(create_app()).post("/api/assinaturas/simulacao", json=corpo)

    assert response.status_code == 422
    assert response.json() == {"detail": "Cupom não encontrado"}


def test_rota_responde_422_com_plano_inexistente():
    corpo = {"pet": "gato", "plano": "semestral"}

    response = TestClient(create_app()).post("/api/assinaturas/simulacao", json=corpo)

    assert response.status_code == 422
