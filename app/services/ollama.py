"""Клиент локального Ollama без внешних зависимостей."""

from __future__ import annotations

import asyncio
import json
import re
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field

from app.config.settings import OllamaConfig, settings


class OllamaError(RuntimeError):
    """Ошибка обращения к Ollama."""


# Модели, которые по умолчанию тратят время на цепочку рассуждений.
THINKING_MODEL_HINTS = (
    "qwen3",
    "deepseek-r1",
    "deepseek-v3.1",
    "magistral",
    "phi4-reasoning",
    "reasoning",
    "qwq",
)

THINK_BLOCK_RE = re.compile(r"(?is)<think(?:ing)?\b[^>]*>.*?</think(?:ing)?>")
THINK_OPEN_RE = re.compile(r"(?is)<think(?:ing)?\b[^>]*>.*$")


def _strip_thinking(text: str) -> str:
    """Убирает блоки рассуждений, если модель вернула их в ответе."""
    cleaned = THINK_BLOCK_RE.sub("", text)
    if THINK_OPEN_RE.search(cleaned):
        cleaned = THINK_OPEN_RE.sub("", cleaned)
    return cleaned.strip()


@dataclass(slots=True)
class OllamaStatus:
    available: bool = False
    configured_model: str = ""
    model: str = ""
    model_available: bool = False
    models: list[str] = field(default_factory=list)
    message: str = ""


class OllamaService:
    def __init__(self, config: OllamaConfig) -> None:
        self.config = config
        self._status_cache: OllamaStatus | None = None
        self._status_at = 0.0
        self._lock = asyncio.Lock()

    @property
    def enabled(self) -> bool:
        return self.config.enabled

    def _get_json(self, path: str, timeout: float) -> dict:
        url = f"{self.config.base_url}{path}"
        request = urllib.request.Request(url, headers={"Accept": "application/json"})
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = response.read().decode("utf-8", errors="replace")
        return json.loads(payload)

    def _post_json(self, path: str, body: dict, timeout: float) -> dict:
        url = f"{self.config.base_url}{path}"
        data = json.dumps(body).encode("utf-8")
        request = urllib.request.Request(
            url,
            data=data,
            headers={"Content-Type": "application/json", "Accept": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                payload = response.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")[:400]
            raise OllamaError(f"Ollama вернула ошибку {exc.code}: {detail}") from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise OllamaError(f"Не удалось подключиться к Ollama: {exc}") from exc
        try:
            return json.loads(payload)
        except json.JSONDecodeError as exc:
            raise OllamaError("Ollama вернула некорректный ответ") from exc

    async def status(self, force: bool = False) -> OllamaStatus:
        if not self.enabled:
            return OllamaStatus(
                available=False,
                configured_model=self.config.model,
                model=self.config.model,
                message="Локальный ИИ отключён в настройках — работает встроенный движок.",
            )

        now = time.monotonic()
        if not force and self._status_cache and now - self._status_at < 5.0:
            return self._status_cache

        async with self._lock:
            now = time.monotonic()
            if not force and self._status_cache and now - self._status_at < 5.0:
                return self._status_cache

            try:
                payload = await asyncio.to_thread(self._get_json, "/api/tags", 2.5)
                if not isinstance(payload, dict) or not isinstance(payload.get("models"), list):
                    raise OllamaError("Некорректный список моделей")
                models = [
                    item["name"] for item in payload["models"]
                    if isinstance(item, dict) and isinstance(item.get("name"), str)
                ]
            except (OllamaError, urllib.error.URLError, TimeoutError, OSError, ValueError):
                status = OllamaStatus(
                    available=False,
                    configured_model=self.config.model,
                    model=self.config.model,
                    message="Ollama не запущена — используется встроенный локальный движок.",
                )
                self._status_cache = status
                self._status_at = now
                return status

            resolved = self.config.model
            model_available = resolved in models

            if model_available:
                message = f"Модель {resolved} готова к работе."
            elif models:
                message = (
                    f"Настроенная модель {self.config.model} не найдена. "
                    "Используется встроенный движок."
                )
            else:
                message = "В Ollama нет загруженных моделей — используется встроенный движок."

            status = OllamaStatus(
                available=model_available,
                configured_model=self.config.model,
                model=resolved,
                model_available=model_available,
                models=models,
                message=message,
            )
            self._status_cache = status
            self._status_at = now
            return status

    async def chat(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float = 0.2,
        num_predict: int = 4096,
    ) -> tuple[str, str]:
        """Возвращает (текст ответа, имя использованной модели)."""

        status = await self.status()
        if not status.available:
            raise OllamaError(status.message)

        model = status.model or self.config.model
        body: dict = {
            "model": model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_ctx": 16_384,
                "num_predict": num_predict,
            },
            "keep_alive": "30m",
        }
        if any(hint in model.lower() for hint in THINKING_MODEL_HINTS):
            # Отключаем «режим раздумия»: для корректора он бесполезен и
            # увеличивает время ответа в разы.
            body["think"] = False

        try:
            payload = await asyncio.to_thread(self._post_json, "/api/chat", body, self.config.timeout)
        except OllamaError:
            self._status_cache = None
            raise

        message = payload.get("message") if isinstance(payload, dict) else None
        if not isinstance(message, dict) or not isinstance(message.get("content"), str):
            raise OllamaError("Ollama вернула некорректный ответ.")
        if payload.get("done_reason") == "length":
            raise OllamaError("Модель не успела завершить ответ.")
        content = _strip_thinking(message["content"])
        if not content:
            raise OllamaError("Модель вернула пустой ответ.")
        return content, model


ollama_service = OllamaService(config=settings.ollama)
