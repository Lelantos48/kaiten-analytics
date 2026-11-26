"""
ETL скрипт для загрузки данных из Kaiten API в PostgreSQL
"""

import os
import sys
import json  # <-- ДОБАВЛЕНО
import logging
from datetime import datetime
from dotenv import load_dotenv

# Добавляем путь к проекту
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.connectors.kaiten_api import KaitenAPIClient

load_dotenv()

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Настройки подключения к БД
DB_CONFIG = {
    'host': os.getenv('POSTGRES_HOST', 'localhost'),
    'port': os.getenv('POSTGRES_PORT', '5432'),
    'database': os.getenv('POSTGRES_DB', 'shared_meta'),
    'user': os.getenv('POSTGRES_USER', 'admin'),
    'password': os.getenv('POSTGRES_PASSWORD', 'admin123')
}

SCHEMA = 'Kaiten'


class KaitenETL:
    """ETL для загрузки данных из Kaiten API"""
    
    def __init__(self):
        self.api = KaitenAPIClient()
        self.conn = None
        self.cursor = None
    
    def connect_db(self):
        """Подключение к БД"""
        import psycopg2
        self.conn = psycopg2.connect(**DB_CONFIG)
        self.cursor = self.conn.cursor()
        # Устанавливаем схему
        self.cursor.execute(f'SET search_path TO "{SCHEMA}", public')
        logger.info("Подключено к PostgreSQL")
    
    def close_db(self):
        """Закрытие соединения с БД"""
        if self.cursor:
            self.cursor.close()
        if self.conn:
            self.conn.close()
        logger.info("Соединение с БД закрыто")
    
    def clear_table(self, table_name):
        """Очистка таблицы"""
        try:
            self.cursor.execute(f'TRUNCATE TABLE "{SCHEMA}".{table_name} CASCADE')
            logger.info(f"Таблица {table_name} очищена")
        except Exception as e:
            logger.error(f"Ошибка очистки {table_name}: {e}")
    
    def insert_spaces(self, spaces):
        """Вставка пространств"""
        logger.info(f"Загрузка {len(spaces)} пространств...")
        
        for space in spaces:
            # Конвертируем dict в JSON строку
            raw_data_json = json.dumps(space, default=str)
            
            self.cursor.execute("""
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
                self._parse_datetime(space.get('created')),
                self._parse_datetime(space.get('updated')),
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
        
        self.conn.commit()
        logger.info(f"Загружено {len(spaces)} пространств")
    
    def insert_boards(self, boards):
        """Вставка досок"""
        logger.info(f"Загрузка {len(boards)} досок...")
        
        for board in boards:
            raw_data_json = json.dumps(board, default=str)
            card_properties_json = json.dumps(board.get('card_properties'), default=str) if board.get('card_properties') else None
            settings_json = json.dumps(board.get('settings'), default=str) if board.get('settings') else None
            
            self.cursor.execute("""
                INSERT INTO "Kaiten".boards (
                    board_id, uid, title, space_id, space_name,
                    description, created_at, updated_at,
                    default_card_type_id, email_key,
                    move_parents_to_done, first_image_is_cover,
                    reset_lane_spent_time, backward_moves_enabled,
                    hide_done_policies, hide_done_policies_in_done_column,
                    automove_cards, auto_assign_enabled,
                    external_id, import_uid, locked,
                    sort_order, board_type, primary_path,
                    card_properties, settings, raw_data
                ) VALUES (
                    %s, %s, %s, %s, %s,
                    %s, %s, %s,
                    %s, %s,
                    %s, %s,
                    %s, %s,
                    %s, %s,
                    %s, %s,
                    %s, %s, %s,
                    %s, %s, %s,
                    %s, %s, %s
                ) ON CONFLICT (board_id) DO UPDATE SET
                    title = EXCLUDED.title,
                    updated_at = EXCLUDED.updated_at,
                    raw_data = EXCLUDED.raw_data
            """, (
                board.get('id'),
                board.get('uid'),
                board.get('title'),
                board.get('space_id'),
                board.get('space_name'),
                board.get('description'),
                self._parse_datetime(board.get('created')),
                self._parse_datetime(board.get('updated')),
                board.get('default_card_type_id'),
                board.get('email_key'),
                board.get('move_parents_to_done', True),
                board.get('first_image_is_cover', False),
                board.get('reset_lane_spent_time', False),
                board.get('backward_moves_enabled', False),
                board.get('hide_done_policies', False),
                board.get('hide_done_policies_in_done_column', False),
                board.get('automove_cards', False),
                board.get('auto_assign_enabled', True),
                board.get('external_id'),
                board.get('import_uid'),
                board.get('locked', False),
                board.get('sort_order'),
                board.get('board_type'),
                board.get('primary_path', False),
                card_properties_json,
                settings_json,
                raw_data_json
            ))
        
        self.conn.commit()
        logger.info(f"Загружено {len(boards)} досок")
    
    def insert_users(self, users):
        """Вставка пользователей"""
        logger.info(f"Загрузка {len(users)} пользователей...")
        
        for user in users:
            raw_data_json = json.dumps(user, default=str)
            
            self.cursor.execute("""
                INSERT INTO "Kaiten".users (
                    user_id, uid, full_name, email, username,
                    company_id, created_at, updated_at,
                    activated, avatar_type, avatar_initials_url,
                    avatar_uploaded_url, initials, lng, timezone,
                    theme, role, permissions, ui_version,
                    virtual, external, temporarily_inactive,
                    raw_data
                ) VALUES (
                    %s, %s, %s, %s, %s,
                    %s, %s, %s,
                    %s, %s, %s,
                    %s, %s, %s, %s,
                    %s, %s, %s, %s,
                    %s, %s, %s,
                    %s
                ) ON CONFLICT (user_id) DO UPDATE SET
                    full_name = EXCLUDED.full_name,
                    updated_at = EXCLUDED.updated_at,
                    activated = EXCLUDED.activated,
                    raw_data = EXCLUDED.raw_data
            """, (
                user.get('id'),
                user.get('uid'),
                user.get('full_name'),
                user.get('email'),
                user.get('username'),
                user.get('company_id'),
                self._parse_datetime(user.get('created')),
                self._parse_datetime(user.get('updated')),
                user.get('activated', True),
                user.get('avatar_type'),
                user.get('avatar_initials_url'),
                user.get('avatar_uploaded_url'),
                user.get('initials'),
                user.get('lng'),
                user.get('timezone'),
                user.get('theme'),
                user.get('role'),
                user.get('permissions'),
                user.get('ui_version'),
                user.get('virtual', False),
                user.get('external', False),
                user.get('temporarily_inactive', False),
                raw_data_json
            ))
        
        self.conn.commit()
        logger.info(f"Загружено {len(users)} пользователей")
    
    def insert_cards(self, cards):
        """Вставка карточек"""
        logger.info(f"Загрузка {len(cards)} карточек...")
        
        for card in cards:
            # Получаем space_id из path_data
            space_id = None
            path_data = card.get('path_data', {})
            if path_data:
                space = path_data.get('space', {})
                space_id = space.get('id')
            
            raw_data_json = json.dumps(card, default=str)
            properties_json = json.dumps(card.get('properties'), default=str) if card.get('properties') else None
            tag_ids = card.get('tag_ids')
            
            self.cursor.execute("""
                INSERT INTO "Kaiten".cards (
                    card_id, uid, title, board_id, space_id,
                    column_id, lane_id, type_id, owner_id,
                    created_at, updated_at, archived,
                    state, condition, asap, due_date,
                    description, comments_total, comment_last_added_at,
                    time_spent_sum, size, version, sprint_id,
                    completed_at, last_moved_at, lane_changed_at,
                    column_changed_at, properties, tag_ids, raw_data
                ) VALUES (
                    %s, %s, %s, %s, %s,
                    %s, %s, %s, %s,
                    %s, %s, %s,
                    %s, %s, %s, %s,
                    %s, %s, %s,
                    %s, %s, %s, %s,
                    %s, %s, %s,
                    %s, %s, %s, %s
                ) ON CONFLICT (card_id) DO UPDATE SET
                    title = EXCLUDED.title,
                    updated_at = EXCLUDED.updated_at,
                    state = EXCLUDED.state,
                    raw_data = EXCLUDED.raw_data
            """, (
                card.get('id'),
                card.get('uid'),
                card.get('title'),
                card.get('board_id'),
                space_id,
                card.get('column_id'),
                card.get('lane_id'),
                card.get('type_id'),
                card.get('owner_id'),
                self._parse_datetime(card.get('created')),
                self._parse_datetime(card.get('updated')),
                card.get('archived', False),
                card.get('state'),
                card.get('condition'),
                card.get('asap', False),
                self._parse_datetime(card.get('due_date')),
                card.get('description'),
                card.get('comments_total', 0),
                self._parse_datetime(card.get('comment_last_added_at')),
                card.get('time_spent_sum'),
                card.get('size'),
                card.get('version'),
                card.get('sprint_id'),
                self._parse_datetime(card.get('completed_at')),
                self._parse_datetime(card.get('last_moved_at')),
                self._parse_datetime(card.get('lane_changed_at')),
                self._parse_datetime(card.get('column_changed_at')),
                properties_json,
                tag_ids,
                raw_data_json
            ))
        
        self.conn.commit()
        logger.info(f"Загружено {len(cards)} карточек")
    
    def _parse_datetime(self, value):
        """Парсинг даты"""
        if not value:
            return None
        try:
            if isinstance(value, datetime):
                return value
            return datetime.fromisoformat(value.replace('Z', '+00:00'))
        except:
            return None
    
    def run_full_sync(self):
        """Полная синхронизация"""
        try:
            self.connect_db()
            
            logger.info("=" * 60)
            logger.info("🚀 НАЧАЛО ПОЛНОЙ СИНХРОНИЗАЦИИ")
            logger.info("=" * 60)
            
            # 1. Загрузка пространств
            logger.info("\n📋 1. Загрузка пространств...")
            spaces = self.api.get_spaces()
            self.insert_spaces(spaces)
            
            # 2. Загрузка досок
            logger.info("\n📋 2. Загрузка досок...")
            all_boards = self.api.get_all_boards()
            self.insert_boards(all_boards)
            
            # 3. Загрузка пользователей
            logger.info("\n📋 3. Загрузка пользователей...")
            users = self.api.get_users()
            self.insert_users(users)
            
            # 4. Загрузка карточек из каждого пространства
            logger.info("\n📋 4. Загрузка карточек...")
            total_cards = 0
            for space in spaces:
                space_id = space.get('id')
                space_title = space.get('title', 'Без названия')
                logger.info(f"   Загрузка карточек из пространства: {space_title} (ID: {space_id})")
                
                cards = self.api.get_all_cards(space_id=space_id)
                if cards:
                    self.insert_cards(cards)
                    total_cards += len(cards)
                    logger.info(f"   ✅ Загружено {len(cards)} карточек")
            
            logger.info(f"\n📊 ИТОГО загружено:")
            logger.info(f"   Пространств: {len(spaces)}")
            logger.info(f"   Досок: {len(all_boards)}")
            logger.info(f"   Пользователей: {len(users)}")
            logger.info(f"   Карточек: {total_cards}")
            
            self.conn.commit()
            
            logger.info("\n" + "=" * 60)
            logger.info("✅ СИНХРОНИЗАЦИЯ ЗАВЕРШЕНА УСПЕШНО")
            logger.info("=" * 60)
            
        except Exception as e:
            logger.error(f"\n❌ Ошибка: {e}")
            if self.conn:
                self.conn.rollback()
            raise
        finally:
            self.close_db()


if __name__ == "__main__":
    etl = KaitenETL()
    etl.run_full_sync()