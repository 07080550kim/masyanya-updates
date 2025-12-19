import logging
import os
from datetime import datetime
import traceback

class MasyaLogger:
    """Система логирования для приложения Масяня"""
    
    def __init__(self, log_file="masya_crashes.log"):
        self.log_file = log_file
        self.setup_logger()
    
    def setup_logger(self):
        """Настройка логгера"""
        # Создаем логгер
        self.logger = logging.getLogger('MasyaApp')
        self.logger.setLevel(logging.DEBUG)
        
        # Очищаем существующие обработчики
        self.logger.handlers.clear()
        
        # Создаем форматтер
        formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        # Обработчик для файла
        file_handler = logging.FileHandler(self.log_file, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)
        
        # Обработчик для консоли
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(formatter)
        
        # Добавляем обработчики
        self.logger.addHandler(file_handler)
        self.logger.addHandler(console_handler)
    
    def log_error(self, message, exception=None):
        """Логирование ошибок"""
        error_msg = f"ERROR: {message}"
        if exception:
            error_msg += f"\nException: {str(exception)}"
            error_msg += f"\nTraceback: {traceback.format_exc()}"
        
        self.logger.error(error_msg)
    
    def log_warning(self, message):
        """Логирование предупреждений"""
        self.logger.warning(f"WARNING: {message}")
    
    def log_info(self, message):
        """Логирование информации"""
        self.logger.info(f"INFO: {message}")
    
    def log_debug(self, message):
        """Логирование отладочной информации"""
        self.logger.debug(f"DEBUG: {message}")
    
    def log_firebase_error(self, operation, error):
        """Специальное логирование ошибок Firebase"""
        self.log_error(f"Firebase {operation} failed", error)
    
    def log_api_error(self, api_name, endpoint, error):
        """Специальное логирование ошибок API"""
        self.log_error(f"{api_name} API call to {endpoint} failed", error)
    
    def log_file_operation(self, operation, file_path, success=True, error=None):
        """Логирование файловых операций"""
        if success:
            self.log_info(f"File {operation} successful: {file_path}")
        else:
            self.log_error(f"File {operation} failed: {file_path}", error)
    
    def log_user_action(self, user_id, action, details=""):
        """Логирование действий пользователей"""
        self.log_info(f"User {user_id} performed {action}. Details: {details}")

# Глобальный экземпляр логгера
masya_logger = MasyaLogger()

# Удобные функции для быстрого использования
def log_error(message, exception=None):
    masya_logger.log_error(message, exception)

def log_warning(message):
    masya_logger.log_warning(message)

def log_info(message):
    masya_logger.log_info(message)

def log_debug(message):
    masya_logger.log_debug(message)

def log_firebase_error(operation, error):
    masya_logger.log_firebase_error(operation, error)

def log_api_error(api_name, endpoint, error):
    masya_logger.log_api_error(api_name, endpoint, error)

def log_file_operation(operation, file_path, success=True, error=None):
    masya_logger.log_file_operation(operation, file_path, success, error)

def log_user_action(user_id, action, details=""):
    masya_logger.log_user_action(user_id, action, details)