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


@router.post("/check", response_model=CheckResponse)
async def check(payload: CheckRequest) -> CheckResponse:
    return await check_text(payload)


@router.post("/structure", response_model=StructureResponse)
async def structure(payload: StructureRequest) -> StructureResponse:
    return await structure_text(payload)


@router.post("/compose", response_model=ComposeResponse)
async def compose(payload: ComposeRequest) -> ComposeResponse:
    return await compose_text(payload)
