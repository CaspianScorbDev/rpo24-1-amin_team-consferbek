"""Локальное (резервное) структурирование текста в конспект.

Не заменяет языковую модель, но гарантирует, что сервис выдаёт
оформленный Markdown-конспект даже без Ollama: заголовок, разделы,
списки и логические блоки.
"""

from __future__ import annotations

import re

SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?…])\s+(?=[A-Za-zА-Яа-яЁё«\"(])")
LIST_MARK_RE = re.compile(r"^\s*(?:[-–—•*]|\d{1,2}[.)])\s+")
HEADING_RE = re.compile(r"^(#{1,3})\s+(.+)$", re.MULTILINE)
DEFINITION_RE = re.compile(r"^([А-ЯЁA-Z][^:—\n]{2,42})(\s*[:—]\s*)(.+)$", re.DOTALL)


def _norm_space(text: str) -> str:
    return re.sub(r"[ \t]+", " ", text).strip()


def _clean_heading(text: str) -> str:
    text = LIST_MARK_RE.sub("", text)
    text = _norm_space(text)
    text = re.sub(r"[.:;,\s]+$", "", text)
    if len(text) > 64:
        cut = text[:64].rsplit(" ", 1)[0].rstrip(" ,;:—-")
        text = cut + "…"
    if text:
        text = text[0].upper() + text[1:]
    return text


def _split_sentences(text: str) -> list[str]:
    text = _norm_space(text.replace("\n", " "))
    if not text:
        return []
    return [part.strip() for part in SENTENCE_SPLIT_RE.split(text) if part.strip()]


def _extract_title(text: str, provided: str | None) -> tuple[str, str]:
    if provided and provided.strip():
        return _norm_space(provided)[:120], text

    heading = HEADING_RE.search(text)
    if heading:
        return heading.group(2).strip()[:160], text

    first_line = next((line.strip() for line in text.splitlines() if line.strip()), "")
    first_line = LIST_MARK_RE.sub("", first_line)
    words = first_line.split()
    if first_line and len(first_line) <= 80 and len(words) <= 12:
        title = first_line.rstrip(".:;,")
        lines = text.splitlines()
        for index, line in enumerate(lines):
            if line.strip():
                body = "\n".join(lines[index + 1 :]).strip()
                return title, body or text
        return title, text

    sentences = _split_sentences(text)
    if sentences:
        candidate = sentences[0].rstrip(".:;,")
        if 3 <= len(candidate) <= 90 and len(candidate.split()) <= 14:
            return candidate[0].upper() + candidate[1:], text

    return "Конспект", text


def _looks_like_heading(block: str) -> bool:
    text = block.strip()
    if not text or "\n" in text:
        return False
    if text.endswith(":"):
        return True
    if text[-1] in ".!?…":
        return False
    return len(text) <= 80 and len(text.split()) <= 8


def _split_blocks(text: str) -> list[str]:
    blocks = [b.strip() for b in re.split(r"\n\s*\n", text) if b.strip()]
    if len(blocks) <= 1:
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        if len(lines) > 1:
            blocks = lines
        else:
            sentences = _split_sentences(text)
            if len(sentences) > 3:
                blocks = [" ".join(sentences[i : i + 3]) for i in range(0, len(sentences), 3)]
            elif sentences:
                blocks = [" ".join(sentences)]

    merged: list[str] = []
    for block in blocks:
        can_merge = (
            merged
            and len(block) < 32
            and not _looks_like_heading(block)
            and not _looks_like_heading(merged[-1])
        )
        if can_merge:
            merged[-1] = merged[-1] + " " + block
        else:
            merged.append(block)
    return merged


def _bold_definition(sentence: str) -> str:
    match = DEFINITION_RE.match(sentence)
    if not match:
        return sentence
    term, separator, rest = match.groups()
    if len(term.split()) > 5:
        return sentence
    return f"**{term.strip()}**{separator}{rest.strip()}"


def _sentence_case(text: str) -> str:
    text = text.strip()
    if not text:
        return text
    return text[0].upper() + text[1:]


def _existing_markdown(text: str, title: str) -> str:
    text = re.sub(r"```[a-zA-Z]*", "", text).replace("```", "")
    lines: list[str] = []
    for line in text.splitlines():
        if LIST_MARK_RE.match(line) and not re.match(r"^\s*\d{1,2}[.)]\s+", line):
            line = LIST_MARK_RE.sub("- ", line)
        lines.append(line.rstrip())
    result = "\n".join(lines).strip()
    if result.startswith("# "):
        result = "# " + title + "\n" + result.partition("\n")[2]
    elif not re.search(r"^#\s+", result, re.MULTILINE):
        result = f"# {title}\n\n{result}"
    return re.sub(r"\n{3,}", "\n\n", result)


def local_structure(text: str, title: str | None = None) -> tuple[str, str]:
    """Возвращает (заголовок, markdown-конспект)."""

    text = text.replace("\r\n", "\n").strip()
    note_title, body = _extract_title(text, title)

    heading_count = len(HEADING_RE.findall(body))
    if heading_count:
        return note_title, _existing_markdown(body, note_title)

    blocks = _split_blocks(body)
    sections: list[tuple[str, list[str]]] = []
    pending: str | None = None

    for block in blocks:
        raw_block = block.strip()
        sentences = _split_sentences(raw_block)
        if not sentences:
            continue

        if (
            pending is None
            and _looks_like_heading(raw_block)
            and len(sentences) <= 1
            and not raw_block.endswith(":")
        ):
            pending = _clean_heading(raw_block)
            continue

        heading = ""
        payload = list(sentences)

        # Заголовок из конструкции «Термин: объяснение».
        colon_cut = re.split(r"[:—]", raw_block, maxsplit=1)
        if len(colon_cut) == 2 and 3 <= len(colon_cut[0].strip()) <= 56:
            heading = _clean_heading(colon_cut[0])
            payload = _split_sentences(colon_cut[1])
            if not payload:
                pending = heading
                continue
        elif pending is None and len(sentences) > 1 and len(sentences[0]) <= 72:
            heading = _clean_heading(sentences[0])
            payload = sentences[1:]

        if pending:
            heading = pending
            payload = sentences
            pending = None

        if not heading:
            heading = "Основное" if not sections else f"Раздел {len(sections) + 1}"
            payload = sentences

        if heading.casefold() == note_title.casefold():
            heading = "Основное"

        sections.append((heading, payload))

    if pending and sections:
        # Последняя строка может быть самостоятельным тезисом без точки.
        sections.append((f"Раздел {len(sections) + 1}", [pending]))

    if not sections:
        sections = [("Основное", _split_sentences(body))]

    used: dict[str, int] = {}
    md_parts = [f"# {note_title}", ""]
    for heading, sentences in sections:
        count = used.get(heading, 0) + 1
        used[heading] = count
        shown = heading if count == 1 else f"{heading} ({count})"
        md_parts.append(f"## {shown}")
        md_parts.append("")

        prepared = [_sentence_case(sentence) for sentence in sentences]
        if len(prepared) == 1:
            md_parts.append(_bold_definition(prepared[0]))
        else:
            for sentence in prepared:
                md_parts.append(f"- {_bold_definition(sentence)}")
        md_parts.append("")

    markdown = re.sub(r"\n{3,}", "\n\n", "\n".join(md_parts)).strip()
    return note_title, markdown


def sanitize_markdown(raw: str, fallback_title: str) -> tuple[str, str]:
    """Приводит ответ модели к аккуратному Markdown-конспекту."""

    text = raw.strip()
    if text.startswith("```"):
        lines = text.splitlines()[1:]
        if lines and lines[-1].strip().startswith("```"):
            lines = lines[:-1]
        text = "\n".join(lines).strip()

    preamble = re.compile(
        r"^(вот|ниже)\s+(готовый\s+)?конспект[^:\n]*[:\-—]?\s*",
        re.IGNORECASE,
    )
    text = preamble.sub("", text).strip()

    title = fallback_title
    heading = HEADING_RE.search(text)
    if heading:
        title = heading.group(2).strip()[:160] or fallback_title

    if not re.search(r"^#\s+", text, re.MULTILINE):
        text = f"# {title}\n\n{text}"

    text = re.sub(r"```[a-zA-Z]*", "", text).replace("```", "")
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    return title, text
