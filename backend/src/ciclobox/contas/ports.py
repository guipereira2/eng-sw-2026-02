from typing import Protocol

from ciclobox.contas.domain.usuario import Usuario


class UsuarioRepository(Protocol):
    """Guardar e buscar usuários. A versão com banco fica em `adapters/`."""

    def salvar(self, usuario: Usuario) -> Usuario: ...

    def buscar_por_email(self, email: str) -> Usuario | None:
        """Recebe o e-mail já normalizado (`normalizar_email`)."""
        ...

    def buscar_por_id(self, usuario_id: int) -> Usuario | None: ...


class HashDeSenha(Protocol):
    def gerar(self, senha: str) -> str: ...

    def conferir(self, senha: str, senha_hash: str) -> bool: ...


class EmissorDeToken(Protocol):
    def emitir(self, usuario_id: int) -> str: ...

    def ler(self, token: str) -> int:
        """Devolve o id do usuário. Lança `TokenInvalidoError` se o token não vale."""
        ...
