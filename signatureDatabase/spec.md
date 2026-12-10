# Техническая спецификация фронтенда «Единая база киберугроз» (signatureDatabase)

## 1. Назначение

Одностраничное веб-приложение (SPA) для просмотра национальной базы киберугроз Кыргызской Республики (Координационный центр по обеспечению кибербезопасности КР). Приложение — клиент REST API бэкенда `oneappdatabase` (Django + django-ninja, см. `../oneappdatabase/spec.md`).

Разделы приложения:

| Раздел | Маршрут | Доступ | Источник данных (API) |
|---|---|---|---|
| Главная | `/` | всем | — |
| Black List IP | `/black-list-ip` | всем | `GET /api/cti/black-list-ip` |
| Black List URL | `/black-list-url` | всем | `GET /api/cti/black-list-url` |
| Идентификаторы компрометации (сигнатуры, CVE) | `/compromise-identity` | только после входа | `GET /api/cti/threat-list` (JWT) |

Интерфейс на русском языке (`<html lang="ru">`), заголовок страницы — «Единая база киберугроз».

## 2. Технологический стек

| Компонент | Пакет / версия (из `package.json`) |
|---|---|
| Язык | TypeScript ~5.9 (strict) |
| UI-библиотека | React 19.2 |
| Сборщик / dev-сервер | Vite 8 (`@vitejs/plugin-react` 6) |
| Компилятор | React Compiler (`babel-plugin-react-compiler` через `@rolldown/plugin-babel`) |
| Компоненты и стили | MUI 7 (`@mui/material`, `@mui/icons-material`, Emotion) |
| Утилитарный CSS | Tailwind CSS 4 (`@tailwindcss/vite`), используется точечно |
| Роутинг | `react-router` 7 (режим `BrowserRouter`) |
| Состояние | Redux Toolkit 2, `react-redux` 9 |
| Персистентность | `redux-persist` 6 (localStorage) |
| HTTP-клиент | `axios` 1.15 |
| Уведомления | `react-toastify` 11 |
| Линтер | ESLint 9 (flat config) + `typescript-eslint`, `react-hooks`, `react-refresh` |
| Шрифты | Google Fonts: Inter (основной), Molengo (логотип) |
| Прод-сервер | Nginx (stable-alpine), отдельный контейнер в общем docker-compose |

## 3. Структура проекта

```
signatureDatabase/
├── .gitignore                    # игнорирует front/node_modules
├── spec.md                       # этот документ
└── front/
    ├── Dockerfile                # сборка node:20 → alpine с dist (копируется в том для Nginx)
    ├── index.html                # точка входа, подключение шрифтов
    ├── vite.config.ts            # плагины: react, tailwindcss, react compiler
    ├── eslint.config.js
    ├── tsconfig*.json
    ├── package.json
    ├── public/                   # favicon.svg, icons.svg
    └── src/
        ├── main.tsx              # монтирование: Router, Redux Provider, PersistGate, Toast
        ├── App.tsx               # глобальные стили, шапка, маршруты
        ├── axiosApi.ts           # экземпляр axios + интерсепторы JWT
        ├── constants.ts          # baseUrl API, PAGE_LIMIT (размер страницы)
        ├── utils/formatDateTime.ts # ISO-дата из API → «дд.мм.гггг, чч:мм»
        ├── types.d.ts            # доменные типы и типы ответов API
        ├── index.css             # @import "tailwindcss"
        ├── app/
        │   ├── store.ts          # configureStore, persist-конфиг, RootState, AppDispatch
        │   └── hooks.ts          # useAppDispatch, useAppSelector
        ├── assets/               # SVG-логотипы/иконки (+ исходники иконок в *.html)
        ├── containers/           # страницы (маршруты) и их Redux-срезы
        │   ├── Home.tsx
        │   ├── BlackListIp/       { BlackListIp.tsx, store/ipSlice|ipThunks|ipSelectors }
        │   ├── BlackListUrl/      { BlackListUrl.tsx, store/urlSlice|urlThunks|urlSelectors }
        │   └── CompromiseIdentity/{ CompromiseIdentity.tsx, store/compromiseSlice|Thunks|Selectors }
        └── components/
            ├── GeneralPage/      # общий макет страницы-списка
            ├── SearchInput/      # крупная строка поиска (главная, мобильная версия списков)
            ├── TableGeneral/     # универсальная таблица + строка (TableItem)
            ├── user/
            │   ├── EnterWindow/  # модальное окно входа
            │   └── store/        # userSlice, userThunks, userSelectors
            └── UI/
                ├── BackLogo/         # фоновый логотип
                ├── BreadCrumb/       # плашки-статистика на главной
                ├── Buttons/MainButton.tsx
                ├── Header/           # Header + NavBar
                ├── Icons/            # SVG-иконки через createSvgIcon (MUI)
                ├── InfoCards/        # карточки разделов (главная) и InfoCardsLinks (мобильная навигация)
                ├── InputElement/     # компактный поиск над таблицей (десктоп)
                ├── ModalDescription/ # модальное окно с описанием сигнатуры
                ├── NotAuthTable/     # заглушка таблицы для неавторизованных
                ├── Pagination/PaginationCustom.tsx
                └── Spinner/
```

Соглашение: страница-контейнер лежит в `containers/<Раздел>/`, рядом — папка `store/` с тремя файлами: `*Slice.ts` (редьюсер), `*Thunks.ts` (асинхронные запросы), `*Selectors.ts` (селекторы).

## 4. Архитектура

```
main.tsx
 └─ BrowserRouter
     ├─ CssBaseline (MUI)
     └─ PersistGate (redux-persist)
         ├─ Provider (Redux store)
         │   └─ App
         │       ├─ GlobalStyles (фон #1B3153, шрифт Inter)
         │       ├─ Header ─ NavBar ─ EnterWindow (модалка входа)
         │       ├─ BackLogo
         │       └─ Container (max-width 1512px)
         │           └─ Routes: Home | BlackListIp | BlackListUrl | CompromiseIdentity | *
         └─ ToastContainer
```

### 4.1 Поток данных на страницах-списках

```
URL query (?page=2&search=...)  ← единственный источник правды для фильтра и страницы
        │  useSearchParams()
        ▼
useEffect([searchParams, page]) ──dispatch──► createAsyncThunk ──axiosApi.get──► /api/cti/...?search&limit&offset
                                              │
                                              ▼
                               slice: list, total, limit, offset, fetchLoading, fetchError
                                              │ useAppSelector
                                              ▼
                       TableGeneral (строки) + PaginationCustom (страницы)
```

- Номер страницы и фильтры хранятся в query-параметрах URL — их меняют `InputElement`, `SearchInput` и `PaginationCustom` через `setSearchParams`. Любое изменение query перезапускает загрузку.
- `page` вычисляется на каждом рендере из `?page=` (по умолчанию 1), отдельного состояния нет.
- В API уходят только `search`, `limit = PAGE_LIMIT` (10, `src/constants.ts`) и `offset = (page - 1) * PAGE_LIMIT`; служебный `page` на бэкенд не передаётся. Поле поиска (IP/год/страна, URL, CVE/сигнатура) бэкенд определяет сам по виду строки.
- При новом поиске страница сбрасывается на `page=1`.

### 4.2 Глобальное состояние (Redux)

`RootState`:

| Ключ | Редьюсер | Персистится | Содержимое |
|---|---|---|---|
| `users` | `usersReducer` | да, только поле `user` (ключ `persist:store:users`) | `user`, флаги загрузки/ошибок входа и регистрации |
| `blackListIp` | `ipRouter` | нет | `ipList`, `total`, `limit` (`PAGE_LIMIT`), `offset`, `fetchLoading`, `fetchError` |
| `blackListUrl` | `urlRouter` | нет | `urlList`, `total`, `limit` (`PAGE_LIMIT`), `offset`, `fetchLoading`, `fetchError` |
| `compromises` | `compromisesRouter` | нет | `compromises`, `total`, `limit` (`PAGE_LIMIT`), `offset`, `fetchLoading`, `fetchError` |

Middleware: стандартный набор RTK; в `serializableCheck` игнорируются служебные экшены redux-persist.

Экшены `usersSlice`:
- `delUser` — выход: обнуляет `user`, удаляет `refresh` из localStorage;
- `updateAccessToken(token)` — подмена access-токена после refresh;
- extraReducers для `login` и `register` (`pending/fulfilled/rejected`): при успехе сохраняют `{ email, token: access }` в стор и `refresh` в `localStorage["refresh"]`.

Типизированные хуки — только через `app/hooks.ts` (`useAppDispatch`, `useAppSelector`).

## 5. Маршруты и страницы

### 5.1 `/` — Главная (`containers/Home.tsx`)
- Заголовок «Единая база киберугроз Кыргызской Республики» и описание.
- `SearchInput` с подсказкой «Введите IP или URL...». Логика маршрутизации поиска:
  - значение соответствует IPv4 (`/(?:[0-9]{1,3}\.){3}[0-9]{1,3}$/`) → `navigate('/black-list-ip?search=<value>')`;
  - иначе → `navigate('/black-list-url?search=<value>')`.
- `BreadCrumbsList` — три статичные плашки: «SOC — источник данных», «100+ — записей в базе», «Регулярное — насыщение базы».
- `InfoCardsList` — три карточки-ссылки на разделы.

### 5.2 `/black-list-ip` — Black List IP
- Колонки таблицы: Ip-адрес (`ip_source`), Страна (`country_source`), Дата обнаружения (`attack_date`, дата и время), Создано (`created_date`), Обновлено (`updated_date`).
- Поиск `?search=`: строка с цифры — по IP и по дате обнаружения (полная дата `15.06.2023` / `2023-06-15` или год), иначе — по стране.
- Загрузка: `getIpList` → `GET /api/cti/black-list-ip?search&limit&offset`.

### 5.3 `/black-list-url` — Black List URL
- Колонки: URL (`url_source`), Дата обнаружения (`attack_date`, дата и время), Создано (`created_date`), Обновлено (`updated_date`).
- Поиск `?search=`: полная дата (`15.06.2023` / `2023-06-15`) или год — по дате обнаружения, иначе — по URL.
- Загрузка: `getUrlList` → `GET /api/cti/black-list-url?search&limit&offset`.

### 5.4 `/compromise-identity` — Идентификаторы компрометации
- Неавторизованному пользователю вместо таблицы показывается `NotAuthTable`: размытая заглушка с замком, текстом «Доступно только для зарегистрированных пользователей» и кнопкой «Войти в систему» (открывает `EnterWindow`). Запрос к API не выполняется.
- Авторизованному: таблица с колонками Уязвимости (CVE), Сигнатура, Описание, Создано (`created_date`), Обновлено (`updated_date`). `response_measures` в таблице не выводится.
- Клик по строке копирует CVE в буфер (если он есть) и открывает `ModalDescription` с `description` («Описание») и `response_measures` («Меры противодействия»).
- Поиск `?search=`: строка, начинающаяся с `cve`, — по CVE, иначе — по сигнатуре.
- Загрузка: `getCompromises` → `GET /api/cti/threat-list?search&limit&offset` с JWT; запрос выполняется только при входе (эффект зависит от `Boolean(user)`, а не от объекта — чтобы refresh токена не вызывал повторную загрузку).

### 5.5 `*` — любой другой путь
Выводится текст `PAGE NOT FOUND` (без оформления).

### 5.6 Даты: обнаружение, создание, обновление
«Дата обнаружения» (`attack_date`, в таблицах IP и URL) и колонки «Создано» / «Обновлено» (во всех трёх таблицах) показываются одинаково. Страницы явно маппят строки из API (порядок ключей = порядок колонок, см. `TableItem`) и прогоняют `attack_date`, `created_date`, `updated_date` через `formatDateTime`: ISO-строка в UTC → `дд.мм.гггг, чч:мм` в часовом поясе браузера (`Intl.DateTimeFormat('ru-RU')`), `null` → «—».

### 5.7 Общий макет страниц-списков (`GeneralPageLayot`)
Пропсы: `title`, `subtitle`, `topActions` (на мобильных — `InfoCardsLinks` + `SearchInput`), `children` (фильтр + таблица в рамке `#486084`), `pagination` (справа снизу).

## 6. Компоненты

| Компонент | Назначение | Ключевые пропсы / поведение |
|---|---|---|
| `Header` | Логотип (ссылка на `/`), название организации (шрифт Molengo), `NavBar` | `user` |
| `NavBar` | Ссылки на разделы (только `lg+` и не на главной), кнопка «Войти» / «Выйти» | `user`; «Войти» открывает `EnterWindow`, «Выйти» → `delUser()` |
| `EnterWindow` | Модальное окно входа (MUI `Modal` + `Fade`, размытый фон) | `isOpen`, `close`. Поля «Логин» (email) и «Пароль»; пустые поля не отправляются; при успехе форма очищается и окно закрывается; на ошибку `No active account found...` — toast «Такой пользователь не найден»; во время запроса — `Spinner` |
| `SearchInput` | Крупная строка поиска с кнопкой «Поиск», Enter тоже запускает поиск | `searchFunc({ key: 'current', value })`; пустая строка игнорируется; на страницах-списках значение пишется в `?search=` |
| `InputElement` | Компактный поиск над таблицей (только `sm+`) | Без пропсов; начальное значение — из `?search=`; пишет `search=<value>&page=1`, пустая строка удаляет `search` (сброс фильтра) |
| `TableGeneral<T>` | Универсальная таблица на CSS Grid | `titles: ReactElement[]`, `rows: T[]` (обязательно `id`), `onClick?(id)`; помнит последнюю скопированную строку вместе с массивом `rows` — при новых данных отметка сбрасывается без эффекта |
| `TableItem<T>` | Строка таблицы | Рисует все поля кроме `id`/`isCopy` в порядке ключей объекта; текст обрезается до 2 строк; клик копирует **первую колонку** в буфер (`navigator.clipboard`, если она не пустая), показывает «Copy ✓» и всегда вызывает `onClick` |
| `PaginationCustom` | Пагинация + кнопка «Экспорт» | `total`, `limit`, `page`; `countPages = ceil(total/limit)`; ≤5 страниц — все, иначе 1 … p-1 p p+1 … N; пишет `page` в query |
| `ModalDescription` | Подробности сигнатуры | `item`, `isOpen`, `close`; выводит `item.description` и `item.response_measures` (с сохранением переносов строк) |
| `NotAuthTable` | Заглушка для гостей | собственный экземпляр `EnterWindow`; шапка с теми же 5 колонками, что у таблицы сигнатур |
| `InfoCard` / `InfoCardsList` | Карточки разделов на главной | `title`, `text`, `navigate` |
| `InfoCardsLinks` / `InfoCardsLinksItem` | Компактная навигация по разделам (мобильные) | `text`, `icon`, `navigateProp` |
| `BreadCrumb` / `BreadCrumbsList` | Плашки-статистика (Tailwind-классы) | `svg`, `title`, `text` |
| `MainButton` | Основная оранжевая кнопка с градиентом | `text`, `padding`, `fonts`, `borderRadius` (адаптивные объекты MUI), `onClick` |
| `Spinner` | Оверлей с `CircularProgress` поверх родителя | — |
| `BackLogo` | Декоративный фоновый логотип по центру | `pointer-events: none` |
| `Icons/*` | SVG-иконки (`createSvgIcon`), цвет через `currentColor` | стандартные пропсы `SvgIcon` |

## 7. Взаимодействие с API

### 7.1 HTTP-клиент (`src/axiosApi.ts`)
- `axios.create({ baseURL: baseUrl })`, `baseUrl = import.meta.env.VITE_API_URL ?? ""` (`src/constants.ts`). По умолчанию запросы идут на тот же origin: в проде их проксирует Nginx, в dev — прокси Vite. `VITE_API_URL` задаётся при сборке, если API живёт на другом адресе.
- Интерсептор запроса подключается в `main.tsx` вызовом `addInterceptors(store)`: добавляет `Authorization: Bearer <store.users.user.token>`.
- Интерсептор ответа: на `401` (кроме `/api/token/pair`, однократно — флаг `_retry`) берёт `refresh` из localStorage и вызывает `POST /api/token/refresh` «голым» axios (с тем же `baseURL`, без интерсепторов — чтобы не зациклиться). Успех: сохраняет новый `refresh` (если пришёл), диспатчит `updateAccessToken(access)` и повторяет исходный запрос. Ошибка или нет refresh-токена: `delUser()` — пользователь разлогинивается и входит заново.
- Store и `userSlice` импортируются в интерсепторе динамически, чтобы не было цикла store ↔ axiosApi (предупреждение Vite `INEFFECTIVE_DYNAMIC_IMPORT` при сборке ожидаемо).

### 7.2 Используемые эндпоинты

| Действие | Метод и путь | Тело / параметры | Ответ |
|---|---|---|---|
| Вход | `POST /api/token/pair` | `{ email, password }` | `{ access, refresh, email }`; ошибка 401 `{ detail, code }` |
| Обновление токена | `POST /api/token/refresh` | `{ refresh }` | `{ access, refresh }` |
| Регистрация (не используется в UI) | `POST /users/` | `{ email, password }` | `AuthResponse` / 400 `ValidationError` |
| Список IP | `GET /api/cti/black-list-ip` | `search?`, `limit`, `offset` | `BlackListIpData` |
| Список URL | `GET /api/cti/black-list-url` | то же | `BlackListUrlData` |
| Сигнатуры | `GET /api/cti/threat-list` (JWT) | то же | `CtiOutDataSchema` |
| CSV-выгрузки (не подключены) | `GET /api/cti/{black-list-ip,black-list-url,threat-list}-csv` | `search`, `limit`, `offset` | файл CSV |

Бэкенд фильтрует **только по параметру `search`** (тип поля определяется на сервере по виду строки), `limit` по умолчанию 10, `limit=0` — все записи.

### 7.3 Типы (`src/types.d.ts`)

```ts
interface Paginated<T> { total: number; result: T[]; limit: number; offset: number; }
// фактически объявлены как BlackListIpData, BlackListUrlData, BlackListCompromiseData

BlackListIpItem         { id; ip_source: string; attack_date: string; country_source: string; created_date; updated_date }
BlackListUrlItem        { id; url_source: string; attack_date: string; created_date; updated_date }
BlackListCompromiseItem { id; cve: string | null; signature: string | null; description: string; response_measures: string; created_date; updated_date }
// attack_date: string — ISO 8601; created_date / updated_date: string | null — ISO 8601, null у старых записей

User           { email: string; token: string }        // token = access JWT
LoginPost      { email; password }
AuthResponse   { email; refresh; access }
LoginError     { detail: string; code: string }
GlobalError    { error: string }
SearchQueryParamsItems { value: string; key: string }   // значение из SearchInput
ListQuery      { search?: string; limit: number; offset: number }  // аргумент thunk'ов списков
```

Обработка ошибок в thunk'ах: статус 400 (для входа — 401) → `rejectWithValue(response.data)` → попадает в `fetchError`/`loginError`; остальные ошибки пробрасываются (`rejected` без payload). Ошибки загрузки списков в UI сейчас не отображаются, `fetchLoading` тоже не используется.

## 8. Аутентификация

1. Пользователь нажимает «Войти» (в шапке или на заглушке `NotAuthTable`) → `EnterWindow`.
2. `dispatch(login({email, password})).unwrap()` → `POST /api/token/pair`.
3. Успех: `users.user = { email, token: access }` (сохраняется redux-persist в localStorage), `localStorage.refresh = refresh`.
4. `App` читает `selectUser` и передаёт `user` в `Header` и `CompromiseIdentity`; при наличии `user` раздел сигнатур загружает данные.
5. Выход: `delUser()` — очищает пользователя и refresh-токен.
6. Срок жизни access-токена определяется бэкендом (ninja-jwt); продление — интерсептором ответа (п. 7.1).

Регистрации в интерфейсе нет: thunk `register` объявлен, но нигде не вызывается, а соответствующего эндпоинта на бэкенде нет.

## 9. Стили и дизайн

- Основной способ стилизации — MUI `sx`/system-пропсы; Tailwind используется только в `BreadCrumb`.
- Адаптивность — брейкпоинты MUI: `xs` (0), `sm` (600), `md` (900), `lg` (1200), `xl` (1536). Мобильная версия списков: вместо `InputElement` показываются `InfoCardsLinks` + `SearchInput`; ссылки навигации в шапке видны только на `lg+`.
- Ширина контента: шапка — 1442px, контейнер — 1512px, страница-список — 1326px.

Палитра:

| Назначение | Цвет |
|---|---|
| Фон страницы | `#1B3153` |
| Шапка таблицы, hover строки | `#283D5D` |
| Рамки таблицы | `#486084` |
| Выпадающее меню фильтров | `#1B3351` / выбранный пункт `#1B3373` |
| Акцент (кнопки, маркеры, hover) | градиент `#EF8422 → #A86222` |
| Второстепенный текст | `#93A7C6`, `#C8CBD9` |
| Поля ввода | `#FBFBFB` / `#FFFFFF` |

Повторяющиеся приёмы: «стеклянные» карточки (`backdrop-filter: blur(12px)`, полупрозрачный градиент), оранжевый вертикальный маркер перед заголовками (`border: 4px solid #EF8422`), модальные окна со скруглением 40px и размытым фоном.

## 10. Сборка, запуск, деплой

### 10.1 Скрипты (`front/package.json`)

| Команда | Действие |
|---|---|
| `npm run dev` | dev-сервер Vite (по умолчанию `http://localhost:5173`) |
| `npm run build` | `tsc -b` (проверка типов) + `vite build` → `dist/` |
| `npm run preview` | локальный просмотр сборки |
| `npm run lint` | ESLint по `**/*.{ts,tsx}` |

Для локальной разработки запустите Django (`python manage.py runserver`, `127.0.0.1:8000`) и `npm run dev`: dev-сервер Vite проксирует `/api` и `/admin` на бэкенд (`server.proxy` в `vite.config.ts`), поэтому CORS не участвует. Другой адрес бэкенда — переменная `VITE_BACKEND_URL` при запуске `npm run dev`.

### 10.2 Docker
Фронтенд и Nginx — отдельные контейнеры, оба описаны в общем `docker-compose.yml` в корне репозитория (`signature-db/docker-compose.yml`).

`front/Dockerfile`:
1. `node:20-alpine`: `npm install` → `npm run build`.
2. `alpine`: в образ кладётся только `dist/`. При запуске контейнер очищает общий том `/dist`, копирует туда свежую сборку и завершается.

Сервисы compose, связанные с фронтендом:

| Сервис | Образ / сборка | Порты | Назначение |
|---|---|---|---|
| `frontend` (контейнер `signature_front`) | `build: ./signatureDatabase/front`, тег `ularchik/signature_front`, `pull_policy: build` | — | Пересобирается при каждом `docker compose up`, копирует сборку в том `frontend_dist` и завершается (`restart: "no"`) |
| `nginx` (контейнер `nginx`) | `nginx:stable-alpine` | `80:80` | Стартует после успешного завершения `frontend` (`service_completed_successfully`); раздаёт SPA и статику Django, проксирует API |

Тома Nginx (все только для чтения): `./nginx.conf` → `/etc/nginx/conf.d/default.conf`, `frontend_dist` → `/usr/share/nginx/html`, `static_volume`/`media_volume` → `/usr/www/app/{static,media}`.

Чтобы применить правки `nginx.conf` без пересборки: `docker compose restart nginx`.

### 10.3 Nginx (`signature-db/nginx.conf`)

| location | Поведение |
|---|---|
| `/` | статика SPA, `try_files $uri $uri/ /index.html` (fallback для клиентского роутинга) |
| `~ ^/(api\|admin)` | `proxy_pass http://django_app:8000` (имя сервиса compose) + заголовки `Host`, `X-Real-IP`, `X-Forwarded-*` |
| `/static/` | `alias /usr/www/app/static/` (статика Django) |
| `/media/` | `alias /usr/www/app/media/` |

## 11. Известные проблемы и рекомендации

Найдены при анализе кода; отсортированы по важности.

### Критичные (функциональность не работает)
1. ~~**Токен не отправляется в запросах.**~~ Исправлено: `addInterceptors(store)` вызывается в `main.tsx`.
2. ~~**Неверные эндпоинты.**~~ Исправлено: `getUrlList` → `/api/cti/black-list-url`, `getCompromises` → `/api/cti/threat-list`.
3. ~~**Фильтры не совпадают с API.**~~ Исправлено: в API уходят только `search`, `limit`, `offset`; выпадающий выбор поля в `InputElement` убран (бэкенд определяет поле сам). Если нужен поиск по конкретному полю — это доработка бэкенда.
4. ~~**Жёстко заданный `baseUrl = "http://127.0.0.1"`.**~~ Исправлено: `baseUrl = VITE_API_URL ?? ""` (тот же origin) + прокси Vite для dev.
5a. ~~**`npm run build` падал на `tsc -b`**~~ (неиспользуемые импорты, неверный тип `loginError`), из-за чего не собирался Docker-образ фронтенда. Исправлено; ESLint тоже без ошибок.
5. ~~**Прокси Nginx на `localhost:8000`.**~~ Исправлено: Nginx вынесен в отдельный контейнер, `proxy_pass http://django_app:8000`.

### Важные
6. ~~Ошибка refresh не обрабатывается.~~ Исправлено: при неудачном refresh — `delUser()`; в dev запрос идёт через прокси Vite.
7. ~~`ModalDescription` выводит захардкоженный текст.~~ Исправлено: выводятся `item.description` и `item.response_measures`.
8. Кнопка «Экспорт» в пагинации без обработчика — следует подключить CSV-эндпоинты (`*-csv`), для `threat-list-csv` с JWT (скачивание через axios + Blob).
9. ~~`SearchInput` на страницах списков всегда подставляет ключ `ip_source`.~~ Исправлено: пишет `search`.
10. Нет индикации загрузки и ошибок на страницах-списках (`fetchLoading`, `fetchError` не используются), нет пустого состояния «ничего не найдено»; `fetchError` не сбрасывается в `pending`.
11. Access-токен (через redux-persist) и refresh-токен хранятся в `localStorage` — уязвимо к XSS. Допустимо для внутреннего сервиса, но лучше хранить refresh в httpOnly-cookie.

### Мелкие
12. ~~Начальные `limit` различаются.~~ Исправлено: общая константа `PAGE_LIMIT = 10`, начальный `total = 0`.
13. ~~Зависимости `useEffect` и `setState` в эффектах.~~ Исправлено: `page` вычисляется из URL, `TableGeneral` не синхронизирует состояние через эффект.
14. Регулярное выражение IPv4 на главной не закреплено в начале строки (`^`) и не проверяет диапазон октетов (`999.1.1.1` считается IP).
15. Ненужный код: `register` thunk и типы регистрации, неиспользуемые селекторы (`selectIpListLoading`, `selectUrlOffset` и т.п. — импорты уже убраны), поля `logoutLoading/logoutError`, одинаковый `id="Enter"` у нескольких заголовков.
16. Опечатки и несогласованность текстов: «адресс» → «адрес», «компромитации» → «компрометации»; раздел называется то «Идентификаторы», то «Индикаторы компромитации». Компонент `GeneralPageLayot` → `GeneralPageLayout`; редьюсеры `*Router` логичнее назвать `*Reducer`.
17. Плашка «100+ записей в базе» статична — можно брать `total` из API.
18. В `BreadCrumb` используется класс `xs:flex-1`, но брейкпоинта `xs` в Tailwind по умолчанию нет.
19. Страница 404 без оформления; `front/README.md` — шаблон Vite, без описания проекта.
20. Тестов нет. Рекомендуется Vitest + React Testing Library (срезы, thunk'и с моком axios, `PaginationCustom.renderPages`).
