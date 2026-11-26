from typing import List, Dict, Any
import logging

logger = logging.getLogger(__name__)

def transform_spaces(data: List[Dict]) -> List[Dict]:
    """Трансформация данных пространств"""
    transformed = []
    
    for item in data:
        transformed.append({
            'space_id': item.get('id'),
            'name': item.get('name'),
            'title': item.get('title'),
            'description': item.get('description'),
            'created_by': item.get('created_by', {}).get('name') if item.get('created_by') else None,
            'created_at': item.get('created_at'),
            'updated_at': item.get('updated_at'),
            'is_private': item.get('is_private', False),
            'status': item.get('status'),
            'raw_data': item
        })
    
    logger.info(f"Transformed {len(transformed)} spaces")
    return transformed

def transform_cards(data: List[Dict]) -> List[Dict]:
    """Трансформация данных карточек"""
    transformed = []
    
    for item in data:
        transformed.append({
            'card_id': item.get('id'),
            'space_id': item.get('space_id'),
            'title': item.get('title'),
            'description': item.get('description'),
            'status': item.get('status'),
            'priority': item.get('priority'),
            'created_at': item.get('created_at'),
            'updated_at': item.get('updated_at'),
            'completed_at': item.get('completed_at'),
            'raw_data': item
        })
    
    logger.info(f"Transformed {len(transformed)} cards")
    return transformed