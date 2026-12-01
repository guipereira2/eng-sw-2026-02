from datetime import date, datetime

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from ciclobox.shared.database import Base


class AssinaturaModel(Base):
    __tablename__ = "assinaturas"
    __table_args__ = (
        CheckConstraint("pet IN ('cao', 'gato')", name="ck_assinaturas_pet"),
        CheckConstraint(
            "porte IS NULL OR porte IN ('pequeno', 'medio', 'grande')", name="ck_assinaturas_porte"
        ),
        CheckConstraint("plano IN ('mensal', 'trimestral', 'anual')", name="ck_assinaturas_plano"),
        CheckConstraint(
            "status IN ('ativa', 'pausada', 'cancelada')", name="ck_assinaturas_status"
        ),
        CheckConstraint(
            "status_entrega IN ('Pago', 'Separando', 'Enviado', 'Entregue')",
            name="ck_assinaturas_status_entrega",
        ),
        # No máximo uma assinatura não cancelada por usuário, mesmo com dois cliques seguidos.
        Index(
            "uq_assinaturas_usuario_nao_cancelada",
            "usuario_id",
            unique=True,
            postgresql_where=text("status <> 'cancelada'"),
        ),
    )
    # Busca o criado_em gerado pelo banco logo depois do INSERT.
    __mapper_args__ = {"eager_defaults": True}

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(Integer)
    pet: Mapped[str] = mapped_column(String(4))
    porte: Mapped[str | None] = mapped_column(String(7))
    plano: Mapped[str] = mapped_column(String(10))
    status: Mapped[str] = mapped_column(String(10))
    cep: Mapped[str] = mapped_column(String(8))
    cupom: Mapped[str | None] = mapped_column(String(20))
    proxima_entrega: Mapped[date | None] = mapped_column(Date)
    status_entrega: Mapped[str] = mapped_column(String(10))
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class HistoricoAssinaturaModel(Base):
    """HU11. Uma linha por ação do assinante (HU06 a HU10)."""

    __tablename__ = "historico_assinatura"
    __table_args__ = (
        CheckConstraint(
            "acao IN ('assinou', 'pausou', 'retomou', 'pulou_caixa', 'trocou_plano', 'cancelou')",
            name="ck_historico_assinatura_acao",
        ),
    )
    __mapper_args__ = {"eager_defaults": True}

    id: Mapped[int] = mapped_column(primary_key=True)
    assinatura_id: Mapped[int] = mapped_column(ForeignKey("assinaturas.id"), index=True)
    acao: Mapped[str] = mapped_column(String(15))
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
