"""
Проверка таблиц в схеме Kaiten
"""

import os
import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv

load_dotenv()

print("=" * 70)
print("🔍 ПРОВЕРКА ТАБЛИЦ В СХЕМЕ KAITEN")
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
    
    # Проверяем все схемы
    cursor.execute("""
        SELECT schema_name 
        FROM information_schema.schemata 
        ORDER BY schema_name;
    """)
    schemas = cursor.fetchall()
    
    print("\n📋 Схемы в базе данных:")
    for schema in schemas:
        schema_name = schema['schema_name']
        cursor.execute(f"""
            SELECT COUNT(*) as count 
            FROM information_schema.tables 
            WHERE table_schema = '{schema_name}';
        """)
        count = cursor.fetchone()['count']
        print(f"  - {schema_name} ({count} таблиц)")
    
    # Ищем таблицы Kaiten во всех схемах
    cursor.execute("""
        SELECT 
            table_schema,
            table_name,
            (SELECT COUNT(*) FROM information_schema.columns 
             WHERE table_schema = t.table_schema 
               AND table_name = t.table_name) as column_count
        FROM information_schema.tables t
        WHERE table_name LIKE '%kaiten%' 
           OR table_name LIKE 'kaiten_%'
           OR table_name LIKE 'space%'
           OR table_name LIKE 'board%'
           OR table_name LIKE 'card%'
           OR table_name LIKE 'user%'
        ORDER BY table_schema, table_name;
    """)
    
    tables = cursor.fetchall()
    
    print(f"\n📊 Найдено таблиц, связанных с Kaiten: {len(tables)}")
    
    if not tables:
        print("\n❌ Таблицы Kaiten не найдены!")
        print("Проверьте, в какой схеме вы их создали.")
        print("Возможно, нужно указать схему в запросах: schema_name.table_name")
        conn.close()
        exit()
    
    # Показываем структуру каждой таблицы
    for table in tables:
        schema = table['table_schema']
        table_name = table['table_name']
        column_count = table['column_count']
        
        print(f"\n📊 Таблица: {schema}.{table_name} ({column_count} колонок)")
        print("-" * 70)
        
        cursor.execute("""
            SELECT 
                column_name,
                data_type,
                is_nullable,
                column_default
            FROM information_schema.columns
            WHERE table_schema = %s 
              AND table_name = %s
            ORDER BY ordinal_position;
        """, (schema, table_name))
        
        columns = cursor.fetchall()
        
        for col in columns:
            null = 'NULL' if col['is_nullable'] == 'YES' else 'NOT NULL'
            default = f" DEFAULT {col['column_default']}" if col['column_default'] else ''
            print(f"  {col['column_name']:<30} {col['data_type']:<20} {null:<10}{default}")
        
        # Количество записей
        try:
            cursor.execute(f'SELECT COUNT(*) FROM {schema}."{table_name}"')
            count = cursor.fetchone()['count']
            print(f"\n📝 Записей: {count}")
        except Exception as e:
            print(f"\n⚠️ Ошибка подсчета записей: {e}")
        
        # Индексы
        cursor.execute("""
            SELECT 
                indexname,
                indexdef
            FROM pg_indexes
            WHERE schemaname = %s
              AND tablename = %s
              AND indexname NOT LIKE '%.pkey';
        """, (schema, table_name))
        
        indexes = cursor.fetchall()
        if indexes:
            print(f"\n📌 Индексы:")
            for idx in indexes:
                print(f"    - {idx['indexname']}")
    
    # Проверяем данные
    print("\n" + "=" * 70)
    print("📊 СОДЕРЖИМОЕ ТАБЛИЦ")
    print("=" * 70)
    
    for table in tables:
        schema = table['table_schema']
        table_name = table['table_name']
        
        try:
            cursor.execute(f'SELECT * FROM {schema}."{table_name}" LIMIT 3')
            rows = cursor.fetchall()
            
            if rows:
                print(f"\n📋 {schema}.{table_name} (первые 3 записи):")
                for row in rows:
                    # Показываем только основные поля
                    row_dict = dict(row)
                    preview = {}
                    for key in list(row_dict.keys())[:5]:
                        value = str(row_dict[key])[:50] if row_dict[key] else None
                        preview[key] = value
                    print(f"  {preview}")
            else:
                print(f"\n📋 {schema}.{table_name}: (пусто)")
        except Exception as e:
            print(f"\n⚠️ Не удалось прочитать {schema}.{table_name}: {e}")
    
    conn.close()
    
    print("\n" + "=" * 70)
    print("✅ ПРОВЕРКА ЗАВЕРШЕНА")
    print("=" * 70)
    
except Exception as e:
    print(f"\n❌ Ошибка: {e}")
    import traceback
    traceback.print_exc()