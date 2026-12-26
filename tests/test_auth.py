from types import SimpleNamespace

import authentication.auth as auth_module
from authentication.auth import login_user, logout_user, register_user
from authentication.security import hash_password, verify_password


def test_password_hash_is_secure_and_not_plaintext():
    password = "StrongPass123"
    password_hash = hash_password(password)

    assert password_hash != password
    assert verify_password(password, password_hash)
    assert not verify_password("WrongPassword", password_hash)


def test_registration_duplicate_login_and_logout(tmp_path, monkeypatch):
    db_path = tmp_path / "auth-test.db"
    fake_streamlit = SimpleNamespace(session_state={})
    monkeypatch.setattr(auth_module, "st", fake_streamlit)

    success, message = register_user(
        "Maya Kumar",
        "maya@example.com",
        "SecurePass123",
        "SecurePass123",
        db_path,
    )
    assert success
    assert "Registration successful" in message

    success, _ = register_user(
        "Another User",
        "maya@example.com",
        "AnotherPass123",
        "AnotherPass123",
        db_path,
    )
    assert not success

    success, _ = login_user("maya@example.com", "SecurePass123", db_path)
    assert success
    assert fake_streamlit.session_state["authenticated"] is True
    assert fake_streamlit.session_state["user_email"] == "maya@example.com"

    success, _ = login_user("maya@example.com", "IncorrectPass", db_path)
    assert not success

    logout_user()
    assert "authenticated" not in fake_streamlit.session_state
    assert "user_id" not in fake_streamlit.session_state
    assert "resume_edit_id" not in fake_streamlit.session_state
    assert "cover_edit_id" not in fake_streamlit.session_state
    assert "resume_state_user_id" not in fake_streamlit.session_state
    assert "cover_state_user_id" not in fake_streamlit.session_state
    assert "resume_suggestions" not in fake_streamlit.session_state


def test_registration_validates_bad_inputs(tmp_path):
    db_path = tmp_path / "validation-test.db"

    success, message = register_user(
        "",
        "not-an-email",
        "short",
        "different",
        db_path,
    )

    assert not success
    assert message
