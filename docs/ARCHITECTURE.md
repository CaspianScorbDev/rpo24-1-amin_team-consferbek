# Архитектура КонсферБека

## Поток обработки

```mermaid
flowchart LR
    U[Пользователь] --> V[Vue 3 интерфейс]
    V -->|/api/v1/check| API[FastAPI маршруты]
    V -->|/api/v1/structure| API
    E[Внешний клиент] -->|/api/v1/compose| API
    V -->|/api/v1/documents| API
    API --> P[processor.py - оркестрация]
    P --> C[corrector.py - локальные правки и diff]
    P --> S[structurer.py - локальный конспект]
    P --> O[ollama.py - Qwen3]
    API --> D[DocumentStore - SQLite]
    D --> DB[(data/consferbek.db)]
    O --> Q[Ollama API - localhost:11434]
    V --> H[История и экспорт]
```

## Что за что отвечает

| Область | Файлы | Ответственность |
|---|---|---|
| Запуск | `app/main.py`, `app/api/server.py` | Создание FastAPI, CORS, lifecycle, раздача `frontend/dist` |
| HTTP API | `app/api/v1/*.py` | Health/status, обработка текста и CRUD истории |
| Контракт данных | `app/schemas.py` | Валидация запросов и форматы ответов |
| Оркестрация | `app/services/processor.py` | Выбор LLM/local, fallback, проверка ответов и метрики |
| Проверка текста | `app/services/corrector.py` | Словарь опечаток, пробелы, пунктуация, позиции правок |
| Конспектирование | `app/services/structurer.py` | Локальное оформление в Markdown и очистка ответа модели |
| ИИ | `app/services/ollama.py` | Проверка доступности модели и вызов Ollama |
| Хранилище | `app/storage/documents.py` | SQLite, сохранение, список, открытие и удаление документов |
| Настройки | `app/config/settings.py` | `.env`, модель, таймаут и путь к БД |
| Рабочее место | `frontend/src/views/WorkspaceView.vue`, `frontend/src/stores/workspace.ts` | Редактор, режимы, запуск обработки, принятие правок |
| Результаты | `frontend/src/components/ResultPanel.vue`, `NotePreview.vue` | Просмотр правок/конспекта, копирование, скачивание, сохранение |
| История | `frontend/src/views/HistoryView.vue` | Поиск, фильтры, открытие и удаление сохранённых результатов |
| Клиент API | `frontend/src/api/client.ts` | HTTP-запросы и единая обработка ошибок |

## Границы и текущие ограничения

- Авторизации нет; приложение рассчитано на локальный компьютер.
- Поддерживаются `.txt` и Markdown до 10 000 символов на входе.
- DOCX, PDF и аудио пока не импортируются.
- При недоступной Ollama сервис автоматически переходит на локальные правила.
- История хранится в SQLite и подключается через volume в Docker.

## Как проходит «Проверить и оформить»

```mermaid
sequenceDiagram
    actor U as Пользователь
    participant V as workspace.ts
    participant A as FastAPI
    participant P as processor.py
    participant O as Ollama
    U->>V: Запустить обработку
    V->>A: POST /check
    A->>P: check_text
    alt auto/llm и модель доступна
        P->>O: Исправить текст
        O-->>P: Ответ модели
        Note over P: Проверка ответа; fallback при ошибке
    else local или модель недоступна
        Note over P: Встроенные правила
    end
    P-->>V: Исправленный текст и позиции правок
    V->>A: POST /structure с исправленным текстом
    A->>P: structure_text
    P-->>V: Markdown-конспект
    U->>V: Принять/отклонить правки
    Note over V: Для учёта изменений нужно обновить конспект
    U->>V: Сохранить в историю
    V->>A: POST /documents
    Note over A: Запись в SQLite только по кнопке
```

`POST /compose` объединяет оба этапа для внешних клиентов. Интерфейс вызывает `/check` и `/structure` последовательно, чтобы сохранить результат проверки даже при ошибке оформления.

## Остальные файлы

| Путь | Роль |
|---|---|
| `frontend/src/App.vue`, `main.ts`, `router/index.ts` | Корень приложения, маршруты редактора, истории и страницы о проекте |
| `frontend/src/stores/status.ts`, `components/ModelStatus.vue` | Проверка доступности API и модели |
| `frontend/src/components/TextEditor.vue`, `EditCard.vue` | Ввод/импорт текста и принятие отдельных исправлений |
| `frontend/src/components/MarkdownView.vue`, `utils/markdown.ts` | Отображение Markdown с экранированием исходного HTML |
| `frontend/src/utils/history.ts`, `text.ts` | Восстановление сохранённых результатов, Unicode-позиции, экспорт |
| `frontend/src/components/AppHeader.vue`, `AppIcon.vue`, `ToastStack.vue`, `composables/useToast.ts` | Навигация, иконки и уведомления |
| `frontend/src/assets/main.css`, `views/AboutView.vue` | Общие стили и информация о продукте |
| `frontend/vite.config.ts`, `tsconfig*.json`, `eslint.config.ts` | Сборка, proxy API, TypeScript и линтер |
| `tests/`, `frontend/tests/`, `.github/workflows/checks.yml` | Регрессии сервисов, HTTP-контракты, проверки интерфейсных утилит и CI |
| `Dockerfile`, `docker-compose.yml`, `.dockerignore`, `Makefile` | Сборка и команды запуска/проверки; FastAPI обслуживает UI без nginx |
| `pyproject.toml`, `uv.lock`, `frontend/package*.json` | Зависимости Python и Node, зафиксированные версии |
| `project.md`, `passport.txt`, `ustav.txt`, `consfer.txt` | Исходное описание, организационные документы и требования; не исполняемый код |
| `backend/README.md` | Указатель на фактический backend в `app/` |

## Что пока не входит в продукт

- История хранит конечный текст, но не список решений по каждой правке. При открытии проверки доступен сохранённый результат; для нового списка правок нужна новая проверка.
- Настройка `style` влияет на запрос к модели; локальное оформление использует единый набор правил.
- Проверки ответа модели эвристические: они не гарантируют отсутствие смысловых ошибок. Текст требует просмотра пользователем.
- Публичное развёртывание с авторизацией, распределённая БД и импорт новых форматов потребуют отдельной реализации.
- Пользовательский словарь терминов пока отсутствует. В `ustav.txt` он упомянут как возможная мера снижения риска ошибок на специальных терминах.
- Критерии из устава «не менее 80% исправленных ошибок на 10 конспектах» и «обработка не дольше двух минут» требуют отдельной проверки на эталонном наборе и целевом оборудовании. Тесты и успешная сборка не подтверждают качество модели на реальных учебных материалах.
