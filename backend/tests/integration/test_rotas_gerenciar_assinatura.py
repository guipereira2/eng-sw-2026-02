import re
from collections.abc import Iterator
from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from ciclobox.assinaturas.adapters.models import AssinaturaModel
from ciclobox.assinaturas.domain.assinatura import somar_um_mes
from ciclobox.contas.adapters.autenticacao import get_emissor_de_token
from ciclobox.contas.adapters.token_jwt import TokenJwt
from ciclobox.main import create_app
from ciclobox.shared.database import get_session

pytestmark = pytest.mark.integration

# A dependência de login só lê o token, então os ids não precisam existir em `usuarios`.
TOKENS = TokenJwt("chave-dos-testes-de-gerenciar-assinatura-32b")
USUARIO = {"Authorization": f"Bearer {TOKENS.emitir(42)}"}
OUTRO_USUARIO = {"Authorization": f"Bearer {TOKENS.emitir(43)}"}

CORPO = {
    "pet": "cao",
    "porte": "medio",
    "plano": "trimestral",
    "nome": "Ana Souza",
    "email": "ana@email.com",
    "cep": "37500000",
    "pagamento": {"forma": "pix"},
}
DAQUI_A_UM_MES = somar_um_mes(date.today())
ACOES_SEM_CORPO = ["pausar", "retomar", "pular", "cancelar"]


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
def assinatura_id(client: TestClient) -> int:
    return client.post("/api/assinaturas", json=CORPO, headers=USUARIO).json()["id"]


def acao(client: TestClient, nome: str, headers: dict[str, str] = USUARIO):
    return client.post(f"/api/assinaturas/minha/{nome}", headers=headers)


# HU07: pausar e retomar


def test_pausar_e_retomar_devolvem_a_assinatura_atualizada(client: TestClient, assinatura_id: int):
    pausada = acao(client, "pausar")
    retomada = acao(client, "retomar")

    assert pausada.status_code == 200
    assert pausada.json() == {
        "id": assinatura_id,
        "status": "pausada",
        "pet": "cao",
        "porte": "medio",
        "plano": "trimestral",
        "valor_por_caixa": "84.90",
        "proxima_entrega": DAQUI_A_UM_MES.isoformat(),
        "entrega_atual": {"status": "Pago"},
    }
    assert retomada.status_code == 200
    assert retomada.json()["status"] == "ativa"
    assert retomada.json()["proxima_entrega"] == DAQUI_A_UM_MES.isoformat()
    assert client.get("/api/assinaturas/minha", headers=USUARIO).json()["status"] == "ativa"


def test_pausar_duas_vezes_responde_409(client: TestClient, assinatura_id: int):
    acao(client, "pausar")

    resposta = acao(client, "pausar")

    assert resposta.status_code == 409
    assert resposta.json() == {"detail": "Só é possível pausar uma assinatura ativa"}


def test_retomar_assinatura_ativa_responde_409(client: TestClient, assinatura_id: int):
    resposta = acao(client, "retomar")

    assert resposta.status_code == 409
    assert resposta.json() == {"detail": "Só é possível retomar uma assinatura pausada"}


def test_retomar_depois_da_data_passa_a_entrega_para_daqui_a_um_mes(
    client: TestClient, session: Session, assinatura_id: int
):
    acao(client, "pausar")
    model = session.get_one(AssinaturaModel, assinatura_id)
    model.proxima_entrega = date(2020, 1, 10)
    session.flush()

    resposta = acao(client, "retomar")

    assert resposta.json()["proxima_entrega"] == DAQUI_A_UM_MES.isoformat()


# HU08: pular a próxima caixa


def test_pular_avanca_a_entrega_um_mes(client: TestClient, assinatura_id: int):
    resposta = acao(client, "pular")

    assert resposta.status_code == 200
    assert resposta.json()["status"] == "ativa"
    assert resposta.json()["proxima_entrega"] == somar_um_mes(DAQUI_A_UM_MES).isoformat()


def test_pular_assinatura_pausada_responde_409(client: TestClient, assinatura_id: int):
    acao(client, "pausar")

    resposta = acao(client, "pular")

    assert resposta.status_code == 409
    assert resposta.json() == {"detail": "Só é possível pular a caixa de uma assinatura ativa"}


# As duas histórias


@pytest.mark.parametrize("nome", ACOES_SEM_CORPO)
def test_sem_assinatura_responde_404(client: TestClient, nome: str):
    resposta = acao(client, nome)

    assert resposta.status_code == 404
    assert resposta.json() == {"detail": "Você não tem uma assinatura"}


@pytest.mark.parametrize("nome", ACOES_SEM_CORPO)
def test_assinatura_cancelada_responde_404(
    client: TestClient, session: Session, assinatura_id: int, nome: str
):
    """A cancelada não é mais "a minha assinatura": o cliente assina de novo (HU10)."""
    session.get_one(AssinaturaModel, assinatura_id).status = "cancelada"
    session.flush()

    resposta = acao(client, nome)

    assert resposta.status_code == 404


@pytest.mark.parametrize("nome", ACOES_SEM_CORPO)
def test_so_age_na_assinatura_do_usuario_logado(
    client: TestClient, session: Session, assinatura_id: int, nome: str
):
    resposta = acao(client, nome, headers=OUTRO_USUARIO)

    assert resposta.status_code == 404
    salva = session.scalars(
        select(AssinaturaModel).where(AssinaturaModel.id == assinatura_id)
    ).one()
    assert (salva.status, salva.proxima_entrega) == ("ativa", DAQUI_A_UM_MES)


@pytest.mark.parametrize("nome", ACOES_SEM_CORPO)
def test_exige_login(client: TestClient, nome: str):
    assert client.post(f"/api/assinaturas/minha/{nome}").status_code == 401


# HU09: trocar de plano


def test_trocar_plano_muda_o_plano_e_o_valor_por_caixa(client: TestClient, assinatura_id: int):
    resposta = client.post(
        "/api/assinaturas/minha/trocar-plano", json={"plano": "anual"}, headers=USUARIO
    )

    assert resposta.status_code == 200
    assert resposta.json() == {
        "id": assinatura_id,
        "status": "ativa",
        "pet": "cao",
        "porte": "medio",
        "plano": "anual",
        "valor_por_caixa": "74.90",
        "proxima_entrega": DAQUI_A_UM_MES.isoformat(),
        "entrega_atual": {"status": "Pago"},
    }
    assert client.get("/api/assinaturas/minha", headers=USUARIO).json()["plano"] == "anual"


def test_trocar_para_o_mesmo_plano_responde_409(client: TestClient, assinatura_id: int):
    resposta = client.post(
        "/api/assinaturas/minha/trocar-plano", json={"plano": "trimestral"}, headers=USUARIO
    )

    assert resposta.status_code == 409
    assert resposta.json() == {"detail": "A assinatura já está nesse plano"}


def test_trocar_para_plano_inexistente_responde_422(client: TestClient, assinatura_id: int):
    resposta = client.post(
        "/api/assinaturas/minha/trocar-plano", json={"plano": "semanal"}, headers=USUARIO
    )

    assert resposta.status_code == 422


# HU10: cancelar


def test_cancelar_devolve_a_assinatura_cancelada_sem_proxima_entrega(
    client: TestClient, assinatura_id: int
):
    client.post("/api/assinaturas/minha/avancar-entrega", headers=USUARIO)

    resposta = acao(client, "cancelar")

    assert resposta.status_code == 200
    assert resposta.json()["status"] == "cancelada"
    assert resposta.json()["proxima_entrega"] is None
    assert resposta.json()["entrega_atual"] == {"status": "Separando"}
    assert client.get("/api/assinaturas/minha", headers=USUARIO).status_code == 404


def test_cancelar_assinatura_pausada(client: TestClient, assinatura_id: int):
    acao(client, "pausar")

    resposta = acao(client, "cancelar")

    assert resposta.status_code == 200
    assert resposta.json()["status"] == "cancelada"


def test_cancelar_de_novo_responde_404(client: TestClient, assinatura_id: int):
    """Depois de cancelada, não há mais "a minha assinatura" (o 409 fica para a entidade)."""
    acao(client, "cancelar")

    assert acao(client, "cancelar").status_code == 404


def test_assinar_de_novo_depois_de_cancelar(client: TestClient, assinatura_id: int):
    acao(client, "cancelar")

    nova = client.post("/api/assinaturas", json=CORPO, headers=USUARIO)

    assert nova.status_code == 201
    assert nova.json()["id"] != assinatura_id
    assert nova.json()["status"] == "ativa"


# HU11: histórico


def test_historico_lista_as_acoes_na_ordem(client: TestClient, assinatura_id: int):
    acao(client, "pausar")
    acao(client, "retomar")
    acao(client, "pular")
    client.post("/api/assinaturas/minha/trocar-plano", json={"plano": "anual"}, headers=USUARIO)

    resposta = client.get("/api/assinaturas/minha/historico", headers=USUARIO)

    assert resposta.status_code == 200
    assert [registro["acao"] for registro in resposta.json()] == [
        "assinou",
        "pausou",
        "retomou",
        "pulou_caixa",
        "trocou_plano",
    ]
    assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", resposta.json()[0]["data"])


def test_acao_recusada_nao_entra_no_historico(client: TestClient, assinatura_id: int):
    acao(client, "retomar")

    resposta = client.get("/api/assinaturas/minha/historico", headers=USUARIO)

    assert [registro["acao"] for registro in resposta.json()] == ["assinou"]


def test_historico_continua_visivel_depois_de_cancelar(client: TestClient, assinatura_id: int):
    acao(client, "pausar")
    acao(client, "cancelar")

    resposta = client.get("/api/assinaturas/minha/historico", headers=USUARIO)

    assert resposta.status_code == 200
    assert [registro["acao"] for registro in resposta.json()] == ["assinou", "pausou", "cancelou"]


def test_assinatura_nova_comeca_com_historico_novo(client: TestClient, assinatura_id: int):
    acao(client, "pausar")
    acao(client, "cancelar")
    client.post("/api/assinaturas", json=CORPO, headers=USUARIO)

    resposta = client.get("/api/assinaturas/minha/historico", headers=USUARIO)

    assert [registro["acao"] for registro in resposta.json()] == ["assinou"]


def test_historico_sem_assinatura_responde_404(client: TestClient):
    resposta = client.get("/api/assinaturas/minha/historico", headers=USUARIO)

    assert resposta.status_code == 404
