from datetime import date

from ciclobox.pedidos.domain.compra_programada import (
    CompraProgramada,
    StatusCompraProgramada,
    visiveis_para_o_cliente,
)


def compra(
    id: int,
    proxima_entrega: date,
    status: StatusCompraProgramada = StatusCompraProgramada.ATIVA,
) -> CompraProgramada:
    return CompraProgramada(
        id=id,
        usuario_id=5,
        produto_id=1,
        pedido_origem_id=10,
        nome_produto="Ração cães adultos 10 kg",
        quantidade=1,
        frequencia_dias=30,
        proxima_entrega=proxima_entrega,
        status=status,
    )


def test_canceladas_nao_aparecem():
    ativa = compra(1, date(2026, 12, 30))
    pausada = compra(2, date(2026, 12, 30), StatusCompraProgramada.PAUSADA)
    cancelada = compra(3, date(2026, 12, 30), StatusCompraProgramada.CANCELADA)

    assert visiveis_para_o_cliente([ativa, pausada, cancelada]) == [ativa, pausada]


def test_proxima_entrega_mais_perto_vem_primeiro():
    janeiro = compra(1, date(2027, 1, 14))
    dezembro = compra(2, date(2026, 12, 30))

    assert visiveis_para_o_cliente([janeiro, dezembro]) == [dezembro, janeiro]


def test_mesma_data_desempata_pela_mais_antiga():
    mais_nova = compra(2, date(2026, 12, 30))
    mais_antiga = compra(1, date(2026, 12, 30))

    assert visiveis_para_o_cliente([mais_nova, mais_antiga]) == [mais_antiga, mais_nova]


def test_sem_compras_devolve_lista_vazia():
    assert visiveis_para_o_cliente([]) == []
