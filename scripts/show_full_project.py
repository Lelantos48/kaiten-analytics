#!/usr/bin/env python3
import os
import sys
from datetime import datetime

EXCLUDE_DIRS = {
    '__pycache__', '.git', '.idea', '.vscode',
    'venv', 'env', '.venv', 'node_modules',
    '.pytest_cache', '.mypy_cache', '.tox',
    'logs', 'tmp', 'temp', 'dist', 'build',
    '*.egg-info', '.airflow', 'data', 'backup',
    'postgres_data', 'superset_data', 'airflow_logs'
}

EXCLUDE_FILES = {
    '.DS_Store', '*.pyc', '*.pyo', '*.pyd',
    '*.so', '*.dll', '*.dylib', '*.log',
    '*.tmp', '*.temp', '*.cache', '.env',
    '*.pid', '*.sock'
}

def should_exclude_dir(dir_path):
    name = os.path.basename(dir_path)
    if name in EXCLUDE_DIRS:
        return True
    for pattern in EXCLUDE_DIRS:
        if pattern.startswith('*') and name.endswith(pattern[1:]):
            return True
        if pattern.endswith('*') and name.startswith(pattern[:-1]):
            return True
    return False

def should_exclude_file(file_path):
    name = os.path.basename(file_path)
    if name in EXCLUDE_FILES:
        return True
    for pattern in EXCLUDE_FILES:
        if pattern.startswith('*') and file_path.endswith(pattern[1:]):
            return True
    return False

def get_file_content(file_path, max_lines=30):
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        if len(lines) > max_lines:
            return ''.join(lines[:max_lines]) + '\n... (showed {} of {} lines)'.format(max_lines, len(lines))
        return ''.join(lines)
    except Exception as e:
        return '[Error: {}]'.format(str(e))

def print_tree(path, prefix='', is_last=True):
    name = os.path.basename(path)
    
    if path == current_root:
        print('[DIR] {}/'.format(name))
    else:
        connector = '`-- ' if is_last else '+-- '
        if os.path.isdir(path):
            print('{}{}[DIR] {}/'.format(prefix, connector, name))
        else:
            size = os.path.getsize(path)
            size_str = '{:.1f} KB'.format(size/1024) if size > 1024 else '{} B'.format(size)
            print('{}{}[FILE] {} ({})'.format(prefix, connector, name, size_str))
    
    if os.path.isdir(path):
        items = []
        for item in os.listdir(path):
            item_path = os.path.join(path, item)
            if os.path.isdir(item_path) and should_exclude_dir(item_path):
                continue
            if os.path.isfile(item_path) and should_exclude_file(item_path):
                continue
            items.append(item_path)
        
        items.sort(key=lambda x: (not os.path.isdir(x), os.path.basename(x)))
        
        for i, item_path in enumerate(items):
            is_last_item = (i == len(items) - 1)
            new_prefix = prefix + ('    ' if is_last else '|   ')
            print_tree(item_path, new_prefix, is_last_item)

def print_file_content(path, max_files=15):
    all_files = []
    important_names = [
        'docker-compose.yml', 'Dockerfile', 'requirements.txt',
        'kaiten_etl_dag.py', 'kaiten_api.py', 'postgres_connector.py',
        'README.md', '.env.example'
    ]
    
    for root, dirs, files in os.walk(path):
        if should_exclude_dir(root):
            continue
        for file in files:
            file_path = os.path.join(root, file)
            if should_exclude_file(file_path):
                continue
            ext = os.path.splitext(file)[1]
            if ext in {'.py', '.sql', '.yml', '.yaml', '.json', '.txt', '.md', '.sh', '.env.example'} or file in important_names:
                all_files.append(file_path)
    
    all_files.sort(key=lambda x: (
        -10 if os.path.basename(x) in important_names else 0,
        x
    ))
    
    shown = 0
    for file_path in all_files:
        if shown >= max_files:
            break
        if not os.path.exists(file_path):
            continue
        
        rel_path = os.path.relpath(file_path, path)
        print('\n' + '='*60)
        print('FILE: {}'.format(rel_path))
        print('='*60)
        print(get_file_content(file_path))
        shown += 1

if __name__ == '__main__':
    root_path = sys.argv[1] if len(sys.argv) > 1 else '.'
    
    if not os.path.exists(root_path):
        print('ERROR: Path does not exist: {}'.format(root_path))
        sys.exit(1)
    
    current_root = os.path.abspath(root_path)
    
    print('\nProject structure analysis: {}'.format(current_root))
    print('='*70)
    print('Date: {}'.format(datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
    print('='*70)
    
    print('\nPROJECT TREE')
    print('-'*40)
    print_tree(current_root)
    
    print('\n\nKEY FILES CONTENT')
    print('-'*40)
    print_file_content(current_root)
    
    print('\n\nAnalysis complete!')
