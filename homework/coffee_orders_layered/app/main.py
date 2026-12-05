from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from .config import get_settings
from .dependencies import ServiceDep, SettingsDep
from .exceptions import OrderAlreadyCompletedError, OrderNotFoundError
from .routers import orders


app = FastAPI(
    title=get_settings().app_name,
    description="Создание и учёт заказов для одной кофейни.",
    version="1.0.0",
)
app.include_router(orders.router)


@app.get("/", tags=["Сервис"], summary="Приветствие сервиса")
def root(settings: SettingsDep) -> dict[str, str]:
    return {"message": f"Добро пожаловать в сервис «{settings.app_name}»"}


@app.get("/info", tags=["Сервис"], summary="Сведения о сервисе")
def info(settings: SettingsDep, service: ServiceDep) -> dict[str, str | int]:
    return {"app_name": settings.app_name, "orders_count": service.count_orders()}


@app.exception_handler(OrderNotFoundError)
def handle_not_found(request: Request, error: OrderNotFoundError) -> JSONResponse:
    return JSONResponse(status_code=status.HTTP_404_NOT_FOUND, content={"detail": str(error)})


@app.exception_handler(OrderAlreadyCompletedError)
def handle_completed(request: Request, error: OrderAlreadyCompletedError) -> JSONResponse:
    return JSONResponse(status_code=status.HTTP_409_CONFLICT, content={"detail": str(error)})
