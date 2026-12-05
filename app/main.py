from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from .exceptions import InvalidStatusTransitionError, TicketNotFoundError
from .routers.tickets import router


app = FastAPI(title="HelpDesk Lite", description="Внутренний сервис учёта тикетов техподдержки.", version="1.0.0")
app.include_router(router)


@app.exception_handler(TicketNotFoundError)
def handle_not_found(request: Request, exc: TicketNotFoundError) -> JSONResponse:
    return JSONResponse(status_code=status.HTTP_404_NOT_FOUND, content={"detail": str(exc)})


@app.exception_handler(InvalidStatusTransitionError)
def handle_invalid_transition(request: Request, exc: InvalidStatusTransitionError) -> JSONResponse:
    return JSONResponse(status_code=status.HTTP_409_CONFLICT, content={"detail": str(exc)})
