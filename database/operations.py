import json
from contextlib import closing

from database.connection import get_connection
from database.schema import initialize_database


_UNSET = object()


def normalize_json_content(content):
    if isinstance(content, (dict, list)):
        return json.dumps(content, ensure_ascii=False)

    if isinstance(content, str):
        content = content.strip()
        if not content:
            raise ValueError("Document content cannot be empty.")

        try:
            parsed_content = json.loads(content)
        except json.JSONDecodeError as error:
            raise ValueError(
                "Document content must be valid JSON object or array text."
            ) from error

        if not isinstance(parsed_content, (dict, list)):
            raise ValueError(
                "Document content must be a JSON object or JSON array."
            )

        return json.dumps(parsed_content, ensure_ascii=False)

    raise ValueError(
        "Document content must be a dictionary, list, "
        "or JSON object/array string."
    )


def validate_title(title):
    if not isinstance(title, str) or not title.strip():
        raise ValueError("Document title cannot be empty.")
    return title.strip()


def create_user(full_name, email, password_hash, db_path=None):
    initialize_database(db_path)
    with closing(get_connection(db_path)) as connection:
        with connection:
            cursor = connection.execute(
                """
                INSERT INTO users (full_name, email, password_hash)
                VALUES (?, ?, ?)
                """,
                (full_name, email, password_hash),
            )
            user_id = cursor.lastrowid

            connection.execute(
                "INSERT INTO user_profiles (user_id) VALUES (?)",
                (user_id,),
            )

    return get_user_by_id(user_id, db_path)


def get_user_by_email(email, db_path=None):
    initialize_database(db_path)
    with closing(get_connection(db_path)) as connection:
        return connection.execute(
            "SELECT id, full_name, email, password_hash FROM users WHERE email = ?",
            (email,),
        ).fetchone()


def get_user_by_id(user_id, db_path=None):
    initialize_database(db_path)
    with closing(get_connection(db_path)) as connection:
        return connection.execute(
            "SELECT id, full_name, email FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()


def email_exists(email, db_path=None):
    return get_user_by_email(email, db_path) is not None


def get_profile(user_id, db_path=None):
    initialize_database(db_path)
    with closing(get_connection(db_path)) as connection:
        return connection.execute(
            """
            SELECT id, user_id, phone, location, linkedin_url,
                   portfolio_url, updated_at
            FROM user_profiles
            WHERE user_id = ?
            """,
            (user_id,),
        ).fetchone()


def update_profile(
    user_id,
    phone=_UNSET,
    location=_UNSET,
    linkedin_url=_UNSET,
    portfolio_url=_UNSET,
    db_path=None,
):
    initialize_database(db_path)

    fields = {
        "phone": phone,
        "location": location,
        "linkedin_url": linkedin_url,
        "portfolio_url": portfolio_url,
    }
    supplied_fields = {
        name: value
        for name, value in fields.items()
        if value is not _UNSET
    }

    if not supplied_fields:
        return get_profile(user_id, db_path)

    set_clauses = [f"{name} = ?" for name in supplied_fields]
    set_clauses.append("updated_at = CURRENT_TIMESTAMP")
    values = list(supplied_fields.values())
    values.append(user_id)

    with closing(get_connection(db_path)) as connection:
        with connection:
            cursor = connection.execute(
                f"""
                UPDATE user_profiles
                SET {", ".join(set_clauses)}
                WHERE user_id = ?
                """,
                tuple(values),
            )
            if cursor.rowcount != 1:
                return None

    return get_profile(user_id, db_path)


def create_resume(user_id, title, template_name, content, db_path=None):
    title = validate_title(title)
    if not isinstance(template_name, str) or not template_name.strip():
        raise ValueError("Resume template name cannot be empty.")

    content_json = normalize_json_content(content)
    initialize_database(db_path)

    with closing(get_connection(db_path)) as connection:
        with connection:
            cursor = connection.execute(
                """
                INSERT INTO resumes (
                    user_id,
                    title,
                    template_name,
                    content_json
                )
                VALUES (?, ?, ?, ?)
                """,
                (user_id, title, template_name.strip(), content_json),
            )
            resume_id = cursor.lastrowid

    return get_resume(resume_id, user_id, db_path)


def get_resume(resume_id, user_id, db_path=None):
    initialize_database(db_path)
    with closing(get_connection(db_path)) as connection:
        return connection.execute(
            """
            SELECT id, user_id, title, template_name, content_json,
                   created_at, updated_at
            FROM resumes
            WHERE id = ? AND user_id = ?
            """,
            (resume_id, user_id),
        ).fetchone()


def list_resumes(user_id, db_path=None):
    initialize_database(db_path)
    with closing(get_connection(db_path)) as connection:
        return connection.execute(
            """
            SELECT id, user_id, title, template_name, content_json,
                   created_at, updated_at
            FROM resumes
            WHERE user_id = ?
            ORDER BY updated_at DESC, id DESC
            """,
            (user_id,),
        ).fetchall()


def update_resume(
    resume_id,
    user_id,
    title,
    template_name,
    content,
    db_path=None,
):
    title = validate_title(title)
    if not isinstance(template_name, str) or not template_name.strip():
        raise ValueError("Resume template name cannot be empty.")

    content_json = normalize_json_content(content)
    initialize_database(db_path)

    with closing(get_connection(db_path)) as connection:
        with connection:
            cursor = connection.execute(
                """
                UPDATE resumes
                SET title = ?,
                    template_name = ?,
                    content_json = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ? AND user_id = ?
                """,
                (
                    title,
                    template_name.strip(),
                    content_json,
                    resume_id,
                    user_id,
                ),
            )
            if cursor.rowcount != 1:
                return None

    return get_resume(resume_id, user_id, db_path)


def delete_resume(resume_id, user_id, db_path=None):
    initialize_database(db_path)
    with closing(get_connection(db_path)) as connection:
        with connection:
            cursor = connection.execute(
                """
                DELETE FROM resumes
                WHERE id = ? AND user_id = ?
                """,
                (resume_id, user_id),
            )
            return cursor.rowcount == 1


def create_cover_letter(user_id, title, content, db_path=None):
    title = validate_title(title)
    content_json = normalize_json_content(content)
    initialize_database(db_path)

    with closing(get_connection(db_path)) as connection:
        with connection:
            cursor = connection.execute(
                """
                INSERT INTO cover_letters (
                    user_id,
                    title,
                    content_json
                )
                VALUES (?, ?, ?)
                """,
                (user_id, title, content_json),
            )
            cover_letter_id = cursor.lastrowid

    return get_cover_letter(cover_letter_id, user_id, db_path)


def get_cover_letter(cover_letter_id, user_id, db_path=None):
    initialize_database(db_path)
    with closing(get_connection(db_path)) as connection:
        return connection.execute(
            """
            SELECT id, user_id, title, content_json,
                   created_at, updated_at
            FROM cover_letters
            WHERE id = ? AND user_id = ?
            """,
            (cover_letter_id, user_id),
        ).fetchone()


def list_cover_letters(user_id, db_path=None):
    initialize_database(db_path)
    with closing(get_connection(db_path)) as connection:
        return connection.execute(
            """
            SELECT id, user_id, title, content_json,
                   created_at, updated_at
            FROM cover_letters
            WHERE user_id = ?
            ORDER BY updated_at DESC, id DESC
            """,
            (user_id,),
        ).fetchall()


def update_cover_letter(
    cover_letter_id,
    user_id,
    title,
    content,
    db_path=None,
):
    title = validate_title(title)
    content_json = normalize_json_content(content)
    initialize_database(db_path)

    with closing(get_connection(db_path)) as connection:
        with connection:
            cursor = connection.execute(
                """
                UPDATE cover_letters
                SET title = ?,
                    content_json = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ? AND user_id = ?
                """,
                (title, content_json, cover_letter_id, user_id),
            )
            if cursor.rowcount != 1:
                return None

    return get_cover_letter(cover_letter_id, user_id, db_path)


def delete_cover_letter(cover_letter_id, user_id, db_path=None):
    initialize_database(db_path)
    with closing(get_connection(db_path)) as connection:
        with connection:
            cursor = connection.execute(
                """
                DELETE FROM cover_letters
                WHERE id = ? AND user_id = ?
                """,
                (cover_letter_id, user_id),
            )
            return cursor.rowcount == 1
