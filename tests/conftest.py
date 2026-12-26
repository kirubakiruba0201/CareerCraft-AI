from pathlib import Path

import pytest

from config import settings
import database.connection as connection_module
import database.operations as operations_module
import database.schema as schema_module


@pytest.fixture
def db_path(tmp_path):
    return tmp_path / "careercraft-test.db"


@pytest.fixture
def isolated_database(monkeypatch, tmp_path):
    database_path = tmp_path / "careercraft-app-test.db"
    original_get_connection = connection_module.get_connection
    opened_paths = []

    def recording_get_connection(db_path=None):
        effective_path = Path(db_path or settings.DATABASE_PATH).resolve()
        opened_paths.append(str(effective_path))
        return original_get_connection(db_path)

    monkeypatch.setattr(settings, "DATABASE_PATH", str(database_path))
    monkeypatch.setattr(
        connection_module,
        "get_connection",
        recording_get_connection,
    )
    monkeypatch.setattr(
        schema_module,
        "get_connection",
        recording_get_connection,
    )
    monkeypatch.setattr(
        operations_module,
        "get_connection",
        recording_get_connection,
    )

    yield {
        "path": database_path,
        "opened_paths": opened_paths,
    }
