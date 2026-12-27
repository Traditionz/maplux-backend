from datetime import date

from pydantic import EmailStr, Field, field_validator

from domain.camel_model import CamelModel

_BCRYPT_MAX_BYTES = 72


def _age_on(birth: date, today: date) -> int:
    return today.year - birth.year - ((today.month, today.day) < (birth.month, birth.day))


def _normalize_email(value: object) -> object:
    if isinstance(value, str):
        return value.strip().lower()
    return value


def _validate_password(value: str) -> str:
    if len(value.encode("utf-8")) > _BCRYPT_MAX_BYTES:
        raise ValueError(f"Password cannot exceed {_BCRYPT_MAX_BYTES} bytes.")
    return value


class StatusMessageSchema(CamelModel):
    status: str
    message: str


class UserPublicSchema(CamelModel):
    user_id: int
    first_name: str
    last_name: str


class UserBaseSchema(CamelModel):
    user_id: int
    email: EmailStr
    activated: bool
    first_name: str
    last_name: str
    date_of_birth: date
    phone_number: str
    is_admin: bool = False


class UserCreateSchema(CamelModel):
    email: EmailStr
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    date_of_birth: date
    phone_number: str = Field(min_length=7, max_length=32)
    password: str = Field(min_length=8, max_length=72)

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value: object) -> object:
        return _normalize_email(value)

    @field_validator("first_name", "last_name", "phone_number", mode="before")
    @classmethod
    def strip_text(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip()
        return value

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        return _validate_password(value)

    @field_validator("date_of_birth")
    @classmethod
    def validate_date_of_birth(cls, value: date) -> date:
        today = date.today()
        if value > today:
            raise ValueError("Date of birth cannot be in the future.")
        if _age_on(value, today) < 18:
            raise ValueError("User must be at least 18 years old.")
        return value


class UserUpdateSchema(CamelModel):
    first_name: str | None = Field(default=None, min_length=1, max_length=100)
    last_name: str | None = Field(default=None, min_length=1, max_length=100)
    date_of_birth: date | None = None
    phone_number: str | None = Field(default=None, min_length=7, max_length=32)

    @field_validator("first_name", "last_name", "phone_number")
    @classmethod
    def reject_null_and_strip(cls, value: str | None) -> str:
        if value is None:
            raise ValueError("This field cannot be null.")
        return value.strip()

    @field_validator("date_of_birth")
    @classmethod
    def validate_date_of_birth(cls, value: date | None) -> date:
        if value is None:
            raise ValueError("Date of birth cannot be null.")
        return UserCreateSchema.validate_date_of_birth(value)


class UserCreateInternalSchema(CamelModel):
    user_id: int
    email: EmailStr
    activated: bool = False
    first_name: str
    last_name: str
    date_of_birth: date
    phone_number: str
    password_hash: str
    is_admin: bool = False

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value: object) -> object:
        return _normalize_email(value)


class LoginSchema(CamelModel):
    email: EmailStr
    password: str

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value: object) -> object:
        return _normalize_email(value)


class RefreshSchema(CamelModel):
    refresh_token: str | None = None


class PasswordResetSchema(CamelModel):
    token: str
    password: str = Field(min_length=8, max_length=72)

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        return _validate_password(value)


class ForgotPasswordSchema(CamelModel):
    email: EmailStr

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value: object) -> object:
        return _normalize_email(value)


class SuspensionCreateSchema(CamelModel):
    duration_days: int = Field(default=5, ge=1, le=36525)
