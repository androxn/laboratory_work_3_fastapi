from threading import RLock

from .exceptions import TicketNotFoundError
from .schemas import Ticket


class TicketRepository:
    """Хранилище тикетов в памяти процесса."""

    def __init__(self) -> None:
        self._tickets: dict[int, Ticket] = {}
        self._next_id = 1
        self._lock = RLock()

    def transaction(self):
        """Удерживает блокировку между чтением и изменением тикета."""
        return self._lock

    def add(self, ticket: Ticket) -> Ticket:
        with self._lock:
            self._tickets[ticket.id] = ticket
            return ticket

    def get(self, ticket_id: int) -> Ticket:
        with self._lock:
            ticket = self._tickets.get(ticket_id)
            if ticket is None:
                raise TicketNotFoundError(ticket_id)
            return ticket

    def list_all(self) -> list[Ticket]:
        with self._lock:
            return list(self._tickets.values())

    def update(self, ticket: Ticket) -> Ticket:
        with self._lock:
            if ticket.id not in self._tickets:
                raise TicketNotFoundError(ticket.id)
            self._tickets[ticket.id] = ticket
            return ticket

    def delete(self, ticket_id: int) -> None:
        with self._lock:
            if self._tickets.pop(ticket_id, None) is None:
                raise TicketNotFoundError(ticket_id)

    def next_id(self) -> int:
        with self._lock:
            ticket_id = self._next_id
            self._next_id += 1
            return ticket_id
