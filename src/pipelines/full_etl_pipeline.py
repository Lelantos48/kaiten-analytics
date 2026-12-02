"""
Полный ETL пайплайн для Kaiten Analytics
"""
import logging
import time
import requests
from datetime import datetime
from typing import Dict, Any, Optional, List

from src.connectors.kaiten_api import KaitenAPIClient
from src.connectors.postgres_connector import PostgresConnector
from src.extractors.custom_fields_extractor import CustomFieldsExtractor

logger = logging.getLogger(__name__)


def _parse_event_time(record: Dict[str, Any]) -> Optional[datetime]:
    """Время события истории перемещений (поле 'changed' в ответе Кайтен)."""
    value = record.get('changed')
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value).strip().replace('Z', '+00:00'))
    except (TypeError, ValueError):
        return None


class KaitenPipeline:
    """Основной ETL пайплайн для Kaiten"""

    def __init__(self, api_client: Optional[KaitenAPIClient] = None,
                 db_connector: Optional[PostgresConnector] = None):
        self.api = api_client or KaitenAPIClient()
        self.db = db_connector or PostgresConnector()
        self.extractor = CustomFieldsExtractor(self.api)
        logger.info("✅ KaitenPipeline инициализирован")

    def _safe_api_call(self, func, *args, default=None, context: str = "",
                       attempts: int = 3, **kwargs):
        """
        Безопасный вызов API Kaiten.

        403/404 — объект удалён или нет прав: пишем предупреждение и возвращаем
        default. Транзиентные сбои (429, 5xx, обрыв соединения, таймаут)
        повторяем с нарастающей паузой: раньше одиночный сетевой сбой обрывал
        весь ETL вместе с загрузкой истории на 10 минут. Остальные ошибки
        пробрасываем.
        """
        retryable_statuses = (429, 500, 502, 503, 504)
        for attempt in range(1, attempts + 1):
            try:
                return func(*args, **kwargs)
            except requests.exceptions.HTTPError as e:
                status = e.response.status_code if e.response is not None else None
                if status in (403, 404):
                    logger.warning(
                        f"⚠️ {context}: недоступно (удалено или нет прав), пропускаю"
                    )
                    return default
                if status in retryable_statuses and attempt < attempts:
                    delay = 2 ** attempt
                    logger.warning(f"⚠️ {context}: HTTP {status}, повтор через {delay} с")
                    time.sleep(delay)
                    continue
                raise
            except (requests.exceptions.ConnectionError, requests.exceptions.Timeout) as e:
                if attempt < attempts:
                    delay = 2 ** attempt
                    logger.warning(
                        f"⚠️ {context}: {type(e).__name__}, повтор через {delay} с"
                    )
                    time.sleep(delay)
                    continue
                raise
        return default

    def run_spaces_etl(self) -> int:
        """Загрузка пространств"""
        logger.info("📦 Загрузка пространств...")
        spaces = self._safe_api_call(
            self.api.get_spaces,
            default=[], context="Пространства"
        )
        if spaces is None:
            logger.warning("⚠️ Не удалось получить пространства, пропускаю шаг")
            return 0
        count = 0
        for space in spaces:
            self.db.insert_or_update_space(space)
            count += 1
        logger.info(f"✅ Загружено {count} пространств")
        return count

    def run_boards_etl(self) -> int:
        """Загрузка досок"""
        logger.info("📋 Загрузка досок...")
        spaces = self._safe_api_call(
            self.api.get_spaces,
            default=[], context="Пространства"
        )
        if spaces is None:
            logger.warning("⚠️ Не удалось получить пространства, пропускаю шаг")
            return 0
        total = 0
        skipped = 0
        for space in spaces:
            space_id = space.get('id')
            if not space_id:
                logger.warning(f"⚠️ Пространство {space.get('uid')} не имеет числового ID")
                continue
            boards = self._safe_api_call(
                self.api.get_boards, space_id,
                default=[], context=f"Доски пространства {space_id}"
            )
            if boards is None:
                skipped += 1
                continue
            for board in boards:
                self.db.insert_or_update_board(board, str(space_id))
                total += 1
            logger.info(f"  Пространство {space.get('title')}: {len(boards)} досок")
        logger.info(f"✅ Загружено {total} досок (пропущено пространств: {skipped})")
        return total

    def run_columns_etl(self) -> int:
        """Загрузка колонок"""
        logger.info("📊 Загрузка колонок...")
        boards = self.db.get_all_boards()
        total = 0
        skipped = 0
        for board in boards:
            board_id = board.get('board_id')
            if not board_id:
                continue
            columns = self._safe_api_call(
                self.api.get_columns, int(board_id),
                default=[], context=f"Доска {board_id}"
            )
            if columns is None:
                skipped += 1
                continue
            for column in columns:
                self.db.insert_or_update_column(column, str(board_id))
                total += 1
        logger.info(f"✅ Загружено {total} колонок (пропущено досок: {skipped})")
        return total

    def run_users_etl(self) -> int:
        """Загрузка пользователей"""
        logger.info("👤 Загрузка пользователей...")
        users = self._safe_api_call(
            self.api.get_users,
            default=[], context="Пользователи"
        )
        if users is None:
            logger.warning("⚠️ Не удалось получить пользователей, пропускаю шаг")
            return 0
        count = 0
        for user in users:
            self.db.insert_or_update_user(user)
            count += 1
        logger.info(f"✅ Загружено {count} пользователей")
        return count

    def run_cards_etl(self) -> int:
        """Загрузка карточек с типами задач"""
        logger.info("🃏 Загрузка карточек...")
        boards = self.db.get_all_boards()
        total = 0
        skipped = 0
        for board in boards:
            board_id = board.get('board_id')
            if not board_id:
                continue
            # Кайтен отдаёт не более 100 карточек за один запрос, поэтому читаем
            # все страницы. И читаем ДВА состояния: живые (condition=1) и
            # архивные (condition=2). Раньше запрашивались только живые, и
            # заархивированная карточка (например, перемещённая в «Готово»)
            # навсегда оставалась в БД в своей прежней колонке.
            cards: List[Dict] = []
            page_size = 100
            for condition in (1, 2):
                offset = 0
                while True:
                    page = self._safe_api_call(
                        self.api.get_cards, int(board_id),
                        limit=page_size, offset=offset, condition=condition,
                        default=[],
                        context=f"Карточки доски {board_id} (condition={condition})"
                    )
                    if not page:
                        break
                    cards.extend(page)
                    if len(page) < page_size:
                        break
                    offset += page_size
                    if offset >= 20000:  # предохранитель от бесконечного цикла
                        logger.warning(f"⚠️ Доска {board_id}: достигнут предел пагинации")
                        break
            if not cards:
                skipped += 1
                continue
            for card_data in cards:
                task_type = self.extractor.extract_task_type(card_data)
                card_data['task_type'] = task_type
                self.db.insert_or_update_card(card_data)
                total += 1
            logger.info(f"  Доска {board_id}: {len(cards)} карточек")
        logger.info(f"✅ Загружено {total} карточек (пропущено досок: {skipped})")
        return total

    def run_card_types_etl(self) -> int:
        """Загрузка типов карточек"""
        logger.info("🏷️ Загрузка типов карточек...")
        card_types = self._safe_api_call(
            self.api.get_card_types,
            default=[], context="Типы карточек"
        )
        if card_types is None:
            logger.warning("⚠️ Не удалось получить типы карточек, пропускаю шаг")
            return 0
        count = 0
        for card_type in card_types:
            self.db.insert_card_type(card_type)
            count += 1
        logger.info(f"✅ Загружено {count} типов карточек")
        return count

    def run_custom_fields_etl(self) -> int:
        """Загрузка пользовательских полей"""
        logger.info("🔧 Загрузка пользовательских полей...")
        fields = self._safe_api_call(
            self.api.get_custom_fields,
            default=[], context="Пользовательские поля"
        )
        if fields is None:
            logger.warning("⚠️ Не удалось получить пользовательские поля, пропускаю шаг")
            return 0
        count = 0
        for field in fields:
            card_id = field.get('card_id')
            self.db.insert_custom_field(field, card_id)
            count += 1
        logger.info(f"✅ Загружено {count} полей")
        return count

    def run_location_history_etl(self, batch_size: int = 100) -> int:
        """Загрузка истории перемещений"""
        logger.info("🔄 Загрузка истории перемещений...")
        cards = self.db.get_all_cards()
        total = 0
        skipped = 0
        for i, card in enumerate(cards, 1):
            card_id = card.get('card_id')
            if not card_id:
                continue
            history = self._safe_api_call(
                self.api.get_card_history, int(card_id),
                default=[], context=f"Карточка {card_id}"
            )
            if history is None:
                skipped += 1
                continue
            # API отдаёт события без явного «из какой колонки» и не всегда по
            # порядку, поэтому сортируем по времени, а предыдущую колонку
            # восстанавливаем сами: она и есть from_column_id следующего события.
            events = [h for h in history if _parse_event_time(h) is not None]
            events.sort(key=_parse_event_time)
            prev_column_id = None
            for record in events:
                total += self.db.insert_location_history(
                    record, str(card_id), from_column_id=prev_column_id
                )
                prev_column_id = record.get('column_id')
            if i % batch_size == 0:
                logger.info(f"  Обработано {i} из {len(cards)} карточек")
        logger.info(f"✅ Загружено {total} записей истории (пропущено карточек: {skipped})")
        return total

    def run_all(self) -> Dict[str, int]:
        """Запуск всех ETL процессов"""
        logger.info("🚀 Запуск полного ETL пайплайна")
        results = {
            'spaces': self.run_spaces_etl(),
            'boards': self.run_boards_etl(),
            'columns': self.run_columns_etl(),
            'users': self.run_users_etl(),
            'cards': self.run_cards_etl(),
            'card_types': self.run_card_types_etl(),
            'custom_fields': self.run_custom_fields_etl(),
            'location_history': self.run_location_history_etl()
        }
        logger.info(f"✅ Результаты ETL: {results}")
        return results