from datetime import date

from ciclobox.pedidos.domain.compra_programada import CompraProgramada
from ciclobox.pedidos.ports import CompraProgramadaRepository
from ciclobox.shared.erros import NaoEncontradoError


def _buscar_do_usuario(
    usuario_id: int, compra_id: int, compras: CompraProgramadaRepository
) -> CompraProgramada:
    """Compra programada de outro usuário responde como se não existisse."""
    compra = compras.buscar_por_id(compra_id)
    if compra is None or compra.usuario_id != usuario_id:
        raise NaoEncontradoError("Compra programada não encontrada")
    return compra


def pausar_compra_programada(
    usuario_id: int, compra_id: int, compras: CompraProgramadaRepository
) -> CompraProgramada:
    """HU17."""
    compra = _buscar_do_usuario(usuario_id, compra_id, compras)
    compra.pausar()
    return compras.salvar(compra)


def retomar_compra_programada(
    usuario_id: int, compra_id: int, hoje: date, compras: CompraProgramadaRepository
) -> CompraProgramada:
    """HU17."""
    compra = _buscar_do_usuario(usuario_id, compra_id, compras)
    compra.retomar(hoje)
    return compras.salvar(compra)


def pular_entrega_programada(
    usuario_id: int, compra_id: int, compras: CompraProgramadaRepository
) -> CompraProgramada:
    """HU17."""
    compra = _buscar_do_usuario(usuario_id, compra_id, compras)
    compra.pular()
    return compras.salvar(compra)


def cancelar_compra_programada(
    usuario_id: int, compra_id: int, compras: CompraProgramadaRepository
) -> CompraProgramada:
    """HU17."""
    compra = _buscar_do_usuario(usuario_id, compra_id, compras)
    compra.cancelar()
    return compras.salvar(compra)


def trocar_frequencia_programada(
    usuario_id: int,
    compra_id: int,
    nova_frequencia: int,
    hoje: date,
    compras: CompraProgramadaRepository,
) -> CompraProgramada:
    """HU18."""
    compra = _buscar_do_usuario(usuario_id, compra_id, compras)
    compra.trocar_frequencia(nova_frequencia, hoje)
    return compras.salvar(compra)
