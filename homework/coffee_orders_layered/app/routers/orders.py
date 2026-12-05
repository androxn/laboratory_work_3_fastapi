from typing import Annotated

from fastapi import APIRouter, Query, Response, status

from ..dependencies import PaginationDep, ServiceDep
from ..schemas import Order, OrderCreate, OrderSort, OrderStatus, OrderUpdate


router = APIRouter(prefix="/orders", tags=["Заказы"])


@router.post("", response_model=Order, status_code=201, summary="Создать заказ")
def create_order(order: OrderCreate, service: ServiceDep) -> Order:
    return service.create_order(order)


@router.get("", response_model=list[Order], summary="Получить список заказов")
def list_orders(
    service: ServiceDep,
    pagination: PaginationDep,
    status_filter: Annotated[OrderStatus | None, Query(alias="status")] = None,
    sort_by: OrderSort = "created_at",
) -> list[Order]:
    return service.list_orders(status_filter, pagination.limit, pagination.offset, sort_by)


@router.get("/{order_id}", response_model=Order, summary="Получить заказ")
def get_order(order_id: int, service: ServiceDep) -> Order:
    return service.get_order(order_id)


@router.patch("/{order_id}", response_model=Order, summary="Изменить заказ")
def update_order(order_id: int, changes: OrderUpdate, service: ServiceDep) -> Order:
    return service.update_order(order_id, changes)


@router.delete("/{order_id}", status_code=204, summary="Отменить заказ")
def delete_order(order_id: int, service: ServiceDep) -> Response:
    service.delete_order(order_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
