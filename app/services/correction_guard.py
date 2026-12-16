"""Проверка инвариантов ответа модели перед показом пользователю."""

from __future__ import annotations

import difflib
import re

from app.services.corrector import EDITABLE_WORDS, NEGATION_WORDS, local_correct
from app.services.text_protection import TECHNICAL_RE, protect_text

WORD = re.compile(r"[А-Яа-яЁёA-Za-z]+")
NUMBERS = re.compile(r"[+−-]?\d+(?:[.,:/-]\d+)*(?:[ \t]*%)?")


def valid_correction(
    original: str, candidate: str, depth: str, terms: list[str] | tuple[str, ...] = ()
) -> bool:
    # Любой False отклоняет ответ LLM целиком. processor.py тогда отдаёт
    # заранее подготовленный локальный результат с предупреждением.
    # Валидатор проверяет ограничения; полной проверки смысла предложения здесь нет.
    if not candidate.strip():
        return False
    # Отдельно сверяем технические фрагменты: нельзя добавлять, удалять,
    # переставлять или исправлять ссылки, код, пути и другие распознанные значения.
    if [m.group() for m in TECHNICAL_RE.finditer(original)] != [
        m.group() for m in TECHNICAL_RE.finditer(candidate)
    ]:
        return False
    # Одинаково маскируем исходник и кандидат, включая пользовательские термины
    # и предполагаемые имена. Если исходного фрагмента больше нет — ответ отклонён.
    source = protect_text(original, terms, EDITABLE_WORDS)
    masked = source.mask_candidate(candidate)
    if masked is None:
        return False
    # Удаляем маркеры, иначе длина кода и URL скроет переписывание прозы.
    marker = rf"⟦{source.prefix}\d+⟧"
    before = re.sub(marker, "", source.masked)
    after = re.sub(marker, "", masked)
    # Сравниваем последовательность чисел буквально: знак, десятичный разделитель
    # и проценты тоже значимы. Так 10 не может превратиться в 100 или -10 в 10.
    if NUMBERS.findall(before) != NUMBERS.findall(after):
        return False
    # При проверке орфографии/стиля сохраняем строки и отступы исходника;
    # перестройка документа относится к отдельному этапу structure_text.
    if before.count("\n") != after.count("\n"):
        return False
    if [len(line) - len(line.lstrip(" \t")) for line in before.split("\n")] != [
        len(line) - len(line.lstrip(" \t")) for line in after.split("\n")
    ]:
        return False

    def markdown_layout(text: str) -> list[str]:
        prefixes = []
        for line in text.split("\n"):
            match = re.match(
                r"^[ \t]*(?:#{1,6}[ \t]+|[-+*][ \t]+|\d+[.)][ \t]+|>[ \t]?)", line
            )
            prefixes.append(match.group() if match else "")
        return prefixes

    if markdown_layout(before) != markdown_layout(after):
        return False
    if re.findall(r"\*{1,3}|_{1,3}", before) != re.findall(r"\*{1,3}|_{1,3}", after):
        return False
    # Сначала учитываем надёжные склейки: «не навижу» → «ненавижу» —
    # орфография, а «не ненавижу» меняет количество отрицаний.
    baseline = local_correct(before, "spelling")
    negatives = lambda text: [
        w.lower() for w in WORD.findall(text) if w.lower() in NEGATION_WORDS
    ]
    if negatives(baseline) != negatives(after):
        return False
    # Когда число предложений совпало, сверяем числа и отрицания в каждом
    # и отсекаем перестановки предложений, совпавших с другими частями исходника.
    source_sentences = re.split(r"(?<=[.!?])(?:[ \t]+|\n+)", baseline)
    candidate_sentences = re.split(r"(?<=[.!?])(?:[ \t]+|\n+)", after)
    if len(source_sentences) == len(candidate_sentences):
        source_order = [
            " ".join(WORD.findall(sentence)).lower() for sentence in source_sentences
        ]
        source_set = set(source_order)
        for index, (source_sentence, candidate_sentence) in enumerate(
            zip(source_sentences, candidate_sentences)
        ):
            if negatives(source_sentence) != negatives(candidate_sentence):
                return False
            if NUMBERS.findall(source_sentence) != NUMBERS.findall(candidate_sentence):
                return False
            candidate_words = " ".join(WORD.findall(candidate_sentence)).lower()
            if candidate_words in source_set and candidate_words != source_order[index]:
                return False

    # Не разрешаем модели менять неоднозначное написание, которое не
    # подтверждено контекстными правилами. В частности: «где то место».
    ambiguous = re.compile(
        r"\b(?:где[ -]то|то[ \t]+же|тоже|так[ \t]+же|также|что[ \t]+бы|чтобы|"
        r"за[ \t]+то|зато|не[ \t]+смотря|несмотря|в[ \t]+течени[еи])\b",
        re.IGNORECASE,
    )
    signature = lambda text: [
        " ".join(match.lower().split()) for match in ambiguous.findall(text)
    ]
    if signature(baseline) != signature(after):
        return False

    if depth == "spelling":
        # «Только орфография» допускает склейки слов и дефисы, но не редакторское
        # сокращение текста, расстановку запятых и нормализацию повторных пробелов.
        if re.findall(r"[ \t]{2,}", before) != re.findall(r"[ \t]{2,}", after):
            return False
        # Допустимы орфографические пробелы и дефисы, но не новая пунктуация.
        punctuation = lambda text: re.sub(r"[А-Яа-яЁёA-Za-z \t-]+", "W", text)
        if punctuation(before) != punctuation(after):
            return False
        tokens = re.compile(r"\w+|[^\w\s]|\s+")
        left, right = tokens.findall(before), tokens.findall(after)
        for tag, a, b, c, d in difflib.SequenceMatcher(
            None, left, right, autojunk=len(left) > 1000
        ).get_opcodes():
            if tag == "equal":
                continue
            old, new = "".join(left[a:b]), "".join(right[c:d])
            # Вставленный дефис разрешён, но пробел после запятой — нет.
            if (not old.strip() or not new.strip()) and old != "-" and new != "-":
                return False
    # Сравниваем с локально исправленной версией: известная правка «малако → молоко»
    # не должна отклоняться из-за того, что в коротком тексте заменены все слова.
    left_words = [w.lower() for w in WORD.findall(baseline)]
    right_words = [w.lower() for w in WORD.findall(after)]
    matcher = difflib.SequenceMatcher(
        None, left_words, right_words, autojunk=len(left_words) > 1000
    )
    for tag, a, b, c, d in matcher.get_opcodes():
        if tag == "equal":
            continue
        old, new = "".join(left_words[a:b]), "".join(right_words[c:d])
        if depth != "style":
            # В режимах орфографии и пунктуации разрешаем близкие написания,
            # а свободные вставки, удаления и перефразирование отклоняем.
            if not old or not new:
                return False
            if difflib.SequenceMatcher(None, old, new).ratio() < 0.65:
                return False
    # Общий порог сходства ограничивает масштаб переписывания. Даже прохождение
    # порога 0.65 не доказывает отсутствие смысловой ошибки в результате модели.
    similarity = difflib.SequenceMatcher(
        None, baseline.lower(), after.lower(), autojunk=True
    ).ratio()
    return similarity >= 0.65
