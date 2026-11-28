"""Erros de autenticação.

Não herdam de `ErroDeDominio` de propósito: viram `401`, que o `shared/http.py` não trata. Quem
converte é a camada HTTP de `contas` (`adapters/autenticacao.py` e `adapters/rotas.py`).
"""


class CredenciaisInvalidasError(Exception):
    """E-mail ou senha errados. Não diz qual dos dois."""


class TokenInvalidoError(Exception):
    """Token malformado, com assinatura errada ou expirado."""
