from collections.abc import Iterator
from functools import lru_cache
from typing import Annotated

from fastapi import Depends
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session

from ciclobox.shared.config import get_settings


class Base(DeclarativeBase):
    pass


@lru_cache
def get_engine() -> Engine:
    return create_engine(get_settings().database_url, pool_pre_ping=True)


def get_session() -> Iterator[Session]:
    """Dependência do FastAPI: uma sessão por requisição.

    Faz commit se a rota terminar sem erro e rollback se der qualquer exceção.
    """
    with Session(get_engine()) as session, session.begin():
        yield session


Sessao = Annotated[Session, Depends(get_session, scope="function")]
"""Sessão para as rotas. Use esta, não `Depends(get_session)` direto.

Com `scope="function"`, o commit acontece antes de a resposta sair. No escopo padrão do
FastAPI, a dependência só fecha depois de a resposta ser enviada, e o cliente que dispara
outra requisição logo em seguida pode ler o banco ainda sem a mudança.
"""


def ping_database() -> None:
    with get_engine().connect() as connection:
        connection.execute(text("SELECT 1"))
