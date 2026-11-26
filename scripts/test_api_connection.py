# scripts/test_api_connection.py
"""
Тест подключения к Kaiten API
"""
import os
import sys
sys.path.append('/opt/airflow')

from src.connectors.kaiten_api import KaitenAPIClient

def test_api_connection():
    """Тест подключения к API"""
    print("🔍 Тестирование подключения к Kaiten API...")
    
    try:
        client = KaitenAPIClient()
        
        # Проверяем базовое подключение
        spaces = client.get_spaces()
        print(f"✅ API работает! Получено {len(spaces)} пространств")
        
        if spaces:
            first_space = spaces[0]
            print(f"📦 Первое пространство: {first_space.get('name', 'Unknown')}")
            
            # Проверяем доски
            boards = client.get_boards(first_space['id'])
            print(f"📋 Досок в пространстве: {len(boards)}")
        
        return True
        
    except Exception as e:
        print(f"❌ Ошибка подключения: {e}")
        return False

if __name__ == "__main__":
    test_api_connection()