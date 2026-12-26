import json

import streamlit as st

from database.operations import (
    create_resume,
    delete_resume,
    get_profile,
    get_resume,
    list_resumes,
    update_resume,
)
from exports.pdf_export import resume_to_pdf
from exports.word_export import resume_to_docx
from modules.document_ui import (
    render_resume_preview,
    section_heading,
    status_message,
)
from services.document_service import (
    categorize_skills,
    empty_resume,
    normalize_resume,
    validate_resume,
)
from services.resume_ai import generate_resume, suggest_skills
from templates.resume_templates import get_template_names


def split_lines(value):
    return [line.strip() for line in value.splitlines() if line.strip()]


def split_commas(value):
    return [item.strip() for item in value.split(",") if item.strip()]


def _editor_records(value, fields):
    if hasattr(value, "to_dict"):
        value = value.to_dict(orient="records")
    if not isinstance(value, list):
        return []

    records = []
    for item in value:
        if not isinstance(item, dict):
            continue
        record = {}
        for field in fields:
            cell = item.get(field, "")
            if cell is None:
                cell = ""
            elif not isinstance(cell, (str, list)) and str(cell) in (
                "nan",
                "<NA>",
            ):
                cell = ""
            record[field] = cell
        if any(str(value).strip() for value in record.values()):
            records.append(record)
    return records


def _legacy_rows(value, section):
    return normalize_resume({section: value})[section]


def _experience_details_text(item):
    details = item.get("details", [])
    if isinstance(details, str):
        details = [detail.strip() for detail in details.split(";;")]
    return "\n".join(str(detail).strip() for detail in details if str(detail).strip())


def build_resume_review_suggestions(original, generated):
    review = {"summary": None, "experience": [], "projects": []}
    original_summary = original["professional_summary"].strip()
    suggested_summary = str(generated.get("professional_summary", "")).strip()
    if (
        original_summary
        and suggested_summary
        and suggested_summary != original_summary
    ):
        review["summary"] = {
            "original": original_summary,
            "suggested": suggested_summary,
            "status": "pending",
        }

    for section in ("experience", "projects"):
        generated_items = generated.get(section, [])
        for index, item in enumerate(original.get(section, [])):
            if index >= len(generated_items):
                continue
            original_text = (
                _experience_details_text(item)
                if section == "experience"
                else str(item.get("description", "")).strip()
            )
            generated_item = generated_items[index]
            suggested_text = (
                _experience_details_text(generated_item)
                if section == "experience"
                else str(generated_item.get("description", "")).strip()
            )
            if original_text and suggested_text and suggested_text != original_text:
                review[section].append(
                    {
                        "index": index,
                        "original": original_text,
                        "suggested": suggested_text,
                        "status": "pending",
                    }
                )
    return review


def clear_resume_review():
    review = st.session_state.pop("resume_ai_review", {})
    if not isinstance(review, dict):
        return
    suggestions = []
    if review.get("summary"):
        suggestions.append(("summary", 0))
    for kind in ("experience", "projects"):
        suggestions.extend(
            (kind, item["index"]) for item in review.get(kind, [])
        )
    for kind, index in suggestions:
        st.session_state.pop(f"resume_ai_suggestion_{kind}_{index}", None)
        st.session_state.pop(f"resume_ai_original_{kind}_{index}", None)


def initialize_resume_state():
    current_user_id = st.session_state.get("user_id")
    state_user_id = st.session_state.get("resume_state_user_id")
    if state_user_id != current_user_id:
        for key in list(st.session_state.keys()):
            if key.startswith("resume_ai_suggestion_"):
                st.session_state.pop(key, None)
        resume_keys = (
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
            "resume_ai_review",
            "resume_ai_suggestion_summary",
        )
        for key in resume_keys:
            st.session_state.pop(key, None)
        st.session_state["resume_state_user_id"] = current_user_id

    st.session_state.setdefault("resume_title", "My Professional Resume")
    st.session_state.setdefault("resume_template", "Professional")
    st.session_state.setdefault("resume_edit_id", None)
    st.session_state.setdefault("resume_target_role", "")

    profile = (
        get_profile(current_user_id)
        if isinstance(current_user_id, int)
        else None
    )
    resume = empty_resume()
    keys = {
        "resume_full_name": (
            st.session_state.get("user_name")
            or resume["personal"]["full_name"]
        ),
        "resume_job_title": resume["personal"]["job_title"],
        "resume_email": (
            st.session_state.get("user_email")
            or resume["personal"]["email"]
        ),
        "resume_phone": (
            (profile["phone"] or "")
            if profile
            else resume["personal"]["phone"]
        ),
        "resume_location": (
            (profile["location"] or "")
            if profile
            else resume["personal"]["location"]
        ),
        "resume_linkedin": (
            (profile["linkedin_url"] or "")
            if profile
            else resume["personal"]["linkedin"]
        ),
        "resume_portfolio": (
            (profile["portfolio_url"] or "")
            if profile
            else resume["personal"]["portfolio"]
        ),
        "resume_summary": resume["professional_summary"],
        "resume_education": "",
        "resume_experience": "",
        "resume_technical_skills": "",
        "resume_tools": "",
        "resume_soft_skills": "",
        "resume_projects": "",
        "resume_certifications": "",
    }
    for key, value in keys.items():
        st.session_state.setdefault(key, value)

    st.session_state.setdefault(
        "resume_education_rows",
        _legacy_rows(st.session_state["resume_education"], "education"),
    )
    st.session_state.setdefault(
        "resume_experience_rows",
        _legacy_rows(st.session_state["resume_experience"], "experience"),
    )
    st.session_state.setdefault(
        "resume_project_rows",
        _legacy_rows(st.session_state["resume_projects"], "projects"),
    )


def build_resume_from_widgets():
    education = _editor_records(
        getattr(
            st.session_state,
            "resume_education_rows",
            _legacy_rows(st.session_state.resume_education, "education"),
        ),
        ("degree", "institution", "year", "gpa"),
    )
    experience = _editor_records(
        getattr(
            st.session_state,
            "resume_experience_rows",
            _legacy_rows(st.session_state.resume_experience, "experience"),
        ),
        ("role", "company", "dates", "details"),
    )
    for item in experience:
        details = item["details"]
        if isinstance(details, list):
            item["details"] = [
                str(detail).strip() for detail in details if str(detail).strip()
            ]
        else:
            item["details"] = [
                detail.strip()
                for detail in str(details).split(";;")
                if detail.strip()
            ]
    projects = _editor_records(
        getattr(
            st.session_state,
            "resume_project_rows",
            _legacy_rows(st.session_state.resume_projects, "projects"),
        ),
        ("name", "technologies", "description"),
    )

    return {
        "personal": {
            "full_name": st.session_state.resume_full_name.strip(),
            "job_title": st.session_state.resume_job_title.strip(),
            "email": st.session_state.resume_email.strip(),
            "phone": st.session_state.resume_phone.strip(),
            "location": st.session_state.resume_location.strip(),
            "linkedin": st.session_state.resume_linkedin.strip(),
            "portfolio": st.session_state.resume_portfolio.strip(),
        },
        "professional_summary": st.session_state.resume_summary.strip(),
        "education": education,
        "experience": experience,
        "skills": categorize_skills({
            "technical": split_commas(
                st.session_state.resume_technical_skills
            ),
            "tools": split_commas(st.session_state.resume_tools),
            "soft": split_commas(st.session_state.resume_soft_skills),
        }),
        "projects": projects,
        "certifications": split_lines(
            st.session_state.resume_certifications
        ),
    }


def apply_resume_to_state(resume):
    clear_resume_review()
    for editor_key in (
        "resume_education_editor",
        "resume_experience_editor",
        "resume_project_editor",
    ):
        st.session_state.pop(editor_key, None)

    personal = resume["personal"]
    st.session_state.resume_full_name = personal["full_name"]
    st.session_state.resume_job_title = personal["job_title"]
    st.session_state.resume_email = personal["email"]
    st.session_state.resume_phone = personal["phone"]
    st.session_state.resume_location = personal["location"]
    st.session_state.resume_linkedin = personal["linkedin"]
    st.session_state.resume_portfolio = personal["portfolio"]
    st.session_state.resume_summary = resume["professional_summary"]

    st.session_state.resume_education_rows = [
        {
            "degree": str(item.get("degree", "")).strip(),
            "institution": str(item.get("institution", "")).strip(),
            "year": str(item.get("year", "")).strip(),
            "gpa": str(item.get("gpa", "")).strip(),
        }
        for item in resume["education"]
    ]
    st.session_state.resume_education = "\n".join(
        " | ".join(
            str(item.get(key, "")).strip()
            for key in ("degree", "institution", "year", "gpa")
            if str(item.get(key, "")).strip()
        )
        for item in resume["education"]
    )

    st.session_state.resume_experience_rows = [
        {
            "role": str(item.get("role", "")).strip(),
            "company": str(item.get("company", "")).strip(),
            "dates": str(item.get("dates", "")).strip(),
            "details": ";; ".join(
                str(detail).strip()
                for detail in (
                    item.get("details", [])
                    if isinstance(item.get("details", []), list)
                    else [item.get("details", "")]
                )
                if str(detail).strip()
            ),
        }
        for item in resume["experience"]
    ]
    experience_lines = []
    for item in resume["experience"]:
        details = item.get("details", [])
        if isinstance(details, str):
            details = [details]
        line = " | ".join(
            [
                str(item.get("role", "")).strip(),
                str(item.get("company", "")).strip(),
                str(item.get("dates", "")).strip(),
                ";; ".join(str(detail).strip() for detail in details),
            ]
        )
        experience_lines.append(line)
    st.session_state.resume_experience = "\n".join(experience_lines)

    st.session_state.resume_technical_skills = ", ".join(
        resume["skills"]["technical"]
    )
    st.session_state.resume_tools = ", ".join(resume["skills"]["tools"])
    st.session_state.resume_soft_skills = ", ".join(
        resume["skills"]["soft"]
    )
    st.session_state.resume_project_rows = [
        {
            "name": str(item.get("name", "")).strip(),
            "technologies": str(item.get("technologies", "")).strip(),
            "description": str(item.get("description", "")).strip(),
        }
        for item in resume["projects"]
    ]
    st.session_state.resume_projects = "\n".join(
        " | ".join(
            [
                str(item.get("name", "")).strip(),
                str(item.get("technologies", "")).strip(),
                str(item.get("description", "")).strip(),
            ]
        )
        for item in resume["projects"]
    )
    st.session_state.resume_certifications = "\n".join(
        resume["certifications"]
    )


def generate_resume_callback():
    resume = build_resume_from_widgets()
    try:
        with st.spinner("Generating resume content..."):
            generated = generate_resume(resume)

        review = build_resume_review_suggestions(resume, generated)
        resume = merge_resume_ai_content(resume, generated)
        apply_resume_to_state(normalize_resume(resume))
        st.session_state.resume_ai_review = review
        if review["summary"]:
            st.session_state["resume_ai_suggestion_summary_0"] = (
                review["summary"]["suggested"]
            )
        for kind in ("experience", "projects"):
            for item in review[kind]:
                st.session_state[
                    f"resume_ai_suggestion_{kind}_{item['index']}"
                ] = item["suggested"]
        st.session_state.document_status = (
            "Generated content is ready. Review each suggestion before applying it."
        )
        st.session_state.document_status_type = "info"
    except Exception as error:
        st.session_state.document_status = str(error)
        st.session_state.document_status_type = "error"


def _review_item(kind, index):
    review = st.session_state.get("resume_ai_review", {})
    if kind == "summary":
        return review.get("summary")
    items = review.get(kind, [])
    return next((item for item in items if item["index"] == index), None)


def accept_resume_review(kind, index):
    item = _review_item(kind, index)
    if not item or item["status"] != "pending":
        return

    if kind == "summary":
        current_original = st.session_state.resume_summary.strip()
    elif kind == "experience":
        rows = _editor_records(
            st.session_state.resume_experience_rows,
            ("role", "company", "dates", "details"),
        )
        if index >= len(rows):
            current_original = None
        else:
            current_original = _experience_details_text(rows[index])
    else:
        rows = _editor_records(
            st.session_state.resume_project_rows,
            ("name", "technologies", "description"),
        )
        current_original = (
            rows[index]["description"].strip() if index < len(rows) else None
        )

    if current_original != item["original"]:
        item["status"] = "stale"
        st.session_state.document_status = (
            "The original content changed after generation. Generate a new suggestion."
        )
        st.session_state.document_status_type = "warning"
        return

    suggested = st.session_state.get(
        f"resume_ai_suggestion_{kind}_{index}", item["suggested"]
    ).strip()
    if kind == "summary":
        st.session_state.resume_summary = suggested
    elif kind == "experience":
        rows = _editor_records(
            st.session_state.resume_experience_rows,
            ("role", "company", "dates", "details"),
        )
        rows[index]["details"] = ";; ".join(split_lines(suggested))
        st.session_state.resume_experience_rows = rows
        st.session_state.resume_experience = "\n".join(
            " | ".join(
                (
                    row["role"],
                    row["company"],
                    row["dates"],
                    row["details"],
                )
            )
            for row in rows
        )
        st.session_state.pop("resume_experience_editor", None)
    else:
        rows = _editor_records(
            st.session_state.resume_project_rows,
            ("name", "technologies", "description"),
        )
        rows[index]["description"] = suggested
        st.session_state.resume_project_rows = rows
        st.session_state.resume_projects = "\n".join(
            " | ".join(
                (row["name"], row["technologies"], row["description"])
            )
            for row in rows
        )
        st.session_state.pop("resume_project_editor", None)
    item["status"] = "accepted"


def reject_resume_review(kind, index):
    item = _review_item(kind, index)
    if item and item["status"] == "pending":
        item["status"] = "rejected"


def render_resume_ai_review():
    review = st.session_state.get("resume_ai_review")
    if not isinstance(review, dict):
        return

    suggestions = []
    if review.get("summary"):
        suggestions.append(("summary", 0, review["summary"]))
    for kind in ("experience", "projects"):
        suggestions.extend(
            (kind, item["index"], item)
            for item in review.get(kind, [])
        )

    if not suggestions:
        return

    with st.expander("Review Gemini suggestions"):
        st.caption(
            "Edit a suggestion if needed, then accept or reject it independently. "
            "Original content is unchanged until accepted."
        )
        for kind, index, item in suggestions:
            if item["status"] != "pending":
                st.caption(f"{kind.title()} suggestion {index + 1}: {item['status']}.")
                continue

            label = (
                "Professional summary"
                if kind == "summary"
                else f"{kind.title()} description {index + 1}"
            )
            original_column, suggestion_column = st.columns(2)
            with original_column:
                st.text_area(
                    f"Original {label.lower()}",
                    value=item["original"],
                    disabled=True,
                )
            with suggestion_column:
                st.text_area(
                    f"Suggested {label.lower()} (editable)",
                    key=f"resume_ai_suggestion_{kind}_{index}",
                )
            accept_column, reject_column = st.columns(2)
            with accept_column:
                st.button(
                    f"Accept {label.lower()}",
                    key=f"resume_ai_accept_{kind}_{index}",
                    on_click=accept_resume_review,
                    args=(kind, index),
                )
            with reject_column:
                st.button(
                    f"Reject {label.lower()}",
                    key=f"resume_ai_reject_{kind}_{index}",
                    on_click=reject_resume_review,
                    args=(kind, index),
                )


def suggest_skills_callback():
    resume = build_resume_from_widgets()
    try:
        suggestions = suggest_skills(
            resume,
            st.session_state.resume_target_role,
        )
        st.session_state.resume_suggestions = suggestions
        st.session_state.document_status = (
            "Skill suggestions are ready for review."
        )
        st.session_state.document_status_type = "info"
    except Exception as error:
        st.session_state.document_status = str(error)
        st.session_state.document_status_type = "error"


def merge_unique_skills(existing_value, suggested_values):
    existing = [item.strip() for item in split_commas(existing_value) if item.strip()]
    merged = list(existing)
    known = {item.casefold() for item in merged}
    for item in suggested_values:
        normalized = str(item).strip()
        if normalized and normalized.casefold() not in known:
            merged.append(normalized)
            known.add(normalized.casefold())
    return merged


def merge_resume_ai_content(existing, generated):
    merged = json.loads(json.dumps(existing))

    if not merged["professional_summary"].strip() and generated.get("professional_summary", "").strip():
        merged["professional_summary"] = generated["professional_summary"].strip()

    if not merged["education"]:
        merged["education"] = generated.get("education", [])
    if not merged["experience"]:
        merged["experience"] = generated.get("experience", [])
    if not merged["projects"]:
        merged["projects"] = generated.get("projects", [])
    if not merged["certifications"]:
        merged["certifications"] = generated.get("certifications", [])

    for skill_key in ("technical", "tools", "soft"):
        merged["skills"][skill_key] = merge_unique_skills(
            ", ".join(merged["skills"][skill_key]),
            generated.get("skills", {}).get(skill_key, []),
        )
    merged["skills"] = categorize_skills(merged["skills"])

    return merged


def apply_skill_suggestions_callback():
    suggestions = st.session_state.get("resume_suggestions")
    if not isinstance(suggestions, dict):
        st.session_state.document_status = "Generate skill suggestions before applying."
        st.session_state.document_status_type = "info"
        return

    st.session_state.resume_technical_skills = ", ".join(
        merge_unique_skills(
            st.session_state.resume_technical_skills,
            suggestions.get("technical", []),
        )
    )
    st.session_state.resume_tools = ", ".join(
        merge_unique_skills(
            st.session_state.resume_tools,
            suggestions.get("tools", []),
        )
    )
    st.session_state.resume_soft_skills = ", ".join(
        merge_unique_skills(
            st.session_state.resume_soft_skills,
            suggestions.get("soft", []),
        )
    )
    st.session_state.document_status = (
        "Reviewed skill suggestions were added. Remove any that do not apply."
    )
    st.session_state.document_status_type = "success"


def save_resume_callback():
    resume = build_resume_from_widgets()
    try:
        validate_resume(resume)
        title = st.session_state.resume_title.strip()
        template_name = st.session_state.resume_template
        user_id = st.session_state["user_id"]
        edit_id = st.session_state.resume_edit_id

        if edit_id:
            saved = update_resume(
                edit_id,
                user_id,
                title,
                template_name,
                resume,
            )
        else:
            saved = create_resume(
                user_id,
                title,
                template_name,
                resume,
            )

        if saved is None:
            raise ValueError("This resume could not be found or updated.")

        st.session_state.resume_edit_id = saved["id"]
        st.session_state.document_status = "Resume saved successfully."
        st.session_state.document_status_type = "success"
    except Exception as error:
        st.session_state.document_status = str(error)
        st.session_state.document_status_type = "error"


def reset_resume_draft():
    st.session_state.pop("resume_state_user_id", None)
    initialize_resume_state()


def load_resume_into_state(resume_id, user_id):
    row = get_resume(resume_id, user_id)
    if row is None:
        return False
    resume = normalize_resume(row["content_json"])
    apply_resume_to_state(resume)
    st.session_state.resume_title = row["title"]
    st.session_state.resume_template = row["template_name"]
    st.session_state.resume_edit_id = row["id"]
    return True


def render_resume_builder():
    initialize_resume_state()
    section_heading(
        "Resume Builder",
        "Create, refine and export a role-focused resume.",
    )
    status_message()

    user_id = st.session_state["user_id"]
    resumes = list_resumes(user_id)

    with st.container(border=True):
        header_col, badge_col = st.columns([3, 1], vertical_alignment="center")
        with header_col:
            st.subheader("Saved resumes")
        with badge_col:
            if st.session_state.get("resume_edit_id"):
                st.badge("Editing saved", icon=":material/edit:", color="blue")
            else:
                st.badge("New draft", icon=":material/note_add:", color="gray")

        if resumes:
            options = {
                f'{row["title"]} ({row["id"]})': row["id"]
                for row in resumes
            }
            selected_label = st.selectbox(
                "Open a saved resume",
                list(options),
                key="resume_saved_selection",
            )
            selected_id = options[selected_label]
            col1, col2, col3 = st.columns(3)
            with col1:
                if st.button("Load", icon=":material/folder_open:", width="stretch"):
                    if load_resume_into_state(selected_id, user_id):
                        st.rerun()
            with col2:
                if st.button("New resume", icon=":material/add:", width="stretch"):
                    reset_resume_draft()
                    st.rerun()
            with col3:
                if st.button("Delete", icon=":material/delete:", type="secondary", width="stretch"):
                    if delete_resume(selected_id, user_id):
                        if st.session_state.get("resume_edit_id") == selected_id:
                            st.session_state.resume_edit_id = None
                        st.session_state.document_status = "Resume deleted."
                        st.session_state.document_status_type = "success"
                        st.rerun()
        else:
            st.caption("No saved resumes yet. Fill in your details below and click Save resume.")

    left, right = st.columns([1.05, 0.95], gap="large")

    with left:
        with st.container(border=True):
            st.subheader("Document")
            st.text_input("Document title", key="resume_title")
            st.selectbox(
                "Resume template",
                get_template_names(),
                key="resume_template",
            )

            st.subheader("Personal information")
            st.text_input("Full name", key="resume_full_name")
            st.text_input("Job title", key="resume_job_title")
            st.text_input("Email", key="resume_email")
            st.text_input("Phone", key="resume_phone")
            st.text_input("Location", key="resume_location")
            st.text_input("LinkedIn", key="resume_linkedin")
            st.text_input("Portfolio", key="resume_portfolio")

            st.subheader("Professional summary")
            st.text_area(
                "Professional summary",
                height=120,
                key="resume_summary",
            )

            st.subheader("Education")
            st.caption("Add one education entry per row.")
            education_rows = st.data_editor(
                st.session_state.resume_education_rows
                or [{"degree": "", "institution": "", "year": "", "gpa": ""}],
                key="resume_education_editor",
                num_rows="dynamic",
                hide_index=True,
                column_config={
                    "degree": st.column_config.TextColumn("Degree"),
                    "institution": st.column_config.TextColumn("Institution"),
                    "year": st.column_config.TextColumn("Year / Duration"),
                    "gpa": st.column_config.TextColumn("CGPA / Grade (optional)"),
                },
                alt="Repeatable education entries",
            )
            st.session_state.resume_education_rows = _editor_records(
                education_rows,
                ("degree", "institution", "year", "gpa"),
            )

            st.subheader("Work experience")
            st.caption(
                "Work experience is optional. Add one role per row; separate "
                "description bullets with ;;."
            )
            experience_rows = st.data_editor(
                st.session_state.resume_experience_rows
                or [
                    {
                        "role": "",
                        "company": "",
                        "dates": "",
                        "details": "",
                    }
                ],
                key="resume_experience_editor",
                num_rows="dynamic",
                hide_index=True,
                column_config={
                    "role": st.column_config.TextColumn("Role"),
                    "company": st.column_config.TextColumn("Company"),
                    "dates": st.column_config.TextColumn("Dates"),
                    "details": st.column_config.TextColumn(
                        "Description details (separate with ;;)"
                    ),
                },
                alt="Repeatable work experience entries",
            )
            st.session_state.resume_experience_rows = _editor_records(
                experience_rows,
                ("role", "company", "dates", "details"),
            )

            st.subheader("Technical skills")
            st.text_input(
                "Target role for skill suggestions",
                key="resume_target_role",
            )
            st.text_area(
                "Technical skills",
                height=90,
                key="resume_technical_skills",
            )
            st.text_input("Tools", key="resume_tools")
            st.text_input("Soft skills", key="resume_soft_skills")
            st.button(
                "Suggest skills",
                icon=":material/psychology:",
                on_click=suggest_skills_callback,
                width="stretch",
            )
            suggestions = st.session_state.get("resume_suggestions")
            if isinstance(suggestions, dict):
                with st.expander("Review skill suggestions"):
                    if suggestions.get("technical"):
                        st.caption(
                            "Technical: "
                            + ", ".join(str(value) for value in suggestions["technical"])
                        )
                    if suggestions.get("tools"):
                        st.caption(
                            "Tools: "
                            + ", ".join(str(value) for value in suggestions["tools"])
                        )
                    if suggestions.get("soft"):
                        st.caption(
                            "Soft skills: "
                            + ", ".join(str(value) for value in suggestions["soft"])
                        )
                    st.button(
                        "Apply reviewed suggestions",
                        icon=":material/check:",
                        on_click=apply_skill_suggestions_callback,
                        width="stretch",
                    )

            st.subheader("Projects")
            st.caption("Add one project per row.")
            project_rows = st.data_editor(
                st.session_state.resume_project_rows
                or [{"name": "", "technologies": "", "description": ""}],
                key="resume_project_editor",
                num_rows="dynamic",
                hide_index=True,
                column_config={
                    "name": st.column_config.TextColumn("Project"),
                    "technologies": st.column_config.TextColumn("Technologies"),
                    "description": st.column_config.TextColumn("Description"),
                },
                alt="Repeatable project entries",
            )
            st.session_state.resume_project_rows = _editor_records(
                project_rows,
                ("name", "technologies", "description"),
            )

            st.subheader("Certifications")
            st.text_area(
                "One certification per line",
                height=80,
                key="resume_certifications",
            )

            col1, col2 = st.columns(2)
            with col1:
                st.button(
                    "Generate with Gemini",
                    icon=":material/auto_awesome:",
                    type="primary",
                    on_click=generate_resume_callback,
                    width="stretch",
                )
            with col2:
                st.button(
                    "Save resume",
                    icon=":material/save:",
                    on_click=save_resume_callback,
                    width="stretch",
                )
            render_resume_ai_review()

    with right:
        resume = build_resume_from_widgets()
        with st.container(border=True):
            st.subheader("Live preview")
            render_resume_preview(
                resume,
                st.session_state.resume_template,
            )

            try:
                validate_resume(resume)
                export_ready = True
                export_message = None
            except ValueError as error:
                export_ready = False
                export_message = str(error)

            if export_ready:
                pdf_bytes = resume_to_pdf(
                    resume,
                    st.session_state.resume_template,
                )
                docx_bytes = resume_to_docx(
                    resume,
                    st.session_state.resume_template,
                )
                safe_title = "".join(
                    character
                    for character in st.session_state.resume_title
                    if character.isalnum() or character in (" ", "-", "_")
                ).strip() or "resume"

                col1, col2 = st.columns(2)
                with col1:
                    st.download_button(
                        "Download PDF",
                        icon=":material/picture_as_pdf:",
                        data=pdf_bytes,
                        file_name=f"{safe_title}.pdf",
                        mime="application/pdf",
                        width="stretch",
                    )
                with col2:
                    st.download_button(
                        "Download Word",
                        icon=":material/description:",
                        data=docx_bytes,
                        file_name=f"{safe_title}.docx",
                        mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                        width="stretch",
                    )
            else:
                st.info(
                    f"Complete required fields to enable PDF & Word export: {export_message}",
                    icon=":material/info:",
                )
