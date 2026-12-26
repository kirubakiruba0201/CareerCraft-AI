import streamlit as st

from database.operations import (
    create_cover_letter,
    delete_cover_letter,
    get_cover_letter,
    get_profile,
    list_cover_letters,
    update_cover_letter,
)
from exports.pdf_export import cover_letter_to_pdf
from exports.word_export import cover_letter_to_docx
from modules.document_ui import (
    render_cover_letter_preview,
    section_heading,
    status_message,
)
from services.cover_letter_ai import generate_cover_letter
from services.document_service import (
    empty_cover_letter,
    normalize_cover_letter,
    validate_cover_letter,
)


def initialize_cover_letter_state():
    current_user_id = st.session_state.get("user_id")
    state_user_id = st.session_state.get("cover_state_user_id")
    if state_user_id != current_user_id:
        cover_keys = (
            "cover_title",
            "cover_edit_id",
            "cover_saved_selection",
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
        )
        for key in cover_keys:
            st.session_state.pop(key, None)
        st.session_state["cover_state_user_id"] = current_user_id

    st.session_state.setdefault("cover_title", "Application Cover Letter")
    st.session_state.setdefault("cover_edit_id", None)

    profile = (
        get_profile(current_user_id)
        if isinstance(current_user_id, int)
        else None
    )
    letter = empty_cover_letter()
    keys = {
        "cover_applicant_name": (
            st.session_state.get("user_name")
            or letter["applicant"]["full_name"]
        ),
        "cover_applicant_email": (
            st.session_state.get("user_email")
            or letter["applicant"]["email"]
        ),
        "cover_applicant_phone": (
            (profile["phone"] or "")
            if profile
            else letter["applicant"]["phone"]
        ),
        "cover_applicant_location": (
            (profile["location"] or "")
            if profile
            else letter["applicant"]["location"]
        ),
        "cover_job_title": letter["target_job"]["title"],
        "cover_company": letter["target_job"]["company"],
        "cover_job_description": letter["target_job"]["description"],
        "cover_skills_experience": letter["skills_experience"],
        "cover_subject": letter["subject"],
        "cover_body": "\n\n".join(letter["body_paragraphs"]),
        "cover_closing": letter["closing"],
    }
    for key, value in keys.items():
        st.session_state.setdefault(key, value)


def build_cover_letter_from_widgets():
    body_paragraphs = [
        paragraph.strip()
        for paragraph in st.session_state.cover_body.split("\n\n")
        if paragraph.strip()
    ]
    return {
        "applicant": {
            "full_name": st.session_state.cover_applicant_name.strip(),
            "email": st.session_state.cover_applicant_email.strip(),
            "phone": st.session_state.cover_applicant_phone.strip(),
            "location": st.session_state.cover_applicant_location.strip(),
        },
        "target_job": {
            "title": st.session_state.cover_job_title.strip(),
            "company": st.session_state.cover_company.strip(),
            "description": st.session_state.cover_job_description.strip(),
        },
        "skills_experience": st.session_state.cover_skills_experience.strip(),
        "subject": st.session_state.cover_subject.strip(),
        "body_paragraphs": body_paragraphs,
        "closing": st.session_state.cover_closing.strip(),
    }


def apply_cover_letter_to_state(letter):
    for key in (
        "cover_letter_suggestion",
        "cover_suggested_subject",
        "cover_suggested_body",
        "cover_suggested_closing",
    ):
        st.session_state.pop(key, None)

    applicant = letter["applicant"]
    target = letter["target_job"]
    st.session_state.cover_applicant_name = applicant["full_name"]
    st.session_state.cover_applicant_email = applicant["email"]
    st.session_state.cover_applicant_phone = applicant["phone"]
    st.session_state.cover_applicant_location = applicant["location"]
    st.session_state.cover_job_title = target["title"]
    st.session_state.cover_company = target["company"]
    st.session_state.cover_job_description = target["description"]
    st.session_state.cover_skills_experience = letter["skills_experience"]
    st.session_state.cover_subject = letter["subject"]
    st.session_state.cover_body = "\n\n".join(letter["body_paragraphs"])
    st.session_state.cover_closing = letter["closing"]


def generate_cover_letter_callback():
    letter = build_cover_letter_from_widgets()
    try:
        if not letter["applicant"]["full_name"]:
            raise ValueError("Enter the applicant's name before generation.")
        if not letter["target_job"]["title"]:
            raise ValueError("Enter the target job role before generation.")
        if not letter["target_job"]["company"]:
            raise ValueError("Enter the company name before generation.")
        if not letter["target_job"]["description"]:
            raise ValueError("Enter the job description before generation.")

        with st.spinner("Generating cover letter..."):
            generated = generate_cover_letter(letter)
        st.session_state.cover_letter_suggestion = generated
        st.session_state.cover_suggested_subject = generated["subject"]
        st.session_state.cover_suggested_body = "\n\n".join(
            generated["body_paragraphs"]
        )
        st.session_state.cover_suggested_closing = generated["closing"]
        st.session_state.document_status = (
            "A cover-letter suggestion is ready. Your current draft was preserved."
        )
        st.session_state.document_status_type = "success"
    except Exception as error:
        st.session_state.document_status = str(error)
        st.session_state.document_status_type = "error"


def apply_cover_letter_suggestion_callback():
    if not isinstance(st.session_state.get("cover_letter_suggestion"), dict):
        st.session_state.document_status = "Generate a cover-letter suggestion first."
        st.session_state.document_status_type = "info"
        return

    subject = st.session_state.cover_suggested_subject.strip()
    body = st.session_state.cover_suggested_body.strip()
    closing = st.session_state.cover_suggested_closing.strip()
    if subject:
        st.session_state.cover_subject = subject
    if body:
        st.session_state.cover_body = body
    if closing:
        st.session_state.cover_closing = closing
    st.session_state.document_status = "Generated cover-letter text applied."
    st.session_state.document_status_type = "success"


def save_cover_letter_callback():
    letter = build_cover_letter_from_widgets()
    try:
        validate_cover_letter(letter)
        title = st.session_state.cover_title.strip()
        user_id = st.session_state["user_id"]
        edit_id = st.session_state.cover_edit_id

        if edit_id:
            saved = update_cover_letter(edit_id, user_id, title, letter)
        else:
            saved = create_cover_letter(user_id, title, letter)

        if saved is None:
            raise ValueError("This cover letter could not be found or updated.")

        st.session_state.cover_edit_id = saved["id"]
        st.session_state.document_status = "Cover letter saved successfully."
        st.session_state.document_status_type = "success"
    except Exception as error:
        st.session_state.document_status = str(error)
        st.session_state.document_status_type = "error"


def reset_cover_letter_draft():
    st.session_state.pop("cover_state_user_id", None)
    initialize_cover_letter_state()


def render_cover_letter_builder():
    initialize_cover_letter_state()
    section_heading(
        "Cover Letter Builder",
        "Create a focused, tailored application letter.",
    )
    status_message()

    user_id = st.session_state["user_id"]
    letters = list_cover_letters(user_id)

    with st.container(border=True):
        header_col, badge_col = st.columns([3, 1], vertical_alignment="center")
        with header_col:
            st.subheader("Saved cover letters")
        with badge_col:
            if st.session_state.get("cover_edit_id"):
                st.badge("Editing saved", icon=":material/edit:", color="blue")
            else:
                st.badge("New draft", icon=":material/note_add:", color="gray")

        if letters:
            options = {
                f'{row["title"]} ({row["id"]})': row["id"]
                for row in letters
            }
            selected_label = st.selectbox(
                "Open a saved cover letter",
                list(options),
                key="cover_saved_selection",
            )
            selected_id = options[selected_label]
            col1, col2, col3 = st.columns(3)
            with col1:
                if st.button("Load", icon=":material/folder_open:", width="stretch"):
                    row = get_cover_letter(selected_id, user_id)
                    if row:
                        letter = normalize_cover_letter(row["content_json"])
                        apply_cover_letter_to_state(letter)
                        st.session_state.cover_title = row["title"]
                        st.session_state.cover_edit_id = row["id"]
                        st.rerun()
            with col2:
                if st.button("New cover letter", icon=":material/add:", width="stretch"):
                    reset_cover_letter_draft()
                    st.rerun()
            with col3:
                if st.button("Delete", icon=":material/delete:", type="secondary", width="stretch"):
                    if delete_cover_letter(selected_id, user_id):
                        if st.session_state.get("cover_edit_id") == selected_id:
                            st.session_state.cover_edit_id = None
                        st.session_state.document_status = "Cover letter deleted."
                        st.session_state.document_status_type = "success"
                        st.rerun()
        else:
            st.caption("No saved cover letters yet. Fill in your details below and click Save cover letter.")

    left, right = st.columns([1.05, 0.95], gap="large")

    with left:
        with st.container(border=True):
            st.subheader("Document")
            st.text_input("Document title", key="cover_title")

            st.subheader("Applicant information")
            st.text_input("Full name", key="cover_applicant_name")
            st.text_input("Email", key="cover_applicant_email")
            st.text_input("Phone", key="cover_applicant_phone")
            st.text_input("Location", key="cover_applicant_location")

            st.subheader("Target role")
            st.text_input("Job title", key="cover_job_title")
            st.text_input("Company", key="cover_company")
            st.text_area(
                "Job description",
                height=180,
                key="cover_job_description",
            )

            st.subheader("Skills and experience")
            st.text_area(
                "Skills and experience",
                height=160,
                key="cover_skills_experience",
            )

            st.subheader("Generated letter")
            st.text_input("Subject", key="cover_subject")
            st.text_area(
                "Cover letter body",
                height=300,
                help="Separate paragraphs with a blank line.",
                key="cover_body",
            )
            st.text_area(
                "Closing",
                height=70,
                key="cover_closing",
            )

            col1, col2 = st.columns(2)
            with col1:
                st.button(
                    "Generate with Gemini",
                    icon=":material/auto_awesome:",
                    type="primary",
                    on_click=generate_cover_letter_callback,
                    width="stretch",
                )
            with col2:
                st.button(
                    "Save cover letter",
                    icon=":material/save:",
                    on_click=save_cover_letter_callback,
                    width="stretch",
                )

            if isinstance(
                st.session_state.get("cover_letter_suggestion"), dict
            ):
                with st.container(border=True):
                    st.caption(
                        "Generated suggestion (not applied). Your current draft "
                        "remains unchanged until you apply this text."
                    )
                    st.text_input(
                        "Suggested subject",
                        key="cover_suggested_subject",
                    )
                    st.text_area(
                        "Suggested body",
                        key="cover_suggested_body",
                        height=180,
                    )
                    st.text_input(
                        "Suggested closing",
                        key="cover_suggested_closing",
                    )
                    st.button(
                        "Apply generated text",
                        icon=":material/check:",
                        on_click=apply_cover_letter_suggestion_callback,
                        width="stretch",
                    )

    with right:
        letter = build_cover_letter_from_widgets()
        with st.container(border=True):
            st.subheader("Live preview")
            render_cover_letter_preview(letter)

            try:
                validate_cover_letter(letter)
                export_ready = True
                export_message = None
            except ValueError as error:
                export_ready = False
                export_message = str(error)

            if export_ready:
                pdf_bytes = cover_letter_to_pdf(letter)
                docx_bytes = cover_letter_to_docx(letter)
                safe_title = "".join(
                    character
                    for character in st.session_state.cover_title
                    if character.isalnum() or character in (" ", "-", "_")
                ).strip() or "cover-letter"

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
