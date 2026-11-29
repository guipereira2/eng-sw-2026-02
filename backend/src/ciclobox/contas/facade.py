"""O que outros módulos podem pedir a `contas`.

Para exigir login numa rota, use `UsuarioLogado` como tipo do parâmetro: a rota recebe o id
(`int`) do usuário dono do token, ou responde `401` sozinha. `UsuarioLogadoOpcional` é para
rota em que o login é opcional: recebe `None` sem token, mas token inválido continua `401`.

    from ciclobox.contas.facade import UsuarioLogado

    @router.get("/pedidos")
    def listar(usuario_id: UsuarioLogado) -> ...
"""

from ciclobox.contas.adapters.autenticacao import UsuarioLogado, UsuarioLogadoOpcional

__all__ = ["UsuarioLogado", "UsuarioLogadoOpcional"]
