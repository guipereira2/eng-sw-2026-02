from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from ciclobox.contas.adapters.autenticacao import (
    CREDENCIAIS_INVALIDAS,
    SESSAO_EXPIRADA,
    UsuarioLogado,
    get_emissor_de_token,
    nao_autenticado,
)
from ciclobox.contas.adapters.hash_de_senha import HashArgon2
from ciclobox.contas.adapters.schemas import (
    CadastroEntrada,
    LoginEntrada,
    TokenResposta,
    UsuarioResposta,
)
from ciclobox.contas.adapters.usuario_repository import SqlAlchemyUsuarioRepository
from ciclobox.contas.application.autenticar import autenticar, buscar_usuario_logado
from ciclobox.contas.application.cadastrar_usuario import cadastrar_usuario
from ciclobox.contas.domain.erros import CredenciaisInvalidasError
from ciclobox.contas.ports import EmissorDeToken
from ciclobox.shared.database import get_session

router = APIRouter(prefix="/api", tags=["contas"])

Sessao = Annotated[Session, Depends(get_session)]
Tokens = Annotated[EmissorDeToken, Depends(get_emissor_de_token)]


@router.post("/contas", status_code=status.HTTP_201_CREATED)
def cadastrar(corpo: CadastroEntrada, session: Sessao) -> UsuarioResposta:
    usuario = cadastrar_usuario(
        nome=corpo.nome,
        email=corpo.email,
        senha=corpo.senha,
        usuarios=SqlAlchemyUsuarioRepository(session),
        hash_de_senha=HashArgon2(),
    )
    return UsuarioResposta.de(usuario)


@router.post("/contas/login")
def login(corpo: LoginEntrada, session: Sessao, tokens: Tokens) -> TokenResposta:
    try:
        token = autenticar(
            email=corpo.email,
            senha=corpo.senha,
            usuarios=SqlAlchemyUsuarioRepository(session),
            hash_de_senha=HashArgon2(),
            tokens=tokens,
        )
    except CredenciaisInvalidasError:
        raise nao_autenticado(CREDENCIAIS_INVALIDAS) from None
    return TokenResposta(access_token=token)


@router.get("/contas/eu")
def eu(usuario_id: UsuarioLogado, session: Sessao) -> UsuarioResposta:
    usuario = buscar_usuario_logado(usuario_id, SqlAlchemyUsuarioRepository(session))
    if usuario is None:
        raise nao_autenticado(SESSAO_EXPIRADA)
    return UsuarioResposta.de(usuario)
