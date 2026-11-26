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

def extract_spaces(**context):
    base_url = os.getenv('KAITEN_BASE_URL', 'https://dlex.kaiten.ru')
    url = f'{base_url}/api/v1/spaces'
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
                title = EXCLUDED.title,
                name = EXCLUDED.name,
                description = EXCLUDED.description,
                updated_at = EXCLUDED.updated_at,
                archived = EXCLUDED.archived,
                raw_data = EXCLUDED.raw_data,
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
        url = f'{base_url}/api/v1/spaces/{space_id}/boards'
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
                title = EXCLUDED.title,
                space_name = EXCLUDED.space_name,
                description = EXCLUDED.description,
                updated_at = EXCLUDED.updated_at,
                settings = EXCLUDED.settings,
                raw_data = EXCLUDED.raw_data,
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

def extract_users(**context):
    base_url = os.getenv('KAITEN_BASE_URL', 'https://dlex.kaiten.ru')
    url = f'{base_url}/api/v1/users'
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
                full_name = EXCLUDED.full_name,
                email = EXCLUDED.email,
                updated_at = EXCLUDED.updated_at,
                activated = EXCLUDED.activated,
                raw_data = EXCLUDED.raw_data,
                imported_at = CURRENT_TIMESTAMP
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

with DAG(
    'kaiten_full_etl',
    default_args=default_args,
    description='Full ETL for Kaiten API - Spaces, Boards, Users',
    schedule_interval='0 3 * * *',
    catchup=False,
    tags=['kaiten', 'etl', 'full'],
) as dag:
    start = DummyOperator(task_id='start')
    extract_spaces_task = PythonOperator(
        task_id='extract_spaces',
        python_callable=extract_spaces,
        provide_context=True
    )
    save_spaces_task = PythonOperator(
        task_id='save_spaces',
        python_callable=save_spaces,
        provide_context=True
    )
    extract_boards_task = PythonOperator(
        task_id='extract_boards',
        python_callable=extract_boards,
        provide_context=True
    )
    save_boards_task = PythonOperator(
        task_id='save_boards',
        python_callable=save_boards,
        provide_context=True
    )
    extract_users_task = PythonOperator(
        task_id='extract_users',
        python_callable=extract_users,
        provide_context=True
    )
    save_users_task = PythonOperator(
        task_id='save_users',
        python_callable=save_users,
        provide_context=True
    )
    end = DummyOperator(task_id='end')
    
    start >> extract_spaces_task >> save_spaces_task
    save_spaces_task >> extract_boards_task >> save_boards_task
    save_spaces_task >> extract_users_task >> save_users_task
    [save_boards_task, save_users_task] >> end
