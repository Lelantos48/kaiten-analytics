"""
Экстрактор пользовательских полей Kaiten
"""
import logging
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)


class CustomFieldsExtractor:
    """Класс для извлечения пользовательских полей из карточек"""
    
    # ID поля "Тип задачи"
    TASK_TYPE_FIELD_ID = '521773'
    
    def __init__(self, api_client):
        self.api = api_client
        self._mapping_cache = None
    
    def _load_mapping_from_db(self) -> dict:
        """
        Загрузка маппинга ID -> значение из базы данных
        """
        if self._mapping_cache is not None:
            return self._mapping_cache
        
        try:
            from src.connectors.postgres_connector import PostgresConnector
            db = PostgresConnector()
            conn = db.get_connection()
            cur = conn.cursor()
            try:
                cur.execute("""
                    SELECT id, value 
                    FROM kaiten.task_type_mapping 
                    WHERE custom_property_id = %s
                """, (self.TASK_TYPE_FIELD_ID,))
                self._mapping_cache = {row[0]: row[1] for row in cur.fetchall()}
                logger.info(f"✅ Загружено {len(self._mapping_cache)} типов задач из БД")
            finally:
                cur.close()
                conn.close()
        except Exception as e:
            logger.error(f"❌ Ошибка загрузки маппинга из БД: {e}")
            # Fallback: ручной маппинг
            self._mapping_cache = {
                '16251018': 'Доработка',
                '16251019': 'Консультация',
                '16251020': 'Инцидент',
            }
            logger.info("📥 Используем ручной маппинг")
        
        return self._mapping_cache
    
    def extract_task_type(self, card_data: Dict[str, Any]) -> Optional[str]:
        """
        Извлечение типа задачи из карточки
        """
        properties = card_data.get('properties', {})
        mapping = self._load_mapping_from_db()
        
        # 1. Проверяем пользовательское поле id_521773 (Тип задачи)
        task_type_value = properties.get(f'id_{self.TASK_TYPE_FIELD_ID}')
        
        if task_type_value:
            # Если значение - список, берём первый элемент
            if isinstance(task_type_value, list) and task_type_value:
                task_type_value = task_type_value[0]
            
            # Проверяем маппинг ID -> название
            if str(task_type_value) in mapping:
                return mapping[str(task_type_value)]
        
        # 2. Проверяем другие поля, которые могут содержать тип задачи
        for key, value in properties.items():
            key_lower = str(key).lower()
            if 'тип' in key_lower or 'type' in key_lower or 'задач' in key_lower:
                if value and key != f'id_{self.TASK_TYPE_FIELD_ID}':
                    normalized = self._normalize_task_type(value)
                    if normalized and normalized != 'Другое':
                        return normalized
        
        # 3. Проверяем стандартное поле type
        type_data = card_data.get('type')
        if type_data and isinstance(type_data, dict):
            type_name = type_data.get('name')
            if type_name:
                return self._normalize_task_type(type_name)
        
        return 'Другое'
    
    def extract_field_value(self, card_data: Dict[str, Any], field_id: str) -> Optional[str]:
        """
        Извлечение значения конкретного пользовательского поля
        """
        properties = card_data.get('properties', {})
        
        # Проверяем ключи вида id_521773
        for key, value in properties.items():
            if key == f'id_{field_id}' or key == field_id:
                return value
        
        return None
    
    def _normalize_task_type(self, value: Any) -> str:
        """
        Нормализация типа задачи
        """
        if not value:
            return 'Другое'
        
        value_str = str(value).strip().lower()
        
        # Маппинг для нормализации
        normalize_map = {
            'доработка': 'Доработка',
            'консультация': 'Консультация',
            'инцидент': 'Инцидент',
            'заявка': 'Заявка',
            'задача': 'Задача',
            'bug': 'Баг',
            'feature': 'Фича',
            'improvement': 'Улучшение',
            'support': 'Поддержка',
        }
        
        # Прямое соответствие
        if value_str in normalize_map:
            return normalize_map[value_str]
        
        # Частичное соответствие
        for key, mapped_value in normalize_map.items():
            if key in value_str or value_str in key:
                return mapped_value
        
        # Если ничего не подошло, возвращаем с заглавной буквы
        return value_str.capitalize() if value_str else 'Другое'
