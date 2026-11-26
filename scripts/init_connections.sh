#!/bin/bash

# Ожидание запуска Airflow
echo "Waiting for Airflow to be ready..."
sleep 10

# Установка переменных в Airflow
docker exec airflow_webserver airflow variables set KAITEN_API_TOKEN "your_kaiten_api_token_here"
docker exec airflow_webserver airflow variables set DB_HOST "postgres"
docker exec airflow_webserver airflow variables set DB_PORT "5432"
docker exec airflow_webserver airflow variables set DB_NAME "shared_meta"
docker exec airflow_webserver airflow variables set DB_USER "admin"
docker exec airflow_webserver airflow variables set DB_PASSWORD "admin123"

# Установка подключения к PostgreSQL
docker exec airflow_webserver airflow connections add 'postgres_default' \
    --conn-type 'postgres' \
    --conn-host 'postgres' \
    --conn-login 'admin' \
    --conn-password 'admin123' \
    --conn-schema 'shared_meta' \
    --conn-port '5432'

# Установка подключения к Kaiten API
docker exec airflow_webserver airflow connections add 'kaiten_api' \
    --conn-type 'http' \
    --conn-host 'https://dlex.kaiten.ru' \
    --conn-password 'your_kaiten_api_token_here'

echo "Airflow connections and variables initialized"