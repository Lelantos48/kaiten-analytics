# airflow/webserver_config.py
# Монтируется в контейнеры Airflow как /opt/airflow/webserver_config.py
# и подхватывается Airflow по пути из [webserver] config_file.
#
# ЗАЧЕМ ЭТОТ ФАЙЛ:
# Airflow (localhost:8080) и Superset (localhost:8088) открываются на ОДНОМ хосте
# в разных портах. Браузер хранит cookie по имени хоста и НЕ учитывает порт.
# По умолчанию и Airflow, и Superset называют свою cookie одинаково — "session",
# а SECRET_KEY у них разные. В результате браузер держит ровно одну cookie
# "session" на оба интерфейса: вход в Superset перезаписывает сессию Airflow
# (и наоборот), вторая система не может расшифровать чужую cookie и выкидывает
# на страницу /login. Отсюда и «постоянно выбивает».
#
# Здесь Airflow получает собственное имя cookie, Superset — своё
# (см. superset/superset_config.py). Конфликт исчезает.
SESSION_COOKIE_NAME = "airflow_session"

# Остальные настройки не задаются намеренно: пока файла не было, Airflow
# использовал значения по умолчанию (авторизация через БД, AUTH_DB), и они
# сохраняются — меняется только имя cookie.
