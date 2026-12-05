# ДЗ5. Учёт заказов кофейни

Выполните из этой папки в виртуальном окружении.

```bash
python -m pip install -r requirements.txt
cp .env.example .env
python -m uvicorn main:app --reload
```

Откройте [Swagger UI](http://127.0.0.1:8000/docs) и создайте заказ через `POST /orders`.

```json
{"drink": "Латте", "size": "medium", "quantity": 2, "customer_name": "Ирина"}
```

Возьмите `id` из ответа. Через `GET /orders` можно посмотреть список, через PATCH — отправить `{"status":"ready"}`. DELETE удаляет заказ и возвращает 204. Если снова запросить его по id, придёт 404.

У списка есть фильтр `status`, параметры `limit` и `offset` и сортировка по времени или названию напитка. Текущее число заказов видно в `GET /info`.
