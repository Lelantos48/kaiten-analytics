#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Расширенное тестирование Kaiten API
Исследует все возможные варианты подключения
"""

import os
import sys
import json
import requests
from urllib.parse import urljoin
from dotenv import load_dotenv

# Загружаем переменные
load_dotenv()

class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    RESET = '\033[0m'
    BOLD = '\033[1m'

def print_success(text): print(f"{Colors.GREEN}✅ {text}{Colors.RESET}")
def print_error(text): print(f"{Colors.RED}❌ {text}{Colors.RESET}")
def print_warning(text): print(f"{Colors.YELLOW}⚠️  {text}{Colors.RESET}")
def print_info(text): print(f"{Colors.CYAN}ℹ️  {text}{Colors.RESET}")
def print_header(text): 
    print("\n" + "=" * 70)
    print(f"  {text}")
    print("=" * 70)

def test_kaiten_advanced():
    """Расширенное тестирование Kaiten API"""
    print_header("РАСШИРЕННОЕ ТЕСТИРОВАНИЕ KAITEN API")
    
    base_url = os.getenv('KAITEN_BASE_URL')
    token = os.getenv('KAITEN_API_TOKEN')
    
    if not base_url or not token:
        print_error("Не указаны KAITEN_BASE_URL или KAITEN_API_TOKEN")
        return False
    
    print_info(f"Базовый URL: {base_url}")
    print_info(f"Токен: {token[:15]}...{token[-15:] if len(token) > 30 else '***'}")
    
    # Проверяем формат URL
    base_url = base_url.rstrip('/')
    print_info(f"Очищенный URL: {base_url}")
    
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json',
        'Accept': 'application/json',
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    }
    
    # ============================================
    # 1. ТЕСТИРУЕМ РАЗЛИЧНЫЕ КОМБИНАЦИИ ЭНДПОИНТОВ
    # ============================================
    print_header("ТЕСТИРОВАНИЕ ЭНДПОИНТОВ")
    
    # Полный список возможных путей
    endpoints = [
        # Стандартные
        '/api/v1/boards',
        '/api/v2/boards',
        '/api/boards',
        '/api/board',
        '/api/v1/board',
        '/api/v1/spaces',
        '/api/spaces',
        '/api/v1/cards',
        '/api/cards',
        '/api/v1/users',
        '/api/users',
        '/api/v1/me',
        '/api/me',
        '/api/auth/me',
        
        # Альтернативные с версией
        '/api/rest/v1/boards',
        '/api/rest/v2/boards',
        '/api/public/v1/boards',
        '/api/internal/v1/boards',
        
        # Без префикса api
        '/rest/v1/boards',
        '/rest/boards',
        '/v1/boards',
        '/boards',
        
        # Документация
        '/api/docs',
        '/api/documentation',
        '/docs',
        '/swagger',
        '/api/swagger',
        '/api/v1/docs',
        '/api/v1/swagger',
        
        # Корневые
        '/',
        '/api',
        '/api/v1',
        '/api/v2',
    ]
    
    working_endpoints = []
    
    for endpoint in endpoints:
        url = urljoin(base_url, endpoint)
        
        try:
            response = requests.get(url, headers=headers, timeout=10, allow_redirects=True)
            status = response.status_code
            
            if status == 200:
                print_success(f"✅ {endpoint} -> 200 OK")
                try:
                    data = response.json()
                    if isinstance(data, dict):
                        keys = list(data.keys())
                        print_info(f"   Ключи: {keys[:5]}")
                        if 'boards' in data:
                            print_success(f"   Найдено досок: {len(data['boards'])}")
                            working_endpoints.append({'path': endpoint, 'type': 'boards', 'data': data})
                        elif 'spaces' in data:
                            print_success(f"   Найдено пространств: {len(data['spaces'])}")
                            working_endpoints.append({'path': endpoint, 'type': 'spaces', 'data': data})
                except:
                    pass
                print()
            elif status == 405:
                # Попробуем POST для GET-эндпоинтов
                try:
                    response_post = requests.post(url, headers=headers, json={}, timeout=10)
                    if response_post.status_code == 200:
                        print_success(f"✅ {endpoint} -> {status} (POST работает!)")
                        try:
                            data = response_post.json()
                            if 'boards' in data:
                                print_success(f"   Найдено досок: {len(data['boards'])}")
                                working_endpoints.append({'path': endpoint, 'type': 'boards', 'data': data})
                        except:
                            pass
                        print()
                    else:
                        print_warning(f"⚠️  {endpoint} -> {status} (GET) / {response_post.status_code} (POST)")
                except:
                    print_warning(f"⚠️  {endpoint} -> {status}")
            else:
                # Для других статусов просто показываем
                if status not in [404, 403]:
                    print_info(f"🔍 {endpoint} -> {status}")
                    
        except requests.exceptions.ConnectionError:
            print_error(f"❌ {endpoint} -> Ошибка подключения")
        except requests.exceptions.Timeout:
            print_warning(f"⚠️  {endpoint} -> Таймаут")
        except Exception as e:
            print_warning(f"⚠️  {endpoint} -> {str(e)[:50]}")
    
    # ============================================
    # 2. АНАЛИЗ НАЙДЕННЫХ ЭНДПОИНТОВ
    # ============================================
    print_header("РЕЗУЛЬТАТЫ АНАЛИЗА")
    
    if working_endpoints:
        print_success(f"Найдено {len(working_endpoints)} работающих эндпоинтов:")
        for ep in working_endpoints:
            print(f"  ✅ {ep['path']} -> {ep['type']}")
        
        # Берем первый рабочий эндпоинт и показываем пример данных
        first_ep = working_endpoints[0]
        print_header("ПРИМЕР ДАННЫХ")
        print_info(f"Эндпоинт: {first_ep['path']}")
        print_info(f"Тип: {first_ep['type']}")
        
        data = first_ep['data']
        if isinstance(data, dict):
            if 'boards' in data and data['boards']:
                board = data['boards'][0]
                print("\n📋 Пример структуры доски:")
                for key in ['id', 'name', 'title', 'created_at', 'updated_at']:
                    if key in board:
                        print(f"  {key}: {board[key]}")
        
        return True
    else:
        # ============================================
        # 3. ЕСЛИ НИ ОДИН НЕ РАБОТАЕТ - ПРОВЕРЯЕМ БАЗОВЫЙ ДОСТУП
        # ============================================
        print_header("ПРОВЕРКА БАЗОВОГО ДОСТУПА")
        
        # Проверяем доступность сервера
        try:
            response = requests.get(base_url, timeout=10, verify=False)
            print_info(f"Доступность сервера: {response.status_code}")
            print_info(f"Заголовки: {dict(response.headers)}")
            
            # Проверяем, есть ли указание на API в заголовках
            if 'X-API-Version' in response.headers:
                print_success(f"Версия API: {response.headers['X-API-Version']}")
            if 'API-Version' in response.headers:
                print_success(f"Версия API: {response.headers['API-Version']}")
                
        except:
            print_error("Сервер недоступен")
        
        # ============================================
        # 4. ПРОВЕРКА ЧЕРЕЗ HEADER
        # ============================================
        print_header("ПРОВЕРКА ДОСТУПНЫХ МЕТОДОВ")
        
        # Используем OPTIONS для определения доступных методов
        test_url = urljoin(base_url, '/api/v1/boards')
        try:
            response = requests.options(test_url, headers=headers, timeout=10)
            if 'Allow' in response.headers:
                print_success(f"Доступные методы для /api/v1/boards: {response.headers['Allow']}")
            if 'Access-Control-Allow-Methods' in response.headers:
                print_success(f"CORS методы: {response.headers['Access-Control-Allow-Methods']}")
        except:
            pass
        
        # ============================================
        # 5. РЕКОМЕНДАЦИИ
        # ============================================
        print_header("РЕКОМЕНДАЦИИ ПО ИСПРАВЛЕНИЮ")
        
        print_info("Попробуйте следующие действия:")
        print("  1. Проверьте документацию API:")
        print(f"     {base_url}/api/docs")
        print(f"     {base_url}/swagger")
        print("  2. Проверьте настройки Kaiten:")
        print("     Настройки → Интеграции → API")
        print("  3. Создайте новый токен с правами:")
        print("     - Права на чтение досок")
        print("     - Права на чтение карточек")
        print("  4. Проверьте, что используете правильный токен")
        print("  5. Убедитесь, что API включено")
        print("  6. Попробуйте через Postman:")
        print(f"     URL: {base_url}/api/v1/boards")
        print("     Header: Authorization: Bearer [ваш_токен]")
        
        return False

def main():
    print("\n" + "🔍" * 35)
    print("   РАСШИРЕННАЯ ДИАГНОСТИКА KAITEN API")
    print("🔍" * 35 + "\n")
    
    result = test_kaiten_advanced()
    
    print("\n" + "=" * 70)
    if result:
        print_success("🎉 Найдены рабочие эндпоинты!")
        print_info("Используйте найденные эндпоинты в коде проекта")
    else:
        print_warning("⚠️  Не найдено рабочих эндпоинтов")
        print_info("Свяжитесь с администратором Kaiten для получения")
        print_info("правильного URL API и токена")
    print("=" * 70 + "\n")

if __name__ == "__main__":
    main()