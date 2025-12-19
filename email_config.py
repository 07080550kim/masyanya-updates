# Конфигурация для отправки email
# Настройте эти переменные окружения для отправки писем

import os

# SMTP настройки
SMTP_CONFIG = {
    'host': os.getenv('SMTP_HOST', 'smtp.gmail.com'),
    'port': int(os.getenv('SMTP_PORT', '587')),
    'user': os.getenv('SMTP_USER', ''),
    'password': os.getenv('SMTP_PASSWORD', ''),
    'from_email': os.getenv('SMTP_FROM', 'noreply@masyanya-app.com'),
    'use_tls': True
}

# Пример настройки для Gmail:
# SMTP_HOST=smtp.gmail.com
# SMTP_PORT=587
# SMTP_USER=your-email@gmail.com
# SMTP_PASSWORD=your-app-password
# SMTP_FROM=your-email@gmail.com

# Пример настройки для Yandex:
# SMTP_HOST=smtp.yandex.ru
# SMTP_PORT=587
# SMTP_USER=your-email@yandex.ru
# SMTP_PASSWORD=your-password
# SMTP_FROM=your-email@yandex.ru

# Пример настройки для Mail.ru:
# SMTP_HOST=smtp.mail.ru
# SMTP_PORT=587
# SMTP_USER=your-email@mail.ru
# SMTP_PASSWORD=your-password
# SMTP_FROM=your-email@mail.ru

def get_smtp_config():
    """Возвращает конфигурацию SMTP."""
    return SMTP_CONFIG

def is_smtp_configured():
    """Проверяет, настроен ли SMTP."""
    return bool(SMTP_CONFIG['user'] and SMTP_CONFIG['password'])
