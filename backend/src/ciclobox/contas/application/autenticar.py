from ciclobox.contas.domain.erros import CredenciaisInvalidasError
from ciclobox.contas.domain.usuario import Usuario, normalizar_email
from ciclobox.contas.ports import EmissorDeToken, HashDeSenha, UsuarioRepository


def autenticar(
    *,
    email: str,
    senha: str,
    usuarios: UsuarioRepository,
    hash_de_senha: HashDeSenha,
    tokens: EmissorDeToken,
) -> str:
    """HU02. Devolve o token. E-mail inexistente e senha errada dão o mesmo erro."""
    usuario = usuarios.buscar_por_email(normalizar_email(email))
    if (
        usuario is None
        or usuario.id is None
        or not hash_de_senha.conferir(senha, usuario.senha_hash)
    ):
        raise CredenciaisInvalidasError
    return tokens.emitir(usuario.id)


def buscar_usuario_logado(usuario_id: int, usuarios: UsuarioRepository) -> Usuario | None:
    """HU02 (`/eu`). `None` se o usuário do token não existe mais."""
    return usuarios.buscar_por_id(usuario_id)
