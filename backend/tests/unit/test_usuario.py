import pytest

from ciclobox.contas.domain.usuario import Usuario, validar_senha
from ciclobox.shared.erros import DadoInvalidoError


def criar_usuario(nome: str = "Ana Souza", email: str = "ana@email.com") -> Usuario:
    return Usuario(nome=nome, email=email, senha_hash="hash")


def test_usuario_novo_ainda_nao_tem_id():
    assert criar_usuario().id is None


def test_email_e_normalizado():
    assert criar_usuario(email="  Ana@Email.COM ").email == "ana@email.com"


def test_nome_perde_os_espacos_das_pontas():
    assert criar_usuario(nome="  Ana Souza ").nome == "Ana Souza"


@pytest.mark.parametrize("nome", ["", "   "])
def test_nome_e_obrigatorio(nome: str):
    with pytest.raises(DadoInvalidoError, match="nome"):
        criar_usuario(nome=nome)


def test_nome_tem_no_maximo_120_caracteres():
    criar_usuario(nome="a" * 120)
    with pytest.raises(DadoInvalidoError, match="nome"):
        criar_usuario(nome="a" * 121)


@pytest.mark.parametrize("senha", ["1234567", "a" * 129])
def test_senha_fora_do_tamanho_nao_e_aceita(senha: str):
    with pytest.raises(DadoInvalidoError, match="senha"):
        validar_senha(senha)
