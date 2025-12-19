import os
import json
import requests
import sqlite3

# Опционально: Firebase Admin SDK (для серверных задач). На мобильных платформах обычно НЕ используется.
try:
    import firebase_admin
    from firebase_admin import credentials, auth as admin_auth
except Exception:
    firebase_admin = None
    admin_auth = None


FIREBASE_REST_BASE = "https://identitytoolkit.googleapis.com/v1"


class FirebaseAuthError(Exception):
    """Ошибка аутентификации Firebase через REST."""

    def __init__(self, code: str, message: str, http_status: int | None = None):
        super().__init__(message)
        self.code = code
        self.http_status = http_status


def _load_api_key() -> str:
    """Возвращает Firebase Web API Key.

    Источники, по приоритету:
    1) env FIREBASE_WEB_API_KEY
    2) файл firebase_api_key.txt в корне проекта
    """
    api_key = os.getenv("FIREBASE_WEB_API_KEY", "").strip()
    if api_key:
        return api_key
    file_path = os.path.join(os.getcwd(), "firebase_api_key.txt")
    if os.path.exists(file_path):
        with open(file_path, "r", encoding="utf-8") as f:
            return f.read().strip()
    raise RuntimeError(
        "Не найден Firebase Web API Key. Установите переменную окружения FIREBASE_WEB_API_KEY "
        "или создайте файл firebase_api_key.txt с ключом."
    )


def initialize_firebase_admin_if_possible():
    """Пытается инициализировать Firebase Admin SDK, если доступен service account key.

    Безопасно для сред, где Admin SDK недоступен (Android/iOS).
    """
    if firebase_admin is None:
        return False
    try:
        if not firebase_admin._apps:
            cred_path = os.getenv('FIREBASE_CRED_PATH', '').strip()
            if cred_path and os.path.exists(cred_path):
                cred = credentials.Certificate(cred_path)
                firebase_admin.initialize_app(cred)
                return True
        return True if firebase_admin._apps else False
    except Exception:
        return False


def sign_up_with_email_and_password(email: str, password: str) -> dict:
    """Регистрация пользователя через REST. Возвращает dict с полями idToken, localId и т.д."""
    api_key = _load_api_key()
    url = f"{FIREBASE_REST_BASE}/accounts:signUp?key={api_key}"
    payload = {"email": email, "password": password, "returnSecureToken": True}
    resp = requests.post(url, json=payload, timeout=15)
    if resp.ok:
        return resp.json()
    try:
        err = resp.json().get("error", {})
        code = (err.get("message") or "UNKNOWN_ERROR").strip()
    except Exception:
        code = "UNKNOWN_ERROR"
    raise FirebaseAuthError(code=code, message=f"signUp failed: {code}", http_status=resp.status_code)


def sign_in_with_email_and_password(email: str, password: str) -> dict:
    """Логин пользователя через REST. Возвращает dict с полями idToken, localId и т.д."""
    api_key = _load_api_key()
    url = f"{FIREBASE_REST_BASE}/accounts:signInWithPassword?key={api_key}"
    payload = {"email": email, "password": password, "returnSecureToken": True}
    resp = requests.post(url, json=payload, timeout=15)
    if resp.ok:
        return resp.json()
    try:
        err = resp.json().get("error", {})
        code = (err.get("message") or "UNKNOWN_ERROR").strip()
    except Exception:
        code = "UNKNOWN_ERROR"
    raise FirebaseAuthError(code=code, message=f"signIn failed: {code}", http_status=resp.status_code)


def lookup_account_by_id_token(id_token: str) -> dict | None:
    """Проверяет валидность idToken и возвращает данные аккаунта, либо None."""
    api_key = _load_api_key()
    url = f"{FIREBASE_REST_BASE}/accounts:lookup?key={api_key}"
    resp = requests.post(url, json={"idToken": id_token}, timeout=15)
    if resp.ok:
        data = resp.json()
        users = data.get("users") or []
        return users[0] if users else None
    return None


def verify_id_token(id_token: str) -> str | None:
    """Возвращает UID, если idToken действителен, иначе None."""
    account = lookup_account_by_id_token(id_token)
    if account and account.get("localId"):
        return account["localId"]
    return None


def get_user_email_by_uid(uid: str) -> str | None:
    """Возвращает email по UID.
    
    Таблица users удалена - используем только Firebase Admin SDK.
    """
    try:
        # Пробуем через Admin SDK
        if admin_auth and initialize_firebase_admin_if_possible():
            try:
                user = admin_auth.get_user(uid)
                print(f"DEBUG: Found user email through Admin SDK: {user.email}")
                return user.email
            except Exception as e:
                print(f"DEBUG: Admin SDK error: {e}")
        
        # Если Admin SDK недоступен, проверяем похож ли uid на email
        if '@' in uid:
            print(f"DEBUG: Using uid as email: {uid}")
            return uid
        
        print(f"DEBUG: No email found for uid {uid}")
        return None
    except Exception as e:
        print(f"DEBUG: Error in get_user_email_by_uid: {e}")
        return None
