from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints, field_validator

MAX_TEXT_LENGTH = 10_000

EngineMode = Literal["auto", "llm", "local"]
EngineName = Literal["llm", "local"]
CheckDepth = Literal["spelling", "punctuation", "style"]
NoteStyle = Literal["academic", "summary", "detailed"]
DocumentKind = Literal["note", "check"]


class TextRequest(BaseModel):
    text: str = Field(min_length=1, max_length=MAX_TEXT_LENGTH)
    mode: EngineMode = "auto"

    @field_validator("text")
    @classmethod
    def _not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Текст не может быть пустым")
        return value


class CheckRequest(TextRequest):
    depth: CheckDepth = "punctuation"
    protected_terms: list[
        Annotated[
            str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)
        ]
    ] = Field(default_factory=list, max_length=100)


class StructureRequest(TextRequest):
    # После исправления пробелов исходный черновик может стать длиннее 10 000.
    text: str = Field(min_length=1, max_length=MAX_TEXT_LENGTH * 2)
    title: str | None = Field(default=None, max_length=120)
    style: NoteStyle = "academic"


class ComposeRequest(CheckRequest):
    title: str | None = Field(default=None, max_length=120)
    style: NoteStyle = "academic"


class EditOut(BaseModel):
    id: int
    start: int
    end: int
    original: str
    replacement: str
    type: str
    label: str
    reason: str


class EditCounts(BaseModel):
    total: int = 0
    spelling: int = 0
    punctuation: int = 0
    spacing: int = 0
    case: int = 0
    wording: int = 0


class EngineInfo(BaseModel):
    engine: EngineName
    model: str | None = None
    elapsed_ms: int = 0
    warnings: list[str] = Field(default_factory=list)


class CheckResponse(EngineInfo):
    original: str
    corrected: str
    edits: list[EditOut]
    counts: EditCounts
    summary: str


class StructureResponse(EngineInfo):
    title: str
    markdown: str
    source_chars: int


class ComposeResponse(BaseModel):
    check: CheckResponse
    structure: StructureResponse


class StatusResponse(BaseModel):
    ready: bool
    engine: EngineName
    ollama_available: bool
    model: str
    model_available: bool
    available_models: list[str] = Field(default_factory=list)
    message: str
    max_text_length: int = MAX_TEXT_LENGTH


class DocumentCreate(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    source_text: str = Field(default="", max_length=MAX_TEXT_LENGTH * 2)
    result_text: str = Field(min_length=1, max_length=MAX_TEXT_LENGTH * 20)
    kind: DocumentKind = "note"
    engine: str | None = Field(default=None, max_length=64)

    @field_validator("title", "result_text")
    @classmethod
    def _not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Поле не может быть пустым")
        return value


class DocumentSummary(BaseModel):
    id: int
    title: str
    preview: str
    kind: str
    engine: str | None = None
    created_at: str


class DocumentOut(DocumentSummary):
    source_text: str
    result_text: str


class DocumentList(BaseModel):
    items: list[DocumentSummary]
    total: int
