"""Локальный (резервный) корректор русского текста.

Работает без языковой модели: правит частые опечатки, пробелы,
пунктуацию и регистр. Все изменения затем превращаются в список
правок с точными позициями, чтобы пользователь мог принять или
отклонить каждую из них.
"""

from __future__ import annotations

import difflib
import re
from dataclasses import dataclass

from app.services.spelling_rules import EXTRA_TYPOS, FORMS, contextual_spelling
from app.services.text_protection import protect_text

TOKEN_RE = re.compile(r"\w+|[^\w\s]|\s+", re.UNICODE)
WORD_RE = re.compile(r"[А-Яа-яЁёA-Za-z]+", re.UNICODE)

# Частые опечатки в русских словах (ключи — только строчные буквы).
TYPO_MAP: dict[str, str] = {
    "првиет": "привет",
    "превет": "привет",
    "здраствуй": "здравствуй",
    "здраствуйте": "здравствуйте",
    "здрасти": "здравствуйте",
    "пожалуста": "пожалуйста",
    "пожалуйсто": "пожалуйста",
    "спосибо": "спасибо",
    "спасиба": "спасибо",
    "канешно": "конечно",
    "конечьно": "конечно",
    "харашо": "хорошо",
    "харошо": "хорошо",
    "щас": "сейчас",
    "исчо": "ещё",
    "ещо": "ещё",
    "типо": "типа",
    "неочень": "не очень",
    "немогу": "не могу",
    "незнаю": "не знаю",
    "непонимаю": "не понимаю",
    "неможет": "не может",
    "несмог": "не смог",
    "нехочу": "не хочу",
    "небуду": "не буду",
    "нихачу": "не хочу",
    "низнаю": "не знаю",
    "чтото": "что-то",
    "ктото": "кто-то",
    "както": "как-то",
    "какойто": "какой-то",
    "какаято": "какая-то",
    "какието": "какие-то",
    "почемуто": "почему-то",
    "потомучто": "потому что",
    "таккак": "так как",
    "тобы": "чтобы",
    "наврядли": "вряд ли",
    "врядли": "вряд ли",
    "изза": "из-за",
    "учавствовать": "участвовать",
    "учавствую": "участвую",
    "будующий": "будущий",
    "будуйщий": "будущий",
    "прийдёт": "придёт",
    "прийдет": "придёт",
    "прийду": "приду",
    "прийдти": "прийти",
    "агенство": "агентство",
    "аппеляция": "апелляция",
    "аппелляция": "апелляция",
    "бугалтер": "бухгалтер",
    "деревяный": "деревянный",
    "докумет": "документ",
    "интелегент": "интеллигент",
    "искуство": "искусство",
    "килограм": "килограмм",
    "колекция": "коллекция",
    "коментарий": "комментарий",
    "канспект": "конспект",
    "канспектирование": "конспектирование",
    "конспектирвание": "конспектирование",
    "конспектированние": "конспектирование",
    "коректный": "корректный",
    "лабаратория": "лаборатория",
    "менеджемент": "менеджмент",
    "милион": "миллион",
    "мировозрение": "мировоззрение",
    "морфалогия": "морфология",
    "обьяснение": "объяснение",
    "однокласник": "одноклассник",
    "орфогоафия": "орфография",
    "орфаграфия": "орфография",
    "орфогоафии": "орфографии",
    "ответственый": "ответственный",
    "паралельный": "параллельный",
    "паралельно": "параллельно",
    "письменость": "письменность",
    "предложжение": "предложение",
    "приподаватель": "преподаватель",
    "приподавателя": "преподавателя",
    "програма": "программа",
    "программма": "программа",
    "програмирование": "программирование",
    "программированние": "программирование",
    "програмист": "программист",
    "процес": "процесс",
    "путишествие": "путешествие",
    "растояние": "расстояние",
    "руский": "русский",
    "руского": "русского",
    "современый": "современный",
    "субота": "суббота",
    "тенис": "теннис",
    "територия": "территория",
    "тролейбус": "троллейбус",
    "универсетет": "университет",
    "универститет": "университет",
    "университе": "университете",
    "хокей": "хоккей",
    "художественый": "художественный",
    "чуство": "чувство",
    "эксперемент": "эксперимент",
    "энциклопеция": "энциклопедия",
    "ошыбка": "ошибка",
    "ошыбки": "ошибки",
    "ашыбка": "ошибка",
    "ашыбки": "ошибки",
    "ашибка": "ошибка",
    "ашибки": "ошибки",
    "испровление": "исправление",
    "испровления": "исправления",
    "запетая": "запятая",
    "запетые": "запятые",
    "обзац": "абзац",
    "загаловок": "заголовок",
    "загаловки": "заголовки",
    "текск": "текст",
    "тект": "текст",
    "симвал": "символ",
    "премер": "пример",
    "алгаритм": "алгоритм",
    "кампьютер": "компьютер",
    "компютер": "компьютер",
    "компютера": "компьютера",
    "масив": "массив",
    "массиф": "массив",
    "переменая": "переменная",
    "переменые": "переменные",
    "функцыя": "функция",
    "функцыи": "функции",
    "пораметр": "параметр",
    "пораметры": "параметры",
    "информацыя": "информация",
    "информацея": "информация",
    "информацыи": "информации",
    "зодание": "задание",
    "зодача": "задача",
    "атвет": "ответ",
    "вапрос": "вопрос",
    "принцып": "принцип",
    "принцыпы": "принципы",
    "сдесь": "здесь",
    "здеся": "здесь",
    "тута": "тут",
    "када": "когда",
    "тада": "тогда",
    "стилектика": "стилистика",
    "пунктауция": "пунктуация",
    "пунктационный": "пунктуационный",
}

TYPO_MAP.update(EXTRA_TYPOS)
TYPO_MAP.update(FORMS)
EDITABLE_WORDS = set(TYPO_MAP) | set(TYPO_MAP.values())
LATIN_LOOKALIKES = str.maketrans(
    {
        "a": "а",
        "c": "с",
        "e": "е",
        "o": "о",
        "p": "р",
        "x": "х",
        "y": "у",
        "A": "А",
        "B": "В",
        "C": "С",
        "E": "Е",
        "H": "Н",
        "K": "К",
        "M": "М",
        "O": "О",
        "P": "Р",
        "T": "Т",
        "X": "Х",
        "Y": "У",
    }
)
KEYBOARD = str.maketrans("qwertyuiopasdfghjklzxcvbnm", "йцукенгшщзфывапролдячсмить")

# Устойчивые словосочетания, которые часто пишут слитно.
PHRASE_MAP: dict[str, str] = {
    "вообщем": "в общем",
    "вобщем": "в общем",
    "впринципе": "в принципе",
    "всмысле": "в смысле",
    "вродебы": "вроде бы",
    "какбудто": "как будто",
}

# Надёжные орфографические правила (жи/ши, ча/ща, чу/щу).
ORTHO_RULES: tuple[tuple[str, str], ...] = (
    ("жы", "жи"),
    ("шы", "ши"),
    ("чя", "ча"),
    ("щя", "ща"),
    ("чю", "чу"),
    ("щю", "щу"),
)

NEGATION_WORDS = {"не", "ни", "нет", "нельзя", "без", "никогда", "никто", "ничто"}

PUNCTUATION_ONLY = re.compile(r"[^\w\s]", re.UNICODE)


@dataclass(slots=True)
class RawEdit:
    start: int
    end: int
    original: str
    replacement: str


@dataclass(slots=True)
class TextEdit(RawEdit):
    id: int
    type: str
    label: str
    reason: str


EDIT_META: dict[str, tuple[str, str]] = {
    "spelling": ("Орфография", "Исправлена орфографическая ошибка или опечатка."),
    "punctuation": ("Пунктуация", "Расставлены или убраны знаки препинания."),
    "spacing": ("Пробелы", "Приведены в порядок пробелы и отступы."),
    "case": ("Регистр", "Исправлен регистр букв."),
    "wording": ("Формулировка", "Уточнена формулировка без изменения смысла."),
}


def _match_case(source: str, replacement: str) -> str:
    if not source:
        return replacement
    if source.isupper() and len(source) > 1:
        return replacement.upper()
    if source[0].isupper():
        return replacement[:1].upper() + replacement[1:]
    return replacement


def _fix_orthograms(word: str) -> str:
    if word != word.lower():
        return word
    lower = word.lower()
    for bad, good in ORTHO_RULES:
        if bad in lower:
            lower = lower.replace(bad, good)
    return _match_case(word, lower) if lower != word.lower() else word


def _apply_vocabulary(text: str) -> str:
    def word_repl(match: re.Match[str]) -> str:
        word = match.group(0)
        if re.search(r"[А-Яа-яЁё]", word) and re.search(r"[A-Za-z]", word):
            candidate = word.translate(LATIN_LOOKALIKES)
            if candidate.lower() in EDITABLE_WORDS:
                word = candidate
        elif word.isascii():
            candidate = word.lower().translate(KEYBOARD)
            if candidate in EDITABLE_WORDS:
                word = _match_case(word, candidate)
        fixed = TYPO_MAP.get(word.lower())
        if fixed and fixed != word.lower():
            return _match_case(word, fixed)
        return _fix_orthograms(word)

    text = WORD_RE.sub(word_repl, text)

    for wrong, right in PHRASE_MAP.items():
        if wrong == right:
            continue
        pattern = re.compile(rf"\b{re.escape(wrong)}\b", re.IGNORECASE)
        text = pattern.sub(lambda m, right=right: _match_case(m.group(0), right), text)
    return text


def _fix_spacing(text: str) -> str:
    text = text.replace("\u00a0", " ").replace("\u2009", " ")
    text = text.replace("\r\n", "\n")
    # Повторяющиеся пробелы внутри строки (отступы в начале сохраняем).
    text = re.sub(r"(?<=\S)[ \t]{2,}", " ", text)
    # Пробел перед знаком препинания.
    text = re.sub(r"[ \t]+([,.;:!?…])", r"\1", text)
    # Пропущенный пробел после знака препинания.
    text = re.sub(r"([,;:!?])(?=[А-Яа-яЁёA-Za-z])", r"\1 ", text)
    text = re.sub(r"([.!?])(?=[А-ЯЁ])", r"\1 ", text)
    # Тире с правильными пробелами.
    text = re.sub(r"[ \t]*[—–][ \t]*", " — ", text)
    # Лишние пробелы в начале и конце строк.
    text = re.sub(r"[ \t]+$", "", text, flags=re.MULTILINE)
    return text


def _fix_duplicate_words(text: str) -> str:
    return re.sub(
        r"\b([А-Яа-яЁёA-Za-z]{2,})([ \t]+)\1\b",
        lambda match: match.group() if match[1].lower() in NEGATION_WORDS else match[1],
        text,
        flags=re.IGNORECASE,
    )


def _capitalize_sentences(text: str) -> str:
    def repl(match: re.Match[str]) -> str:
        return match.group(1) + match.group(2).upper()

    return re.sub(r"(^|[.!?…]\s+|\n[ \t]*)([а-яё])", repl, text, flags=re.MULTILINE)


def local_correct(
    text: str,
    depth: str = "punctuation",
    protected_terms: list[str] | tuple[str, ...] = (),
) -> str:
    """Исправляет только прозу; позиции правок строятся после восстановления фрагментов."""
    protected = protect_text(text, protected_terms, EDITABLE_WORDS)
    result = contextual_spelling(_apply_vocabulary(protected.masked))
    if depth != "spelling":
        result = _fix_spacing(result)
    result = _capitalize_sentences(result)
    if depth == "style":
        result = _fix_duplicate_words(result)
    return protected.restore(result)


def _token_offsets(tokens: list[str]) -> list[int]:
    offsets = [0]
    for token in tokens:
        offsets.append(offsets[-1] + len(token))
    return offsets


def _classify(old: str, new: str) -> str:
    old_stripped = old.strip()
    new_stripped = new.strip()
    if not old_stripped or not new_stripped:
        visible = old_stripped or new_stripped
        if not visible:
            return "spacing"
        if not re.search(r"\w", visible):
            return "punctuation"
        return "wording"
    if old_stripped == new_stripped:
        return "spacing"
    if old_stripped.lower() == new_stripped.lower():
        return "case"

    if " ".join(old_stripped.split()) == " ".join(new_stripped.split()):
        return "spacing"
    if (
        re.fullmatch(r"[A-Za-z]+", old_stripped)
        and new_stripped.lower() in EDITABLE_WORDS
    ):
        return "spelling"
    if re.sub(r"[\s-]+", "", old_stripped).lower() == re.sub(
        r"[\s-]+", "", new_stripped
    ).lower() and re.search(r"[А-Яа-яЁё]", old_stripped):
        return "spelling"

    old_letters = re.sub(r"[\W_]+", "", old_stripped).lower()
    new_letters = re.sub(r"[\W_]+", "", new_stripped).lower()
    old_punct = PUNCTUATION_ONLY.sub("", old_stripped)
    new_punct = PUNCTUATION_ONLY.sub("", new_stripped)

    if old_letters == new_letters and old_punct == new_punct:
        return "spacing"
    if old_letters == new_letters:
        return "punctuation"
    if old_punct == new_punct:
        ratio = difflib.SequenceMatcher(None, old_letters, new_letters).ratio()
        return "spelling" if ratio >= 0.45 else "wording"
    ratio = difflib.SequenceMatcher(
        None, old_stripped.lower(), new_stripped.lower()
    ).ratio()
    return "spelling" if ratio >= 0.6 else "wording"


def build_edits(original: str, corrected: str) -> list[TextEdit]:
    """Строит список точечных правок между исходным и исправленным текстом."""

    if original == corrected:
        return []

    old_tokens = TOKEN_RE.findall(original)
    new_tokens = TOKEN_RE.findall(corrected)
    old_offsets = _token_offsets(old_tokens)
    # На длинных повторяющихся фрагментах перебор совпадений блокирует API.
    matcher = difflib.SequenceMatcher(
        None, old_tokens, new_tokens, autojunk=len(old_tokens) > 1000
    )

    blocks: list[list[int]] = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            continue
        if blocks:
            pi1, pi2, pj1, pj2 = blocks[-1]
            gap_old = "".join(old_tokens[pi2:i1])
            gap_new = "".join(new_tokens[pj2:j1])
            same_gap = gap_old == gap_new and not gap_old.strip()
            adjacent = i1 == pi2 and j1 == pj2
            short_gap = (i1 - pi2) <= 2 and (j1 - pj2) <= 2
            if adjacent or (same_gap and short_gap):
                candidate_old = original[old_offsets[pi1] : old_offsets[i2]]
                candidate_new = "".join(new_tokens[pj1:j2])
                if len(candidate_old) <= 120 and len(candidate_new) <= 120:
                    blocks[-1] = [pi1, i2, pj1, j2]
                    continue
        blocks.append([i1, i2, j1, j2])

    edits: list[TextEdit] = []
    for index, (i1, i2, j1, j2) in enumerate(blocks, start=1):
        start = old_offsets[i1]
        end = old_offsets[i2]
        old = original[start:end]
        new = "".join(new_tokens[j1:j2])
        if old == new:
            continue
        kind = _classify(old, new)
        label, reason = EDIT_META.get(kind, EDIT_META["wording"])
        if kind == "spelling":
            if re.search(r"ть?ся$", old.strip(), re.IGNORECASE) or re.search(
                r"ть?ся$", new.strip(), re.IGNORECASE
            ):
                reason = "Уточнена форма глагола: инфинитив -ться или третье лицо -тся."
            elif (
                re.sub(r"[\s-]+", "", old).lower() == re.sub(r"[\s-]+", "", new).lower()
            ):
                reason = "Проверено слитное, раздельное или дефисное написание."
            elif old.strip().lower() in TYPO_MAP:
                reason = "Исправлена словарная опечатка с учётом формы слова."
        edits.append(
            TextEdit(
                id=index,
                start=start,
                end=end,
                original=old,
                replacement=new,
                type=kind,
                label=label,
                reason=reason,
            )
        )
    return edits


def apply_edits(
    original: str, edits: list[TextEdit], accepted_ids: set[int] | None = None
) -> str:
    """Применяет выбранные правки к исходному тексту."""

    chosen = [e for e in edits if accepted_ids is None or e.id in accepted_ids]
    chosen.sort(key=lambda e: e.start)
    result: list[str] = []
    cursor = 0
    for edit in chosen:
        if edit.start < cursor:
            continue
        result.append(original[cursor : edit.start])
        result.append(edit.replacement)
        cursor = edit.end
    result.append(original[cursor:])
    return "".join(result)


def sanitize_model_text(raw: str) -> str:
    """Убирает служебные обёртки, которые иногда добавляет модель."""

    text = raw.strip()
    if not text:
        return ""

    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip().startswith("```"):
            lines = lines[:-1]
        text = "\n".join(lines).strip()

    label_re = re.compile(
        r"^(исправленный|готовый|итоговый)\s+текст\s*[:\-—]\s*",
        re.IGNORECASE,
    )
    text = label_re.sub("", text).strip()

    chatter_re = re.compile(
        r"^(вот|ниже)\s+(исправленный|готовый|итоговый)\s+текст\s*[:\-—]?\s*",
        re.IGNORECASE,
    )
    text = chatter_re.sub("", text).strip()
    return text
