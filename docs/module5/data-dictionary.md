# Словарь данных Finhance

Схема PostgreSQL после [ревизии 003_seed_data](../../migrations/versions/). Таблица transactions хранит доходы и расходы. Таблицу alembic_version ведёт Alembic.

| Таблица | Столбец | Тип | Описание | Ограничения и значения по умолчанию |
| --- | --- | --- | --- | --- |
| users | id | integer | Идентификатор записи | PRIMARY KEY, последовательность |
| users | email | varchar | Почта для входа | NOT NULL, UNIQUE, CHECK текста |
| users | username | varchar | Имя пользователя | NOT NULL, UNIQUE, CHECK текста |
| users | hashed_password | varchar | Хеш пароля | NOT NULL, CHECK текста |
| users | is_active | boolean | Доступ к учётной записи разрешён | NOT NULL DEFAULT true |
| users | created_at | timestamptz | Время создания | NOT NULL DEFAULT now() |
| users | updated_at | timestamptz | Время последнего изменения | NULL |
| transactions | id | integer | Идентификатор записи | PRIMARY KEY, последовательность |
| transactions | user_id | integer | Владелец записи | NOT NULL, FK → users.id ON DELETE RESTRICT |
| transactions | amount | numeric(14,2) | Сумма операции | NOT NULL, CHECK > 0, исключён NaN |
| transactions | type | transactiontype | Направление операции | NOT NULL |
| transactions | category | transactioncategory | Категория операции | NOT NULL |
| transactions | description | varchar | Описание | NULL |
| transactions | date | timestamptz | Время проведения операции | NOT NULL DEFAULT now() |
| transactions | created_at | timestamptz | Время создания | NOT NULL DEFAULT now() |
| transactions | updated_at | timestamptz | Время последнего изменения | NULL |
| goals | id | integer | Идентификатор записи | PRIMARY KEY, последовательность |
| goals | user_id | integer | Владелец записи | NOT NULL, FK → users.id ON DELETE RESTRICT |
| goals | title | varchar | Название цели | NOT NULL, CHECK текста |
| goals | description | varchar | Описание | NULL |
| goals | target_amount | numeric(14,2) | Плановая сумма | NOT NULL, CHECK > 0, исключён NaN |
| goals | current_amount | numeric(14,2) | Накопленная сумма | NOT NULL DEFAULT 0, CHECK ≥ 0, исключён NaN |
| goals | status | goalstatus | Состояние цели | NOT NULL DEFAULT 'ACTIVE' |
| goals | target_date | timestamptz | Плановая дата достижения | NULL |
| goals | is_achieved | boolean | Признак достижения цели | NOT NULL DEFAULT false |
| goals | created_at | timestamptz | Время создания | NOT NULL DEFAULT now() |
| goals | updated_at | timestamptz | Время последнего изменения | NULL |
| alembic_version | version_num | varchar(32) | Текущая ревизия Alembic | PRIMARY KEY |

PRIMARY KEY требует уникального значения и запрещает NULL. Пометка NULL означает, что значение можно пропустить. CHECK текста требует хотя бы один непробельный символ. RESTRICT запрещает удалять пользователя, пока у него есть операции или цели. Тип timestamptz хранит момент времени и учитывает часовой пояс при выводе.

## Значения перечислений

| Тип | Значения в PostgreSQL и их смысл |
| --- | --- |
| transactiontype | INCOME — доход, EXPENSE — расход |
| transactioncategory | FOOD — питание, TRANSPORT — транспорт, ENTERTAINMENT — развлечения, HEALTH — здоровье, EDUCATION — образование, SHOPPING — покупки, BILLS — оплата счетов, SALARY — зарплата, FREELANCE — фриланс, INVESTMENT — инвестиции, OTHER — прочее |
| goalstatus | ACTIVE — активна, COMPLETED — выполнена, PAUSED — приостановлена, CANCELLED — отменена |
