"""Formato do JSON de entrada e saída das rotas de contas (ver docs/backlog.md)."""

from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

from ciclobox.contas.domain.usuario import (
    TAMANHO_MAXIMO_EMAIL,
    TAMANHO_MAXIMO_NOME,
    TAMANHO_MAXIMO_SENHA,
    TAMANHO_MINIMO_SENHA,
    Usuario,
)

# Simples de propósito: algo@algo.algo, sem espaço. Os espaços das pontas saem antes.
FORMATO_EMAIL = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


class CadastroEntrada(BaseModel):
    nome: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=TAMANHO_MAXIMO_NOME)
    ]
    email: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True, max_length=TAMANHO_MAXIMO_EMAIL, pattern=FORMATO_EMAIL
        ),
    ]
    senha: str = Field(min_length=TAMANHO_MINIMO_SENHA, max_length=TAMANHO_MAXIMO_SENHA)


class LoginEntrada(BaseModel):
    email: str
    senha: str


class UsuarioResposta(BaseModel):
    id: int
    nome: str
    email: str

    @classmethod
    def de(cls, usuario: Usuario) -> "UsuarioResposta":
        assert usuario.id is not None  # noqa: S101 - já salvo
        return cls(id=usuario.id, nome=usuario.nome, email=usuario.email)


class TokenResposta(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"  # noqa: S105 - tipo do token, não senha
