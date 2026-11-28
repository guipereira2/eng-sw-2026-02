from pwdlib import PasswordHash


class HashArgon2:
    """Implementa `ciclobox.contas.ports.HashDeSenha` com Argon2 (lib `pwdlib`)."""

    def __init__(self) -> None:
        self._hash = PasswordHash.recommended()

    def gerar(self, senha: str) -> str:
        return self._hash.hash(senha)

    def conferir(self, senha: str, senha_hash: str) -> bool:
        return self._hash.verify(senha, senha_hash)
