from typing import Annotated

from fastapi import APIRouter, Query, Response, status

from ..dependencies import ServiceDep
from ..schemas import ErrorResponse, SortBy, SortOrder, Ticket, TicketCreate, TicketPage, TicketUpdate


router = APIRouter(prefix="/tickets", tags=["tickets"])
NOT_FOUND = {404: {"model": ErrorResponse, "description": "Тикет не найден"}}


@router.post("", response_model=Ticket, status_code=status.HTTP_201_CREATED, summary="Создать тикет")
def create_ticket(payload: TicketCreate, service: ServiceDep) -> Ticket:
    return service.create_ticket(payload)


@router.get("", response_model=TicketPage, summary="Получить список тикетов")
def list_tickets(
    service: ServiceDep,
    sort_by: SortBy = "created_at",
    order: SortOrder = "desc",
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int | None, Query(ge=1)] = None,
) -> TicketPage:
    return service.list_tickets(sort_by, order, page, page_size)


@router.get("/{ticket_id}", response_model=Ticket, responses=NOT_FOUND, summary="Получить тикет по id")
def get_ticket(ticket_id: int, service: ServiceDep) -> Ticket:
    return service.get_ticket(ticket_id)


@router.patch(
    "/{ticket_id}",
    response_model=Ticket,
    responses={**NOT_FOUND, 409: {"model": ErrorResponse, "description": "Запрещённый переход статуса"}},
    summary="Изменить часть данных тикета",
)
def update_ticket(ticket_id: int, changes: TicketUpdate, service: ServiceDep) -> Ticket:
    return service.update_ticket(ticket_id, changes)


@router.delete(
    "/{ticket_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=NOT_FOUND,
    summary="Удалить тикет",
)
def delete_ticket(ticket_id: int, service: ServiceDep) -> Response:
    service.delete_ticket(ticket_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
