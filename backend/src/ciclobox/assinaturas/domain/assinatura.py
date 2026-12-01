import calendar
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum

from ciclobox.assinaturas.domain.pet import PetDoClube, Porte
from ciclobox.assinaturas.domain.plano import CodigoPlano
from ciclobox.assinaturas.domain.simulacao import calcular_valor_por_caixa, ler_cupom
from ciclobox.shared.erros import RegraDeNegocioError


class StatusAssinatura(StrEnum):
    ATIVA = "ativa"
    PAUSADA = "pausada"
    CANCELADA = "cancelada"


class StatusEntrega(StrEnum):
    PAGO = "Pago"
    SEPARANDO = "Separando"
    ENVIADO = "Enviado"
    ENTREGUE = "Entregue"


SEQUENCIA_DE_ENTREGA = list(StatusEntrega)


class FormaPagamento(StrEnum):
    PIX = "pix"
    CARTAO = "cartao"


def somar_um_mes(data: date) -> date:
    """Mesmo dia no mês seguinte. Se o dia não existir (31/01 → fevereiro), usa o último dia."""
    ano = data.year + data.month // 12
    mes = data.month % 12 + 1
    ultimo_dia_do_mes = calendar.monthrange(ano, mes)[1]
    return date(ano, mes, min(data.day, ultimo_dia_do_mes))


@dataclass
class Assinatura:
    usuario_id: int
    pet: PetDoClube
    porte: Porte | None
    plano: CodigoPlano
    cep: str
    cupom: str | None
    proxima_entrega: date | None
    """Nulo quando a assinatura é cancelada."""
    status: StatusAssinatura = StatusAssinatura.ATIVA
    status_entrega: StatusEntrega = StatusEntrega.PAGO
    id: int | None = None
    criado_em: datetime | None = None
    """Preenchido pelo banco ao salvar."""

    @classmethod
    def criar(
        cls,
        usuario_id: int,
        pet: PetDoClube,
        porte: Porte | None,
        plano: CodigoPlano,
        cep: str,
        cupom: str | None,
        hoje: date,
    ) -> "Assinatura":
        """HU06. Nasce ativa, com a caixa atual paga e a próxima entrega daqui a um mês."""
        return cls(
            usuario_id=usuario_id,
            pet=pet,
            # Gato não tem porte: mesmo que venha um, não guarda.
            porte=porte if pet == PetDoClube.CAO else None,
            plano=plano,
            cep=cep,
            cupom=ler_cupom(cupom),
            proxima_entrega=somar_um_mes(hoje),
        )

    @property
    def valor_por_caixa(self) -> Decimal:
        return calcular_valor_por_caixa(self.pet, self.porte, self.plano)

    def avancar_entrega(self) -> None:
        """HU15. Pago → Separando → Enviado → Entregue, sem pular nem voltar."""
        if self.status_entrega is StatusEntrega.ENTREGUE:
            raise RegraDeNegocioError("A caixa já foi entregue")
        posicao = SEQUENCIA_DE_ENTREGA.index(self.status_entrega)
        self.status_entrega = SEQUENCIA_DE_ENTREGA[posicao + 1]

    def pausar(self) -> None:
        """HU07."""
        if self.status is not StatusAssinatura.ATIVA:
            raise RegraDeNegocioError("Só é possível pausar uma assinatura ativa")
        self.status = StatusAssinatura.PAUSADA

    def retomar(self, hoje: date) -> None:
        """HU07. Se a próxima entrega venceu durante a pausa, ela passa a ser daqui a um mês."""
        if self.status is not StatusAssinatura.PAUSADA:
            raise RegraDeNegocioError("Só é possível retomar uma assinatura pausada")
        self.status = StatusAssinatura.ATIVA
        if self.proxima_entrega is None or self.proxima_entrega < hoje:
            self.proxima_entrega = somar_um_mes(hoje)

    def pular_caixa(self) -> None:
        """HU08. A próxima entrega avança um mês."""
        if self.status is not StatusAssinatura.ATIVA or self.proxima_entrega is None:
            raise RegraDeNegocioError("Só é possível pular a caixa de uma assinatura ativa")
        self.proxima_entrega = somar_um_mes(self.proxima_entrega)

    def trocar_plano(self, novo_plano: CodigoPlano) -> None:
        """HU09. Vale a partir da próxima cobrança: a data e a caixa atual não mudam.

        Pausada também pode trocar e continua pausada.
        """
        if self.status is StatusAssinatura.CANCELADA:
            raise RegraDeNegocioError("Não é possível trocar o plano de uma assinatura cancelada")
        if novo_plano == self.plano:
            raise RegraDeNegocioError("A assinatura já está nesse plano")
        self.plano = novo_plano

    def cancelar(self) -> None:
        """HU10. Sem volta. A caixa já paga continua sendo entregue."""
        if self.status is StatusAssinatura.CANCELADA:
            raise RegraDeNegocioError("A assinatura já está cancelada")
        self.status = StatusAssinatura.CANCELADA
        self.proxima_entrega = None


class AcaoHistorico(StrEnum):
    """HU11. O que o assinante fez, na ordem das histórias HU06 a HU10."""

    ASSINOU = "assinou"
    PAUSOU = "pausou"
    RETOMOU = "retomou"
    PULOU_CAIXA = "pulou_caixa"
    TROCOU_PLANO = "trocou_plano"
    CANCELOU = "cancelou"


@dataclass(frozen=True)
class RegistroHistorico:
    acao: AcaoHistorico
    data: datetime
