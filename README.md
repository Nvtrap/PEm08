# Мониторинг конкурентов — AI Ассистент

**Репозиторий:** [github.com/Nvtrap/PEm08](https://github.com/Nvtrap/PEm08)

Веб-приложение для анализа маркетинговых материалов конкурентов с помощью OpenAI: структурированная аналитика текста, оценка визуального стиля изображений, парсинг сайтов по URL и хранение последних запросов в истории.

## Кейс

Инструмент помогает маркетологам и продуктам быстро получать:

- **Анализ текста** — сильные и слабые стороны, уникальные предложения, рекомендации по текстам с сайтов и рекламы конкурентов.
- **Анализ изображений** — описание баннеров, скриншотов сайтов и упаковки, оценка дизайна (0–10), потенциал анимации, маркетинговые инсайты.
- **Парсинг сайтов** — извлечение title, H1, первого абзаца по URL (httpx + BeautifulSoup или Selenium для JS-страниц) с опциональным AI-анализом.
- **История** — последние 10 запросов для быстрого доступа.

Бэкенд на FastAPI, фронтенд — одностраничный интерфейс; опционально — desktop-сборка (PyQt6 + PyInstaller).

## Возможности

| Раздел | Описание |
|--------|----------|
| **Текст** | Вставка текста конкурента → структурированный отчёт (сильные/слабые стороны, УТП, рекомендации, резюме). |
| **Изображение** | Загрузка изображения → описание, оценка дизайна (design_score), анализ стиля, потенциал анимации, инсайты и рекомендации. |
| **Парсинг** | Ввод URL → извлечение контента страницы и его анализ (при необходимости — Selenium по списку URL из конфига). |
| **История** | Просмотр и очистка последних 10 запросов. |

## Стек

- **Backend:** Python 3.10+, FastAPI, Uvicorn, OpenAI API, httpx, BeautifulSoup4, Selenium (опционально).
- **Frontend:** HTML, CSS, vanilla JS.
- **Конфиг:** pydantic-settings, загрузка из `.env`.
- **Desktop:** PyQt6, QWebEngineView, PyInstaller.

## Установка и запуск

### 1. Клонирование

```bash
git clone https://github.com/Nvtrap/PEm08.git
cd PEm08
```

### 2. Виртуальное окружение и зависимости

```bash
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # Linux/macOS
pip install -r venv/requirements.txt
```

### 3. Настройка

Скопируйте пример конфига и задайте ключ OpenAI:

```bash
copy .env.example .env   # Windows
# cp .env.example .env   # Linux/macOS
```

В `.env` укажите (обязательно — ключ API):

```env
OPENAI_API_KEY=sk-proj-...
OPENAI_MODEL=gpt-4o-mini
OPENAI_VISION_MODEL=gpt-4o-mini
API_PORT=8000
```

Файл `.env` в репозиторий не попадает (см. `.gitignore`).

### 4. Запуск веб-приложения

```bash
python run.py
```

Откройте в браузере: **http://localhost:8000**

- Документация API: http://localhost:8000/docs  
- ReDoc: http://localhost:8000/redoc  

## Сборка desktop-приложения (опционально)

```bash
pip install -r requirements-desktop.txt
python build.py
```

Исполняемый файл: `dist/CompetitorMonitor.exe` (Windows). Запуск через bat-файл или `.\dist\CompetitorMonitor.exe`. Рядом с exe можно положить `.env` с ключом.

## Структура проекта

```
PEm08/
├── backend/           # FastAPI-приложение
│   ├── config.py      # Настройки из .env
│   ├── main.py        # Роуты, статика, CORS
│   └── services/      # openaiservice, parser, parsingservice, history, analyze
├── frontend/          # Статика (index.html, app.js, styles.css)
├── run.py             # Точка входа (uvicorn)
├── desktop_app.py     # Окно PyQt6 + встроенный сервер
├── build.py           # Сборка exe (PyInstaller)
├── .env.example       # Шаблон переменных окружения
├── venv/requirements.txt
└── requirements-desktop.txt
```

## API (кратко)

| Метод | Путь | Описание |
|-------|------|----------|
| POST | `/analyze_text` | Анализ текста (body: `{"text": "..."}`). |
| POST | `/analyze_image` | Анализ изображения (multipart, поле `file`). |
| POST | `/parse_demo` | Парсинг страницы по URL (body: `{"url": "..."}`). |
| POST | `/competitors/collect` | Сбор данных по URL из `COMPETITOR_URLS` (Selenium). |
| GET  | `/history` | Список последних 10 запросов. |
| DELETE | `/history` | Очистка истории. |

## Публикация на GitHub

**Нужен установленный Git.** Если команда `git` не находится:
- Установите [Git for Windows](https://git-scm.com/download/win), затем **полностью закройте и снова откройте Cursor** (чтобы подхватился PATH).
- Либо в PowerShell один раз выполните: `$env:Path = "C:\Program Files\Git\bin;" + $env:Path` — после этого в этой вкладке терминала команда `git` будет работать.

Если репозиторий ещё не создан, выполните в папке проекта:

```bash
git init
git add .
git commit -m "Initial commit: Мониторинг конкурентов — AI Ассистент"
git branch -M main
git remote add origin https://github.com/Nvtrap/PEm08.git
git push -u origin main
```

Перед этим создайте пустой репозиторий **PEm08** в аккаунте [Nvtrap](https://github.com/Nvtrap) на GitHub (без README и .gitignore). Файлы `.env`, `venv/`, `dist/` в коммит не попадут — они в `.gitignore`.

## Лицензия

MIT (или укажите свою).
