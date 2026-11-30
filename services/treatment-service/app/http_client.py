"""Синхронные REST-вызовы других микросервисов с переводом HTTP-ошибок в доменные."""
import logging

import httpx

from app.errors import (BusinessRuleError, ConflictError, ExternalServiceError,
                        ForbiddenError, NotFoundError)
from app.logging_config import request_id_var

log = logging.getLogger(__name__)

_ERRORS = {400: BusinessRuleError, 403: ForbiddenError, 404: NotFoundError,
           409: ConflictError, 422: BusinessRuleError}


def call(method: str, url: str, **kwargs) -> dict:
    headers = dict(kwargs.pop("headers", {}))
    # сквозной идентификатор запроса передаётся дальше по цепочке сервисов
    headers.setdefault("X-Request-ID", request_id_var.get())
    try:
        response = httpx.request(method, url, timeout=5.0, headers=headers, **kwargs)
    except httpx.HTTPError as exc:
        # недоступность соседнего сервиса фиксируется в логе уровнем ERROR
        log.error("Сервис %s недоступен: %s", url, exc)
        raise ExternalServiceError(f"Сервис {url} недоступен: {exc}") from exc
    if response.status_code >= 400:
        try:
            detail = response.json().get("detail", response.text)
        except ValueError:
            detail = response.text
        raise _ERRORS.get(response.status_code, ExternalServiceError)(detail)
    return response.json()
