"""
Setup script для создания macOS приложения (.app bundle)
Использование: 
  python setup_macos.py py2app                    # Standard Edition
  python setup_macos.py py2app --edition=modern   # Modern Edition
"""

from setuptools import setup
import os
import json
import sys
from pathlib import Path

from macos_bundle import package_data_files

# Проверка наличия иконки
if not Path('assets/icon.icns').exists():
    print("⚠️  ВНИМАНИЕ: Файл assets/icon.icns не найден!")
    print("   Приложение будет создано без иконки.")
    print("   Запустите: python create_icons.py для создания иконки")
    print()

# Определяем версию из аргументов командной строки
edition = 'standard'
for arg in sys.argv:
    if arg.startswith('--edition='):
        edition = arg.split('=')[1].lower()
        sys.argv.remove(arg)
        break

# Вывод информации о сборке
print("="*60)
print(f"📦 СБОРКА: {edition.upper()} EDITION")
print("="*60)

# Выбираем конфигурацию в зависимости от версии
if edition == 'modern':
    config_file = 'config/config_qt.json.template'
    app_file = 'app_qt.py'
    bundle_identifier = 'com.kurein.bomcategorizer.modern'
    packages = ['pandas', 'openpyxl', 'docx2txt', 'chardet', 'PySide6']
    includes = ['PySide6.QtCore', 'PySide6.QtGui', 'PySide6.QtWidgets', 'cmath', 'math', 'decimal']
    excludes_extra = ['tkinter', 'Tkinter', '_tkinter', 'bom_categorizer.gui_legacy', 'gui_legacy']
else:
    config_file = 'config/config.json.template'
    app_file = 'app.py'
    bundle_identifier = 'com.kurein.bomcategorizer'
    packages = ['tkinter', 'pandas', 'openpyxl', 'docx2txt', 'chardet']
    includes = ['tkinter', 'tkinter.ttk', 'tkinter.filedialog', 'tkinter.messagebox', 'cmath', 'math', 'decimal']
    excludes_extra = ['PySide6', 'shiboken6', 'PySide6.QtCore', 'PySide6.QtGui', 'PySide6.QtWidgets']

# Загружаем конфигурацию
print(f"📄 Конфиг: {config_file}")
print(f"🚀 App файл: {app_file}")
print(f"✅ Включаемые: {', '.join(packages[:3])}...")
print(f"❌ Исключаемые: {', '.join(excludes_extra[:3])}...")
print("="*60)
print()

with open(config_file, 'r', encoding='utf-8') as f:
    config = json.load(f)

APP = [app_file]

# py2app copies each data_files group into one directory. Keep the
# package tree intact so imports such as bom_categorizer.gui.main_window
# resolve to the right files, and keep templates in their runtime paths.
DATA_FILES = [
    ('config', ['config/config.json.template', 'config/config_qt.json.template',
                'config/rules.json']),
    ('data', ['data/component_database_template.json']),
]
DATA_FILES.extend(package_data_files(Path('bom_categorizer'), edition))

# Базовые опции
OPTIONS = {
    'argv_emulation': False,  # Отключено: Carbon framework больше не поддерживается в macOS
    'plist': {
        'CFBundleName': config['app_info']['description_en'].split(' - ')[0],
        'CFBundleDisplayName': config['app_info']['description_en'].split(' - ')[0],
        'CFBundleGetInfoString': config['app_info']['description_en'],
        'CFBundleIdentifier': bundle_identifier,
        'CFBundleVersion': config['app_info']['version'],
        'CFBundleShortVersionString': config['app_info']['version'],
        'NSHumanReadableCopyright': f"© 2025 {config['app_info']['developer_en']}",
        'NSHighResolutionCapable': True,
    },
    'packages': packages,
    'includes': includes,
    'excludes': ['pytest', 'setuptools'] + excludes_extra,
    'no_chdir': True,
    # Note: Автоматическое codesigning отключено через export PY2APP_CODESIGN=0 в build_macos.sh
}

# Добавляем иконку, если она существует
# Проверяем в нескольких местах (скрипт может запускаться из корня или deployment/)
icon_paths = [
    Path('assets/icon.icns'),  # Если запущено из корня
    Path(__file__).parent.parent / 'assets/icon.icns',  # Если запущено из deployment/
]
icon_file = None
for icon_path in icon_paths:
    if icon_path.exists():
        icon_file = str(icon_path)
        print(f"✅ Иконка найдена: {icon_file}")
        break

if icon_file:
    OPTIONS['iconfile'] = icon_file
else:
    print("⚠️  Иконка не найдена, приложение будет без кастомной иконки")

setup(
    name='BOMCategorizer',
    app=APP,
    data_files=DATA_FILES,
    options={'py2app': OPTIONS},
    setup_requires=['py2app'],
    version=config['app_info']['version'],
    description=config['app_info']['description_en'],
    author=config['app_info']['developer_en'],
)

