
"""
Настройки проекта myproject.
В этом файле задаются основные параметры работы Django.
"""

from pathlib import Path
import os
from dotenv import load_dotenv

# Загружаем переменные окружения из файла .env.
# Это позволяет хранить секретный ключ и параметры базы данных отдельно от кода.
load_dotenv()


# Определяем основной каталог проекта.
# От него будут строиться пути к другим папкам и файлам.
BASE_DIR = Path(__file__).resolve().parent.parent


# Секретный ключ Django.
# Используется для криптографической защиты данных, в том числе сессий.
# Значение берётся из переменной окружения DJANGO_SECRET_KEY.
SECRET_KEY = os.environ.get(
    "DJANGO_SECRET_KEY",
    "unsafe-development-key-change-this"
)

# Режим отладки.
# Включается, если DJANGO_DEBUG имеет значение 1, true или yes.
# В рабочем режиме DEBUG должен быть выключен.
DEBUG = os.environ.get("DJANGO_DEBUG", "False").lower() in ("1", "true", "yes")

# Список доменов, с которых разрешено открывать сайт.
# Значения берутся из переменной окружения DJANGO_ALLOWED_HOSTS.
ALLOWED_HOSTS = os.environ.get(
    "DJANGO_ALLOWED_HOSTS",
    "localhost,127.0.0.1"
).split(",")


# Список приложений, подключённых к Django-проекту.
INSTALLED_APPS = [
    # Стандартная административная панель Django.
    'django.contrib.admin',

    # Система пользователей, паролей и авторизации.
    'django.contrib.auth',

    # Поддержка типов содержимого.
    'django.contrib.contenttypes',

    # Работа с пользовательскими сессиями.
    'django.contrib.sessions',

    # Система уведомлений и сообщений.
    'django.contrib.messages',

    # Работа со статическими файлами: CSS, JavaScript и изображениями.
    'django.contrib.staticfiles',

    # Собственное приложение музыкальной коллекции.
    'myapp',
]


# Промежуточные обработчики запросов.
# Они выполняют определённые проверки и действия при обработке запросов.
MIDDLEWARE = [
    # Защитные механизмы Django, связанные с безопасностью запросов.
    'django.middleware.security.SecurityMiddleware',

    # Обслуживание статических файлов, включая CSS административной панели.
    'whitenoise.middleware.WhiteNoiseMiddleware',

    # Управление пользовательскими сессиями.
    'django.contrib.sessions.middleware.SessionMiddleware',

    # Обработка общих HTTP-запросов.
    'django.middleware.common.CommonMiddleware',

    # Защита от CSRF-атак.
    'django.middleware.csrf.CsrfViewMiddleware',

    # Определение текущего авторизованного пользователя.
    'django.contrib.auth.middleware.AuthenticationMiddleware',

    # Поддержка сообщений и уведомлений Django.
    'django.contrib.messages.middleware.MessageMiddleware',

    # Защита от встраивания сайта в сторонние фреймы.
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]


# Указываем файл, в котором находятся основные маршруты проекта.
ROOT_URLCONF = 'myproject.urls'


# Настройки шаблонизатора Django.
# Шаблоны используются для формирования HTML-страниц сайта.
TEMPLATES = [
    {
        # Используется стандартный шаблонизатор Django.
        'BACKEND': 'django.template.backends.django.DjangoTemplates',

        # Дополнительные каталоги с шаблонами.
        'DIRS': [],

        # Разрешает Django искать шаблоны внутри папок templates
        # подключённых приложений.
        'APP_DIRS': True,

        'OPTIONS': {
            # Контекстные процессоры добавляют общие данные в шаблоны.
            'context_processors': [
                # Информация о текущем HTTP-запросе.
                'django.template.context_processors.request',

                # Информация о текущем пользователе.
                'django.contrib.auth.context_processors.auth',

                # Сообщения и уведомления для пользователя.
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]


# Указываем модуль WSGI, через который сервер взаимодействует с Django.
WSGI_APPLICATION = 'myproject.wsgi.application'


# Настройки подключения к базе данных PostgreSQL.
DATABASES = {
    "default": {
        # Используется драйвер PostgreSQL.
        "ENGINE": "django.db.backends.postgresql",

        # Название базы данных берётся из переменной окружения.
        "NAME": os.environ.get("POSTGRES_DB", "django_db"),

        # Имя пользователя базы данных.
        "USER": os.environ.get("POSTGRES_USER", "django_user"),

        # Пароль пользователя базы данных.
        "PASSWORD": os.environ.get("POSTGRES_PASSWORD", ""),

        # Адрес сервера базы данных.
        # В Docker Compose db — имя сервиса базы данных.
        "HOST": os.environ.get("POSTGRES_HOST", "db"),

        # Порт PostgreSQL.
        "PORT": os.environ.get("POSTGRES_PORT", "5432"),
    }
}


# Проверки безопасности паролей при создании пользователей.
AUTH_PASSWORD_VALIDATORS = [
    {
        # Проверяет, не слишком ли пароль похож на данные пользователя.
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        # Проверяет минимальную длину пароля.
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        # Запрещает слишком распространённые пароли.
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        # Запрещает пароли, состоящие только из цифр.
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


# Настройки языка и времени.
# Язык используется для стандартных сообщений и элементов Django.
LANGUAGE_CODE = 'ru-ru'

# Часовой пояс проекта.
TIME_ZONE = 'Europe/Riga'

# Включает поддержку интернационализации.
USE_I18N = True

# Включает работу с часовыми поясами.
USE_TZ = True


# Настройки статических и пользовательских файлов.

# URL, по которому доступны статические файлы.
STATIC_URL = "/static/"

# Каталог, куда собираются статические файлы командой collectstatic.
STATIC_ROOT = BASE_DIR / "staticfiles"

# URL для доступа к пользовательским медиафайлам.
MEDIA_URL = "/media/"

# Каталог хранения пользовательских файлов.
MEDIA_ROOT = BASE_DIR / "media"


# Настройки перенаправления после авторизации и выхода.

# Страница, на которую Django перенаправляет неавторизованного пользователя.
LOGIN_URL = "login"

# Страница после успешного входа.
LOGIN_REDIRECT_URL = "index"

# Страница после выхода из аккаунта.
LOGOUT_REDIRECT_URL = "index"


# Настройки хранилищ файлов.
STORAGES = {
    "default": {
        # Стандартное файловое хранилище Django.
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        # WhiteNoise сжимает статические файлы и управляет их версиями.
        # Используется для корректной раздачи CSS и JavaScript.
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}


# Настройки отправки электронной почты.
# Console backend выводит письма в консоль вместо реальной отправки.
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

MAILERS = {
    'default': {
        'BACKEND': 'django.core.mail.backends.console.EmailBackend',
    },
}


# Список доверенных источников для CSRF-проверок.
# Нужен для корректной работы защиты CSRF при запросах с указанного адреса.
CSRF_TRUSTED_ORIGINS = os.environ.get(
    "DJANGO_CSRF_TRUSTED_ORIGINS",
    "http://localhost:8000"
).split(",")
