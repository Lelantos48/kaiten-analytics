from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.dummy import DummyOperator
import os
import json
import requests
import psycopg2
from psycopg2.extras import RealDictCursor

default_args = {
    'owner': 'airflow',
    'depends_on_past': False,
    'start_date': datetime(2024, 1, 1),
    'retries': 2,
    'retry_delay': timedelta(minutes=5),
}

def get_kaiten_headers():
    token = os.getenv('KAITEN_API_TOKEN')
    if not token:
        raise ValueError('KAITEN_API_TOKEN not found')
    return {'Authorization': f'Bearer {token}'}

def get_db_connection():
    return psycopg2.connect(
        host='postgres', port=5432, database='shared_meta',
        user='admin', password='admin123'
    )

# ==================== SPACES ====================
def extract_spaces(**context):
    base_url = os.getenv('KAITEN_BASE_URL', 'https://dlex.kaiten.ru')
    url = f'{base_url}/api/latest/spaces'
    response = requests.get(url, headers=get_kaiten_headers(), timeout=30)
    response.raise_for_status()
    data = response.json()
    spaces = data.get('spaces', []) if isinstance(data, dict) else data
    print(f'Extracted {len(spaces)} spaces')
    context['ti'].xcom_push(key='spaces', value=spaces)
    return spaces

def save_spaces(**context):
    spaces = context['ti'].xcom_pull(key='spaces', task_ids='extract_spaces')
    if not spaces:
        print('No spaces to save')
        return
    conn = get_db_connection()
    cur = conn.cursor()
    for space in spaces:
        cur.execute("""
            INSERT INTO "Kaiten".spaces (
                space_id, uid, title, name, description, company_id,
                created_at, updated_at, archived, path, parent_entity_uid,
                access, work_calendar_id, icon_type, icon_value, icon_color,
                author_uid, sort_order, is_private, raw_data
            ) VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
            ) ON CONFLICT (space_id) DO UPDATE SET
                title = EXCLUDED.title, name = EXCLUDED.name,
                description = EXCLUDED.description, updated_at = EXCLUDED.updated_at,
                archived = EXCLUDED.archived, raw_data = EXCLUDED.raw_data,
                imported_at = CURRENT_TIMESTAMP
        """, (
            space.get('id'), space.get('uid'), space.get('title'),
            space.get('name'), space.get('description'), space.get('companyId'),
            space.get('createdAt'), space.get('updatedAt'), space.get('archived', False),
            space.get('path'), space.get('parentEntityUid'), space.get('access'),
            space.get('workCalendarId'), space.get('iconType'), space.get('iconValue'),
            space.get('iconColor'), space.get('authorUid'), space.get('sortOrder'),
            space.get('isPrivate', False), json.dumps(space, default=str)
        ))
    conn.commit()
    cur.close()
    conn.close()
    print(f'Saved {len(spaces)} spaces')

# ==================== BOARDS ====================
def extract_boards(**context):
    base_url = os.getenv('KAITEN_BASE_URL', 'https://dlex.kaiten.ru')
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT space_id FROM \"Kaiten\".spaces WHERE archived = false")
    spaces = cur.fetchall()
    cur.close()
    conn.close()
    all_boards = []
    for space in spaces:
        space_id = space['space_id']
        url = f'{base_url}/api/latest/spaces/{space_id}/boards'
        try:
            response = requests.get(url, headers=get_kaiten_headers(), timeout=30)
            response.raise_for_status()
            data = response.json()
            boards = data.get('boards', []) if isinstance(data, dict) else data
            for board in boards:
                board['space_id'] = space_id
            all_boards.extend(boards)
            print(f'Extracted {len(boards)} boards for space {space_id}')
        except Exception as e:
            print(f'Error extracting boards for space {space_id}: {e}')
    print(f'Total boards extracted: {len(all_boards)}')
    context['ti'].xcom_push(key='boards', value=all_boards)
    return all_boards

def save_boards(**context):
    boards = context['ti'].xcom_pull(key='boards', task_ids='extract_boards')
    if not boards:
        print('No boards to save')
        return
    conn = get_db_connection()
    cur = conn.cursor()
    for board in boards:
        cur.execute("""
            INSERT INTO "Kaiten".boards (
                board_id, uid, title, space_id, space_name, description,
                created_at, updated_at, default_card_type_id, email_key,
                move_parents_to_done, first_image_is_cover, reset_lane_spent_time,
                backward_moves_enabled, hide_done_policies, hide_done_policies_in_done_column,
                automove_cards, auto_assign_enabled, external_id, import_uid,
                locked, sort_order, board_type, primary_path, card_properties,
                settings, raw_data
            ) VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
            ) ON CONFLICT (board_id) DO UPDATE SET
                title = EXCLUDED.title, space_name = EXCLUDED.space_name,
                description = EXCLUDED.description, updated_at = EXCLUDED.updated_at,
                settings = EXCLUDED.settings, raw_data = EXCLUDED.raw_data,
                imported_at = CURRENT_TIMESTAMP
        """, (
            board.get('id'), board.get('uid'), board.get('title'),
            board.get('space_id'), board.get('spaceName'), board.get('description'),
            board.get('createdAt'), board.get('updatedAt'), board.get('defaultCardTypeId'),
            board.get('emailKey'), board.get('moveParentsToDone', True),
            board.get('firstImageIsCover', False), board.get('resetLaneSpentTime', False),
            board.get('backwardMovesEnabled', False), board.get('hideDonePolicies', False),
            board.get('hideDonePoliciesInDoneColumn', False), board.get('automoveCards', False),
            board.get('autoAssignEnabled', True), board.get('externalId'), board.get('importUid'),
            board.get('locked', False), board.get('sortOrder'), board.get('boardType'),
            board.get('primaryPath', False), json.dumps(board.get('cardProperties', {}), default=str),
            json.dumps(board.get('settings', {}), default=str), json.dumps(board, default=str)
        ))
    conn.commit()
    cur.close()
    conn.close()
    print(f'Saved {len(boards)} boards')

# ==================== COLUMNS ====================
def extract_columns(**context):
    base_url = os.getenv('KAITEN_BASE_URL', 'https://dlex.kaiten.ru')
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT board_id FROM \"Kaiten\".boards")
    boards = cur.fetchall()
    cur.close()
    conn.close()
    all_columns = []
    for board in boards:
        board_id = board['board_id']
        url = f'{base_url}/api/latest/boards/{board_id}/columns'
        try:
            response = requests.get(url, headers=get_kaiten_headers(), timeout=30)
            response.raise_for_status()
            data = response.json()
            columns = data.get('columns', []) if isinstance(data, dict) else data
            for col in columns:
                col['board_id'] = board_id
            all_columns.extend(columns)
            print(f'Extracted {len(columns)} columns for board {board_id}')
        except Exception as e:
            print(f'Error extracting columns for board {board_id}: {e}')
    print(f'Total columns extracted: {len(all_columns)}')
    context['ti'].xcom_push(key='columns', value=all_columns)
    return all_columns

def save_columns(**context):
    columns = context['ti'].xcom_pull(key='columns', task_ids='extract_columns')
    if not columns:
        print('No columns to save')
        return
    conn = get_db_connection()
    cur = conn.cursor()
    for col in columns:
        cur.execute("""
            INSERT INTO "Kaiten".columns (
                column_id, uid, title, board_id, sort_order, col_count,
                column_type, column_id_ref, external_id, rules, pause_sla, raw_data
            ) VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
            ) ON CONFLICT (column_id) DO UPDATE SET
                title = EXCLUDED.title, sort_order = EXCLUDED.sort_order,
                raw_data = EXCLUDED.raw_data, imported_at = CURRENT_TIMESTAMP
        """, (
            col.get('id'), col.get('uid'), col.get('title'),
            col.get('board_id'), col.get('sortOrder'), col.get('colCount'),
            col.get('columnType'), col.get('columnIdRef'), col.get('externalId'),
            col.get('rules', 0), col.get('pauseSla', False), json.dumps(col, default=str)
        ))
    conn.commit()
    cur.close()
    conn.close()
    print(f'Saved {len(columns)} columns')

# ==================== CARDS ====================
def extract_cards(**context):
    base_url = os.getenv('KAITEN_BASE_URL', 'https://dlex.kaiten.ru')
    all_cards = []
    limit = 100
    offset = 0
    
    while True:
        url = f'{base_url}/api/latest/cards?limit={limit}&offset={offset}'
        try:
            response = requests.get(url, headers=get_kaiten_headers(), timeout=60)
            response.raise_for_status()
            data = response.json()
            
            # Обработка разных форматов ответа
            cards = data.get('cards', []) if isinstance(data, dict) else data
            if not cards and isinstance(data, dict):
                cards = data.get('data', [])
            
            if not cards:
                break
                
            all_cards.extend(cards)
            print(f'Extracted {len(cards)} cards (offset {offset})')
            
            # Если получили меньше, чем лимит - значит это последняя страница
            if len(cards) < limit:
                break
                
            offset += limit
            
        except Exception as e:
            print(f'Error extracting cards: {e}')
            break
    
    print(f'Total cards extracted: {len(all_cards)}')
    context['ti'].xcom_push(key='cards', value=all_cards)
    return all_cards

def save_cards(**context):
    cards = context['ti'].xcom_pull(key='cards', task_ids='extract_cards')
    if not cards:
        print('No cards to save')
        return
    
    conn = get_db_connection()
    cur = conn.cursor()
    saved_count = 0
    
    for card in cards:
        card_id = card.get('id')
        if not card_id:
            continue
        
        # Извлекаем board_id из объекта spaces (он там всегда есть)
        board_id = None
        spaces = card.get('spaces', [])
        if spaces and isinstance(spaces, list) and len(spaces) > 0:
            board_id = spaces[0].get('board_id')
        
        # Если board_id не найден, пробуем другие варианты
        if not board_id:
            board_id = card.get('board_id')
        
        # Если всё ещё нет board_id — пропускаем карточку
        if not board_id:
            print(f'Skipping card {card_id}: no board_id found')
            continue
        
        # Извлекаем space_id
        space_id = None
        if spaces and isinstance(spaces, list) and len(spaces) > 0:
            space_id = spaces[0].get('id') or spaces[0].get('space_id')
        if not space_id:
            space_id = card.get('space_id') or card.get('spaceId')
        
        # Извлекаем column_id
        column = card.get('column', {})
        column_id = column.get('id') if column else None
        if not column_id:
            column_id = card.get('column_id') or card.get('columnId')
        
        # Извлекаем lane_id
        lane = card.get('lane', {})
        lane_id = lane.get('id') if lane else None
        if not lane_id:
            lane_id = card.get('lane_id') or card.get('laneId')
        
        # Извлекаем owner_id
        owner_id = card.get('owner_id') or card.get('ownerId') or card.get('author_uid')
        
        # Выполняем INSERT
        try:
            cur.execute("""
                INSERT INTO "Kaiten".cards (
                    card_id, uid, title, board_id, space_id, column_id, lane_id,
                    type_id, owner_id, created_at, updated_at, archived, state,
                    condition, asap, due_date, description, comments_total,
                    comment_last_added_at, time_spent_sum, size, version,
                    sprint_id, completed_at, last_moved_at, lane_changed_at,
                    column_changed_at, properties, tag_ids, raw_data
                ) VALUES (
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s
                ) ON CONFLICT (card_id) DO UPDATE SET
                    title = EXCLUDED.title,
                    updated_at = EXCLUDED.updated_at,
                    archived = EXCLUDED.archived,
                    state = EXCLUDED.state,
                    column_id = EXCLUDED.column_id,
                    lane_id = EXCLUDED.lane_id,
                    board_id = EXCLUDED.board_id,
                    raw_data = EXCLUDED.raw_data,
                    imported_at = CURRENT_TIMESTAMP
            """, (
                card_id,
                card.get('uid'),
                card.get('title'),
                board_id,
                space_id,
                column_id,
                lane_id,
                card.get('type_id') or card.get('typeId') or card.get('card_type_id'),
                owner_id,
                card.get('created_at') or card.get('createdAt'),
                card.get('updated_at') or card.get('updatedAt'),
                card.get('archived', False),
                card.get('state'),
                card.get('condition'),
                card.get('asap', False),
                card.get('due_date') or card.get('dueDate'),
                card.get('description'),
                card.get('comments_total') or card.get('commentsTotal', 0),
                card.get('comment_last_added_at') or card.get('commentLastAddedAt'),
                card.get('time_spent_sum') or card.get('timeSpentSum', 0),
                card.get('size'),
                card.get('version'),
                card.get('sprint_id') or card.get('sprintId'),
                card.get('completed_at') or card.get('completedAt'),
                card.get('last_moved_at') or card.get('lastMovedAt'),
                card.get('lane_changed_at') or card.get('laneChangedAt'),
                card.get('column_changed_at') or card.get('columnChangedAt'),
                json.dumps(card.get('card_properties') or card.get('properties', {}), default=str),
                card.get('tag_ids') or card.get('tagIds', []),
                json.dumps(card, default=str)
            ))
            saved_count += 1
        except Exception as e:
            print(f'Error saving card {card_id}: {e}')
    
    conn.commit()
    cur.close()
    conn.close()
    print(f'Saved {saved_count} cards')

# ==================== USERS ====================
def extract_users(**context):
    base_url = os.getenv('KAITEN_BASE_URL', 'https://dlex.kaiten.ru')
    url = f'{base_url}/api/latest/users'
    response = requests.get(url, headers=get_kaiten_headers(), timeout=30)
    response.raise_for_status()
    data = response.json()
    users = data.get('users', []) if isinstance(data, dict) else data
    print(f'Extracted {len(users)} users')
    context['ti'].xcom_push(key='users', value=users)
    return users

def save_users(**context):
    users = context['ti'].xcom_pull(key='users', task_ids='extract_users')
    if not users:
        print('No users to save')
        return
    conn = get_db_connection()
    cur = conn.cursor()
    for user in users:
        cur.execute("""
            INSERT INTO "Kaiten".users (
                user_id, uid, full_name, email, username, company_id,
                created_at, updated_at, activated, avatar_type,
                avatar_initials_url, avatar_uploaded_url, initials,
                lng, timezone, theme, role, permissions, ui_version,
                virtual, external, temporarily_inactive, raw_data
            ) VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
            ) ON CONFLICT (user_id) DO UPDATE SET
                full_name = EXCLUDED.full_name, email = EXCLUDED.email,
                updated_at = EXCLUDED.updated_at, activated = EXCLUDED.activated,
                raw_data = EXCLUDED.raw_data, imported_at = CURRENT_TIMESTAMP
        """, (
            user.get('id'), user.get('uid'), user.get('fullName'),
            user.get('email'), user.get('username'), user.get('companyId'),
            user.get('createdAt'), user.get('updatedAt'), user.get('activated', True),
            user.get('avatarType'), user.get('avatarInitialsUrl'), user.get('avatarUploadedUrl'),
            user.get('initials'), user.get('lng'), user.get('timezone'), user.get('theme'),
            user.get('role'), user.get('permissions'), user.get('uiVersion'),
            user.get('virtual', False), user.get('external', False),
            user.get('temporarilyInactive', False), json.dumps(user, default=str)
        ))
    conn.commit()
    cur.close()
    conn.close()
    print(f'Saved {len(users)} users')

# ==================== CARD HISTORY ====================
def extract_card_history(**context):
    base_url = os.getenv('KAITEN_BASE_URL', 'https://dlex.kaiten.ru')
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT card_id FROM \"Kaiten\".cards")
    cards = cur.fetchall()
    cur.close()
    conn.close()
    
    all_history = []
    for card in cards:
        card_id = card['card_id']
        url = f'{base_url}/api/latest/cards/{card_id}/location-history'
        try:
            response = requests.get(url, headers=get_kaiten_headers(), timeout=30)
            response.raise_for_status()
            data = response.json()
            history = data.get('history', []) if isinstance(data, dict) else data
            for item in history:
                item['card_id'] = card_id
            all_history.extend(history)
            print(f'Extracted {len(history)} history records for card {card_id}')
        except Exception as e:
            print(f'Error extracting history for card {card_id}: {e}')
    print(f'Total history records extracted: {len(all_history)}')
    context['ti'].xcom_push(key='card_history', value=all_history)
    return all_history

def save_card_history(**context):
    history = context['ti'].xcom_pull(key='card_history', task_ids='extract_card_history')
    if not history:
        print('No history to save')
        return
    conn = get_db_connection()
    cur = conn.cursor()
    for item in history:
        cur.execute("""
            INSERT INTO "Kaiten".card_history (
                card_id, changed_at, changed_by_id, field, old_value, new_value, raw_data
            ) VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (
            item.get('card_id'),
            item.get('changedAt'),
            item.get('changedById'),
            item.get('field'),
            item.get('oldValue'),
            item.get('newValue'),
            json.dumps(item, default=str)
        ))
    conn.commit()
    cur.close()
    conn.close()
    print(f'Saved {len(history)} history records')

# ==================== CARD COMMENTS ====================
def extract_card_comments(**context):
    base_url = os.getenv('KAITEN_BASE_URL', 'https://dlex.kaiten.ru')
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT card_id FROM \"Kaiten\".cards")
    cards = cur.fetchall()
    cur.close()
    conn.close()
    
    all_comments = []
    for card in cards:
        card_id = card['card_id']
        url = f'{base_url}/api/latest/cards/{card_id}/comments'
        try:
            response = requests.get(url, headers=get_kaiten_headers(), timeout=30)
            response.raise_for_status()
            data = response.json()
            comments = data.get('comments', []) if isinstance(data, dict) else data
            for comment in comments:
                comment['card_id'] = card_id
            all_comments.extend(comments)
            print(f'Extracted {len(comments)} comments for card {card_id}')
        except Exception as e:
            print(f'Error extracting comments for card {card_id}: {e}')
    print(f'Total comments extracted: {len(all_comments)}')
    context['ti'].xcom_push(key='card_comments', value=all_comments)
    return all_comments

def save_card_comments(**context):
    comments = context['ti'].xcom_pull(key='card_comments', task_ids='extract_card_comments')
    if not comments:
        print('No comments to save')
        return
    conn = get_db_connection()
    cur = conn.cursor()
    for comment in comments:
        cur.execute("""
            INSERT INTO "Kaiten".card_comments (
                comment_id, card_id, author_id, text, created_at, updated_at, raw_data
            ) VALUES (%s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (comment_id) DO UPDATE SET
                text = EXCLUDED.text,
                updated_at = EXCLUDED.updated_at,
                raw_data = EXCLUDED.raw_data,
                imported_at = CURRENT_TIMESTAMP
        """, (
            comment.get('id'),
            comment.get('card_id'),
            comment.get('authorId'),
            comment.get('text'),
            comment.get('createdAt'),
            comment.get('updatedAt'),
            json.dumps(comment, default=str)
        ))
    conn.commit()
    cur.close()
    conn.close()
    print(f'Saved {len(comments)} comments')

# ==================== DAG ====================
with DAG(
    'kaiten_full_etl_v4',
    default_args=default_args,
    description='Full ETL for Kaiten API - All tables (latest API)',
    schedule_interval='0 3 * * *',
    catchup=False,
    tags=['kaiten', 'etl', 'full'],
) as dag:
    start = DummyOperator(task_id='start')
    
    # Spaces
    extract_spaces_task = PythonOperator(task_id='extract_spaces', python_callable=extract_spaces, provide_context=True)
    save_spaces_task = PythonOperator(task_id='save_spaces', python_callable=save_spaces, provide_context=True)
    
    # Boards
    extract_boards_task = PythonOperator(task_id='extract_boards', python_callable=extract_boards, provide_context=True)
    save_boards_task = PythonOperator(task_id='save_boards', python_callable=save_boards, provide_context=True)
    
    # Columns
    extract_columns_task = PythonOperator(task_id='extract_columns', python_callable=extract_columns, provide_context=True)
    save_columns_task = PythonOperator(task_id='save_columns', python_callable=save_columns, provide_context=True)
    
    # Cards
    extract_cards_task = PythonOperator(task_id='extract_cards', python_callable=extract_cards, provide_context=True)
    save_cards_task = PythonOperator(task_id='save_cards', python_callable=save_cards, provide_context=True)
    
    # Users
    extract_users_task = PythonOperator(task_id='extract_users', python_callable=extract_users, provide_context=True)
    save_users_task = PythonOperator(task_id='save_users', python_callable=save_users, provide_context=True)
    
    # Card History
    extract_card_history_task = PythonOperator(task_id='extract_card_history', python_callable=extract_card_history, provide_context=True)
    save_card_history_task = PythonOperator(task_id='save_card_history', python_callable=save_card_history, provide_context=True)
    
    # Card Comments
    extract_card_comments_task = PythonOperator(task_id='extract_card_comments', python_callable=extract_card_comments, provide_context=True)
    save_card_comments_task = PythonOperator(task_id='save_card_comments', python_callable=save_card_comments, provide_context=True)
    
    end = DummyOperator(task_id='end')
    
    # Dependencies
    start >> extract_spaces_task >> save_spaces_task
    save_spaces_task >> extract_boards_task >> save_boards_task
    save_boards_task >> extract_columns_task >> save_columns_task
    save_boards_task >> extract_cards_task >> save_cards_task
    save_spaces_task >> extract_users_task >> save_users_task
    save_cards_task >> extract_card_history_task >> save_card_history_task
    save_cards_task >> extract_card_comments_task >> save_card_comments_task
    [save_columns_task, save_cards_task, save_users_task, save_card_history_task, save_card_comments_task] >> end