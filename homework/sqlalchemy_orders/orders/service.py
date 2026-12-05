from decimal import Decimal

from sqlalchemy.orm import Session

from .models import Order
from .repositories import OrderRepository, UserRepository


class InsufficientBalanceError(ValueError):
    """Запрошенная сумма превышает доступный баланс."""


def create_order(session: Session, user_id: int, amount: Decimal) -> Order:
    """Выполняет списание и создание заказа в сессии без активной транзакции."""
    if not amount.is_finite() or not 0 < amount <= Decimal("9999999999.99"):
        raise ValueError("Сумма должна быть положительной и помещаться в NUMERIC(12, 2).")
    if amount != amount.quantize(Decimal("0.01")):
        raise ValueError("У суммы может быть не больше двух знаков после запятой.")

    users = UserRepository(session)
    orders = OrderRepository(session)
    with session.begin():
        connection = session.connection()
        if connection.dialect.name == "sqlite":
            # SQLite не поддерживает блокировку отдельной строки в SELECT.
            connection.exec_driver_sql("BEGIN IMMEDIATE")
        user = users.get_by_id(user_id, for_update=True)
        if user is None:
            raise LookupError(f"Пользователь {user_id} не найден")
        if user.balance < amount:
            raise InsufficientBalanceError("Недостаточно средств")

        user.balance -= amount
        order = orders.create(user, amount, status="pending")
        session.flush()
    return order
