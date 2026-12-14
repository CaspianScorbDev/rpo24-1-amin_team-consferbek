from functools import lru_cache

from pydantic import BaseModel, ConfigDict, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class ApplicationConfig(BaseModel):
    model_config = ConfigDict(frozen=True)

    name: str = "КонсферБек"
    port: int = 8000
    host: str = "0.0.0.0"
    allowed_hosts: list[str] = Field(default_factory=lambda: ["*"])


class OllamaConfig(BaseModel):
    model_config = ConfigDict(frozen=True)

    model: str = "qwen3:8b"
    host: str = "localhost"
    port: int = 11434
    timeout: float = 300.0
    enabled: bool = True

    @property
    def base_url(self) -> str:
        return f"http://{self.host}:{self.port}"


class DatabaseConfig(BaseModel):
    model_config = ConfigDict(frozen=True)

    path: str = "data/consferbek.db"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_nested_delimiter="__",
        extra="forbid",
        frozen=True,
        case_sensitive=False,
    )

    application: ApplicationConfig = Field(default_factory=ApplicationConfig)
    ollama: OllamaConfig = Field(default_factory=OllamaConfig)
    database: DatabaseConfig = Field(default_factory=DatabaseConfig)

    def __repr__(self) -> str:
        return (
            f"Settings(app={self.application.name!r}:{self.application.port}, "
            f"ollama={self.ollama.model!r}@{self.ollama.host}:{self.ollama.port}, "
            f"db={self.database.path!r})"
        )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
