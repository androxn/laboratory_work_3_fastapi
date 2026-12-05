from datetime import datetime
from enum import Enum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints


class Priority(str, Enum):
    low = "low"
    normal = "normal"
    high = "high"
    urgent = "urgent"


class TicketStatus(str, Enum):
    open = "open"
    in_progress = "in_progress"
    resolved = "resolved"
    closed = "closed"


SortBy = Literal["created_at", "priority"]
SortOrder = Literal["asc", "desc"]


class TicketCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    description: str | None = None
    priority: Priority = Priority.normal
    assignee: str | None = None


class TicketUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    description: str | None = None
    priority: Priority = Field(default=Priority.normal, description="При пропуске поле сохраняется.")
    assignee: str | None = None
    status: TicketStatus = Field(default=TicketStatus.open, description="При пропуске поле сохраняется.")


class Ticket(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: int
    title: str
    description: str | None
    priority: Priority
    status: TicketStatus
    assignee: str | None
    created_at: datetime


class TicketPage(BaseModel):
    items: list[Ticket]
    total: int
    page: int
    page_size: int


class ErrorResponse(BaseModel):
    detail: str
