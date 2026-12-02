from datetime import date
from typing import Annotated

from fastapi import APIRouter, Path, status

from ciclobox.contas.facade import UsuarioLogado, UsuarioLogadoOpcional
from ciclobox.pedidos.adapters.compra_programada_repository import (
    SqlAlchemyCompraProgramadaRepository,
)
from ciclobox.pedidos.adapters.integracoes import (
    CatalogoViaFachada,
    ClubeViaFachada,
    PagamentosViaFachada,
)
from ciclobox.pedidos.adapters.pedido_repository import SqlAlchemyPedidoRepository
from ciclobox.pedidos.adapters.schemas import (
    CarrinhoEntrada,
    CompraProgramadaResposta,
    FinalizarPedidoEntrada,
    PedidoResposta,
    TotaisResposta,
    TrocarFrequenciaEntrada,
)
from ciclobox.pedidos.application.alterar_compra_programada import (
    cancelar_compra_programada,
    pausar_compra_programada,
    pular_entrega_programada,
    retomar_compra_programada,
    trocar_frequencia_programada,
)
from ciclobox.pedidos.application.avancar_status_pedido import avancar_status_pedido
from ciclobox.pedidos.application.calcular_totais import calcular_totais_do_carrinho
from ciclobox.pedidos.application.finalizar_pedido import finalizar_pedido
from ciclobox.pedidos.application.listar_compras_programadas import listar_compras_programadas
from ciclobox.pedidos.application.listar_pedidos import listar_pedidos
from ciclobox.pedidos.domain.carrinho import ItemCarrinho
from ciclobox.pedidos.domain.pedido import FormaPagamento
from ciclobox.shared.database import Sessao

router = APIRouter(prefix="/api", tags=["pedidos"])

# Limite do integer do Postgres: id maior responde 422 em vez de estourar a consulta.
IdCompraProgramada = Annotated[int, Path(ge=1, le=2_147_483_647)]


def _itens(corpo: CarrinhoEntrada) -> list[ItemCarrinho]:
    return [
        ItemCarrinho(item.produto_id, item.quantidade, item.frequencia_dias) for item in corpo.itens
    ]


@router.post("/carrinho/totais")
def calcular_totais(
    corpo: CarrinhoEntrada, session: Sessao, usuario_id: UsuarioLogadoOpcional
) -> TotaisResposta:
    resumo = calcular_totais_do_carrinho(
        _itens(corpo), usuario_id, CatalogoViaFachada(session), ClubeViaFachada(session)
    )
    totais = resumo.totais
    return TotaisResposta(
        subtotal=totais.subtotal,
        desconto_programada=totais.desconto_programada,
        desconto_membro=totais.desconto_membro,
        frete=totais.frete,
        total=totais.total,
        membro=resumo.membro,
    )


@router.post("/pedidos", status_code=status.HTTP_201_CREATED)
def criar_pedido(
    corpo: FinalizarPedidoEntrada, session: Sessao, usuario_id: UsuarioLogado
) -> PedidoResposta:
    pedido = finalizar_pedido(
        usuario_id=usuario_id,
        itens=_itens(corpo),
        cep=corpo.cep,
        forma_pagamento=FormaPagamento(corpo.forma_pagamento),
        hoje=date.today(),
        catalogo=CatalogoViaFachada(session),
        clube=ClubeViaFachada(session),
        pedidos=SqlAlchemyPedidoRepository(session),
        compras_programadas=SqlAlchemyCompraProgramadaRepository(session),
        pagamentos=PagamentosViaFachada(session),
    )
    return PedidoResposta.de(pedido)


@router.get("/pedidos")
def listar_meus_pedidos(session: Sessao, usuario_id: UsuarioLogado) -> list[PedidoResposta]:
    pedidos = listar_pedidos(usuario_id, SqlAlchemyPedidoRepository(session))
    return [PedidoResposta.de(pedido) for pedido in pedidos]


@router.post("/pedidos/{pedido_id}/avancar-status")
def avancar_status(pedido_id: int, session: Sessao, usuario_id: UsuarioLogado) -> PedidoResposta:
    pedido = avancar_status_pedido(usuario_id, pedido_id, SqlAlchemyPedidoRepository(session))
    return PedidoResposta.de(pedido)


@router.get("/compras-programadas")
def listar_minhas_compras_programadas(
    session: Sessao, usuario_id: UsuarioLogado
) -> list[CompraProgramadaResposta]:
    compras = listar_compras_programadas(usuario_id, SqlAlchemyCompraProgramadaRepository(session))
    return [CompraProgramadaResposta.de(compra) for compra in compras]


@router.post("/compras-programadas/{compra_id}/pausar")
def pausar(
    compra_id: IdCompraProgramada, session: Sessao, usuario_id: UsuarioLogado
) -> CompraProgramadaResposta:
    compras = SqlAlchemyCompraProgramadaRepository(session)
    return CompraProgramadaResposta.de(pausar_compra_programada(usuario_id, compra_id, compras))


@router.post("/compras-programadas/{compra_id}/retomar")
def retomar(
    compra_id: IdCompraProgramada, session: Sessao, usuario_id: UsuarioLogado
) -> CompraProgramadaResposta:
    compras = SqlAlchemyCompraProgramadaRepository(session)
    compra = retomar_compra_programada(usuario_id, compra_id, date.today(), compras)
    return CompraProgramadaResposta.de(compra)


@router.post("/compras-programadas/{compra_id}/pular")
def pular(
    compra_id: IdCompraProgramada, session: Sessao, usuario_id: UsuarioLogado
) -> CompraProgramadaResposta:
    compras = SqlAlchemyCompraProgramadaRepository(session)
    return CompraProgramadaResposta.de(pular_entrega_programada(usuario_id, compra_id, compras))


@router.post("/compras-programadas/{compra_id}/cancelar")
def cancelar(
    compra_id: IdCompraProgramada, session: Sessao, usuario_id: UsuarioLogado
) -> CompraProgramadaResposta:
    compras = SqlAlchemyCompraProgramadaRepository(session)
    return CompraProgramadaResposta.de(cancelar_compra_programada(usuario_id, compra_id, compras))


@router.post("/compras-programadas/{compra_id}/trocar-frequencia")
def trocar_frequencia(
    compra_id: IdCompraProgramada,
    corpo: TrocarFrequenciaEntrada,
    session: Sessao,
    usuario_id: UsuarioLogado,
) -> CompraProgramadaResposta:
    compras = SqlAlchemyCompraProgramadaRepository(session)
    compra = trocar_frequencia_programada(
        usuario_id, compra_id, corpo.frequencia_dias, date.today(), compras
    )
    return CompraProgramadaResposta.de(compra)
