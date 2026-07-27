# AI Code Reviewer

AI Code Reviewer — это backend-сервис на FastAPI, который принимает фрагмент кода, отправляет его в DeepSeek API для анализа, проверяет ответ модели, сохраняет историю запусков и предоставляет REST API для просмотра результатов.

## Возможности

- Создание нового code review
- Анализ кода через DeepSeek API
- Серверная валидация ответа модели
- История всех попыток анализа
- Повторный запуск анализа (rerun)
- Swagger UI
- SQLite + SQLAlchemy
- Автоматические тесты (13)
- Docker
- GitHub Actions

---

## Используемые технологии

- Python 3.12
- FastAPI
- SQLAlchemy
- SQLite
- Pydantic
- HTTPX
- Pytest
- Docker

---

## Установка

Клонировать проект:

```bash
git clone <YOUR_REPOSITORY_URL>
cd ai-code-reviewer
```

Создать виртуальное окружение:

```bash
python -m venv .venv
```

Windows

```bash
.venv\Scripts\activate
```

Linux / macOS

```bash
source .venv/bin/activate
```

Установить зависимости

```bash
pip install -r requirements.txt
```

или

```bash
pip install -e ".[dev]"
```

---

## Настройка

Создать файл `.env`

```bash
cp .env.example .env
```



```env
APP_ENV=development
DATABASE_URL=sqlite:///./data/reviewer.db
DEEPSEEK_API_KEY=
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-chat
LLM_TIMEOUT_SECONDS=30

```

---

## Запуск

```bash
uvicorn app.main:app --reload
```

После запуска:

Swagger

```
http://127.0.0.1:8000/docs
```

Health

```
http://127.0.0.1:8000/health
```

---

## API

### POST /reviews

Создает новое ревью.

### GET /reviews

Возвращает список ревью.

### GET /reviews/{review_id}

Возвращает подробную информацию о ревью.

### POST /reviews/{review_id}/rerun

Создает новую попытку анализа.

### GET /health

Проверяет состояние API, базы данных и конфигурации LLM.

---

## Запуск тестов

```bash
pytest
```

Проект содержит **13 автоматических тестов**.

Во время тестирования DeepSeek API заменяется mock-клиентом.

---

## Docker

Собрать образ

```bash
docker build -t ai-code-reviewer .
```

Запустить контейнер

```bash
docker run -p 8000:8000 ai-code-reviewer
```

---

## Архитектура

- `api/` — маршруты FastAPI
- `clients/` — клиент DeepSeek API
- `core/` — конфигурация приложения
- `db/` — подключение к базе данных
- `models/` — модели SQLAlchemy
- `schemas/` — Pydantic-схемы
- `services/` — бизнес-логика
- `tests/` — автоматические тесты

---

## Ограничения

- Сервис не исполняет пользовательский код.
- Ответ LLM не считается гарантированно правильным.
- Все ответы модели проходят серверную проверку через Pydantic.
- История предыдущих запусков не удаляется.

---

## Автор

Sabina Kenzhebekova