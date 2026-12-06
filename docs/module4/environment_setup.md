# Среда разработки Finhance

Finhance использует Next.js и TypeScript на frontend, FastAPI и Python на backend. Для локальной работы выбраны VS Code, PowerShell, Node.js 24 и Python 3.12. Проверки кода можно запускать без PostgreSQL.

## Настройка VS Code

Откройте в VS Code папку с `package.json`. Список рекомендуемых расширений находится в `.vscode/extensions.json`. Python обеспечивает поддержку Python, ESLint показывает замечания JavaScript и TypeScript, Prettier форматирует frontend, Ruff форматирует Python и показывает замечания линтера.

В `.vscode/settings.json` для этой рабочей папки включены тема Dark Modern и форматирование при сохранении. Для ручного форматирования в Windows используйте `Shift+Alt+F`, для списка проблем — `Ctrl+Shift+M`. В расширении Python выберите интерпретатор `finhance-backend/.venv/Scripts/python.exe` командой **Python Select Interpreter** из палитры команд.

## Команды контроля качества

Установка и включение локального хука описаны в [README](../../README.md#проверки-кода). `npm.cmd run format` применяет Prettier к исходникам и конфигурации frontend и Ruff к Python. `npm.cmd run lint` запускает ESLint и Ruff. `npm.cmd run typecheck` проверяет TypeScript в строгом режиме.

Хук `.githooks/pre-commit` включается для каждого клона отдельно. Он проверяет формат и линтинг, возвращая ненулевой код при ошибке. Перед коммитом устраните расхождения между подготовленной и рабочей версией одного файла, поскольку линтеры читают рабочие файлы.
