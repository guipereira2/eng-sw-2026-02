from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from ciclobox.main import create_app
from ciclobox.shared.database import get_session

pytestmark = pytest.mark.integration

# Contagens do seed (migration 20261125_0713_cria_tabela_produtos): 6 de cão, 6 de gato e
# 4 de ambos. Higiene: areia (gato), tapete (cão), shampoo e escova (ambos).


@pytest.fixture
def client(session: Session) -> TestClient:
    def sessao_do_teste() -> Iterator[Session]:
        yield session

    app = create_app()
    app.dependency_overrides[get_session] = sessao_do_teste
    return TestClient(app)


def nomes(resposta) -> set[str]:
    return {produto["nome"] for produto in resposta.json()}


def test_sem_filtro_lista_os_16_produtos_sem_login(client: TestClient):
    resposta = client.get("/api/produtos")

    assert resposta.status_code == 200
    assert len(resposta.json()) == 16


def test_formato_de_cada_produto(client: TestClient):
    racao = next(p for p in client.get("/api/produtos").json() if p["nome"].startswith("Ração c"))

    assert {k: v for k, v in racao.items() if k != "id"} == {
        "nome": "Ração cães adultos 10 kg",
        "pet": "cao",
        "categoria": "Alimentação",
        "preco": "189.90",
        "aceita_programada": True,
    }


@pytest.mark.parametrize(("pet", "outro"), [("cao", "gato"), ("gato", "cao")])
def test_filtro_de_pet_traz_ambos_e_nao_traz_o_outro(client: TestClient, pet: str, outro: str):
    produtos = client.get("/api/produtos", params={"pet": pet}).json()

    assert len(produtos) == 10
    assert {p["pet"] for p in produtos} == {pet, "ambos"}
    assert outro not in {p["pet"] for p in produtos}


def test_filtro_de_categoria_com_acento(client: TestClient):
    resposta = client.get("/api/produtos", params={"categoria": "Acessórios"})

    assert resposta.status_code == 200
    assert nomes(resposta) == {
        "Comedouro de inox",
        "Guia retrátil 5 m",
        "Arranhador de papelão",
        "Caminha redonda",
    }


def test_filtros_de_pet_e_categoria_juntos(client: TestClient):
    resposta = client.get("/api/produtos", params={"pet": "gato", "categoria": "Higiene"})

    assert nomes(resposta) == {
        "Areia sanitária 4 kg",
        "Shampoo neutro 500 ml",
        "Escova de silicone",
    }


@pytest.mark.parametrize("params", [{"pet": "ambos"}, {"pet": "peixe"}, {"categoria": "Roupas"}])
def test_filtro_invalido_responde_422(client: TestClient, params: dict):
    assert client.get("/api/produtos", params=params).status_code == 422


def test_detalhe_do_produto(client: TestClient):
    primeiro = client.get("/api/produtos").json()[0]

    resposta = client.get(f"/api/produtos/{primeiro['id']}")

    assert resposta.status_code == 200
    assert resposta.json() == primeiro


def test_produto_inexistente_responde_404(client: TestClient):
    resposta = client.get("/api/produtos/999999")

    assert resposta.status_code == 404
    assert resposta.json() == {"detail": "Produto não encontrado"}
