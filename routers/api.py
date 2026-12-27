from fastapi import APIRouter
from pydantic import BaseModel, Field

from routers import auth_router, user_router

router = APIRouter()


class HealthResponse(BaseModel):
    status: str = Field(examples=["ok"])


@router.get(
    "/health",
    tags=["health"],
    response_model=HealthResponse,
    summary="Liveness",
)
async def health() -> HealthResponse:
    """Return a liveness signal. This does not check the database."""
    return HealthResponse(status="ok")


def include_api_routes() -> None:
    """Include all REST routes on the top-level API router."""
    router.include_router(auth_router.router)
    router.include_router(user_router.router)


include_api_routes()
