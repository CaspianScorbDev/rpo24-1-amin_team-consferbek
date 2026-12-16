"""Непрозрачные фрагменты: не отправляем код и адреса на исправление."""

from __future__ import annotations

import re
from dataclasses import dataclass

TECHNICAL_RE = re.compile(
    r"(?P<fence>^[ \t]*(?P<mark>`{3,}|~{3,})[^\n]*\n.*?(?:^[ \t]*(?P=mark)[ \t]*(?=\n|$)|\Z))"
    r"|(?P<inline>(?P<ticks>`+)(?!`)(?:(?!(?P=ticks)(?!`))[^\n])*(?P=ticks)(?!`))"
    r"|(?P<link>(?<=\]\()[^)\n]+(?=\)))"
    r"|(?P<url>\b(?:https?://|ftp://|www\.)[^\s<>`\"']+)"
    r"|(?P<math>\$\$.*?\$\$|\$[^$\n]+\$)"
    r"|(?P<email>\b[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}\b)"
    r"|(?P<path>(?<![\w])(?:[A-Za-z]:[\\/]|\.{1,2}/|~/|/)[^\s<>`\"']+)"
    r"|(?P<call>\b[A-Za-z_]\w*(?:\.\w+)*\([^\n]*?\))"
    r"|(?P<identifier>\b(?:\w*[_]\w+|(?=\w*[А-Яа-яЁёA-Za-z])(?=\w*\d)\w+)\b)"
    r"|(?P<range>\b\d+(?:[.,]\d+)?[ \t]*[–—-][ \t]*\d+(?:[.,]\d+)?\b)"
    r"|(?P<abbreviation>\b(?:см|рис|стр|им|ул|кв|проф|доц|т\.\s*е|т\.\s*д|т\.\s*п)\.)",
    re.MULTILINE | re.DOTALL | re.IGNORECASE,
)


@dataclass(frozen=True)
class ProtectedText:
    masked: str
    pieces: tuple[str, ...]
    prefix: str

    def marker(self, index: int) -> str:
        return f"⟦{self.prefix}{index}⟧"

    def restore(self, text: str) -> str:
        markers = re.findall(rf"⟦{re.escape(self.prefix)}\d+⟧", text)
        expected = [self.marker(index) for index in range(len(self.pieces))]
        if markers != expected:
            raise ValueError("Модель изменила защищённые фрагменты")
        for marker, piece in zip(expected, self.pieces):
            text = text.replace(marker, piece, 1)
        return text

    def mask_candidate(self, text: str) -> str | None:
        """Найти исходные фрагменты в том же порядке без изменения содержимого."""
        parts: list[str] = []
        cursor = 0
        for index, piece in enumerate(self.pieces):
            start = text.find(piece, cursor)
            if start < 0:
                return None
            parts.extend((text[cursor:start], self.marker(index)))
            cursor = start + len(piece)
        parts.append(text[cursor:])
        return "".join(parts)


def protect_text(
    text: str,
    terms: list[str] | tuple[str, ...] = (),
    editable_words: set[str] | None = None,
) -> ProtectedText:
    spans = [(match.start(), match.end()) for match in TECHNICAL_RE.finditer(text)]
    for term in terms:
        if term.strip():
            pattern = rf"(?<!\w){re.escape(term.strip())}(?!\w)"
            spans.extend(
                (m.start(), m.end()) for m in re.finditer(pattern, text, re.IGNORECASE)
            )

    # Внутри предложения имена и аббревиатуры сохраняем. Для неоднозначных
    # имён в начале предложения есть явный список terms.
    editable = editable_words or set()
    for match in re.finditer(r"\b(?:[А-ЯЁA-Z][а-яёa-z]+|[А-ЯЁA-Z]{2,})\b", text):
        word = match.group()
        if word.lower() in editable:
            continue
        before = text[: match.start()].rstrip(' \t«"(—-')
        if word.isupper() or (before and before[-1] not in ".!?…\n\r"):
            spans.append((match.start(), match.end()))

    # Пересекающиеся фрагменты объединяются: внутренние слова не разбивают код.
    merged: list[list[int]] = []
    for start, end in sorted(spans):
        if merged and start < merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    prefix = "CONSFER"
    while prefix in text:
        prefix += "X"
    pieces = tuple(text[start:end] for start, end in merged)
    protected = ProtectedText("", pieces, prefix)
    parts: list[str] = []
    cursor = 0
    for index, (start, end) in enumerate(merged):
        parts.extend((text[cursor:start], protected.marker(index)))
        cursor = end
    parts.append(text[cursor:])
    return ProtectedText("".join(parts), pieces, prefix)
