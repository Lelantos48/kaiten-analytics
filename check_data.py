"""
Проверка данных в таблицах Kaiten
"""

import os
import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv

load_dotenv()

print("=" * 70)
print("🔍 ПРОВЕРКА ДАННЫХ В ТАБЛИЦАХ KAITEN")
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
    
    # Проверяем таблицы в схеме Kaiten
    tables = ['spaces', 'boards', 'cards', 'users']
    
    print("\n📊 КОЛИЧЕСТВО ЗАПИСЕЙ:")
    print("-" * 50)
    
    for table in tables:
        try:
            cursor.execute(f'SELECT COUNT(*) FROM "Kaiten".{table}')
            count = cursor.fetchone()['count']
            print(f"  {table}: {count} записей")
        except Exception as e:
            print(f"  {table}: ОШИБКА - {e}")
    
    print("\n" + "=" * 70)
    print("📋 ПЕРВЫЕ 3 ЗАПИСИ ИЗ КАЖДОЙ ТАБЛИЦЫ")
    print("=" * 70)
    
    for table in tables:
        try:
            cursor.execute(f'SELECT * FROM "Kaiten".{table} LIMIT 3')
            rows = cursor.fetchall()
            
            print(f"\n📋 {table}:")
            if rows:
                for i, row in enumerate(rows, 1):
                    row_dict = dict(row)
                    # Показываем ключевые поля
                    preview = {}
                    for key in ['id', 'title', 'name', 'full_name', 'email', 'created_at', 'updated_at']:
                        if key in row_dict:
                            value = str(row_dict[key])[:50] if row_dict[key] else None
                            preview[key] = value
                    print(f"  {i}. {preview}")
            else:
                print("  (пусто)")
                
        except Exception as e:
            print(f"  ОШИБКА: {e}")
    
    conn.close()
    
    print("\n" + "=" * 70)
    print("✅ ПРОВЕРКА ЗАВЕРШЕНА")
    print("=" * 70)
    
except Exception as e:
    print(f"\n❌ Ошибка: {e}")
    import traceback
    traceback.print_exc()