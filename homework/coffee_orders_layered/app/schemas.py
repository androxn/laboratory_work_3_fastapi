from datetime import datetime
from enum import Enum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints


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
