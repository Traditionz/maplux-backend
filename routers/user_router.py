from fastapi import APIRouter, HTTPException, status

from domain import address, user, user_image, user_suspension
from domain.address.schemas import AddressBaseSchema, AddressCreateSchema
from domain.user.schemas import (
    StatusMessageSchema,
    SuspensionCreateSchema,
    UserBaseSchema,
    UserPublicSchema,
    UserUpdateSchema,
)
from domain.user_image.schemas import UserImageBaseSchema, UserImageCreateSchema
from routers.deps import AdminUser, CurrentUser, DbSession
from routers.handlers.http_error import ErrorResponse

router = APIRouter(prefix="/users", tags=["users"])

_NOT_FOUND = {404: {"model": ErrorResponse, "description": "Resource not found."}}
_AUTH_ERRORS = {
    401: {"model": ErrorResponse, "description": "Missing or invalid credentials."},
    403: {
        "model": ErrorResponse,
        "description": "Account is not activated, suspended, or lacks admin rights.",
    },
}


@router.get(
    "/me",
    response_model=UserBaseSchema,
    responses=_AUTH_ERRORS,
    summary="Current user",
)
async def read_current_user(current_user: CurrentUser):
    """Return the authenticated user's profile."""
    return current_user


@router.patch(
    "/me",
    response_model=UserBaseSchema,
    responses={**_AUTH_ERRORS, **_NOT_FOUND},
    summary="Update current user",
)
async def update_current_user(
    updates: UserUpdateSchema,
    current_user: CurrentUser,
    db: DbSession,
):
    """Update the authenticated user's profile. Omitted fields are left unchanged."""
    updated = user.repository.update_user_profile(db, current_user.user_id, updates)
    if updated is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    return updated


@router.get(
    "/me/address",
    response_model=AddressBaseSchema,
    responses={**_AUTH_ERRORS, **_NOT_FOUND},
    summary="Current user address",
)
async def read_current_user_address(current_user: CurrentUser, db: DbSession):
    """Return the authenticated user's address."""
    db_address = address.repository.get_address(db=db, user_id=current_user.user_id)
    if db_address is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Address not found.")
    return db_address


@router.put(
    "/me/address",
    response_model=AddressBaseSchema,
    responses=_AUTH_ERRORS,
    summary="Upsert current user address",
)
async def upsert_current_user_address(
    new_address: AddressCreateSchema,
    current_user: CurrentUser,
    db: DbSession,
):
    """Create or replace the authenticated user's address."""
    return address.repository.upsert_address(
        db=db, user_id=current_user.user_id, address=new_address
    )


@router.get(
    "/me/image",
    response_model=UserImageBaseSchema,
    responses={**_AUTH_ERRORS, **_NOT_FOUND},
    summary="Current user image",
)
async def read_current_user_image(current_user: CurrentUser, db: DbSession):
    """Return the authenticated user's profile image extension."""
    db_user_image = user_image.repository.get_user_image(db=db, user_id=current_user.user_id)
    if db_user_image is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User image not found.")
    return db_user_image


@router.put(
    "/me/image",
    response_model=UserImageBaseSchema,
    responses=_AUTH_ERRORS,
    summary="Upsert current user image",
)
async def upsert_current_user_image(
    user_image_update: UserImageCreateSchema,
    current_user: CurrentUser,
    db: DbSession,
):
    """Create or replace the authenticated user's profile image extension."""
    return user_image.repository.upsert_user_image(
        db=db,
        user_id=current_user.user_id,
        user_image=user_image_update,
    )


@router.get(
    "/{user_id}",
    response_model=UserPublicSchema,
    responses={**_AUTH_ERRORS, **_NOT_FOUND},
    summary="Public profile",
)
async def get_user(user_id: int, _: CurrentUser, db: DbSession):
    """Return a public profile (name only) for an authenticated viewer."""
    db_user = user.repository.get_user(db=db, user_id=user_id)
    if db_user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    return db_user


@router.post(
    "/{user_id}/suspensions",
    response_model=StatusMessageSchema,
    responses={**_AUTH_ERRORS, **_NOT_FOUND},
    summary="Suspend user",
)
async def suspend_user(
    user_id: int,
    payload: SuspensionCreateSchema,
    _: AdminUser,
    db: DbSession,
):
    """Admin-only: suspend a user for `durationDays` days, or indefinitely at 36525 days."""
    db_user = user.repository.get_user(db=db, user_id=user_id)
    if db_user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    if payload.duration_days >= 36525:
        user_suspension.repository.create_user_suspension_indefinite(db=db, user_id=user_id)
        message = "User has been suspended indefinitely."
    else:
        user_suspension.repository.create_user_suspension_short(
            db=db, user_id=user_id, days=payload.duration_days
        )
        message = f"User has been suspended for {payload.duration_days} days."
    return StatusMessageSchema(status="success", message=message)
