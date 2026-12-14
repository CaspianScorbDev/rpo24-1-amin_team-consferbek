from fastapi import APIRouter, HTTPException, Query

from app.schemas import DocumentCreate, DocumentList, DocumentOut
from app.storage import document_store

router = APIRouter(prefix="/documents", tags=["documents"])


@router.get("", response_model=DocumentList)
async def list_documents(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> DocumentList:
    return document_store.list(limit=limit, offset=offset)


@router.post("", response_model=DocumentOut, status_code=201)
async def create_document(payload: DocumentCreate) -> DocumentOut:
    return document_store.create(payload)


@router.get("/{document_id}", response_model=DocumentOut)
async def get_document(document_id: int) -> DocumentOut:
    document = document_store.get(document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Документ не найден")
    return document


@router.delete("/{document_id}", status_code=204)
async def delete_document(document_id: int) -> None:
    if not document_store.delete(document_id):
        raise HTTPException(status_code=404, detail="Документ не найден")
