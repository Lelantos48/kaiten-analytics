import os
import logging
import psycopg2
import json
from datetime import datetime, timezone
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

    @staticmethod
    def _to_timestamp(value) -> Optional[datetime]:
        """
        Приводит дату из API Кайтен к datetime без таймзоны (UTC).

        API отдаёт ISO-8601 в UTC, например '2026-11-30T08:46:10.854Z'.
        В колонки типа timestamp without time zone пишем UTC без сдвига,
        чтобы результат не зависел от таймзоны сессии PostgreSQL.
        """
        if value is None or value == '':
            return None
        if isinstance(value, datetime):
            dt = value
        else:
            try:
                dt = datetime.fromisoformat(str(value).strip().replace('Z', '+00:00'))
            except (TypeError, ValueError):
                logger.warning(f"⚠️ Не удалось разобрать дату: {value!r}")
                return None
        if dt.tzinfo is not None:
            dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
        return dt

    @staticmethod
    def _is_card_closed(card_data: Dict[str, Any]) -> bool:
        """
        Признак закрытой карточки.

        API Кайтен не отдаёт поле is_closed: раньше код читал
        card_data.get('is_closed', False) и всегда получал False, поэтому
        фильтр «Закрыта» на дашборде не работал ни для одной карточки.
        Закрытой считаем карточку, если она заархивирована, либо у неё
        condition=2 (1 — в работе, 2 — архив), либо заполнен completed_at.
        """
        if card_data.get('is_closed') is not None:
            return bool(card_data.get('is_closed'))
        if card_data.get('archived'):
            return True
        if str(card_data.get('condition')) == '2':
            return True
        return card_data.get('completed_at') is not None

    def insert_or_update_card(self, card_data: Dict[str, Any]) -> None:
        """
        Вставка или обновление карточки.

        ВАЖНО: при конфликте обновляются ВСЕ изменяемые поля карточки, а не только
        title/task_type/is_closed. Раньше column_id не было в DO UPDATE, поэтому
        перемещение карточки в Кайтене никогда не доезжало до БД: карточка
        навсегда оставалась в той колонке, в которой была впервые загружена
        (витрина dashboard_data_mv берёт колонку именно из cards.column_id).
        """
        conn = self.get_connection()
        cur = conn.cursor()
        try:
            card_id = str(card_data.get('id'))
            # API Кайтен возвращает created/updated (а не created_at/updated_at),
            # поэтому старый код писал в эти колонки NULL для всех карточек.
            created_at = self._to_timestamp(
                card_data.get('created_at') or card_data.get('created')
            )
            updated_at = self._to_timestamp(
                card_data.get('updated_at') or card_data.get('updated')
            )
            cur.execute("""
                INSERT INTO kaiten.cards (card_id, title, board_id, column_id, space_id, task_type, is_closed, assignee_id, card_type_id, created_at, updated_at, properties, raw_data)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (card_id) DO UPDATE SET
                    title = EXCLUDED.title,
                    board_id = EXCLUDED.board_id,
                    column_id = EXCLUDED.column_id,
                    space_id = EXCLUDED.space_id,
                    task_type = EXCLUDED.task_type,
                    is_closed = EXCLUDED.is_closed,
                    assignee_id = EXCLUDED.assignee_id,
                    card_type_id = EXCLUDED.card_type_id,
                    properties = EXCLUDED.properties,
                    raw_data = EXCLUDED.raw_data,
                    created_at = COALESCE(kaiten.cards.created_at, EXCLUDED.created_at),
                    updated_at = COALESCE(EXCLUDED.updated_at, kaiten.cards.updated_at)
            """, (
                card_id,
                card_data.get('title', ''),
                str(card_data.get('board_id')) if card_data.get('board_id') else None,
                str(card_data.get('column_id')) if card_data.get('column_id') else None,
                str(card_data.get('space_id')) if card_data.get('space_id') else None,
                card_data.get('task_type'),
                self._is_card_closed(card_data),
                str(card_data.get('assignee_id')) if card_data.get('assignee_id') else None,
                str(card_data.get('card_type_id')) if card_data.get('card_type_id') else None,
                created_at,
                updated_at,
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

    def _cached_ids(self, table: str, id_column: str) -> set:
        """
        Кэш существующих идентификаторов для проверки внешних ключей.
        Нужен, чтобы история перемещений не падала на FK, если событие
        ссылается на колонку или пользователя, которых уже нет в справочниках.
        """
        cache_attr = f"_ids_{table}"
        cached = getattr(self, cache_attr, None)
        if cached is None:
            conn = self.get_connection()
            cur = conn.cursor()
            try:
                cur.execute(f"SELECT {id_column} FROM kaiten.{table}")
                cached = {str(row[0]) for row in cur.fetchall()}
            finally:
                cur.close()
                conn.close()
            setattr(self, cache_attr, cached)
        return cached

    def _checked_fk(self, value: Optional[str], valid: set, what: str,
                    card_id: str) -> Optional[str]:
        """
        Возвращает значение, только если оно есть в справочнике, иначе NULL.
        Про отсутствующий идентификатор предупреждает ОДИН раз за запуск:
        иначе на историю с системными пользователями вроде -1 лог раздувается
        до сотен килобайт одинаковых строк.
        """
        if value is None or value == '':
            return None
        value = str(value)
        if value in valid:
            return value
        warned = getattr(self, '_fk_warned', None)
        if warned is None:
            warned = self._fk_warned = set()
        key = (what, value)
        if key not in warned:
            warned.add(key)
            logger.warning(
                f"⚠️ {what} {value} отсутствует в справочнике, пишу NULL "
                f"(первая карточка: {card_id})"
            )
        return None

    def insert_location_history(self, record: Dict[str, Any], card_id: str,
                                from_column_id: Optional[str] = None) -> int:
        """
        Вставка записи истории перемещений. Возвращает 1, если строка записана,
        и 0, если событие пропущено.

        API Кайтен (GET /cards/{id}/location-history) отдаёт по каждому событию:
            column_id  — колонка, в которую карточка попала
            changed    — время события
            author_id  — кто переместил
        Полей moved_at / to_column_id / user_id в ответе НЕТ. Раньше код читал
        именно их, поэтому в БД писались строки из одних NULL. А так как в
        moved_at тоже был NULL, уникальный индекс (card_id, moved_at) не
        срабатывал (NULL не равен NULL) и каждый запуск ETL добавлял новую
        порцию пустых строк — так и накопилось 173 тысячи мусорных записей.
        """
        to_column_id = record.get('to_column_id') or record.get('column_id')
        moved_at = self._to_timestamp(record.get('moved_at') or record.get('changed'))
        user_id = record.get('user_id') or record.get('author_id')
        if from_column_id is None:
            from_column_id = record.get('from_column_id')

        # Событие без времени бессмысленно и снова сломает уникальность
        if moved_at is None:
            logger.debug(f"⚠️ Карточка {card_id}: событие истории без времени, пропуск")
            return 0

        columns_ok = self._cached_ids('columns', 'column_id')
        users_ok = self._cached_ids('users', 'user_id')

        conn = self.get_connection()
        cur = conn.cursor()
        try:
            cur.execute("""
                INSERT INTO kaiten.card_location_history (card_id, from_column_id, to_column_id, moved_at, user_id)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (card_id, moved_at) DO UPDATE SET
                    from_column_id = EXCLUDED.from_column_id,
                    to_column_id = EXCLUDED.to_column_id,
                    user_id = EXCLUDED.user_id
            """, (
                card_id,
                self._checked_fk(from_column_id, columns_ok, 'колонка-источник', card_id),
                self._checked_fk(to_column_id, columns_ok, 'колонка-назначение', card_id),
                moved_at,
                self._checked_fk(user_id, users_ok, 'пользователь', card_id)
            ))
            conn.commit()
            return 1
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