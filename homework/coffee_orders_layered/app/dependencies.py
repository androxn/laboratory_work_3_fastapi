from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, HTTPException, Query

from .config import Settings, get_settings
from .repository import OrderRepository
from .service import OrderService


_repository = OrderRepository()


def get_repository() -> OrderRepository:
    return _repository


def get_service(repository: Annotated[OrderRepository, Depends(get_repository)]) -> OrderService:
    return OrderService(repository)


SettingsDep = Annotated[Settings, Depends(get_settings)]
ServiceDep = Annotated[OrderService, Depends(get_service)]


@dataclass(frozen=True)
class Pagination:
    limit: int
    offset: int


def pagination_params(
    settings: SettingsDep,
    limit: Annotated[int | None, Query(ge=1, le=100)] = None,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Pagination:
    effective_limit = settings.default_page_size if limit is None else limit
    if effective_limit > settings.max_page_size:
        raise HTTPException(status_code=422, detail=f"limit должен быть не больше {settings.max_page_size}")
    return Pagination(limit=effective_limit, offset=offset)


PaginationDep = Annotated[Pagination, Depends(pagination_params)]
