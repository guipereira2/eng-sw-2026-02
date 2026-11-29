from ciclobox.contas.domain.usuario import Usuario, normalizar_email, validar_senha
from ciclobox.contas.ports import HashDeSenha, UsuarioRepository
from ciclobox.shared.erros import RegraDeNegocioError


def cadastrar_usuario(
    *,
    nome: str,
    email: str,
    senha: str,
    usuarios: UsuarioRepository,
    hash_de_senha: HashDeSenha,
) -> Usuario:
    """HU01. O e-mail é único, sem diferenciar maiúsculas de minúsculas."""
    validar_senha(senha)
    if usuarios.buscar_por_email(normalizar_email(email)) is not None:
        raise RegraDeNegocioError("Já existe uma conta com esse e-mail")
    usuario = Usuario(nome=nome, email=email, senha_hash=hash_de_senha.gerar(senha))
    return usuarios.salvar(usuario)
