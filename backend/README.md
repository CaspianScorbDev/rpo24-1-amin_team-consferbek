# Серверная часть

Исходный код FastAPI находится в [app](../app/). Сервер запускается из корня проекта, где лежат `pyproject.toml` и `uv.lock`.

```powershell
uv sync --locked
uv run uvicorn app.main:app --reload
```

[Инструкция по установке и проверке Ollama](../README.md) и [документация работающего API](http://127.0.0.1:8000/docs).
