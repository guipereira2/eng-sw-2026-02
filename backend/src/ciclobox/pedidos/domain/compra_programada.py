from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, timedelta
from enum import StrEnum

from ciclobox.pedidos.domain.carrinho import FREQUENCIAS_PERMITIDAS
from ciclobox.pedidos.domain.pedido import ItemPedido
from ciclobox.shared.erros import DadoInvalidoError, RegraDeNegocioError


class StatusCompraProgramada(StrEnum):
    ATIVA = "ativa"
    PAUSADA = "pausada"
    CANCELADA = "cancelada"


@dataclass
class CompraProgramada:
    """Entrega recorrente de um item comprado na loja.

    Nasce ativa ao finalizar o pedido (HU13). Ativa e pausada se alternam, e qualquer uma
    das duas pode ser cancelada, sem volta (HU17).
    """

    usuario_id: int
    produto_id: int
    pedido_origem_id: int
    nome_produto: str
    quantidade: int
    frequencia_dias: int
    proxima_entrega: date
    status: StatusCompraProgramada = StatusCompraProgramada.ATIVA
    id: int | None = None

    @classmethod
    def a_partir_do_item(
        cls, usuario_id: int, pedido_id: int, item: ItemPedido, hoje: date
    ) -> "CompraProgramada":
        if item.frequencia_dias is None:
            raise DadoInvalidoError("O item não é de compra programada")
        return cls(
            usuario_id=usuario_id,
            produto_id=item.produto_id,
            pedido_origem_id=pedido_id,
            nome_produto=item.nome_produto,
            quantidade=item.quantidade,
            frequencia_dias=item.frequencia_dias,
            proxima_entrega=hoje + timedelta(days=item.frequencia_dias),
        )

    def pausar(self) -> None:
        if self.status is not StatusCompraProgramada.ATIVA:
            raise RegraDeNegocioError("Só é possível pausar uma compra programada ativa")
        self.status = StatusCompraProgramada.PAUSADA

    def retomar(self, hoje: date) -> None:
        """Se a próxima entrega venceu durante a pausa, ela passa a ser hoje + frequência."""
        if self.status is not StatusCompraProgramada.PAUSADA:
            raise RegraDeNegocioError("Só é possível retomar uma compra programada pausada")
        self.status = StatusCompraProgramada.ATIVA
        if self.proxima_entrega < hoje:
            self.proxima_entrega = hoje + timedelta(days=self.frequencia_dias)

    def pular(self) -> None:
        if self.status is not StatusCompraProgramada.ATIVA:
            raise RegraDeNegocioError(
                "Só é possível pular a entrega de uma compra programada ativa"
            )
        self.proxima_entrega += timedelta(days=self.frequencia_dias)

    def cancelar(self) -> None:
        if self.status is StatusCompraProgramada.CANCELADA:
            raise RegraDeNegocioError("A compra programada já foi cancelada")
        self.status = StatusCompraProgramada.CANCELADA

    def trocar_frequencia(self, nova_frequencia: int, hoje: date) -> None:
        """A próxima entrega muda pela diferença, mas nunca fica antes de amanhã.

        Pausada continua pausada: só a frequência e a data mudam.
        """
        if nova_frequencia not in FREQUENCIAS_PERMITIDAS:
            raise DadoInvalidoError("A frequência precisa ser de 30, 45 ou 60 dias")
        if self.status is StatusCompraProgramada.CANCELADA:
            raise RegraDeNegocioError(
                "Não é possível trocar a frequência de uma compra programada cancelada"
            )
        diferenca = timedelta(days=nova_frequencia - self.frequencia_dias)
        self.frequencia_dias = nova_frequencia
        self.proxima_entrega = max(self.proxima_entrega + diferenca, hoje + timedelta(days=1))


def visiveis_para_o_cliente(compras: Iterable[CompraProgramada]) -> list[CompraProgramada]:
    """HU16. Canceladas não aparecem, e a próxima entrega mais perto vem primeiro."""
    return sorted(
        (compra for compra in compras if compra.status is not StatusCompraProgramada.CANCELADA),
        key=lambda compra: (compra.proxima_entrega, compra.id or 0),
    )
