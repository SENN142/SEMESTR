# AutoPrice

Семестровая работа — Кулякин Арсентий Николаевич, КБ-241, 3 курс.
Учебный веб-сервис оценки стоимости подержанных автомобилей на британском рынке по данным объявлений 2020 года.

## Быстрый запуск Docker

Требуется Docker Desktop / Docker Engine с Compose. В корне проекта:

```powershell
powershell -ExecutionPolicy Bypass -File .\setup-env.ps1
```

Скрипт создаёт .env с уникальными секретами, не перезаписывая существующий файл. При ручной настройке можно скопировать .env.example и заменить пустой SECRET_KEY и CHANGE_ME. Для Docker хост базы — db. Если пароль содержит спецсимволы URL, их нужно percent-encode в DATABASE_URL.

```powershell
docker compose up --build
```

Открой http://localhost:5000, создай аккаунт, войди, рассчитай стоимость и проверь историю.
Документация API: http://localhost:8000/docs. Остановка: docker compose down. Данные сохраняются в postgres_data.

## Локальная разработка

Python 3.12 и uv. Проект использует lock-файл. Установить зависимости:

```powershell
uv sync --locked --python 3.12
uv run --locked python -m scripts.train
```

Для запуска без Docker нужен PostgreSQL: создай отдельную базу и роль, укажи действительный DATABASE_URL с хостом localhost вместо db. SECRET_KEY обязателен. Для локального запуска ML_API_URL=http://127.0.0.1:8000.

```powershell
uv run --locked alembic upgrade head
uv run --locked uvicorn autoprice.api.main:app_factory --factory --port 8000
```

Во втором терминале:

```powershell
uv run --locked flask --app autoprice.web.main:create_app run --port 5000
```

Быстрая демонстрация без Docker и PostgreSQL: powershell -ExecutionPolicy Bypass -File .\run-local.ps1. Скрипт запускает оба веб-сервиса с SQLite. Для ручной демонстрации без PostgreSQL (не заменяет проверку по требованиям) можно выполнить 
`$env:DATABASE_URL = 'sqlite:///demo.sqlite'` в обоих терминалах и продолжить с миграции.

## Архитектура

Браузер → Flask :5000 → HTTP → FastAPI :8000 → обученная модель.
Flask → SQLAlchemy → PostgreSQL :5432 (пользователи и история). База используется Flask, поскольку данные принадлежат авторизованным пользователям; ML API не получает пароль или идентификатор пользователя.

- domain: сущности, тип CarData, проверка признаков, интерфейсы Protocol; не зависит от веба/БД.
- services: регистрация, вход, прогноз и история; зависят от domain.
- infrastructure: репозиторий SQLAlchemy, WerkzeugPasswords, HTTP-клиент, загрузка ML-модели.
- web: Flask, обработчики, Flask-WTF, HTML-шаблоны Bootstrap.
- api: FastAPI, Pydantic и HTTP-эндпоинты.
- scripts/train.py: обучение модели и запись артефактов.
- migrations: Alembic, таблицы users и predictions (1:N, внешний ключ user_id).
- tests: модульные тесты сервисов, API с настоящей моделью, интеграция Flask и SQLAlchemy.

Зависимости внедряются конструкторами AuthService и PredictionService; веб-фабрика связывает конкретные адаптеры. Flask не импортирует ML-модель. API получает модель через интерфейс PriceModel.

## Модель

Датасет 100,000 UK Used Car Data set, CC0, обновлён 4 июля 2020: https://www.kaggle.com/datasets/adityadesai13/used-car-dataset-ford-and-mercedes. Подробности и исходный URL в data/README.md.
Цель: price, цена объявления в фунтах стерлингов (GBP). Не актуальная цена российского рынка.
Признаки: марка и модель (одна категория), год регистрации (2000–2020), пробег в км (переведён из миль), топливо, коробка передач, объём двигателя в литрах. Каталог из 191 сочетания марки и модели формируется по обучающей выборке.
Удалены строки с пропусками в выбранных полях и точные дубликаты. Разбиение группирует одинаковые комбинации входных признаков; иначе они могли бы попасть одновременно в обучение и тест.
OneHotEncoder превращает категории в числовые признаки, RandomForestRegressor усредняет деревья. Обучение и fit кодировщика только на train. Оценка только на test.
Метрики: MAE = 1650.95 GBP, R² = 0.9220; 77 971 строка обучения, 19 517 тестовых. Из 99 187 исходных строк осталось 97 488 после очистки. Случайный лес: 70 деревьев, глубина до 18, минимум 4 наблюдения в листе. Подробности в artifacts/model-info.json.
MAE — средний модуль ошибки в GBP; R² — качество объяснения вариации относительно простого предсказания средним. R² не является процентом точности.

## API

- GET /health — статус готовности загруженной модели.
- GET /model-info — версия, признаки, метрики, датасет.
- POST /predict — JSON → историческая стоимость.

```json
{"vehicle":"Toyota Yaris","fuel_type":"Petrol","transmission":"Manual","year":2018,"mileage_km":70000,"engine_size":1.5}
```

Ответ: prediction (число), currency ("GBP"). Неверные значения — HTTP 422.

## Переменные окружения

SECRET_KEY — ключ сессий и CSRF; DATABASE_URL — URL SQLAlchemy; POSTGRES_USER, POSTGRES_PASSWORD, POSTGRES_DB — настройки контейнера базы; ML_API_URL — адрес API; MODEL_DIR — каталог модели (по умолчанию artifacts); COOKIE_SECURE=1 — для HTTPS. В локальном HTTP оставь 0. Секреты в .env, файл игнорируется Git.

## Страницы

Регистрация — логин и пароль. Вход — проверка учётных данных. Оценка — форма с шестью признаками и результатом. История — собственные запросы. Старые прогнозы модели 1985 года не удаляются, помечаются USD; новые прогнозы — GBP. Выход — POST с CSRF. Прогноз и история закрыты для неавторизованных пользователей. Пароли хэшируются Werkzeug. Bootstrap CSS хранится локально (MIT).

## Проверки

```powershell
uv run --locked ruff check
uv run --locked ruff format --check
uv run --locked mypy
uv run --locked pytest
uv run --locked pre-commit install --hook-type pre-commit --hook-type commit-msg
uv run --locked pre-commit run --all-files
```
