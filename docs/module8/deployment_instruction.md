# Практическая работа № 8

## Запуск в Docker

Из корня проекта в PowerShell с Python 3 и Docker Compose v2 выполните команды ниже. При первом запуске создайте отдельный .env. Если он уже есть, сохраните его. Параметры роли и пароля при инициализации PostgreSQL применяются только к пустому тому.

```powershell
python -c "from pathlib import Path; import secrets; Path('.env').open('x').write(Path('.env.example').read_text().replace('PASSWORD=', 'PASSWORD='+secrets.token_hex(32)).replace('KEY=', 'KEY='+secrets.token_hex(32)))"
git check-ignore .env
git diff --cached --name-only
git log --all --oneline -- .env finhance-backend/.env
docker compose config --quiet
docker compose up -d --build --wait
docker compose ps
docker compose exec api alembic current
```

Освободите 3000 и 8000 до запуска или измените WEB_PORT и BACKEND_PORT в .env и пересоберите web. Для отдельной установки на D сначала остановите локальные процессы. У контейнеров своя база в томе pgdata. Для хранения тома на D расположение данных Docker Engine также должно быть на D.

Сервисы запускаются по порядку. PostgreSQL 18.1 принимает подключения внутри сети на db:5432. FastAPI на Python 3.12.10 применяет миграции Alembic до 005_expense_requests, затем отвечает на /docs. Next.js на Node 24.11.1 получает адрес API при сборке. ci-db.yml публикует порт базы только для CI на 127.0.0.1.

## Проверка тома

1. Откройте http://127.0.0.1:8000/docs и http://localhost:3000/account. Зарегистрируйтесь и войдите. Главная страница использует localStorage.
2. Создайте один расход 125 ₽ в категории «Еда». Зафиксируйте дату и сделайте снимок.
3. Выполните `docker compose down`, затем `docker compose up -d --wait` и `docker compose ps`. Не добавляйте -v, иначе Docker удалит том.
4. В приватном окне войдите заново. Сверьте количество, дату, категорию и сумму, сохраните снимок. Токен действует в памяти страницы.
5. Второй участник повторяет проверку с тем же SHA, новым .env и пустым томом. Запишите версию Docker, SHA, результаты и дополнительные шаги.

## Проверки и публикация

Локальный опыт с фиксированными ответами требует Python и PyYAML. Выполните `python -m pip install PyYAML`, затем `python docs/module8/check_local.py`. Ожидаемые коды для 125, 126 и 125 равны 0, 1 и 0. Для проверки работающего API выполните `python ci_check.py`. Каждый запуск создаёт новую учебную запись и один расход.

В GitHub Actions добавьте в Secrets репозитория TEST_DB_PASSWORD и TEST_SECRET_KEY. Для каждого отдельно выполните `python -c "import secrets; print(secrets.token_hex(32))"`. Не используйте локальные секреты. Для GHCR применяется GITHUB_TOKEN.

На ubuntu-24.04 задание verify собирает проект, проверяет форматирование, код, типы и тесты с PostgreSQL. После verify задание images собирает оба образа. Публикация в GHCR выполняется только при push в main.

После первого запуска включите для main правило с обязательным pull request и проверками verify и images без обхода. Для эксперимента в PR module8 измените только EXPECTED в ci_check.py на 126. Зафиксируйте ошибку Tests, пропуск images и блокировку слияния. Верните 125 в том же PR. Сохраните оба результата и журнал сборки. После слияния сверьте теги ghcr.io/doommixxx/finhance-api и ghcr.io/doommixxx/finhance-web с SHA запуска.
