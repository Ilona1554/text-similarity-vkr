# TextSim — сервис анализа схожести текстов

Веб-приложение для проверки текстовых документов на заимствования и смысловую близость.
Учебный проект: практическая реализация методов NLP и машинного обучения
для анализа схожести текстов.

## Карта репозитория

Что где лежит и что открыть преподавателю — `docs/КАРТА_РЕПОЗИТОРИЯ.md`.
Коротко: `main.py` — запуск, `config/` — настройки, приложения Django — в
`accounts/`, `core/`, `documents/`, `similarity/`, `ml/`, `reports/`;
`desktop/` — автономный `.exe`; `tests/` — тесты; `docs/` — документация,
макеты и скриншоты; `scripts/` — служебные скрипты.

## Возможности

- загрузка документов TXT / DOCX / PDF и извлечение текста;
- удаление документа с сохранением истории проверок (удаляет владелец или аналитик);
- автономный `.exe`-клиент модели на Tkinter для проверки пары текстов без интернета;
- попарное сравнение текстов: косинус TF-IDF, Jaccard и Dice по шинглам, вложенность,
  нормированное расстояние Левенштейна, SequenceMatcher;
- поиск похожих документов в корпусе (BM25 / косинусная близость);
- подсветка совпавших фрагментов с указанием позиций;
- ML-оценка близости: baseline на признаках и модель на эмбеддингах;
- загрузка наборов данных, обучение модели, сохранение и загрузка из файла, метрики качества;
- история проверок, личный кабинет, панель администратора, справка, обратная связь;
- экспорт результатов в DOCX и XLSX;
- три роли пользователей: пользователь, аналитик, администратор.

## Технологии

| Слой | Решение |
|---|---|
| Язык | Python 3.12 |
| Веб-фреймворк | Django 5.1 |
| БД | PostgreSQL (в разработке допускается SQLite) |
| ML | scikit-learn, pandas, numpy; эмбеддинги — sentence-transformers |
| Интерфейс | Django templates, Bootstrap 5 |
| Развёртывание | gunicorn, whitenoise, Render (free tier) |

## Быстрый старт

Нужно: **Python 3.12**. PostgreSQL необязателен: без DATABASE_URL проект работает на SQLite.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate

pip install -r requirements.txt        # полный набор (с PyTorch)
# или только базовое, без DL-модели:
# pip install -r requirements-prod.txt

copy .env.example .env      # Windows
# cp .env.example .env      # Linux/macOS

python main.py migrate
python main.py seed_roles        # три демо-пользователя
python main.py seed_datasets     # встроенные наборы данных для обучения
python main.py seed_models       # регистрация model*.pkl
python main.py seed_demo         # 26 документов, 12 проверок, 4 отчёта
python main.py runserver
```

Проверка: pytest — 184 теста.

Приложение: http://127.0.0.1:8000
Админка Django: http://127.0.0.1:8000/admin/

### PostgreSQL на этом компьютере

Скрипт сам находит `psql.exe`, создаёт роль `textsim` и базу `textsim`, прописывает
`DATABASE_URL` в `.env`, применяет миграции и создаёт демо-пользователей:

```powershell
.\scripts\setup_postgres.ps1
```

Скрипт запросит пароль суперпользователя `postgres`. Параметры подключения можно изменить:

```powershell
.\scripts\setup_postgres.ps1 -PgSuperUser postgres -Database textsim -DbUser textsim
```

Если `DATABASE_URL` не задан, приложение работает на SQLite — это удобно для тестов.

### Деплой на Render

В репозитории есть `render.yaml` (Blueprint) и `build.sh`. Порядок:

1. Запушить актуальный код в GitHub.
2. Render → **New** → **Blueprint** → выбрать репозиторий → **Apply**.
3. Render создаст web-сервис, PostgreSQL и применит переменные из `render.yaml`.

Стартовая команда сама выполняет миграции и наполняет демо-данными:

```
migrate → seed_roles → seed_datasets → seed_models → seed_demo → gunicorn
```

Демо-данные: 26 документов, 12 проверок с разными вердиктами, 4 отчёта.

Ограничения free-tier (важно для отчёта):

| Параметр | Значение |
|---|---|
| RAM | 512 МБ |
| Простой | засыпает через 15 минут, пробуждение ~1 минута |
| PostgreSQL | бесплатная БД живёт 30 дней (потом 14 дней на перенос) |
| Диск | временный: загруженные документы и отчёты теряются при перезапуске |
| DL-модель | не разворачивается (PyTorch не влезает); активна model1.pkl |

Сайт на free-tier засыпает через 15 минут; как это обойти — `docs/Поддержание_сайта_активным.md`.

Отчёты, созданные до перезапуска, собираются заново при скачивании: результат
проверки хранится в базе, файл восстанавливается из него.

Постоянная БД: вместо Render Postgres можно подключить Neon/Supabase — удалить блок
`databases` из `render.yaml` и задать `DATABASE_URL` в переменных сервиса.

### Демонстрационные учётные записи

| Логин | Роль | Пароль |
|---|---|---|
| `admin` | администратор | `Textsim2026!` (или `DEMO_PASSWORD` из `.env`) |
| `analyst` | аналитик | `Textsim2026!` |
| `user` | пользователь | `Textsim2026!` |

## Настольный клиент (.exe)

Для требования к исполняемому файлу собран автономный Tkinter-клиент модели:

```bash
python desktop/app.py                 # запуск из исходников
python desktop/app.py --selftest      # проверка без окна
powershell -File desktop/build_exe.ps1  # сборка TextSimModel.exe
```

Готовый файл: `..\dist\TextSimModel.exe`. Подробности — `desktop/README.md`.

## Структура проекта

```
config/            настройки, корневые маршруты, wsgi/asgi
core/              главная, справка, обратная связь, журнал, навигация
accounts/          пользователь с ролями, вход/выход, профиль
documents/         документы, фрагменты, извлечение текста
similarity/        метрики схожести, сравнение, поиск по корпусу
ml/                датасеты, модели, обучение, метрики
reports/           экспорт отчётов DOCX/XLSX
templates/         шаблоны (base, страницы разделов)
static/            css, изображения
tests/             pytest-тесты
notebooks/         исследовательские ноутбуки (EDA, обучение)
data/              датасеты
main.py            точка входа
```

## Машинное обучение

**Основной датасет — ParaPhraser (RU)**: русские новостные заголовки, 6 504 / 723 / 1 924 пар.
Бинарная разметка: 1 и 0 — «пересказ / близкий пересказ», −1 — «не пересказ».
**Дополнительно — MRPC (EN)** как кросс-языковая проверка. Данные и обученные модели
уже лежат в репозитории: команды ниже нужны только для переобучения.

```bash
python main.py prepare_data --dataset ru             # скачать и сохранить CSV
python main.py train_model                           # v1: model1.pkl + metrics.json
python main.py train_model --model-kind embeddings   # v2: model2.pkl + metrics_embeddings.json
python main.py train_model --dataset mrpc            # контроль на английском
python main.py model_report                          # сводная таблица версий
python -m ml.eda ru                                  # графики разведочного анализа
```

| Версия | Accuracy | F1 | ROC-AUC | CV |
|---|---|---|---|---|
| v1 — лексические признаки (RU) | 0,7089 | 0,7882 | 0,8084 | 0,7703 |
| v2 — + эмбеддинги `rubert-tiny2` (RU) | **0,7698** | 0,8224 | 0,8605 | 0,8204 |
| контроль — лексические (EN, MRPC) | 0,7571 | 0,8278 | 0,8121 | 0,7116 |

Артефакты: `model1.pkl`, `model2.pkl`, `metrics*.json`, `docs/model_comparison.json`,
`docs/figures/**`, `notebooks/01_eda.ipynb`, `notebooks/02_train.ipynb`.

## Интерфейс: прототипы и скриншоты

```bash
python scripts/make_wireframes.py     # 23 SVG-прототипа → docs/mockups/
python scripts/capture_screens.py     # 168 снимков → docs/screens/ (нужен запущенный сервер)
python scripts/make_audit_report.py   # отчёт → docs/interface_audit.md
```

Для скриншотов нужен Playwright: `pip install playwright` и `playwright install chromium firefox`.
Edge и Яндекс.Браузер берутся из системы (Playwright запускает их как Chromium).
Для DL-модели (эмбеддинги) нужен PyTorch: `pip install torch --index-url https://download.pytorch.org/whl/cpu`
и `pip install sentence-transformers`; без него работает лексическая `model1.pkl`.

Галереи: `docs/mockups/index.html`, `docs/screens/index.html`.

### Сборка отчёта

```bash
python scripts/make_report_diagrams.py   # схемы IDEF0, DFD, BPMN, ER, архитектура
python scripts/make_report_assets.py     # коллажи браузеров и макетов
python scripts/build_report.py           # DOCX рядом с папкой проекта
```

Подробности и проверки — `docs/report/README.md`. Обоснование веб-варианта —
`docs/Обоснование_веб-варианта.md`, сценарий скринкаста — `docs/Сценарий_скринкаста.md`.

## Полезные команды

```bash
python main.py check                  # проверка конфигурации
python main.py makemigrations         # миграции
python main.py migrate                # применить миграции
python main.py seed_roles             # создать 3 демо-пользователя
python main.py seed_datasets          # зарегистрировать встроенные наборы данных
python main.py seed_models            # зарегистрировать model*.pkl
python main.py seed_demo              # 26 документов, 12 проверок, 4 отчёта
python main.py collectstatic          # собрать статику (перед деплоем)
python main.py shell                  # интерактивная консоль
pytest                                # тесты
```

## Переменные окружения

| Переменная | Назначение |
|---|---|
| `SECRET_KEY` | секретный ключ Django |
| `DEBUG` | режим отладки (`True` / `False`) |
| `ALLOWED_HOSTS` | список хостов через запятую |
| `DATABASE_URL` | строка подключения к БД; если пусто — SQLite |
| `CSRF_TRUSTED_ORIGINS` | доверенные источники для HTTPS-деплоя |
| `DEMO_PASSWORD` | пароль демонстрационных пользователей |

## Статус разработки

| Этап | Содержание | Статус |
|---|---|---|
| 0 | Каркас проекта, настройки, роли, навигация | готово |
| 1 | Модель данных, миграции, админка | готово |
| 2 | Обработка текста: извлечение, нормализация, шинглы, загрузка документов | готово |
| 3 | Метрики схожести, подсветка фрагментов | готово |
| 4 | Данные, обучение модели, метрики качества | готово |
| 5 | Сценарии, API, экспорт отчётов | готово |
| 6 | Интерфейс: 23 страницы, адаптив, 4 браузера | готово |
| 7 | Тестирование: 4 метода, тест-план, баг-репорты | готово |
| 8 | Развёртывание, планы интеграции и поддержки | готово |

## Ссылки

- Репозиторий: https://github.com/Ilona1554/text-similarity-vkr
- Демонстрационная версия: https://textsim-i4qg.onrender.com
- Полное описание проекта: `docs/ПРОЕКТ_ОБЗОР.md`
- Журнал разработки: `docs/Журнал_разработки.md`
- Установка и развёртывание: `docs/Установка_и_развёртывание.md`
- План интеграции: `docs/План_интеграции.md`
- Обновления и поддержка: `docs/Обновления_и_поддержка.md`
- Тестирование: `docs/testing/README.md`
