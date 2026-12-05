from decimal import Decimal
from uuid import uuid4

from sqlalchemy.orm import Session

from .database import database_url, make_engine
from .repositories import UserRepository
from .service import create_order


def main() -> None:
    engine = make_engine(database_url())
    with Session(engine, expire_on_commit=False) as session:
        with session.begin():
            user = UserRepository(session).create(f"demo-{uuid4().hex}@example.com", Decimal("100.00"))
        order = create_order(session, user.id, Decimal("25.00"))
        print(f"Заказ {order.id} — {order.status}, сумма {order.amount}, остаток {user.balance}")
    engine.dispose()


if __name__ == "__main__":
    main()
