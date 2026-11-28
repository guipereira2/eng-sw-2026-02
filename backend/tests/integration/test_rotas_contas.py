from collections.abc import Iterator
from datetime import timedelta
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from ciclobox.contas.adapters.autenticacao import get_emissor_de_token
from ciclobox.contas.adapters.models import UsuarioModel
from ciclobox.contas.adapters.token_jwt import TokenJwt
from ciclobox.main import create_app
from ciclobox.shared.database import get_session

pytestmark = pytest.mark.integration

CHAVE = "chave-dos-testes-de-contas-com-32-bytes"
TOKENS = TokenJwt(CHAVE)
SENHA = "minhasenha123"


@pytest.fixture
def client(session: Session) -> TestClient:
    """Cliente da API usando a sessão do teste, que desfaz tudo no fim."""

    def sessao_do_teste() -> Iterator[Session]:
        yield session

    app = create_app()
    app.dependency_overrides[get_session] = sessao_do_teste
    app.dependency_overrides[get_emissor_de_token] = lambda: TOKENS
    return TestClient(app)


@pytest.fixture
def email() -> str:
    """E-mail que não existe no banco, mesmo que alguém tenha cadastrado contas pela tela."""
    return f"ana.{uuid4().hex[:12]}@teste.com"


def cadastrar(client: TestClient, email: str, /, **campos):
    return client.post(
        "/api/contas", json={"nome": "Ana Souza", "email": email, "senha": SENHA} | campos
    )


def entrar(client: TestClient, email: str, senha: str = SENHA):
    return client.post("/api/contas/login", json={"email": email, "senha": senha})


def autorizacao(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_cadastro_devolve_o_usuario_sem_a_senha_e_guarda_so_o_hash(
    client: TestClient, session: Session, email: str
):
    resposta = cadastrar(client, f"  {email.upper()} ")

    assert resposta.status_code == 201
    corpo = resposta.json()
    assert corpo == {"id": corpo["id"], "nome": "Ana Souza", "email": email}
    salvo = session.scalars(select(UsuarioModel).where(UsuarioModel.id == corpo["id"])).one()
    assert salvo.senha_hash.startswith("$argon2")


@pytest.mark.parametrize("variacao", [str.lower, str.upper])
def test_cadastro_com_email_repetido_responde_409(client: TestClient, email: str, variacao):
    cadastrar(client, email)

    resposta = cadastrar(client, variacao(email))

    assert resposta.status_code == 409
    assert resposta.json() == {"detail": "Já existe uma conta com esse e-mail"}


@pytest.mark.parametrize(
    ("campos", "campo_com_erro"),
    [
        ({"email": "ana.email.com"}, "email"),
        ({"email": "ana@email"}, "email"),
        ({"senha": "1234567"}, "senha"),
        ({"nome": "   "}, "nome"),
    ],
)
def test_cadastro_com_dado_invalido_responde_422(
    client: TestClient, email: str, campos: dict, campo_com_erro: str
):
    resposta = cadastrar(client, email, **campos)

    assert resposta.status_code == 422
    assert [erro["loc"] for erro in resposta.json()["detail"]] == [["body", campo_com_erro]]


def test_login_devolve_token_bearer(client: TestClient, email: str):
    usuario_id = cadastrar(client, email).json()["id"]

    resposta = entrar(client, email.upper())

    assert resposta.status_code == 200
    corpo = resposta.json()
    assert corpo["token_type"] == "bearer"  # noqa: S105 - não é senha
    assert TOKENS.ler(corpo["access_token"]) == usuario_id


@pytest.mark.parametrize("errar", ["senha", "email"])
def test_login_errado_responde_401_com_a_mesma_mensagem(client: TestClient, email: str, errar: str):
    cadastrar(client, email)

    resposta = (
        entrar(client, "ninguem@teste.com")
        if errar == "email"
        else entrar(client, email, "senhaerrada")
    )

    assert resposta.status_code == 401
    assert resposta.json() == {"detail": "E-mail ou senha inválidos"}
    assert resposta.headers["WWW-Authenticate"] == "Bearer"


def test_eu_devolve_o_usuario_logado(client: TestClient, email: str):
    usuario_id = cadastrar(client, email).json()["id"]
    token = entrar(client, email).json()["access_token"]

    resposta = client.get("/api/contas/eu", headers=autorizacao(token))

    assert resposta.status_code == 200
    assert resposta.json() == {"id": usuario_id, "nome": "Ana Souza", "email": email}


def test_eu_sem_token_responde_401(client: TestClient):
    resposta = client.get("/api/contas/eu")

    assert resposta.status_code == 401
    assert resposta.json() == {"detail": "Faça login para continuar"}
    assert resposta.headers["WWW-Authenticate"] == "Bearer"


@pytest.mark.parametrize(
    "token",
    [
        "nao-e-um-jwt",
        TokenJwt("outra-chave-tambem-com-pelo-menos-32-bytes").emitir(1),
        TokenJwt(CHAVE, duracao=timedelta(minutes=-1)).emitir(1),
    ],
    ids=["malformado", "outra-chave", "expirado"],
)
def test_eu_com_token_invalido_ou_expirado_responde_401(client: TestClient, token: str):
    resposta = client.get("/api/contas/eu", headers=autorizacao(token))

    assert resposta.status_code == 401
    assert resposta.json() == {"detail": "Sessão expirada, faça login novamente"}


def test_eu_com_usuario_que_nao_existe_mais_responde_401(client: TestClient):
    resposta = client.get("/api/contas/eu", headers=autorizacao(TOKENS.emitir(999_999_999)))

    assert resposta.status_code == 401
    assert resposta.json() == {"detail": "Sessão expirada, faça login novamente"}
