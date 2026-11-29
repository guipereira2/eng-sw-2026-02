"""Casos de uso de `contas` com repositório em memória e hash/token falsos (sem banco)."""

import dataclasses

import pytest

from ciclobox.contas.application.autenticar import autenticar, buscar_usuario_logado
from ciclobox.contas.application.cadastrar_usuario import cadastrar_usuario
from ciclobox.contas.domain.erros import CredenciaisInvalidasError
from ciclobox.contas.domain.usuario import Usuario
from ciclobox.shared.erros import RegraDeNegocioError


class UsuariosEmMemoria:
    def __init__(self) -> None:
        self._por_id: dict[int, Usuario] = {}

    def salvar(self, usuario: Usuario) -> Usuario:
        novo_id = usuario.id or len(self._por_id) + 1
        salvo = dataclasses.replace(usuario, id=novo_id)
        self._por_id[novo_id] = salvo
        return salvo

    def buscar_por_email(self, email: str) -> Usuario | None:
        return next((u for u in self._por_id.values() if u.email == email), None)

    def buscar_por_id(self, usuario_id: int) -> Usuario | None:
        return self._por_id.get(usuario_id)


class HashFalso:
    def gerar(self, senha: str) -> str:
        return f"hash:{senha}"

    def conferir(self, senha: str, senha_hash: str) -> bool:
        return senha_hash == f"hash:{senha}"


class TokenFalso:
    def emitir(self, usuario_id: int) -> str:
        return f"token:{usuario_id}"

    def ler(self, token: str) -> int:
        return int(token.removeprefix("token:"))


@pytest.fixture
def usuarios() -> UsuariosEmMemoria:
    repositorio = UsuariosEmMemoria()
    cadastrar_usuario(
        nome="Ana Souza",
        email="ana@email.com",
        senha="minhasenha123",
        usuarios=repositorio,
        hash_de_senha=HashFalso(),
    )
    return repositorio


def entrar(usuarios: UsuariosEmMemoria, email: str, senha: str) -> str:
    return autenticar(
        email=email, senha=senha, usuarios=usuarios, hash_de_senha=HashFalso(), tokens=TokenFalso()
    )


def test_cadastro_guarda_o_hash_e_nao_a_senha(usuarios: UsuariosEmMemoria):
    ana = usuarios.buscar_por_email("ana@email.com")

    assert ana is not None
    assert ana.senha_hash == "hash:minhasenha123"


def test_email_repetido_com_outra_caixa_nao_e_aceito(usuarios: UsuariosEmMemoria):
    with pytest.raises(RegraDeNegocioError, match="e-mail"):
        cadastrar_usuario(
            nome="Outra Ana",
            email=" ANA@email.com",
            senha="outrasenha123",
            usuarios=usuarios,
            hash_de_senha=HashFalso(),
        )


def test_login_devolve_token_do_usuario(usuarios: UsuariosEmMemoria):
    assert entrar(usuarios, "Ana@Email.com", "minhasenha123") == "token:1"


@pytest.mark.parametrize(
    ("email", "senha"),
    [("ana@email.com", "senhaerrada"), ("ninguem@email.com", "minhasenha123")],
)
def test_login_errado_da_o_mesmo_erro(usuarios: UsuariosEmMemoria, email: str, senha: str):
    with pytest.raises(CredenciaisInvalidasError):
        entrar(usuarios, email, senha)


def test_buscar_usuario_logado(usuarios: UsuariosEmMemoria):
    ana = buscar_usuario_logado(1, usuarios)

    assert ana is not None and ana.nome == "Ana Souza"
    assert buscar_usuario_logado(999, usuarios) is None
