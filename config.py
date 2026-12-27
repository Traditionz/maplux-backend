from typing import Self

from pydantic import EmailStr, Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # ── Core app settings ───────────────────────────────────────
    app_name: str
    client_origin: str
    api_prefix: str = "/api"
    testing: bool = False

    # ── Database ────────────────────────────────────────────────
    database_url: str

    # ── Security ────────────────────────────────────────────────
    activate_secret_key: str
    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = Field(default=15, ge=1)
    jwt_refresh_expire_days: int = Field(default=14, ge=1)
    cookie_secure: bool = False
    cookie_samesite: str = "lax"

    # ── Email ───────────────────────────────────────────────────
    email_username: str
    email_password: str
    email_from: EmailStr
    email_port: int = Field(default=587, ge=1, le=65535)
    email_server: str = "smtp.gmail.com"
    email_starttls: bool = True
    email_ssl_tls: bool = False

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @field_validator("jwt_algorithm")
    @classmethod
    def validate_jwt_algorithm(cls, value: str) -> str:
        allowed = {"HS256", "HS384", "HS512"}
        if value not in allowed:
            raise ValueError(f"jwt_algorithm must be one of {sorted(allowed)}.")
        return value

    @field_validator("cookie_samesite")
    @classmethod
    def validate_cookie_samesite(cls, value: str) -> str:
        normalized = value.lower()
        allowed = {"lax", "strict", "none"}
        if normalized not in allowed:
            raise ValueError(f"cookie_samesite must be one of {sorted(allowed)}.")
        return normalized

    @field_validator("api_prefix")
    @classmethod
    def normalize_api_prefix(cls, value: str) -> str:
        prefix = value.strip() or "/"
        if not prefix.startswith("/"):
            prefix = f"/{prefix}"
        if prefix != "/":
            prefix = prefix.rstrip("/")
        return prefix

    @field_validator("client_origin")
    @classmethod
    def normalize_client_origin(cls, value: str) -> str:
        return value.strip().rstrip("/")

    @model_validator(mode="after")
    def validate_cookie_secure_samesite(self) -> Self:
        if self.cookie_samesite == "none" and not self.cookie_secure:
            raise ValueError("cookie_samesite='none' requires cookie_secure=true.")
        return self

    @model_validator(mode="after")
    def validate_secret_strength(self) -> Self:
        if self.testing:
            return self
        for label, value in (
            ("ACTIVATE_SECRET_KEY", self.activate_secret_key),
            ("JWT_SECRET_KEY", self.jwt_secret_key),
        ):
            if len(value) < 32:
                raise ValueError(f"{label} must be at least 32 characters.")
        return self


settings = Settings()
