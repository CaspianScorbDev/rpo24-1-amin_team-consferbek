# КонсферБек (Consfer)

Локальный редактор русскоязычных конспектов. Загрузите черновик в формате TXT или Markdown, проверьте предложенные правки и получите конспект с заголовками и списками. Результат можно скопировать или скачать на компьютер.

Для быстрого старта подходит режим **«Без ИИ»**. Для проверки с языковой моделью установите Ollama и скачайте Qwen3 8B.

Инструкции установки: [Windows](#первый-запуск-на-windows), [Linux](#первый-запуск-на-linux), [macOS](#первый-запуск-на-macos). Также доступен [запуск через Docker](#настройки-и-docker).

## Первый запуск на Windows

Понадобятся [Git](https://git-scm.com/install/windows), [uv](https://docs.astral.sh/uv/getting-started/installation/) и [Node.js](https://nodejs.org/en/download) с npm. Рекомендуем Node.js 24.12 или новее. Также подходит ветка 22 начиная с 22.18. Python 3.14 установит uv.

В PowerShell установите недостающие инструменты. Если Git, uv или Node.js уже установлены, пропустите соответствующую команду.

```powershell
winget install --id Git.Git -e
winget install --id astral-sh.uv -e
winget install --id OpenJS.NodeJS.LTS -e
```

Перезапустите PowerShell и проверьте версии.

```powershell
git --version
uv --version
node --version
npm.cmd --version
```

### 1. Скачайте проект

```powershell
Set-Location "$HOME\Documents"
git clone https://github.com/CaspianScorbDev/rpo24-1-amin_team-consferbek.git consfer
```

Если папка `consfer` уже существует, перейдите к следующему шагу. В командах ниже замените путь, если выбрали другую папку.

### 2. Запустите API в первом окне PowerShell

```powershell
Set-Location "$HOME\Documents\consfer"
uv python install 3.14
uv sync --locked
uv run uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Оставьте окно открытым. Перейдите на [страницу проверки API](http://127.0.0.1:8000/api/v1/health). В ответе должно быть `"status": "ok"`. Интерактивная документация доступна по адресу [127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

### 3. Запустите сайт во втором окне PowerShell

```powershell
Set-Location "$HOME\Documents\consfer\frontend"
npm.cmd ci
npm.cmd run dev
```

Откройте [редактор](http://127.0.0.1:5173/). Если Vite указал другой порт, используйте адрес из терминала. Оба окна должны оставаться открытыми. Для остановки нажмите `Ctrl+C` в каждом окне.

## Первый запуск на Linux

Понадобятся Git, curl, uv и Node.js 24 с npm. Команды установки системных пакетов ниже предназначены для Ubuntu/Debian; в других дистрибутивах установите Git и curl через свой пакетный менеджер.

```bash
sudo apt update
sudo apt install -y git curl ca-certificates
```

Установите [uv](https://docs.astral.sh/uv/getting-started/installation/) и [nvm](https://github.com/nvm-sh/nvm#installing-and-updating) для управления версиями Node.js. Если инструмент уже установлен, пропустите его установку.

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.42.0/install.sh | bash
```

Откройте новое окно терминала, затем установите Node.js 24 и проверьте инструменты:

```bash
nvm install 24
git --version
uv --version
node --version
npm --version
```

Если nvm уже установлен с другой версией Node.js по умолчанию, в каждом новом терминале проекта выполняйте `nvm use 24`. Далее перейдите к [запуску API и сайта на Linux/macOS](#запуск-api-и-сайта-на-linuxmacos).

## Первый запуск на macOS

Установите [Homebrew](https://brew.sh/), если его ещё нет. После установки выполните предложенные Homebrew команды добавления `brew` в PATH и откройте новое окно приложения «Терминал».

Установите Git, uv и Node.js 24 с npm:

```bash
brew install git uv node@24
```

Homebrew не добавляет `node@24` в PATH автоматически. Для стандартной оболочки macOS (zsh) добавьте строку в `~/.zprofile`:

```bash
echo 'export PATH="$(brew --prefix node@24)/bin:$PATH"' >> ~/.zprofile
```

Если эта строка уже есть, повторно добавлять её не нужно. Для Bash используйте `~/.bash_profile` вместо `~/.zprofile`. Откройте новое окно терминала и проверьте версии:

```bash
git --version
uv --version
node --version
npm --version
```

Далее выполните общие команды запуска ниже. Python 3.14 установит uv; отдельно устанавливать Python через Homebrew не требуется.

## Запуск API и сайта на Linux/macOS

### 1. Скачайте проект

```bash
mkdir -p "$HOME/Documents"
cd "$HOME/Documents"
git clone https://github.com/CaspianScorbDev/rpo24-1-amin_team-consferbek.git consfer
```

Если проект уже скачан, пропустите клонирование. В дальнейших командах замените путь, если ваша папка проекта находится в другом месте.

### 2. Запустите API в первом терминале

```bash
cd "$HOME/Documents/consfer"
uv python install 3.14
uv sync --locked
uv run uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Оставьте терминал открытым. Проверьте [API](http://127.0.0.1:8000/api/v1/health): в ответе должно быть `"status": "ok"`. Документация API доступна по адресу [127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

### 3. Запустите сайт во втором терминале

```bash
cd "$HOME/Documents/consfer/frontend"
npm ci
npm run dev
```

Откройте [редактор](http://127.0.0.1:5173/). Если Vite выбрал другой порт, используйте адрес из терминала. Для работы сайта оба терминала должны оставаться открытыми; остановка — `Ctrl+C` в каждом.

## Проверка работы без модели

Шаги одинаковы для Windows, Linux и macOS.

1. Сохраните пример ниже в файл `lecture.txt` в кодировке UTF-8.
2. Нажмите **«Файл»**, выберите файл, затем **«Без ИИ» → «Проверить и оформить»**.
3. На вкладке **«Правки»** раскройте итоговый текст. Например, «ашыбки» должно превратиться в «ошибки».
4. Отклоните одну правку, нажмите **«Обновить»** и сравните результат на вкладке **«Конспект»**.
5. Скачайте текст со вкладки «Правки» в TXT или конспект со вкладки «Конспект» в Markdown.

```text
Основы программирования

алгоритм это последовательность действий для решения задачи.
В цикле одни и те же действия повторяются несколько раз.
Тестирование помогает найти ашыбки в программе.
```

Лимит исходного черновика — 10 000 символов. Браузер читает файл и передаёт серверу его содержимое в JSON. Для DOCX, PDF и аудио импорт пока не реализован. Без модели работают словарь опечаток, правила расстановки пробелов и простое разбиение на разделы.

Готовый файл для первой проверки находится в [`examples/lecture.txt`](examples/lecture.txt). Загрузите его кнопкой **«Файл»**, выберите режим **«Qwen3»** и нажмите **«Проверить и оформить»**.

В поле **«Не исправлять эти слова»** можно указать имена и термины через запятую. При проверке код, ссылки, пути и эти термины сохраняются. Режим «Только орфография» не удаляет повторы и не расставляет пунктуацию. Подробности правил, ограничений и замера качества — в [docs/SPELLING.md](docs/SPELLING.md).

## Подключение Qwen3 через Ollama

Модель [qwen3:8b](https://ollama.com/library/qwen3:8b) занимает около 5,2 ГБ на диске. Выберите способ установки Ollama для своей системы:

- **Windows:** скачайте [Ollama для Windows](https://ollama.com/download/windows), запустите приложение и откройте новое окно PowerShell.
- **macOS:** скачайте [Ollama для macOS](https://ollama.com/download/mac), перенесите приложение в «Программы» и запустите его. Либо установите через Homebrew и запустите фоновый сервис:

  ```bash
  brew install ollama
  brew services start ollama
  ```

- **Linux:** установите Ollama по [официальной инструкции](https://docs.ollama.com/linux):

  ```bash
  curl -fsSL https://ollama.com/install.sh | sh
  ```

  На системе с systemd проверьте сервис командой `systemctl status ollama`; при необходимости запустите его: `sudo systemctl start ollama`. Если systemd нет, запустите `ollama serve` в отдельном терминале и оставьте его открытым.

После установки выполните в новом терминале (на Windows — в PowerShell):

```powershell
ollama pull qwen3:8b
ollama list
```

Проверьте [состояние модели](http://127.0.0.1:8000/api/v1/status). Значение `model_available: true` означает, что сервис нашёл модель. Выберите **«Qwen3»** в редакторе и повторите проверку текста. Первый запрос может занять больше минуты.

Чтобы проверить генерацию сразу на двух этапах, выполните в PowerShell при запущенном API.

```powershell
$body = @{
    text = "алгоритм это последовательность действий для решения задачи. В цикле одни и те же действия повторяются несколько раз. Тестирование помогает найти ашыбки в программе."
    mode = "llm"
    title = "Алгоритмы"
} | ConvertTo-Json
$result = Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/api/v1/compose" -ContentType "application/json; charset=utf-8" -Body ([Text.Encoding]::UTF8.GetBytes($body))
$result.check | Format-List engine,model,corrected,elapsed_ms,warnings
$result.structure | Format-List engine,model,markdown,elapsed_ms,warnings
```

На Linux/macOS тот же запрос можно выполнить через curl при запущенном API:

```bash
curl -fsS http://127.0.0.1:8000/api/v1/compose \
  -H 'Content-Type: application/json' \
  -d '{"text":"Тестирование помогает найти ашыбки в программе.","mode":"llm","title":"Тестирование"}'
```

Проверка и оформление могут использовать разные движки. Для каждого этапа `engine = llm` и `model = qwen3:8b` подтверждают, что сервис использовал ответ Qwen3. Если `engine = local`, обработку выполнили встроенные правила. Причину смотрите в `warnings`. В режимах «Авто» и «Qwen3» сервис может перейти на встроенные правила, если модель недоступна или её ответ не прошёл проверку. «Без ИИ» не вызывает модель для обработки текста.

## Повторный запуск

Запустите Ollama, если хотите использовать модель: приложение на Windows/macOS, сервис или `ollama serve` на Linux, либо `brew services start ollama` для установки через Homebrew. Затем откройте два терминала.

### Windows (PowerShell)

**Окно 1 — API**

```powershell
Set-Location "$HOME\Documents\consfer"
uv run uvicorn app.main:app --reload
```

**Окно 2 — сайт**

```powershell
Set-Location "$HOME\Documents\consfer\frontend"
npm.cmd run dev
```

### Linux/macOS

**Терминал 1 — API**

```bash
cd "$HOME/Documents/consfer"
uv run uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

**Терминал 2 — сайт**

```bash
cd "$HOME/Documents/consfer/frontend"
npm run dev
```

Откройте [сайт](http://127.0.0.1:5173/). После обновления зависимостей повторите `uv sync --locked` в корне и `npm ci` в папке `frontend` (в PowerShell — `npm.cmd ci`).

## API и устройство проекта

Полная диаграмма потока данных и таблица ответственности файлов находятся в [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

| Метод и путь | Назначение |
|---|---|
| `GET /api/v1/health` | Проверка доступности сервера |
| `GET /api/v1/status` | Модель, режим работы и лимит символов |
| `POST /api/v1/check` | Исправленный текст, список правок и статистика |
| `POST /api/v1/structure` | Заголовок и конспект в Markdown |
| `POST /api/v1/compose` | Проверка и конспект в полях `check` и `structure` |
| `GET /api/v1/documents` | Список сохранённых документов с `limit` и `offset` |
| `POST /api/v1/documents` | Сохранение выбранного результата |
| `GET /api/v1/documents/{id}` | Открытие документа |
| `DELETE /api/v1/documents/{id}` | Удаление документа из истории |

- `frontend/src/` — редактор Vue 3 и TypeScript. Во время разработки Vite перенаправляет запросы `/api` на порт 8000.
- `app/main.py`, `app/api/` и `app/schemas.py` — приложение FastAPI, маршруты и схемы JSON.
- `app/services/` — проверка текста, оформление конспекта и клиент Ollama.
- `app/storage/` — история SQLite. Файл `data/consferbek.db` создаётся автоматически. В интерфейсе история отключена; ранее сохранённые записи доступны через API. Не публикуйте базу с личными записями.
- `app/config/settings.py` — настройки по умолчанию. В корневом `.env` можно изменить `OLLAMA__MODEL`, `OLLAMA__HOST`, `OLLAMA__PORT`, `OLLAMA__TIMEOUT` и `DATABASE__PATH`. После изменения перезапустите API.

Авторизации нет. Для работы на одном компьютере используйте адрес `127.0.0.1`. Docker для этого способа запуска не требуется.

## Если что-то пошло не так

| Симптом | Что проверить |
|---|---|
| PowerShell не находит команду | Откройте новое окно после установки. Проверьте версии инструментов. Для npm используйте `npm.cmd`. |
| Linux/macOS не находит `uv`, `nvm` или `node` | Откройте новый терминал после установки. Для uv проверьте, что `~/.local/bin` есть в PATH; для nvm — что загружен `nvm.sh`. Для Homebrew `node@24` проверьте строку PATH из инструкции выше. |
| Linux: Ollama не отвечает | На systemd проверьте `systemctl status ollama`; иначе оставьте открытым терминал с `ollama serve`. |
| «Сервер офлайн» | Проверьте первое окно и откройте `/api/v1/health` на порту 8000. |
| Сайт не открывается на порту 8000 | В режиме разработки интерфейс открывается на порту 5173. |
| Модель не найдена | Запустите Ollama, выполните `ollama list` и проверьте точное имя `qwen3:8b`. |
| Порт уже занят | Проверьте, не запущена ли другая копия проекта. Остановите свою предыдущую копию через `Ctrl+C`. |

## Тесты и сборка

Выполните из корня проекта после установки зависимостей. Тесты используют временную базу и не требуют загруженной модели.

**Windows (PowerShell)**

```powershell
uv run python -m unittest discover -s tests -v
Set-Location frontend
npm.cmd test
npm.cmd run build
```

**Linux/macOS**

```bash
uv run python -m unittest discover -s tests -v
cd frontend
npm test
npm run lint:check
npm run build
```

После сборки перезапустите FastAPI из корня проекта. Он сможет отдавать готовый интерфейс из `frontend/dist` на [порту 8000](http://127.0.0.1:8000/) без отдельного процесса Vite.

## Настройки и Docker

Пример всех настроек находится в [.env.example](.env.example). Для обычного запуска скопируйте его в `.env`. В Docker настройки задаются секцией `environment` файла `docker-compose.yml`; корневой `.env` в образ не копируется.

Для запуска собранного интерфейса и API одной командой нужен Docker с Compose:

- На Windows/macOS установите и запустите [Docker Desktop](https://www.docker.com/products/docker-desktop/).
- На Linux установите [Docker Engine](https://docs.docker.com/engine/install/) и [плагин Compose](https://docs.docker.com/compose/install/linux/). Проверьте доступ к Docker командой `docker info`.

Из корня проекта выполните:

```sh
docker compose up --build
```

Откройте http://127.0.0.1:8000. SQLite хранится в именованном томе `consferbek-data` и сохраняется при пересоздании контейнера. Остановка: `docker compose down`.

Ollama необязательна и запускается отдельно на хосте. Контейнер обращается к ней через `host.docker.internal:11434`. Если Ollama слушает только loopback хоста, подключение из контейнера может быть недоступно: приложение продолжит работать встроенным движком. Для работы с моделью без изменения сетевых настроек используйте обычный локальный запуск.

На macOS/Linux доступны команды `make install`, `make test`, `make build`, `make dev-api` и `make dev-frontend`. В GitHub Actions тесты и сборка запускаются автоматически при push и pull request.

## Команда

- Амин — владелец продукта и разработчик.
- Саня — Scrum Master и разработчик.
- Данияр — тестировщик и разработчик.
