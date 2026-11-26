"""
Проверка структуры таблиц в PostgreSQL
"""

import os
import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv

load_dotenv()

print("=" * 70)
print("🔍 ПРОВЕРКА СТРУКТУРЫ ТАБЛИЦ")
print("=" * 70)

try:
    # Подключение к БД
    conn = psycopg2.connect(
        host=os.getenv('POSTGRES_HOST', 'localhost'),
        port=os.getenv('POSTGRES_PORT', '5432'),
        database=os.getenv('POSTGRES_DB', 'shared_meta'),
        user=os.getenv('POSTGRES_USER', 'admin'),
        password=os.getenv('POSTGRES_PASSWORD', 'admin123')
    )
    
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    
    # Получаем список всех таблиц
    cursor.execute("""
        SELECT 
            table_name,
            (SELECT COUNT(*) FROM information_schema.columns 
             WHERE table_name = t.table_name) as column_count
        FROM information_schema.tables t
        WHERE table_schema = 'public'
        ORDER BY table_name;
    """)
    
    tables = cursor.fetchall()
    
    if not tables:
        print("\n❌ Таблицы не найдены!")
        print("Сначала создайте таблицы.")
        conn.close()
        exit()
    
    print(f"\n📋 Найдено таблиц: {len(tables)}\n")
    
    # Для каждой таблицы показываем структуру
    for table in tables:
        table_name = table['table_name']
        column_count = table['column_count']
        
        print(f"📊 Таблица: {table_name} ({column_count} колонок)")
        print("-" * 70)
        
        # Получаем колонки таблицы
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
        
        for col in columns:
            null = 'NULL' if col['is_nullable'] == 'YES' else 'NOT NULL'
            default = f" DEFAULT {col['column_default']}" if col['column_default'] else ''
            print(f"  {col['column_name']:<30} {col['data_type']:<20} {null:<10}{default}")
        
        # Проверяем первичные ключи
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
            print(f"\n  🔑 PRIMARY KEY: {pk_cols}")
        
        # Проверяем внешние ключи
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
                print(f"  🔗 FOREIGN KEY: {fk['column_name']} -> {fk['foreign_table_name']}.{fk['foreign_column_name']}")
        
        # Проверяем индексы
        cursor.execute("""
            SELECT 
                indexname,
                indexdef
            FROM pg_indexes
            WHERE tablename = %s
              AND indexname NOT LIKE '%.pkey';
        """, (table_name,))
        
        indexes = cursor.fetchall()
        if indexes:
            print(f"\n  📌 Индексы:")
            for idx in indexes:
                print(f"    - {idx['indexname']}")
        
        print("\n" + "=" * 70 + "\n")
    
    # Проверяем количество записей в таблицах
    print("\n📊 КОЛИЧЕСТВО ЗАПИСЕЙ:")
    print("-" * 70)
    
    for table in tables:
        table_name = table['table_name']
        cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
        count = cursor.fetchone()['count']
        print(f"  {table_name}: {count} записей")
    
    conn.close()
    
    print("\n✅ Проверка завершена")
    
except Exception as e:
    print(f"\n❌ Ошибка: {e}")
    import traceback
    traceback.print_exc()