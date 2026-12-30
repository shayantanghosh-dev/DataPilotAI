from sqlalchemy import create_engine, inspect, text
import pytest

from backend.app.migrations.runner import migrate
from backend.app.core.database import Base
import backend.app.models  # noqa: F401


def test_fresh_migration_and_replay(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'fresh.db'}")
    migrate(engine)
    migrate(engine)
    assert "schema_migrations" in inspect(engine).get_table_names()
    with engine.connect() as c:
        assert c.execute(text("select count(*) from schema_migrations")).scalar_one() == 1


def test_legacy_baseline_preserves_existing_data(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'legacy.db'}")
    Base.metadata.create_all(engine)
    with engine.begin() as c:
        c.execute(text("insert into workspace_accounts values ('fixture', 'hash-fixture')"))
    migrate(engine)
    migrate(engine)
    with engine.connect() as c:
        assert c.execute(text("select username from workspace_accounts")).scalar_one() == "fixture"


def test_changed_checksum_fails_closed(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'tamper.db'}")
    migrate(engine)
    with engine.begin() as c:
        c.execute(text("update schema_migrations set checksum='changed'"))
    with pytest.raises(RuntimeError, match="checksum mismatch"):
        migrate(engine)


def test_sqlite_backup_restore(tmp_path):
    import sqlite3

    source = tmp_path / "source.db"
    restored = tmp_path / "restored.db"
    engine = create_engine(f"sqlite:///{source}")
    migrate(engine)
    with engine.begin() as c:
        c.execute(text("insert into workspace_accounts values ('recovery-fixture', 'hash-fixture')"))
    engine.dispose()
    with sqlite3.connect(source) as origin, sqlite3.connect(restored) as destination:
        origin.backup(destination)
    restored_engine = create_engine(f"sqlite:///{restored}")
    migrate(restored_engine)
    with restored_engine.connect() as c:
        assert c.execute(text("select username from workspace_accounts")).scalar_one() == "recovery-fixture"
        assert c.execute(text("select count(*) from schema_migrations")).scalar_one() == 1
