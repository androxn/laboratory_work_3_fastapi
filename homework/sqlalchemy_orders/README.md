# ДЗ7. SQLAlchemy и Alembic

Из этой папки в виртуальном окружении установите зависимости, примените миграции и запустите демо.

```bash
python -m pip install -r requirements.txt
python -m alembic upgrade head
python -m orders.demo
python -m alembic check
python -m pytest -q -s
```

При запуске по умолчанию используется файл SQLite `orders.db`. Демо создаёт нового пользователя с балансом 100,00 и заказ на 25,00. На экране появится заказ в статусе `pending` и остаток 75,00. Тесты выделяют для каждого случая отдельную временную базу.

Для PostgreSQL установите `psycopg[binary]` и задайте `DATABASE_URL` с адресом своей базы. Приложение и Alembic используют эту переменную.

Ход миграций, проверка отката и счётчик SQL приведены в [REPORT.md](REPORT.md).
