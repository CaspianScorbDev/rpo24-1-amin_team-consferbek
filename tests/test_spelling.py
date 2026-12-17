"""Исправления, ложные срабатывания и сохранность фактов. Без настоящей модели."""

import json
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from pydantic import ValidationError

from app.schemas import CheckRequest, ComposeRequest
from app.services.corrector import apply_edits, build_edits, local_correct
from app.services.processor import (
    _valid_correction,
    check_text,
    compose_text,
    ollama_service,
)
from app.services.text_protection import protect_text
from tools.benchmark_spelling import edit_scores


class SpellingTests(unittest.TestCase):
    def test_cow_typo_is_spelling_not_only_case(self):
        cases = [
            ("карова", "Корова"),
            ("Карова", "Корова"),
            ("КАРОВА", "КОРОВА"),
            ("На лугу пасётся карова.", "На лугу пасётся корова."),
            ("У каровы есть телёнок.", "У коровы есть телёнок."),
            ("Дали карове сено.", "Дали корове сено."),
            ("Мы видели карову.", "Мы видели корову."),
            ("Мы наблюдаем за каровой.", "Мы наблюдаем за коровой."),
            ("Каровы стоят рядом с каровами.", "Коровы стоят рядом с коровами."),
            ("В стаде нет каров.", "В стаде нет коров."),
        ]
        for depth in ("spelling", "punctuation", "style"):
            for source, expected in cases:
                with self.subTest(source=source, depth=depth):
                    actual = local_correct(source, depth)
                    self.assertEqual(actual, expected)
                    edits = build_edits(source, actual)
                    self.assertTrue(edits)
                    self.assertTrue(all(edit.type == "spelling" for edit in edits))
                    self.assertEqual(apply_edits(source, edits), expected)
                    self.assertTrue(_valid_correction(source, actual, depth))

    def test_cow_correct_spelling_and_protected_surname(self):
        self.assertEqual(
            local_correct("На лугу пасётся корова."), "На лугу пасётся корова."
        )
        self.assertEqual(
            local_correct("Фамилия Карова.", protected_terms=["Карова"]),
            "Фамилия Карова.",
        )

    def test_annotated_educational_corpus(self):
        corpus = Path(__file__).parent / "fixtures/spelling_corpus.json"
        for case in json.loads(corpus.read_text(encoding="utf-8"))["cases"]:
            with self.subTest(case=case["id"]):
                actual = local_correct(
                    case["source"], case["depth"], case["protected_terms"]
                )
                self.assertEqual(actual, case["expected"])

    def test_metrics_detect_missed_and_unwanted_edits(self):
        self.assertEqual(
            edit_scores("Превет!", "Привет!", "Превет!"), {"tp": 0, "fp": 0, "fn": 1}
        )
        self.assertEqual(
            edit_scores("Привет!", "Привет!", "Пока!"), {"tp": 0, "fp": 1, "fn": 0}
        )
        self.assertEqual(
            edit_scores("Превет!", "Привет!", "Привет!"), {"tp": 1, "fp": 0, "fn": 0}
        )

    def test_categories(self):
        pairs = [
            ("Он хочет учится.", "Он хочет учиться."),
            ("Нужно занимается.", "Нужно заниматься."),
            ("Он учиться.", "Он учится."),
            ("Я не навижу опоздания.", "Я ненавижу опоздания."),
            ("Мы занимаемся програмированием.", "Мы занимаемся программированием."),
            ("Это деревяная ложка.", "Это деревянная ложка."),
            ("Мы обсудили обьект и ноч.", "Мы обсудили объект и ночь."),
            ("Малако и празник.", "Молоко и праздник."),
            ("Он сделал тоже самое.", "Он сделал то же самое."),
            ("Он поступил также как я.", "Он поступил так же как я."),
            ("Мы справились в течении часа.", "Мы справились в течение часа."),
            ("В течении 10 минут.", "В течение 10 минут."),
            ("Кое кто пришёл по русски.", "Кое-кто пришёл по-русски."),
            ("Важно, что бы он пришёл.", "Важно, чтобы он пришёл."),
            ("Он устал, за то доволен.", "Он устал, зато доволен."),
            ("Не смотря на дождь, он пришёл.", "Несмотря на дождь, он пришёл."),
            ("У нас прoграмма.", "У нас программа."),
            ("Ghbdtn,мир!", "Привет,мир!"),
        ]
        for source, expected in pairs:
            with self.subTest(source=source):
                actual = local_correct(source, "spelling")
                self.assertEqual(actual, expected)
                self.assertTrue(_valid_correction(source, actual, "spelling"))
                edits = build_edits(source, actual)
                self.assertEqual(apply_edits(source, edits), expected)
                self.assertEqual(apply_edits(source, edits, set()), source)

    def test_correct_contexts_remain_intact(self):
        for source in [
            "Он учиться не хочет.",
            "Он учиться собирается.",
            "Он учится в школе.",
            "Он занимается.",
            "Покажи, где то место.",
            "В течении реки нашли камень.",
            "Я тоже пришёл.",
            "Я также пришёл.",
            "Что бы ни случилось, я приду.",
            "Он благодарен за то, что его ждут.",
            "Он шёл, не смотря на дорогу.",
            "Очень очень важно.",
            "См. приложение. См. также рис. 2.",
            "Диапазон 5–10 минут.",
            "Жюри изучает брошюру и парашют.",
            "Это Чюрлёнис и Qwen3.",
            "Мы встретимся в Москве.",
        ]:
            with self.subTest(source=source):
                self.assertEqual(local_correct(source), source)

    def test_depth_does_not_remove_repeats_or_change_spacing(self):
        source = "Превет,мир! Он очень очень рад."
        self.assertEqual(
            local_correct(source, "spelling"), "Привет,мир! Он очень очень рад."
        )
        self.assertEqual(
            local_correct(source, "punctuation"), "Привет, мир! Он очень очень рад."
        )
        self.assertEqual(local_correct(source, "style"), "Привет, мир! Он очень рад.")

    def test_style_preserves_repeated_negations(self):
        for source in ("Он не не сдавал экзамен.", "Нет нет, я не согласен."):
            self.assertEqual(local_correct(source, "style"), source)

    def test_protected_fragments_and_unicode_offsets(self):
        fragments = [
            "https://example.com/превет?q=ашыбки",
            "user+превет@example.com",
            r"C:\temp\превет.txt",
            "./превет.txt",
            "/tmp/превет.txt",
            "`превет`",
            "``превет ` ашыбки``",
            '```python\nprint("превет")\n```',
            "~~~\nпревет\n~~~",
            "```python\nпревет",  # Незакрытый код тоже не исправляем.
            'print("превет")',
            "превет_variable",
            "$x = 10 + y$",
            "$$\nпревет + 10\n$$",
            "[ссылка](https://example.com/превет)",
        ]
        for fragment in fragments:
            separator = "\n" if fragment.startswith(("```", "~~~")) else " "
            source = "📚 Превет!" + separator + fragment
            with self.subTest(fragment=fragment):
                expected = "📚 Привет!" + separator + fragment
                actual = local_correct(source)
                self.assertEqual(actual, expected)
                self.assertEqual(
                    apply_edits(source, build_edits(source, actual)), expected
                )

    def test_user_dictionary_and_marker_collisions(self):
        self.assertEqual(
            local_correct("Превет и програмирование.", protected_terms=["Превет"]),
            "Превет и программирование.",
        )
        protected = protect_text("CONSFER ⟦CONSFER0⟧ `код`")
        self.assertEqual(
            protected.restore(protected.masked), "CONSFER ⟦CONSFER0⟧ `код`"
        )
        for broken in ("", protected.masked + protected.marker(0)):
            with self.assertRaises(ValueError):
                protected.restore(broken)
        for terms in ([""], ["x" * 81], ["x"] * 101):
            with self.assertRaises(ValidationError):
                CheckRequest(text="Текст", protected_terms=terms)

    def test_validator_blocks_fact_and_scope_changes(self):
        unsafe = [
            ("Покажи, где то место.", "Покажи, где-то место."),
            ("В течении реки нашли камень.", "В течение реки нашли камень."),
            ("Температура -10 градусов.", "Температура 10 градусов."),
            ("Нагрузка 10%.", "Нагрузка 10."),
            ("Он не сдавал экзамен.", "Он сдавал экзамен."),
            ("Я не навижу опоздания.", "Я не ненавижу опоздания."),
            ("Курс длится 10 недель.", "Курс длится 100 недель."),
            ("Он встретил Анну.", "Он встретил Аллу."),
            ("Цена 3,14 рубля.", "Цена 3.14 рубля."),
            ("Первая мысль.\n\nВторая мысль.", "Первая мысль. Вторая мысль."),
            ("Адрес https://a.ru/превет", "Адрес https://a.ru/привет"),
            ("Код `print(10)`.", "Код `print(100)`."),
            ("# Тема\n- Превет!", "Тема\nПривет!"),
            ("**Превет**!", "Привет!"),
            ("Первый тезис. Второй тезис.", "Второй тезис. Первый тезис."),
        ]
        for source, candidate in unsafe:
            for depth in ("spelling", "punctuation", "style"):
                with self.subTest(source=source, depth=depth):
                    self.assertFalse(_valid_correction(source, candidate, depth))
        self.assertFalse(
            _valid_correction(
                "Я знаю что ты придёшь.", "Я знаю, что ты придёшь.", "spelling"
            )
        )
        self.assertFalse(
            _valid_correction("Очень очень важно.", "Очень важно.", "spelling")
        )
        self.assertTrue(_valid_correction("Малако.", "Молоко.", "spelling"))
        self.assertTrue(_valid_correction("Превет!", "Привет!", "spelling"))
        self.assertTrue(
            _valid_correction(
                "Я знаю что ты придёшь.", "Я знаю, что ты придёшь.", "punctuation"
            )
        )


class ModelSafetyTests(unittest.IsolatedAsyncioTestCase):
    async def test_cow_typo_is_corrected_before_model_request(self):
        async def echo(messages, **kwargs):
            self.assertIn('Текст:\n"""\nКорова\n"""', messages[-1]["content"])
            return "Корова", "qwen3:8b"

        with (
            patch.object(
                ollama_service,
                "status",
                AsyncMock(return_value=SimpleNamespace(available=True)),
            ),
            patch.object(ollama_service, "chat", side_effect=echo),
        ):
            result = await check_text(
                CheckRequest(text="карова", mode="llm", depth="spelling")
            )
        self.assertEqual(result.corrected, "Корова")
        self.assertEqual(result.engine, "llm")
        self.assertEqual(result.counts.spelling, 1)
        self.assertEqual(result.counts.case, 0)

    async def test_model_cannot_override_numbers_or_negation(self):
        for source, candidate in [
            ("Курс длится 10 недель.", "Курс длится 100 недель."),
            ("Он не сдавал экзамен.", "Он сдавал экзамен."),
            ("Я не навижу опоздания.", "Я не ненавижу опоздания."),
        ]:
            with (
                self.subTest(source=source),
                patch.object(
                    ollama_service,
                    "status",
                    AsyncMock(return_value=SimpleNamespace(available=True)),
                ),
                patch.object(
                    ollama_service,
                    "chat",
                    AsyncMock(return_value=(candidate, "qwen3:8b")),
                ),
            ):
                result = await check_text(
                    CheckRequest(text=source, mode="llm", depth="spelling")
                )
                self.assertEqual(result.engine, "local")
                self.assertEqual(result.corrected, local_correct(source, "spelling"))
                self.assertTrue(result.warnings)

    async def test_valid_short_answer_and_protected_markers(self):
        async def echo(messages, **kwargs):
            prompt = messages[-1]["content"]
            if '"""\n' not in prompt:
                return "# Конспект\n\nПревет.", "qwen3:8b"
            source = prompt.split('"""\n', 1)[1].rsplit('\n"""', 1)[0]
            return source, "qwen3:8b"

        with (
            patch.object(
                ollama_service,
                "status",
                AsyncMock(return_value=SimpleNamespace(available=True)),
            ),
            patch.object(ollama_service, "chat", side_effect=echo),
        ):
            for source in (
                "Малако.",
                "Превет! https://example.com/превет",
                "Имя Превет.",
            ):
                result = await check_text(
                    CheckRequest(text=source, mode="llm", protected_terms=["Превет"])
                )
                self.assertEqual(result.engine, "llm")
                self.assertEqual(
                    result.corrected, local_correct(source, protected_terms=["Превет"])
                )
            composed = await compose_text(
                ComposeRequest(text="Превет.", mode="llm", protected_terms=["Превет"])
            )
            self.assertEqual(composed.check.corrected, "Превет.")

    async def test_damaged_or_duplicated_marker_uses_local_fallback(self):
        with (
            patch.object(
                ollama_service,
                "status",
                AsyncMock(return_value=SimpleNamespace(available=True)),
            ),
            patch.object(
                ollama_service,
                "chat",
                AsyncMock(return_value=("Привет! ⟦CONSFER0⟧ ⟦CONSFER0⟧", "qwen3:8b")),
            ),
        ):
            result = await check_text(CheckRequest(text="Превет! `код`", mode="llm"))
        self.assertEqual(result.engine, "local")
        self.assertEqual(result.corrected, "Привет! `код`")
