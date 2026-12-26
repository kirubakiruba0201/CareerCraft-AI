from database.operations import (
    create_user,
    email_exists,
    get_user_by_id,
)
from database.schema import initialize_database


def test_database_initializes_and_persists_user(tmp_path):
    db_path = tmp_path / "careercraft-test.db"
    initialize_database(db_path)

    user = create_user(
        "Test User",
        "test@example.com",
        "$2b$12$test-password-hash",
        db_path,
    )

    found = get_user_by_id(user["id"], db_path)
    assert found["full_name"] == "Test User"
    assert found["email"] == "test@example.com"
    assert email_exists("test@example.com", db_path)


def test_duplicate_email_is_prevented(tmp_path):
    db_path = tmp_path / "duplicate-test.db"
    initialize_database(db_path)
    create_user("First User", "same@example.com", "hash-one", db_path)

    duplicate = False
    try:
        create_user("Second User", "same@example.com", "hash-two", db_path)
    except Exception:
        duplicate = True

    assert duplicate
