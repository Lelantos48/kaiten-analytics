# Сервис аналитики Кайтен

Сбор данных из Кайтен по API, загрузка в PostgreSQL, регулярный ETL в Airflow
и дэшборд в Superset.

## Состав стека

| Контейнер | Адрес | Назначение |
|---|---|---|
| `postgres` | `localhost:5432` | база `shared_meta`; данные Кайтен — в схеме `kaiten` |
| `airflow_webserver` | http://localhost:8080 | веб-интерфейс Airflow |
| `airflow_scheduler` | — | планировщик, запускает DAG'и |
| `airflow_init` | — | одноразовый: миграции базы Airflow + пользователь admin |
| `superset` | http://localhost:8088 | дэшборд; метаданные Superset — в отдельной базе `superset_meta` |
| `superset_init` | — | одноразовый: миграции базы Superset + пользователь admin |

Логины по умолчанию: Airflow — `admin` / `admin`, Superset — `admin` / `admin`,
PostgreSQL — `admin` / `admin123`. Секретные ключи и токен Кайтен — в файле `.env`.

## Запуск и остановка

```bash
docker compose up -d          # поднять всё
docker compose ps             # состояние
docker compose down           # остановить (данные сохраняются)
docker compose down -v        # остановить и УДАЛИТЬ данные (тома)
docker compose logs -f superset
docker compose restart superset
```

Первый запуск на новой машине: `docker compose up -d --build`.
Флаг `--build` нужен, потому что образ Airflow собирается локально
(см. `airflow/Dockerfile`).

## Структура

```
airflow/Dockerfile            образ Airflow с установленными зависимостями
airflow/dags/                 DAG'и (kaiten_full_etl.py — основной)
airflow/webserver_config.py   настройки веб-сервера Airflow (имя cookie)
airflow/config/               настройки ETL
superset/superset_config.py   настройки Superset (сессии, кэш, база метаданных)
scripts/                      ETL-скрипты и утилиты
src/                          модели и коннекторы
init.sql/init.sql             схема и таблицы Кайтен в PostgreSQL
```

## Что было исправлено

### 1. Постоянный выход из Superset и Airflow (основная проблема)

Оба интерфейса открываются на одном хосте `localhost` в разных портах, а cookie
**не разделяются по порту**. Airflow и Superset по умолчанию называли свою cookie
одинаково — `session`, но с разными `SECRET_KEY`. Браузер держал одну cookie на оба
интерфейса, и вход в одну систему выбрасывал из другой.

Решение: у каждого приложения своё имя cookie —
`airflow_session` (`airflow/webserver_config.py`) и
`superset_session` (`superset/superset_config.py`).

### 2. `superset-init` никогда не отрабатывал

Контейнер падал с `KeyError: 'DATABASE_USER'` (не были переданы переменные `DATABASE_*`),
затем с `ModuleNotFoundError: psycopg2` (драйвер лежит в томе `superset_data`, а путь
не был указан в `PYTHONPATH`). При этом он завершался с кодом 0 из-за `|| true`,
поэтому ошибка была не видна, а база Superset оставалась неподготовленной.
Там же убран опасный `SUPERSET_SQLALCHEMY_DATABASE_URI`, указывавший на `shared_meta` —
базу метаданных Airflow (у обеих систем одинаковые таблицы `ab_user`, `alembic_version`).

### 3. Superset работал на отладочном сервере

`superset run` — это сервер Werkzeug для разработки, он не рассчитан на несколько
одновременных запросов (дэшборд грузит диаграммы параллельно). Заменён на `gunicorn`
с двумя воркерами. Образ Superset зафиксирован по digest вместо `:latest`, чтобы
`superset db upgrade` не утащил систему на мажорное обновление.

### 4. Зависимости ставились при каждом старте

Все три сервиса Airflow выполняли `pip install -r requirements.txt` в команде запуска:
старт занимал 1–2 минуты и зависел от доступности PyPI. Теперь зависимости ставятся
при сборке образа `airflow/Dockerfile`, а Airflow поднимается примерно за 12 секунд.

### 5. В БД не обновлялась колонка карточки

`insert_or_update_card` в `ON CONFLICT (card_id) DO UPDATE` обновлял только
`title`, `task_type`, `is_closed` и `updated_at`. Поля `column_id` там не было,
поэтому перемещение карточки в Кайтене никогда не доезжало до БД: карточка
оставалась в той колонке, в которой была загружена впервые. Витрина
`dashboard_data_mv` берёт колонку из `cards.column_id`, так что на дашборде
тоже был старый статус.

Теперь при конфликте обновляются все изменяемые поля: `column_id`, `board_id`,
`space_id`, `assignee_id`, `card_type_id`, `properties`, `raw_data`.
`created_at` не перезаписывается, а заполняется только если был пустым.

Заодно исправлено:
- даты писались как NULL — API отдаёт `created`/`updated`, а код читал
  `created_at`/`updated_at`. Теперь даты разбираются в UTC явно и не зависят
  от таймзоны сессии PostgreSQL;
- читалась только первая страница карточек (Кайтен отдаёт максимум 100 за
  запрос), поэтому карточки за её пределами не попадали в БД вообще.
  Добавлена пагинация — на доске 1768378 карточек стало 273 вместо 100;
- загружались только живые карточки (`condition=1`). Карточка, которую
  переместили в «Готово» и заархивировали, пропадала из выдачи, и её колонка
  в БД замирала навсегда. Теперь читаются оба состояния — `condition=1` и
  `condition=2` (архив). Пример: карточка 70919126 была в БД в «Очередь = A08»,
  хотя в Кайтене стоит в «Готово = F03».

Карточки, которые в Кайтене удалили, API больше не отдаёт (403). В БД они
остаются с последней известной колонкой. Признак таких записей — пустой
`updated_at` (он заполняется при каждой успешной синхронизации).

### 6. История перемещений писалась пустыми строками

API `GET /cards/{id}/location-history` отдаёт поля `column_id`, `changed`,
`author_id`. Код читал `to_column_id`, `moved_at`, `user_id` — таких полей в
ответе нет, поэтому в таблицу попадали строки из одних NULL. Так как `moved_at`
тоже был NULL, уникальный индекс `(card_id, moved_at)` не срабатывал
(NULL не равен NULL), и каждый запуск ETL добавлял новую порцию пустых строк —
накопилось 173 540 мусорных записей.

Теперь поля читаются правильно, `from_column_id` восстанавливается по
предыдущему событию (события сортируются по времени), а запись без времени
пропускается. Добавлена проверка внешних ключей: если событие ссылается на
удалённую колонку или неизвестного пользователя, пишется NULL и выводится
предупреждение, вместо падения всего ETL.

## Известные ограничения

- **Поле `cards.is_closed` всегда `false`.** API Кайтен не отдаёт `is_closed`
  (есть `condition`, `state`, `archived`, `completed_at`), а код читает именно
  `is_closed`. Поэтому фильтр «Закрыта» на дашборде не работает. Чтобы починить,
  нужно сначала договориться о правиле: закрыта = `condition != 1`,
  `completed_at IS NOT NULL` или `archived = true`.
- **Старые скрипты `scripts/kaiten_full_etl_v3.py`, `kaiten_full_etl_v4.py`,
  `scripts/etl_load_data.py` не запускать.** Они пишут в схему `"Kaiten"` с
  колонками `imported_at`, `lane_id`, `uid`, которых в текущей БД нет — это
  остатки прежней версии. Рабочий путь один: DAG `kaiten_full_etl` → `src/`.
- История перемещений ссылается только на колонки, которые есть в справочнике
  `kaiten.columns` (текущие колонки загруженных досок). Если событие ссылается
  на удалённую колонку, `to_column_id` записывается как NULL с предупреждением
  в лог.

## Важные предупреждения

- **`SUPERSET_SECRET_KEY` нельзя менять на ходу.** Этим ключом шифруются пароли
  источников данных в базе Superset. После смены дэшборд падает с
  `Invalid decryption key`. Правильная ротация: задать `PREVIOUS_SECRET_KEY` (старое
  значение) и новый `SECRET_KEY`, выполнить `superset re-encrypt-secrets`, затем убрать
  `PREVIOUS_SECRET_KEY`.
- **`AIRFLOW_SECRET_KEY` и `SUPERSET_SECRET_KEY` должны быть неизменными** между
  перезапусками, иначе все сессии сбрасываются.
- Смена имени cookie — разовое событие: после неё нужно один раз войти заново.
- Сессии живут 24 часа и продлеваются, пока вы работаете в интерфейсе.

## Диагностика

```bash
# есть ли ошибки
docker compose logs --tail 100 superset | grep -E ':ERROR:|Traceback'
docker compose logs --tail 100 airflow_webserver | grep -E ':ERROR:|Traceback'

# DAG'и и ошибки импорта
docker exec airflow_scheduler airflow dags list
docker exec airflow_scheduler airflow dags list-import-errors

# готовность сервисов
curl.exe http://localhost:8088/health
curl.exe http://localhost:8080/health
```
