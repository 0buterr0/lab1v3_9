# Лабораторна робота 1 — Інтернет-магазин (Варіант 9)

Серверний вебдодаток на Python з власною реалізацією Front Controller / MVC / DAO без використання вебфреймворків та ORM.

## Стек

- Python 3.10+
- `http.server` — низькорівневий HTTP-сервер
- `sqlite3` (stdlib) — SQL база даних, raw-запити через DAO
- `Jinja2` — шаблонізатор для Views
- `http.cookies` (stdlib) — сесії на основі cookie
- `unittest` (stdlib) — юніт-тести

## Встановлення та запуск

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python run.py
```

Сервер слухає на `http://127.0.0.1:8000`.

При першому запуску створюється файл `shop.sqlite` зі схемою та сидовими користувачами:

- `admin` / `admin123` — адміністратор
- `client` / `client123` — клієнт

## Структура

```
src/
  core/        Сервер, роутер, фронт-контролер, сесії, шаблони, логування
  dao/         BaseDAO + UserDAO / ProductDAO / OrderDAO (raw SQL)
  models/      Доменні моделі (User, Product, Order)
  controllers/ Контролери (auth, catalog, orders, admin)
views/         Jinja2-шаблони
static/        CSS
tests/         Юніт-тести
```

## Тести

```powershell
python -m unittest discover -s tests -v
```

## Реалізовані вимоги

- pip (`requirements.txt`)
- Власний роутинг по HTTP-запитам (Front Controller + Route Patterns)
- Власний MVC pattern
- DAO pattern, ручні SQL-запити, без ORM
- Jinja2 як template engine
- Сесії на основі Cookie, redirect неавтентифікованих
- HTTP Forms для CRUD
- Логування
- ООП: успадкування (BaseController, BaseDAO), поліморфізм (handle/CRUD), інкапсуляція
- Юніт-тести
