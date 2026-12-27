from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.cors import CORSMiddleware

from config import settings
from database import create_all_tables
from routers.api import router
from routers.handlers.http_error import http_exception_handler

load_dotenv()

OPENAPI_TAGS = [
    {"name": "health", "description": "Process liveness checks."},
    {
        "name": "auth",
        "description": "Registration, session tokens, email verification, and password reset.",
    },
    {
        "name": "users",
        "description": "Profile, address, image, public profiles, and admin suspensions.",
    },
]


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    if not settings.testing:
        create_all_tables()
    yield


app = FastAPI(
    title=settings.app_name,
    summary="Authentication and user profile API.",
    description=(
        "JSON field names use camelCase. "
        "Send `Authorization: Bearer <accessToken>` or rely on the HttpOnly "
        "`access_token` cookie. Refresh tokens are accepted in the JSON body "
        'or the `refresh_token` cookie. HTTP errors use `{"errors": [...]}`; '
        'validation errors keep FastAPI\'s `{"detail": [...]}` envelope.'
    ),
    version="1.0.0",
    lifespan=lifespan,
    openapi_tags=OPENAPI_TAGS,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.client_origin],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept"],
    max_age=600,
)

app.include_router(router, prefix=settings.api_prefix)
app.add_exception_handler(StarletteHTTPException, http_exception_handler)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)
