import hashlib
import sqlite3
from pathlib import Path

from streamlit.testing.v1 import AppTest


def capture_file_state(path):
    if not path.exists():
        return None

    digest = hashlib.sha256()
    with path.open("rb") as database_file:
        for chunk in iter(lambda: database_file.read(1024 * 1024), b""):
            digest.update(chunk)

    stat = path.stat()
    return {
        "sha256": digest.hexdigest(),
        "size": stat.st_size,
        "mtime_ns": stat.st_mtime_ns,
    }


def capture_database_state(database_path):
    paths = [
        database_path,
        Path(str(database_path) + "-wal"),
        Path(str(database_path) + "-shm"),
        Path(str(database_path) + "-journal"),
    ]
    return {
        str(path): capture_file_state(path)
        for path in paths
    }


def test_landing_page_runs_without_exceptions(isolated_database):
    app_path = Path(__file__).resolve().parent.parent / "app.py"
    real_database_path = app_path.parent / "careercraft.db"
    real_database_before = capture_database_state(real_database_path)

    temporary_database = isolated_database["path"]
    opened_paths = isolated_database["opened_paths"]

    assert not temporary_database.exists()
    assert opened_paths == []

    app = AppTest.from_file(app_path, default_timeout=10)
    app.run()

    assert not app.exception
    assert any(
        "Sign in to your workspace"
        in item.value
        for item in app.markdown
    )

    assert temporary_database.exists()
    assert temporary_database.is_file()

    resolved_temporary_database = str(temporary_database.resolve())
    assert opened_paths
    assert set(opened_paths) == {resolved_temporary_database}

    real_database_after = capture_database_state(real_database_path)
    assert real_database_after == real_database_before

    connection = sqlite3.connect(
        f"file:{temporary_database.as_posix()}?mode=ro",
        uri=True,
    )
    try:
        table_names = {
            row[0]
            for row in connection.execute(
                """
                SELECT name
                FROM sqlite_master
                WHERE type = 'table'
                """
            )
        }
    finally:
        connection.close()

    assert "users" in table_names
    assert "user_profiles" in table_names
    assert "resumes" in table_names
    assert "cover_letters" in table_names


def set_authenticated_state(app):
    app.session_state["authenticated"] = True
    app.session_state["user_id"] = 1
    app.session_state["user_name"] = "Test User"
    app.session_state["user_email"] = "test@example.com"


def test_authenticated_home_renders(isolated_database):
    app_path = Path(__file__).resolve().parent.parent / "app.py"
    app = AppTest.from_file(app_path, default_timeout=10)
    app.run()

    set_authenticated_state(app)
    app.session_state["page"] = "home"
    app.run()

    assert not app.exception
    assert any(
        "Welcome, Test User" in item.value
        for item in app.markdown
    )
    assert any(
        button.label == "Open Resume Builder"
        for button in app.button
    )
    assert any(
        button.label == "Open Cover Letter Builder"
        for button in app.button
    )


def test_authenticated_document_routes_render(isolated_database):
    app_path = Path(__file__).resolve().parent.parent / "app.py"

    for page_name, heading in (
        ("resume_builder", "Resume Builder"),
        ("cover_letter_builder", "Cover Letter Builder"),
        ("profile", "My Profile"),
        ("settings", "Settings"),
    ):
        app = AppTest.from_file(app_path, default_timeout=10)
        app.run()
        set_authenticated_state(app)
        app.session_state["page"] = page_name
        app.run()

        assert not app.exception
        assert any(
            heading in item.value
            for item in app.markdown
        )
        if page_name == "resume_builder":
            assert len(app.data_editor) == 3
            assert all(
                editor.editing_mode == "dynamic"
                for editor in app.data_editor
            )


def test_resume_ai_review_ui_accepts_suggestion_without_overwriting_silently(
    isolated_database,
):
    app_path = Path(__file__).resolve().parent.parent / "app.py"
    app = AppTest.from_file(app_path, default_timeout=10)
    app.run()
    set_authenticated_state(app)
    app.session_state["page"] = "resume_builder"
    app.run()

    app.session_state["resume_summary"] = "Original summary"
    app.session_state["resume_ai_review"] = {
        "summary": {
            "original": "Original summary",
            "suggested": "Suggested summary",
            "status": "pending",
        },
        "experience": [],
        "projects": [],
    }
    app.session_state["resume_ai_suggestion_summary_0"] = "Edited suggestion"
    app.run()

    assert not app.exception
    assert any(
        item.label == "Original professional summary"
        and item.value == "Original summary"
        for item in app.text_area
    )
    assert any(
        item.label == "Suggested professional summary (editable)"
        and item.value == "Edited suggestion"
        for item in app.text_area
    )

    button = next(
        item
        for item in app.button
        if item.label == "Accept professional summary"
    )
    button.click().run()

    assert not app.exception
    assert app.session_state["resume_summary"] == "Edited suggestion"


def test_builders_prefill_user_profile_and_home_shows_metrics(isolated_database):
    from database.operations import create_user, update_profile

    user = create_user("Maya Kumar", "maya@example.com", "hashed_pw")
    update_profile(
        user["id"],
        phone="+91 9876543210",
        location="Bengaluru",
        linkedin_url="https://linkedin.com/in/maya",
        portfolio_url="https://maya.dev",
    )

    app_path = Path(__file__).resolve().parent.parent / "app.py"
    app = AppTest.from_file(app_path, default_timeout=10)
    app.run()

    app.session_state["authenticated"] = True
    app.session_state["user_id"] = user["id"]
    app.session_state["user_name"] = user["full_name"]
    app.session_state["user_email"] = user["email"]
    app.session_state["page"] = "home"
    app.run()

    assert not app.exception
    assert any(metric.label == "Saved resumes" and metric.value == "0" for metric in app.metric)
    assert any(metric.label == "Profile details" and metric.value == "4/4" for metric in app.metric)

    app.session_state["page"] = "resume_builder"
    app.run()
    assert not app.exception
    assert app.session_state["resume_full_name"] == "Maya Kumar"
    assert app.session_state["resume_email"] == "maya@example.com"
    assert app.session_state["resume_phone"] == "+91 9876543210"
    assert app.session_state["resume_location"] == "Bengaluru"

    app.session_state["page"] = "cover_letter_builder"
    app.run()
    assert not app.exception
    assert app.session_state["cover_applicant_name"] == "Maya Kumar"
    assert app.session_state["cover_applicant_email"] == "maya@example.com"
    assert app.session_state["cover_applicant_phone"] == "+91 9876543210"
    assert app.session_state["cover_applicant_location"] == "Bengaluru"
