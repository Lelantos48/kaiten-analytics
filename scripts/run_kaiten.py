"""
Запуск теста Kaiten API
"""

import os
import sys
import logging

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# Добавляем путь к проекту
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("=" * 70)
print("🚀 ЗАПУСК ТЕСТА KAITEN API")
print("=" * 70)

try:
    from src.connectors.kaiten_api import KaitenAPIClient
    
    print("\n✅ Модуль импортирован успешно")
    
    # Создаем клиент
    print("\n📡 Создание клиента...")
    client = KaitenAPIClient()
    print("✅ Клиент создан")
    
    # Получаем пространства
    print("\n📋 Получение пространств...")
    spaces = client.get_spaces()
    print(f"✅ Найдено пространств: {len(spaces)}")
    
    for space in spaces[:5]:
        print(f"   - {space.get('title', 'Без названия')} (ID: {space.get('id')})")
        boards = space.get('boards', [])
        if boards:
            print(f"     📋 Досок: {len(boards)}")
            for board in boards[:2]:
                print(f"        - {board.get('title', 'Без названия')} (ID: {board.get('id')})")
    
    # Получаем карточки
    if spaces:
        first_space_id = spaces[0].get('id')
        print(f"\n📋 Получение карточек из пространства {first_space_id}...")
        cards = client.get_cards(space_id=first_space_id, limit=5)
        print(f"✅ Найдено карточек: {len(cards)}")
        
        for card in cards[:3]:
            print(f"   - {card.get('title', 'Без названия')} (ID: {card.get('id')})")
    
    print("\n" + "=" * 70)
    print("✅ ТЕСТ ЗАВЕРШЕН УСПЕШНО!")
    print("=" * 70)
    
except ImportError as e:
    print(f"\n❌ Ошибка импорта: {e}")
    print("Проверьте, что файл src/connectors/kaiten_api.py существует")
    
except Exception as e:
    print(f"\n❌ Ошибка: {e}")
    import traceback
    traceback.print_exc()