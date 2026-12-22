# Finhance - Personal Finance Management App

Полнофункциональное приложение для управления личными финансами с современным frontend на Next.js и мощным backend на FastAPI.

**Версия:** [0.1.0](https://github.com/doommixxx/finhance/releases/tag/v0.1.0) · [Журнал изменений](CHANGELOG.md)

**Разработчик:** MeowTeam  
**Лицензия:** MeowTeam

## 🚀 Быстрый старт

Откройте корень репозитория `finhance`, где находится `package.json`.

### Только интерфейс на Windows

Понадобится Node.js. В PowerShell выполните:

```powershell
npm.cmd ci
npm.cmd run dev:frontend
```

Откройте адрес из строки `Local` в терминале, обычно http://localhost:3000.

### Интерфейс и API на Windows

Для совместного запуска понадобятся Node.js, Python 3.12 и доступный PostgreSQL.

```powershell
npm.cmd ci
py -3.12 -m venv finhance-backend/.venv
.\finhance-backend\.venv\Scripts\python.exe -m pip install -r finhance-backend/requirements.txt
if (-not (Test-Path finhance-backend/.env)) {
    Copy-Item finhance-backend/.env.example finhance-backend/.env
}
```

Если команда `py` недоступна, вызовите установленный Python 3.12 по полному пути с теми же аргументами `-m venv finhance-backend/.venv`. Сохраните существующий `.env`, если база уже настроена. Для новой установки создайте базу в PostgreSQL и укажите в `finhance-backend/.env` свои `DATABASE_URL` и `SECRET_KEY`.

Перед первым запуском API с пустой базой примените миграции из корня репозитория.

```powershell
.\finhance-backend\.venv\Scripts\python.exe -m alembic upgrade head
```

Для старой базы без истории Alembic сначала изучите [порядок перехода и проверку миграций](docs/module5/migrations.md). Выбор инструмента описан в [ADR-002](docs/adr/002_migration_tool.md).

### Документация PostgreSQL

- [ER-диаграмма](docs/data/er_diagram.puml), [ограничения целостности](docs/module5/integrity_constraints.md) и [словарь данных](docs/module5/data-dictionary.md).
- [Настройка резервного копирования и восстановление](docs/module5/backup_instructions.md).
- [Результаты проверки восстановления](docs/module5/backup_check.md).

Для совместного запуска выполните команду ниже. Скрипт сам выбирает Python из `finhance-backend/.venv`, если эта среда существует.

```powershell
npm.cmd run dev
```

Если порт 8000 занят, перед запуском задайте `$env:BACKEND_PORT = "8001"`. В этом случае Swagger доступен по адресу http://127.0.0.1:8001/docs.

Для раздельного запуска откройте два терминала в корне репозитория. В первом выполните `npm.cmd run dev:frontend`, во втором — `npm.cmd run dev:backend`.

Если стандартные порты заняты, остановите прежние экземпляры через их терминалы или выберите свободные порты. При совместном запуске Next.js выводит фактический адрес frontend в строке `Local`. Для раздельного запуска на других портах используйте:

```powershell
# Терминал frontend
npm.cmd run dev:frontend -- --port 3002

# Терминал backend
$env:BACKEND_PORT = '8017'
npm.cmd run dev:backend
```

## Интерфейс

Клиент реализован на Next.js и TypeScript. [ADR 004](docs/module7/adr/004_interface_approach.md) сравнивает три подхода. См. также [экраны и операции API](docs/module7/ui_spec.md), [прототип](docs/module7/prototype/README.md) и [результаты проверки кабинета](docs/module7/implementation/README.md).

**Локальный режим** на http://localhost:3000 хранит операции, цели, месячные лимиты, достижения и настройки в `localStorage` текущего браузера.
Данные браузера привязаны к адресу и порту. Открывайте привычный адрес, чтобы продолжить работу с ранее сохранёнными данными.

**Кабинет** на http://localhost:3000/account использует FastAPI и PostgreSQL. Нажмите «Кабинет», создайте учётную запись и войдите по почте и паролю. Доступны обзор, добавление и фильтрация операций, создание и пополнение целей, профиль. JWT живёт в памяти страницы. После перезагрузки войдите заново. Данные двух режимов автоматически не переносятся.

Для постоянного хранения нужна схема с ревизией `005_expense_requests`. По умолчанию кабинет обращается к http://127.0.0.1:8000/api/v1. При раздельном запуске на портах из примера выше перед стартом frontend задайте `$env:FINHANCE_API_URL = 'http://127.0.0.1:8017/api/v1'`, а в ALLOWED_ORIGINS сервера разрешите http://localhost:3002.

**Заявки** позволяют согласовать планируемый расход с другим пользователем. Укажите его имя из профиля. Решение принимает назначенный согласующий. Уведомления и отчёт за период находятся на той же вкладке. Подробности и снимки экрана — в [сценарии согласования](docs/module7/automation/README.md). Для доставки webhook переменная BACKEND_PORT должна совпадать с портом FastAPI на 127.0.0.1.

**Демонстрация на пустой базе** подходит для проверки без изменения старой базы. Установите зависимости интерфейса и сервера, PostgreSQL 18 с утилитами initdb, pg_ctl, createdb. Из корня проекта запустите `npm.cmd run demo:account`. После сборки откройте http://127.0.0.1:3107/account и зарегистрируйтесь с учебными данными. API работает на http://127.0.0.1:8107/api/v1. Порты 3107 и 8107 должны быть свободны. После остановки через Ctrl+C временная база удаляется.

## 📁 Структура проекта

```
finhance/
├── app/                    # Next.js приложение
│   ├── components/         # React компоненты
│   ├── hooks/             # Custom hooks
│   ├── types/             # TypeScript типы
│   └── page.tsx           # Главная страница
├── finhance-backend/       # FastAPI backend
│   ├── app/               # Backend приложение
│   │   ├── api/v1/        # API маршруты
│   │   ├── core/          # Основные настройки
│   │   ├── models/        # SQLAlchemy модели
│   │   ├── schemas/       # Pydantic схемы
│   │   └── services/      # Бизнес-логика
│   ├── main.py            # Точка входа FastAPI
│   ├── start.py           # Скрипт запуска
│   └── requirements.txt   # Python зависимости
├── scripts/               # Утилиты запуска
│   ├── backend-python.js # Запуск Python из виртуальной среды backend
│   └── install-backend.js # Установка backend зависимостей
├── docs/branching.md      # Правила работы с ветками и PR
├── CHANGELOG.md           # Журнал изменений по релизам
└── package.json          # Node.js зависимости
```

## 🛠 Доступные команды

### Основные команды
- `npm run dev` - Запуск полного приложения (frontend + backend)
- `npm run dev:setup` - Настройка backend зависимостей
- `npm run build` - Сборка production версии
- `npm run start` - Запуск production версии

### Отдельные сервисы
- `npm run dev:frontend` - Только frontend
- `npm run dev:backend` - Только backend
- `npm run dev:backend:install` - Установка backend зависимостей

## Проверки кода

Для проверок установите зависимости в корне проекта. Команды ниже рассчитаны на Node.js 24 и Python 3.12.

```powershell
npm.cmd ci
py -3.12 -m venv finhance-backend/.venv
.\finhance-backend\.venv\Scripts\python.exe -m pip install -r requirements-quality.txt
npm.cmd run hooks:install
```

Если виртуальная среда backend уже создана, используйте её. После установки запустите:

```powershell
npm.cmd run format:check
npm.cmd run lint
npm.cmd run typecheck
npm.cmd test
npm.cmd run test:coverage
```

Команда `npm.cmd run format` применяет форматирование. Хук pre-commit запускает проверку формата и линтер. Перед коммитом добавьте в индекс проверенную версию файлов.

Настройка VS Code и результаты анализа описаны в [docs/module4](docs/module4/).

## 🌐 Доступные URL

После запуска `npm run dev`:

- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## 🔧 Настройка

### 1. База данных
Создайте PostgreSQL базу данных и обновите `DATABASE_URL` в файле `finhance-backend/.env`:

```env
DATABASE_URL=postgresql+asyncpg://username:password@localhost:5432/finhance_db
```

### 2. Переменные окружения

Создайте случайный ключ командой `python -c "import secrets; print(secrets.token_hex(32))"`
и запишите результат в SECRET_KEY только в локальном файле .env.

Скопируйте `finhance-backend/.env.example` в `finhance-backend/.env` и настройте:

```env
# Database
DATABASE_URL=postgresql+asyncpg://username:password@localhost:5432/finhance_db

# Security
SECRET_KEY=
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# CORS
ALLOWED_ORIGINS=["http://localhost:3000","http://127.0.0.1:3000"]

# Environment
ENVIRONMENT=development
```

## 🎯 Функциональность

### Frontend (Next.js + React)
- 📊 **Dashboard** - Обзор финансов
- 💰 **Транзакции** - Управление доходами и расходами
- 📅 **Месячные лимиты** — создание, изменение и удаление лимитов по категории, месяцу и году в «Обзоре»
- 🎯 **Цели** - Финансовые цели и их отслеживание
- 🏆 **Достижения** - Система достижений
- 📱 **Responsive Design** - Адаптивный дизайн

В «Настройках» можно экспортировать и импортировать резервную копию JSON с операциями, целями и лимитами.

### Backend (FastAPI)
- 🔐 **Аутентификация** - JWT токены
- 👤 **Пользователи** - Управление профилем
- 💳 **Транзакции** - CRUD операции
- 🎯 **Цели** - Финансовые цели
- 📊 **Аналитика** - Сводки и отчеты

## 🚀 Развертывание

### Production сборка
```bash
# Сборка frontend
npm run build

# Запуск production
npm run start
```

### Docker (опционально)
```bash
# Создание Dockerfile для backend
# Настройка docker-compose.yml
# Запуск через Docker
```

## 📚 API Документация

После запуска backend, документация доступна по адресам:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## 🐛 Устранение неполадок

### Backend не запускается
1. Проверьте установку Python 3.12 и путь к виртуальной среде
2. Установите зависимости: `npm run dev:setup`
3. Настройте .env файл
4. Проверьте подключение к базе данных

### Frontend не запускается
1. Установите зависимости командой `npm.cmd ci`
2. Проверьте версию Node.js (18+)
3. Проверьте сборку командой `npm.cmd run build`

### Проблемы с базой данных
1. Убедитесь, что PostgreSQL запущен
2. Проверьте правильность DATABASE_URL
3. Создайте базу данных вручную

## 🤝 Вклад в проект

Порядок работы с задачами, ветками и Pull Request описан в [модели ветвления Finhance](docs/branching.md).

## API

[Ресурсы и операции](docs/api/resources.md) · [OpenAPI 3.0.3](docs/api/openapi.yaml) · [ADR 005](docs/adr/005_api_style.md)

Из корня проекта выполните `npm ci` и `npm run api:validate`.
В двух отдельных терминалах запустите следующие команды.

| Команда | Адрес | Назначение |
| --- | --- | --- |
| `npm run api:docs` | http://127.0.0.1:8080/ | Swagger UI по файлу контракта |
| `npm run api:mock` | http://127.0.0.1:4010 | Prism без базы данных |

В Swagger UI выберите Prism, нажмите **Authorize**, введите `mock-token`
и выполните GET /goals/{goal_id} с ID 1. В PowerShell можно проверить так.

```powershell
curl.exe -i -H "Authorization: Bearer mock-token" http://127.0.0.1:4010/goals/1
```

Для проверки всех операций запустите `npm run api:check-mock` при работающем Prism.
Скрипт берёт примеры из OpenAPI, отправляет запросы только на 127.0.0.1:4010
и проверяет успешные коды, обязательные поля ответов и отсутствие тела при 204.
Ожидаемый итог для версии 1.0.0 — `22 Prism operations checked`.
После правок спецификации перезапустите Prism и обновите страницу Swagger UI.

Prism возвращает статические примеры без префикса /api/v1. Изменения не сохраняются.
### Локальный FastAPI

[Журнал изменений](docs/api/changelog.md) · [Результаты](docs/api/results.md) · [Коллекция Bruno](tests/api)

В .env укажите отдельную пустую базу PostgreSQL или базу под управлением Alembic из работы №5.
Если таблицы уже существуют без истории миграций, используйте новую базу.
Для PowerShell из корня проекта с установленными зависимостями выполните

```powershell
finhance-backend/.venv/Scripts/python.exe -m alembic upgrade head
npm run dev:backend
```

Базовый URL — http://127.0.0.1:8000/api/v1. Страница http://127.0.0.1:8000/docs
отражает маршруты сервера. Полные примеры и коды ошибок доступны на порту 8080.
Для проверки реального сервиса в Swagger UI выберите FastAPI.

### Регистрация, вход и операции

Команды для PowerShell 7 создают отдельную учётную запись. При входе поле username
содержит email. JWT действует по умолчанию 30 минут. Передавайте его в заголовке
Authorization. В Swagger UI вставляйте только значение токена.

```powershell
$api = 'http://127.0.0.1:8000/api/v1'
$name = 'demo' + [guid]::NewGuid().ToString('N')
$email = "$name@example.org"
$password = [guid]::NewGuid().ToString()
$body = @{email=$email; username=$name; password=$password} | ConvertTo-Json -Compress
curl.exe -sS "$api/auth/register" --json $body
$login = curl.exe -sS "$api/auth/login" --data-urlencode "username=$email" --data-urlencode "password=$password" | ConvertFrom-Json
$auth = "Authorization: Bearer $($login.access_token)"
$key = [guid]::NewGuid()
$tx = curl.exe -sS "$api/transactions/" -H $auth -H "Idempotency-Key: $key" --json '{"amount":125,"type":"expense","category":"food"}' | ConvertFrom-Json
curl.exe -sS "$api/transactions/?category_filter=food&limit=10" -H $auth
curl.exe -sS "$api/transactions/$($tx.id)" -X PATCH -H $auth --json '{"amount":150}'
curl.exe -i "$api/transactions/$($tx.id)" -X DELETE -H $auth
```

При повторе одного POST сохраните ключ. Для новой операции создайте другой.
Таблица api_requests хранит ответы до удаления аккаунта. Для промышленной
эксплуатации потребуется определить срок хранения записей.

### Запуск коллекции

Запускайте целиком по порядку на тестовой базе. Переменная baseUrl задана в
tests/api/environments/local.bru. Токены двух пользователей получаются при входе
и хранятся в памяти запуска. В конце коллекция удаляет созданные записи и аккаунты.

```powershell
Set-Location tests/api
npx.cmd --yes @usebruno/cli@3.5.3 run --env local --sandbox=safe
```

Для другого порта добавьте `--env-var baseUrl=http://127.0.0.1:8016/api/v1`.

## Практическая работа № 8

[Docker Compose и GitHub Actions](docs/module8/deployment_instruction.md) · [Результаты локальной проверки](docs/module8/local_results.md)
