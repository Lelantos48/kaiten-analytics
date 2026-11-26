import os
import requests
from dotenv import load_dotenv

load_dotenv()

print("=" * 60)
print("ПРОСТОЙ ТЕСТ Kaiten API")
print("=" * 60)

base_url = os.getenv('KAITEN_BASE_URL')
token = os.getenv('KAITEN_API_TOKEN')

print(f"\n📡 URL: {base_url}")
print(f"🔑 Токен: {token[:10]}...{token[-10:] if token else ''}")

if not base_url or not token:
    print("\n❌ ОШИБКА: Не найдены переменные")
    exit()

headers = {
    'Authorization': f'Bearer {token}',
    'Content-Type': 'application/json',
    'Accept': 'application/json'
}

endpoints = [
    '/api/v1/spaces',
    '/api/v1/cards',
    '/api/v1/users',
]

print("\n🔄 Тестирование эндпоинтов:\n")

for endpoint in endpoints:
    url = f"{base_url}{endpoint}"
    print(f"  📍 {endpoint}")
    
    try:
        response = requests.get(url, headers=headers, timeout=10)
        print(f"     Статус: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            
            # Проверяем, что data - это словарь
            if isinstance(data, dict):
                # Проверяем разные ключи
                if 'spaces' in data:
                    spaces = data.get('spaces', [])
                    print(f"     ✅ Найдено пространств: {len(spaces)}")
                    if spaces:
                        print(f"     📋 Первое: {spaces[0].get('name', 'Без имени')} (ID: {spaces[0].get('id')})")
                elif 'cards' in data:
                    cards = data.get('cards', [])
                    print(f"     ✅ Найдено карточек: {len(cards)}")
                    if cards:
                        print(f"     📋 Первая: {cards[0].get('title', 'Без названия')} (ID: {cards[0].get('id')})")
                elif 'users' in data:
                    users = data.get('users', [])
                    print(f"     ✅ Найдено пользователей: {len(users)}")
                    if users:
                        print(f"     📋 Первый: {users[0].get('name', users[0].get('email', 'Без имени'))} (ID: {users[0].get('id')})")
                else:
                    print(f"     ✅ Успешно! Ключи: {list(data.keys())}")
            elif isinstance(data, list):
                # Если API вернул список напрямую
                print(f"     ✅ Успешно! Получен список из {len(data)} элементов")
                if data and len(data) > 0:
                    print(f"     📋 Первый элемент: {data[0]}")
            else:
                print(f"     ✅ Успешно! Тип данных: {type(data)}")
                
        elif response.status_code == 401:
            print(f"     ❌ Ошибка авторизации - проверьте токен")
        elif response.status_code == 405:
            print(f"     ⚠️ Метод не разрешен (405)")
        else:
            print(f"     ⚠️ Статус: {response.status_code}")
            print(f"     Ответ: {response.text[:200]}")
            
    except Exception as e:
        print(f"     ❌ Ошибка: {str(e)}")
    
    print()

print("=" * 60)
print("✅ Тест завершен")
print("=" * 60)