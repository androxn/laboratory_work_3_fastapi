from itertools import count
from threading import RLock

from .exceptions import OrderNotFoundError
from .schemas import Order


class OrderRepository:
    def __init__(self) -> None:
        self._orders: list[Order] = []
        self._ids = count(1)
        self._lock = RLock()

    def transaction(self):
        return self._lock

    def next_id(self) -> int:
        with self._lock:
            return next(self._ids)

    def get_all(self) -> list[Order]:
        with self._lock:
            return self._orders.copy()

    def get_by_id(self, order_id: int) -> Order | None:
        with self._lock:
            for order in self._orders:
                if order.id == order_id:
                    return order
            return None

    def add(self, order: Order) -> Order:
        with self._lock:
            self._orders.append(order)
            return order

    def update(self, order_id: int, update_data: dict[str, object]) -> Order:
        with self._lock:
            for index, order in enumerate(self._orders):
                if order.id == order_id:
                    updated = order.model_copy(update=update_data)
                    self._orders[index] = updated
                    return updated
            raise OrderNotFoundError(order_id)

    def delete(self, order_id: int) -> None:
        with self._lock:
            for index, order in enumerate(self._orders):
                if order.id == order_id:
                    del self._orders[index]
                    return
            raise OrderNotFoundError(order_id)
