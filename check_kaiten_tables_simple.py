"""
Проверка таблиц Kaiten в обеих схемах
"""

import os
import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv

load_dotenv()

print("=" * 70)
print("🔍 ПРОВЕРКА ТАБЛИЦ KAITEN (ВСЕ СХЕМЫ)")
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
    
    # Проверяем таблицы в схеме public
    cursor.execute("""
        SELECT 
            table_schema,
            table_name
        FROM information_schema.tables
        WHERE table_schema = 'public'
          AND table_name LIKE 'kaiten%'
        ORDER BY table_name;
    """)
    
    public_tables = cursor.fetchall()
    
    # Проверяем таблицы в схеме Kaiten
    cursor.execute("""
        SELECT 
            table_schema,
            table_name
        FROM information_schema.tables
        WHERE table_schema = 'Kaiten'
        ORDER BY table_name;
    """)
    
    kaiten_tables = cursor.fetchall()
    
    print(f"\n📊 Таблицы в схеме 'public': {len(public_tables)}")
    for table in public_tables:
        print(f"  - {table['table_schema']}.{table['table_name']}")
    
    print(f"\n📊 Таблицы в схеме 'Kaiten': {len(kaiten_tables)}")
    for table in kaiten_tables:
        print(f"  - {table['table_schema']}.{table['table_name']}")
    
    # Проверяем данные в схеме Kaiten
    print("\n" + "=" * 70)
    print("📊 ДАННЫЕ В СХЕМЕ 'Kaiten'")
    print("=" * 70)
    
    for table in kaiten_tables:
        schema = table['table_schema']
        table_name = table['table_name']
        
        try:
            cursor.execute(f'SELECT COUNT(*) FROM "{schema}".{table_name}')
            count = cursor.fetchone()['count']
            print(f"\n📋 {schema}.{table_name}: {count} записей")
            
            if count > 0:
                # Показываем первые 2 записи
                cursor.execute(f'SELECT * FROM "{schema}".{table_name} LIMIT 2')
                rows = cursor.fetchall()
                for row in rows:
                    row_dict = dict(row)
                    preview = {}
                    for key in ['id', 'title', 'name', 'full_name', 'email', 'created_at']:
                        if key in row_dict:
                            value = str(row_dict[key])[:50] if row_dict[key] else None
                            preview[key] = value
                    print(f"    {preview}")
                    
        except Exception as e:
            print(f"\n❌ Ошибка чтения {schema}.{table_name}: {e}")
    
    conn.close()
    
    print("\n" + "=" * 70)
    print("✅ ПРОВЕРКА ЗАВЕРШЕНА")
    print("=" * 70)
    
except Exception as e:
    print(f"\n❌ Ошибка: {e}")
    import traceback
    traceback.print_exc()