from pathlib import Path
import os

import dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

# Локально переменные берём из .env_back в корне репозитория (рядом с docker-compose.yml);
# в Docker их передаёт env_file, файла внутри образа нет.
dotenv.load_dotenv(BASE_DIR.parent / '.env_back')

SECRET_KEY = os.environ['SECRET_KEY']

DEBUG = os.getenv('DEBUG', 'False').lower() in ('1', 'true', 'yes')

ALLOWED_HOSTS = ['127.0.0.1', 'localhost', '0.0.0.0', 'base.cert.gov.kg', '10.100.191.7']
# IP/домены, с которых приходят формы админки (Nginx перед Django)
CSRF_TRUSTED_ORIGINS = ['http://10.100.191.9:80', 'http://base.cert.gov.kg', 'https://base.cert.gov.kg']

# Доступ к API с фронтенда
CORS_ALLOW_CREDENTIALS = False
CORS_ALLOWED_ORIGINS = [
    "http://localhost",
    "http://127.0.0.1",
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    'corsheaders',
    'ninja_extra',
    'ninja_jwt',

    'user',
    'CTI_APP',
]

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'CTI.urls'

# Шаблоны нужны только админке и Swagger UI (берутся из пакетов приложений)
TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'CTI.wsgi.application'

AUTH_USER_MODEL = 'user.CustomUser'

# Database
# MODE=DOCKER — подключение к контейнеру БД по имени сервиса
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.getenv('DB_NAME'),
        'USER': os.getenv('DB_USER'),
        'PASSWORD': os.getenv('DB_PASSWORD'),
        'HOST': os.getenv('DB_HOST_DOCKER') if os.getenv('MODE') == 'DOCKER' else os.getenv('DB_HOST'),
        'PORT': os.getenv('DB_PORT', '5432'),
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'en-us'
# Время в админке вводится и показывается по Бишкеку; в БД хранится в UTC (USE_TZ = True)
TIME_ZONE = 'Asia/Bishkek'
USE_I18N = True
USE_TZ = True

# Static / media
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'static'

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
