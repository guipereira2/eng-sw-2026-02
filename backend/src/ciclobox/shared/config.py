from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    # Chave que assina os tokens de login. O padrão serve só para desenvolvimento e para o CI:
    # fora disso, definir JWT_SECRET no .env com um texto longo e aleatório.
    jwt_secret: str = "ciclobox-chave-de-desenvolvimento-troque-no-env"  # noqa: S105 - só dev


@lru_cache
def get_settings() -> Settings:
    return Settings()  # pyright: ignore[reportCallIssue]
