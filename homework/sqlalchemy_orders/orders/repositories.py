from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from .models import Order, User


class UserRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def create(self, email: str, balance: Decimal) -> User:
        user = User(email=email, balance=balance)
        self.session.add(user)
        return user

    def get_by_id(self, user_id: int, *, for_update: bool = False) -> User | None:
        if for_update:
            statement = select(User).where(User.id == user_id).with_for_update()
            return self.session.scalar(statement.execution_options(populate_existing=True))
        return self.session.get(User, user_id)

    def get_by_email(self, email: str) -> User | None:
        return self.session.scalar(select(User).where(User.email == email))

    def list_with_orders(self) -> list[User]:
        statement = select(User).options(selectinload(User.orders)).order_by(User.id)
        return list(self.session.scalars(statement))


class OrderRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def create(self, user: User, amount: Decimal, status: str) -> Order:
        order = Order(user=user, amount=amount, status=status)
        self.session.add(order)
        return order
