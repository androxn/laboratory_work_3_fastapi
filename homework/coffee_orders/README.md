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

Запомните полученный `id`. Проверьте `GET /orders`, затем отправьте `{"status":"ready"}` через `PATCH /orders/{order_id}`. Список поддерживает `status`, `limit`, `offset` и сортировку по `created_at` или `drink`. Удаление через `DELETE` возвращает 204, повторное чтение заказа — 404. `GET /info` показывает название и число заказов в памяти.
