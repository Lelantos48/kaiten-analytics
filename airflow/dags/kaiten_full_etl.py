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
    Сбрасывает кэш данных Superset, чтобы после обновления витрины на дэшборде
    сразу появились свежие данные.

    ПОЧЕМУ НЕ ЧЕРЕЗ API:
    Штатный способ — POST /api/v1/cachekey/invalidate с datasource_uid — в этой
    конфигурации не работает. Он ищет записи в таблице CacheKey (cache_keys в
    метабазе Superset), а та пуста, потому что Superset регистрирует там ключи
    только при STORE_CACHE_KEYS_IN_METADATA_DB = True (по умолчанию False).
    То есть запрос отвечает 200 OK, не удаляя ни одной записи, и дэшборд ещё
    сутки показывает данные из кэша (DATA_CACHE_CONFIG: 86400 секунд).

    Поэтому чистим кэш напрямую. Данные SupersetMetastoreCache лежат в таблице
    key_value метабазы Superset: кэш метаданных, кэш данных диаграмм и состояние
    фильтров. Это именно кэш — всё восстановится при следующем открытии
    дэшборда, а данные в нём всегда пересобираются из БД.
    """
    meta_db = os.getenv("SUPERSET_META_DB", "superset_meta")
    conn = psycopg2.connect(
        host=os.getenv("POSTGRES_HOST", "postgres"),
        port=int(os.getenv("POSTGRES_PORT", 5432)),
        database=meta_db,
        user=os.getenv("POSTGRES_USER", "admin"),
        password=os.getenv("POSTGRES_PASSWORD", "admin123"),
    )
    try:
        with conn.cursor() as cur:
            cur.execute(
                "DELETE FROM key_value WHERE resource = 'superset_metastore_cache'"
            )
            deleted = cur.rowcount
        conn.commit()
        logger.info(f"✅ Кэш Superset очищен: удалено записей {deleted}")
        return f"ok: purged {deleted}"
    except Exception as e:
        conn.rollback()
        logger.error(f"❌ Ошибка очистки кэша Superset: {e}")
        raise
    finally:
        conn.close()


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