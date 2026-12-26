import json
from contextlib import nullcontext

import pytest

import streamlit as st

import modules.resume_builder as resume_builder
import modules.cover_letter_builder as cover_letter_builder
import modules.document_ui as document_ui
from modules.document_ui import get_resume_template_preview_class
from services.document_service import normalize_resume, validate_cover_letter, validate_resume
from database.operations import (
    create_cover_letter,
    create_resume,
    create_user,
    delete_cover_letter,
    delete_resume,
    get_cover_letter,
    get_profile,
    get_resume,
    list_cover_letters,
    list_resumes,
    update_cover_letter,
    update_profile,
    update_resume,
)
from database.schema import initialize_database


class SessionState(dict):
    def __getattr__(self, key):
        try:
            return self[key]
        except KeyError as error:
            raise AttributeError(key) from error

    def __setattr__(self, key, value):
        self[key] = value


class FakeStreamlit:
    def __init__(self, session_state):
        self.session_state = session_state

    def spinner(self, *_args, **_kwargs):
        return nullcontext()


def test_resume_crud_and_owner_isolation(db_path):
    initialize_database(db_path)

    owner = create_user(
        "Resume Owner",
        "owner@example.com",
        "hash-owner",
        db_path,
    )
    other_user = create_user(
        "Other User",
        "other@example.com",
        "hash-other",
        db_path,
    )

    resume = create_resume(
        owner["id"],
        "Backend Developer Resume",
        "professional",
        {"summary": "Python developer", "skills": ["Python", "SQL"]},
        db_path,
    )

    assert resume is not None
    assert resume["user_id"] == owner["id"]
    assert json.loads(resume["content_json"])["skills"] == ["Python", "SQL"]

    assert len(list_resumes(owner["id"], db_path)) == 1
    assert list_resumes(other_user["id"], db_path) == []

    updated = update_resume(
        resume["id"],
        owner["id"],
        "Updated Resume",
        "modern",
        {"summary": "Experienced developer", "skills": ["Python"]},
        db_path,
    )
    assert updated is not None
    assert updated["title"] == "Updated Resume"
    assert updated["template_name"] == "modern"

    unauthorized_update = update_resume(
        resume["id"],
        other_user["id"],
        "Unauthorized Update",
        "professional",
        {"summary": "Unauthorized"},
        db_path,
    )
    assert unauthorized_update is None
    assert not delete_resume(resume["id"], other_user["id"], db_path)
    assert get_resume(resume["id"], owner["id"], db_path) is not None
    assert delete_resume(resume["id"], owner["id"], db_path)
    assert get_resume(resume["id"], owner["id"], db_path) is None


def test_cover_letter_crud_and_owner_isolation(db_path):
    initialize_database(db_path)

    owner = create_user(
        "Cover Letter Owner",
        "letter-owner@example.com",
        "hash-owner",
        db_path,
    )
    other_user = create_user(
        "Other User",
        "letter-other@example.com",
        "hash-other",
        db_path,
    )

    letter = create_cover_letter(
        owner["id"],
        "Software Engineer Application",
        {"body": "I am excited to apply."},
        db_path,
    )

    assert letter is not None
    assert letter["user_id"] == owner["id"]
    assert json.loads(letter["content_json"])["body"] == "I am excited to apply."

    assert len(list_cover_letters(owner["id"], db_path)) == 1
    assert list_cover_letters(other_user["id"], db_path) == []

    updated = update_cover_letter(
        letter["id"],
        owner["id"],
        "Updated Application",
        {"body": "Updated cover letter content."},
        db_path,
    )
    assert updated is not None
    assert updated["title"] == "Updated Application"

    unauthorized_update = update_cover_letter(
        letter["id"],
        other_user["id"],
        "Unauthorized Update",
        {"body": "Unauthorized"},
        db_path,
    )
    assert unauthorized_update is None
    assert not delete_cover_letter(
        letter["id"],
        other_user["id"],
        db_path,
    )
    assert get_cover_letter(
        letter["id"],
        owner["id"],
        db_path,
    ) is not None
    assert delete_cover_letter(
        letter["id"],
        owner["id"],
        db_path,
    )
    assert get_cover_letter(
        letter["id"],
        owner["id"],
        db_path,
    ) is None


def test_profile_can_be_retrieved_and_partially_updated(db_path):
    initialize_database(db_path)

    user = create_user(
        "Profile User",
        "profile@example.com",
        "hash-profile",
        db_path,
    )

    profile = get_profile(user["id"], db_path)
    assert profile is not None
    assert profile["user_id"] == user["id"]

    updated = update_profile(
        user["id"],
        phone="+1 555 0100",
        location="New York",
        db_path=db_path,
    )
    assert updated is not None
    assert updated["phone"] == "+1 555 0100"
    assert updated["location"] == "New York"
    assert updated["linkedin_url"] is None
    assert updated["portfolio_url"] is None

    updated_again = update_profile(
        user["id"],
        linkedin_url="https://linkedin.example/profile",
        db_path=db_path,
    )
    assert updated_again is not None
    assert updated_again["phone"] == "+1 555 0100"
    assert updated_again["location"] == "New York"
    assert (
        updated_again["linkedin_url"]
        == "https://linkedin.example/profile"
    )
    assert updated_again["portfolio_url"] is None


def test_document_content_requires_valid_json_object_or_array(db_path):
    initialize_database(db_path)

    user = create_user(
        "Validation User",
        "validation@example.com",
        "hash-validation",
        db_path,
    )

    with pytest.raises(ValueError):
        create_resume(
            user["id"],
            "Invalid Resume",
            "professional",
            "This is plain text",
            db_path,
        )

    with pytest.raises(ValueError):
        create_cover_letter(
            user["id"],
            "Invalid Letter",
            '{"body":',
            db_path,
        )

    with pytest.raises(ValueError):
        create_cover_letter(
            user["id"],
            "Scalar Letter",
            '"hello"',
            db_path,
        )

    assert list_resumes(user["id"], db_path) == []
    assert list_cover_letters(user["id"], db_path) == []


def test_resume_state_is_reset_when_authenticated_user_changes(monkeypatch):
    fake_streamlit = type("FakeStreamlit", (), {})()
    fake_streamlit.session_state = {
        "resume_full_name": "Previous User",
        "resume_edit_id": 99,
        "resume_state_user_id": 1,
        "user_id": 2,
    }
    monkeypatch.setattr(resume_builder, "st", fake_streamlit)

    resume_builder.initialize_resume_state()

    assert fake_streamlit.session_state["resume_full_name"] == ""
    assert "resume_edit_id" in fake_streamlit.session_state
    assert fake_streamlit.session_state["resume_edit_id"] is None
    assert fake_streamlit.session_state["resume_state_user_id"] == 2


def test_cover_letter_state_is_reset_when_authenticated_user_changes(monkeypatch):
    fake_streamlit = type("FakeStreamlit", (), {})()
    fake_streamlit.session_state = {
        "cover_applicant_name": "Previous User",
        "cover_edit_id": 99,
        "cover_state_user_id": 1,
        "user_id": 2,
    }
    monkeypatch.setattr(cover_letter_builder, "st", fake_streamlit)

    cover_letter_builder.initialize_cover_letter_state()

    assert fake_streamlit.session_state["cover_applicant_name"] == ""
    assert fake_streamlit.session_state["cover_edit_id"] is None
    assert fake_streamlit.session_state["cover_state_user_id"] == 2


def test_skill_suggestion_merge_is_unique_and_preserves_existing():
    merged = resume_builder.merge_unique_skills(
        "Python, SQL",
        ["SQL", "Git", "python", "Docker"],
    )

    assert merged == ["Python", "SQL", "Git", "Docker"]


def test_ai_resume_merge_preserves_existing_facts():
    existing = {
        "personal": {
            "full_name": "Maya",
            "job_title": "Python Developer",
            "email": "maya@example.com",
            "phone": "",
            "location": "",
            "linkedin": "",
            "portfolio": "",
        },
        "professional_summary": "Built Python applications.",
        "education": [],
        "experience": [],
        "skills": {
            "technical": ["Python"],
            "tools": ["Git"],
            "soft": ["Communication"],
        },
        "projects": [],
        "certifications": [],
    }
    generated = {
        "personal": {
            "full_name": "Invented Name",
            "job_title": "Invented Role",
        },
        "professional_summary": "Generated summary.",
        "education": [],
        "experience": [],
        "skills": {
            "technical": ["Python", "SQL"],
            "tools": ["Git", "Docker"],
            "soft": ["Communication", "Teamwork"],
        },
        "projects": [],
        "certifications": [],
    }

    merged = resume_builder.merge_resume_ai_content(existing, generated)

    assert merged["personal"]["full_name"] == "Maya"
    assert merged["personal"]["job_title"] == "Python Developer"
    assert merged["professional_summary"] == "Built Python applications."
    assert merged["skills"]["technical"] == ["Python", "SQL"]
    assert merged["skills"]["tools"] == ["Git", "Docker"]


def test_resume_preview_template_classes_are_distinct():
    assert get_resume_template_preview_class("Modern") == "template-modern"
    assert get_resume_template_preview_class("Professional") == "template-professional"
    assert get_resume_template_preview_class("Compact") == "template-compact"


def test_resume_preview_formats_sections_consistently_in_all_templates(monkeypatch):
    resume = {
        "personal": {"full_name": "Maya Kumar", "job_title": "Developer"},
        "professional_summary": (
            "2. Professional summary\n"
            "Built reliable products for global customers."
        ),
        "education": [
            {
                "degree": "BSc Computer Science",
                "institution": "Example University",
                "year": "2025",
            }
        ],
        "experience": [
            {
                "role": "Junior Software Developer",
                "company": "TechNova Solutions",
                "dates": "January 2025 – Present",
                "details": [
                    "Built a secure API.",
                    "1. Improved response times by 30%.",
                ],
            }
        ],
        "skills": {
            "technical": ["Python - SQL"],
            "tools": ["Git"],
            "soft": ["Communication"],
        },
        "projects": [
            {
                "name": "Hiring Platform",
                "technologies": "Python, React",
                "description": "Designed the workflow.\nAdded accessible forms.",
            }
        ],
        "certifications": [],
    }

    class PreviewRecorder:
        def __init__(self):
            self.output = []

        def markdown(self, value, *_args, **_kwargs):
            self.output.append(str(value))

        def caption(self, value, *_args, **_kwargs):
            self.output.append(str(value))

        def write(self, value, *_args, **_kwargs):
            self.output.append(str(value))

    outputs = []
    for template in ("Modern", "Professional", "Compact"):
        recorder = PreviewRecorder()
        monkeypatch.setattr(document_ui, "st", recorder)
        document_ui.render_resume_preview(resume, template)
        output = recorder.output
        assert len(output) == 1
        html = output[0]
        outputs.append(html.replace(f"template-{template.lower()}", "template-placeholder"))

        assert f"template-{template.lower()}" in html
        assert "<table" not in html
        assert "Built reliable products for global customers." in html
        assert "2. Professional summary" not in html
        assert "BSc Computer Science" in html
        assert "Example University" in html
        assert "2025" in html
        assert "BSc Computer Science | Example University | 2025" not in html
        assert "Junior Software Developer" in html
        assert "TechNova Solutions | January 2025 – Present" in html
        assert "<li>1. Improved response times by 30%.</li>" in html
        assert "Hiring Platform" in html
        assert "Python, React" in html
        assert "<li>Designed the workflow.</li>" in html
        assert "<li>Added accessible forms.</li>" in html
        assert "<li>Python</li>" in html
        assert "<li>SQL</li>" in html

    assert outputs[0] == outputs[1] == outputs[2]


def test_categorize_skills_prevents_tools_in_soft_skills_and_duplicates():
    from services.document_service import categorize_skills

    categorized = categorize_skills(
        {
            "technical": ["Java", "SQL", "java", "Networking", "Cybersecurity"],
            "tools": ["Git", "GitHub", "Docker", "SQL", "git"],
            "soft": ["Communication", "Git", "Docker", "Teamwork", "communication"],
        }
    )

    assert categorized["technical"] == ["Java", "SQL", "Networking", "Cybersecurity"]
    assert categorized["tools"] == ["Git", "GitHub", "Docker"]
    assert categorized["soft"] == ["Communication", "Teamwork"]


def test_fresh_graduate_resume_needs_no_work_experience():
    resume = {
        "personal": {
            "full_name": "Recent Graduate",
            "email": "graduate@example.com",
        },
        "professional_summary": "",
        "education": [
            {
                "degree": "BSc Computer Science",
                "institution": "Example University",
                "year": "2026",
            }
        ],
        "experience": [],
        "skills": {
            "technical": ["Python"],
            "tools": [],
            "soft": [],
        },
        "projects": [],
        "certifications": [],
    }

    assert validate_resume(resume)


def test_repeatable_resume_rows_and_legacy_pipe_records_are_supported(monkeypatch):
    state = SessionState(
        {
            "resume_full_name": "Maya",
            "resume_job_title": "",
            "resume_email": "maya@example.com",
            "resume_phone": "",
            "resume_location": "",
            "resume_linkedin": "",
            "resume_portfolio": "",
            "resume_summary": "",
            "resume_education": "",
            "resume_experience": "",
            "resume_projects": "",
            "resume_technical_skills": "",
            "resume_tools": "",
            "resume_soft_skills": "",
            "resume_certifications": "",
            "resume_education_rows": [
                {
                    "degree": "BSc",
                    "institution": "Example University",
                    "year": "2026",
                }
            ],
            "resume_experience_rows": [
                {
                    "role": "Intern",
                    "company": "Example",
                    "dates": "2025",
                    "details": "Built tools;; Improved tests",
                }
            ],
            "resume_project_rows": [
                {
                    "name": "CareerCraft",
                    "technologies": "Python",
                    "description": "A resume app",
                }
            ],
        }
    )
    monkeypatch.setattr(resume_builder, "st", FakeStreamlit(state))

    resume = resume_builder.build_resume_from_widgets()
    legacy = normalize_resume(
        {
            "education": "BSc | Example University | 2026",
            "experience": "Intern | Example | 2025 | Built tools;; Improved tests",
            "projects": "CareerCraft | Python | A resume app",
        }
    )

    assert resume["education"][0]["institution"] == "Example University"
    assert resume["experience"][0]["details"] == [
        "Built tools",
        "Improved tests",
    ]
    assert resume["projects"][0]["description"] == "A resume app"
    assert legacy["experience"][0]["details"] == [
        "Built tools",
        "Improved tests",
    ]


def test_resume_review_accept_reject_and_edit_are_independent(monkeypatch):
    state = SessionState(
        {
            "resume_summary": "Original summary",
            "resume_experience_rows": [
                {
                    "role": "Engineer",
                    "company": "Example",
                    "dates": "2025",
                    "details": "Original experience",
                }
            ],
            "resume_project_rows": [
                {
                    "name": "Project",
                    "technologies": "Python",
                    "description": "Original project",
                }
            ],
            "resume_experience": "",
            "resume_projects": "",
            "resume_ai_review": {
                "summary": {
                    "original": "Original summary",
                    "suggested": "Suggested summary",
                    "status": "pending",
                },
                "experience": [
                    {
                        "index": 0,
                        "original": "Original experience",
                        "suggested": "Suggested experience",
                        "status": "pending",
                    }
                ],
                "projects": [
                    {
                        "index": 0,
                        "original": "Original project",
                        "suggested": "Suggested project",
                        "status": "pending",
                    }
                ],
            },
            "resume_ai_suggestion_summary_0": "Edited summary",
            "resume_ai_suggestion_experience_0": "Edited experience",
            "resume_ai_suggestion_projects_0": "Edited project",
        }
    )
    monkeypatch.setattr(resume_builder, "st", FakeStreamlit(state))

    resume_builder.accept_resume_review("summary", 0)
    assert state["resume_summary"] == "Edited summary"
    assert state["resume_experience_rows"][0]["details"] == "Original experience"
    assert state["resume_project_rows"][0]["description"] == "Original project"

    resume_builder.accept_resume_review("experience", 0)
    assert state["resume_experience_rows"][0]["details"] == "Edited experience"
    assert state["resume_project_rows"][0]["description"] == "Original project"

    resume_builder.accept_resume_review("projects", 0)
    assert state["resume_project_rows"][0]["description"] == "Edited project"
    assert state["resume_ai_review"]["projects"][0]["status"] == "accepted"


def test_resume_generation_queues_reviews_without_overwriting_originals(
    monkeypatch,
):
    state = SessionState(
        {
            "resume_full_name": "Maya",
            "resume_job_title": "Engineer",
            "resume_email": "maya@example.com",
            "resume_phone": "",
            "resume_location": "",
            "resume_linkedin": "",
            "resume_portfolio": "",
            "resume_summary": "Original summary",
            "resume_education": "",
            "resume_experience": "",
            "resume_projects": "",
            "resume_technical_skills": "",
            "resume_tools": "",
            "resume_soft_skills": "",
            "resume_certifications": "",
            "resume_education_rows": [],
            "resume_experience_rows": [
                {
                    "role": "Engineer",
                    "company": "Example",
                    "dates": "2025",
                    "details": "Original experience",
                }
            ],
            "resume_project_rows": [
                {
                    "name": "Project",
                    "technologies": "Python",
                    "description": "Original project",
                }
            ],
        }
    )
    generated = {
        "personal": {},
        "professional_summary": "Suggested summary",
        "education": [],
        "experience": [
            {
                "role": "Engineer",
                "company": "Example",
                "dates": "2025",
                "details": ["Suggested experience"],
            }
        ],
        "skills": {"technical": [], "tools": [], "soft": []},
        "projects": [
            {
                "name": "Project",
                "technologies": "Python",
                "description": "Suggested project",
            }
        ],
        "certifications": [],
    }
    monkeypatch.setattr(resume_builder, "st", FakeStreamlit(state))
    monkeypatch.setattr(resume_builder, "generate_resume", lambda _resume: generated)

    resume_builder.generate_resume_callback()

    assert state["resume_summary"] == "Original summary"
    assert state["resume_experience_rows"][0]["details"] == "Original experience"
    assert state["resume_project_rows"][0]["description"] == "Original project"
    assert state["resume_ai_review"]["summary"]["suggested"] == "Suggested summary"
    assert state["resume_ai_review"]["experience"][0]["suggested"] == (
        "Suggested experience"
    )
    assert state["resume_ai_review"]["projects"][0]["suggested"] == (
        "Suggested project"
    )


def test_resume_review_does_not_overwrite_content_changed_after_generation(
    monkeypatch,
):
    state = SessionState(
        {
            "resume_summary": "A newer user edit",
            "resume_ai_review": {
                "summary": {
                    "original": "Old content",
                    "suggested": "Suggestion",
                    "status": "pending",
                }
            },
            "resume_ai_suggestion_summary_0": "Suggestion",
        }
    )
    monkeypatch.setattr(resume_builder, "st", FakeStreamlit(state))

    resume_builder.accept_resume_review("summary", 0)

    assert state["resume_summary"] == "A newer user edit"
    assert state["resume_ai_review"]["summary"]["status"] == "stale"


def test_resume_validation_checks_phone_and_urls_but_allows_freshers():
    resume = {
        "personal": {
            "full_name": "Recent Graduate",
            "email": "graduate@example.com",
            "phone": "",
            "linkedin": "linkedin.com/in/graduate",
            "portfolio": "",
        },
        "education": [{"degree": "BSc"}],
        "experience": [],
        "projects": [],
        "certifications": [],
        "skills": {"technical": [], "tools": [], "soft": []},
    }
    assert validate_resume(resume)

    resume["personal"]["phone"] = "not a phone"
    with pytest.raises(ValueError, match="phone"):
        validate_resume(resume)

    resume["personal"]["phone"] = ""
    resume["personal"]["portfolio"] = "not a url"
    with pytest.raises(ValueError, match="URL"):
        validate_resume(resume)

    letter = {
        "applicant": {
            "full_name": "Maya",
            "email": "invalid-email",
            "phone": "",
        },
        "target_job": {
            "title": "Role",
            "company": "Company",
            "description": "Description",
        },
        "skills_experience": "Relevant experience",
        "body_paragraphs": ["Letter text"],
    }
    with pytest.raises(ValueError, match="email"):
        validate_cover_letter(letter)


def test_resume_template_is_persisted_and_restored_by_save_load_path(
    db_path,
    monkeypatch,
):
    initialize_database(db_path)
    user = create_user(
        "Template User",
        "template@example.com",
        "test-hash",
        db_path,
    )
    create_resume_with_db = create_resume
    get_resume_with_db = get_resume
    monkeypatch.setattr(
        resume_builder,
        "create_resume",
        lambda user_id, title, template, content: create_resume_with_db(
            user_id, title, template, content, db_path
        ),
    )
    monkeypatch.setattr(
        resume_builder,
        "get_resume",
        lambda resume_id, user_id: get_resume_with_db(
            resume_id, user_id, db_path
        ),
    )
    state = SessionState(
        {
            "user_id": user["id"],
            "resume_title": "Template test",
            "resume_template": "Modern",
            "resume_edit_id": None,
            "resume_full_name": "Template User",
            "resume_job_title": "",
            "resume_email": "template@example.com",
            "resume_phone": "",
            "resume_location": "",
            "resume_linkedin": "",
            "resume_portfolio": "",
            "resume_summary": "",
            "resume_education": "",
            "resume_experience": "",
            "resume_projects": "",
            "resume_technical_skills": "",
            "resume_tools": "",
            "resume_soft_skills": "",
            "resume_certifications": "",
            "resume_education_rows": [
                {"degree": "BSc", "institution": "University", "year": "2026"}
            ],
            "resume_experience_rows": [],
            "resume_project_rows": [],
        }
    )
    monkeypatch.setattr(resume_builder, "st", FakeStreamlit(state))

    resume_builder.save_resume_callback()
    saved_id = state["resume_edit_id"]
    assert get_resume_with_db(saved_id, user["id"], db_path)["template_name"] == "Modern"

    state["resume_template"] = "Compact"
    assert resume_builder.load_resume_into_state(saved_id, user["id"])
    assert state["resume_template"] == "Modern"

    legacy = create_resume_with_db(
        user["id"],
        "Legacy resume",
        "Compact",
        {
            "personal": {
                "full_name": "Template User",
                "email": "template@example.com",
            },
            "education": "BSc | University | 2026",
            "experience": "Intern | Example | 2025 | Built tools",
            "projects": "CareerCraft | Python | Resume application",
        },
        db_path,
    )
    assert resume_builder.load_resume_into_state(legacy["id"], user["id"])
    assert state["resume_template"] == "Compact"
    assert state["resume_education_rows"][0]["institution"] == "University"
    assert state["resume_experience_rows"][0]["details"] == "Built tools"


def test_generation_failures_preserve_resume_and_cover_letter_input(monkeypatch):
    resume_state = SessionState(
        {
            "resume_full_name": "Maya",
            "resume_job_title": "",
            "resume_email": "maya@example.com",
            "resume_phone": "",
            "resume_location": "",
            "resume_linkedin": "",
            "resume_portfolio": "",
            "resume_summary": "Manual summary",
            "resume_education": "",
            "resume_experience": "",
            "resume_projects": "",
            "resume_technical_skills": "",
            "resume_tools": "",
            "resume_soft_skills": "",
            "resume_certifications": "",
            "resume_education_rows": [],
            "resume_experience_rows": [],
            "resume_project_rows": [],
        }
    )
    monkeypatch.setattr(
        resume_builder,
        "st",
        FakeStreamlit(resume_state),
    )

    def fail_resume(_resume):
        raise RuntimeError("Gemini request failed.")

    monkeypatch.setattr(resume_builder, "generate_resume", fail_resume)
    resume_builder.generate_resume_callback()
    assert resume_state["resume_summary"] == "Manual summary"
    assert resume_state["resume_full_name"] == "Maya"
    assert resume_state["document_status_type"] == "error"

    cover_state = SessionState(
        {
            "cover_applicant_name": "Maya",
            "cover_applicant_email": "maya@example.com",
            "cover_applicant_phone": "",
            "cover_applicant_location": "",
            "cover_job_title": "Engineer",
            "cover_company": "Example",
            "cover_job_description": "A detailed role description.",
            "cover_skills_experience": "Existing qualifications",
            "cover_subject": "Edited subject",
            "cover_body": "Manually edited paragraph",
            "cover_closing": "Kind regards",
        }
    )
    monkeypatch.setattr(
        cover_letter_builder,
        "st",
        FakeStreamlit(cover_state),
    )

    def fail_letter(_letter):
        raise RuntimeError("Gemini request failed.")

    monkeypatch.setattr(cover_letter_builder, "generate_cover_letter", fail_letter)
    cover_letter_builder.generate_cover_letter_callback()
    assert cover_state["cover_subject"] == "Edited subject"
    assert cover_state["cover_body"] == "Manually edited paragraph"
    assert cover_state["cover_job_description"] == "A detailed role description."
    assert cover_state["document_status_type"] == "error"


def test_cover_letter_regeneration_stores_suggestion_without_replacing_edits(
    monkeypatch,
):
    state = SessionState(
        {
            "cover_applicant_name": "Maya",
            "cover_applicant_email": "maya@example.com",
            "cover_applicant_phone": "",
            "cover_applicant_location": "",
            "cover_job_title": "Engineer",
            "cover_company": "Example",
            "cover_job_description": "Build reliable Python APIs.",
            "cover_skills_experience": "Existing qualifications",
            "cover_subject": "Edited subject",
            "cover_body": "Manually edited paragraph",
            "cover_closing": "Kind regards",
        }
    )
    monkeypatch.setattr(
        cover_letter_builder,
        "st",
        FakeStreamlit(state),
    )
    received = {}

    def generate(letter):
        received.update(letter)
        return {
            "subject": "Suggested subject",
            "body_paragraphs": ["Suggested paragraph"],
            "closing": "Sincerely",
        }

    monkeypatch.setattr(cover_letter_builder, "generate_cover_letter", generate)
    cover_letter_builder.generate_cover_letter_callback()

    assert received["target_job"]["description"] == "Build reliable Python APIs."
    assert state["cover_subject"] == "Edited subject"
    assert state["cover_body"] == "Manually edited paragraph"
    assert state["cover_suggested_body"] == "Suggested paragraph"

    cover_letter_builder.apply_cover_letter_suggestion_callback()
    assert state["cover_body"] == "Suggested paragraph"
