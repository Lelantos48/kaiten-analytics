import os
import logging
import psycopg2
import json
from psycopg2.extras import RealDictCursor
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)


class PostgresConnector:
    def __init__(self):
        self.host = os.getenv('POSTGRES_HOST', 'postgres')
        self.port = int(os.getenv('POSTGRES_PORT', 5432))
        self.database = os.getenv('POSTGRES_DB', 'shared_meta')
        self.user = os.getenv('POSTGRES_USER', 'admin')
        self.password = os.getenv('POSTGRES_PASSWORD', 'admin123')
        self.schema = 'kaiten'
        logger.info(f"✅ PostgreSQL: {self.host}:{self.port}/{self.database}")

    def get_connection(self):
        return psycopg2.connect(
            host=self.host,
            port=self.port,
            database=self.database,
            user=self.user,
            password=self.password
        )

    def space_exists(self, space_id: str) -> bool:
        """Проверка существования пространства"""
        conn = self.get_connection()
        cur = conn.cursor()
        try:
            cur.execute("SELECT 1 FROM kaiten.spaces WHERE space_id = %s", (space_id,))
            return cur.fetchone() is not None
        finally:
            cur.close()
            conn.close()

    def insert_or_update_space(self, space_data: Dict[str, Any]) -> None:
        """Вставка или обновление пространства"""
        conn = self.get_connection()
        cur = conn.cursor()
        try:
            space_id = str(space_data.get('id'))
            cur.execute("""
                INSERT INTO kaiten.spaces (space_id, name, description, created_at, updated_at)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (space_id) DO UPDATE SET
                    name = EXCLUDED.name,
                    description = EXCLUDED.description,
                    updated_at = EXCLUDED.updated_at
            """, (
                space_id,
                space_data.get('title', 'Unknown'),
                space_data.get('description', ''),
                space_data.get('created'),
                space_data.get('updated')
            ))
            conn.commit()
            logger.debug(f"✅ Пространство {space_id} сохранено")
        except Exception as e:
            conn.rollback()
            logger.error(f"❌ Ошибка сохранения пространства: {e}")
            raise
        finally:
            cur.close()
            conn.close()

    def insert_or_update_board(self, board_data: Dict[str, Any], space_id: str) -> None:
        """Вставка или обновление доски"""
        conn = self.get_connection()
        cur = conn.cursor()
        try:
            # Проверяем, существует ли пространство
            if not self.space_exists(space_id):
                logger.warning(f"⚠️ Пространство {space_id} не существует, пропускаем доску {board_data.get('id')}")
                return
            
            board_id = str(board_data.get('id'))
            cur.execute("""
                INSERT INTO kaiten.boards (board_id, name, space_id, description, is_archived, created_at, updated_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (board_id) DO UPDATE SET
                    name = EXCLUDED.name,
                    description = EXCLUDED.description,
                    is_archived = EXCLUDED.is_archived,
                    updated_at = EXCLUDED.updated_at
            """, (
                board_id,
                board_data.get('title', ''),
                space_id,
                board_data.get('description', ''),
                board_data.get('archived', False),
                board_data.get('created'),
                board_data.get('updated')
            ))
            conn.commit()
            logger.debug(f"✅ Доска {board_id} сохранена")
        except Exception as e:
            conn.rollback()
            logger.error(f"❌ Ошибка сохранения доски: {e}")
            raise
        finally:
            cur.close()
            conn.close()

    def insert_or_update_column(self, column_data: Dict[str, Any], board_id: str) -> None:
        """Вставка или обновление колонки"""
        conn = self.get_connection()
        cur = conn.cursor()
        try:
            column_id = str(column_data.get('id'))
            cur.execute("""
                INSERT INTO kaiten.columns (column_id, name, board_id)
                VALUES (%s, %s, %s)
                ON CONFLICT (column_id) DO UPDATE SET
                    name = EXCLUDED.name
            """, (
                column_id,
                column_data.get('title', ''),
                board_id
            ))
            conn.commit()
        except Exception as e:
            conn.rollback()
            logger.error(f"❌ Ошибка сохранения колонки: {e}")
            raise
        finally:
            cur.close()
            conn.close()

    def insert_or_update_user(self, user_data: Dict[str, Any]) -> None:
        """Вставка или обновление пользователя"""
        conn = self.get_connection()
        cur = conn.cursor()
        try:
            user_id = str(user_data.get('id'))
            cur.execute("""
                INSERT INTO kaiten.users (user_id, name, email)
                VALUES (%s, %s, %s)
                ON CONFLICT (user_id) DO UPDATE SET
                    name = EXCLUDED.name,
                    email = EXCLUDED.email
            """, (
                user_id,
                user_data.get('name', ''),
                user_data.get('email')
            ))
            conn.commit()
        except Exception as e:
            conn.rollback()
            logger.error(f"❌ Ошибка сохранения пользователя: {e}")
            raise
        finally:
            cur.close()
            conn.close()

    def insert_or_update_card(self, card_data: Dict[str, Any]) -> None:
        """Вставка или обновление карточки"""
        conn = self.get_connection()
        cur = conn.cursor()
        try:
            import json
            card_id = str(card_data.get('id'))
            cur.execute("""
                INSERT INTO kaiten.cards (card_id, title, board_id, column_id, space_id, task_type, is_closed, assignee_id, card_type_id, created_at, updated_at, properties, raw_data)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (card_id) DO UPDATE SET
                    title = EXCLUDED.title,
                    task_type = EXCLUDED.task_type,
                    is_closed = EXCLUDED.is_closed,
                    updated_at = EXCLUDED.updated_at
            """, (
                card_id,
                card_data.get('title', ''),
                str(card_data.get('board_id')) if card_data.get('board_id') else None,
                str(card_data.get('column_id')) if card_data.get('column_id') else None,
                str(card_data.get('space_id')) if card_data.get('space_id') else None,
                card_data.get('task_type'),
                card_data.get('is_closed', False),
                str(card_data.get('assignee_id')) if card_data.get('assignee_id') else None,
                str(card_data.get('card_type_id')) if card_data.get('card_type_id') else None,
                card_data.get('created_at'),
                card_data.get('updated_at'),
                json.dumps(card_data.get('properties')) if card_data.get('properties') else None,
                json.dumps(card_data)  # raw_data - вся карточка в JSON
            ))
            conn.commit()
        except Exception as e:
            conn.rollback()
            logger.error(f"❌ Ошибка сохранения карточки: {e}")
            raise
        finally:
            cur.close()
            conn.close()

    def insert_card_type(self, card_type: Dict[str, Any]) -> None:
        """Вставка типа карточки"""
        conn = self.get_connection()
        cur = conn.cursor()
        try:
            cur.execute("""
                INSERT INTO kaiten.card_types (card_type_id, name, description)
                VALUES (%s, %s, %s)
                ON CONFLICT (card_type_id) DO UPDATE SET
                    name = EXCLUDED.name,
                    description = EXCLUDED.description
            """, (
                str(card_type.get('id')),
                card_type.get('name'),
                card_type.get('description')
            ))
            conn.commit()
        except Exception as e:
            conn.rollback()
            logger.error(f"❌ Ошибка сохранения типа карточки: {e}")
            raise
        finally:
            cur.close()
            conn.close()

    def insert_custom_field(self, field: Dict[str, Any], card_id: Optional[str] = None) -> None:
        """Вставка пользовательского поля"""
        conn = self.get_connection()
        cur = conn.cursor()
        try:
            field_id = str(field.get('id'))
            value = field.get('value')
            
            # Если value - список или словарь, преобразуем в JSON строку
            if isinstance(value, (list, dict)):
                import json
                value = json.dumps(value)
            
            if card_id:
                cur.execute("""
                    INSERT INTO kaiten.custom_field_values (field_id, field_name, field_type, value, card_id)
                    VALUES (%s, %s, %s, %s, %s)
                    ON CONFLICT (field_id, card_id) DO UPDATE SET
                        field_name = EXCLUDED.field_name,
                        field_type = EXCLUDED.field_type,
                        value = EXCLUDED.value,
                        updated_at = CURRENT_TIMESTAMP
                """, (
                    field_id,
                    field.get('name'),
                    field.get('type'),
                    value,
                    card_id
                ))
            else:
                cur.execute("""
                    INSERT INTO kaiten.custom_field_values (field_id, field_name, field_type, value)
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (field_id) DO UPDATE SET
                        field_name = EXCLUDED.field_name,
                        field_type = EXCLUDED.field_type,
                        value = EXCLUDED.value,
                        updated_at = CURRENT_TIMESTAMP
                """, (
                    field_id,
                    field.get('name'),
                    field.get('type'),
                    value
                ))
            conn.commit()
        except Exception as e:
            conn.rollback()
            logger.error(f"❌ Ошибка сохранения пользовательского поля: {e}")
            raise
        finally:
            cur.close()
            conn.close()

    def insert_location_history(self, record: Dict[str, Any], card_id: str) -> None:
        """Вставка записи истории перемещений"""
        conn = self.get_connection()
        cur = conn.cursor()
        try:
            cur.execute("""
                INSERT INTO kaiten.card_location_history (card_id, from_column_id, to_column_id, moved_at, user_id)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (card_id, moved_at) DO NOTHING
            """, (
                card_id,
                str(record.get('from_column_id')) if record.get('from_column_id') else None,
                str(record.get('to_column_id')) if record.get('to_column_id') else None,
                record.get('moved_at'),
                str(record.get('user_id')) if record.get('user_id') else None
            ))
            conn.commit()
        except Exception as e:
            conn.rollback()
            logger.error(f"❌ Ошибка сохранения истории перемещений: {e}")
            raise
        finally:
            cur.close()
            conn.close()

    def get_all_boards(self) -> List[Dict]:
        """Получение всех досок"""
        conn = self.get_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        try:
            cur.execute("SELECT * FROM kaiten.boards")
            return cur.fetchall()
        finally:
            cur.close()
            conn.close()

    def get_all_cards(self) -> List[Dict]:
        """Получение всех карточек"""
        conn = self.get_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        try:
            cur.execute("SELECT * FROM kaiten.cards")
            return cur.fetchall()
        finally:
            cur.close()
            conn.close()