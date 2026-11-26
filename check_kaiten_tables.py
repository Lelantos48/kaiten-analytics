"""
Проверка структуры таблиц Kaiten
"""

import os
import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv

load_dotenv()

print("=" * 70)
print("🔍 ПРОВЕРКА ТАБЛИЦ KAITEN")
print("=" * 70)

try:
    conn = psycopg2.connect(
        host=os.getenv('POSTGRES_HOST', 'localhost'),
        port=os.getenv('POSTGRES_PORT', '5432'),
        database=os.getenv('POSTGRES_DB', 'shared_meta'),
        user=os.getenv('POSTGRES_USER', 'admin'),
        password=os.getenv('POSTGRES_PASSWORD', 'admin123')
    )
    
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    
    # Список таблиц Kaiten
    kaiten_tables = ['kaiten_spaces', 'kaiten_boards', 'kaiten_columns', 'kaiten_cards', 'kaiten_users']
    
    for table_name in kaiten_tables:
        print(f"\n📊 Таблица: {table_name}")
        print("-" * 70)
        
        # Проверяем существование таблицы
        cursor.execute("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_schema = 'public' 
                AND table_name = %s
            );
        """, (table_name,))
        
        exists = cursor.fetchone()['exists']
        
        if not exists:
            print(f"❌ Таблица {table_name} НЕ СУЩЕСТВУЕТ!")
            continue
        
        # Получаем структуру
        cursor.execute("""
            SELECT 
                column_name,
                data_type,
                is_nullable,
                column_default
            FROM information_schema.columns
            WHERE table_schema = 'public' 
              AND table_name = %s
            ORDER BY ordinal_position;
        """, (table_name,))
        
        columns = cursor.fetchall()
        
        if not columns:
            print("⚠️ Таблица пуста (нет колонок)")
            continue
        
        print(f"Колонок: {len(columns)}")
        for col in columns:
            null = 'NULL' if col['is_nullable'] == 'YES' else 'NOT NULL'
            default = f" DEFAULT {col['column_default']}" if col['column_default'] else ''
            print(f"  {col['column_name']:<30} {col['data_type']:<20} {null:<10}{default}")
        
        # Проверяем количество записей
        cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
        count = cursor.fetchone()['count']
        print(f"\n📝 Записей: {count}")
        
        # Первичные ключи
        cursor.execute("""
            SELECT 
                kcu.column_name
            FROM information_schema.table_constraints tc
            JOIN information_schema.key_column_usage kcu 
                ON tc.constraint_name = kcu.constraint_name
            WHERE tc.constraint_type = 'PRIMARY KEY'
              AND tc.table_name = %s;
        """, (table_name,))
        
        pk = cursor.fetchall()
        if pk:
            pk_cols = ', '.join([p['column_name'] for p in pk])
            print(f"🔑 PRIMARY KEY: {pk_cols}")
        
        # Внешние ключи
        cursor.execute("""
            SELECT 
                kcu.column_name,
                ccu.table_name AS foreign_table_name,
                ccu.column_name AS foreign_column_name
            FROM information_schema.table_constraints tc
            JOIN information_schema.key_column_usage kcu 
                ON tc.constraint_name = kcu.constraint_name
            JOIN information_schema.constraint_column_usage ccu 
                ON ccu.constraint_name = tc.constraint_name
            WHERE tc.constraint_type = 'FOREIGN KEY'
              AND tc.table_name = %s;
        """, (table_name,))
        
        fks = cursor.fetchall()
        if fks:
            for fk in fks:
                print(f"🔗 FOREIGN KEY: {fk['column_name']} -> {fk['foreign_table_name']}.{fk['foreign_column_name']}")
    
    conn.close()
    
    print("\n" + "=" * 70)
    print("✅ ПРОВЕРКА ЗАВЕРШЕНА")
    print("=" * 70)
    
except Exception as e:
    print(f"\n❌ Ошибка: {e}")
    import traceback
    traceback.print_exc()