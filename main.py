import kivy
kivy.require('2.3.1')

# Убираем красные кружочки при клике
from kivy.config import Config
Config.set('input', 'mouse', 'mouse,multitouch_on_demand')

from kivy.app import App
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.core.text import LabelBase
from kivy.resources import resource_add_path
import os

# Добавляем путь к системным шрифтам Windows
resource_add_path(os.path.join(os.environ['WINDIR'], 'Fonts'))

# Пытаемся найти и зарегистрировать шрифт с поддержкой эмодзи
def register_emoji_font():
    # Список возможных путей к шрифтам с эмодзи
    font_paths = [
        os.path.join(os.environ['WINDIR'], 'Fonts', 'seguiemj.ttf'),
        os.path.join(os.environ['WINDIR'], 'Fonts', 'segoe ui emoji.ttf'),
        os.path.join(os.environ['WINDIR'], 'Fonts', 'segmdl2.ttf'),
        os.path.join(os.environ['WINDIR'], 'Fonts', 'NotoColorEmoji.ttf'),
        'assets/fonts/NotoColorEmoji.ttf'  # Путь к Noto Color Emoji, если он будет добавлен
    ]

    # Проверяем каждый путь
    for font_path in font_paths:
        try:
            if os.path.exists(font_path):
                LabelBase.register(name='EmojiFont', fn_regular=font_path)
                print(f"Шрифт с поддержкой эмодзи успешно загружен: {font_path}")
                return True
        except Exception as e:
            print(f"Не удалось загрузить шрифт {font_path}: {e}")
            continue

    print("Не удалось найти подходящий шрифт для эмодзи")
    return False

# Регистрируем дополнительные шрифты для лучшей поддержки эмодзи
def register_additional_fonts():
    """Регистрирует дополнительные шрифты для поддержки эмодзи."""
    try:
        # Регистрируем системные шрифты Windows
        system_fonts = [
            ('Segoe UI Emoji', os.path.join(os.environ['WINDIR'], 'Fonts', 'seguiemj.ttf')),
            ('Segoe UI Symbol', os.path.join(os.environ['WINDIR'], 'Fonts', 'seguisym.ttf')),
            ('Segoe MDL2 Assets', os.path.join(os.environ['WINDIR'], 'Fonts', 'segmdl2.ttf')),
        ]
        
        for font_name, font_path in system_fonts:
            if os.path.exists(font_path):
                try:
                    LabelBase.register(name=font_name, fn_regular=font_path)
                    print(f"Зарегистрирован шрифт: {font_name}")
                except Exception as e:
                    print(f"Ошибка регистрации шрифта {font_name}: {e}")
        
        return True
    except Exception as e:
        print(f"Ошибка регистрации дополнительных шрифтов: {e}")
        return False

# Регистрируем шрифты
register_emoji_font()
register_additional_fonts()
from kivymd.app import MDApp
from kivymd.uix.tab import MDTabs, MDTabsBase
from kivymd.uix.card import MDCard
from kivymd.uix.toolbar import MDTopAppBar
from kivymd.uix.label import MDLabel
from kivymd.uix.textfield import MDTextField
from kivymd.uix.button import MDRaisedButton, MDFlatButton, MDIconButton
from kivymd.uix.dialog import MDDialog
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView
from kivy.animation import Animation
from kivy.clock import Clock
from kivy.metrics import dp
from modules.core.stories import Stories
from modules.core.gallery import Gallery
from modules.core.chat_interface import ChatTab
from modules.games.cheese import CheeseCatcherGame
from modules.games.quiz import QuizGame
from kivy.core.window import Window
from kivymd.uix.backdrop import MDBackdrop
from kivymd.uix.backdrop.backdrop import MDBackdropBackLayer, MDBackdropFrontLayer
import sqlite3
import os
import datetime
from kivymd.uix.filemanager import MDFileManager
import hashlib
import firebase_config
import re
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from admin import AdminPanel, is_admin
import bcrypt
from logger import MasyaLogger
from modules.core.facts_notifier import FactsNotifier
import requests
import threading
import shutil
import mimetypes
from io import BytesIO
from kivymd.uix.progressbar import MDProgressBar
from kivymd.uix.snackbar import Snackbar

# Загружаем переменные окружения из .env файла
try:
    from dotenv import load_dotenv
    # Указываем явный путь к .env файлу
    env_path = os.path.join(os.getcwd(), '.env')
    if os.path.exists(env_path):
        load_dotenv(env_path)
        print(f"[CONFIG] ✅ Переменные окружения загружены из: {env_path}")
    else:
        print(f"[CONFIG] ⚠️ Файл .env не найден: {env_path}")
        print(f"[CONFIG] ⚠️ Текущая директория: {os.getcwd()}")
    
    # Debug: проверяем SMTP настройки
    smtp_user = os.getenv('SMTP_USER', '')
    smtp_pass = os.getenv('SMTP_PASSWORD', '')
    if smtp_user and smtp_pass:
        print(f"[CONFIG] ✅ SMTP настроен: {smtp_user[:3]}***@{smtp_user.split('@')[1] if '@' in smtp_user else 'unknown'}")
    else:
        print("[CONFIG] ⚠️ SMTP не настроен (SMTP_USER или SMTP_PASSWORD отсутствуют)")
except ImportError:
    print("[CONFIG] ⚠️ python-dotenv не установлен. Установите: pip install python-dotenv")
    print("[CONFIG] ⚠️ Для отправки email создайте .env файл с SMTP настройками")
except Exception as e:
    print(f"[CONFIG] ⚠️ Ошибка загрузки .env: {e}")


def validate_email(email):
    """Проверяет корректность email адреса."""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None


def send_verification_email(email: str, code: str) -> bool:
    """Отправляет код подтверждения на email через SMTP."""
    try:
        # Настройки SMTP из переменных окружения
        smtp_host = os.getenv('SMTP_HOST', 'smtp.gmail.com')
        smtp_port = int(os.getenv('SMTP_PORT', '587'))
        smtp_user = os.getenv('SMTP_USER', '')
        smtp_password = os.getenv('SMTP_PASSWORD', '')
        smtp_from = os.getenv('SMTP_FROM', smtp_user or 'lazarevkim7@gmail.com')
        
        if not smtp_user or not smtp_password:
            print(f"[EMAIL ERROR] SMTP не настроен! Проверьте переменные окружения SMTP_USER и SMTP_PASSWORD")
            print(f"[EMAIL ERROR] Создайте файл .env со следующими параметрами:")
            print(f"SMTP_HOST=smtp.gmail.com")
            print(f"SMTP_PORT=587")
            print(f"SMTP_USER=your-email@gmail.com")
            print(f"SMTP_PASSWORD=your-app-password")
            print(f"SMTP_FROM=your-email@gmail.com")
            return False  # Возвращаем False, чтобы показать ошибку пользователю
        
        # Создаем сообщение
        msg = MIMEMultipart()
        msg['From'] = smtp_from
        msg['To'] = email
        msg['Subject'] = f"🎉 Добро пожаловать в Масяня App! Код: {code}"
        
        # Тело письма с красивым HTML/CSS дизайном
        body = f"""
        <!DOCTYPE html>
        <html lang="ru">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <style>
                * {{
                    margin: 0;
                    padding: 0;
                    box-sizing: border-box;
                }}
                body {{
                    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    padding: 40px 20px;
                    line-height: 1.6;
                }}
                .email-container {{
                    max-width: 600px;
                    margin: 0 auto;
                    background: #ffffff;
                    border-radius: 20px;
                    overflow: hidden;
                    box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
                }}
                .header {{
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    padding: 40px 30px;
                    text-align: center;
                    color: white;
                }}
                .header h1 {{
                    font-size: 32px;
                    margin-bottom: 10px;
                    font-weight: 700;
                    text-shadow: 2px 2px 4px rgba(0, 0, 0, 0.2);
                }}
                .header p {{
                    font-size: 16px;
                    opacity: 0.95;
                }}
                .content {{
                    padding: 40px 30px;
                    color: #333;
                }}
                .welcome-text {{
                    font-size: 18px;
                    color: #555;
                    margin-bottom: 30px;
                    text-align: center;
                }}
                .code-container {{
                    background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
                    border-radius: 15px;
                    padding: 30px;
                    text-align: center;
                    margin: 30px 0;
                    box-shadow: 0 10px 30px rgba(245, 87, 108, 0.3);
                }}
                .code-label {{
                    color: white;
                    font-size: 14px;
                    font-weight: 600;
                    text-transform: uppercase;
                    letter-spacing: 2px;
                    margin-bottom: 15px;
                }}
                .code {{
                    font-size: 48px;
                    font-weight: 800;
                    color: white;
                    letter-spacing: 8px;
                    text-shadow: 2px 2px 4px rgba(0, 0, 0, 0.2);
                    font-family: 'Courier New', monospace;
                }}
                .info-box {{
                    background: #f8f9fa;
                    border-left: 4px solid #667eea;
                    padding: 20px;
                    margin: 25px 0;
                    border-radius: 8px;
                }}
                .info-box p {{
                    margin: 10px 0;
                    color: #555;
                    font-size: 15px;
                }}
                .info-box .icon {{
                    display: inline-block;
                    margin-right: 10px;
                    font-size: 18px;
                }}
                .warning {{
                    background: #fff3cd;
                    border-left: 4px solid #ffc107;
                    padding: 15px;
                    margin: 20px 0;
                    border-radius: 8px;
                    color: #856404;
                }}
                .footer {{
                    background: #f8f9fa;
                    padding: 30px;
                    text-align: center;
                    border-top: 3px solid #667eea;
                }}
                .footer p {{
                    color: #666;
                    font-size: 14px;
                    margin: 8px 0;
                }}
                .social-links {{
                    margin: 20px 0;
                }}
                .social-links a {{
                    display: inline-block;
                    margin: 0 10px;
                    width: 40px;
                    height: 40px;
                    background: #667eea;
                    color: white;
                    border-radius: 50%;
                    line-height: 40px;
                    text-decoration: none;
                    font-weight: bold;
                    transition: transform 0.3s;
                }}
                .social-links a:hover {{
                    transform: scale(1.1);
                }}
                .divider {{
                    height: 2px;
                    background: linear-gradient(to right, transparent, #667eea, transparent);
                    margin: 30px 0;
                }}
                @media only screen and (max-width: 600px) {{
                    body {{
                        padding: 20px 10px;
                    }}
                    .header h1 {{
                        font-size: 24px;
                    }}
                    .code {{
                        font-size: 36px;
                        letter-spacing: 4px;
                    }}
                    .content {{
                        padding: 25px 20px;
                    }}
                }}
            </style>
        </head>
        <body>
            <div class="email-container">
                <!-- Header -->
                <div class="header">
                    <h1>🎨 Масяня App</h1>
                    <p>Добро пожаловать в наше сообщество!</p>
                </div>
                
                <!-- Content -->
                <div class="content">
                    <p class="welcome-text">
                        Спасибо за регистрацию! Мы рады видеть вас в Масяня App.
                    </p>
                    
                    <!-- Code Container -->
                    <div class="code-container">
                        <div class="code-label">Ваш код подтверждения</div>
                        <div class="code">{code}</div>
                    </div>
                    
                    <!-- Info Box -->
                    <div class="info-box">
                        <p><span class="icon">⏰</span> <strong>Срок действия:</strong> 10 минут</p>
                        <p><span class="icon">🔐</span> <strong>Безопасность:</strong> Никому не сообщайте этот код</p>
                        <p><span class="icon">📱</span> <strong>Действие:</strong> Введите код в приложении</p>
                    </div>
                    
                    <div class="divider"></div>
                    
                    <!-- Warning -->
                    <div class="warning">
                        <strong>⚠️ Важно!</strong> Если вы не регистрировались в Масяня App, 
                        просто проигнорируйте это письмо. Ваши данные в безопасности.
                    </div>
                </div>
                
                <!-- Footer -->
                <div class="footer">
                    <p><strong>С уважением, команда Масяня App</strong></p>
                    <p style="color: #999; font-size: 12px; margin-top: 15px;">
                        Это автоматическое письмо. Пожалуйста, не отвечайте на него.
                    </p>
                    <p style="color: #999; font-size: 12px;">
                        © 2025 Масяня App. Все права защищены.
                    </p>
                </div>
            </div>
        </body>
        </html>
        """
        
        msg.attach(MIMEText(body, 'html', 'utf-8'))
        
        # Отправляем письмо
        with smtplib.SMTP(smtp_host, smtp_port) as server:
            server.starttls()
            server.login(smtp_user, smtp_password)
            server.send_message(msg)
        
        print(f"[EMAIL SUCCESS] ✅ Код подтверждения успешно отправлен на {email}")
        return True
        
    except Exception as e:
        print(f"[EMAIL ERROR] ❌ Ошибка отправки письма: {e}")
        return False


def init_db():
    """Инициализирует базу данных SQLite."""
    try:
        conn = sqlite3.connect('masya_app.db')
        c = conn.cursor()
        # Таблица users удалена - Firebase хранит email и пароли
        c.execute('''CREATE TABLE IF NOT EXISTS ratings
                     (photo_id TEXT, uid TEXT, rating INTEGER,
                      PRIMARY KEY (photo_id, uid))''')
        c.execute('''CREATE TABLE IF NOT EXISTS articles
                     (id INTEGER PRIMARY KEY AUTOINCREMENT, uid TEXT, title TEXT, content TEXT, created_at TEXT)''')
        c.execute('''CREATE TABLE IF NOT EXISTS notifications
                     (id INTEGER PRIMARY KEY AUTOINCREMENT, message TEXT, timestamp TEXT)''')
        c.execute('''CREATE TABLE IF NOT EXISTS user_profile
                     (uid TEXT PRIMARY KEY,
                      display_name TEXT,
                      bio TEXT,
                      avatar_path TEXT,
                      favorite_music_path TEXT,
                      updated_at TEXT)''')
        c.execute('''CREATE TABLE IF NOT EXISTS user_sessions
                     (uid TEXT PRIMARY KEY,
                      id_token TEXT,
                      refresh_token TEXT,
                      expires_at TEXT,
                      created_at TEXT)''')
        c.execute('''CREATE TABLE IF NOT EXISTS user_verification
                     (email TEXT PRIMARY KEY,
                      code TEXT,
                      code_expires_at INTEGER,
                      verified INTEGER DEFAULT 0)''')

        conn.commit()
    except sqlite3.Error as e:
        print(f"Ошибка при инициализации базы данных: {e}")
    finally:
        conn.close()


def load_user_profile(uid: str):
    """Загружает профиль пользователя из БД."""
    try:
        conn = sqlite3.connect('masya_app.db')
        c = conn.cursor()
        c.execute('SELECT uid, display_name, bio, avatar_path, favorite_music_path, updated_at FROM user_profile WHERE uid = ?', (uid,))
        row = c.fetchone()
        if not row:
            return None
        return {
            'uid': row[0],
            'display_name': row[1] or '',
            'bio': row[2] or '',
            'avatar_path': row[3] or '',
            'favorite_music_path': row[4] or '',
            'updated_at': row[5] or ''
        }
    except sqlite3.Error as e:
        print(f"Ошибка загрузки профиля: {e}")
        return None
    finally:
        conn.close()


def save_user_profile(uid: str, display_name: str, bio: str, avatar_path: str, favorite_music_path: str):
    """Сохраняет профиль пользователя в БД."""
    try:
        conn = sqlite3.connect('masya_app.db')
        c = conn.cursor()
        now = datetime.datetime.utcnow().isoformat()
        c.execute('''INSERT INTO user_profile (uid, display_name, bio, avatar_path, favorite_music_path, updated_at)
                     VALUES (?, ?, ?, ?, ?, ?)
                     ON CONFLICT(uid) DO UPDATE SET
                       display_name=excluded.display_name,
                       bio=excluded.bio,
                       avatar_path=excluded.avatar_path,
                       favorite_music_path=excluded.favorite_music_path,
                       updated_at=excluded.updated_at''',
                  (uid, display_name, bio, avatar_path, favorite_music_path, now))
        conn.commit()
        return True
    except sqlite3.Error as e:
        print(f"Ошибка сохранения профиля: {e}")
        return False
    finally:
        conn.close()


def save_user_session(uid: str, id_token: str, refresh_token: str, expires_in: int):
    """Сохраняет сессию пользователя для автоматического входа."""
    try:
        conn = sqlite3.connect('masya_app.db')
        c = conn.cursor()
        now = datetime.datetime.utcnow()
        expires_at = now + datetime.timedelta(seconds=expires_in)
        c.execute('''INSERT INTO user_sessions (uid, id_token, refresh_token, expires_at, created_at)
                     VALUES (?, ?, ?, ?, ?)
                     ON CONFLICT(uid) DO UPDATE SET
                       id_token=excluded.id_token,
                       refresh_token=excluded.refresh_token,
                       expires_at=excluded.expires_at,
                       created_at=excluded.created_at''',
                  (uid, id_token, refresh_token, expires_at.isoformat(), now.isoformat()))
        conn.commit()
        return True
    except sqlite3.Error as e:
        print(f"Ошибка сохранения сессии: {e}")
        return False
    finally:
        conn.close()


def load_user_session():
    """Загружает активную сессию пользователя."""
    try:
        conn = sqlite3.connect('masya_app.db')
        c = conn.cursor()
        c.execute('SELECT uid, id_token, refresh_token, expires_at FROM user_sessions ORDER BY created_at DESC LIMIT 1')
        row = c.fetchone()
        if not row:
            return None
        
        uid, id_token, refresh_token, expires_at_str = row
        expires_at = datetime.datetime.fromisoformat(expires_at_str)
        
        # Проверяем, не истёк ли токен
        if datetime.datetime.utcnow() > expires_at:
            # Токен истёк, удаляем сессию
            c.execute('DELETE FROM user_sessions WHERE uid = ?', (uid,))
            conn.commit()
            return None
            
        return {
            'uid': uid,
            'id_token': id_token,
            'refresh_token': refresh_token,
            'expires_at': expires_at_str
        }
    except sqlite3.Error as e:
        print(f"Ошибка загрузки сессии: {e}")
        return None
    finally:
        conn.close()


def clear_user_session():
    """Очищает сессию пользователя (выход)."""
    try:
        conn = sqlite3.connect('masya_app.db')
        c = conn.cursor()
        c.execute('DELETE FROM user_sessions')
        conn.commit()
        return True
    except sqlite3.Error as e:
        print(f"Ошибка очистки сессии: {e}")
        return False
    finally:
        conn.close()


def send_verification_code(email: str) -> bool:
    """Отправляет 5-значный код подтверждения на email."""
    try:
        import random
        code = f"{random.randint(10000, 99999)}"
        ttl_sec = 10 * 60  # 10 минут
        expires_at = int(datetime.datetime.utcnow().timestamp()) + ttl_sec
        
        conn = sqlite3.connect('masya_app.db')
        c = conn.cursor()
        c.execute('''INSERT INTO user_verification (email, code, code_expires_at, verified)
                     VALUES (?, ?, ?, 0)
                     ON CONFLICT(email) DO UPDATE SET 
                       code=excluded.code, 
                       code_expires_at=excluded.code_expires_at, 
                       verified=0''',
                  (email, code, expires_at))
        conn.commit()
        conn.close()
        
        # Отправляем код на email
        return send_verification_email(email, code)
    except Exception as e:
        print(f"Ошибка отправки кода: {e}")
        return False


def verify_email_code(email: str, code: str) -> bool:
    """Проверяет код подтверждения email."""
    try:
        conn = sqlite3.connect('masya_app.db')
        c = conn.cursor()
        c.execute('SELECT code, code_expires_at, verified FROM user_verification WHERE email = ?', (email,))
        row = c.fetchone()
        
        if not row:
            return False
            
        db_code, expires_at, verified = row
        now = int(datetime.datetime.utcnow().timestamp())
        
        if verified:
            return True  # Уже подтверждён
            
        if now > expires_at:
            return False  # Код истёк
            
        if code != db_code:
            return False  # Неверный код
            
        # Код верный, помечаем как подтверждённый
        c.execute('UPDATE user_verification SET verified = 1 WHERE email = ?', (email,))
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"Ошибка проверки кода: {e}")
        return False


def get_user_by_email(email: str):
    """Получает пользователя по email (для поиска друзей)."""
    try:
        conn = sqlite3.connect('masya_app.db')
        c = conn.cursor()
        c.execute('SELECT uid, display_name, bio, avatar_path FROM user_profile WHERE uid IN (SELECT uid FROM user_verification WHERE email = ? AND verified = 1)', (email,))
        row = c.fetchone()
        if row:
            return {
                'uid': row[0],
                'display_name': row[1] or 'Без имени',
                'bio': row[2] or '',
                'avatar_path': row[3] or ''
            }
        return None
    except sqlite3.Error as e:
        print(f"Ошибка поиска пользователя: {e}")
        return None
    finally:
        conn.close()




class DownloadManager:
    """Класс для управления скачиванием медиафайлов из Google Drive"""
    
    def __init__(self):
        self.supported_image_formats = {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp'}
        self.supported_audio_formats = {'.mp3', '.aac', '.wav', '.ogg', '.m4a', '.flac'}
        self.downloads_folder = os.path.join(os.path.expanduser("~"), "Downloads", "Masyanya_Media")
        self.ensure_downloads_folder()
        
    def ensure_downloads_folder(self):
        """Создает папку для скачиваний если она не существует"""
        try:
            os.makedirs(self.downloads_folder, exist_ok=True)
        except Exception as e:
            print(f"Ошибка создания папки скачиваний: {e}")
            self.downloads_folder = os.path.expanduser("~")
    
    def get_file_type(self, filename):
        """Определяет тип файла по расширению"""
        ext = os.path.splitext(filename.lower())[1]
        if ext in self.supported_image_formats:
            return 'image'
        elif ext in self.supported_audio_formats:
            return 'audio'
        else:
            return 'unknown'
    
    def check_internet_connection(self):
        """Проверяет наличие интернет соединения"""
        try:
            response = requests.get('https://www.google.com', timeout=5)
            return response.status_code == 200
        except:
            return False
    
    def check_disk_space(self, required_size_mb=100):
        """Проверяет наличие свободного места на диске"""
        try:
            free_bytes = shutil.disk_usage(self.downloads_folder).free
            free_mb = free_bytes / (1024 * 1024)
            return free_mb >= required_size_mb
        except:
            return False
    
    def validate_url(self, url):
        """Проверяет доступность URL"""
        try:
            response = requests.head(url, timeout=10)
            return response.status_code == 200
        except:
            return False
    
    def get_content_info(self, url):
        """Получает информацию о контенте по URL"""
        try:
            response = requests.head(url, timeout=10)
            if response.status_code == 200:
                content_length = response.headers.get('content-length')
                content_type = response.headers.get('content-type', '')
                
                size_bytes = 0
                size_mb = 0
                if content_length:
                    size_bytes = int(content_length)
                    size_mb = size_bytes / (1024 * 1024)
                
                # Определяем имя файла из URL или content-type
                filename = url.split('/')[-1]
                if not filename or '.' not in filename:
                    ext = mimetypes.guess_extension(content_type) or '.bin'
                    filename = f"download{ext}"
                
                return {
                    'size': size_bytes,
                    'size_mb': size_mb,
                    'content_type': content_type,
                    'filename': filename,
                    'available': True
                }
        except Exception as e:
            print(f"Ошибка получения информации о файле: {e}")
        
        return {'available': False}
    
    def download_file(self, url, filename, progress_callback=None, success_callback=None, error_callback=None):
        """Скачивает файл с прогресс-баром"""
        def download_thread():
            try:
                print(f"[DEBUG] Начинаем скачивание: {url}")
                
                # Проверяем интернет соединение
                if not self.check_internet_connection():
                    print("[DEBUG] Нет интернет соединения")
                    if error_callback:
                        error_callback("Нет подключения к интернету")
                    return
                
                # Получаем информацию о файле
                file_info = self.get_content_info(url)
                if not file_info['available']:
                    print("[DEBUG] Файл недоступен")
                    if error_callback:
                        error_callback("Файл недоступен для скачивания")
                    return
                
                # Проверяем свободное место
                required_space = max(file_info.get('size_mb', 0), 10)  # минимум 10 МБ
                if not self.check_disk_space(required_space):
                    print("[DEBUG] Недостаточно места на диске")
                    if error_callback:
                        error_callback("Недостаточно места на диске")
                    return
                
                print(f"[DEBUG] Начинаем HTTP запрос...")
                # Начинаем скачивание
                response = requests.get(url, stream=True, timeout=30)
                response.raise_for_status()
                print(f"[DEBUG] HTTP запрос успешен, статус: {response.status_code}")
                
                # Определяем путь для сохранения
                safe_filename = self.sanitize_filename(filename)
                file_path = os.path.join(self.downloads_folder, safe_filename)
                print(f"[DEBUG] Путь для сохранения: {file_path}")
                
                # Избегаем перезаписи файлов
                counter = 1
                original_path = file_path
                while os.path.exists(file_path):
                    name, ext = os.path.splitext(original_path)
                    file_path = f"{name}_{counter}{ext}"
                    counter += 1
                
                total_size = int(response.headers.get('content-length', 0))
                print(f"[DEBUG] Размер файла: {total_size} байт")
                downloaded_size = 0
                
                print(f"[DEBUG] Начинаем запись файла...")
                with open(file_path, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        if chunk:
                            f.write(chunk)
                            downloaded_size += len(chunk)
                            
                            # Обновляем прогресс
                            if progress_callback and total_size > 0:
                                progress = (downloaded_size / total_size) * 100
                                try:
                                    # Пытаемся использовать Clock если доступен
                                    Clock.schedule_once(lambda dt: progress_callback(progress), 0)
                                except:
                                    # Если Clock недоступен, вызываем напрямую
                                    progress_callback(progress)
                
                print(f"[DEBUG] Файл записан успешно. Размер: {downloaded_size} байт")
                
                # Успешное завершение
                print(f"[DEBUG] Вызываем success_callback")
                if success_callback:
                    try:
                        Clock.schedule_once(lambda dt: success_callback(file_path), 0)
                        print(f"[DEBUG] success_callback запланирован через Clock")
                    except:
                        success_callback(file_path)
                        print(f"[DEBUG] success_callback вызван напрямую")
                    
            except requests.exceptions.RequestException as e:
                print(f"[DEBUG] Ошибка сети: {e}")
                if error_callback:
                    try:
                        Clock.schedule_once(lambda dt: error_callback(f"Ошибка сети: {str(e)}"), 0)
                    except:
                        error_callback(f"Ошибка сети: {str(e)}")
            except IOError as e:
                print(f"[DEBUG] Ошибка записи файла: {e}")
                if error_callback:
                    try:
                        Clock.schedule_once(lambda dt: error_callback(f"Ошибка записи файла: {str(e)}"), 0)
                    except:
                        error_callback(f"Ошибка записи файла: {str(e)}")
            except Exception as e:
                print(f"[DEBUG] Неизвестная ошибка: {e}")
                if error_callback:
                    try:
                        Clock.schedule_once(lambda dt: error_callback(f"Неизвестная ошибка: {str(e)}"), 0)
                    except:
                        error_callback(f"Неизвестная ошибка: {str(e)}")
        
        # Запускаем скачивание в отдельном потоке
        thread = threading.Thread(target=download_thread)
        thread.daemon = True
        thread.start()
    
    def sanitize_filename(self, filename):
        """Очищает имя файла от недопустимых символов"""
        # Удаляем недопустимые символы для Windows
        invalid_chars = '<>:"/\\|?*'
        for char in invalid_chars:
            filename = filename.replace(char, '_')
        
        # Ограничиваем длину имени файла
        if len(filename) > 200:
            name, ext = os.path.splitext(filename)
            filename = name[:200-len(ext)] + ext
        
        return filename
    
    def download_from_google_drive(self, file_metadata, progress_callback=None, success_callback=None, error_callback=None):
        """Скачивает файл из Google Drive используя метаданные"""
        try:
            if not hasattr(file_metadata, 'direct_url') or not file_metadata.direct_url:
                if error_callback:
                    error_callback("URL для скачивания не найден")
                return
            
            filename = getattr(file_metadata, 'name', 'unknown_file')
            file_type = self.get_file_type(filename)
            
            if file_type == 'unknown':
                if error_callback:
                    error_callback("Неподдерживаемый тип файла")
                return
            
            self.download_file(
                file_metadata.direct_url,
                filename,
                progress_callback,
                success_callback,
                error_callback
            )
            
        except Exception as e:
            if error_callback:
                error_callback(f"Ошибка подготовки скачивания: {str(e)}")

class Auth:
    """Класс для управления аутентификацией пользователей через Firebase."""

    @staticmethod
    def authenticate_user(email, password):
        """Аутентифицирует пользователя через Firebase (REST) и возвращает UID и ID token."""
        try:
            data = firebase_config.sign_in_with_email_and_password(email, password)
            uid = data.get('localId')
            id_token = data.get('idToken')
            refresh_token = data.get('refreshToken')
            expires_in = int(data.get('expiresIn', 3600))
            
            # Сохраняем сессию для автоматического входа
            if uid and id_token:
                save_user_session(uid, id_token, refresh_token or '', expires_in)
            
            return uid, id_token
        except Exception as e:
            msg = str(e)
            if hasattr(e, 'code'):
                code = getattr(e, 'code')
                if code == 'EMAIL_NOT_FOUND':
                    msg = 'Пользователь не найден'
                elif code == 'INVALID_PASSWORD':
                    msg = 'Неверный пароль'
                elif code == 'USER_DISABLED':
                    msg = 'Аккаунт отключён'
            print(f"Ошибка аутентификации: {msg}")
            return None, None

    @staticmethod
    def create_user(email, password):
        """Создает нового пользователя в Firebase (REST)."""
        try:
            data = firebase_config.sign_up_with_email_and_password(email, password)
            return data.get('localId')
        except Exception as e:
            msg = str(e)
            # Дружественные сообщения по известным кодам
            if hasattr(e, 'code'):
                code = getattr(e, 'code')
                if code == 'EMAIL_EXISTS':
                    msg = 'Такой email уже используется'
                elif code in ('INVALID_PASSWORD', 'WEAK_PASSWORD : Password should be at least 6 characters'):
                    msg = 'Пароль слишком слабый (минимум 6 символов)'
                elif code == 'OPERATION_NOT_ALLOWED':
                    msg = 'Метод Email/Password выключен в консоли Firebase'
                elif code == 'TOO_MANY_ATTEMPTS_TRY_LATER':
                    msg = 'Слишком много попыток, попробуйте позже'
            print(f"Ошибка создания пользователя: {e}")
            # Пробросим в UI через возврат None, UI покажет общий диалог
            return None

    @staticmethod
    def verify_token(id_token):
        """Проверяет Firebase ID token (REST) и возвращает UID."""
        try:
            return firebase_config.verify_id_token(id_token)
        except Exception as e:
            print(f"Ошибка верификации токена: {e}")
            return None

    @staticmethod
    def get_user_email(uid):
        """Получает email пользователя по UID."""
        try:
            return firebase_config.get_user_email_by_uid(uid)
        except Exception as e:
            print(f"Ошибка получения пользователя: {e}")
            return None

class GalleryTab(MDTabsBase, FloatLayout):
    """Вкладка для отображения галереи."""
    def __init__(self, app, title="", icon="", **kwargs):
        super().__init__(**kwargs)
        self.app = app
        self.title = title
        self.icon = icon
        self.add_widget(Gallery(app=self.app))

class StoriesTab(MDTabsBase, ScrollView):
    """Вкладка для отображения историй с прокруткой."""
    def __init__(self, app, title="", icon="", **kwargs):
        super().__init__(**kwargs)
        self.app = app
        self.title = title
        self.icon = icon
        self.add_widget(Stories(app=self.app))

class GamesTab(MDTabsBase, FloatLayout):
    """Вкладка с играми."""
    def __init__(self, app, title="", icon="", **kwargs):
        super().__init__(**kwargs)
        self.app = app
        self.title = title
        self.icon = icon
        
        # Главный контейнер
        main_layout = BoxLayout(orientation='vertical', padding=20, spacing=20)
        
        # Заголовок раздела
        title_card = MDCard(
            padding=20,
            size_hint_y=None,
            height=80,
            elevation=3,
            radius=[15],
            md_bg_color=[0.15, 0.15, 0.15, 1]  # Темный фон заголовка
        )
        title_label = MDLabel(
            text="🎮 Игры с Масяней",
            theme_text_color="Custom",
            text_color=[0.9, 0.9, 0.9, 1],  # Светлый текст
            font_style="H5",
            halign="center",
            size_hint_y=None,
            height=40
        )
        title_card.add_widget(title_label)
        main_layout.add_widget(title_card)
        
        # Контейнер для игр с вертикальной прокруткой
        scroll = ScrollView(
            size_hint=(1, None),
            size=(Window.width, Window.height - 200),  # Высота с учетом заголовка
            do_scroll_x=False  # Отключаем горизонтальную прокрутку
        )
        games_layout = BoxLayout(
            orientation='vertical', 
            spacing=30,  # Увеличенный отступ между карточками
            size_hint_y=None,
            padding=[20, 20, 20, 20]  # Отступы от краев
        )
        games_layout.bind(minimum_height=games_layout.setter('height'))
        
        # Карточка игры "Ловля сыра"
        cheese_card = MDCard(
            padding=20,
            spacing=15,
            orientation='vertical',
            size_hint_y=None,
            height=150,
            elevation=4,
            radius=[20],
            md_bg_color=[0.2, 0.1, 0.25, 1]  # Темно-фиолетовый
        )
        cheese_title = MDLabel(
            text="🧀 Ловля сыра 🐭",
            theme_text_color="Custom",
            text_color=[0.95, 0.95, 0.95, 1],  # Белый текст
            font_style="H6",
            halign="center"
        )
        cheese_desc = MDLabel(
            text="Помоги масеньке поймать падающий сыр! 🎯",
            theme_text_color="Custom",
            text_color=[0.7, 0.7, 0.7, 1],  # Серый текст
            halign="center",
            font_size="14sp"
        )
        cheese_btn = MDRaisedButton(
            text="Играть",
            theme_icon_color="Custom",
            md_bg_color=[0.4, 0.2, 0.6, 1],  # Фиолетовый
            text_color=[1, 1, 1, 1],  # Белый текст
            size_hint=(None, None),
            size=(120, 40),
            pos_hint={'center_x': 0.5},
            on_press=lambda x: self.start_game('cheese')
        )
        cheese_card.add_widget(cheese_title)
        cheese_card.add_widget(cheese_desc)
        cheese_card.add_widget(cheese_btn)
        games_layout.add_widget(cheese_card)
        
        # Карточка викторины
        quiz_card = MDCard(
            padding=20,
            spacing=15,
            orientation='vertical',
            size_hint_y=None,
            height=150,
            elevation=4,
            radius=[20],
            md_bg_color=[0.1, 0.25, 0.15, 1]  # Темно-зеленый
        )
        quiz_title = MDLabel(
            text="❓ Викторина о Масяне 🐕",
            theme_text_color="Custom",
            text_color=[0.95, 0.95, 0.95, 1],  # Белый текст
            font_style="H6",
            halign="center"
        )
        quiz_desc = MDLabel(
            text="Насколько хорошо ты знаешь Масю? 🧠",
            theme_text_color="Custom",
            text_color=[0.7, 0.7, 0.7, 1],  # Серый текст
            halign="center",
            font_size="14sp"
        )
        quiz_btn = MDRaisedButton(
            text="Начать тест",
            md_bg_color=[0.1, 0.4, 0.2, 1],  # Темно-зеленый
            text_color=[0.95, 0.95, 0.95, 1],  # Белый текст
            size_hint=(None, None),
            size=(120, 40),
            pos_hint={'center_x': 0.5},
            on_press=lambda x: self.start_game('quiz')
        )
        quiz_card.add_widget(quiz_title)
        quiz_card.add_widget(quiz_desc)
        quiz_card.add_widget(quiz_btn)
        games_layout.add_widget(quiz_card)
        
        # Помещаем games_layout в scroll
        scroll.add_widget(games_layout)
        # Добавляем scroll в main_layout
        main_layout.add_widget(scroll)
        self.add_widget(main_layout)

    def start_game(self, game_type):
        """Запускает выбранную игру."""
        if game_type == 'cheese':
            self.get_root_window().children[0].current = 'cheese_game'
        elif game_type == 'quiz':
            self.get_root_window().children[0].current = 'quiz_game'




class SettingsScreen(Screen):
    """Экран настроек для управления темами приложения."""
    def __init__(self, app, **kwargs):
        super().__init__(**kwargs)
        self.app = app
        layout = BoxLayout(orientation='vertical', padding=0, spacing=0)
        
        # Тулбар в новых цветах
        self.toolbar = MDTopAppBar(
            title="⚙️ Настройки",
            left_action_items=[['arrow-left', lambda x: self.go_back()]],
            elevation=3,
            md_bg_color=[0.3, 0.1, 0.4, 1],  # Фиолетовый
            specific_text_color=[1, 1, 1, 1]  # Белый текст и иконки
        )
        layout.add_widget(self.toolbar)
        
        # Основной контент
        scroll = ScrollView()
        # Темный фон для скроллируемого контента
        scroll.md_bg_color = [0.12, 0.12, 0.12, 1]  # Очень темный фон
        content = BoxLayout(orientation='vertical', padding=30, spacing=20, size_hint_y=None)
        content.bind(minimum_height=content.setter('height'))
        
        # Карточка с темами
        themes_card = MDCard(
            padding=25,
            spacing=15,
            orientation='vertical',
            size_hint_y=None,
            height=400,
            elevation=4,
            radius=[20],
            md_bg_color=[0.18, 0.18, 0.18, 1]  # Темный фон карточки
        )
        
        # Заголовок
        themes_title = MDLabel(
            text="Выбери тему приложения",
            theme_text_color="Custom",
            text_color=[0.9, 0.9, 0.9, 1],  # Белый текст
            font_style="H6",
            halign="center",
            size_hint_y=None,
            height=40
        )
        themes_card.add_widget(themes_title)
        
        # Светлая тема
        light_btn = MDRaisedButton(
            text="☀️ Светлая тема",
            md_bg_color=[0.95, 0.95, 0.95, 1],  # Светлый фон для светлой темы
            theme_text_color="Custom",
            text_color=[0.1, 0.1, 0.1, 1],  # Почти черный текст
            elevation=3,
            size_hint_y=None,
            height=60,
            on_press=lambda x: self.set_theme('light')
        )
        
        # Тёмная тема
        dark_btn = MDRaisedButton(
            text="🌙 Тёмная тема (фиолетово-зелёная)",
            md_bg_color=[0.3, 0.1, 0.4, 1],  # Фиолетовый
            theme_text_color="Custom",
            text_color=[1, 1, 1, 1],  # Белый текст
            elevation=3,
            size_hint_y=None,
            height=60,
            on_press=lambda x: self.set_theme('dark')
        )
        
        # Контрастная тема
        contrast_btn = MDRaisedButton(
            text="🎨 Контрастная тема (коричнево-зелёная)",
            md_bg_color=[0.4, 0.2, 0.1, 1],  # Коричневый
            theme_text_color="Custom",
            text_color=[1, 1, 1, 1],  # Белый текст
            elevation=3,
            size_hint_y=None,
            height=60,
            on_press=lambda x: self.set_theme('contrast')
        )
        
        # Добавляем кнопки с описаниями
        for btn, desc in [
            (light_btn, "Классическая светлая тема для комфортного использования"),
            (dark_btn, "Тёмная тема для использования в условиях низкой освещенности (beta)"),
            (contrast_btn, "Высококонтрастная тема для лучшей читаемости (beta)")
        ]:
            btn_container = BoxLayout(
                orientation='vertical',
                spacing=5,
                size_hint_y=None,
                height=100
            )
            btn_container.add_widget(btn)
            desc_label = MDLabel(
                text=desc,
                theme_text_color="Custom",
                text_color=[0.7, 0.7, 0.7, 1],  # Серый текст
                halign="center",
                font_size="14sp",
                size_hint_y=None,
                height=30
            )
            btn_container.add_widget(desc_label)
            themes_card.add_widget(btn_container)
        
        content.add_widget(themes_card)
        
        # Карточка с обновлениями
        update_card = MDCard(
            padding=25,
            spacing=15,
            orientation='vertical',
            size_hint_y=None,
            height=280,
            elevation=4,
            radius=[20],
            md_bg_color=[0.18, 0.18, 0.18, 1]
        )
        
        update_title = MDLabel(
            text="🔄 Обновление приложения",
            theme_text_color="Custom",
            text_color=[0.9, 0.9, 0.9, 1],
            font_style="H6",
            halign="center",
            size_hint_y=None,
            height=40
        )
        update_card.add_widget(update_title)
        
        # Информация о версии
        try:
            from auto_updater import AppUpdater
            updater = AppUpdater()
            version_text = f"Текущая версия: {updater.CURRENT_VERSION}"
        except:
            version_text = "Текущая версия: 1.0.0"
        
        version_label = MDLabel(
            text=version_text,
            theme_text_color="Custom",
            text_color=[0.7, 0.7, 0.7, 1],
            halign="center",
            size_hint_y=None,
            height=30
        )
        update_card.add_widget(version_label)
        
        # Кнопка проверки обновлений
        check_update_btn = MDRaisedButton(
            text="🔍 Проверить обновления",
            md_bg_color=[0.2, 0.4, 0.8, 1],
            theme_text_color="Custom",
            text_color=[1, 1, 1, 1],
            elevation=3,
            size_hint_y=None,
            height=60,
            on_press=lambda x: self.check_updates()
        )
        update_card.add_widget(check_update_btn)
        
        # Кнопка установки обновления
        install_update_btn = MDRaisedButton(
            text="⬇️ Установить обновление",
            md_bg_color=[0.1, 0.6, 0.3, 1],
            theme_text_color="Custom",
            text_color=[1, 1, 1, 1],
            elevation=3,
            size_hint_y=None,
            height=60,
            on_press=lambda x: self.install_update()
        )
        update_card.add_widget(install_update_btn)
        
        update_desc = MDLabel(
            text="Обновления скачиваются с Google Drive\nПриложение автоматически перезапустится",
            theme_text_color="Custom",
            text_color=[0.6, 0.6, 0.6, 1],
            halign="center",
            font_size="12sp",
            size_hint_y=None,
            height=40
        )
        update_card.add_widget(update_desc)
        
        content.add_widget(update_card)
        
        scroll.add_widget(content)
        layout.add_widget(scroll)
        self.add_widget(layout)

    def go_back(self):
        """Возвращает на главный экран."""
        self.manager.current = 'main'

    def set_theme(self, theme_name):
        """Устанавливает выбранную тему."""
        if theme_name == 'light':
            self.app.theme_cls.theme_style = "Light"
            self.app.theme_cls.primary_palette = "Blue"
            self.app.theme_cls.accent_palette = "Amber"
        elif theme_name == 'dark':
            self.app.theme_cls.theme_style = "Dark"
            self.app.theme_cls.primary_palette = "DeepPurple"
            self.app.theme_cls.accent_palette = "Teal"
        else:  # contrast
            self.app.theme_cls.theme_style = "Dark"
            self.app.theme_cls.primary_palette = "Brown"
            self.app.theme_cls.accent_palette = "LightGreen"
        
        # Показываем уведомление
        theme_names = {
            'light': 'Светлая',
            'dark': 'Тёмная',
            'contrast': 'Контрастная'
        }
        dialog = MDDialog(
            title="✅ Готово",
            text=f"{theme_names[theme_name]} тема применена",
            buttons=[
                MDFlatButton(
                    text="ОК",
                    on_press=lambda x: dialog.dismiss()
                )
            ]
        )
        dialog.open()
    
    def check_updates(self):
        """Проверяет наличие обновлений."""
        try:
            from auto_updater import AppUpdater
            updater = AppUpdater()
            
            # Показываем диалог проверки
            checking_dialog = MDDialog(
                title="🔍 Проверка обновлений",
                text="Проверяем наличие новой версии...\nПожалуйста, подождите."
            )
            checking_dialog.open()
            
            # Проверяем обновления в отдельном потоке
            import threading
            
            def check_thread():
                has_update, version_info = updater.check_for_updates()
                
                # Закрываем диалог проверки
                Clock.schedule_once(lambda dt: checking_dialog.dismiss(), 0)
                
                def show_result(dt):
                    if has_update:
                        latest_version = version_info.get('version', 'unknown')
                        changelog = version_info.get('changelog', 'Нет описания изменений')
                        
                        result_dialog = MDDialog(
                            title="✅ Доступно обновление!",
                            text=f"Текущая версия: {updater.CURRENT_VERSION}\nНовая версия: {latest_version}\n\nИзменения:\n{changelog}",
                            buttons=[
                                MDFlatButton(
                                    text="ОК",
                                    on_press=lambda x: result_dialog.dismiss()
                                )
                            ]
                        )
                        result_dialog.open()
                    else:
                        result_dialog = MDDialog(
                            title="✅ Всё актуально",
                            text=f"У вас последняя версия: {updater.CURRENT_VERSION}",
                            buttons=[
                                MDFlatButton(
                                    text="ОК",
                                    on_press=lambda x: result_dialog.dismiss()
                                )
                            ]
                        )
                        result_dialog.open()
                
                Clock.schedule_once(show_result, 0)
            
            thread = threading.Thread(target=check_thread)
            thread.daemon = True
            thread.start()
            
        except Exception as e:
            dialog = MDDialog(
                title="❌ Ошибка",
                text=f"Ошибка проверки обновлений:\n{str(e)}",
                buttons=[
                    MDFlatButton(
                        text="ОК",
                        on_press=lambda x: dialog.dismiss()
                    )
                ]
            )
            dialog.open()
    
    def install_update(self):
        """Устанавливает обновление."""
        try:
            from auto_updater import AppUpdater
            updater = AppUpdater()
            
            # Подтверждение
            confirm_dialog = MDDialog(
                title="⚠️ Подтверждение",
                text="Установить обновление?\n\nПриложение автоматически перезапустится.\nБудет создана резервная копия.",
                buttons=[
                    MDFlatButton(
                        text="Отмена",
                        on_press=lambda x: confirm_dialog.dismiss()
                    ),
                    MDRaisedButton(
                        text="Установить",
                        md_bg_color=[0.1, 0.6, 0.3, 1],
                        on_press=lambda x: self._start_update_process(confirm_dialog, updater)
                    )
                ]
            )
            confirm_dialog.open()
            
        except Exception as e:
            dialog = MDDialog(
                title="❌ Ошибка",
                text=f"Ошибка запуска обновления:\n{str(e)}",
                buttons=[
                    MDFlatButton(
                        text="ОК",
                        on_press=lambda x: dialog.dismiss()
                    )
                ]
            )
            dialog.open()
    
    def _start_update_process(self, confirm_dialog, updater):
        """Запускает процесс обновления."""
        confirm_dialog.dismiss()
        
        # Диалог прогресса
        progress_dialog = MDDialog(
            title="🔄 Установка обновления",
            text="Скачивание обновления...\nПожалуйста, не закрывайте приложение."
        )
        progress_dialog.open()
        
        import threading
        
        def update_thread():
            result = updater.full_update_process()
            
            # Закрываем диалог прогресса
            Clock.schedule_once(lambda dt: progress_dialog.dismiss(), 0)
            
            if result['success']:
                # Показываем успех
                success_dialog = MDDialog(
                    title="✅ Обновление установлено!",
                    text=f"{result['message']}\n\nПриложение сейчас перезапустится...",
                    buttons=[
                        MDRaisedButton(
                            text="Перезапустить сейчас",
                            on_press=lambda x: updater.restart_application()
                        )
                    ]
                )
                Clock.schedule_once(lambda dt: success_dialog.open(), 0)
            else:
                # Показываем ошибку
                error_dialog = MDDialog(
                    title="❌ Ошибка обновления",
                    text=result['message'],
                    buttons=[
                        MDFlatButton(
                            text="ОК",
                            on_press=lambda x: error_dialog.dismiss()
                        )
                    ]
                )
                Clock.schedule_once(lambda dt: error_dialog.open(), 0)
        
        thread = threading.Thread(target=update_thread)
        thread.daemon = True
        thread.start()


class VerificationScreen(Screen):
    """Экран подтверждения email с 5-значным кодом."""
    def __init__(self, app, **kwargs):
        super().__init__(**kwargs)
        self.app = app
        self._email = ''
        
        layout = BoxLayout(orientation='vertical', padding=0, spacing=0)
        toolbar = MDTopAppBar(
            title="📧 Подтверждение email",
            left_action_items=[["arrow-left", lambda x: self.go_back()]],
            elevation=3,
            md_bg_color=[0.3, 0.1, 0.4, 1],
            specific_text_color=[1, 1, 1, 1]
        )
        layout.add_widget(toolbar)
        
        content = BoxLayout(orientation='vertical', padding=20, spacing=20)
        self.info = MDLabel(text="Мы отправили 5-значный код на ваш email", halign='center')
        self.code_field = MDTextField(
            hint_text="Введите код 🔢",
            size_hint_y=None,
            height=50,
            mode="rectangle",
            input_filter='int',  # Только цифры
            helper_text="Введите 5-значный код подтверждения 📱",
            helper_text_mode="on_focus"
        )
        submit = MDRaisedButton(text="Подтвердить", on_press=self.verify)
        resend = MDFlatButton(text="Отправить код ещё раз", on_press=self.resend)
        
        content.add_widget(self.info)
        content.add_widget(self.code_field)
        content.add_widget(submit)
        content.add_widget(resend)
        
        layout.add_widget(content)
        self.add_widget(layout)
    
    def set_email(self, email: str):
        self._email = email
        self.info.text = f"Код отправлен на: {email}"
    
    def go_back(self):
        self.manager.current = 'login'
    
    def verify(self, *args):
        code = self.code_field.text.strip()
        if not (code.isdigit() and len(code) == 5):
            self._show_dialog("Ошибка", "Введите 5 цифр")
            return
        
        if verify_email_code(self._email, code):
            self._show_dialog("Готово", "Email подтверждён! Теперь войдите в систему.")
            self.manager.current = 'login'
        else:
            self._show_dialog("Ошибка", "Неверный код или код истёк")
    
    def resend(self, *args):
        if send_verification_code(self._email):
            self._show_dialog("✅ Готово", f"Новый код подтверждения отправлен на {self._email}\n\nПроверьте свою почту!")
        else:
            self._show_dialog("❌ Ошибка", "Не удалось отправить код.\nПроверьте настройки SMTP.")
    
    def _show_dialog(self, title, text):
        dialog = MDDialog(
            title=title,
            text=text,
            buttons=[MDFlatButton(text="ОК", on_press=lambda x: dialog.dismiss())]
        )
        dialog.open()


class ProfilePreviewScreen(Screen):
    """Экран предпросмотра профиля друга."""
    def __init__(self, app, **kwargs):
        super().__init__(**kwargs)
        self.app = app
        self._friend_uid = None
        
        layout = BoxLayout(orientation='vertical', padding=0, spacing=0)
        
        toolbar = MDTopAppBar(
            title="👤 Профиль",
            left_action_items=[["arrow-left", lambda x: self.go_back()]],
            elevation=3,
            md_bg_color=[0.3, 0.1, 0.4, 1],
            specific_text_color=[1, 1, 1, 1]
        )
        layout.add_widget(toolbar)
        
        scroll = ScrollView()
        content = BoxLayout(orientation='vertical', padding=20, spacing=20, size_hint_y=None)
        content.bind(minimum_height=content.setter('height'))
        
        self.name_label = MDLabel(text="", font_style="H4", halign='center', size_hint_y=None, height=50)
        self.bio_label = MDLabel(text="", halign='center', size_hint_y=None, height=100)
        self.avatar_label = MDLabel(text="", halign='center', size_hint_y=None, height=200)
        
        content.add_widget(self.name_label)
        content.add_widget(self.bio_label)
        content.add_widget(self.avatar_label)
        
        scroll.add_widget(content)
        layout.add_widget(scroll)
        self.add_widget(layout)
    
    def set_friend_uid(self, friend_uid):
        """Устанавливает UID друга для просмотра."""
        self._friend_uid = friend_uid
        self._is_self_profile = (friend_uid == self.app.current_user)
        self.load_friend_profile()
    
    def load_friend_profile(self):
        """Загружает профиль друга."""
        if not self._friend_uid:
            return
        
        # Получаем профиль друга
        conn = sqlite3.connect('masya_app.db')
        c = conn.cursor()
        c.execute('SELECT display_name, bio, avatar_path FROM user_profile WHERE uid = ?', (self._friend_uid,))
        row = c.fetchone()
        conn.close()
        
        if row:
            display_name, bio, avatar_path = row
            self.name_label.text = display_name or "Без имени"
            self.bio_label.text = bio or "Нет описания"
            
            if avatar_path and os.path.exists(avatar_path):
                self.avatar_label.text = f"🖼️ {os.path.basename(avatar_path)}"
            else:
                self.avatar_label.text = "👤 Нет аватара"
        else:
            self.name_label.text = "Пользователь не найден"
            self.bio_label.text = ""
            self.avatar_label.text = ""
    
    def go_back(self):
        self.manager.current = 'profile'  # Возвращаемся к профилю


class MasyaApp(MDApp):
    """Основной класс приложения Masya App."""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.current_user = None
        self.auth_token = None
        self.user_role = None
        self.logger = MasyaLogger()
        self.download_manager = DownloadManager()
        self.facts_notifier = FactsNotifier(self)
        
        # Инициализируем базы данных
        init_db()
        
        Window.size = (1000, 700)  # Увеличенное окно для лучшего UX
        
        # Проверяем сохранённую сессию
        self.check_saved_session()

    def build(self):
        """Создаёт основной интерфейс приложения."""
        # Устанавливаем темную тему с фиолетово-зелеными оттенками по умолчанию
        self.theme_cls.theme_style = "Dark"
        self.theme_cls.primary_palette = "DeepPurple"
        self.theme_cls.accent_palette = "Teal"
        self.theme_cls.material_style = "M3"  # Material Design 3
        
        # Настройки для лучшей поддержки эмодзи
        self.theme_cls.font_styles.update({
            "Emoji": ["EmojiFont", 16, False, 0.15],
        })
        
        sm = ScreenManager()
        sm.add_widget(LoginScreen(name='login', app=self))
        sm.add_widget(MainScreen(name='main', app=self))
        sm.add_widget(CheeseCatcherGame(name='cheese_game'))
        sm.add_widget(QuizGame(name='quiz_game'))
        sm.add_widget(SettingsScreen(name='settings', app=self))
        sm.add_widget(ProfileScreen(name='profile', app=self))
        sm.add_widget(VerificationScreen(name='verification', app=self))
        sm.add_widget(ProfilePreviewScreen(name='profile_preview', app=self))
        sm.add_widget(AdminPanel(name='admin', app=self))
        
        # Если есть сохранённая сессия, идём на главный экран
        if self.current_user:
            sm.current = 'main'
            # Запускаем показ случайных фактов (каждые 5 минут)
            self.facts_notifier.start(interval=300)
        else:
            sm.current = 'login'
        return sm
    
    def check_saved_session(self):
        """Проверяет сохранённую сессию при запуске."""
        session = load_user_session()
        if session:
            self.current_user = session['uid']
            self.auth_token = session['id_token']
            self.user_role = 'user'
    
    def logout(self):
        """Выход из приложения."""
        # Останавливаем показ фактов
        self.facts_notifier.stop()
        
        clear_user_session()
        self.current_user = None
        self.auth_token = None
        self.user_role = None
        # Переходим на экран входа
        if hasattr(self, 'root'):
            self.root.current = 'login'

class LoginScreen(Screen):
    """Экран для входа и регистрации пользователей."""
    def __init__(self, app, **kwargs):
        super().__init__(**kwargs)
        self.app = app
        
        # Главный контейнер
        layout = BoxLayout(orientation='vertical', padding=0, spacing=0)
        
        # Современный тулбар в новой цветовой гамме
        toolbar = MDTopAppBar(
            title="🐱 Приложение масяги",
            elevation=3,
            md_bg_color=[0.3, 0.1, 0.4, 1],
            specific_text_color=[1, 1, 1, 1]
        )
        layout.add_widget(toolbar)
        
        # Основной контент
        main_content = FloatLayout()
        
        # Центральная карточка входа
        card = MDCard(
            padding=30,
            spacing=20,
            orientation='vertical',
            size_hint=(None, None),
            size=(400, 450),
            pos_hint={'center_x': 0.5, 'center_y': 0.5},
            elevation=8,
            radius=[25],
            md_bg_color=[0.15, 0.15, 0.15, 0.95]
        )
        
        # Заголовок
        welcome_label = MDLabel(
            text="драсте",
            theme_text_color='Custom',
            text_color=[0.95, 0.95, 0.95, 1],
            font_style="H4",
            halign='center',
            size_hint_y=None,
            height=60
        )
        card.add_widget(welcome_label)
        
        subtitle_label = MDLabel(
            text="Войди или создай акк",
            theme_text_color='Custom',
            text_color=[0.7, 0.7, 0.7, 1],
            font_style="Body1",
            halign='center',
            size_hint_y=None,
            height=40
        )
        card.add_widget(subtitle_label)
        
        # Поля ввода
        self.email = MDTextField(
            hint_text="email твой введи 📧",
            size_hint_y=None,
            height=50,
            mode="rectangle",
            line_color_normal=[0.4, 0.2, 0.6, 1],
            line_color_focus=[0.5, 0.3, 0.7, 1],
            helper_text="Поддерживаются эмодзи в полях ✨",
            helper_text_mode="on_focus"
        )
        self.password = MDTextField(
            hint_text="пароль введи 🔒",
            password=True,
            size_hint_y=None,
            height=50,
            mode="rectangle",
            line_color_normal=[0.4, 0.2, 0.6, 1],
            line_color_focus=[0.5, 0.3, 0.7, 1]
        )
        
        card.add_widget(self.email)
        card.add_widget(self.password)
        
        # Кнопки
        login_btn = MDRaisedButton(
            text="Войти",
            size_hint_y=None,
            height=50,
            md_bg_color=[0.35, 0.15, 0.5, 1],
            theme_text_color="Custom",
            text_color=[1, 1, 1, 1],
            elevation=4,
            on_press=self.login
        )
        
        register_btn = MDRaisedButton(
            text="Зарегаться",
            size_hint_y=None,
            height=50,
            md_bg_color=[0.1, 0.4, 0.35, 1],
            theme_text_color="Custom",
            text_color=[1, 1, 1, 1],
            elevation=4,
            on_press=self.register
        )
        
        card.add_widget(login_btn)
        card.add_widget(register_btn)
        
        main_content.add_widget(card)
        layout.add_widget(main_content)
        self.add_widget(layout)

    def login(self, instance):
        """Обработка входа пользователя через Firebase."""
        email = self.email.text.strip()
        password = self.password.text.strip()

        if not email or not password:
            self.show_error_dialog("Заполните все поля")
            return
        
        if not validate_email(email):
            self.show_error_dialog("Введите корректный email адрес")
            return

        try:
            uid, id_token = Auth.authenticate_user(email, password)
            if uid and id_token:
                self.app.current_user = uid  # UID вместо username
                self.app.user_role = 'user'  # Все пользователи - user, админки нет
                self.app.auth_token = id_token  # Session key - ID token
                self.manager.current = 'main'
                self.show_success_dialog(f"Добро пожаловать, {email}!")
            else:
                self.show_error_dialog("Ошибка входа: Неверные данные для входа")
        except Exception as e:
            error_msg = str(e)
            if "INVALID_LOGIN_CREDENTIALS" in error_msg:
                self.show_error_dialog("Неверный email или пароль. Проверьте правильность введенных данных.")
            else:
                self.show_error_dialog(f"Ошибка входа: {error_msg}")

    def register(self, instance):
        """Обработка регистрации нового пользователя через Firebase."""
        email = self.email.text.strip()
        password = self.password.text.strip()

        if not email or not password:
            self.show_error_dialog("Заполни все поля")
            return
        
        if not validate_email(email):
            self.show_error_dialog("Введите корректный email адрес")
            return

        if len(password) < 6:  # Firebase требует минимум 6 символов
            self.show_error_dialog("Пароль должен содержать минимум 6 символов")
            return

        # Показываем пользовательское соглашение
        self.show_terms_dialog(email, password)
    
    def show_terms_dialog(self, email, password):
        """Показывает диалог с пользовательским соглашением."""
        terms_text = """
ПОЛЬЗОВАТЕЛЬСКОЕ СОГЛАШЕНИЕ

1. ОБЩИЕ ПОЛОЖЕНИЯ
Регистрируясь в приложении "Масяня App", вы соглашаетесь с условиями данного соглашения.

2. ОБРАБОТКА ПЕРСОНАЛЬНЫХ ДАННЫХ
• Мы собираем ваш email и храним информацию профиля
• Данные используются только для работы приложения
• Мы не передаем данные третьим лицам

3. ПРАВИЛА ИСПОЛЬЗОВАНИЯ
• Запрещено размещать незаконный контент
• Запрещены оскорбления других пользователей
• Соблюдайте авторские права

4. ОТВЕТСТВЕННОСТЬ 
• Приложение предоставляется "как есть"
• Разработчики не несут ответственности за потерю данных

5. БЕЗОПАСНОСТЬ ЕЕЕЕЕЕ
• Это навайбкоденное приложение (claude) тут никакого шифрования и тд нету 
это фанатский проект для масяни . короч все наверона ваши всякие там переписки прочитат могут даа

 Нажимая "Принимаю", вы подтверждаете, что прочитали и согласны с условиями.
        """
        
        dialog = MDDialog(
            title="📋 Пользовательское соглашение",
            text=terms_text,
            size_hint=(0.9, 0.9),
            buttons=[
                MDFlatButton(
                    text="Отмена",
                    on_press=lambda x: dialog.dismiss()
                ),
                MDRaisedButton(
                    text="Принимаю ✓",
                    md_bg_color=[0.1, 0.4, 0.35, 1],
                    on_press=lambda x: self._handle_terms_acceptance(dialog, email, password)
                )
            ]
        )
        dialog.open()
    
    def _handle_terms_acceptance(self, dialog, email, password):
        """Обрабатывает принятие пользовательского соглашения и запускает регистрацию."""
        dialog.dismiss()
        
        try:
            uid = Auth.create_user(email, password)
            if uid:
                # Firebase уже хранит email и пароль, не нужно дублировать в таблицу users
                # Отправляем код подтверждения
                
                # Режим разработки: пропускаем верификацию email если SMTP не настроен
                dev_mode = os.getenv('DEV_MODE', 'false').lower() == 'true'
                
                try:
                    email_sent = send_verification_code(email)
                except Exception as e:
                    print(f"[REGISTRATION ERROR] Ошибка отправки кода: {e}")
                    email_sent = False
                
                if email_sent:
                    self.show_success_dialog(f"✉️ Код подтверждения отправлен на {email}\n\nПроверьте свою почту и введите 5-значный код на следующем экране.")
                    # Переходим на экран подтверждения
                    try:
                        verification_screen = self.manager.get_screen('verification')
                        verification_screen.set_email(email)
                        self.manager.current = 'verification'
                    except Exception as e:
                        print(f"[REGISTRATION ERROR] Ошибка перехода на экран верификации: {e}")
                        self.show_error_dialog(f"Код отправлен, но произошла ошибка интерфейса. Попробуйте войти и повторно запросить код.")
                elif dev_mode:
                    # Режим разработки: пропускаем проверку email
                    print("[DEV MODE] ⚠️ Пропуск email-верификацию (режим разработки)")
                    try:
                        # Помечаем email как подтверждённый
                        conn = sqlite3.connect('masya_app.db')
                        c = conn.cursor()
                        c.execute('''INSERT INTO user_verification (email, code, code_expires_at, verified)
                                     VALUES (?, '00000', 0, 1)
                                     ON CONFLICT(email) DO UPDATE SET verified=1''',
                                  (email,))
                        conn.commit()
                        conn.close()
                        self.show_success_dialog("✅ Регистрация успешна!\n\n(режим разработки, email не проверялся)")
                        self.manager.current = 'login'
                    except Exception as e:
                        print(f"[DEV MODE ERROR] Ошибка сохранения верификации: {e}")
                        self.show_error_dialog(f"Регистрация выполнена, но произошла ошибка сохранения. Код: {str(e)[:100]}")
                else:
                    self.show_error_dialog("❌ Ошибка отправки кода подтверждения.\n\n" + 
                                         "Возможные причины:\n" +
                                         "• Проверьте настройки SMTP в .env файле\n" +
                                         "• Убедитесь, что используете App Password для Gmail\n" +
                                         "• Проверьте подключение к интернету\n\n" +
                                         "Или включите DEV_MODE=true в .env для тестирования без email")
            else:
                self.show_error_dialog("❌ Ошибка регистрации\n\nПользователь с таким email уже существует или произошла ошибка сервера Firebase.")
        except Exception as e:
            print(f"[REGISTRATION ERROR] Критическая ошибка регистрации: {e}")
            import traceback
            traceback.print_exc()
            self.show_error_dialog(f"❌ Критическая ошибка регистрации\n\n{str(e)[:200]}\n\nПроверьте консоль для подробностей.")
    
    def show_error_dialog(self, message):
        """Показывает диалог ошибки."""
        dialog = MDDialog(
            title="❌ Ошибка",
            text=message,
            buttons=[
                MDFlatButton(
                    text="ОК",
                    on_press=lambda x: dialog.dismiss()
                )
            ]
        )
        dialog.open()
    
    def show_success_dialog(self, message):
        """Показывает диалог успеха."""
        dialog = MDDialog(
            title="✅ Успешно",
            text=message,
            buttons=[
                MDFlatButton(
                    text="ОК",
                    on_press=lambda x: dialog.dismiss()
                )
            ]
        )
        dialog.open()




class MainScreen(Screen):
    """Главный экран приложения с вкладками."""
    def __init__(self, app, **kwargs):
        super().__init__(**kwargs)
        self.app = app
        
        root_layout = FloatLayout()
        
        layout = BoxLayout(orientation='vertical', padding=0, spacing=0)
        
        # Современный тулбар в новой цветовой гамме
        self.setup_toolbar(layout)
        
        # Табы с новыми цветами
        self.tabs = MDTabs(
            background_color=[0.15, 0.15, 0.15, 1],  # Темный фон
            tab_indicator_anim=True,
            tab_indicator_height="3dp",
            indicator_color=[0.4, 0.2, 0.6, 1],  # Фиолетовый индикатор
            text_color_normal=[0.6, 0.6, 0.6, 1],    # Неактивный текст - серый
            text_color_active=[0.95, 0.95, 0.95, 1],  # Активный текст - белый
            tab_hint_x=True  # Этот параметр распределяет вкладки равномерно по ширине
        )
        
        
        # Добавляем вкладки с правильными цветами текста
        gallery_tab = GalleryTab(app=self.app, title="Галерея", icon="camera")
        games_tab = GamesTab(app=self.app, title="Игры", icon="gamepad")
        chat_tab = ChatTab(app=self.app, title="Чат", icon="chat")

        self.tabs.add_widget(gallery_tab)
        self.tabs.add_widget(games_tab)
        self.tabs.add_widget(chat_tab)
        
        layout.add_widget(self.tabs)
        root_layout.add_widget(layout)
        self.add_widget(root_layout)
        

    def go_to_settings(self):
        """Переходит на экран настроек."""
        self.manager.current = 'settings'
    
    def setup_toolbar(self, layout):
        """Настройка тулбара."""
        # Получаем отображаемое имя пользователя
        if self.app.current_user:
            user_profile = load_user_profile(self.app.current_user)
            if user_profile and user_profile.get('display_name') and user_profile['display_name'].strip():
                username_text = f"Привет, {user_profile['display_name']}!"
            else:
                try:
                    user_email = firebase_config.get_user_email_by_uid(self.app.current_user)
                    if user_email:
                        email_name = user_email.split('@')[0]
                        username_text = f"Привет, {email_name}!"
                    else:
                        username_text = "Привет, Пользователь!"
                except:
                    username_text = "Привет, Пользователь!"
        else:
            username_text = "масяня App"

        # Формируем кнопки
        right_actions = [
            ['lightbulb-on', lambda x: self.app.facts_notifier.show_fact_dialog(), "Случайный факт"],
            ['information', lambda x: self.show_about(), "О разработчике"],
            ['account', lambda x: self.go_to_profile(), "Профиль"],
            ['logout', lambda x: self.logout(), "Выйти"],
            ['cog', lambda x: self.go_to_settings(), "Настройки"]
        ]
        
        # ПРОВЕРКА АДМИНА - исправленная версия
        print(f"DEBUG setup_toolbar: current_user = {self.app.current_user}")
        if self.app.current_user:
            is_admin_user = is_admin(self.app.current_user)
            print(f"DEBUG setup_toolbar: is_admin = {is_admin_user}")
            if is_admin_user:
                # Добавляем кнопку админки В НАЧАЛО списка
                right_actions.insert(0, ['shield-crown', lambda x: self.go_to_admin(), "Админ-панель"])
                print("DEBUG setup_toolbar: Admin button added to toolbar!")

        self.toolbar = MDTopAppBar(
            title=username_text,
            right_action_items=right_actions,
            elevation=3,
            md_bg_color=[0.3, 0.1, 0.4, 1],  # Фиолетовый
            specific_text_color=[1, 1, 1, 1]  # Белый текст и иконки
        )
        layout.add_widget(self.toolbar)

    def show_about(self):
        """Показывает информацию о разработчике."""
        about_text = """
👨‍💻 Разработчик: лазарев ким алексеевич , команда Anthropic , High-Flyer AI , xAI.

🎓 ученик МБОУ СОШ N2 Г. чебоксары
📚 Специальность: эммммм ну в художку и на флейту ходил
📧 Email: lazarevkim7@gmail.com

🌟 О проекте:
• Создано с любовью к Масяне
• Использованы технологии: Python, Kivy, Firebase
• Версия: glow 1.0.0 (первый релиз)

Безопасность:
никакой защиты данных
Пользовательское соглашение
Система подтверждения email

соцсети (личные типа тг не палю):
roblox:KNMLazarus1488masa (lamasula)
youtube:@spidlichers , @knmlazarus 

© 2024 Masyanya App. никаких прав берите чо хотите и как хотите.
"""
        
        dialog = MDDialog(
            title="ℹ️ О разработчике",
            text=about_text,
            size_hint=(0.8, None),
            buttons=[
                MDFlatButton(
                    text="Закрыть",
                    on_press=lambda x: dialog.dismiss()
                )
            ]
        )
        dialog.open()

    def show_download_dialog(self):
        """Показывает диалог для скачивания медиафайлов."""
        # Создаем контент диалога
        content = BoxLayout(orientation='vertical', spacing=dp(15), size_hint_y=None, height=dp(200))
        
        # Поле для ввода URL
        self.url_field = MDTextField(
            hint_text="Введите URL медиафайла (фото или музыка)",
            helper_text="Поддерживаются форматы: JPEG, PNG, MP3, AAC",
            helper_text_mode="on_focus",
            size_hint_y=None,
            height=dp(60)
        )
        content.add_widget(self.url_field)
        
        # Индикатор прогресса (изначально скрыт)
        self.progress_bar = MDProgressBar(
            size_hint_y=None,
            height=dp(4),
            opacity=0
        )
        content.add_widget(self.progress_bar)
        
        # Лейбл для статуса
        self.status_label = MDLabel(
            text="",
            size_hint_y=None,
            height=dp(30),
            theme_text_color="Custom",
            text_color=[0.7, 0.7, 0.7, 1]
        )
        content.add_widget(self.status_label)
        
        # Создаем диалог
        self.download_dialog = MDDialog(
            title="📥 Скачать медиафайл",
            type="custom",
            content_cls=content,
            size_hint=(0.8, None),
            buttons=[
                MDFlatButton(
                    text="Отмена",
                    on_press=lambda x: self.download_dialog.dismiss()
                ),
                MDRaisedButton(
                    text="Скачать",
                    md_bg_color=[0.4, 0.2, 0.6, 1],
                    on_press=lambda x: self.start_download()
                )
            ]
        )
        self.download_dialog.open()
    
    def start_download(self):
        """Начинает процесс скачивания файла."""
        url = self.url_field.text.strip()
        
        if not url:
            self.show_snackbar("Введите URL файла")
            return
        
        # Показываем прогресс
        self.progress_bar.opacity = 1
        self.status_label.text = "Проверка URL..."
        
        # Запускаем скачивание в отдельном потоке
        def download_thread():
            try:
                # Проверяем интернет соединение
                if not self.app.download_manager.check_internet_connection():
                    Clock.schedule_once(lambda dt: self.download_error("Нет подключения к интернету"))
                    return
                
                # Получаем информацию о файле
                Clock.schedule_once(lambda dt: setattr(self.status_label, 'text', "Получение информации о файле..."))
                content_info = self.app.download_manager.get_content_info(url)
                
                if not content_info['success']:
                    Clock.schedule_once(lambda dt: self.download_error(content_info['error']))
                    return
                
                filename = content_info['filename']
                file_type = self.app.download_manager.get_file_type(filename)
                
                if file_type not in ['image', 'audio']:
                    Clock.schedule_once(lambda dt: self.download_error("Неподдерживаемый тип файла. Поддерживаются только изображения и аудио."))
                    return
                
                # Проверяем место на диске
                if not self.app.download_manager.check_disk_space():
                    Clock.schedule_once(lambda dt: self.download_error("Недостаточно места на диске"))
                    return
                
                # Начинаем скачивание
                Clock.schedule_once(lambda dt: setattr(self.status_label, 'text', f"Скачивание {filename}..."))
                
                self.app.download_manager.download_file(
                    url=url,
                    filename=filename,
                    progress_callback=self.update_progress,
                    success_callback=self.download_success,
                    error_callback=self.download_error
                )
                
            except Exception as e:
                Clock.schedule_once(lambda dt: self.download_error(f"Ошибка: {str(e)}"))
        
        threading.Thread(target=download_thread, daemon=True).start()
    
    def update_progress(self, progress):
        """Обновляет индикатор прогресса."""
        def update_ui(dt):
            self.progress_bar.value = progress
            self.status_label.text = f"Скачивание... {progress:.1f}%"
        Clock.schedule_once(update_ui)
    
    def download_success(self, filepath):
        """Вызывается при успешном скачивании."""
        def update_ui(dt):
            self.progress_bar.opacity = 0
            self.status_label.text = f"✅ Файл сохранен: {os.path.basename(filepath)}"
            self.show_snackbar(f"Файл успешно скачан: {os.path.basename(filepath)}")
            # Закрываем диалог через 2 секунды
            Clock.schedule_once(lambda dt: self.download_dialog.dismiss(), 2)
        Clock.schedule_once(update_ui)
    
    def download_error(self, error_message):
        """Вызывается при ошибке скачивания."""
        def update_ui(dt):
            self.progress_bar.opacity = 0
            self.status_label.text = f"❌ {error_message}"
            self.show_snackbar(f"Ошибка: {error_message}")
        Clock.schedule_once(update_ui)
    
    def show_snackbar(self, message):
        """Показывает уведомление."""
        snackbar = Snackbar(
            text=message,
            snackbar_x="10dp",
            snackbar_y="10dp",
            size_hint_x=(Window.width - (dp(10) * 2)) / Window.width
        )
        snackbar.open()

    def go_to_admin(self):
        """Переходит в админ-панель."""
        self.manager.current = 'admin'

    def go_to_profile(self):
        self.manager.current = 'profile'
    
    def on_enter(self):
        """Вызывается при входе на экран - обновляем тулбар."""
        self.refresh_toolbar()
    
    def logout(self):
        """Выход из приложения."""
        self.app.logout()
    
    def refresh_toolbar(self):
        """Обновляет заголовок тулбара с актуальным именем пользователя."""
        if self.app.current_user:
            user_profile = load_user_profile(self.app.current_user)
            if user_profile and user_profile.get('display_name') and user_profile['display_name'].strip():
                username_text = f"Привет, {user_profile['display_name']}!"
            else:
                # Пытаемся получить email пользователя из Firebase
                try:
                    user_email = firebase_config.get_user_email_by_uid(self.app.current_user)
                    if user_email:
                        # Показываем только часть email до @
                        email_name = user_email.split('@')[0]
                        username_text = f"Привет, {email_name}!"
                    else:
                        username_text = "Привет, Пользователь!"
                except:
                    username_text = "Привет, Пользователь!"
        else:
            username_text = "масяня App"
        
        self.toolbar.title = username_text
        
        # ВАЖНО: Пересоздаём right_action_items при обновлении тулбара
        right_actions = [
            ['lightbulb-on', lambda x: self.app.facts_notifier.show_fact_dialog(), "Случайный факт"],
            ['information', lambda x: self.show_about(), "О разработчике"],
            ['account', lambda x: self.go_to_profile(), "Профиль"],
            ['logout', lambda x: self.logout(), "Выйти"],
            ['cog', lambda x: self.go_to_settings(), "Настройки"]
        ]
        
        # Проверяем админа при каждом обновлении
        if self.app.current_user:
            is_admin_user = is_admin(self.app.current_user)
            print(f"DEBUG refresh_toolbar: is_admin = {is_admin_user}")
            if is_admin_user:
                right_actions.insert(0, ['shield-crown', lambda x: self.go_to_admin(), "Админ-панель"])
                print("DEBUG refresh_toolbar: Admin button re-added!")
        
        self.toolbar.right_action_items = right_actions


class ProfileScreen(Screen):
    """Экран профиля пользователя: имя, описание, аватар, любимая музыка."""
    def __init__(self, app, **kwargs):
        super().__init__(**kwargs)
        self.app = app
        self.file_manager = None
        self.file_callback = None

        layout = BoxLayout(orientation='vertical', padding=0, spacing=0)

        toolbar = MDTopAppBar(
            title="👤 Профиль",
            left_action_items=[["arrow-left", lambda x: self.go_back()]],
            elevation=3,
            md_bg_color=[0.3, 0.1, 0.4, 1],
            specific_text_color=[1, 1, 1, 1]
        )
        layout.add_widget(toolbar)

        scroll = ScrollView()
        content = BoxLayout(orientation='vertical', padding=20, spacing=20, size_hint_y=None)
        content.bind(minimum_height=content.setter('height'))

        self.name_field = MDTextField(
            hint_text="Имя (можно использовать эмодзи 😊)", 
            size_hint_y=None, 
            height=50, 
            mode="rectangle",
            helper_text="Поддерживаются эмодзи: 😀 🎉 🚀 💖 🎮",
            helper_text_mode="on_focus"
        )
        self.bio_field = MDTextField(
            hint_text="Описание (можно использовать эмодзи ✨)", 
            size_hint_y=None, 
            height=50, 
            mode="rectangle",
            helper_text="Поддерживаются эмодзи: ✨ 🌟 💫 🎯 🎨",
            helper_text_mode="on_focus"
        )

        avatar_row = BoxLayout(orientation='horizontal', spacing=10, size_hint_y=None, height=50)
        self.avatar_label = MDLabel(text="Аватар: не выбран", halign='left')
        avatar_btn = MDRaisedButton(text="Выбрать аватар", on_press=lambda x: self.open_file_manager(self.on_avatar_chosen))
        avatar_row.add_widget(self.avatar_label)
        avatar_row.add_widget(avatar_btn)

        music_row = BoxLayout(orientation='horizontal', spacing=10, size_hint_y=None, height=50)
        self.music_label = MDLabel(text="Музыка: не выбрана", halign='left')
        music_btn = MDRaisedButton(text="Выбрать музыку", on_press=lambda x: self.open_file_manager(self.on_music_chosen))
        music_row.add_widget(self.music_label)
        music_row.add_widget(music_btn)

        save_btn = MDRaisedButton(text="Сохранить", md_bg_color=[0.1, 0.4, 0.35, 1], text_color=[1,1,1,1], on_press=self.save_profile)
        preview_btn = MDRaisedButton(text="Предпросмотр", md_bg_color=[0.4, 0.2, 0.6, 1], text_color=[1,1,1,1], on_press=self.preview_profile)

        content.add_widget(self.name_field)
        content.add_widget(self.bio_field)
        content.add_widget(avatar_row)
        content.add_widget(music_row)
        content.add_widget(save_btn)
        content.add_widget(preview_btn)

        scroll.add_widget(content)
        layout.add_widget(scroll)
        self.add_widget(layout)

        Clock.schedule_once(lambda dt: self.load_profile_into_ui(), 0)

    def go_back(self):
        self.manager.current = 'main'

    def open_file_manager(self, callback):
        self.file_callback = callback
        if not self.file_manager:
            self.file_manager = MDFileManager(select_path=self._select_path, exit_manager=self._close_manager)
        self.file_manager.show(os.getcwd())

    def _select_path(self, path):
        if self.file_callback:
            self.file_callback(path)
        self._close_manager()

    def _close_manager(self, *args):
        if self.file_manager:
            self.file_manager.close()

    def on_avatar_chosen(self, path):
        self.avatar_label.text = f"Аватар: {os.path.basename(path)}"
        self._avatar_path = path

    def on_music_chosen(self, path):
        self.music_label.text = f"Музыка: {os.path.basename(path)}"
        self._music_path = path

    def load_profile_into_ui(self):
        self._avatar_path = ''
        self._music_path = ''
        uid = self.app.current_user
        if not uid:
            return
        data = load_user_profile(uid)
        if not data:
            return
        self.name_field.text = data.get('display_name', '')
        self.bio_field.text = data.get('bio', '')
        self._avatar_path = data.get('avatar_path', '') or ''
        self._music_path = data.get('favorite_music_path', '') or ''
        if self._avatar_path:
            self.avatar_label.text = f"Аватар: {os.path.basename(self._avatar_path)}"
        if self._music_path:
            self.music_label.text = f"Музыка: {os.path.basename(self._music_path)}"

    def save_profile(self, *args):
        uid = self.app.current_user
        if not uid:
            self._show_dialog("Ошибка", "Вы не авторизованы")
            return
        ok = save_user_profile(
            uid=uid,
            display_name=self.name_field.text.strip(),
            bio=self.bio_field.text.strip(),
            avatar_path=getattr(self, '_avatar_path', ''),
            favorite_music_path=getattr(self, '_music_path', '')
        )
        if ok:
            self._show_dialog("Готово", "Профиль сохранён")
            # Обновляем тулбар на главном экране
            main_screen = self.manager.get_screen('main')
            if hasattr(main_screen, 'refresh_toolbar'):
                main_screen.refresh_toolbar()
        else:
            self._show_dialog("Ошибка", "Не удалось сохранить профиль")

    def preview_profile(self, *args):
        """Открывает предпросмотр собственного профиля."""
        preview_screen = self.manager.get_screen('profile_preview')
        preview_screen.set_friend_uid(self.app.current_user)  # Используем свой UID
        self.manager.current = 'profile_preview'
    
    def _show_dialog(self, title, text):
        dialog = MDDialog(title=title, text=text, buttons=[MDFlatButton(text="ОК", on_press=lambda x: dialog.dismiss())])
        dialog.open()


if __name__ == '__main__':
    MasyaApp().run()