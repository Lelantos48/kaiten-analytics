# superset/superset_config.py
import os
from datetime import timedelta

# --- Безопасность ---
# SECRET_KEY подписывает cookie сессий. Он обязан быть:
#   * одинаковым у superset и superset-init,
#   * неизменным между перезапусками (иначе браузерные сессии сбрасываются),
#   * секретным: с публично известным ключом можно подделать сессию админа.
# Раньше здесь стояла заглушка 'your-secret-key-change-this', а в compose —
# 'your_secret_key_here'. Теперь ключ берётся из .env и обязателен.
SECRET_KEY = os.environ["SUPERSET_SECRET_KEY"]

# --- Подключение к базе данных метаданных Superset ---
# ВАЖНО: Superset должен жить в СВОЕЙ базе (superset_meta), а не в shared_meta,
# где лежат метаданные Airflow. У обеих систем одинаковые имена служебных таблиц
# (ab_user, ab_role, ab_permission, alembic_version), и в общей базе они
# затирают друг друга. Раньше superset-init указывал на shared_meta.
# Переменные читаются через .get() с умолчаниями: контейнер инициализации
# падал с KeyError: 'DATABASE_USER', потому что ему эти переменные не передавали.
SQLALCHEMY_DATABASE_URI = "postgresql://{user}:{password}@{host}:{port}/{db}".format(
    user=os.environ.get("DATABASE_USER", "admin"),
    password=os.environ.get("DATABASE_PASSWORD", "admin123"),
    host=os.environ.get("DATABASE_HOST", "postgres"),
    port=os.environ.get("DATABASE_PORT", "5432"),
    db=os.environ.get("DATABASE_DB", "superset_meta"),
)

# --- Настройки сессии ---
# Имя cookie задаётся ЯВНО и отличается от имени cookie Airflow.
# Airflow (localhost:8080) и Superset (localhost:8088) открываются на одном хосте,
# а cookie не разделяются по порту. При одинаковом имени "session" браузер хранит
# ОДНУ cookie на оба интерфейса, и вход в одну систему выбрасывает из другой
# (SECRET_KEY у систем разные, поэтому чужая cookie не читается).
# Парная настройка для Airflow — airflow/webserver_config.py.
SESSION_COOKIE_NAME = "superset_session"
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
# Интерфейс открыт по http://, поэтому Secure=True здесь нельзя: браузер просто
# не станет отправлять cookie и получится бесконечный редирект на /login.
SESSION_COOKIE_SECURE = False

# Срок жизни сессии. Флаг permanent выставляется ниже в FLASK_APP_MUTATOR,
# поэтому значение работает как скользящее окно: пока вы работаете в дашборде,
# сессия продлевается.
SESSION_LIFETIME_HOURS = int(os.environ.get("SUPERSET_SESSION_LIFETIME_HOURS", "24"))
PERMANENT_SESSION_LIFETIME = timedelta(hours=SESSION_LIFETIME_HOURS)


def FLASK_APP_MUTATOR(app):
    from flask import session

    @app.before_request
    def make_session_permanent():
        session.permanent = True


# --- Конфигурация кэша ---
# Используется SupersetMetastoreCache (хранение в таблице метаданных PostgreSQL, без дополнительных зависимостей)
# Внимание: CACHE_KEY_PREFIX для CACHE_CONFIG и DATA_CACHE_CONFIG должен совпадать,
# иначе API инвалидации не сможет удалить реальные записи кэша данных диаграмм (известная проблема Superset)
CACHE_CONFIG = {
    "CACHE_TYPE": "SupersetMetastoreCache",
    "CACHE_KEY_PREFIX": "superset_",          # Префикс кэша метаданных
    "CACHE_DEFAULT_TIMEOUT": 86400,            # 24 часа
}

DATA_CACHE_CONFIG = {
    "CACHE_TYPE": "SupersetMetastoreCache",
    "CACHE_KEY_PREFIX": "superset_",          # Должен совпадать с CACHE_CONFIG
    # Время кэширования данных диаграмм — 3 часа.
    # Основной сброс делает ETL после обновления витрины (invalidate_superset_cache),
    # а этот TTL — страховка: если прогон упадёт на последнем шаге, дэшборд
    # покажет данные не старше 3 часов, а не суток.
    "CACHE_DEFAULT_TIMEOUT": 10800,
}

# Кэш состояния фильтров (требуется Superset, используется кэш метаданных по умолчанию)
FILTER_STATE_CACHE_CONFIG = {
    "CACHE_TYPE": "SupersetMetastoreCache",
    "CACHE_KEY_PREFIX": "superset_filter_",
    "CACHE_DEFAULT_TIMEOUT": 86400,
    "REFRESH_TIMEOUT_ON_RETRIEVAL": True,
}

# Кэш данных форм Explore (требуется Superset)
EXPLORE_FORM_DATA_CACHE_CONFIG = {
    "CACHE_TYPE": "SupersetMetastoreCache",
    "CACHE_KEY_PREFIX": "superset_explore_",
    "CACHE_DEFAULT_TIMEOUT": 604800,           # 7 дней
    "REFRESH_TIMEOUT_ON_RETRIEVAL": True,
}
PUBLIC_ROUTES = [
    "/api/v1/security/csrf_token/",
    "/api/v1/security/login/",
]
WTF_CSRF_ENABLED = False
