from datetime import datetime, timezone

from .config import Settings
from .exceptions import InvalidStatusTransitionError
from .repository import TicketRepository
from .schemas import (
    Priority,
    SortBy,
    SortOrder,
    Ticket,
    TicketCreate,
    TicketPage,
    TicketStatus,
    TicketUpdate,
)


ALLOWED_TRANSITIONS = {
    TicketStatus.open: {TicketStatus.in_progress},
    TicketStatus.in_progress: {TicketStatus.open, TicketStatus.resolved},
    TicketStatus.resolved: {TicketStatus.in_progress, TicketStatus.closed},
    TicketStatus.closed: set(),
}
PRIORITY_RANK = {priority: rank for rank, priority in enumerate(Priority)}


class TicketService:
    def __init__(self, repository: TicketRepository, settings: Settings) -> None:
        self._repository = repository
        self._settings = settings

    def create_ticket(self, payload: TicketCreate) -> Ticket:
        return self._repository.add(
            Ticket(
                **payload.model_dump(),
                id=self._repository.next_id(),
                created_at=datetime.now(timezone.utc),
                status=TicketStatus.open,
            )
        )

    def get_ticket(self, ticket_id: int) -> Ticket:
        return self._repository.get(ticket_id)

    def list_tickets(
        self, sort_by: SortBy, order: SortOrder, page: int, page_size: int | None
    ) -> TicketPage:
        requested_size = self._settings.default_page_size if page_size is None else page_size
        size = min(requested_size, self._settings.max_page_size)
        tickets = self._repository.list_all()
        if sort_by == "priority":
            tickets.sort(key=lambda ticket: (PRIORITY_RANK[ticket.priority], ticket.id), reverse=order == "desc")
        else:
            tickets.sort(key=lambda ticket: (ticket.created_at, ticket.id), reverse=order == "desc")
        start = (page - 1) * size
        return TicketPage(items=tickets[start:start + size], total=len(tickets), page=page, page_size=size)

    def update_ticket(self, ticket_id: int, changes: TicketUpdate) -> Ticket:
        with self._repository.transaction():
            ticket = self._repository.get(ticket_id)
            fields = changes.model_dump(exclude_unset=True)
            target = fields.get("status", ticket.status)
            if target != ticket.status and target not in ALLOWED_TRANSITIONS[ticket.status]:
                raise InvalidStatusTransitionError(ticket.status, target)
            return self._repository.update(ticket.model_copy(update=fields))

    def delete_ticket(self, ticket_id: int) -> None:
        self._repository.delete(ticket_id)
