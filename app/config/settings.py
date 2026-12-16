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
    # Настройки HTTP-клиента. Значения можно переопределить в .env через
    # OLLAMA__MODEL, OLLAMA__HOST, OLLAMA__PORT, OLLAMA__TIMEOUT и OLLAMA__ENABLED.
    model_config = ConfigDict(frozen=True)

    model: str = "qwen3:8b"  # Точное имя тега из ollama list; не путь к файлу весов.
    host: str = "localhost"
    port: int = 11434
    timeout: float = 300.0  # Таймаут сетевого запроса генерации в секундах.
    enabled: bool = True  # False запрещает обращения к Ollama, оставляя локальные правила.

    @property
    def base_url(self) -> str:
        # При обычном запуске это localhost:11434; Docker Compose задаёт
        # host.docker.internal, чтобы контейнер мог обратиться к Ollama на хосте.
        return f"http://{self.host}:{self.port}"


class DatabaseConfig(BaseModel):
    model_config = ConfigDict(frozen=True)

    path: str = "data/consferbek.db"


class Settings(BaseSettings):
    # Двойное подчёркивание разделяет вложенные настройки окружения:
    # OLLAMA__MODEL становится settings.ollama.model.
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
