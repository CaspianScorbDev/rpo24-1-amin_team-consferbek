"""Хранилище сохранённых конспектов (SQLite, без авторизации)."""

from __future__ import annotations

import re
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.schemas import DocumentCreate, DocumentList, DocumentOut, DocumentSummary


class DocumentStore:
    def __init__(self, path: str) -> None:
        self.path = Path(path)

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path, timeout=10)
        connection.row_factory = sqlite3.Row
        return connection

    def init(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(self._connect()) as connection, connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS documents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    source_text TEXT NOT NULL DEFAULT '',
                    result_text TEXT NOT NULL,
                    kind TEXT NOT NULL DEFAULT 'note',
                    engine TEXT,
                    created_at TEXT NOT NULL
                )
                """
            )
            connection.execute(
                "CREATE INDEX IF NOT EXISTS idx_documents_created_at "
                "ON documents(created_at DESC)"
            )

    @staticmethod
    def _preview(text: str) -> str:
        plain = re.sub(r"[#>*_`\-]+", " ", text)
        plain = re.sub(r"\s+", " ", plain).strip()
        if len(plain) > 180:
            return plain[:177].rstrip() + "…"
        return plain

    def create(self, payload: DocumentCreate) -> DocumentOut:
        created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with closing(self._connect()) as connection, connection:
            cursor = connection.execute(
                """
                INSERT INTO documents (title, source_text, result_text, kind, engine, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    payload.title.strip(),
                    payload.source_text,
                    payload.result_text,
                    payload.kind,
                    payload.engine,
                    created_at,
                ),
            )
            document_id = int(cursor.lastrowid or 0)
        return DocumentOut(
            id=document_id,
            title=payload.title.strip(),
            preview=self._preview(payload.result_text),
            source_text=payload.source_text,
            result_text=payload.result_text,
            kind=payload.kind,
            engine=payload.engine,
            created_at=created_at,
        )

    def list(self, limit: int = 50, offset: int = 0) -> DocumentList:
        with closing(self._connect()) as connection, connection:
            total = int(connection.execute("SELECT COUNT(*) FROM documents").fetchone()[0])
            rows = connection.execute(
                """
                SELECT id, title, result_text, kind, engine, created_at
                FROM documents
                ORDER BY id DESC
                LIMIT ? OFFSET ?
                """,
                (limit, offset),
            ).fetchall()
        items = [
            DocumentSummary(
                id=row["id"],
                title=row["title"],
                preview=self._preview(row["result_text"]),
                kind=row["kind"],
                engine=row["engine"],
                created_at=row["created_at"],
            )
            for row in rows
        ]
        return DocumentList(items=items, total=total)

    def get(self, document_id: int) -> DocumentOut | None:
        with closing(self._connect()) as connection, connection:
            row = connection.execute(
                "SELECT * FROM documents WHERE id = ?",
                (document_id,),
            ).fetchone()
        if row is None:
            return None
        return DocumentOut(
            id=row["id"],
            title=row["title"],
            preview=self._preview(row["result_text"]),
            source_text=row["source_text"],
            result_text=row["result_text"],
            kind=row["kind"],
            engine=row["engine"],
            created_at=row["created_at"],
        )

    def delete(self, document_id: int) -> bool:
        with closing(self._connect()) as connection, connection:
            cursor = connection.execute(
                "DELETE FROM documents WHERE id = ?",
                (document_id,),
            )
            return cursor.rowcount > 0

    def stats(self) -> dict[str, Any]:
        with closing(self._connect()) as connection, connection:
            row = connection.execute(
                "SELECT COUNT(*) AS total, COALESCE(SUM(LENGTH(result_text)), 0) AS chars "
                "FROM documents"
            ).fetchone()
        return {"total": int(row["total"]), "chars": int(row["chars"])}
