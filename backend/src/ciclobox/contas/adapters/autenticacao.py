"""Dependências do FastAPI que dizem quem está logado, a partir do header `Authorization`.

Outros módulos usam pela fachada (`ciclobox.contas.facade`), nunca importando daqui.
"""

from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from ciclobox.contas.adapters.token_jwt import TokenJwt
from ciclobox.contas.domain.erros import TokenInvalidoError
from ciclobox.contas.ports import EmissorDeToken
from ciclobox.shared.config import get_settings

FACA_LOGIN = "Faça login para continuar"
SESSAO_EXPIRADA = "Sessão expirada, faça login novamente"
CREDENCIAIS_INVALIDAS = "E-mail ou senha inválidos"

# auto_error=False: sem header, devolve None e quem decide a mensagem é a gente.
_bearer = HTTPBearer(auto_error=False, description="Token recebido em POST /api/contas/login")


def nao_autenticado(mensagem: str) -> HTTPException:
    return HTTPException(
        status.HTTP_401_UNAUTHORIZED, detail=mensagem, headers={"WWW-Authenticate": "Bearer"}
    )


def get_emissor_de_token() -> EmissorDeToken:
    return TokenJwt(get_settings().jwt_secret)


def usuario_logado_opcional(
    credenciais: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    tokens: Annotated[EmissorDeToken, Depends(get_emissor_de_token)],
) -> int | None:
    """Id do usuário logado, ou `None` sem token. Token inválido ou expirado: `401`."""
    if credenciais is None:
        return None
    try:
        return tokens.ler(credenciais.credentials)
    except TokenInvalidoError:
        raise nao_autenticado(SESSAO_EXPIRADA) from None


def usuario_logado(
    usuario_id: Annotated[int | None, Depends(usuario_logado_opcional)],
) -> int:
    """Id do usuário logado. Sem token: `401`."""
    if usuario_id is None:
        raise nao_autenticado(FACA_LOGIN)
    return usuario_id


UsuarioLogado = Annotated[int, Depends(usuario_logado)]
UsuarioLogadoOpcional = Annotated[int | None, Depends(usuario_logado_opcional)]
