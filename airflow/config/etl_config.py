# airflow/config/etl_config.py
"""
Конфигурация ETL процессов
"""
import os
from dataclasses import dataclass
from typing import Dict, List, Optional


@dataclass
class APIConfig:
    """Конфигурация API"""
    base_url: str = os.getenv('KAITEN_BASE_URL', 'https://api.kaiten.ru/latest')
    token: str = os.getenv('KAITEN_API_TOKEN', '')
    timeout: int = 30
    retry_count: int = 3
    
    def __post_init__(self):
        if not self.token:
            raise ValueError("KAITEN_API_TOKEN не установлен в переменных окружения")


@dataclass
class DBConfig:
    """Конфигурация базы данных"""
    host: str = os.getenv('POSTGRES_HOST', 'postgres')
    port: int = int(os.getenv('POSTGRES_PORT', 5432))
    database: str = os.getenv('POSTGRES_DB', 'shared_meta')
    user: str = os.getenv('POSTGRES_USER', 'admin')
    password: str = os.getenv('POSTGRES_PASSWORD', 'admin123')
    schema: str = 'kaiten'
    
    @property
    def connection_string(self) -> str:
        return f"postgresql://{self.user}:{self.password}@{self.host}:{self.port}/{self.database}"


@dataclass
class ETLSettings:
    """Настройки ETL"""
    batch_size: int = 100
    max_parallel_workers: int = 4
    enable_retry: bool = True
    retry_delay: int = 60
    log_level: str = 'INFO'
    
    # Таблицы для загрузки
    tables: Dict[str, List[str]] = None
    
    def __post_init__(self):
        if self.tables is None:
            self.tables = {
                'base': ['spaces', 'boards', 'columns', 'users'],
                'cards': ['cards', 'card_types', 'card_location_history'],
                'fields': ['custom_field_values', 'field_mapping']
            }


# Конфигурация для ETL
API_CONFIG = APIConfig()
DB_CONFIG = DBConfig()
ETL_SETTINGS = ETLSettings()