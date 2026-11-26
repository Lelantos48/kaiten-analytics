# airflow/config/airflow_settings.py
"""
Настройки Airflow для проекта
"""
import os
from pathlib import Path

# Пути
BASE_DIR = Path(__file__).resolve().parent.parent.parent
DAGS_DIR = BASE_DIR / 'airflow' / 'dags'
PLUGINS_DIR = BASE_DIR / 'airflow' / 'plugins'
LOGS_DIR = BASE_DIR / 'logs'

# Создаем директории если их нет
DAGS_DIR.mkdir(parents=True, exist_ok=True)
PLUGINS_DIR.mkdir(parents=True, exist_ok=True)
LOGS_DIR.mkdir(parents=True, exist_ok=True)

# Настройки Airflow
AIRFLOW_CONFIG = {
    'core': {
        'dags_folder': str(DAGS_DIR),
        'plugins_folder': str(PLUGINS_DIR),
        'base_log_folder': str(LOGS_DIR),
        'remote_logging': 'False',
        'load_examples': 'False',
        'dag_concurrency': 16,
        'max_active_runs_per_dag': 5,
    },
    'scheduler': {
        'min_file_process_interval': 30,
        'dag_dir_list_interval': 30,
        'catchup_by_default': 'False',
    },
    'webserver': {
        'web_server_port': 8080,
        'dag_orientation': 'LR',
    },
    'logging': {
        'logging_level': 'INFO',
        'fab_logging_level': 'WARNING',
    }
}