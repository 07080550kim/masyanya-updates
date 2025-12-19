import sqlite3
import datetime
from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView
from kivymd.uix.toolbar import MDTopAppBar
from kivymd.uix.label import MDLabel
from kivymd.uix.button import MDRaisedButton, MDFlatButton
from kivymd.uix.dialog import MDDialog
from kivymd.uix.textfield import MDTextField
from kivymd.uix.card import MDCard
from kivymd.uix.selectioncontrol import MDCheckbox


ADMIN_EMAIL = "lazarevkim7@gmail.com"

# Список администраторов по UID (для случаев, когда email недоступен)
ADMIN_UIDS = [
    "Ek8Olp5Ni5XTMZtNDaLgoLRMwTB3",  # Новый админ
    "WvTyHDLDAMfVuKfvbJzlE3WhrNG3",  # Основной администратор
]


def is_admin(uid: str) -> bool:
    """Проверяет, является ли пользователь администратором."""
    try:
        # Сначала проверяем по UID
        if uid in ADMIN_UIDS:
            print(f"DEBUG is_admin: uid={uid} is admin by UID")
            return True
        
        # Затем проверяем по email
        import firebase_config
        email = firebase_config.get_user_email_by_uid(uid)
        is_admin_by_email = email == ADMIN_EMAIL
        print(f"DEBUG is_admin: uid={uid}, email={email}, is_admin={is_admin_by_email}")
        return is_admin_by_email
    except Exception as e:
        print(f"DEBUG is_admin ERROR: {e}")
        return False


def get_all_users():
    """Получает список всех пользователей."""
    try:
        conn = sqlite3.connect('masya_app.db')
        c = conn.cursor()
        
        # Получаем всех пользователей из user_verification (там email и статус верификации)
        c.execute('SELECT DISTINCT email, verified FROM user_verification ORDER BY email')
        email_rows = c.fetchall()
        
        print(f"[ADMIN DEBUG] Найдено пользователей в user_verification: {len(email_rows)}")
        
        users = []
        
        for row in email_rows:
            email = row[0]
            verified = row[1]
            
            # Используем email как UID (так как таблицы не связаны)
            users.append({
                'uid': email,
                'display_name': email.split('@')[0],  # Используем часть email до @
                'bio': f"Верифицирован" if verified else "Не верифицирован",
                'email': email
            })
        
        conn.close()
        
        print(f"[ADMIN] Найдено пользователей: {len(users)}")
        return users
    except Exception as e:
        print(f"Ошибка получения пользователей: {e}")
        import traceback
        traceback.print_exc()
        return []


def send_global_notification(message: str) -> bool:
    """Отправляет глобальное уведомление всем пользователям."""
    try:
        conn = sqlite3.connect('masya_app.db')
        c = conn.cursor()
        now = datetime.datetime.utcnow().isoformat()
        c.execute('INSERT INTO notifications (message, timestamp) VALUES (?, ?)', 
                  (message, now))
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"Ошибка отправки уведомления: {e}")
        return False


def get_notifications(limit: int = 10):
    """Получает последние уведомления."""
    try:
        conn = sqlite3.connect('masya_app.db')
        c = conn.cursor()
        c.execute('SELECT id, message, timestamp FROM notifications ORDER BY timestamp DESC LIMIT ?', 
                  (limit,))
        notifications = []
        for row in c.fetchall():
            notifications.append({
                'id': row[0],
                'message': row[1],
                'timestamp': row[2]
            })
        conn.close()
        return notifications
    except Exception as e:
        print(f"Ошибка получения уведомлений: {e}")
        return []


def delete_notification(notif_id: int) -> bool:
    """Удаляет уведомление."""
    try:
        conn = sqlite3.connect('masya_app.db')
        c = conn.cursor()
        c.execute('DELETE FROM notifications WHERE id = ?', (notif_id,))
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"Ошибка удаления уведомления: {e}")
        return False


def toggle_user_verification(email: str, verified: bool) -> bool:
    """Переключает статус верификации пользователя."""
    try:
        conn = sqlite3.connect('masya_app.db')
        c = conn.cursor()
        c.execute('UPDATE user_verification SET verified = ? WHERE email = ?', 
                  (1 if verified else 0, email))
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"Ошибка изменения статуса верификации: {e}")
        return False


class AdminPanel(Screen):
    """Админ-панель для управления приложением."""
    
    def __init__(self, app, **kwargs):
        super().__init__(**kwargs)
        self.app = app
        self.selected_users = set()
        
        layout = BoxLayout(orientation='vertical', padding=0, spacing=0)
        
        toolbar = MDTopAppBar(
            title="🔐 Админ-панель",
            left_action_items=[["arrow-left", lambda x: self.go_back()]],
            elevation=3,
            md_bg_color=[0.8, 0.1, 0.1, 1],  # Красный цвет для админки
            specific_text_color=[1, 1, 1, 1]
        )
        layout.add_widget(toolbar)
        
        scroll = ScrollView()
        content = BoxLayout(orientation='vertical', padding=20, spacing=20, size_hint_y=None)
        content.bind(minimum_height=content.setter('height'))
        
        # Секция глобальных уведомлений
        notif_card = MDCard(
            padding=20,
            spacing=15,
            orientation='vertical',
            size_hint_y=None,
            height=250,
            elevation=4,
            radius=[20],
            md_bg_color=[0.18, 0.18, 0.18, 1]
        )
        
        notif_title = MDLabel(
            text="📢 Глобальные уведомления",
            font_style="H6",
            size_hint_y=None,
            height=30
        )
        
        self.notif_field = MDTextField(
            hint_text="Текст уведомления для всех пользователей",
            mode="rectangle",
            multiline=True,
            size_hint_y=None,
            height=80
        )
        
        notif_btn = MDRaisedButton(
            text="Отправить всем",
            md_bg_color=[0.8, 0.3, 0.1, 1],
            text_color=[1, 1, 1, 1],
            size_hint_y=None,
            height=50,
            on_press=self.send_notification
        )
        
        view_notif_btn = MDFlatButton(
            text="Просмотр уведомлений",
            on_press=self.view_notifications
        )
        
        notif_card.add_widget(notif_title)
        notif_card.add_widget(self.notif_field)
        notif_card.add_widget(notif_btn)
        notif_card.add_widget(view_notif_btn)
        content.add_widget(notif_card)
        
        # Секция управления пользователями
        users_card = MDCard(
            padding=20,
            spacing=15,
            orientation='vertical',
            size_hint_y=None,
            height=150,
            elevation=4,
            radius=[20],
            md_bg_color=[0.18, 0.18, 0.18, 1]
        )
        
        users_title = MDLabel(
            text="👥 Управление пользователями",
            font_style="H6",
            size_hint_y=None,
            height=30
        )
        
        users_btn = MDRaisedButton(
            text="Список пользователей",
            md_bg_color=[0.2, 0.4, 0.8, 1],
            text_color=[1, 1, 1, 1],
            size_hint_y=None,
            height=50,
            on_press=self.show_users
        )
        
        users_card.add_widget(users_title)
        users_card.add_widget(users_btn)
        content.add_widget(users_card)
        
        # Секция массовых действий
        actions_card = MDCard(
            padding=20,
            spacing=15,
            orientation='vertical',
            size_hint_y=None,
            height=180,
            elevation=4,
            radius=[20],
            md_bg_color=[0.18, 0.18, 0.18, 1]
        )
        
        actions_title = MDLabel(
            text="⚡ Массовые действия",
            font_style="H6",
            size_hint_y=None,
            height=30
        )
        
        verify_btn = MDRaisedButton(
            text="Верифицировать выбранных",
            md_bg_color=[0.1, 0.6, 0.3, 1],
            text_color=[1, 1, 1, 1],
            size_hint_y=None,
            height=50,
            on_press=self.verify_selected
        )
        
        unverify_btn = MDRaisedButton(
            text="Снять верификацию",
            md_bg_color=[0.6, 0.3, 0.1, 1],
            text_color=[1, 1, 1, 1],
            size_hint_y=None,
            height=50,
            on_press=self.unverify_selected
        )
        
        actions_card.add_widget(actions_title)
        actions_card.add_widget(verify_btn)
        actions_card.add_widget(unverify_btn)
        content.add_widget(actions_card)
        
        scroll.add_widget(content)
        layout.add_widget(scroll)
        self.add_widget(layout)
    
    def go_back(self):
        self.manager.current = 'main'
    
    def send_notification(self, *args):
        message = self.notif_field.text.strip()
        if not message:
            self._show_dialog("Ошибка", "Введите текст уведомления")
            return
        
        if send_global_notification(message):
            self._show_dialog("Готово", "Уведомление отправлено всем пользователям")
            self.notif_field.text = ""
        else:
            self._show_dialog("Ошибка", "Не удалось отправить уведомление")
    
    def view_notifications(self, *args):
        notifications = get_notifications(20)
        if not notifications:
            self._show_dialog("Информация", "Нет уведомлений")
            return
        
        text = "\n\n".join([
            f"#{n['id']} [{n['timestamp'][:16]}]\n{n['message']}"
            for n in notifications
        ])
        
        dialog = MDDialog(
            title="📋 История уведомлений",
            text=text,
            size_hint=(0.9, 0.8),
            buttons=[
                MDFlatButton(text="Закрыть", on_press=lambda x: dialog.dismiss())
            ]
        )
        dialog.open()
    
    def show_users(self, *args):
        users = get_all_users()
        if not users:
            self._show_dialog("Информация", "Нет зарегистрированных пользователей")
            return
        
        # Создаем диалог со списком пользователей и чекбоксами
        scroll = ScrollView(size_hint=(1, 1))
        users_layout = BoxLayout(orientation='vertical', spacing=10, size_hint_y=None, padding=10)
        users_layout.bind(minimum_height=users_layout.setter('height'))
        
        for user in users:
            user_row = BoxLayout(
                orientation='horizontal',
                spacing=10,
                size_hint_y=None,
                height=60
            )
            
            checkbox = MDCheckbox(
                size_hint_x=None,
                width=40,
                on_active=lambda cb, active, u=user: self._toggle_user_selection(u['uid'], active)
            )
            
            user_info = MDLabel(
                text=f"{user['display_name']}\n{user['email']}",
                size_hint_x=0.8
            )
            
            user_row.add_widget(checkbox)
            user_row.add_widget(user_info)
            users_layout.add_widget(user_row)
        
        scroll.add_widget(users_layout)
        
        dialog = MDDialog(
            title="👥 Список пользователей",
            type="custom",
            content_cls=scroll,
            size_hint=(0.9, 0.8),
            buttons=[
                MDFlatButton(text="Закрыть", on_press=lambda x: dialog.dismiss())
            ]
        )
        dialog.open()
    
    def _toggle_user_selection(self, uid, active):
        if active:
            self.selected_users.add(uid)
        else:
            self.selected_users.discard(uid)
    
    def verify_selected(self, *args):
        if not self.selected_users:
            self._show_dialog("Информация", "Не выбрано ни одного пользователя")
            return
        
        # uid теперь это email (после изменения get_all_users)
        try:
            count = 0
            for email in self.selected_users:
                if toggle_user_verification(email, True):
                    count += 1
            
            self._show_dialog("✅ Готово", f"Верифицировано: {count} / {len(self.selected_users)} пользователей")
            self.selected_users.clear()
        except Exception as e:
            self._show_dialog("❌ Ошибка", f"Не удалось верифицировать: {e}")
            import traceback
            traceback.print_exc()
    
    def unverify_selected(self, *args):
        if not self.selected_users:
            self._show_dialog("Информация", "Не выбрано ни одного пользователя")
            return
        
        # uid теперь это email (после изменения get_all_users)
        try:
            count = 0
            for email in self.selected_users:
                if toggle_user_verification(email, False):
                    count += 1
            
            self._show_dialog("✅ Готово", f"Снята верификация у: {count} / {len(self.selected_users)} пользователей")
            self.selected_users.clear()
        except Exception as e:
            self._show_dialog("❌ Ошибка", f"Не удалось снять верификацию: {e}")
            import traceback
            traceback.print_exc()
    
    def _show_dialog(self, title, text):
        dialog = MDDialog(
            title=title,
            text=text,
            buttons=[MDFlatButton(text="ОК", on_press=lambda x: dialog.dismiss())]
        )
        dialog.open()