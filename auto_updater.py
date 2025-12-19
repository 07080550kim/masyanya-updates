import os
import sys
import shutil
import zipfile
import requests
import json
from pathlib import Path
import subprocess
from datetime import datetime


class AppUpdater:
    """Updater для GitHub - использует git pull для обновления"""
    
    # ============================================
    # НАСТРОЙКИ - ЗАМЕНИТЕ НА СВОЙ РЕПОЗИТОРИЙ!
    # ============================================
    
    # Ваш GitHub репозиторий (формат: username/repo)
    GITHUB_REPO = "your-username/masyanya-app"
    
    # Ветка где лежат файлы обновлений (обычно main или master)
    GITHUB_BRANCH = "main"
    
    # Текущая версия приложения (измените при каждом обновлении)
    CURRENT_VERSION = "0.5.0.0"
    
    # ============================================
    
    def __init__(self):
        self.temp_dir = Path("temp_update")
        self.backup_dir = Path("backup")
        
        # URL для проверки версии
        base_url = f"https://raw.githubusercontent.com/{self.GITHUB_REPO}/{self.GITHUB_BRANCH}"
        self.version_url = f"{base_url}/version.json"
        
        # Проверяем, является ли текущая папка git репозиторием
        self.is_git_repo = os.path.exists(".git")

    def get_version_info(self):
        """
        Получает информацию о последней версии
        Скачивает JSON файл с GitHub
        """
        try:
            print("[UPDATE] Проверка версии на GitHub...")
            
            response = requests.get(self.version_url, timeout=10)
            
            if response.status_code == 200:
                try:
                    version_info = response.json()
                    print(f"[UPDATE] Последняя версия на Drive: {version_info.get('version', 'unknown')}")
                    return version_info
                except json.JSONDecodeError:
                    print("[UPDATE ERROR] Ошибка чтения version.json")
                    return None
            else:
                print(f"[UPDATE ERROR] Не удалось получить version.json: {response.status_code}")
                return None
                
        except Exception as e:
            print(f"[UPDATE ERROR] Ошибка при проверке версии: {e}")
            return None
    
    def check_for_updates(self):
        """Проверяет наличие новой версии"""
        version_info = self.get_version_info()
        
        if not version_info:
            return False, None
        
        latest_version = version_info.get("version", "0.0.0")
        
        print(f"[UPDATE] Текущая версия: {self.CURRENT_VERSION}")
        print(f"[UPDATE] Доступная версия: {latest_version}")
        
        # Сравниваем версии
        if self._compare_versions(latest_version, self.CURRENT_VERSION) > 0:
            print("[UPDATE] ✅ Доступно обновление!")
            return True, version_info
        else:
            print("[UPDATE] ✅ У вас последняя версия")
            return False, None
    
    def _compare_versions(self, version1, version2):
        """Сравнивает две версии в формате x.y.z"""
        try:
            v1_parts = [int(x) for x in version1.split('.')]
            v2_parts = [int(x) for x in version2.split('.')]
            
            for i in range(max(len(v1_parts), len(v2_parts))):
                v1 = v1_parts[i] if i < len(v1_parts) else 0
                v2 = v2_parts[i] if i < len(v2_parts) else 0
                
                if v1 > v2:
                    return 1
                elif v1 < v2:
                    return -1
            
            return 0
        except:
            return 0
    
    def create_backup(self):
        """Создаёт резервную копию текущих файлов"""
        try:
            print("[UPDATE] Создание резервной копии...")
            
            self.backup_dir.mkdir(exist_ok=True)
            
            # Имя бэкапа с датой и временем
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_name = f"backup_v{self.CURRENT_VERSION}_{timestamp}"
            backup_path = self.backup_dir / backup_name
            backup_path.mkdir(exist_ok=True)
            
            # Файлы для резервного копирования
            files_to_backup = [
                "main.py",
                "admin.py",
                "auto_updater.py",
                "firebase_config.py",
                "email_config.py",
                "masya_app.db",  # База данных
                ".env",  # Настройки
            ]
            
            for file in files_to_backup:
                if os.path.exists(file):
                    try:
                        shutil.copy2(file, backup_path / file)
                        print(f"[UPDATE]   ✓ {file}")
                    except Exception as e:
                        print(f"[UPDATE]   ✗ {file}: {e}")
            
            print(f"[UPDATE] ✅ Резервная копия: {backup_path}")
            return str(backup_path)
            
        except Exception as e:
            print(f"[UPDATE ERROR] Ошибка создания бэкапа: {e}")
            return None
    
    def download_update(self, progress_callback=None):
        """
        Скачивает обновление через git pull
        
        progress_callback: функция для отображения прогресса (необязательно)
        """
        try:
            if not self.is_git_repo:
                print("[UPDATE ERROR] Это не git репозиторий!")
                print("[UPDATE] Для обновлений клонируйте репозиторий через git clone")
                return False
            
            print("[UPDATE] Скачивание обновлений через git pull...")
            
            # Выполняем git pull
            result = subprocess.run(
                ['git', 'pull', 'origin', self.GITHUB_BRANCH],
                capture_output=True,
                text=True,
                timeout=60
            )
            
            if result.returncode == 0:
                print("[UPDATE] ✅ Обновления скачаны успешно")
                print(result.stdout)
                return True
            else:
                print(f"[UPDATE ERROR] Ошибка git pull: {result.stderr}")
                return False
            
        except FileNotFoundError:
            print("[UPDATE ERROR] Git не установлен!")
            print("[UPDATE] Установите Git: https://git-scm.com/downloads")
            return False
        except Exception as e:
            print(f"[UPDATE ERROR] Ошибка скачивания: {e}")
            return False
    
    def extract_update(self):
        """Не нужно - git pull уже применил изменения"""
        print("[UPDATE] Распаковка не требуется (используется git)")
        return True
    
    def apply_update(self):
        """Не нужно - git pull уже применил изменения"""
        print("[UPDATE] Применение не требуется (используется git)")
        return True
    
    def cleanup(self):
        """Удаляет временные файлы"""
        try:
            if self.temp_dir.exists():
                shutil.rmtree(self.temp_dir)
                print("[UPDATE] ✅ Временные файлы удалены")
        except Exception as e:
            print(f"[UPDATE ERROR] Ошибка очистки: {e}")
    
    def restart_application(self):
        """Перезапускает приложение"""
        try:
            print("\n" + "=" * 60)
            print("[UPDATE] 🔄 ПЕРЕЗАПУСК ПРИЛОЖЕНИЯ...")
            print("=" * 60)
            
            # Путь к Python и главному скрипту
            python = sys.executable
            script = os.path.abspath("main.py")
            
            # Запускаем новый процесс
            subprocess.Popen([python, script])
            
            # Закрываем текущий процесс
            print("[UPDATE] 👋 Завершение работы...")
            sys.exit(0)
            
        except Exception as e:
            print(f"[UPDATE ERROR] Ошибка перезапуска: {e}")
            print("[UPDATE] Пожалуйста, перезапустите приложение вручную")
    
    def rollback(self, backup_path):
        """Откатывает обновление из резервной копии"""
        try:
            print(f"[UPDATE] 🔙 Откат к версии из: {backup_path}")
            
            backup_dir = Path(backup_path)
            
            if not backup_dir.exists():
                print("[UPDATE ERROR] Резервная копия не найдена!")
                return False
            
            # Восстанавливаем файлы
            for item in backup_dir.rglob("*"):
                if item.is_file():
                    relative_path = item.relative_to(backup_dir)
                    target_path = Path(relative_path)
                    
                    shutil.copy2(item, target_path)
                    print(f"[UPDATE]   ✓ Восстановлено: {relative_path}")
            
            print("[UPDATE] ✅ Откат выполнен успешно")
            return True
            
        except Exception as e:
            print(f"[UPDATE ERROR] Ошибка отката: {e}")
            return False
    
    def full_update_process(self, progress_callback=None):
        """
        Полный процесс обновления
        
        Returns:
            dict: результат обновления
        """
        print("\n" + "=" * 60)
        print("ЗАПУСК ПРОЦЕССА ОБНОВЛЕНИЯ")
        print("=" * 60 + "\n")
        
        try:
            # ШАГ 1: Проверяем обновления
            has_update, version_info = self.check_for_updates()
            
            if not has_update:
                return {
                    'success': False,
                    'message': 'Обновления не найдены. У вас последняя версия!',
                    'current_version': self.CURRENT_VERSION
                }
            
            latest_version = version_info.get('version', 'unknown')
            changelog = version_info.get('changelog', 'Нет описания')
            
            print(f"\n📦 Найдено обновление: {latest_version}")
            print(f"📝 Изменения:\n{changelog}\n")
            
            # ШАГ 2: Создаём резервную копию
            backup_path = self.create_backup()
            
            if not backup_path:
                return {
                    'success': False,
                    'message': 'Ошибка создания резервной копии'
                }
            
            # ШАГ 3: Скачиваем обновление через git pull
            if not self.download_update(progress_callback):
                return {
                    'success': False,
                    'message': 'Ошибка скачивания обновления через git'
                }
            
            print("\n" + "=" * 60)
            print("✅ ОБНОВЛЕНИЕ ЗАВЕРШЕНО УСПЕШНО!")
            print("=" * 60)
            
            return {
                'success': True,
                'message': f'Обновление до версии {latest_version} установлено!',
                'new_version': latest_version,
                'changelog': changelog,
                'backup_path': backup_path
            }
            
        except Exception as e:
            print(f"\n❌ КРИТИЧЕСКАЯ ОШИБКА: {e}")
            import traceback
            traceback.print_exc()
            
            return {
                'success': False,
                'message': f'Критическая ошибка: {str(e)}'
            }


# ==============================================
# ТЕСТИРОВАНИЕ
# ==============================================

if __name__ == "__main__":
    print("=" * 60)
    print("ТЕСТ СИСТЕМЫ АВТООБНОВЛЕНИЯ")
    print("=" * 60)
    
    updater = AppUpdater()
    
    # Показываем текущие настройки
    print(f"\n📌 Текущая версия: {updater.CURRENT_VERSION}")
    print(f"📌 GitHub репозиторий: {updater.GITHUB_REPO}")
    print(f"📌 Ветка: {updater.GITHUB_BRANCH}")
    print(f"📌 Version URL: {updater.version_url}")
    print(f"📌 Update URL: {updater.update_url}")
    
    # Проверяем обновления
    print("\n" + "-" * 60)
    has_update, version_info = updater.check_for_updates()
    print("-" * 60)
    
    if has_update:
        print(f"\n✅ ДОСТУПНО ОБНОВЛЕНИЕ!")
        print(f"   Текущая версия: {updater.CURRENT_VERSION}")
        print(f"   Новая версия: {version_info.get('version')}")
        print(f"   Описание:\n{version_info.get('changelog', 'Нет описания')}")
        
        # Спрашиваем у пользователя
        response = input("\nУстановить обновление? (yes/no): ").lower()
        
        if response in ['yes', 'y', 'да', 'д']:
            result = updater.full_update_process()
            
            if result['success']:
                print(f"\n🎉 {result['message']}")
                print("\n⚠️  Приложение будет перезапущено через 3 секунды...")
                import time
                time.sleep(3)
                updater.restart_application()
            else:
                print(f"\n❌ {result['message']}")
    else:
        print(f"\n✅ У вас последняя версия: {updater.CURRENT_VERSION}")
    
    print("\n" + "=" * 60)