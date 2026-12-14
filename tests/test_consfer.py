"""Регрессионные проверки без запущенного сервера и без скачивания модели."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from pydantic import ValidationError

from app.config.settings import OllamaConfig
from app.schemas import ComposeRequest, DocumentCreate
from app.services.corrector import apply_edits, build_edits
from app.services.ollama import OllamaError, OllamaService
from app.services.processor import _valid_markdown, compose_text, ollama_service
from app.services.structurer import local_structure
from app.storage.documents import DocumentStore


class ServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_local_mode_never_contacts_ollama(self):
        with patch.object(ollama_service, "status", side_effect=AssertionError):
            result = await compose_text(ComposeRequest(text="Превет,мир!", mode="local"))
        self.assertEqual(result.check.corrected, "Привет, мир!")
        self.assertEqual(result.structure.engine, "local")

    async def test_expanded_correction_at_limit(self):
        text = "А," * 4999 + "ББ"
        result = await compose_text(ComposeRequest(text=text, mode="local"))
        self.assertGreater(len(result.check.corrected), 10000)
        self.assertEqual(result.structure.source_chars, len(result.check.corrected))
        with self.assertRaises(ValidationError):
            ComposeRequest(text=text + "1")

    async def test_missing_model(self):
        service = OllamaService(OllamaConfig())
        with patch.object(service, "_get_json", return_value={"models": [{"name": "other"}]}):
            self.assertFalse((await service.status()).available)
            with self.assertRaises(OllamaError):
                await service.chat([])

    async def test_truncated_response(self):
        service = OllamaService(OllamaConfig())
        tags = {"models": [{"name": service.config.model}]}
        response = {"message": {"content": "Часть текста"}, "done_reason": "length"}
        with patch.object(service, "_get_json", return_value=tags), patch.object(
            service, "_post_json", return_value=response
        ), self.assertRaises(OllamaError):
            await service.chat([])

    def test_edit_offsets(self):
        source = "📚 Превет,мир!"
        target = "📚 Привет, мир!"
        edits = build_edits(source, target)
        self.assertEqual(apply_edits(source, edits), target)
        self.assertEqual(apply_edits(source, edits, set()), source)

    def test_last_line(self):
        _, md = local_structure("Алгоритмы\n\nТестирование помогает найти ошибки.\n\nИтоги работы")
        self.assertIn("Итоги работы", md)

    def test_markdown_title(self):
        _, md = local_structure("# Тема\n\nМатериал.", "Новая тема")
        self.assertEqual(md, "# Новая тема\n\nМатериал.")

    def test_short_note(self):
        self.assertTrue(_valid_markdown("Тезис", "# Заголовок\n- Тезис", "academic"))
        self.assertFalse(_valid_markdown("Тезис", "# Заголовок", "academic"))

    def test_history(self):
        with tempfile.TemporaryDirectory() as folder:
            store = DocumentStore(str(Path(folder) / "test.db"))
            store.init()
            doc = store.create(DocumentCreate(title="Тема", result_text="Ответ"))
            self.assertEqual(store.get(doc.id), doc)
            self.assertEqual(store.list().total, 1)
            self.assertTrue(store.delete(doc.id))
            self.assertIsNone(store.get(doc.id))
        with self.assertRaises(ValidationError):
            DocumentCreate(title="  ", result_text="Ответ")
