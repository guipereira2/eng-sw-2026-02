from ciclobox.pedidos.domain.compra_programada import CompraProgramada, visiveis_para_o_cliente
from ciclobox.pedidos.ports import CompraProgramadaRepository


def listar_compras_programadas(
    usuario_id: int, compras_programadas: CompraProgramadaRepository
) -> list[CompraProgramada]:
    """HU16. Só as do usuário, sem as canceladas."""
    return visiveis_para_o_cliente(compras_programadas.listar_do_usuario(usuario_id))
