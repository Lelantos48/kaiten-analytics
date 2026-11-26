# src/connectors/__init__.py
"""
Коннекторы для внешних систем
"""
from src.connectors.kaiten_api import KaitenAPIClient
from src.connectors.postgres_connector import PostgresConnector

__all__ = [
    'KaitenAPIClient',
    'PostgresConnector'
]