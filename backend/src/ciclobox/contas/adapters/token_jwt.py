from datetime import UTC, datetime, timedelta

import jwt

from ciclobox.contas.domain.erros import TokenInvalidoError

ALGORITMO = "HS256"
DURACAO_DO_TOKEN = timedelta(minutes=60)


class TokenJwt:
    """Implementa `ciclobox.contas.ports.EmissorDeToken` com JWT (lib `PyJWT`).

    O token leva só o id do usuário (`sub`) e a validade (`exp`). Não tem refresh: quando
    expira, o cliente faz login de novo.
    """

    def __init__(self, chave: str, duracao: timedelta = DURACAO_DO_TOKEN) -> None:
        self._chave = chave
        self._duracao = duracao

    def emitir(self, usuario_id: int) -> str:
        agora = datetime.now(UTC)
        dados = {"sub": str(usuario_id), "iat": agora, "exp": agora + self._duracao}
        return jwt.encode(dados, self._chave, algorithm=ALGORITMO)

    def ler(self, token: str) -> int:
        try:
            dados = jwt.decode(
                token, self._chave, algorithms=[ALGORITMO], options={"require": ["exp", "sub"]}
            )
            return int(dados["sub"])
        except (jwt.InvalidTokenError, ValueError) as erro:
            raise TokenInvalidoError from erro
