from datetime import datetime, timezone

from .exceptions import OrderAlreadyCompletedError, OrderNotFoundError
from .repository import OrderRepository
from .schemas import Order, OrderCreate, OrderSort, OrderStatus, OrderUpdate


class OrderService:
    def __init__(self, repository: OrderRepository) -> None:
        self._repository = repository

    def create_order(self, payload: OrderCreate) -> Order:
        order = Order(
            **payload.model_dump(),
            id=self._repository.next_id(),
            status=OrderStatus.pending,
            created_at=datetime.now(timezone.utc),
        )
        return self._repository.add(order)

    def get_order(self, order_id: int) -> Order:
        order = self._repository.get_by_id(order_id)
        if order is None:
            raise OrderNotFoundError(order_id)
        return order

    def list_orders(
        self, status: OrderStatus | None, limit: int, offset: int, sort_by: OrderSort
    ) -> list[Order]:
        orders = self._repository.get_all()
        if status is not None:
            orders = [order for order in orders if order.status == status]
        if sort_by == "drink":
            orders.sort(key=lambda order: (order.drink.casefold(), order.id))
        else:
            orders.sort(key=lambda order: (order.created_at, order.id))
        return orders[offset:offset + limit]

    def count_orders(self) -> int:
        return len(self._repository.get_all())

    def update_order(self, order_id: int, changes: OrderUpdate) -> Order:
        with self._repository.transaction():
            self._check_editable(order_id)
            fields = changes.model_dump(exclude_unset=True, exclude_none=True)
            return self._repository.update(order_id, fields)

    def delete_order(self, order_id: int) -> None:
        with self._repository.transaction():
            self._check_editable(order_id)
            self._repository.delete(order_id)

    def _check_editable(self, order_id: int) -> None:
        if self.get_order(order_id).status == OrderStatus.completed:
            raise OrderAlreadyCompletedError(order_id)
