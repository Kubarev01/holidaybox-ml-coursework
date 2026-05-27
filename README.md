# HolidayBox ML Coursework

Проект решает задачу прогнозирования временного ряда продаж по магазинам Walmart.
Источник данных - публичный датасет Hugging Face [`large-traversaal/Walmart-sales`](https://huggingface.co/datasets/large-traversaal/Walmart-sales).

Коротко: данные один раз загружаются в Postgres, при обучении из Postgres создаются CSV-снапшоты, по ним обучается отдельная модель для каждого магазина, а API прогноза читает сохраненные модели и строит прогноз недельных продаж.

## Сервисы

- `ml` - сервис обучения моделей, FastAPI на порту `8001`.
- `ml_api` - сервис пользовательского API прогноза, FastAPI на порту `8000`.
- `src/frontend` - React-интерфейс на Vite, по умолчанию `http://localhost:5173`.
- `db` - Postgres для исходных таблиц, результатов обучения и результатов прогнозов.
- `redis` - хранилище refresh-токенов и blacklist отозванных JWT.
- `pgadmin` - веб-интерфейс для просмотра Postgres.

Оба backend-сервиса используют общие директории:

- `data/` - локальные CSV, SQLite fallback и CSV-снапшоты.
- `artifacts/` - EDA-графики, обученные модели и legacy-копии моделей.

## Быстрый Запуск Через Docker

```bash
docker compose up --build
```

Первичная загрузка датасета в Postgres:

```bash
docker compose run --rm ml holidaybox-ml-load-huggingface
```

Обучение:

```bash
curl http://localhost:8001/train
```

Прогноз:

```bash
TOKEN=$(curl -s -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin"}' | python -c 'import json,sys; print(json.load(sys.stdin)["access_token"])')

curl -X POST http://localhost:8000/forecast \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "model_version": "latest",
    "store_ids": [1, 2, 3],
    "horizon": {
      "start_date": "2026-06-01",
      "end_date": "2026-06-07"
    }
  }'
```

## Локальный Запуск

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[test]"
```

Настроить Postgres:

```bash
export PG_CONN="postgresql://holidaybox:holidaybox@localhost:5432/holidaybox"
export PG_SCHEMA="public"
export REDIS_URL="redis://localhost:6379/0"
export JWT_SECRET_KEY="<your-random-secret>"
export AUTH_USERNAME="admin"
export AUTH_PASSWORD="admin"
```

Access JWT живет 10 минут. Refresh JWT хранится в Redis 7 дней, `/auth/logout` добавляет access/refresh токены в blacklist по `jti`.

Загрузить датасет:

```bash
holidaybox-ml-load-huggingface
```

Запустить ML-сервис:

```bash
uvicorn holidaybox_ml.main:app --reload --host 0.0.0.0 --port 8001
```

Запустить API прогноза:

```bash
uvicorn holidaybox_ml_api.main:app --reload --host 0.0.0.0 --port 8000
```

Запустить React-интерфейс:

```bash
cd src/frontend
npm install
npm run dev
```

Интерфейс будет доступен на `http://localhost:5173`.

## Основной Data Flow

1. `holidaybox-ml-load-huggingface` скачивает CSV в `data/raw/huggingface/walmart_sales/`.
2. CSV нормализуются и загружаются в Postgres-таблицы:
   - `walmart_train`
   - `walmart_stores`
   - `walmart_features`
   - `walmart_test`
3. `/train` читает таблицы из Postgres и сохраняет CSV-снапшоты в `data/snapshots/`.
4. Из `walmart_train` строится недельный ряд продаж по каждому магазину: `week_date`, `store_id`, `units_sold`.
5. Для каждого магазина обучается отдельная модель `HistGradientBoostingRegressor`.
6. Модели сохраняются в `artifacts/models/latest/by_store/{store_id}/model.pkl`.
7. `/forecast` читает модели из `artifacts/`, генерирует недельные точки прогноза (`W-FRI`) и возвращает прогноз.
8. Запросы и результаты прогноза сохраняются в Postgres:
   - `store_forecast_requests`
   - `store_forecast_results`
   - `store_forecast_errors`

## Что Прогнозируется

В поле `units` API возвращает прогноз среднего недельного значения `Weekly_Sales` по отделам выбранного магазина.
Исходный датасет хранит строки уровня `Store + Dept + Date`, поэтому проект не суммирует все отделы магазина в одну огромную величину.


## Проверки

Backend:

```bash
PG_CONN= DATA_SOURCE=huggingface python -m pytest
```

Frontend:

```bash
cd src/frontend
npm run build
```
