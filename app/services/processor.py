"""Оркестрация проверки и структурирования текста."""

from __future__ import annotations

import time

from app.schemas import (
    CheckRequest,
    CheckResponse,
    ComposeRequest,
    ComposeResponse,
    EditCounts,
    EditOut,
    StructureRequest,
    StructureResponse,
)
from app.services.correction_guard import valid_correction
from app.services.corrector import (
    EDITABLE_WORDS,
    TextEdit,
    build_edits,
    local_correct,
    sanitize_model_text,
)
from app.services.ollama import OllamaError, ollama_service
from app.services.structurer import local_structure, sanitize_markdown
from app.services.text_protection import protect_text

# Ограничения глубины проверки вставляются в пользовательский промпт.
# Дополнительно они проверяются кодом: одной инструкции для LLM недостаточно.
DEPTH_SCOPE = {
    "spelling": (
        "только орфографические ошибки и опечатки. "
        "Не меняй пунктуацию, пробелы, порядок слов и формулировки"
    ),
    "punctuation": (
        "орфографические ошибки, опечатки, пунктуацию и пробелы. "
        "Не переписывай предложения и не меняй смысл"
    ),
    "style": (
        "орфографию, пунктуацию, пробелы, а также явные стилистические недочёты: "
        "повторы, канцелярит и корявые формулировки. Смысл, факты и порядок мыслей сохрани"
    ),
}

# Требования к оформлению конспекта. Они относятся ко второму этапу,
# а не к орфографическим исправлениям исходного текста.
STYLE_SCOPE = {
    "academic": (
        "академический конспект: нейтральный учебный стиль, чёткие формулировки. "
        "Объём — не больше исходного текста более чем в 1,4 раза"
    ),
    "summary": (
        "краткий конспект: только главные мысли и ключевые факты, без воды. "
        "Объём — примерно 50–70% исходного текста"
    ),
    "detailed": (
        "подробный конспект: раскрывай каждый тезис, сохраняй примеры и пояснения. "
        "Объём — не больше исходного текста более чем в 1,8 раза"
    ),
}

# Минимум/максимум объёма тела конспекта относительно исходника.
# Это эвристика против обрезанных или чрезмерно длинных ответов, не проверка фактов.
STYLE_MIN_RATIO = {"academic": 0.3, "summary": 0.18, "detailed": 0.42}
# Модель оформляет черновик заголовками и списками, поэтому итог закономерно
# длиннее исходника. Поэтому верхняя граница допускает запас на оформление.
STYLE_MAX_RATIO = {"academic": 3.6, "summary": 3.0, "detailed": 4.2}

# Системные сообщения задают две разные роли одной модели:
# корректор сохраняет авторский текст, редактор оформляет его в конспект.
SYSTEM_CORRECTOR = (
    "Ты — профессиональный корректор русского языка. "
    "Ты бережно относишься к авторскому тексту, не добавляешь комментарии "
    "и никогда не выдумываешь факты. Отвечай только исправленным текстом."
)

SYSTEM_EDITOR = (
    "Ты — методист и редактор учебных конспектов. "
    "Ты оформляешь черновики в ясные структурированные конспекты на русском языке. "
    "Отвечай только Markdown-текстом, без пояснений и без обёртки в код."
)


def _check_prompt(text: str, depth: str) -> str:
    # text уже содержит маски вместо кода, адресов и защищённых терминов.
    # Весь набор требований отправляется как сообщение user, отдельно от system.
    return (
        f"Исправь в тексте {DEPTH_SCOPE[depth]}.\n\n"
        "Требования:\n"
        "1. Сохрани все факты, имена, числа, термины и структуру абзацев.\n"
        "2. Не сокращай и не дополняй текст, не меняй порядок предложений.\n"
        "3. Верни только исправленный текст без заголовков-комментариев, "
        "без markdown-разметки и без пояснений.\n"
        "4. Метки ⟦CONSFER…⟧ обозначают защищённые фрагменты. "
        "Скопируй каждую метку ровно один раз, в том же порядке и без изменений.\n"
        "5. Не добавляй и не удаляй отрицания не/ни, числа и факты. "
        "Не исправляй имена, термины и сокращения, если не уверен.\n"
        "6. Различай -тся/-ться, Н/НН, Ь/Ъ, не/ни, тоже/то же, также/так же, "
        "чтобы/что бы, зато/за то и в течение/в течении по контексту. "
        "Правильный текст оставляй без изменений.\n\n"
        f'Текст:\n"""\n{text}\n"""'
    )


def _structure_prompt(text: str, style: str, title: str | None) -> str:
    # Если заголовок задан, просим модель использовать его; иначе — придумать по тексту.
    title_rule = (
        f"Заголовок первого уровня должен быть: «{title}».\n"
        if title
        else "Придумай точный заголовок первого уровня по содержанию текста.\n"
    )
    if len(text) < 400:
        # Для короткой записи просим список тезисов: требование нескольких
        # больших разделов побуждало бы модель дополнять исходный материал.
        return (
            "Оформи короткую запись в Markdown.\n"
            f"{title_rule}Стиль: {STYLE_SCOPE[style]}.\n"
            "Начни с одной строки # Заголовок. Ниже запиши каждый исходный тезис "
            "одним пунктом списка. Не добавляй пояснений, примеров и новых фактов. "
            "Ограничься исходным объёмом плюс заголовок.\n\n"
            f"Черновик:\n{text}"
        )
    return (
        "Преврати черновик в структурированный конспект.\n\n"
        f"Формат: {STYLE_SCOPE[style]}.\n"
        "Требования:\n"
        f"- {title_rule}"
        "- Раздели материал на 2–7 логических разделов с заголовками второго уровня (##).\n"
        "- Внутри разделов используй короткие абзацы и маркированные списки.\n"
        "- Выделяй **ключевые термины** жирным.\n"
        "- Сохрани все факты, имена, числа и примеры, ничего не выдумывай.\n"
        "- Не добавляй определения, примеры, выводы и оценки, которых нет в черновике.\n"
        "- Не расширяй материал: лучше короче и точнее, чем длиннее и с домыслами.\n"
        "- Не используй таблицы, картинки и код. Не оборачивай ответ в ```.\n\n"
        f'Черновик:\n"""\n{text}\n"""'
    )


def _valid_correction(
    original: str, corrected: str, depth: str, terms: list[str] | tuple[str, ...] = ()
) -> bool:
    # Контроль правок вынесен в отдельный модуль, общий для всех глубин проверки.
    return valid_correction(original, corrected, depth, terms)


def _valid_markdown(source: str, markdown: str, style: str) -> bool:
    # Требуем заголовок H1, непустое тело и приемлемый объём. Эта проверка
    # не устанавливает, верны ли факты и выводы сгенерированного конспекта.
    body = markdown.strip()
    heading, _, content = body.partition("\n")
    if not heading.startswith("# ") or not content.strip():
        return False
    ratio = len(content.strip()) / max(1, len(source))
    max_ratio = STYLE_MAX_RATIO.get(style, 2.2)
    if len(content.strip()) > max(45, len(source) * max_ratio):
        return False
    return ratio >= STYLE_MIN_RATIO.get(style, 0.3)


def _to_counts(edits: list[TextEdit]) -> EditCounts:
    counts = EditCounts(total=len(edits))
    for edit in edits:
        if hasattr(counts, edit.type):
            setattr(counts, edit.type, getattr(counts, edit.type) + 1)
    return counts


def _to_edit_out(edit: TextEdit) -> EditOut:
    return EditOut(
        id=edit.id,
        start=edit.start,
        end=edit.end,
        original=edit.original,
        replacement=edit.replacement,
        type=edit.type,
        label=edit.label,
        reason=edit.reason,
    )


def _summary(counts: EditCounts) -> str:
    if counts.total == 0:
        return "Правок не предложено. Проверьте текст самостоятельно."
    details: list[str] = []
    if counts.spelling:
        details.append(f"орфография — {counts.spelling}")
    if counts.punctuation:
        details.append(f"пунктуация — {counts.punctuation}")
    if counts.spacing:
        details.append(f"пробелы — {counts.spacing}")
    if counts.case:
        details.append(f"регистр — {counts.case}")
    if counts.wording:
        details.append(f"формулировки — {counts.wording}")
    suffix = f" ({', '.join(details)})" if details else ""
    return f"Найдено правок: {counts.total}{suffix}."


def _short_error(error: Exception) -> str:
    message = str(error).replace("\n", " ").strip()
    return message[:180] if message else "неизвестная ошибка"


async def check_text(request: CheckRequest) -> CheckResponse:
    # Первый этап: исходник → локальные правила → LLM → проверка ответа → правки.
    started = time.perf_counter()
    warnings: list[str] = []
    original = request.text
    # Локальный результат готовим заранее: он даёт базовые исправления модели
    # и используется как резерв при её недоступности или неподходящем ответе.
    baseline = local_correct(original, request.depth, request.protected_terms)
    # Значения защищённых фрагментов остаются здесь; LLM получает только метки.
    protected = protect_text(baseline, request.protected_terms, EDITABLE_WORDS)
    corrected = ""
    engine = "local"
    model: str | None = None

    # В local генерации нет. auto и llm оба допускают возврат к локальным правилам.
    if request.mode == "local":
        warnings.append("Выбран встроенный движок без языковой модели.")
    elif not (status := await ollama_service.status()).available:
        warnings.append(status.message)
    else:
        try:
            # Запрос содержит роль корректора и конкретную задачу. Температура
            # для стиля чуть выше; исправление опечаток требует меньшей вариативности.
            raw, model = await ollama_service.chat(
                [
                    {"role": "system", "content": SYSTEM_CORRECTOR},
                    {
                        "role": "user",
                        "content": _check_prompt(protected.masked, request.depth),
                    },
                ],
                temperature=0.1 if request.depth != "style" else 0.25,
                num_predict=4096,
            )
            try:
                # Убираем служебную обёртку, проверяем метки и возвращаем защищённые
                # значения. Затем повторно применяем известные локальные правила.
                candidate = protected.restore(sanitize_model_text(raw))
                candidate = local_correct(
                    candidate, request.depth, request.protected_terms
                )
            except ValueError:
                # Потерянная, изменённая или продублированная метка отклоняет ответ.
                candidate = ""
            # engine=llm выставляется только после принятия результата валидатором.
            # Успешный HTTP-запрос ещё не означает, что предложенные правки допустимы.
            if _valid_correction(
                original, candidate, request.depth, request.protected_terms
            ):
                corrected = candidate
                engine = "llm"
            else:
                warnings.append(
                    "Ответ модели нарушил ограничения проверки текста — "
                    "применён встроенный локальный движок."
                )
        except OllamaError as exc:
            warnings.append(
                f"Локальный ИИ недоступен: {_short_error(exc)}. "
                "Использован встроенный движок."
            )

    if not corrected:
        # Единая точка fallback: режим local, недоступная модель или отказ проверки.
        corrected = baseline
        if request.depth == "style" and engine == "local":
            warnings.append(
                "Глубокая стилистическая правка доступна при запущенной Ollama с моделью Qwen3."
            )
        model = None

    # Разницу строим с настоящим исходником после восстановления всех фрагментов.
    # Позиции нужны интерфейсу для принятия и отклонения отдельных изменений.
    edits = build_edits(original, corrected)
    counts = _to_counts(edits)
    elapsed = int((time.perf_counter() - started) * 1000)

    return CheckResponse(
        original=original,
        corrected=corrected,
        edits=[_to_edit_out(edit) for edit in edits],
        counts=counts,
        summary=_summary(counts),
        engine=engine,  # type: ignore[arg-type]
        model=model,
        elapsed_ms=elapsed,
        warnings=warnings,
    )


async def structure_text(request: StructureRequest) -> StructureResponse:
    # Второй этап: оформление текста в Markdown. У него собственные engine,
    # warnings и fallback: проверка и конспект могут использовать разные движки.
    started = time.perf_counter()
    warnings: list[str] = []
    source = request.text
    markdown = ""
    title = (request.title or "").strip() or "Конспект"
    engine = "local"
    model: str | None = None

    if request.mode == "local":
        warnings.append("Выбран встроенный движок без языковой модели.")
    elif not (status := await ollama_service.status()).available:
        warnings.append(status.message)
    else:
        try:
            # Та же модель получает другую системную роль и требования к стилю.
            # Маскирование и protected_terms из /check на этом этапе не применяются.
            raw, model = await ollama_service.chat(
                [
                    {"role": "system", "content": SYSTEM_EDITOR},
                    {
                        "role": "user",
                        "content": _structure_prompt(
                            source, request.style, request.title
                        ),
                    },
                ],
                temperature=0.3,
                num_predict=4096,
            )
            # Сначала приводим оформление к Markdown, потом оцениваем его форму и объём.
            candidate_title, candidate = sanitize_markdown(raw, title)
            if _valid_markdown(source, candidate, request.style):
                markdown = candidate
                title = candidate_title
                engine = "llm"
            else:
                warnings.append(
                    "Объём или формат ответа модели не подошёл. Использовано встроенное оформление."
                )
        except OllamaError as exc:
            warnings.append(
                f"Локальный ИИ недоступен: {_short_error(exc)}. "
                "Использовано встроенное оформление."
            )

    if not markdown:
        # Даже без принятого ответа модели возвращаем локально оформленный конспект.
        local_title, markdown = local_structure(source, request.title)
        title = local_title
        model = None

    elapsed = int((time.perf_counter() - started) * 1000)
    return StructureResponse(
        title=title,
        markdown=markdown,
        source_chars=len(source),
        engine=engine,  # type: ignore[arg-type]
        model=model,
        elapsed_ms=elapsed,
        warnings=warnings,
    )


async def compose_text(request: ComposeRequest) -> ComposeResponse:
    # /compose последовательно объединяет оба этапа. На оформление передаём
    # именно исправленный текст, а не исходный черновик и не список правок.
    check = await check_text(
        CheckRequest(
            text=request.text,
            mode=request.mode,
            depth=request.depth,
            protected_terms=request.protected_terms,
        )
    )
    structure = await structure_text(
        StructureRequest(
            text=check.corrected,
            mode=request.mode,
            title=request.title,
            style=request.style,
        )
    )
    # Не дублируем одинаковые предупреждения в двух блоках.
    structure.warnings = [w for w in structure.warnings if w not in check.warnings]
    return ComposeResponse(check=check, structure=structure)


def max_text_length() -> int:
    from app.schemas import MAX_TEXT_LENGTH

    return MAX_TEXT_LENGTH
