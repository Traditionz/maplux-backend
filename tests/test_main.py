from fastapi.testclient import TestClient

from config import settings
from main import app
from routers.api import router
from utils.ids import generate_id
from utils.urls import build_api_url, build_client_url


def test_lifespan_creates_tables_when_not_testing(monkeypatch):
    called = []
    monkeypatch.setattr("main.create_all_tables", lambda: called.append(True))
    monkeypatch.setattr(settings, "testing", False)
    with TestClient(app):
        pass
    assert called
    monkeypatch.setattr(settings, "testing", True)


def test_api_router_includes_user_routes():
    assert router.routes


def test_build_urls():
    assert build_client_url("/password/reset/abc") == (
        f"{settings.client_origin.rstrip('/')}/password/reset/abc"
    )
    assert build_client_url("relative") == f"{settings.client_origin.rstrip('/')}/relative"
    api_url = build_api_url("/verify-email/token")
    assert settings.api_prefix.rstrip("/") in api_url
    assert api_url.endswith("/verify-email/token")
    assert build_api_url("users/")[-6:] == "users/"


def test_generate_id_is_unique():
    first = generate_id()
    second = generate_id()
    assert isinstance(first, int)
    assert first != second


def test_unknown_route_uses_errors_envelope(client):
    response = client.get("/auth/does-not-exist")
    assert response.status_code == 404
    body = response.json()
    assert "errors" in body
    assert body["errors"]


def test_openapi_documents_error_shape_and_tags():
    schema = app.openapi()
    assert schema["info"]["title"]
    tag_names = {tag["name"] for tag in schema["tags"]}
    assert {"health", "auth", "users"} <= tag_names
    assert "errors" in schema["info"]["description"]
