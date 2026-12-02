from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal

import pytest

from ciclobox.assinaturas.application.assinar import assinar
from ciclobox.assinaturas.domain.assinatura import (
    AcaoHistorico,
    Assinatura,
    FormaPagamento,
    RegistroHistorico,
    StatusAssinatura,
    StatusEntrega,
    somar_um_mes,
)
from ciclobox.assinaturas.domain.pet import PetDoClube, Porte
from ciclobox.assinaturas.domain.plano import CodigoPlano
from ciclobox.shared.erros import DadoInvalidoError, RegraDeNegocioError

HOJE = date(2026, 11, 24)


@pytest.mark.parametrize(
    ("data", "esperado"),
    [
        (date(2026, 11, 24), date(2026, 12, 24)),
        (date(2026, 12, 15), date(2027, 1, 15)),
        (date(2027, 1, 31), date(2027, 2, 28)),
        (date(2028, 1, 31), date(2028, 2, 29)),
        (date(2026, 3, 31), date(2026, 4, 30)),
    ],
)
def test_somar_um_mes(data: date, esperado: date):
    assert somar_um_mes(data) == esperado


def test_assinatura_nasce_ativa_com_a_caixa_paga_e_entrega_daqui_a_um_mes():
    assinatura = Assinatura.criar(
        42, PetDoClube.CAO, Porte.MEDIO, CodigoPlano.TRIMESTRAL, "37500000", "PRIMEIRA10", HOJE
    )

    assert assinatura.status == StatusAssinatura.ATIVA
    assert assinatura.status_entrega == StatusEntrega.PAGO
    assert assinatura.proxima_entrega == date(2026, 12, 24)
    assert assinatura.valor_por_caixa == Decimal("84.90")
    assert assinatura.cupom == "PRIMEIRA10"


def test_gato_nao_guarda_porte_e_cupom_fica_padronizado():
    assinatura = Assinatura.criar(
        42, PetDoClube.GATO, Porte.GRANDE, CodigoPlano.MENSAL, "37500000", " primeira10 ", HOJE
    )

    assert assinatura.porte is None
    assert assinatura.cupom == "PRIMEIRA10"


class AssinaturasEmMemoria:
    """Repositório falso, para testar o caso de uso sem banco."""

    def __init__(self) -> None:
        self.salvas: list[Assinatura] = []

    def salvar(self, assinatura: Assinatura) -> Assinatura:
        salva = replace(assinatura, id=len(self.salvas) + 1)
        self.salvas.append(salva)
        return salva

    def buscar_ativa_do_usuario(self, usuario_id: int) -> Assinatura | None:
        for assinatura in self.salvas:
            if (
                assinatura.usuario_id == usuario_id
                and assinatura.status != StatusAssinatura.CANCELADA
            ):
                return assinatura
        return None

    def buscar_ultima_do_usuario(self, usuario_id: int) -> Assinatura | None:
        do_usuario = [a for a in self.salvas if a.usuario_id == usuario_id]
        return do_usuario[-1] if do_usuario else None


class PagamentosFalso:
    def __init__(self) -> None:
        self.cobrancas: list[tuple[int, int, FormaPagamento, Decimal]] = []

    def registrar_pagamento(
        self, usuario_id: int, assinatura_id: int, forma: FormaPagamento, valor: Decimal
    ) -> None:
        self.cobrancas.append((usuario_id, assinatura_id, forma, valor))


class HistoricoEmMemoria:
    def __init__(self) -> None:
        self.registros: list[tuple[int, AcaoHistorico]] = []

    def registrar(self, assinatura_id: int, acao: AcaoHistorico) -> None:
        self.registros.append((assinatura_id, acao))

    def listar(self, assinatura_id: int) -> list[RegistroHistorico]:
        return [
            RegistroHistorico(acao, datetime(2026, 11, 24, 10, 30, tzinfo=UTC))
            for id_, acao in self.registros
            if id_ == assinatura_id
        ]


def assinar_cao_medio_trimestral(
    assinaturas: AssinaturasEmMemoria,
    pagamentos: PagamentosFalso,
    cupom: str | None,
    historico: HistoricoEmMemoria | None = None,
) -> Assinatura:
    return assinar(
        usuario_id=42,
        pet=PetDoClube.CAO,
        porte=Porte.MEDIO,
        plano=CodigoPlano.TRIMESTRAL,
        cupom=cupom,
        cep="37500000",
        forma_pagamento=FormaPagamento.CARTAO,
        hoje=HOJE,
        assinaturas=assinaturas,
        pagamentos=pagamentos,
        historico=historico if historico is not None else HistoricoEmMemoria(),
    )


def test_assinar_registra_no_historico():
    historico = HistoricoEmMemoria()

    assinatura = assinar_cao_medio_trimestral(
        AssinaturasEmMemoria(), PagamentosFalso(), None, historico
    )

    assert historico.registros == [(assinatura.id, AcaoHistorico.ASSINOU)]


def test_assinar_salva_e_cobra_o_total_da_simulacao():
    assinaturas, pagamentos = AssinaturasEmMemoria(), PagamentosFalso()

    assinatura = assinar_cao_medio_trimestral(assinaturas, pagamentos, cupom="PRIMEIRA10")

    assert assinatura.id == 1
    assert pagamentos.cobrancas == [(42, 1, FormaPagamento.CARTAO, Decimal("275.91"))]


def test_nao_deixa_assinar_duas_vezes():
    assinaturas, pagamentos = AssinaturasEmMemoria(), PagamentosFalso()
    assinar_cao_medio_trimestral(assinaturas, pagamentos, cupom=None)

    with pytest.raises(RegraDeNegocioError, match="Você já tem uma assinatura"):
        assinar_cao_medio_trimestral(assinaturas, pagamentos, cupom=None)

    assert len(assinaturas.salvas) == 1
    assert len(pagamentos.cobrancas) == 1


def test_pode_assinar_de_novo_depois_de_cancelar():
    assinaturas, pagamentos = AssinaturasEmMemoria(), PagamentosFalso()
    primeira = assinar_cao_medio_trimestral(assinaturas, pagamentos, cupom=None)
    assinaturas.salvas[0] = replace(primeira, status=StatusAssinatura.CANCELADA)

    segunda = assinar_cao_medio_trimestral(assinaturas, pagamentos, cupom=None)

    assert segunda.id == 2


def test_cupom_inexistente_nao_salva_nem_cobra():
    assinaturas, pagamentos = AssinaturasEmMemoria(), PagamentosFalso()

    with pytest.raises(DadoInvalidoError, match="Cupom não encontrado"):
        assinar_cao_medio_trimestral(assinaturas, pagamentos, cupom="QUALQUER")

    assert assinaturas.salvas == []
    assert pagamentos.cobrancas == []


def test_entrega_da_caixa_avanca_um_passo_por_vez_ate_entregue():
    assinatura = Assinatura.criar(
        42, PetDoClube.GATO, None, CodigoPlano.MENSAL, "37500000", None, HOJE
    )
    vistos = []

    for _ in range(3):
        assinatura.avancar_entrega()
        vistos.append(assinatura.status_entrega)

    assert vistos == [StatusEntrega.SEPARANDO, StatusEntrega.ENVIADO, StatusEntrega.ENTREGUE]

    with pytest.raises(RegraDeNegocioError, match="A caixa já foi entregue"):
        assinatura.avancar_entrega()
