"""
Проверка сетевого окружения: PostgreSQL, Airflow, Superset
"""

import os
import socket
import psycopg2
import requests
from dotenv import load_dotenv

load_dotenv()

print("=" * 70)
print("🌐 ПРОВЕРКА СЕТЕВОГО ОКРУЖЕНИЯ")
print("=" * 70)

# ============================================================
# 1. ПРОВЕРКА POSTGRESQL
# ============================================================
print("\n📡 1. ПРОВЕРКА POSTGRESQL")
print("-" * 50)

host = os.getenv('POSTGRES_HOST', 'localhost')
port = os.getenv('POSTGRES_PORT', '5432')
database = os.getenv('POSTGRES_DB', 'shared_meta')
user = os.getenv('POSTGRES_USER', 'admin')
password = os.getenv('POSTGRES_PASSWORD', 'admin123')

print(f"   Хост: {host}")
print(f"   Порт: {port}")
print(f"   База: {database}")

# Проверка доступности порта
try:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(2)
    result = sock.connect_ex((host, int(port)))
    sock.close()
    
    if result == 0:
        print(f"   ✅ Порт {port} доступен")
    else:
        print(f"   ❌ Порт {port} НЕ доступен (код: {result})")
except Exception as e:
    print(f"   ❌ Ошибка проверки порта: {e}")

# Проверка подключения к БД
try:
    conn = psycopg2.connect(
        host=host,
        port=port,
        database=database,
        user=user,
        password=password,
        connect_timeout=5
    )
    cursor = conn.cursor()
    cursor.execute("SELECT version();")
    version = cursor.fetchone()[0]
    print(f"   ✅ PostgreSQL подключен: {version[:50]}...")
    
    # Проверяем схему Kaiten
    cursor.execute("""
        SELECT COUNT(*) FROM information_schema.tables 
        WHERE table_schema = 'Kaiten'
    """)
    count = cursor.fetchone()[0]
    print(f"   ✅ Схема 'Kaiten' содержит {count} таблиц")
    
    # Проверяем данные
    cursor.execute('SELECT COUNT(*) FROM "Kaiten".cards')
    cards_count = cursor.fetchone()[0]
    print(f"   ✅ Карточек в БД: {cards_count}")
    
    conn.close()
    
except Exception as e:
    print(f"   ❌ Ошибка подключения: {e}")

# ============================================================
# 2. ПРОВЕРКА AIRFLOW
# ============================================================
print("\n📡 2. ПРОВЕРКА AIRFLOW")
print("-" * 50)

airflow_url = "http://localhost:8080"
print(f"   URL: {airflow_url}")

try:
    response = requests.get(airflow_url, timeout=5)
    if response.status_code == 200:
        print(f"   ✅ Airflow доступен (статус: {response.status_code})")
    else:
        print(f"   ⚠️ Airflow ответил с кодом: {response.status_code}")
except requests.exceptions.ConnectionError:
    print(f"   ❌ Airflow НЕ доступен (порт 8080)")
except requests.exceptions.Timeout:
    print(f"   ❌ Таймаут при подключении к Airflow")
except Exception as e:
    print(f"   ❌ Ошибка: {e}")

# Проверка через Docker
try:
    import docker
    client = docker.from_env()
    containers = client.containers.list(filters={"name": "airflow"})
    if containers:
        print(f"   ✅ Найдены контейнеры Airflow:")
        for c in containers:
            status = c.status
            name = c.name
            print(f"      - {name} ({status})")
    else:
        print(f"   ⚠️ Контейнеры Airflow не найдены в Docker")
except:
    pass

# ============================================================
# 3. ПРОВЕРКА SUPERSET
# ============================================================
print("\n📡 3. ПРОВЕРКА SUPERSET")
print("-" * 50)

superset_url = "http://localhost:8088"
print(f"   URL: {superset_url}")

try:
    response = requests.get(superset_url, timeout=5)
    if response.status_code == 200:
        print(f"   ✅ Superset доступен (статус: {response.status_code})")
    else:
        print(f"   ⚠️ Superset ответил с кодом: {response.status_code}")
except requests.exceptions.ConnectionError:
    print(f"   ❌ Superset НЕ доступен (порт 8088)")
except requests.exceptions.Timeout:
    print(f"   ❌ Таймаут при подключении к Superset")
except Exception as e:
    print(f"   ❌ Ошибка: {e}")

# ============================================================
# 4. ПРОВЕРКА DOCKER-КОНТЕЙНЕРОВ
# ============================================================
print("\n📡 4. ПРОВЕРКА DOCKER-КОНТЕЙНЕРОВ")
print("-" * 50)

try:
    import docker
    client = docker.from_env()
    containers = client.containers.list()
    
    if containers:
        print(f"   Найдено контейнеров: {len(containers)}")
        
        # Ищем контейнеры с PostgreSQL, Airflow, Superset
        for c in containers:
            name = c.name
            image = c.image.tags[0] if c.image.tags else "unknown"
            status = c.status
            
            # Определяем тип контейнера
            container_type = "неизвестно"
            if "postgres" in name.lower() or "postgres" in image.lower():
                container_type = "🐘 PostgreSQL"
            elif "airflow" in name.lower() or "airflow" in image.lower():
                container_type = "🌐 Airflow"
            elif "superset" in name.lower() or "superset" in image.lower():
                container_type = "📊 Superset"
            
            if container_type != "неизвестно":
                print(f"   ✅ {container_type}: {name} ({status})")
            else:
                print(f"   ℹ️  {name} ({status}) - {image}")
    else:
        print(f"   ⚠️ Нет запущенных Docker-контейнеров")
        
except ImportError:
    print(f"   ⚠️ Docker Python SDK не установлен")
    print(f"   Установите: pip install docker")
except Exception as e:
    print(f"   ❌ Ошибка: {e}")

# ============================================================
# 5. ПРОВЕРКА ОБЩЕЙ СЕТИ
# ============================================================
print("\n📡 5. ПРОВЕРКА ОБЩЕЙ СЕТИ DOCKER")
print("-" * 50)

try:
    import docker
    client = docker.from_env()
    
    # Проверяем сети
    networks = client.networks.list()
    print(f"   Docker сетей: {len(networks)}")
    
    for network in networks:
        name = network.name
        containers = network.containers
        if containers:
            print(f"\n   📁 Сеть: {name}")
            for container in containers:
                print(f"      - {container.name} ({container.status})")
                
except Exception as e:
    print(f"   ❌ Ошибка проверки сетей: {e}")

# ============================================================
# 6. ИТОГИ
# ============================================================
print("\n" + "=" * 70)
print("📊 ИТОГОВЫЙ ОТЧЕТ")
print("=" * 70)

print("\n📌 Для корректной работы необходимо:")
print("   1. PostgreSQL должен быть запущен и доступен")
print("   2. Airflow должен быть запущен на порту 8080")
print("   3. Superset должен быть запущен на порту 8088")
print("   4. Все контейнеры должны быть в одной Docker-сети")

print("\n💡 Если сервисы не доступны, запустите:")
print("   docker-compose up -d")

print("\n" + "=" * 70)