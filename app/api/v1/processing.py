from fastapi import APIRouter

from app.schemas import (
    CheckRequest,
    CheckResponse,
    ComposeRequest,
    ComposeResponse,
    StructureRequest,
    StructureResponse,
)
from app.services.processor import check_text, compose_text, structure_text

router = APIRouter(tags=["processing"])

# Точки входа для интерфейса и внешних клиентов. FastAPI проверяет JSON по схеме
# до вызова обработчика; выбор модели, промпты и fallback находятся в processor.py.

@router.post("/check", response_model=CheckResponse)
async def check(payload: CheckRequest) -> CheckResponse:
    # Вернуть исправленный текст и позиции отдельных правок для подтверждения в UI.
    return await check_text(payload)


@router.post("/structure", response_model=StructureResponse)
async def structure(payload: StructureRequest) -> StructureResponse:
    # Оформить переданный текст в Markdown; этот маршрут сам не вызывает /check.
    return await structure_text(payload)


@router.post("/compose", response_model=ComposeResponse)
async def compose(payload: ComposeRequest) -> ComposeResponse:
    # Объединённый сценарий: сначала исправления, затем конспект из исправленного текста.
    return await compose_text(payload)
