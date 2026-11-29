from datetime import datetime

from sqlalchemy import DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column

from ciclobox.contas.domain.usuario import TAMANHO_MAXIMO_EMAIL, TAMANHO_MAXIMO_NOME
from ciclobox.shared.database import Base


class UsuarioModel(Base):
    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(TAMANHO_MAXIMO_NOME))
    # Guardado já normalizado (sem espaços e em minúsculas), então o unique vale sem caixa.
    email: Mapped[str] = mapped_column(String(TAMANHO_MAXIMO_EMAIL), unique=True)
    senha_hash: Mapped[str] = mapped_column(String(255))
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
