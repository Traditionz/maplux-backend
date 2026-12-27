from datetime import date, timedelta

import pytest
from pydantic import ValidationError

from config import Settings
from domain.user.schemas import UserCreateSchema, UserUpdateSchema, _age_on, _validate_password
from enums.confirmation_token_type import ConfirmationTokenType


def _settings_kwargs(**overrides):
    data = {
        "app_name": "Maplux",
        "client_origin": "http://localhost:8000/",
        "database_url": "sqlite://",
        "activate_secret_key": "activate-secret-key-32-characters!",
        "jwt_secret_key": "jwt-secret-key-32-characters-ok!!!",
        "email_username": "user",
        "email_password": "pass",
        "email_from": "maplux@example.com",
    }
    data.update(overrides)
    return data


def test_settings_normalizes_cookie_samesite():
    settings = Settings(**_settings_kwargs(cookie_samesite="STRICT"))
    assert settings.cookie_samesite == "strict"


def test_settings_normalizes_api_prefix_and_origin():
    settings = Settings(
        **_settings_kwargs(api_prefix="auth/", client_origin="http://localhost:8000/")
    )
    assert settings.api_prefix == "/auth"
    assert settings.client_origin == "http://localhost:8000"


def test_settings_api_prefix_root():
    settings = Settings(**_settings_kwargs(api_prefix="  /  "))
    assert settings.api_prefix == "/"
    assert Settings(**_settings_kwargs(api_prefix="")).api_prefix == "/"


def test_settings_rejects_invalid_jwt_algorithm():
    with pytest.raises(ValidationError):
        Settings(**_settings_kwargs(jwt_algorithm="none"))


def test_settings_rejects_invalid_samesite():
    with pytest.raises(ValidationError):
        Settings(**_settings_kwargs(cookie_samesite="invalid"))


def test_settings_rejects_samesite_none_without_secure():
    with pytest.raises(ValidationError):
        Settings(**_settings_kwargs(cookie_samesite="none", cookie_secure=False))


def test_settings_allows_samesite_none_with_secure():
    settings = Settings(**_settings_kwargs(cookie_samesite="none", cookie_secure=True))
    assert settings.cookie_samesite == "none"
    assert settings.cookie_secure is True


def test_settings_rejects_short_secrets_when_not_testing():
    with pytest.raises(ValidationError):
        Settings(**_settings_kwargs(jwt_secret_key="too-short", testing=False))
    with pytest.raises(ValidationError):
        Settings(**_settings_kwargs(activate_secret_key="short", testing=False))


def test_settings_allows_short_secrets_when_testing():
    settings = Settings(**_settings_kwargs(jwt_secret_key="short", testing=True))
    assert settings.jwt_secret_key == "short"


def test_settings_accepts_long_secrets_when_not_testing():
    settings = Settings(**_settings_kwargs(testing=False))
    assert len(settings.jwt_secret_key) >= 32
    assert len(settings.activate_secret_key) >= 32


def test_settings_rejects_invalid_email_port():
    with pytest.raises(ValidationError):
        Settings(**_settings_kwargs(email_port=0))
    with pytest.raises(ValidationError):
        Settings(**_settings_kwargs(jwt_expire_minutes=0))


def test_settings_ignores_extra_fields():
    settings = Settings.model_validate({**_settings_kwargs(), "extra_field": "ignored"})
    assert settings.app_name == "Maplux"


def test_age_on_boundary():
    today = date(2026, 9, 7)
    assert _age_on(date(2008, 9, 7), today) == 18
    assert _age_on(date(2008, 9, 8), today) == 17


def test_user_create_schema_requires_adult():
    with pytest.raises(ValidationError):
        UserCreateSchema(
            email="kid@example.com",
            first_name="Kid",
            last_name="User",
            date_of_birth=date.today() - timedelta(days=365 * 10),
            phone_number="+1234567890",
            password="Password123",
        )


def test_user_create_normalizes_email_and_strips_names():
    created = UserCreateSchema(
        email="  John.Doe@Example.COM ",
        first_name="  John  ",
        last_name=" Doe ",
        date_of_birth=date(1990, 1, 1),
        phone_number=" +1234567890 ",
        password="Password123",
    )
    assert created.email == "john.doe@example.com"
    assert created.first_name == "John"
    assert created.last_name == "Doe"
    assert created.phone_number == "+1234567890"


def test_user_update_schema_omitted_date_of_birth():
    assert UserUpdateSchema().date_of_birth is None


def test_user_update_schema_rejects_null_fields():
    with pytest.raises(ValidationError):
        UserUpdateSchema(date_of_birth=None)
    with pytest.raises(ValidationError):
        UserUpdateSchema(first_name=None)


def test_normalize_email_passthrough_for_non_strings():
    from domain.user.schemas import _normalize_email

    assert _normalize_email(123) == 123


def test_user_create_rejects_non_string_name():
    with pytest.raises(ValidationError):
        UserCreateSchema(
            email="n@example.com",
            first_name=123,  # type: ignore[arg-type]
            last_name="User",
            date_of_birth=date(1990, 1, 1),
            phone_number="+1234567890",
            password="Password123",
        )


def test_password_rejects_overlong_utf8():
    with pytest.raises(ValidationError):
        UserCreateSchema(
            email="wide@example.com",
            first_name="Wide",
            last_name="User",
            date_of_birth=date(1990, 1, 1),
            phone_number="+1234567890",
            password="é" * 40,
        )
    with pytest.raises(ValueError):
        _validate_password("é" * 40)


def test_confirmation_token_enum():
    assert ConfirmationTokenType.ACCOUNT_ACTIVATION.value == "ACCOUNT_ACTIVATION"
    assert ConfirmationTokenType.PASSWORD_RESET.value == "PASSWORD_RESET"
