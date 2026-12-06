# Передача репозитория

Инструкция для того, кто получил архив и будет публиковать код в своём GitHub.

## 1. Что это

TextSim — веб-сервис проверки текстов на заимствования и смысловую близость
(Django + PostgreSQL + scikit-learn). Проект преддипломной практики и основа ВКР
по направлению 09.03.03 «Прикладная информатика».

## 2. Требования

- Python 3.12;
- PostgreSQL 16 (необязательно: без `DATABASE_URL` проект работает на SQLite);
- свободное место: ~300 МБ без DL-модели.

## 3. Быстрый старт

### Windows

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

Copy-Item .env.example .env
# при желании создайте свой SECRET_KEY и укажите DATABASE_URL

python main.py migrate
python main.py seed_roles
python main.py seed_datasets
python main.py runserver
```

### Linux / macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
python main.py migrate
python main.py seed_roles
python main.py seed_datasets
python main.py runserver
```

Приложение: http://127.0.0.1:8000

## 4. Учётные записи

| Логин | Роль | Пароль |
|---|---|---|
| `admin` | администратор | `Textsim2026!` |
| `analyst` | аналитик | `Textsim2026!` |
| `user` | пользователь | `Textsim2026!` |

Пароль задаётся переменной `DEMO_PASSWORD` в `.env`.

## 5. Что уже лежит в репозитории

- исходный код приложения (`config/`, `accounts/`, `core/`, `documents/`,
  `similarity/`, `ml/`, `reports/`);
- 177 автотестов (`pytest`);
- датасеты `data/ru_paraphraser/` и `data/mrpc/` (требование программы);
- обученные модели: `model1.pkl` (лексическая), `model2.pkl` (эмбеддинги),
  `model1_mrpc.pkl` (контроль);
- метрики `metrics*.json`, графики `docs/figures/`, ноутбуки `notebooks/`;
- документация: журнал разработки, тестирование, прототипы, скриншоты.

## 6. DL-модель и ограничение

`model2.pkl` использует эмбеддинги `rubert-tiny2` через `sentence-transformers`.
Для её работы нужен PyTorch (~300–400 МБ):

```bash
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install sentence-transformers
```

Без этого система работает полностью, но активна только лексическая модель
`model1.pkl`. При первом запуске обучения эмбеддинги скачиваются автоматически.

## 7. Публикация в своём GitHub

```bash
git remote add origin https://github.com/<ваш-логин>/<имя-репозитория>.git
git branch -M main
git push -u origin main
```

Репозиторий уже инициализирован, история коммитов сохранена.

## 8. Что не нужно коммитить

Уже исключено через `.gitignore`:

- `.env` (секреты);
- `.venv/`;
- `media/` (загруженные документы и отчёты);
- `staticfiles/` (сборка статики);
- `db.sqlite3`;
- `data/embeddings/` (кэш эмбеддингов);
- `__pycache__/`, `.pytest_cache/`.

## 9. Проверка

```bash
pytest -v
```

Ожидаемый результат: **177 passed**.

## 10. Если репозиторий должен быть в чужом аккаунте

Два рабочих способа.

### Способ A — добавить вас соавтором (рекомендуется)

Владелец аккаунта:

1. создаёт **пустой** репозиторий (без README и .gitignore);
2. Settings → Collaborators → Add people → ваш GitHub-логин → роль **Write**.

Вы со своего ПК:

```bash
git remote add origin https://github.com/<владелец>/<репозиторий>.git
git branch -M main
git push -u origin main
```

Плюсы: не нужно передавать пароль или токен, история и авторство коммитов сохраняются,
доступ можно отозвать в любой момент.

### Способ B — personal access token владельца

1. Владелец создаёт fine-grained token: Settings → Developer settings →
   Personal access tokens → Fine-grained tokens.
2. Доступ: только к нужному репозиторию, права **Contents: Read and write**.
3. Вы пушите, используя токен вместо пароля:

```bash
git remote add origin https://github.com/<владелец>/<репозиторий>.git
git push -u origin main
# логин: <владелец>, пароль: <токен>
```

Не сохраняйте токен в URL (`https://token@github.com/...`) — он останется в `.git/config`.
Лучше вводить его при запросе или использовать менеджер учётных данных.

### Частые ошибки

- репозиторий создан с README → push отклонён: сделайте
  `git pull --rebase origin main`, затем push;
- включена 2FA → обычный пароль не подойдёт, нужен токен или SSH-ключ;
- забыли сделать репозиторий публичным → Render не увидит его без доступа;
- в архив попал `.env` → секреты утекли, удалите файл и смените ключи.

### Про авторство

Коммиты сохраняют автора, указанного в `git config` (в этом проекте — студент).
Это важно: программа требует не менее 50 коммитов **от имени студента**.
Если репозиторий размещается в аккаунте другого человека, лучше указать это
в отчёте и оставить авторство коммитов за студентом.

## 11. Скриншоты и прототипы


- прототипы: `docs/mockups/index.html`;
- скриншоты: `docs/screens/index.html`;
- пересоздать скриншоты (нужен Playwright и запущенный сервер):

```bash
pip install playwright
playwright install chromium firefox
python scripts/capture_screens.py
python scripts/make_audit_report.py
```
