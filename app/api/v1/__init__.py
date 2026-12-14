from fastapi import APIRouter

from . import documents, health, processing

router = APIRouter(prefix="/api/v1")
router.include_router(health.router)
router.include_router(processing.router)
router.include_router(documents.router)

__all__ = ["router"]
