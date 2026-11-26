"""
DAG для ETL загрузки данных из Kaiten API в PostgreSQL
"""

from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.dummy import DummyOperator
import sys
import os
import json
import psycopg2
import requests

default_args = {
    'owner': 'airflow',
    'depends_on_past': False,
    'start_date': datetime(2024, 1, 1),
    'email_on_failure': False,
    'email_on_retry': False,
    'retries': 2,
    'retry_delay': timedelta(minutes=5),
}

def extract_spaces(**context):
    """Извлечение пространств из Kaiten API"""
    sys.path.insert(0, '/opt/airflow')
    sys.path.insert(0, '/opt/airflow/app')
    
    try:
        from app.etl_load_data import KaitenETL
        etl = KaitenETL()
        spaces = etl.api.get_spaces()
        print(f"✅ Извлечено {len(spaces)} пространств")
        return spaces
    except ImportError as e:
        print(f"⚠️ Ошибка импорта из app: {e}")
        try:
            sys.path.insert(0, '/opt/airflow/dags')
            from etl_load_data import KaitenETL
            etl = KaitenETL()
            spaces = etl.api.get_spaces()
            print(f"✅ Извлечено {len(spaces)} пространств (из dags)")
            return spaces
        except ImportError as e2:
            print(f"❌ Не удалось импортировать ETL: {e2}")
            return extract_spaces_direct()

def extract_spaces_direct():
    """Прямой вызов Kaiten API"""
    base_url = os.getenv('KAITEN_BASE_URL', 'https://dlex.kaiten.ru')
    token = os.getenv('KAITEN_API_TOKEN')
    
    if not token:
        raise ValueError('KAITEN_API_TOKEN не найден')
    
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json',
        'Accept': 'application/json'
    }
    
    url = f'{base_url}/api/v1/spaces'
    print(f'📡 Запрос к: {url}')
    
    response = requests.get(url, headers=headers, timeout=30)
    response.raise_for_status()
    
    data = response.json()
    spaces = data.get('spaces', []) if isinstance(data, dict) else data
    
    print(f'✅ Извлечено {len(spaces)} пространств')
    return spaces

def save_to_postgres(**context):
    """Сохранение данных в PostgreSQL"""
    ti = context['ti']
    spaces = ti.xcom_pull(task_ids='extract_spaces')
    
    if not spaces:
        print("⚠️ Нет данных для сохранения")
        return "No data to save"
    
    print(f"📊 Сохранение {len(spaces)} пространств в БД...")
    
    conn = psycopg2.connect(
        host='postgres',
        port=5432,
        database='shared_meta',
        user='admin',
        password='admin123'
    )
    cursor = conn.cursor()
    
    try:
        for space in spaces:
            raw_data_json = json.dumps(space, default=str)
            
            cursor.execute("""
                INSERT INTO "Kaiten".spaces (
                    space_id, uid, title, name, description, company_id,
                    created_at, updated_at, archived, path, parent_entity_uid,
                    access, work_calendar_id, icon_type, icon_value, icon_color,
                    author_uid, sort_order, is_private, raw_data
                ) VALUES (
                    %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s,
                    %s, %s, %s, %s
                ) ON CONFLICT (space_id) DO UPDATE SET
                    title = EXCLUDED.title,
                    updated_at = EXCLUDED.updated_at,
                    archived = EXCLUDED.archived,
                    raw_data = EXCLUDED.raw_data
            """, (
                space.get('id'),
                space.get('uid'),
                space.get('title'),
                space.get('name'),
                space.get('description'),
                space.get('company_id'),
                space.get('created'),
                space.get('updated'),
                space.get('archived', False),
                space.get('path'),
                space.get('parent_entity_uid'),
                space.get('access'),
                space.get('work_calendar_id'),
                space.get('icon_type'),
                space.get('icon_value'),
                space.get('icon_color'),
                space.get('author_uid'),
                space.get('sort_order'),
                False,
                raw_data_json
            ))
        
        conn.commit()
        print(f"✅ Успешно сохранено {len(spaces)} пространств")
        
    except Exception as e:
        conn.rollback()
        print(f"❌ Ошибка сохранения: {e}")
        raise
    finally:
        cursor.close()
        conn.close()
    
    return f"Saved {len(spaces)} spaces"

dag = DAG(
    'kaiten_etl_dag',
    default_args=default_args,
    description='ETL загрузка данных из Kaiten API в PostgreSQL',
    schedule_interval='0 2 * * *',
    catchup=False,
    tags=['kaiten', 'etl'],
)

start = DummyOperator(task_id='start', dag=dag)
extract = PythonOperator(task_id='extract_spaces', python_callable=extract_spaces, provide_context=True, dag=dag)
save = PythonOperator(task_id='save_to_postgres', python_callable=save_to_postgres, provide_context=True, dag=dag)
end = DummyOperator(task_id='end', dag=dag)

start >> extract >> save >> end