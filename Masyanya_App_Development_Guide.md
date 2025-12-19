# 🐱 Masyanya App - Руководство по разработке и сборке

> [!INFO] Информация о проекте
> Приложение для просмотра изображений и прослушивания музыки из Google Drive с поддержкой потокового воспроизведения

## 📋 Содержание

- [[#🔧 Недавние исправления]]
- [[#🚀 Потенциальные улучшения]]
- [[#📱 Сборка APK без Linux]]
- [[#🛠️ Системные требования]]
- [[#📝 Пошаговая инструкция сборки]]
- [[#🔧 Настройка инструментов]]
- [[#🐛 Устранение неполадок]]

---

## 🔧 Недавние исправления

### ✅ Исправлена проблема "0 изображений"

**Проблема:** Приложение показывало "0 изображений" вместо реального количества (18 изображений).

**Причина:** Отсутствовал файл `google_drive_parser.py`

**Решение:**
- ✅ Создан полнофункциональный `google_drive_parser.py`
- ✅ Добавлена валидация метаданных изображений
- ✅ Исправлены ошибки с обращением к парсеру (`_parser` → `parser`)
- ✅ Добавлена обработка `None` значений для размера файлов

**Результат:** Приложение теперь корректно отображает 13 изображений

---

## 🚀 Потенциальные улучшения

### 🎨 UI/UX улучшения

- [ ] **Темная тема**
  - Добавить переключатель темной/светлой темы
  - Сохранение предпочтений пользователя
  - Адаптивные цвета для лучшей читаемости

- [ ] **Улучшенная навигация**
  - Свайп-жесты для переключения между изображениями
  - Зум и панорамирование изображений
  - Полноэкранный режим просмотра

- [ ] **Индикаторы загрузки**
  - Прогресс-бар для загрузки изображений
  - Скелетон-загрузка для превью
  - Индикатор сетевого соединения

### ⚡ Производительность

- [ ] **Оптимизация кэширования**
  - Умное предзагрузка соседних изображений
  - LRU кэш с настраиваемым размером
  - Сжатие кэшированных данных

- [ ] **Ленивая загрузка**
  - Виртуализация списка изображений
  - Загрузка по требованию
  - Приоритизация видимых элементов

- [ ] **Сетевые оптимизации**
  - Retry механизм для неудачных запросов
  - Адаптивное качество изображений
  - Офлайн режим с кэшированными данными

### 🔧 Функциональность

- [ ] **Поиск и фильтрация**
  - Поиск по имени файла
  - Фильтрация по дате/размеру
  - Сортировка изображений

- [ ] **Плейлисты и избранное**
  - Создание пользовательских плейлистов
  - Система избранного
  - Экспорт/импорт плейлистов

- [ ] **Социальные функции**
  - Поделиться изображением
  - Комментарии к изображениям
  - Рейтинговая система

### 🛡️ Безопасность и надежность

- [ ] **Обработка ошибок**
  - Graceful degradation при сетевых ошибках
  - Логирование ошибок для отладки
  - Пользовательские уведомления об ошибках

- [ ] **Валидация данных**
  - Проверка целостности загруженных файлов
  - Валидация URL и метаданных
  - Защита от некорректных данных

---

## 📱 Сборка APK без Linux

> [!WARNING] Важно
> Сборка APK на Windows требует дополнительной настройки и может быть менее стабильной, чем на Linux

### 🛠️ Системные требования

#### Минимальные требования:
- **ОС:** Windows 10/11 (64-bit)
- **RAM:** 8 GB (рекомендуется 16 GB)
- **Свободное место:** 15 GB
- **Python:** 3.8-3.11 (рекомендуется 3.10)

#### Дополнительные требования:
- **Java JDK:** OpenJDK 11 или Oracle JDK 11
- **Android SDK:** API Level 30+
- **NDK:** r21e или новее
- **Git:** Для клонирования репозиториев

---

## 📝 Пошаговая инструкция сборки

### Шаг 1: Подготовка окружения

#### 1.1 Установка Python
```bash
# Скачать Python 3.10 с официального сайта
# https://www.python.org/downloads/windows/

# Проверить установку
python --version
pip --version
```

#### 1.2 Установка Java JDK
```bash
# Скачать OpenJDK 11
# https://adoptium.net/temurin/releases/

# Добавить в PATH:
# JAVA_HOME=C:\Program Files\Eclipse Adoptium\jdk-11.0.x.x-hotspot
# PATH=%JAVA_HOME%\bin;%PATH%

# Проверить установку
java -version
javac -version
```

#### 1.3 Установка Git
```bash
# Скачать Git для Windows
# https://git-scm.com/download/win

# Проверить установку
git --version
```

### Шаг 2: Настройка Android SDK

#### 2.1 Установка Android Studio (рекомендуется)
```bash
# Скачать Android Studio
# https://developer.android.com/studio

# Установить SDK через Android Studio:
# Tools → SDK Manager → SDK Platforms → Android 11 (API 30)
# Tools → SDK Manager → SDK Tools → Android SDK Build-Tools
```

#### 2.2 Альтернативная установка SDK Tools
```bash
# Скачать Command Line Tools
# https://developer.android.com/studio#command-tools

# Распаковать в C:\Android\cmdline-tools\latest\
# Добавить в PATH:
# ANDROID_HOME=C:\Android
# PATH=%ANDROID_HOME%\cmdline-tools\latest\bin;%PATH%
# PATH=%ANDROID_HOME%\platform-tools;%PATH%
```

#### 2.3 Установка NDK
```bash
# Через Android Studio:
# Tools → SDK Manager → SDK Tools → NDK (Side by side)

# Или через командную строку:
sdkmanager "ndk;21.4.7075529"
```

### Шаг 3: Установка Buildozer

#### 3.1 Установка зависимостей
```bash
# Создать виртуальное окружение
python -m venv buildozer_env
buildozer_env\Scripts\activate

# Установить Cython (обязательно перед Buildozer)
pip install Cython==0.29.33

# Установить Buildozer
pip install buildozer

# Дополнительные зависимости для Windows
pip install colorama
```

#### 3.2 Настройка переменных окружения
```bash
# Добавить в системные переменные:
set ANDROID_HOME=C:\Android
set ANDROID_SDK_ROOT=C:\Android
set ANDROID_NDK_HOME=C:\Android\ndk\21.4.7075529
set PATH=%ANDROID_HOME%\platform-tools;%ANDROID_HOME%\cmdline-tools\latest\bin;%PATH%
```

### Шаг 4: Подготовка проекта

#### 4.1 Создание buildozer.spec
```bash
# В корне проекта
buildozer init
```

#### 4.2 Настройка buildozer.spec
```ini
[app]
title = Masyanya Gallery
package.name = masyanyagallery
package.domain = com.masyanya.gallery

source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json

version = 1.0
requirements = python3,kivy,pillow,requests,beautifulsoup4

[buildozer]
log_level = 2

[android]
api = 30
minapi = 21
ndk = 21b
sdk = 30
ndk_path = C:\Android\ndk\21.4.7075529
sdk_path = C:\Android
accept_sdk_license = True

# Разрешения
android.permissions = INTERNET,WRITE_EXTERNAL_STORAGE,READ_EXTERNAL_STORAGE

# Иконка и splash screen
icon.filename = icon.png
presplash.filename = presplash.png

# Архитектуры
android.archs = arm64-v8a, armeabi-v7a
```

### Шаг 5: Сборка APK

#### 5.1 Первая сборка (debug)
```bash
# Активировать виртуальное окружение
buildozer_env\Scripts\activate

# Запустить сборку
buildozer android debug

# При первой сборке будут загружены:
# - Android SDK компоненты
# - Python-for-Android
# - Зависимости проекта
```

#### 5.2 Сборка release версии
```bash
# Создать keystore для подписи
keytool -genkey -v -keystore masyanya.keystore -alias masyanya -keyalg RSA -keysize 2048 -validity 10000

# Настроить buildozer.spec для release
[android]
release.keystore = masyanya.keystore
release.keyalias = masyanya

# Собрать release APK
buildozer android release
```

---

## 🔧 Настройка инструментов

### Buildozer конфигурация

#### Оптимизация для Windows
```ini
[buildozer]
# Увеличить таймауты для Windows
timeout = 3600

# Использовать локальный кэш
cache_dir = .buildozer_cache

# Логирование
log_level = 2
```

#### Настройка зависимостей
```ini
[app]
# Точные версии для стабильности
requirements = python3==3.10.9,kivy==2.1.0,pillow==9.5.0,requests==2.28.2,beautifulsoup4==4.12.0

# Исключить ненужные файлы
source.exclude_dirs = tests,docs,.git,.buildozer
source.exclude_patterns = *.pyc,*.pyo,*.spec
```

### Android SDK настройка

#### Необходимые компоненты
```bash
# Установить через sdkmanager
sdkmanager "platform-tools"
sdkmanager "platforms;android-30"
sdkmanager "build-tools;30.0.3"
sdkmanager "ndk;21.4.7075529"
```

#### Лицензии
```bash
# Принять все лицензии
sdkmanager --licenses
```

---

## 🐛 Устранение неполадок

### Частые ошибки и решения

#### ❌ "Java not found"
**Решение:**
```bash
# Проверить JAVA_HOME
echo %JAVA_HOME%

# Переустановить Java JDK 11
# Добавить в PATH: %JAVA_HOME%\bin
```

#### ❌ "Android SDK not found"
**Решение:**
```bash
# Проверить ANDROID_HOME
echo %ANDROID_HOME%

# Установить переменные:
set ANDROID_HOME=C:\Android
set ANDROID_SDK_ROOT=C:\Android
```

#### ❌ "NDK not found"
**Решение:**
```bash
# Проверить путь к NDK
dir %ANDROID_HOME%\ndk

# Обновить buildozer.spec:
android.ndk_path = C:\Android\ndk\21.4.7075529
```

#### ❌ "Cython compilation failed"
**Решение:**
```bash
# Переустановить Cython
pip uninstall cython
pip install Cython==0.29.33

# Очистить кэш buildozer
buildozer android clean
```

#### ❌ "Permission denied" ошибки
**Решение:**
```bash
# Запустить командную строку от имени администратора
# Или добавить исключения в антивирус для папки проекта
```

### Оптимизация производительности сборки

#### Ускорение сборки
```bash
# Использовать параллельную сборку
export MAKEFLAGS="-j4"

# Увеличить память для Java
export GRADLE_OPTS="-Xmx4g -XX:MaxPermSize=512m"
```

#### Кэширование
```bash
# Сохранить .buildozer для повторных сборок
# Не удалять папку между сборками

# Использовать ccache для C/C++ компиляции
pip install ccache
```

### Отладка проблем

#### Детальное логирование
```bash
# Включить подробные логи
buildozer android debug -v

# Сохранить логи в файл
buildozer android debug > build.log 2>&1
```

#### Проверка окружения
```bash
# Проверить все переменные
buildozer android debug --verbose

# Проверить установленные компоненты
adb version
java -version
python --version
```

---

## 📚 Дополнительные ресурсы

### Официальная документация
- [Kivy Documentation](https://kivy.org/doc/stable/)
- [Buildozer Documentation](https://buildozer.readthedocs.io/)
- [Python-for-Android](https://python-for-android.readthedocs.io/)

### Полезные ссылки
- [Android Developer Guide](https://developer.android.com/guide)
- [Kivy Garden](https://github.com/kivy-garden)
- [Buildozer Recipes](https://github.com/kivy/python-for-android/tree/develop/pythonforandroid/recipes)

### Сообщество
- [Kivy Discord](https://chat.kivy.org/)
- [Stack Overflow - Kivy](https://stackoverflow.com/questions/tagged/kivy)
- [Reddit - r/kivy](https://www.reddit.com/r/kivy/)

---

> [!SUCCESS] Готово!
> После выполнения всех шагов у вас будет готовый APK файл в папке `bin/`

**Путь к APK:** `bin/masyanyagallery-1.0-debug.apk` (или `-release.apk` для release версии)

---

*Последнее обновление: 2 ноября 2025*
*Версия документа: 1.0*