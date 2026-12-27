from typing import Any

from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.requests import Request
from starlette.responses import JSONResponse


class ErrorResponse(BaseModel):
    """JSON envelope returned by HTTPException handlers."""

    errors: list[Any]


def http_error_payload(detail: Any) -> dict[str, list[Any]]:
    if isinstance(detail, list):
        return {"errors": detail}
    return {"errors": [detail]}


async def http_exception_handler(_: Request, exc: StarletteHTTPException) -> JSONResponse:
    """Return HTTP errors as a consistent JSON errors list, preserving auth headers."""
    headers = getattr(exc, "headers", None)
    return JSONResponse(
        http_error_payload(exc.detail),
        status_code=exc.status_code,
        headers=dict(headers) if headers else None,
    )
