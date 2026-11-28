from datetime import timedelta

import jwt
import pytest

from ciclobox.contas.adapters.token_jwt import TokenJwt
from ciclobox.contas.domain.erros import TokenInvalidoError

CHAVE = "chave-dos-testes-com-pelo-menos-32-bytes"


def test_token_emitido_devolve_o_id_do_usuario():
    tokens = TokenJwt(CHAVE)

    assert tokens.ler(tokens.emitir(42)) == 42


def test_token_vale_60_minutos():
    dados = jwt.decode(TokenJwt(CHAVE).emitir(42), CHAVE, algorithms=["HS256"])

    assert dados["sub"] == "42"
    assert dados["exp"] - dados["iat"] == 60 * 60


def test_token_expirado_nao_vale():
    token = TokenJwt(CHAVE, duracao=timedelta(minutes=-1)).emitir(42)

    with pytest.raises(TokenInvalidoError):
        TokenJwt(CHAVE).ler(token)


def test_token_assinado_com_outra_chave_nao_vale():
    token = TokenJwt("outra-chave-tambem-com-pelo-menos-32-bytes").emitir(42)

    with pytest.raises(TokenInvalidoError):
        TokenJwt(CHAVE).ler(token)


@pytest.mark.parametrize("token", ["", "nao-e-um-jwt", "a.b.c"])
def test_token_malformado_nao_vale(token: str):
    with pytest.raises(TokenInvalidoError):
        TokenJwt(CHAVE).ler(token)


def test_token_sem_id_numerico_nao_vale():
    token = jwt.encode({"sub": "ana", "exp": 9_999_999_999}, CHAVE, algorithm="HS256")

    with pytest.raises(TokenInvalidoError):
        TokenJwt(CHAVE).ler(token)
