from collections.abc import Iterator
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from ciclobox.catalogo.adapters.models import ProdutoModel
from ciclobox.contas.adapters.autenticacao import get_emissor_de_token
from ciclobox.contas.adapters.token_jwt import TokenJwt
from ciclobox.main import create_app
from ciclobox.pagamentos import facade
from ciclobox.pagamentos.adapters.models import PagamentoModel
from ciclobox.shared.database import get_session
from ciclobox.shared.erros import DadoInvalidoError

pytestmark = pytest.mark.integration

# A dependência de login só lê o token, então os ids não precisam existir em `usuarios`.
TOKENS = TokenJwt("chave-dos-testes-de-pagamentos-com-32-bytes")
USUARIO = {"Authorization": f"Bearer {TOKENS.emitir(42)}"}


@pytest.fixture
def client(session: Session) -> TestClient:
    def sessao_do_teste() -> Iterator[Session]:
        yield session

    app = create_app()
    app.dependency_overrides[get_session] = sessao_do_teste
    app.dependency_overrides[get_emissor_de_token] = lambda: TOKENS
    return TestClient(app)


def pagamentos_de(session: Session, origem: str, origem_id: int) -> list[PagamentoModel]:
    consulta = select(PagamentoModel).where(
        PagamentoModel.origem == origem, PagamentoModel.origem_id == origem_id
    )
    return list(session.scalars(consulta))


def test_fachada_grava_o_pagamento_aprovado(session: Session):
    pagamento_id = facade.registrar_pagamento(session, 42, "pedido", 7, "boleto", Decimal("54.90"))

    pagamento = session.get_one(PagamentoModel, pagamento_id)
    assert (pagamento.usuario_id, pagamento.origem, pagamento.origem_id) == (42, "pedido", 7)
    assert (pagamento.forma, pagamento.valor) == ("boleto", Decimal("54.90"))
    assert pagamento.codigo_autorizacao.startswith("SIM-")


@pytest.mark.parametrize(
    ("origem", "forma"), [("loja", "pix"), ("pedido", "cheque")], ids=["origem", "forma"]
)
def test_fachada_recusa_origem_ou_forma_desconhecida(session: Session, origem: str, forma: str):
    with pytest.raises(DadoInvalidoError, match="Pagamento inválido"):
        facade.registrar_pagamento(session, 42, origem, 7, forma, Decimal("10.00"))


def test_finalizar_pedido_registra_o_pagamento_do_total(client: TestClient, session: Session):
    racao = session.scalars(
        select(ProdutoModel.id).where(ProdutoModel.nome == "Ração cães adultos 10 kg")
    ).one()

    pedido = client.post(
        "/api/pedidos",
        headers=USUARIO,
        json={
            "itens": [{"produto_id": racao, "quantidade": 1}],
            "cep": "37500000",
            "forma_pagamento": "boleto",
        },
    ).json()

    [pagamento] = pagamentos_de(session, "pedido", pedido["id"])
    assert (pagamento.usuario_id, pagamento.forma) == (42, "boleto")
    assert pagamento.valor == Decimal(pedido["total"])


def test_assinar_registra_o_pagamento_do_total(client: TestClient, session: Session):
    corpo = {
        "pet": "gato",
        "plano": "mensal",
        "nome": "Ana Souza",
        "email": "ana@email.com",
        "cep": "37500000",
        "pagamento": {"forma": "pix"},
    }
    simulacao = client.post(
        "/api/assinaturas/simulacao", json={"pet": "gato", "plano": "mensal"}
    ).json()

    assinatura = client.post("/api/assinaturas", headers=USUARIO, json=corpo).json()

    [pagamento] = pagamentos_de(session, "assinatura", assinatura["id"])
    assert (pagamento.usuario_id, pagamento.forma) == (42, "pix")
    assert pagamento.valor == Decimal(simulacao["total"])
