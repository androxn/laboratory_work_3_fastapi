from datetime import datetime, timezone
from enum import Enum
from functools import lru_cache
from itertools import count
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, HTTPException, Query, Response, status
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Учёт заказов кофейни"
    default_page_size: int = Field(default=10, ge=1)
    max_page_size: int = Field(default=50, ge=1, le=100)

    @model_validator(mode="after")
    def check_page_sizes(self):
        if self.default_page_size > self.max_page_size:
            raise ValueError("DEFAULT_PAGE_SIZE должен быть не больше MAX_PAGE_SIZE")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()


class DrinkSize(str, Enum):
    small = "small"
    medium = "medium"
    large = "large"


class OrderStatus(str, Enum):
    pending = "pending"
    ready = "ready"
    completed = "completed"


DrinkName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
OrderSort = Literal["created_at", "drink"]


class OrderCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    drink: DrinkName = Field(description="Название напитка из меню", examples=["Латте"])
    size: DrinkSize = Field(description="Размер порции", examples=["medium"])
    quantity: int = Field(gt=0, description="Количество порций", examples=[2])
    customer_name: str | None = Field(default=None, description="Имя клиента", examples=["Ирина"])


class OrderUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    drink: DrinkName | None = None
    size: DrinkSize | None = None
    quantity: int | None = Field(default=None, gt=0)
    customer_name: str | None = None
    status: OrderStatus | None = Field(default=None, description="Статус заказа", examples=["ready"])


class Order(OrderCreate):
    id: int
    status: OrderStatus
    created_at: datetime


SettingsDep = Annotated[Settings, Depends(get_settings)]
app = FastAPI(
    title=get_settings().app_name,
    description="Создание и учёт заказов для одной кофейни.",
    version="1.0.0",
)
orders: dict[int, Order] = {}
order_ids = count(1)


def find_order(order_id: int) -> Order:
    order = orders.get(order_id)
    if order is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Заказ с id={order_id} не найден")
    return order


@app.get("/", tags=["Сервис"], summary="Приветствие сервиса")
async def root(settings: SettingsDep) -> dict[str, str]:
    return {"message": f"Добро пожаловать в сервис «{settings.app_name}»"}


@app.get("/info", tags=["Сервис"], summary="Сведения о сервисе")
async def info(settings: SettingsDep) -> dict[str, str | int]:
    return {"app_name": settings.app_name, "orders_count": len(orders)}


@app.post("/orders", response_model=Order, status_code=201, tags=["Заказы"], summary="Создать заказ")
async def create_order(order: OrderCreate) -> Order:
    created = Order(
        **order.model_dump(),
        id=next(order_ids),
        status=OrderStatus.pending,
        created_at=datetime.now(timezone.utc),
    )
    orders[created.id] = created
    return created


@app.get("/orders", response_model=list[Order], tags=["Заказы"], summary="Получить список заказов")
async def list_orders(
    settings: SettingsDep,
    status_filter: Annotated[OrderStatus | None, Query(alias="status")] = None,
    limit: Annotated[int | None, Query(ge=1, le=100)] = None,
    offset: Annotated[int, Query(ge=0)] = 0,
    sort_by: OrderSort = "created_at",
) -> list[Order]:
    page_size = settings.default_page_size if limit is None else limit
    if page_size > settings.max_page_size:
        raise HTTPException(status_code=422, detail=f"limit должен быть не больше {settings.max_page_size}")
    selected = list(orders.values())
    if status_filter is not None:
        selected = [order for order in selected if order.status == status_filter]
    if sort_by == "drink":
        selected.sort(key=lambda order: (order.drink.casefold(), order.id))
    else:
        selected.sort(key=lambda order: (order.created_at, order.id))
    return selected[offset:offset + page_size]


@app.get("/orders/{order_id}", response_model=Order, tags=["Заказы"], summary="Получить заказ")
async def get_order(order_id: int) -> Order:
    return find_order(order_id)


@app.patch("/orders/{order_id}", response_model=Order, tags=["Заказы"], summary="Изменить заказ")
async def update_order(order_id: int, changes: OrderUpdate) -> Order:
    order = find_order(order_id)
    fields = changes.model_dump(exclude_unset=True, exclude_none=True)
    updated = order.model_copy(update=fields)
    orders[order_id] = updated
    return updated


@app.delete("/orders/{order_id}", status_code=204, tags=["Заказы"], summary="Отменить заказ")
async def delete_order(order_id: int) -> Response:
    find_order(order_id)
    del orders[order_id]
    return Response(status_code=status.HTTP_204_NO_CONTENT)
