from fastapi import APIRouter

from app.schemas import StatusResponse
from app.services.ollama import ollama_service

router = APIRouter(tags=["service"])


@router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "service": "consferbek"}


@router.get("/status", response_model=StatusResponse)
async def status() -> StatusResponse:
    info = await ollama_service.status()
    return StatusResponse(
        ready=True,
        engine="llm" if info.available else "local",
        ollama_available=info.available,
        model=info.model or info.configured_model,
        model_available=info.model_available,
        available_models=info.models,
        message=info.message,
    )
