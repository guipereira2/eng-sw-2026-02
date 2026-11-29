from ciclobox.contas.adapters.hash_de_senha import HashArgon2


def test_hash_nao_e_a_senha_e_confere_a_certa():
    hash_de_senha = HashArgon2()

    senha_hash = hash_de_senha.gerar("minhasenha123")

    assert senha_hash != "minhasenha123"
    assert senha_hash.startswith("$argon2")
    assert hash_de_senha.conferir("minhasenha123", senha_hash)


def test_hash_recusa_a_senha_errada():
    hash_de_senha = HashArgon2()

    assert not hash_de_senha.conferir("senhaerrada", hash_de_senha.gerar("minhasenha123"))
