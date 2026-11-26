"""
Скрипт для загрузки маппинга типов задач из API Kaiten
"""
import os
import sys
import logging
import requests
from datetime import datetime

sys.path.insert(0, '/opt/airflow')
from src.connectors.postgres_connector import PostgresConnector

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class TaskTypeMappingLoader:
    """Класс для загрузки маппинга типов задач"""
    
    # ID поля "Тип задачи"
    TASK_TYPE_PROPERTY_ID = '521773'
    
    def __init__(self):
        self.db = PostgresConnector()
        self.token = os.getenv('KAITEN_API_TOKEN')
        self.base_url = os.getenv('KAITEN_BASE_URL', 'https://dlex.kaiten.ru/api/latest')
        
        if not self.token:
            raise ValueError("KAITEN_API_TOKEN не установлен")
        
        self.headers = {
            'Authorization': f'Bearer {self.token}',
            'Accept': 'application/json',
            'Content-Type': 'application/json'
        }
    
    def load_mapping(self):
        """
        Загрузка маппинга из API Kaiten
        """
        logger.info("🔍 Загрузка маппинга типов задач...")
        
        # 1. Получаем список всех пользовательских полей
        url = f"{self.base_url}/company/custom-properties"
        try:
            response = requests.get(url, headers=self.headers)
            if response.status_code != 200:
                logger.error(f"❌ Ошибка получения полей: {response.status_code}")
                return
            
            properties = response.json()
            logger.info(f"✅ Получено {len(properties)} полей")
            
            # 2. Находим поле "Тип задачи"
            task_type_field = None
            for prop in properties:
                if str(prop.get('id')) == self.TASK_TYPE_PROPERTY_ID:
                    task_type_field = prop
                    break
            
            if not task_type_field:
                logger.warning(f"⚠️ Поле с ID {self.TASK_TYPE_PROPERTY_ID} не найдено")
                return
            
            logger.info(f"✅ Найдено поле: {task_type_field.get('name')} (ID: {task_type_field.get('id')})")
            
            # 3. Получаем значения поля
            field_id = task_type_field.get('id')
            values_url = f"{self.base_url}/company/custom-properties/{field_id}/select-values"
            response = requests.get(values_url, headers=self.headers)
            
            if response.status_code != 200:
                logger.error(f"❌ Ошибка получения значений: {response.status_code}")
                return
            
            values = response.json()
            logger.info(f"✅ Получено {len(values)} значений")
            
            # 4. Сохраняем в базу
            self._save_mapping(values, str(field_id))
            
        except Exception as e:
            logger.error(f"❌ Ошибка загрузки: {e}")
            raise
    
    def _save_mapping(self, values: list, custom_property_id: str):
        """
        Сохранение маппинга в базу данных
        """
        conn = self.db.get_connection()
        cur = conn.cursor()
        try:
            # Очищаем старые данные
            cur.execute(
                "DELETE FROM kaiten.task_type_mapping WHERE custom_property_id = %s",
                (custom_property_id,)
            )
            
            # Вставляем новые
            count = 0
            for value in values:
                value_id = str(value.get('id'))
                value_name = value.get('value') or value.get('name')
                if not value_name:
                    continue
                
                cur.execute("""
                    INSERT INTO kaiten.task_type_mapping (id, value, custom_property_id, color, sort_order, updated_at)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    ON CONFLICT (id) DO UPDATE SET
                        value = EXCLUDED.value,
                        custom_property_id = EXCLUDED.custom_property_id,
                        color = EXCLUDED.color,
                        sort_order = EXCLUDED.sort_order,
                        updated_at = EXCLUDED.updated_at
                """, (
                    value_id,
                    value_name,
                    custom_property_id,
                    value.get('color'),
                    value.get('sort_order'),
                    datetime.now()
                ))
                count += 1
            
            conn.commit()
            logger.info(f"✅ Сохранено {count} записей в task_type_mapping")
            
        except Exception as e:
            conn.rollback()
            logger.error(f"❌ Ошибка сохранения маппинга: {e}")
            raise
        finally:
            cur.close()
            conn.close()
    
    def get_mapping(self) -> dict:
        """
        Получение маппинга из базы данных
        """
        conn = self.db.get_connection()
        cur = conn.cursor()
        try:
            cur.execute("SELECT id, value FROM kaiten.task_type_mapping")
            return {row[0]: row[1] for row in cur.fetchall()}
        finally:
            cur.close()
            conn.close()


def main():
    """Основная функция"""
    loader = TaskTypeMappingLoader()
    loader.load_mapping()
    
    # Проверяем
    mapping = loader.get_mapping()
    print("\n📊 Маппинг типов задач:")
    for task_id, task_name in mapping.items():
        print(f"  {task_id} → {task_name}")


if __name__ == "__main__":
    main()