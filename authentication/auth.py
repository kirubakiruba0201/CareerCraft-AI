import sqlite3

import streamlit as st

from authentication.security import (
    hash_password,
    validate_email,
    validate_password,
    verify_password,
)
from database.operations import (
    create_user,
    email_exists,
    get_user_by_email,
)


def is_authenticated():
    user_id = st.session_state.get("user_id")
    return isinstance(user_id, int) and st.session_state.get("authenticated") is True


def register_user(full_name, email, password, confirm_password, db_path=None):
    name = full_name.strip()
    normalized_email = email.strip().lower()

    if not name:
        return False, "Please enter your full name."
    if len(name) < 2:
        return False, "Full name must contain at least 2 characters."
    if not validate_email(normalized_email):
        return False, "Please enter a valid email address."
    if not validate_password(password):
        return False, "Password must contain at least 8 characters."
    if password != confirm_password:
        return False, "Password and confirm password do not match."
    if email_exists(normalized_email, db_path):
        return False, "An account with this email already exists."

    try:
        create_user(name, normalized_email, hash_password(password), db_path)
        return True, "Registration successful. Please log in."
    except sqlite3.IntegrityError:
        return False, "An account with this email already exists."
    except sqlite3.Error:
        return False, "We could not create the account. Please try again."


def login_user(email, password, db_path=None):
    normalized_email = email.strip().lower()

    if not validate_email(normalized_email):
        return False, "Please enter a valid email address."
    if not password:
        return False, "Please enter your password."

    user = get_user_by_email(normalized_email, db_path)
    if user is None or not verify_password(password, user["password_hash"]):
        return False, "Email or password is incorrect."

    st.session_state["authenticated"] = True
    st.session_state["user_id"] = int(user["id"])
    st.session_state["user_name"] = user["full_name"]
    st.session_state["user_email"] = user["email"]
    st.session_state["page"] = "account"
    return True, f"Welcome, {user['full_name']}!"


def logout_user():
    document_keys = (
        "resume_title",
        "resume_template",
        "resume_edit_id",
        "resume_target_role",
        "resume_full_name",
        "resume_job_title",
        "resume_email",
        "resume_phone",
        "resume_location",
        "resume_linkedin",
        "resume_portfolio",
        "resume_summary",
        "resume_education",
        "resume_education_rows",
        "resume_education_editor",
        "resume_experience",
        "resume_experience_rows",
        "resume_experience_editor",
        "resume_technical_skills",
        "resume_tools",
        "resume_soft_skills",
        "resume_projects",
        "resume_project_rows",
        "resume_project_editor",
        "resume_certifications",
        "resume_saved_selection",
        "resume_state_user_id",
        "resume_suggestions",
        "resume_ai_review",
        "cover_title",
        "cover_edit_id",
        "cover_saved_selection",
        "cover_state_user_id",
        "cover_applicant_name",
        "cover_applicant_email",
        "cover_applicant_phone",
        "cover_applicant_location",
        "cover_job_title",
        "cover_company",
        "cover_job_description",
        "cover_skills_experience",
        "cover_subject",
        "cover_body",
        "cover_closing",
        "cover_letter_suggestion",
        "cover_suggested_subject",
        "cover_suggested_body",
        "cover_suggested_closing",
        "document_status",
        "document_status_type",
    )
    for key in list(st.session_state.keys()):
        if key.startswith("resume_ai_suggestion_"):
            st.session_state.pop(key, None)
    for key in (
        "authenticated",
        "user_id",
        "user_name",
        "user_email",
        "page",
        *document_keys,
    ):
        st.session_state.pop(key, None)
