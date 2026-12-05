from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from pathlib import Path
from threading import Barrier
from unittest.mock import patch

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import MetaData, Table, event, func, inspect, select, update
from sqlalchemy.orm import Session

from orders.database import make_engine
from orders.models import Order, User
from orders.repositories import OrderRepository, UserRepository
from orders.service import InsufficientBalanceError, create_order


@pytest.fixture
def database(tmp_path, monkeypatch):
    url = f"sqlite:///{tmp_path / 'orders.db'}"
    monkeypatch.setenv("DATABASE_URL", url)
    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    engine = make_engine(url)
    try:
        yield engine, config
    finally:
        engine.dispose()


@pytest.fixture
def engine(database):
    engine, config = database
    command.upgrade(config, "head")
    return engine


def register_user(engine, email: str = "reader@example.com") -> int:
    with Session(engine) as session, session.begin():
        user = UserRepository(session).create(email, Decimal("100.00"))
        session.flush()
        return user.id


def test_upgrade_downgrade_and_existing_orders(database):
    engine, config = database
    command.upgrade(config, "0001")
    assert {"users", "orders"} <= set(inspect(engine).get_table_names())
    assert inspect(engine).get_foreign_keys("orders")[0]["referred_table"] == "users"
    initial_orders = Table("orders", MetaData(), autoload_with=engine)
    assert "status" not in initial_orders.c

    user_id = register_user(engine)
    with engine.begin() as connection:
        result = connection.execute(
            initial_orders.insert().values(user_id=user_id, amount=Decimal("10.00"))
        )
        order_id = result.inserted_primary_key[0]

    command.upgrade(config, "head")
    with Session(engine) as session:
        order = session.get(Order, order_id)
        assert order.status == "pending"
        assert order.user.id == user_id
    with engine.begin() as connection:
        connection.execute(update(Order).where(Order.id == order_id).values(status="completed"))
        assert connection.scalar(select(Order.status).where(Order.id == order_id)) == "completed"

    command.downgrade(config, "0001")
    assert "status" not in {column["name"] for column in inspect(engine).get_columns("orders")}
    command.upgrade(config, "head")
    with Session(engine) as session:
        order = session.get(Order, order_id)
        assert (order.amount, order.status) == (Decimal("10.00"), "pending")
    command.check(config)
    print("0001 → 0002: pending; downgrade: колонки нет; повторный upgrade: pending")


def test_successful_order_and_repo_lookup(engine):
    user_id = register_user(engine)
    with Session(engine, expire_on_commit=False) as session:
        order = create_order(session, user_id, Decimal("25.50"))
        assert order.id is not None
        assert order.status == "pending"
    with Session(engine) as session:
        users = UserRepository(session)
        user = users.get_by_email("reader@example.com")
        assert user == users.get_by_id(user_id)
        assert user.balance == Decimal("74.50")
        assert [item.amount for item in user.orders] == [Decimal("25.50")]


def test_rollback_after_debit_before_insert(engine):
    user_id = register_user(engine)

    def fail_before_insert(repository, user, amount, status):
        repository.session.flush()
        balance = repository.session.scalar(select(User.balance).where(User.id == user_id))
        assert balance == Decimal("75.00")
        raise RuntimeError("Искусственный сбой до вставки заказа")

    with Session(engine) as session, patch.object(OrderRepository, "create", fail_before_insert):
        with pytest.raises(RuntimeError, match="Искусственный сбой"):
            create_order(session, user_id, Decimal("25.00"))

    with Session(engine) as session:
        assert session.get(User, user_id).balance == Decimal("100.00")
        assert session.scalar(select(func.count(Order.id))) == 0


def test_rejects_bad_amount_missing_user_and_insufficient_balance(engine):
    user_id = register_user(engine)
    with Session(engine) as session:
        for amount in (Decimal("0"), Decimal("-1"), Decimal("0.001"), Decimal("NaN")):
            with pytest.raises(ValueError):
                create_order(session, user_id, amount)
        with pytest.raises(LookupError):
            create_order(session, user_id + 1, Decimal("1.00"))
        with pytest.raises(InsufficientBalanceError):
            create_order(session, user_id, Decimal("100.01"))
    with Session(engine) as session:
        assert session.get(User, user_id).balance == Decimal("100.00")
        assert session.scalar(select(func.count(Order.id))) == 0


def test_two_concurrent_orders_cannot_overdraw(engine):
    user_id = register_user(engine)
    ready = Barrier(2, timeout=5)

    def place_order(_: int) -> bool:
        with Session(engine) as session:
            ready.wait()
            try:
                create_order(session, user_id, Decimal("60.00"))
            except InsufficientBalanceError:
                return False
            return True

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(place_order, range(2))) == [False, True]
    with Session(engine) as session:
        assert session.get(User, user_id).balance == Decimal("40.00")
        assert session.scalar(select(func.count(Order.id))) == 1


def test_selectinload_reduces_selects(engine):
    for index in range(3):
        user_id = register_user(engine, f"reader{index}@example.com")
        with Session(engine) as session:
            create_order(session, user_id, Decimal("10.00"))

    statements = []

    def count_selects(_conn, _cursor, statement, _params, _context, _executemany):
        if statement.lstrip().upper().startswith("SELECT"):
            statements.append(statement)

    event.listen(engine, "before_cursor_execute", count_selects)
    try:
        with Session(engine) as session:
            users = session.scalars(select(User).order_by(User.id)).all()
            naive = [(user.email, [order.amount for order in user.orders]) for user in users]
        naive_count = len(statements)
        statements.clear()
        with Session(engine) as session:
            users = UserRepository(session).list_with_orders()
            eager = [(user.email, [order.amount for order in user.orders]) for user in users]
        eager_count = len(statements)
    finally:
        event.remove(engine, "before_cursor_execute", count_selects)

    assert naive == eager
    assert naive_count == 4
    assert eager_count == 2
    assert " IN " in statements[1].upper()
    print(f"Ленивая загрузка SELECT={naive_count}, selectinload SELECT={eager_count}")
    print(statements[1])
