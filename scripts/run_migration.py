"""
Выполнение SQL скрипта для создания таблиц в схеме Kaiten
"""

import os
import sys
import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv

load_dotenv()

print("=" * 70)
print("🔄 СОЗДАНИЕ ТАБЛИЦ В СХЕМЕ KAITEN")
print("=" * 70)

# Параметры подключения
host = os.getenv('POSTGRES_HOST', 'localhost')
port = os.getenv('POSTGRES_PORT', '5432')
database = os.getenv('POSTGRES_DB', 'shared_meta')
user = os.getenv('POSTGRES_USER', 'admin')
password = os.getenv('POSTGRES_PASSWORD', 'admin123')

print(f"\n📡 Подключение к PostgreSQL...")
print(f"   Хост: {host}:{port}")
print(f"   База: {database}")
print(f"   Пользователь: {user}")

try:
    # Подключаемся
    conn = psycopg2.connect(
        host=host,
        port=port,
        database=database,
        user=user,
        password=password
    )
    conn.autocommit = False
    
    cursor = conn.cursor()
    
    print("✅ Подключено успешно!")
    
    # Читаем SQL файл
    sql_file = 'create_kaiten_tables_kaiten_schema.sql'
    
    if not os.path.exists(sql_file):
        print(f"\n❌ Файл {sql_file} не найден!")
        sys.exit(1)
    
    print(f"\n📄 Чтение файла: {sql_file}")
    
    with open(sql_file, 'r', encoding='utf-8') as f:
        sql_content = f.read()
    
    print(f"   Размер: {len(sql_content)} символов")
    
    # Разбиваем на отдельные команды
    # Учитываем, что команды разделены ; и могут содержать комментарии
    commands = []
    current_command = []
    in_comment = False
    
    for line in sql_content.split('\n'):
        line = line.strip()
        
        # Пропускаем пустые строки
        if not line:
            continue
        
        # Пропускаем однострочные комментарии
        if line.startswith('--'):
            continue
        
        # Обрабатываем многострочные комментарии
        if '/*' in line:
            in_comment = True
            continue
        if '*/' in line:
            in_comment = False
            continue
        if in_comment:
            continue
        
        # Добавляем строку к текущей команде
        current_command.append(line)
        
        # Если строка заканчивается на ; - это конец команды
        if line.endswith(';'):
            full_command = ' '.join(current_command)
            # Убираем последнюю ; для выполнения
            full_command = full_command.rstrip(';')
            if full_command:
                commands.append(full_command)
            current_command = []
    
    print(f"\n⏳ Найдено команд: {len(commands)}")
    
    # Выполняем команды
    executed = 0
    errors = []
    
    for i, command in enumerate(commands, 1):
        # Пропускаем пустые команды
        if not command.strip():
            continue
        
        try:
            cursor.execute(command)
            executed += 1
            if i % 5 == 0:
                print(f"   Выполнено {i} из {len(commands)} команд...")
        except Exception as e:
            error_msg = str(e)
            # Игнорируем ошибки "already exists" и "does not exist"
            if 'already exists' in error_msg.lower() or 'does not exist' in error_msg.lower():
                continue
            errors.append(f"Команда {i}: {error_msg[:100]}")
            print(f"   ⚠️ Ошибка в команде {i}: {error_msg[:80]}")
    
    # Фиксируем изменения
    conn.commit()
    
    print(f"\n✅ Выполнено команд: {executed}")
    
    if errors:
        print(f"\n⚠️ Ошибок: {len(errors)}")
        for err in errors[:5]:
            print(f"   - {err}")
    
    # Проверяем созданные таблицы
    print("\n" + "=" * 70)
    print("📊 ПРОВЕРКА СОЗДАННЫХ ТАБЛИЦ")
    print("=" * 70)
    
    cursor.execute("""
        SELECT 
            table_schema,
            table_name
        FROM information_schema.tables
        WHERE table_schema = 'Kaiten'
        ORDER BY table_name;
    """)
    
    tables = cursor.fetchall()
    
    if tables:
        print(f"\n✅ Найдено таблиц в схеме Kaiten: {len(tables)}")
        for table in tables:
            schema = table[0]
            name = table[1]
            # Считаем записи
            try:
                cursor.execute(f'SELECT COUNT(*) FROM "{schema}".{name}')
                count = cursor.fetchone()[0]
                print(f"   - {name} ({count} записей)")
            except:
                print(f"   - {name}")
    else:
        print("\n⚠️ Таблицы не найдены в схеме Kaiten")
        print("Проверьте, что схема существует:")
        cursor.execute("SELECT schema_name FROM information_schema.schemata WHERE schema_name = 'Kaiten'")
        if cursor.fetchone():
            print("   ✅ Схема 'Kaiten' существует")
        else:
            print("   ❌ Схема 'Kaiten' не существует")
    
    conn.close()
    
    print("\n" + "=" * 70)
    print("✅ МИГРАЦИЯ ЗАВЕРШЕНА")
    print("=" * 70)
    
except psycopg2.Error as e:
    print(f"\n❌ Ошибка PostgreSQL: {e}")
    if conn:
        conn.rollback()
        conn.close()
    sys.exit(1)
    
except Exception as e:
    print(f"\n❌ Ошибка: {e}")
    import traceback
    traceback.print_exc()
    if conn:
        conn.rollback()
        conn.close()
    sys.exit(1)