from logging.config import fileConfig

from alembic import context

# Cada módulo com tabela importa o seu models.py aqui, senão o Alembic não enxerga a tabela.
import ciclobox.assinaturas.adapters.models  # noqa: F401
import ciclobox.catalogo.adapters.models  # noqa: F401
import ciclobox.contas.adapters.models  # noqa: F401
import ciclobox.pagamentos.adapters.models  # noqa: F401
import ciclobox.pedidos.adapters.models  # noqa: F401
from ciclobox.shared.config import get_settings
from ciclobox.shared.database import Base, get_engine

if context.config.config_file_name is not None:
    fileConfig(context.config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(
        url=get_settings().database_url,
        target_metadata=target_metadata,
        literal_binds=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    with get_engine().connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
