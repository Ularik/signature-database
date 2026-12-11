# Техническая спецификация проекта CTI (oneappdatabase)

## 1. Назначение

Бэкенд-сервис базы данных киберугроз (Cyber Threat Intelligence). Хранит и отдаёт через REST API три набора данных:

| Набор | Модель | Содержимое |
|---|---|---|
| Сигнатуры угроз | `CtiLog` | CVE, сигнатура, описание атаки, меры реагирования |
| Чёрный список IP | `BlackListIP` | IP-адрес источника, дата и время атаки, страна-источник |
| Чёрный список URL | `BlackListURL` | URL источника, дата и время появления |

Данные наполняются через админку Django, а потребляются фронтендом (отдельный образ `ularchik/signature_front`, Nginx) и внешними системами, в том числе через выгрузку в CSV.

## 2. Технологический стек

| Компонент | Версия / пакет |
|---|---|
| Язык | Python 3.12 |
| Фреймворк | Django 5.1.2 |
| API | django-ninja 1.4.1, django-ninja-extra 0.30.0 |
| Аутентификация API | django-ninja-jwt 5.3.7 (JWT) |
| CORS | django-cors-headers 4.9.0 |
| СУБД | PostgreSQL 17 (драйвер psycopg2-binary 2.9.12) |
| Конфигурация | python-dotenv (`.env`) |
| WSGI-сервер | gunicorn (4 воркера) |
| Контейнеризация | Docker, docker-compose |

Проект — только API: HTML-шаблоны и серверные страницы отсутствуют. Шаблоны используются лишь встроенными в пакеты админкой Django и Swagger UI.

## 3. Структура проекта

```
oneappdatabase/
├── CTI/                    # Django-проект: settings, urls, wsgi/asgi
│   ├── settings.py
│   └── urls.py             # NinjaExtraAPI, JWT-контроллер, обработчик ошибок
├── CTI_APP/                # Основное приложение
│   ├── models.py           # CtiLog, BlackListIP, BlackListURL
│   ├── schema.py           # Pydantic/Ninja-схемы ответов
│   ├── api.py              # Роутер REST API (/api/cti/...)
│   ├── utils.py            # get_file(): формирование CSV-ответа
│   ├── admin.py            # Регистрация моделей в админке
│   └── migrations/
├── repositories/           # Слой доступа к данным (паттерн Repository)
│   ├── base_repository.py  # BaseRepository: фильтрация + пагинация, create_or_update()
│   ├── schemas.py          # Pydantic-схемы условий поиска (BlackListIpSearch и др.)
│   ├── signature_repository.py  # CtiLogRepository
│   ├── ip_list_repository.py    # BlackListIpRepository
│   └── url_list_repository.py   # BlackListUrlRepository
├── user/                   # Кастомная модель пользователя (вход по email)
├── static/admin/           # Собранная статика админки (STATIC_ROOT)
├── Dockerfile
└── requirements.txt
```

## 4. Архитектура

```
Клиент (браузер / фронтенд / скрипт)
        │  HTTP
        ▼
Nginx (nginx, :80) ──► Django + gunicorn (django_app, :8000)
                                │
                     NinjaExtraAPI (/api/)
                                │
                     CTI_APP/api.py (роутер)
                                │
                     repositories/* (фильтрация, пагинация, схема ответа)
                                │
                     Django ORM ──► PostgreSQL (db_signature, :5432)
```

Поток запроса:
1. Эндпоинт в `CTI_APP/api.py` получает параметры `search`, `limit`, `offset`.
2. Вызывает метод конкретного репозитория (`get_*_filtered_objects`), который по виду строки `search` решает, по каким полям искать.
3. Условия поиска репозиторий передаёт pydantic-схемой (`repositories/schemas.py`, поля со значением `None` не участвуют). `BaseRepository.get_filtered_objects` строит OR-комбинацию условий `<поле>__icontains=<значение>`, считает `total`, сортирует по `-id` (новые записи первыми), применяет срез `[offset : offset + limit]` и возвращает объект схемы `{total, result, limit, offset}`.
4. Для CSV-эндпоинтов из `result` берётся одно поле и передаётся в `utils.get_file()`.

## 5. Модель данных

### 5.1 `CtiLog` — сигнатуры угроз

| Поле | Тип | Ограничения |
|---|---|---|
| `id` | AutoField | PK |
| `cve` | `CVEField` (CharField(50)) | nullable; формат `CVE-ГГГГ-NNNN` (номер — от 4 цифр, валидатор `validate_cve`); при валидации обрезаются пробелы и значение приводится к верхнему регистру |
| `signature` | TextField | nullable, без ограничения длины |
| `description` | TextField | обязательное |
| `response_measures` | TextField | обязательное |
| `created_date` | DateTimeField, nullable | `default=timezone.now` — дата и время создания (в админке не редактируется) |
| `updated_date` | DateTimeField, nullable | `auto_now` — дата и время последнего сохранения |

Пара (`cve`, `signature`) уникальна — `UniqueConstraint` `ctilog_unique_cve_signature` по (`cve`, `MD5(signature)`) с `nulls_distinct=False` (пустые значения тоже считаются совпадающими). Хеш нужен потому, что строка btree-индекса PostgreSQL ограничена ~2,7 КБ, а сигнатура может быть длиннее. У одной CVE может быть несколько записей с разными сигнатурами.

### 5.2 `BlackListIP` — чёрный список IP

| Поле | Тип | Ограничения |
|---|---|---|
| `id` | BigAutoField | PK |
| `ip_source` | GenericIPAddressField | обязательное, IPv4/IPv6, уникальное |
| `attack_date` | DateTimeField | дата и время обнаружения, с 1900 года и не в будущем (валидатор `validate_attack_datetime`) |
| `country_source` | CharField(50) | обязательное |
| `created_date` / `updated_date` | DateTimeField, nullable | создание (текущий момент) / последнее сохранение — автоматически, в админке не редактируются |

### 5.3 `BlackListURL` — чёрный список URL

| Поле | Тип | Ограничения |
|---|---|---|
| `id` | BigAutoField | PK |
| `url_source` | TextField | обязательное, уникальное — `UniqueConstraint` `blacklisturl_unique_url_source` по `MD5(url_source)` (длинный URL не помещается в btree-индекс PostgreSQL, ~2,7 КБ) |
| `attack_date` | DateTimeField | дата и время обнаружения, с 1900 года и не в будущем (валидатор `validate_attack_datetime`) |
| `created_date` / `updated_date` | DateTimeField, nullable | создание (текущий момент) / последнее сохранение — автоматически, в админке не редактируются |

### 5.4 `user.CustomUser` — пользователь

`AUTH_USER_MODEL = 'user.CustomUser'`. Вход по `email` (`USERNAME_FIELD`), поле `is_admin` определяет `is_staff`. Методы `has_perm` / `has_module_perms` всегда возвращают `True`: любой пользователь с `is_admin=True` имеет полный доступ к админке.

Создание суперпользователя:
```bash
python manage.py createsuperuser   # запросит email и пароль
```

## 6. REST API

Базовый префикс: `/api/`. Интерактивная документация (Swagger UI): `/api/docs`, OpenAPI-схема: `/api/openapi.json`.

### 6.1 Аутентификация (JWT)

Эндпоинты предоставляет `NinjaJWTDefaultController`:

| Метод | Путь | Тело | Ответ |
|---|---|---|---|
| POST | `/api/token/pair` | `{"email": "...", "password": "..."}` | `{"access", "refresh", "email"}` |
| POST | `/api/token/refresh` | `{"refresh": "..."}` | `{"access", "refresh"}` |
| POST | `/api/token/verify` | `{"token": "..."}` | `{}` при валидном токене |

Защищённые эндпоинты требуют заголовок `Authorization: Bearer <access>`.

### 6.2 Эндпоинты данных (`/api/cti/`)

Общие query-параметры для всех эндпоинтов:

| Параметр | Тип | По умолчанию | Описание |
|---|---|---|---|
| `search` | str | — | Строка поиска (регистронезависимое вхождение) |
| `limit` | int ≥ 0 | 10 (для CSV — 0) | Размер страницы; `0` — без ограничения |
| `offset` | int ≥ 0 | 0 | Смещение |

Отрицательные `limit`/`offset` отклоняются с кодом `422`. Результаты отсортированы по убыванию `id`.

| Метод | Путь | Auth | Ответ | Логика поиска `search` |
|---|---|---|---|---|
| GET | `/api/cti/threat-list` | JWT | `CtiOutDataSchema` | начинается с `cve` → по `cve`, иначе по `signature` |
| GET | `/api/cti/black-list-ip` | — | `BlackListIpData` | начинается с цифры → по `ip_source` ИЛИ по `attack_date` (полная дата или год), иначе по `country_source` |
| GET | `/api/cti/black-list-url` | — | `BlackListUrlData` | полная дата или год → по `attack_date`, иначе по `url_source` |
| GET | `/api/cti/threat-list-csv` | JWT | CSV `threat_list.csv` | как у `threat-list`; колонка `signature` |
| GET | `/api/cti/black-list-ip-csv` | — | CSV `black_ip_list.csv` | как у `black-list-ip`; колонка `ip_source` |
| GET | `/api/cti/black-list-url-csv` | — | CSV `black_url_list.csv` | как у `black-list-url`; колонка `url_source` |

#### Создание записей

| Метод | Путь | Auth | Тело (JSON) | Ответ |
|---|---|---|---|---|
| POST | `/api/cti/black-list-ip` | JWT (обязательно) | `BlackListIPIn`: `ip_source`, `attack_date`, `country_source` | `201` (создана) / `200` (обновлена) + `BlackListIPOut` |
| POST | `/api/cti/black-list-url` | JWT (обязательно) | `BlackListURLIn`: `url_source`, `attack_date` | `201` (создана) / `200` (обновлена) + `BlackListURLOut` |
| POST | `/api/cti/threat-list` | JWT (обязательно) | `CtiLogIn`: `cve`, `signature` (оба необязательные), `description`, `response_measures` | `201` (создана) / `200` (обновлена) + `CtiOutSchema` |

- `ip_source` и `url_source` уникальны (миграция `0006`); если два запроса с новым значением пришли одновременно, второй обновит запись, созданную первым.
- Для `threat-list` запись определяется парой `cve` + `signature`: та же пара — обновляются `description` и `response_measures`, другая сигнатура той же CVE — создаётся новая запись. У `cve` / `signature` обрезаются пробелы по краям, пустая строка равна отсутствию значения (`null`). `cve` приводится к верхнему регистру (`cve-2021-44228` → `CVE-2021-44228`, совпадает с существующей записью) и проверяется по формату `CVE-ГГГГ-NNNN`; иначе — `422`.
- Если запись с таким же `ip_source` / `url_source` уже есть, она обновляется, а не дублируется (`BaseRepository.create_or_update`, атрибут `lookup_fields`). IP сравнивается в нормализованном виде (IPv6 — каноническая форма), URL — точным совпадением строки. `created_date` сохраняется, `updated_date` обновляется.

- Без токена или с невалидным токеном — `401`, запись не создаётся.
- `created_date` / `updated_date` из тела игнорируются и проставляются автоматически.
- `attack_date` — строго `YYYY-MM-DDTHH:MM:SS` по времени Бишкека (UTC+6), например `"2024-01-01T10:00:00"`. Часовой пояс (`Z`, `+06:00`), доли секунды и другие записи отклоняются с `422` (иначе местное время с `Z` уезжало бы на 6 часов вперёд и попадало под «дата в будущем»). Формат, шаблон и пример указаны в OpenAPI (`/api/docs`) — схема `AttackDateIn` в `CTI_APP/schema.py`.
- Запись проходит `full_clean()` модели (`BaseRepository.create_or_update`): формат IP, длина `country_source` (≤ 50), `cve` (≤ 50), пустые значения, `attack_date` с 1900 года и не в будущем. Ошибки — `422` с телом `{"detail": ...}`; существующая запись при этом не меняется.

```bash
curl -X POST http://localhost:8000/api/cti/black-list-ip      -H "Authorization: Bearer <access>" -H "Content-Type: application/json"      -d '{"ip_source":"5.5.5.5","attack_date":"2024-01-01T10:00:00","country_source":"KG"}'
```

### 6.3 Формат JSON-ответа

```json
{
  "total": 125,
  "limit": 10,
  "offset": 0,
  "result": [ { "id": 1, "...": "..." } ]
}
```

Элементы `result`:
- `CtiOutSchema`: `id`, `cve` (nullable), `signature`, `description`, `response_measures`, `created_date`, `updated_date`
- `BlackListIPOut`: `id`, `ip_source`, `country_source`, `attack_date`, `created_date`, `updated_date`
- `BlackListURLOut`: `id`, `url_source`, `attack_date`, `created_date`, `updated_date`

`attack_date`, `created_date`, `updated_date` — ISO 8601 с часовым поясом (хранятся в UTC, `USE_TZ=True`), например `"2026-12-10T07:41:05.123Z"`; `created_date` / `updated_date` равны `null` у записей, созданных до появления этих полей.

Поиск по `attack_date` (`attack_date_conditions()` в `repositories/base_repository.py`):
- полная дата `дд.мм.гггг` (допускается `д.м.гггг`) или `гггг-мм-дд` → lookup `__date`;
- год (1–4 цифры) → lookup `__year`;
- несуществующая дата (`31.02.2023`) датой не считается и ищется как обычная строка.

Оба lookup-а считают дату в часовом поясе `TIME_ZONE` (Бишкек): атака 14.06.2023 20:00 UTC находится по `15.06.2023`, а 31.12.2019 23:30 UTC — по `2020`. Ключ условия с `__` (например, `attack_date__year`) базовый репозиторий использует как есть, без `icontains`.

### 6.4 Формат CSV

- Кодировка UTF-8 с BOM (для корректного открытия в Excel).
- Разделитель `;`, все значения в кавычках (`QUOTE_ALL`).
- Первая строка — заголовок (`IP`, `URL` или `signature`), далее по одному значению в строке.
- По умолчанию выгружаются все записи (`limit=0`); `limit`/`offset` можно передать для частичной выгрузки.
- В `threat-list-csv` записи без сигнатуры пропускаются.

### 6.5 Ошибки

Ошибки валидации модели (`django.core.exceptions.ValidationError`, например при создании записи) возвращаются как `422` с `{"detail": {<поле>: [<сообщения>]}}`.

Глобальный обработчик в `CTI/urls.py` перехватывает любое исключение, пишет его в лог `API` и возвращает `500` с JSON `{"message": "Internal Server Error"}`. При `DEBUG=True` в ответ добавляются поля `details` и `traceback`.

### 6.6 Примеры

```bash
# Получить токен
curl -X POST http://localhost:8000/api/token/pair \
     -H "Content-Type: application/json" \
     -d '{"email":"admin@example.com","password":"secret"}'

# Список угроз по CVE
curl "http://localhost:8000/api/cti/threat-list?search=CVE-2024&limit=20" \
     -H "Authorization: Bearer <access>"

# Полная выгрузка чёрного списка IP в CSV
curl -o black_ip_list.csv "http://localhost:8000/api/cti/black-list-ip-csv"
```

## 7. Административный интерфейс

`/admin/` — стандартная админка Django:
- `CtiLog`: колонки `cve`, `signature`, `description`, `response_measures`, `created_date`, `updated_date`
- `BlackListIP`: `ip_source`, `attack_date`, `country_source`, `created_date`, `updated_date`
- `BlackListURL`: `url_source`, `attack_date`, `created_date`, `updated_date`
- Во всех трёх моделях (общий базовый класс `TimestampedAdmin`) дата и время создания и обновления вручную не вводятся: на форме **добавления** полей `created_date` / `updated_date` нет (значения из запроса игнорируются), `created_date` проставляется текущим моментом (`default=timezone.now`), `updated_date` — при каждом сохранении (`auto_now`). На форме **изменения** обе даты показываются только для чтения.
- `attack_date` в обеих моделях вводится как «дата + время» (обязательное, без значения по умолчанию); фильтр в списке записей — по дате (сегодня / 7 дней / месяц / год).
- Добавить в админке IP или URL, который уже есть, или CTI-запись с уже существующей парой CVE + сигнатура нельзя — форма покажет ошибку «уже существует».
- Миграция `0010_url_source_md5_unique` заменяет обычный unique у `url_source` на уникальность по MD5; данные не меняются.
- Миграция `0009_signature_textfield` переводит `signature` в TextField и пересоздаёт уникальность пары по MD5 сигнатуры; данные не меняются.
- CVE в админке тоже приводится к верхнему регистру и проверяется по формату. Миграция `0008_cve_format` данные не меняет: старые записи с неверным CVE (`-`, `CVE-2017-5638 (Apache Struts2 RCE)` и т.п.) остаются, но при редактировании их CVE придётся исправить.
- Миграция `0007_unique_cve_signature` удаляет полные дубли `CtiLog` (та же CVE и та же сигнатура; остаётся наибольший `id`) и добавляет уникальность пары; записи одной CVE с разными сигнатурами не трогаются.
- Миграция `0006_unique_ip_url_source` удаляет дубли `ip_source` / `url_source` (остаётся запись с наибольшим `id`) и добавляет уникальность; откат снимает ограничение, удалённые записи не возвращаются.
- Миграция `0005_attack_date_datetime` перевела существующие годы в 1 января этого года, 00:00 по Бишкеку; откат возвращает год. Старый валидатор `validate_attack_year` оставлен только потому, что на него ссылается миграция `0002`.
- Введённое в админке время трактуется в часовом поясе `TIME_ZONE = 'Asia/Bishkek'` (UTC+6), в БД хранится в UTC.
- `CustomUser`: создание и редактирование пользователей, флаг `is_admin`

Это основной способ наполнения базы.

## 8. Конфигурация

### 8.1 Переменные окружения (`.env`)

| Переменная | Назначение |
|---|---|
| `SECRET_KEY` | Секретный ключ Django (обязательна, без неё приложение не стартует) |
| `DEBUG` | `True`/`1` — режим отладки; по умолчанию `False` |
| `MODE` | `DOCKER` → использовать `DB_HOST_DOCKER`, иначе `DB_HOST` |
| `DB_NAME` | Имя БД (используется и контейнером Postgres) |
| `DB_USER` | Пользователь БД |
| `DB_PASSWORD` | Пароль БД |
| `DB_HOST` | Хост БД при локальном запуске (например, `localhost`) |
| `DB_HOST_DOCKER` | Хост БД в Docker-сети (`db_signature`) |
| `DB_PORT` | Порт БД (по умолчанию `5432`) |

Пример:
```env
SECRET_KEY=change-me
DEBUG=False
MODE=DOCKER
DB_NAME=signature
DB_USER=postgres
DB_PASSWORD=change-me
DB_HOST=localhost
DB_HOST_DOCKER=db_signature
DB_PORT=5432
```

### 8.2 Ключевые настройки `CTI/settings.py`

- `DEBUG` читается из окружения (по умолчанию `False`).
- `ALLOWED_HOSTS`: `127.0.0.1`, `localhost`, `0.0.0.0`, `base.cert.gov.kg`, `10.100.191.7`.
- `CSRF_TRUSTED_ORIGINS`: `http://10.100.191.9:80`, `http(s)://base.cert.gov.kg`.
- `CORS_ALLOWED_ORIGINS`: `localhost` / `127.0.0.1`, в том числе порт `5173` (Vite dev server).
- Статика: `STATIC_ROOT = <BASE_DIR>/static` (`python manage.py collectstatic`). При `DEBUG=True` `runserver` отдаёт статику сам, в проде — Nginx.
- Медиа: `MEDIA_ROOT = <BASE_DIR>/media` (в контейнере `/usr/www/app/media`, совпадает с томом `media_volume`).
- `TIME_ZONE = 'Asia/Bishkek'` (время в админке; в БД — UTC, `USE_TZ = True`), `LANGUAGE_CODE = 'en-us'`.

## 9. Запуск

### 9.1 Локально

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows
pip install -r requirements.txt
# создать .env (DEBUG=True, MODE не равен DOCKER, DB_HOST=localhost), поднять PostgreSQL
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

### 9.2 Docker

Сборка образа бэкенда:
```bash
docker build -t ularchik/signature_back_prod .
```

Образ: `python:3.12.2-slim`, приложение в `/usr/www/app`, процесс запускается от непривилегированного пользователя `ular`, порт `8000`.

Запуск всего стека — из корня репозитория (`signature-db/`), где лежит общий `docker-compose.yml`:
```bash
docker compose up -d
docker compose exec django_app python manage.py createsuperuser
```

Образы бэкенда и фронтенда собираются из Dockerfile (`build:` + `pull_policy: build`) при каждом `docker compose up` и тегируются как `ularchik/signature_back_prod` / `ularchik/signature_front` (их можно опубликовать через `docker compose push`). Переменные окружения берутся из `oneappdatabase/.env`; Postgres получает `POSTGRES_*` из `DB_NAME`/`DB_USER`/`DB_PASSWORD` того же файла.

Сервисы `docker-compose.yml`:

| Сервис | Образ / сборка | Порты | Назначение |
|---|---|---|---|
| `db_signature` | `postgres:17-alpine` | — (внутр. 5432) | БД, том `postgres_data` |
| `django_app` | `./oneappdatabase/Dockerfile` | — (внутр. 8000) | При старте `migrate`, затем gunicorn |
| `frontend` | `./signatureDatabase/front/Dockerfile` | — | Собирает SPA, копирует `dist` в том `frontend_dist` и завершается |
| `nginx` | `nginx:stable-alpine` + `./nginx.conf` | `80:80` | Раздаёт фронтенд и статику Django, проксирует `/api`, `/admin` на `django_app:8000` |

Общие тома `static_volume` и `media_volume` монтируются в `/usr/www/app/static` и `/usr/www/app/media`, чтобы Nginx отдавал статику напрямую.

## 10. Тестирование

Тесты API и валидатора даты атаки — `CTI_APP/tests.py` (поиск, пагинация, сортировка, JWT, CSV, создание записей в чёрных списках, поля даты и времени создания/обновления, даты создания/обновления в админке не вводятся вручную). Нужна доступная БД PostgreSQL из `.env` (Django создаёт отдельную тестовую базу `test_<DB_NAME>`).

```bash
python manage.py test -t .
```

Флаг `-t .` обязателен: в корне проекта лежит `__init__.py`, из-за которого без него тесты импортируются как пакет `oneappdatabase.*` и падают.

## 11. Известные проблемы и рекомендации

| # | Проблема | Где | Рекомендация |
|---|---|---|---|
| 1 | Чтение IP-списка и URL-списка открыто без аутентификации (создание — под JWT), сигнатуры — под JWT | `api.py` | Подтвердить, что это задумано |
| 2 | ~~Nginx проксировал `/api` и `/admin` на `localhost:8000`~~ — исправлено: отдельный контейнер `nginx`, `proxy_pass http://django_app:8000` | `nginx.conf` (корень) | — |
| 3 | `has_perm` всегда `True`: права Django не разграничиваются | `user/models.py` | Ограничиться `is_superuser` или использовать стандартную логику `PermissionsMixin` |
| 4 | В Dockerfile комментарий «Запуск через Daphne», а запускается gunicorn | `Dockerfile` | Исправить комментарий |
