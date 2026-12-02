from datetime import datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, DateTime, Index, Integer, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column

from ciclobox.shared.database import Base


class PagamentoModel(Base):
    __tablename__ = "pagamentos"
    __table_args__ = (
        CheckConstraint("origem IN ('pedido', 'assinatura')", name="ck_pagamentos_origem"),
        CheckConstraint("forma IN ('pix', 'cartao', 'boleto')", name="ck_pagamentos_forma"),
        CheckConstraint("valor > 0", name="ck_pagamentos_valor_positivo"),
        Index("ix_pagamentos_origem", "origem", "origem_id"),
    )
    # Busca o criado_em gerado pelo banco logo depois do INSERT.
    __mapper_args__ = {"eager_defaults": True}

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(Integer, index=True)
    origem: Mapped[str] = mapped_column(String(10))
    origem_id: Mapped[int] = mapped_column(Integer)
    forma: Mapped[str] = mapped_column(String(10))
    valor: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    codigo_autorizacao: Mapped[str] = mapped_column(String(40))
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
