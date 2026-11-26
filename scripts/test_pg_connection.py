"""
Простой тест подключения к PostgreSQL
"""

import os
import psycopg2
from dotenv import load_dotenv

load_dotenv()

print("=" * 60)
print("🐘 ТЕСТ ПОДКЛЮЧЕНИЯ К POSTGRESQL")
print("=" * 60)

# Параметры из .env
host = os.getenv('POSTGRES_HOST', 'localhost')
port = os.getenv('POSTGRES_PORT', '5432')
db = os.getenv('POSTGRES_DB', 'postgres')
user = os.getenv('POSTGRES_USER', 'postgres')
password = os.getenv('POSTGRES_PASSWORD', '')

print(f"\n📡 Хост: {host}:{port}")
print(f"📚 База: {db}")
print(f"👤 Пользователь: {user}")
print(f"🔑 Пароль: {'*' * len(password) if password else '(пусто)'}")

try:
    print("\n⏳ Подключение...")
    
    conn = psycopg2.connect(
        host=host,
        port=port,
        database=db,
        user=user,
        password=password,
        connect_timeout=5
    )
    
    print("✅ Подключено к PostgreSQL!")
    
    cursor = conn.cursor()
    cursor.execute("SELECT version();")
    version = cursor.fetchone()
    print(f"\n📋 Версия: {version[0][:100]}...")
    
    # Список таблиц
    cursor.execute("""
        SELECT table_name 
        FROM information_schema.tables 
        WHERE table_schema = 'public'
        ORDER BY table_name;
    """)
    tables = cursor.fetchall()
    
    if tables:
        print(f"\n📋 Существующие таблицы ({len(tables)}):")
        for table in tables:
            print(f"  - {table[0]}")
    else:
        print("\n⚠️ Таблицы не найдены.")
    
    conn.close()
    print("\n✅ Тест завершен успешно")
    
except psycopg2.OperationalError as e:
    print(f"\n❌ Ошибка подключения: {e}")
    print("\n💡 Возможные решения:")
    print("  1. Проверьте, что PostgreSQL запущен")
    print("  2. Проверьте пароль в .env")
    print("  3. Проверьте порт (по умолчанию 5432)")
    print("  4. Попробуйте указать другую БД (например, postgres)")
    print("  5. Проверьте, что пользователь существует")

except Exception as e:
    print(f"\n❌ Ошибка: {e}")
    import traceback
    traceback.print_exc()