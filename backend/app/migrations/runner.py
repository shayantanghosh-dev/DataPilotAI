"""Apply reviewed, forward-only SQL snapshots under a database-scoped lock."""
from hashlib import sha256
from pathlib import Path

from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine


def migrate(engine: Engine) -> None:
    dialect = engine.dialect.name
    if dialect not in {"sqlite", "postgresql"}:
        raise ValueError("Unsupported metadata database")
    files = sorted(Path(__file__).parent.glob(f"*_{dialect}.sql"))
    with engine.connect() as connection:
        if dialect == "sqlite":
            connection.exec_driver_sql("BEGIN IMMEDIATE")
        else:
            connection.execute(text("SELECT pg_advisory_xact_lock(729912601)"))
        try:
            connection.execute(text(
                "CREATE TABLE IF NOT EXISTS schema_migrations "
                "(version VARCHAR(4) PRIMARY KEY, checksum VARCHAR(64) NOT NULL)"
            ))
            applied = dict(connection.execute(text(
                "SELECT version, checksum FROM schema_migrations"
            )).tuples())
            known = {p.name.split("_")[0] for p in files}
            if set(applied) - known:
                raise RuntimeError("Database schema is newer than this application")
            for path in files:
                version = path.name.split("_")[0]
                script = path.read_text(encoding="utf-8")
                checksum = sha256(script.encode()).hexdigest()
                if version in applied:
                    if applied[version] != checksum:
                        raise RuntimeError(f"Migration {version} checksum mismatch")
                    continue
                for statement in script.split(";"):
                    if statement.strip():
                        connection.exec_driver_sql(statement.strip())
                # Validate the legacy baseline before recording it; never rewrite data.
                if version == "0001":
                    expected = {
                        "datasets": "id name original_filename storage_path file_type file_size row_count column_count schema_info status created_at",
                        "workspace_accounts": "username password_hash",
                        "workspace_sessions": "token_hash username expires_at",
                        "dataset_ownership": "dataset_id username",
                        "conversations": "id dataset_id title created_at updated_at",
                        "reports": "id dataset_id title report_type summary file_path status created_at",
                        "messages": "id conversation_id role content extra_data created_at",
                        "query_history": "id dataset_id conversation_id user_question generated_sql status execution_ms result_row_count error_message created_at",
                    }
                    inspector = inspect(connection)
                    for table, columns in expected.items():
                        if set(columns.split()) != {c["name"] for c in inspector.get_columns(table)}:
                            raise RuntimeError(f"Legacy schema mismatch: {table}; restore or reconcile before upgrade")
                connection.execute(text(
                    "INSERT INTO schema_migrations(version, checksum) VALUES (:version, :checksum)"
                ), {"version": version, "checksum": checksum})
            connection.commit()
        except Exception:
            connection.rollback()
            raise
