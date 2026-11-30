"""O commit da requisição precisa acontecer antes de a resposta sair.

Se o commit vier depois, o front recebe o 200 de um POST, dispara o GET seguinte e pode ler
o banco ainda sem a mudança. Aqui a aplicação real roda sem o TestClient e sem trocar a
sessão, e o teste olha o banco por outra conexão no instante em que a resposta começa.
"""

import asyncio
import json
from uuid import uuid4

import pytest
from sqlalchemy import delete, select

from ciclobox.contas.adapters.models import UsuarioModel
from ciclobox.main import create_app
from ciclobox.shared.database import get_engine

pytestmark = pytest.mark.integration


def _existe_no_banco(email: str) -> bool:
    with get_engine().connect() as conexao:
        consulta = select(UsuarioModel.id).where(UsuarioModel.email == email)
        return conexao.scalar(consulta) is not None


async def _cadastrar_e_olhar_o_banco_quando_a_resposta_comeca(email: str) -> tuple[int, bool]:
    corpo = json.dumps({"nome": "Ana", "email": email, "senha": "senha12345"}).encode()
    escopo = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": "POST",
        "scheme": "http",
        "path": "/api/contas",
        "raw_path": b"/api/contas",
        "query_string": b"",
        "root_path": "",
        "headers": [(b"content-type", b"application/json"), (b"host", b"teste")],
        "client": ("127.0.0.1", 1),
        "server": ("teste", 80),
    }
    enviado = False
    visto: dict[str, object] = {}

    async def receive():
        nonlocal enviado
        if not enviado:
            enviado = True
            return {"type": "http.request", "body": corpo, "more_body": False}
        return {"type": "http.disconnect"}

    async def send(mensagem):
        if mensagem["type"] == "http.response.start":
            visto["status"] = mensagem["status"]
            visto["ja_gravado"] = _existe_no_banco(email)

    await create_app()(escopo, receive, send)
    return int(visto["status"]), bool(visto["ja_gravado"])  # pyright: ignore[reportArgumentType]


def test_cadastro_ja_esta_gravado_quando_a_resposta_comeca():
    email = f"commit.{uuid4().hex[:12]}@teste.com"
    try:
        status, ja_gravado = asyncio.run(_cadastrar_e_olhar_o_banco_quando_a_resposta_comeca(email))

        assert status == 201
        assert ja_gravado
    finally:
        with get_engine().begin() as conexao:
            conexao.execute(delete(UsuarioModel).where(UsuarioModel.email == email))
