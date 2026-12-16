"""HTTP-контракты и lifecycle с изолированной SQLite, без Ollama."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.api.server import create_app
from app.storage.documents import DocumentStore


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        store = DocumentStore(str(Path(self.folder.name) / "history.db"))
        self.store_patch = patch("app.api.server.document_store", store)
        self.store_patch.start()
        self.addCleanup(self.store_patch.stop)
        self.routes_patch = patch("app.api.v1.documents.document_store", store)
        self.routes_patch.start()
        self.addCleanup(self.routes_patch.stop)
        self.client = self.enterContext(TestClient(create_app()))

    def test_health_and_local_compose(self):
        self.assertEqual(self.client.get("/api/v1/health").json()["status"], "ok")
        response = self.client.post(
            "/api/v1/compose", json={"text": "Превет,мир!", "mode": "local"}
        )
        self.assertEqual(response.status_code, 200)
        result = response.json()
        self.assertEqual(result["check"]["corrected"], "Привет, мир!")
        self.assertEqual(result["structure"]["engine"], "local")

    def test_validation(self):
        for text in ("  ", "x" * 10001):
            response = self.client.post("/api/v1/check", json={"text": text, "mode": "local"})
            self.assertEqual(response.status_code, 422)
        self.assertEqual(self.client.get("/api/v1/documents?offset=-1").status_code, 422)

    def test_document_lifecycle_and_pagination(self):
        ids = []
        for title in ("Первая", "Вторая", "Третья"):
            response = self.client.post(
                "/api/v1/documents", json={"title": title, "result_text": "Ответ"}
            )
            self.assertEqual(response.status_code, 201)
            ids.append(response.json()["id"])
        page = self.client.get("/api/v1/documents?limit=1&offset=1").json()
        self.assertEqual(page["total"], 3)
        self.assertEqual(page["items"][0]["id"], ids[1])
        self.assertEqual(self.client.get(f"/api/v1/documents/{ids[0]}").json()["title"], "Первая")
        deleted = self.client.delete(f"/api/v1/documents/{ids[0]}")
        self.assertEqual(deleted.status_code, 204)
        self.assertEqual(deleted.content, b"")
        self.assertEqual(self.client.get(f"/api/v1/documents/{ids[0]}").status_code, 404)
        self.assertEqual(self.client.delete(f"/api/v1/documents/{ids[0]}").status_code, 404)
