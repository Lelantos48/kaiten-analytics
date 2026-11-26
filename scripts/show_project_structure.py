#!/usr/bin/env python3
"""
Скрипт для анализа структуры проекта ETL для Kaiten Analytics
Адаптирован для Windows (без эмодзи)
"""

import os
import sys
from pathlib import Path
import json
from datetime import datetime
import subprocess

class ProjectStructureAnalyzer:
    def __init__(self, root_path='.'):
        self.root_path = Path(root_path).resolve()
        self.output_file = self.root_path / 'project_structure.txt'
        self.exclude_dirs = {
            '__pycache__', '.git', '.idea', '.vscode', 
            'venv', 'env', '.venv', 'node_modules',
            '.pytest_cache', '.mypy_cache', '.tox',
            'logs', 'tmp', 'temp', 'dist', 'build',
            '*.egg-info', '.airflow', 'data', 'backup'
        }
        self.exclude_files = {
            '.DS_Store', '*.pyc', '*.pyo', '*.pyd',
            '*.so', '*.dll', '*.dylib', '*.log',
            '*.tmp', '*.temp', '*.cache', 'project_structure.txt'
        }
        self.include_extensions = {
            '.py', '.sql', '.yaml', '.yml', '.json',
            '.txt', '.md', '.sh', '.bash', '.zsh',
            '.conf', '.cfg', '.ini', '.env', '.dockerfile',
            '.css', '.html', '.js', '.ts', '.jsx', '.tsx'
        }

    def should_exclude_dir(self, dir_path: Path) -> bool:
        """Проверяет, нужно ли исключить директорию"""
        if dir_path.name in self.exclude_dirs:
            return True
        
        for pattern in self.exclude_dirs:
            if pattern.startswith('*') and dir_path.name.endswith(pattern[1:]):
                return True
            if pattern.endswith('*') and dir_path.name.startswith(pattern[:-1]):
                return True
        
        return False

    def should_exclude_file(self, file_path: Path) -> bool:
        """Проверяет, нужно ли исключить файл"""
        if file_path.name in self.exclude_files:
            return True
        
        for pattern in self.exclude_files:
            if pattern.startswith('*') and file_path.suffix == pattern[1:]:
                return True
        
        return False

    def should_include_file(self, file_path: Path) -> bool:
        """Проверяет, нужно ли включить файл для показа содержимого"""
        if not file_path.suffix:
            return True
        return file_path.suffix in self.include_extensions

    def get_tree_structure(self, path: Path, prefix: str = '', is_last: bool = True) -> str:
        """Рекурсивно строит дерево директорий"""
        lines = []
        
        if path == self.root_path:
            lines.append(f"[DIR] {path.name}/")
        else:
            connector = "`-- " if is_last else "+-- "
            if path.is_dir():
                lines.append(f"{prefix}{connector}[DIR] {path.name}/")
            else:
                size = path.stat().st_size
                size_str = self.format_size(size)
                lines.append(f"{prefix}{connector}[FILE] {path.name} ({size_str})")
        
        if path.is_dir():
            items = sorted(path.iterdir(), key=lambda x: (not x.is_dir(), x.name))
            filtered_items = []
            
            for item in items:
                if item.is_dir() and self.should_exclude_dir(item):
                    continue
                if item.is_file() and self.should_exclude_file(item):
                    continue
                filtered_items.append(item)
            
            for i, item in enumerate(filtered_items):
                is_last_item = (i == len(filtered_items) - 1)
                new_prefix = prefix + ("    " if is_last else "|   ")
                lines.append(self.get_tree_structure(item, new_prefix, is_last_item))
        
        return '\n'.join(lines)

    def format_size(self, size: int) -> str:
        """Форматирует размер файла"""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024.0:
                return f"{size:.1f} {unit}"
            size /= 1024.0
        return f"{size:.1f} TB"

    def get_file_content(self, file_path: Path, max_lines: int = 50) -> str:
        """Получает содержимое файла (первые N строк)"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
                
            if len(lines) > max_lines:
                preview = ''.join(lines[:max_lines])
                return preview + f"\n... (показано {max_lines} из {len(lines)} строк)"
            else:
                return ''.join(lines)
        except UnicodeDecodeError:
            return "WARNING: Binary file (cannot read)"
        except Exception as e:
            return f"ERROR: {str(e)}"

    def analyze_project(self):
        """Основной метод анализа проекта"""
        print(f"\n[INFO] Analyzing project: {self.root_path}")
        print("="*60)
        
        result = []
        result.append("="*80)
        result.append("PROJECT STRUCTURE: KAITEN ANALYTICS ETL")
        result.append(f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        result.append(f"Root: {self.root_path}")
        result.append("="*80)
        result.append("")
        
        # 1. Дерево проекта
        result.append("PROJECT TREE")
        result.append("-"*40)
        tree = self.get_tree_structure(self.root_path)
        result.append(tree)
        result.append("")
        
        # 2. Ключевые файлы с содержимым
        result.append("KEY FILES CONTENT")
        result.append("-"*40)
        
        # Находим все .py и .sql файлы
        py_files = list(self.root_path.rglob('*.py'))
        sql_files = list(self.root_path.rglob('*.sql'))
        config_files = list(self.root_path.rglob('*.yml')) + list(self.root_path.rglob('*.yaml'))
        
        all_files = []
        for file_path in py_files + sql_files + config_files:
            if not self.should_exclude_file(file_path):
                all_files.append(file_path)
        
        # Добавляем важные файлы
        important_files = [
            'docker-compose.yml',
            'Dockerfile',
            'requirements.txt',
            '.env',
            'kaiten_etl.py',
            'kaiten_location_history_dag.py',
            'create_tables.sql',
            'README.md'
        ]
        
        for fname in important_files:
            file_path = self.root_path / fname
            if file_path.exists() and file_path not in all_files:
                all_files.append(file_path)
        
        all_files = sorted(set(all_files), key=lambda x: x.name)
        
        for file_path in all_files:
            if not file_path.exists():
                continue
                
            rel_path = file_path.relative_to(self.root_path)
            result.append(f"\n[FILE] {rel_path}")
            result.append("-"*40)
            
            content = self.get_file_content(file_path)
            result.append(content)
            result.append("")
        
        # 3. Статистика проекта
        result.append("PROJECT STATISTICS")
        result.append("-"*40)
        
        total_files = 0
        total_size = 0
        file_types = {}
        
        for root, dirs, files in os.walk(self.root_path):
            dirs[:] = [d for d in dirs if d not in self.exclude_dirs]
            
            for file in files:
                file_path = Path(root) / file
                if self.should_exclude_file(file_path):
                    continue
                    
                total_files += 1
                try:
                    size = file_path.stat().st_size
                    total_size += size
                except:
                    pass
                
                ext = file_path.suffix or 'no_ext'
                file_types[ext] = file_types.get(ext, 0) + 1
        
        result.append(f"Total files: {total_files}")
        result.append(f"Total size: {self.format_size(total_size)}")
        result.append(f"File types:")
        for ext, count in sorted(file_types.items(), key=lambda x: x[1], reverse=True):
            result.append(f"   - {ext}: {count}")
        
        # 4. Информация о Docker контейнерах
        result.append("")
        result.append("DOCKER CONTAINERS")
        result.append("-"*40)
        try:
            output = subprocess.check_output(['docker', 'ps', '--format', 'table {{.Names}}\t{{.Status}}\t{{.Ports}}'], 
                                           text=True, shell=True)
            result.append(output)
        except:
            result.append("WARNING: Cannot get Docker info")
        
        # 5. Переменные окружения (без значений)
        result.append("")
        result.append("ENVIRONMENT VARIABLES")
        result.append("-"*40)
        env_file = self.root_path / '.env'
        if env_file.exists():
            with open(env_file, 'r', encoding='utf-8') as f:
                for line in f:
                    if '=' in line and not line.startswith('#'):
                        key = line.split('=')[0].strip()
                        result.append(f"   - {key}=***")
        else:
            result.append("   .env file not found")
        
        result.append("")
        result.append("="*80)
        result.append("ANALYSIS COMPLETE")
        result.append("="*80)
        
        # Сохраняем результат
        output_text = '\n'.join(result)
        
        # Пробуем разные кодировки для записи
        try:
            with open(self.output_file, 'w', encoding='utf-8') as f:
                f.write(output_text)
        except:
            with open(self.output_file, 'w', encoding='cp1251') as f:
                f.write(output_text)
        
        print(f"\n[OK] Result saved to: {self.output_file}")
        print(f"Size: {self.format_size(len(output_text.encode('utf-8')))}")
        
        # Выводим первые 50 строк в консоль
        print("\nPREVIEW (first 50 lines):")
        print("-"*60)
        preview_lines = output_text.split('\n')[:50]
        for line in preview_lines:
            # Убираем непечатаемые символы для консоли Windows
            clean_line = line.encode('ascii', errors='ignore').decode('ascii')
            print(clean_line)
        print("...")
        print("-"*60)

def main():
    """Основная функция"""
    root_path = sys.argv[1] if len(sys.argv) > 1 else '.'
    
    if not os.path.exists(root_path):
        print(f"ERROR: Path does not exist: {root_path}")
        sys.exit(1)
    
    analyzer = ProjectStructureAnalyzer(root_path)
    analyzer.analyze_project()
    
    print(f"\n[INFO] To see full report, open: {analyzer.output_file}")

if __name__ == "__main__":
    main()