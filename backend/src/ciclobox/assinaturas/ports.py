from decimal import Decimal
from typing import Protocol

from ciclobox.assinaturas.domain.assinatura import (
    AcaoHistorico,
    Assinatura,
    FormaPagamento,
    RegistroHistorico,
)


class AssinaturaRepository(Protocol):
    def salvar(self, assinatura: Assinatura) -> Assinatura: ...

    def buscar_ativa_do_usuario(self, usuario_id: int) -> Assinatura | None:
        """A assinatura não cancelada do usuário (ativa ou pausada), se tiver."""
        ...

    def buscar_ultima_do_usuario(self, usuario_id: int) -> Assinatura | None:
        """A assinatura mais recente do usuário, mesmo cancelada (para o histórico, HU11)."""
        ...


class HistoricoAssinaturaRepository(Protocol):
    """HU11. A data de cada registro é a do momento em que ele é gravado."""

    def registrar(self, assinatura_id: int, acao: AcaoHistorico) -> None: ...

    def listar(self, assinatura_id: int) -> list[RegistroHistorico]:
        """Do mais antigo para o mais novo."""
        ...


class PagamentosPort(Protocol):
    """Registra a cobrança da assinatura. Quem responde é o módulo pagamentos (HU19)."""

    def registrar_pagamento(
        self, usuario_id: int, assinatura_id: int, forma: FormaPagamento, valor: Decimal
    ) -> None: ...
