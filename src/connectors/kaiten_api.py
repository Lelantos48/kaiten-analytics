import os
import requests
import logging
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)


class KaitenAPIClient:
    def __init__(self, base_url: Optional[str] = None, token: Optional[str] = None):
        self.base_url = base_url or os.getenv('KAITEN_BASE_URL', 'https://dlex.kaiten.ru/api/latest')
        self.token = token or os.getenv('KAITEN_API_TOKEN', '')
        if not self.token:
            raise ValueError("KAITEN_API_TOKEN не установлен")
        self.session = requests.Session()
        self.session.headers.update({
            'Authorization': f'Bearer {self.token}',
            'Accept': 'application/json',
            'Content-Type': 'application/json'
        })
        logger.info(f"✅ API клиент: {self.base_url}")

    def _make_request(self, method: str, endpoint: str, **kwargs) -> Any:
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        logger.info(f"📡 Запрос: {method} {url}")
        response = self.session.request(method, url, **kwargs)
        logger.info(f"📡 Ответ: {response.status_code}")
        response.raise_for_status()
        return response.json() if response.text else {}

    def get_spaces(self) -> List[Dict]:
        """Получение списка пространств"""
        result = self._make_request('GET', 'spaces')
        if isinstance(result, list):
            return result
        if isinstance(result, dict) and 'items' in result:
            return result.get('items', [])
        return []

    def get_boards(self, space_id: int) -> List[Dict]:
        """Получение списка досок в пространстве по числовому ID"""
        result = self._make_request('GET', f'spaces/{space_id}/boards')
        if isinstance(result, list):
            return result
        if isinstance(result, dict) and 'items' in result:
            return result.get('items', [])
        return []

    def get_columns(self, board_id: int) -> List[Dict]:
        """Получение списка колонок на доске по числовому ID"""
        result = self._make_request('GET', f'boards/{board_id}/columns')
        if isinstance(result, list):
            return result
        if isinstance(result, dict) and 'items' in result:
            return result.get('items', [])
        return []

    def get_cards(self, board_id: int, limit: int = 100, offset: int = 0,
                  condition: int = 1) -> List[Dict]:
        """
        Получение карточек на доске по числовому ID.

        Начиная с 01.11.2026 Kaiten не возвращает карточки в ответах досок,
        поэтому используем GET /cards с фильтром board_id и пагинацией.

        condition: 1 — живые карточки, 2 — архивные, 3 — удалённые.
        Загружать нужно и 1, и 2: карточка, которую переместили в «Готово» и
        заархивировали, пропадает из выдачи condition=1, и её колонка в БД
        остаётся такой, какой была при первой загрузке.
        """
        params = {
            'board_id': board_id,
            'limit': limit,
            'offset': offset,
            'condition': condition
        }
        result = self._make_request('GET', 'cards', params=params)
        if isinstance(result, list):
            return result
        if isinstance(result, dict) and 'items' in result:
            return result.get('items', [])
        return []

    def get_card_details(self, card_id: int) -> Dict:
        """Получение детальной информации о карточке"""
        result = self._make_request('GET', f'cards/{card_id}')
        if isinstance(result, dict):
            return result
        return {}

    def get_card_history(self, card_id: int) -> List[Dict]:
        """Получение истории перемещений карточки"""
        result = self._make_request('GET', f'cards/{card_id}/location-history')
        if isinstance(result, list):
            return result
        if isinstance(result, dict) and 'items' in result:
            return result.get('items', [])
        return []

    def get_users(self) -> List[Dict]:
        """Получение списка пользователей"""
        result = self._make_request('GET', 'users')
        if isinstance(result, list):
            return result
        if isinstance(result, dict) and 'items' in result:
            return result.get('items', [])
        return []

    def get_card_types(self) -> List[Dict]:
        """Получение списка типов карточек"""
        result = self._make_request('GET', 'card-types')
        if isinstance(result, list):
            return result
        if isinstance(result, dict) and 'items' in result:
            return result.get('items', [])
        return []

    def get_custom_fields(self) -> List[Dict]:
        """Получение списка пользовательских полей"""
        result = self._make_request('GET', 'company/custom-properties')
        if isinstance(result, list):
            return result
        if isinstance(result, dict) and 'items' in result:
            return result.get('items', [])
        return []

    def get_comments(self, card_id: int) -> List[Dict]:
        """Получение комментариев к карточке"""
        result = self._make_request('GET', f'cards/{card_id}/comments')
        if isinstance(result, list):
            return result
        if isinstance(result, dict) and 'items' in result:
            return result.get('items', [])
        return []