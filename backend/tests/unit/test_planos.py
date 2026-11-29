from fastapi.testclient import TestClient

from ciclobox.main import create_app


def test_lista_os_planos_no_formato_do_backlog():
    response = TestClient(create_app()).get("/api/planos")

    assert response.status_code == 200
    assert response.json() == [
        {
            "codigo": "mensal",
            "nome": "Mensal",
            "preco_caixa": "89.90",
            "caixas_por_cobranca": 1,
            "frete_gratis": False,
        },
        {
            "codigo": "trimestral",
            "nome": "Trimestral",
            "preco_caixa": "79.90",
            "caixas_por_cobranca": 3,
            "frete_gratis": False,
        },
        {
            "codigo": "anual",
            "nome": "Anual",
            "preco_caixa": "69.90",
            "caixas_por_cobranca": 12,
            "frete_gratis": True,
        },
    ]
