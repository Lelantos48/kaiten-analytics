"""
DAG для запуска ETL пайплайна Kaiten
Вся логика вынесена в Python модули src/pipelines/
"""
from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.dummy import DummyOperator
from airflow.utils.dates import days_ago
import logging
import sys
import os
import requests
import psycopg2

# Добавляем путь для импортов из src
sys.path.insert(0, '/opt/airflow')

# Импортируем только пайплайн (вся логика внутри)
from src.pipelines import KaitenPipeline

logger = logging.getLogger(__name__)

default_args = {
    'owner': 'airflow',
    'depends_on_past': False,
    'start_date': days_ago(1),
    'retries': 2,
    'retry_delay': timedelta(minutes=5),
    'email_on_failure': False,
    'email_on_retry': False,
}


def run_full_etl():
    """
    Запуск полного ETL.
    Вся логика загрузки данных находится в KaitenPipeline.run_all()
    """
    logger.info("🚀 Запуск полного ETL пайплайна")
    try:
        pipeline = KaitenPipeline()
        results = pipeline.run_all()
        logger.info(f"✅ Результаты ETL: {results}")
        return results
    except Exception as e:
        logger.error(f"❌ Ошибка в ETL: {e}")
        raise


def refresh_matview():
    """
    Обновление материализованного представления dashboard_data_mv.
    Выполняется после успешной загрузки данных.
    """
    logger.info("🔄 Обновление материализованного представления dashboard_data_mv...")
    conn = psycopg2.connect(
        host=os.getenv('POSTGRES_HOST', 'postgres'),
        port=int(os.getenv('POSTGRES_PORT', 5432)),
        database=os.getenv('POSTGRES_DB', 'shared_meta'),
        user=os.getenv('POSTGRES_USER', 'admin'),
        password=os.getenv('POSTGRES_PASSWORD', 'admin123'),
    )
    try:
        with conn.cursor() as cur:
            cur.execute("REFRESH MATERIALIZED VIEW kaiten.dashboard_data_mv;")
        conn.commit()
        logger.info("✅ Представление dashboard_data_mv обновлено")
    except Exception as e:
        logger.error(f"❌ Ошибка обновления представления: {e}")
        raise
    finally:
        conn.close()


def invalidate_superset_cache():
    """
    Логинится в Superset, получает CSRF-токен и инвалидирует кэш
    для датасета dashboard_data_mv.
    """
    superset_url = os.getenv("SUPERSET_URL", "http://superset:8088")
    username = os.getenv("SUPERSET_USERNAME", "admin")
    password = os.getenv("SUPERSET_PASSWORD", "admin")
    dataset_uid = os.getenv("SUPERSET_DATASET_UID", "")

    if not dataset_uid:
        logger.warning("⚠️ SUPERSET_DATASET_UID не задан — пропускаю сброс кэша")
        return "skipped: no dataset uid"

    # Используем Session, чтобы автоматически сохранять cookies
    session = requests.Session()

    # 1. Логин и получение JWT
    login_url = f"{superset_url}/api/v1/security/login"
    login_payload = {"username": username, "password": password, "provider": "db"}

    try:
        login_resp = session.post(login_url, json=login_payload, timeout=30)
        login_resp.raise_for_status()
        access_token = login_resp.json().get("access_token")
        if not access_token:
            raise ValueError("access_token не найден")
        logger.info("✅ Получен access_token")
    except Exception as e:
        logger.error(f"❌ Ошибка логина: {e}")
        raise

    # Устанавливаем JWT в заголовки сессии
    session.headers.update({"Authorization": f"Bearer {access_token}"})

    # 2. Получение CSRF-токена
    csrf_url = f"{superset_url}/api/v1/security/csrf_token/"
    try:
        csrf_resp = session.get(csrf_url, timeout=30)
        csrf_resp.raise_for_status()
        csrf_token = csrf_resp.json().get("result")
        if not csrf_token:
            raise ValueError("CSRF token не найден в ответе")
        logger.info("✅ Получен CSRF-токен")
    except Exception as e:
        logger.error(f"❌ Ошибка получения CSRF: {e}")
        raise

    # Добавляем CSRF-токен в заголовки сессии
    session.headers.update({"X-CSRFToken": csrf_token})

    # 3. Инвалидация кэша
    invalidate_url = f"{superset_url}/api/v1/cachekey/invalidate"
    payload = {"datasource_uids": [dataset_uid]}

    try:
        resp = session.post(invalidate_url, json=payload, timeout=30)
        resp.raise_for_status()
        logger.info(f"✅ Кэш инвалидирован для {dataset_uid}")
        return "ok"
    except Exception as e:
        logger.error(f"❌ Ошибка инвалидации: {e}")
        raise


with DAG(
    'kaiten_full_etl',
    default_args=default_args,
    description='Полный ETL для Kaiten (вся логика в Python модулях)',
    schedule_interval='@daily',
    catchup=False,
    tags=['kaiten', 'etl', 'full', 'v4'],
    doc_md="""
    ### Kaiten Full ETL Pipeline v4

    **Архитектура:**
    - DAG только запускает ETL
    - Вся логика в Python модулях `src/`

    **Компоненты:**
    - `src/connectors/` - API и DB клиенты
    - `src/models/` - Модели данных
    - `src/extractors/` - Экстракторы полей
    - `src/pipelines/` - ETL пайплайны

    **Загружаемые данные:**
    - Пространства (spaces)
    - Доски (boards)
    - Колонки (columns)
    - Карточки (cards)
    - Пользователи (users)
    - История перемещений (card_location_history)
    - Типы карточек (card_types)
    - Пользовательские поля (custom_field_values)
    """
) as dag:

    start = DummyOperator(task_id='start')

    run_etl = PythonOperator(
        task_id='run_full_etl',
        python_callable=run_full_etl,
    )

    refresh_view = PythonOperator(
        task_id='refresh_dashboard_matview',
        python_callable=refresh_matview,
    )

    invalidate_cache = PythonOperator(
        task_id='invalidate_superset_cache',
        python_callable=invalidate_superset_cache,
    )

    end = DummyOperator(task_id='end')

    start >> run_etl >> refresh_view >> invalidate_cache >> end