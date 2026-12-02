from collections.abc import Iterator
from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from ciclobox.assinaturas.domain.assinatura import somar_um_mes
from ciclobox.catalogo.adapters.models import ProdutoModel
from ciclobox.contas.adapters.autenticacao import get_emissor_de_token
from ciclobox.contas.adapters.token_jwt import TokenJwt
from ciclobox.main import create_app
from ciclobox.shared.database import get_session

pytestmark = pytest.mark.integration

# A dependência de login só lê o token, então os ids não precisam existir em `usuarios`.
TOKENS = TokenJwt("chave-dos-testes-de-assinaturas-com-32-bytes")
USUARIO = {"Authorization": f"Bearer {TOKENS.emitir(42)}"}
OUTRO_USUARIO = {"Authorization": f"Bearer {TOKENS.emitir(43)}"}

CORPO = {
    "pet": "cao",
    "porte": "medio",
    "plano": "trimestral",
    "cupom": "PRIMEIRA10",
    "nome": "Ana Souza",
    "email": "ana@email.com",
    "cep": "37500000",
    "pagamento": {"forma": "cartao", "numero_cartao": "4111111111111111"},
}


@pytest.fixture
def client(session: Session) -> TestClient:
    """Cliente da API usando a sessão do teste, que desfaz tudo no fim."""

    def sessao_do_teste() -> Iterator[Session]:
        yield session

    app = create_app()
    app.dependency_overrides[get_session] = sessao_do_teste
    app.dependency_overrides[get_emissor_de_token] = lambda: TOKENS
    return TestClient(app)


def resposta_esperada(id_assinatura: int) -> dict:
    return {
        "id": id_assinatura,
        "status": "ativa",
        "pet": "cao",
        "porte": "medio",
        "plano": "trimestral",
        "valor_por_caixa": "84.90",
        "proxima_entrega": somar_um_mes(date.today()).isoformat(),
        "entrega_atual": {"status": "Pago"},
    }


def test_assinar_e_ver_minha_assinatura(client: TestClient):
    criada = client.post("/api/assinaturas", json=CORPO, headers=USUARIO)

    assert criada.status_code == 201
    assert criada.json() == resposta_esperada(criada.json()["id"])

    minha = client.get("/api/assinaturas/minha", headers=USUARIO)

    assert minha.status_code == 200
    assert minha.json() == criada.json()


def test_assinar_com_pix_nao_precisa_de_cartao(client: TestClient):
    corpo = {**CORPO, "pet": "gato", "porte": None, "pagamento": {"forma": "pix"}}

    resposta = client.post("/api/assinaturas", json=corpo, headers=USUARIO)

    assert resposta.status_code == 201
    assert resposta.json()["porte"] is None


def test_assinar_duas_vezes_responde_409(client: TestClient):
    client.post("/api/assinaturas", json=CORPO, headers=USUARIO)

    resposta = client.post("/api/assinaturas", json=CORPO, headers=USUARIO)

    assert resposta.status_code == 409
    assert resposta.json() == {"detail": "Você já tem uma assinatura"}


def test_quem_nao_assinou_recebe_404(client: TestClient):
    client.post("/api/assinaturas", json=CORPO, headers=USUARIO)

    resposta = client.get("/api/assinaturas/minha", headers=OUTRO_USUARIO)

    assert resposta.status_code == 404
    assert resposta.json() == {"detail": "Você não tem uma assinatura"}


@pytest.mark.parametrize(
    "mudanca",
    [
        {"nome": "   "},
        {"email": "ana.email.com"},
        {"cep": "3750000"},
        {"pagamento": {"forma": "boleto"}},
        {"pagamento": {"forma": "cartao"}},
        {"pagamento": {"forma": "cartao", "numero_cartao": "4111"}},
        {"cupom": "QUALQUER"},
        {"porte": None},
    ],
)
def test_dado_invalido_responde_422_e_nao_cria_assinatura(client: TestClient, mudanca: dict):
    resposta = client.post("/api/assinaturas", json={**CORPO, **mudanca}, headers=USUARIO)

    assert resposta.status_code == 422
    assert client.get("/api/assinaturas/minha", headers=USUARIO).status_code == 404


def test_sem_login_responde_401(client: TestClient):
    assert client.post("/api/assinaturas", json=CORPO).status_code == 401
    assert client.get("/api/assinaturas/minha").status_code == 401


def test_quem_assina_vira_membro_no_carrinho(client: TestClient, session: Session):
    racao = session.scalars(
        select(ProdutoModel.id).where(ProdutoModel.nome == "Ração cães adultos 10 kg")
    ).one()
    carrinho = {"itens": [{"produto_id": racao, "quantidade": 1}]}

    antes = client.post("/api/carrinho/totais", json=carrinho, headers=USUARIO)
    client.post("/api/assinaturas", json=CORPO, headers=USUARIO)
    depois = client.post("/api/carrinho/totais", json=carrinho, headers=USUARIO)

    assert antes.json()["membro"] is False
    assert depois.json()["membro"] is True


def test_avancar_entrega_da_caixa_ate_entregue(client: TestClient):
    client.post("/api/assinaturas", json=CORPO, headers=USUARIO)
    url = "/api/assinaturas/minha/avancar-entrega"

    respostas = [client.post(url, headers=USUARIO) for _ in range(4)]

    assert [r.status_code for r in respostas] == [200, 200, 200, 409]
    assert [r.json()["entrega_atual"]["status"] for r in respostas[:3]] == [
        "Separando",
        "Enviado",
        "Entregue",
    ]
    assert respostas[3].json() == {"detail": "A caixa já foi entregue"}
    minha = client.get("/api/assinaturas/minha", headers=USUARIO)
    assert minha.json()["entrega_atual"] == {"status": "Entregue"}


def test_avancar_entrega_sem_assinatura_responde_404(client: TestClient):
    resposta = client.post("/api/assinaturas/minha/avancar-entrega", headers=USUARIO)

    assert resposta.status_code == 404
    assert resposta.json() == {"detail": "Você não tem uma assinatura"}
