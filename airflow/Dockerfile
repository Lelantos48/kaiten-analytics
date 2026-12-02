# airflow/Dockerfile
# Отдельный образ Airflow с заранее установленными зависимостями ETL.
#
# ЗАЧЕМ:
# Раньше каждый сервис — airflow-init, airflow-webserver и airflow-scheduler —
# в своей команде запуска выполнял
#     pip install --no-cache-dir -r /opt/airflow/requirements.txt
# Из-за этого:
#   * старт каждого контейнера занимал 1–2 минуты;
#   * старт зависел от доступности PyPI: при сетевом сбое Airflow не поднимался;
#   * одна и та же установка выполнялась трижды.
# Теперь зависимости ставятся ОДИН РАЗ при сборке образа, а контейнеры
# стартуют за секунды. Команды запуска в docker-compose.yml начинаются сразу
# с `airflow webserver` / `airflow scheduler` / `airflow db upgrade`.
FROM apache/airflow:2.8.1

# В базовом образе по умолчанию работает непривилегированный пользователь
# airflow (uid 50000), поэтому pip ставит пакеты в /home/airflow/.local —
# ровно туда же, куда их ставил pip при старте контейнера. Права менять не нужно.
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt
