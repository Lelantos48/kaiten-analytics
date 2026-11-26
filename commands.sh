docker-compose run airflow-webserver airflow db init
docker-compose up -d
docker-compose ps
docker-compose ps

# Остановка всех сервисов
docker-compose down

# Остановка с удалением томов (очистка данных)
docker-compose down -v

# Перезапуск конкретного сервиса
docker-compose restart superset

# Просмотр логов конкретного сервиса
docker-compose logs -f airflow-webserver