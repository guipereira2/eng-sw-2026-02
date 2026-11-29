from dataclasses import dataclass

from ciclobox.shared.erros import DadoInvalidoError

TAMANHO_MAXIMO_NOME = 120
TAMANHO_MAXIMO_EMAIL = 254
TAMANHO_MINIMO_SENHA = 8
TAMANHO_MAXIMO_SENHA = 128


def normalizar_email(email: str) -> str:
    """Sem espaços nas pontas e em minúsculas: `Ana@Email.com` e `ana@email.com` são a mesma."""
    return email.strip().lower()


def validar_senha(senha: str) -> None:
    if not TAMANHO_MINIMO_SENHA <= len(senha) <= TAMANHO_MAXIMO_SENHA:
        raise DadoInvalidoError(
            f"A senha precisa ter de {TAMANHO_MINIMO_SENHA} a {TAMANHO_MAXIMO_SENHA} caracteres"
        )


@dataclass
class Usuario:
    nome: str
    email: str
    senha_hash: str
    """Nunca a senha em texto puro."""
    id: int | None = None
    """Fica `None` até o usuário ser salvo no banco."""

    def __post_init__(self) -> None:
        self.nome = self.nome.strip()
        self.email = normalizar_email(self.email)
        if not self.nome:
            raise DadoInvalidoError("O nome é obrigatório")
        if len(self.nome) > TAMANHO_MAXIMO_NOME:
            raise DadoInvalidoError(f"O nome pode ter até {TAMANHO_MAXIMO_NOME} caracteres")
