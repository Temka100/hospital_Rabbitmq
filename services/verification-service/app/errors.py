from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse


class NotFoundError(Exception):
    """Объект не найден -> 404."""


class ConflictError(Exception):
    """Нарушено бизнес-правило состояния объекта -> 409."""


class ForbiddenError(Exception):
    """Нет доступа к операции -> 403."""


class BusinessRuleError(Exception):
    """Некорректные данные с точки зрения предметной области -> 400."""


class ExternalServiceError(Exception):
    """Другой сервис недоступен или ответил ошибкой -> 503."""


_STATUS = {
    NotFoundError: 404,
    ConflictError: 409,
    ForbiddenError: 403,
    BusinessRuleError: 400,
    ExternalServiceError: 503,
}


def register_error_handlers(app: FastAPI) -> None:
    for exc_type, status in _STATUS.items():
        def handler(request: Request, exc: Exception, status=status):
            return JSONResponse(status_code=status, content={"detail": str(exc)})
        app.add_exception_handler(exc_type, handler)
