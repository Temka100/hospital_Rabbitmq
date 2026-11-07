"""Синхронные REST-вызовы других микросервисов с переводом HTTP-ошибок в доменные."""
import httpx

from app.errors import (BusinessRuleError, ConflictError, ExternalServiceError,
                        ForbiddenError, NotFoundError)

_ERRORS = {400: BusinessRuleError, 403: ForbiddenError, 404: NotFoundError,
           409: ConflictError, 422: BusinessRuleError}


def call(method: str, url: str, **kwargs) -> dict:
    try:
        response = httpx.request(method, url, timeout=5.0, **kwargs)
    except httpx.HTTPError as exc:
        raise ExternalServiceError(f"Сервис {url} недоступен: {exc}") from exc
    if response.status_code >= 400:
        try:
            detail = response.json().get("detail", response.text)
        except ValueError:
            detail = response.text
        raise _ERRORS.get(response.status_code, ExternalServiceError)(detail)
    return response.json()
