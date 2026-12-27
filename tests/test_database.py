from types import SimpleNamespace

import pytest
from sqlalchemy.exc import IntegrityError

from database import (
    create_all_tables,
    enable_sqlite_foreign_keys,
    engine,
    engine_connect_args,
    get_db,
)
from domain.address import repository as address_repository
from domain.address.schemas import AddressCreateSchema


def test_engine_connect_args():
    assert engine_connect_args("sqlite:///./Maplux.sqlite") == {"check_same_thread": False}
    assert engine_connect_args("postgresql://localhost/maplux") == {}


def test_engine_pool_pre_ping():
    assert engine.pool._pre_ping is True


def test_create_all_tables(monkeypatch):
    called = []
    monkeypatch.setattr("database.Base.metadata.create_all", lambda bind: called.append(bind))
    create_all_tables()
    assert called


def test_get_db_closes_and_rollbacks(monkeypatch):
    events: list[str] = []

    class DummySession:
        def rollback(self) -> None:
            events.append("rollback")

        def close(self) -> None:
            events.append("close")

    monkeypatch.setattr("database.SessionLocal", DummySession)
    gen = get_db()
    session = next(gen)
    assert isinstance(session, DummySession)
    gen.close()
    assert events == ["close"]

    gen = get_db()
    next(gen)
    with pytest.raises(RuntimeError):
        gen.throw(RuntimeError("boom"))
    assert "rollback" in events
    assert events[-1] == "close"


def test_enable_sqlite_foreign_keys_skips_non_sqlite():
    enable_sqlite_foreign_keys(SimpleNamespace(), None)


def test_sqlite_foreign_keys_reject_orphan_address(db):
    payload = AddressCreateSchema(
        street_address="1 Road",
        city="Austin",
        state_province="TX",
        postal_zip="78701",
        country="US",
    )
    with pytest.raises(IntegrityError):
        address_repository.create_address(db, 999999999, payload)
