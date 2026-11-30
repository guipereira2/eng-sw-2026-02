import re
from collections.abc import Iterator
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from ciclobox.catalogo.adapters.models import ProdutoModel
from ciclobox.contas.adapters.autenticacao import get_emissor_de_token
from ciclobox.contas.adapters.token_jwt import TokenJwt
from ciclobox.main import create_app
from ciclobox.pedidos.adapters.models import CompraProgramadaModel
from ciclobox.shared.database import get_session

pytestmark = pytest.mark.integration

# A dependência de login só lê o token, então os ids não precisam existir em `usuarios`.
TOKENS = TokenJwt("chave-dos-testes-de-pedidos-com-32-bytes")
USUARIO = {"Authorization": f"Bearer {TOKENS.emitir(42)}"}
OUTRO_USUARIO = {"Authorization": f"Bearer {TOKENS.emitir(43)}"}


@pytest.fixture
def client(session: Session) -> TestClient:
    """Cliente da API usando a sessão do teste, que desfaz tudo no fim."""

    def sessao_do_teste() -> Iterator[Session]:
        yield session

    app = create_app()
    app.dependency_overrides[get_session] = sessao_do_teste
    app.dependency_overrides[get_emissor_de_token] = lambda: TOKENS
    return TestClient(app)


def id_do_produto(session: Session, nome: str) -> int:
    return session.scalars(select(ProdutoModel.id).where(ProdutoModel.nome == nome)).one()


@pytest.fixture
def racao(session: Session) -> int:
    return id_do_produto(session, "Ração cães adultos 10 kg")


@pytest.fixture
def bifinho(session: Session) -> int:
    return id_do_produto(session, "Bifinho de carne 500 g")


def corpo_pedido(*itens: dict) -> dict:
    return {"itens": list(itens), "cep": "37500000", "forma_pagamento": "pix"}


def test_totais_do_carrinho(client: TestClient, racao: int, bifinho: int):
    resposta = client.post(
        "/api/carrinho/totais",
        json={
            "itens": [
                {"produto_id": racao, "quantidade": 1, "frequencia_dias": 30},
                {"produto_id": bifinho, "quantidade": 2, "frequencia_dias": None},
            ]
        },
    )

    assert resposta.status_code == 200
    assert resposta.json() == {
        "subtotal": "255.70",
        "desconto_programada": "9.50",
        "desconto_membro": "0.00",
        "frete": "14.90",
        "total": "261.10",
        "membro": False,
    }


def test_totais_recusa_programada_em_produto_que_nao_aceita(client: TestClient, bifinho: int):
    resposta = client.post(
        "/api/carrinho/totais",
        json={"itens": [{"produto_id": bifinho, "quantidade": 1, "frequencia_dias": 30}]},
    )

    assert resposta.status_code == 422
    assert resposta.json() == {"detail": "Bifinho de carne 500 g não aceita compra programada"}


def test_finalizar_pedido_cria_pedido_pago_e_compra_programada(
    client: TestClient, session: Session, racao: int, bifinho: int
):
    resposta = client.post(
        "/api/pedidos",
        headers=USUARIO,
        json=corpo_pedido(
            {"produto_id": racao, "quantidade": 1, "frequencia_dias": 30},
            {"produto_id": bifinho, "quantidade": 2},
        ),
    )

    assert resposta.status_code == 201
    pedido = resposta.json()
    assert pedido["status"] == "Pago"
    assert pedido["total"] == "261.10"
    assert [item["nome"] for item in pedido["itens"]] == [
        "Ração cães adultos 10 kg",
        "Bifinho de carne 500 g",
    ]

    compras = session.scalars(
        select(CompraProgramadaModel).where(CompraProgramadaModel.pedido_origem_id == pedido["id"])
    ).all()
    assert [(c.produto_id, c.frequencia_dias, c.status) for c in compras] == [(racao, 30, "ativa")]


def test_finalizar_pedido_exige_usuario(client: TestClient, racao: int):
    resposta = client.post(
        "/api/pedidos", json=corpo_pedido({"produto_id": racao, "quantidade": 1})
    )

    assert resposta.status_code == 401


def test_criado_em_sai_em_utc_sem_microssegundos(client: TestClient, racao: int):
    pedido = client.post(
        "/api/pedidos", headers=USUARIO, json=corpo_pedido({"produto_id": racao, "quantidade": 1})
    ).json()

    assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", pedido["criado_em"])


@pytest.mark.parametrize(
    "alteracao",
    [{"itens": []}, {"cep": "3750000"}, {"forma_pagamento": "dinheiro"}],
)
def test_finalizar_pedido_valida_entrada(client: TestClient, racao: int, alteracao: dict):
    corpo = corpo_pedido({"produto_id": racao, "quantidade": 1}) | alteracao

    resposta = client.post("/api/pedidos", headers=USUARIO, json=corpo)

    assert resposta.status_code == 422


def test_quantidade_acima_do_limite_responde_422_e_nao_500(client: TestClient, racao: int):
    resposta = client.post(
        "/api/pedidos",
        headers=USUARIO,
        json=corpo_pedido({"produto_id": racao, "quantidade": 1_000_000}),
    )

    assert resposta.status_code == 422


def test_listar_mostra_so_os_pedidos_do_usuario_do_mais_novo_para_o_mais_antigo(
    client: TestClient, racao: int, bifinho: int
):
    primeiro = client.post(
        "/api/pedidos", headers=USUARIO, json=corpo_pedido({"produto_id": racao, "quantidade": 1})
    ).json()
    segundo = client.post(
        "/api/pedidos", headers=USUARIO, json=corpo_pedido({"produto_id": bifinho, "quantidade": 1})
    ).json()
    client.post(
        "/api/pedidos",
        headers=OUTRO_USUARIO,
        json=corpo_pedido({"produto_id": racao, "quantidade": 1}),
    )

    resposta = client.get("/api/pedidos", headers=USUARIO)

    assert resposta.status_code == 200
    assert [p["id"] for p in resposta.json()] == [segundo["id"], primeiro["id"]]


def test_avancar_status_ate_entregue_e_depois_409(client: TestClient, racao: int):
    pedido = client.post(
        "/api/pedidos", headers=USUARIO, json=corpo_pedido({"produto_id": racao, "quantidade": 1})
    ).json()
    url = f"/api/pedidos/{pedido['id']}/avancar-status"

    status_vistos = [client.post(url, headers=USUARIO).json()["status"] for _ in range(3)]
    depois_de_entregue = client.post(url, headers=USUARIO)

    assert status_vistos == ["Separando", "Enviado", "Entregue"]
    assert depois_de_entregue.status_code == 409
    assert depois_de_entregue.json() == {"detail": "O pedido já foi entregue"}


def test_avancar_status_de_pedido_de_outro_usuario_responde_404(client: TestClient, racao: int):
    pedido = client.post(
        "/api/pedidos", headers=USUARIO, json=corpo_pedido({"produto_id": racao, "quantidade": 1})
    ).json()

    resposta = client.post(f"/api/pedidos/{pedido['id']}/avancar-status", headers=OUTRO_USUARIO)

    assert resposta.status_code == 404


def test_compras_programadas_exige_login(client: TestClient):
    resposta = client.get("/api/compras-programadas")

    assert resposta.status_code == 401


def test_compras_programadas_sem_nenhuma_devolve_lista_vazia(client: TestClient):
    resposta = client.get("/api/compras-programadas", headers=USUARIO)

    assert resposta.status_code == 200
    assert resposta.json() == []


def test_compras_programadas_do_usuario_sem_canceladas_e_pela_proxima_entrega(
    client: TestClient, session: Session, racao: int
):
    areia = id_do_produto(session, "Areia sanitária 4 kg")
    ossinho = id_do_produto(session, "Ossinho de frango 200 g")
    client.post(
        "/api/pedidos",
        headers=USUARIO,
        json=corpo_pedido(
            {"produto_id": racao, "quantidade": 2, "frequencia_dias": 60},
            {"produto_id": areia, "quantidade": 1, "frequencia_dias": 30},
            {"produto_id": ossinho, "quantidade": 1, "frequencia_dias": 45},
        ),
    )
    client.post(
        "/api/pedidos",
        headers=OUTRO_USUARIO,
        json=corpo_pedido({"produto_id": racao, "quantidade": 1, "frequencia_dias": 30}),
    )
    cancelada = session.scalars(
        select(CompraProgramadaModel).where(CompraProgramadaModel.produto_id == ossinho)
    ).one()
    cancelada.status = "cancelada"
    session.flush()

    resposta = client.get("/api/compras-programadas", headers=USUARIO)

    assert resposta.status_code == 200
    hoje = date.today()
    assert [{k: v for k, v in compra.items() if k != "id"} for compra in resposta.json()] == [
        {
            "produto_id": areia,
            "nome_produto": "Areia sanitária 4 kg",
            "quantidade": 1,
            "frequencia_dias": 30,
            "status": "ativa",
            "proxima_entrega": (hoje + timedelta(days=30)).isoformat(),
        },
        {
            "produto_id": racao,
            "nome_produto": "Ração cães adultos 10 kg",
            "quantidade": 2,
            "frequencia_dias": 60,
            "status": "ativa",
            "proxima_entrega": (hoje + timedelta(days=60)).isoformat(),
        },
    ]
