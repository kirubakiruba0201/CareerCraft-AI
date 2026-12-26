import json
import re
from urllib.parse import urlparse

from database.operations import normalize_json_content


_PROFESSIONAL_SUMMARY_HEADING = re.compile(
    r"^\s*(?:#{1,6}\s*)?(?:\d+[.)]\s*)?professional\s+summary"
    r"(?:[ \t]*:[ \t]*|[ \t]*\r?\n|[ \t]*$)",
    re.IGNORECASE,
)


def resume_display_summary(value):
    summary = str(value or "").strip()
    return _PROFESSIONAL_SUMMARY_HEADING.sub("", summary, count=1).strip()


def resume_bullet_lines(value):
    values = value.splitlines() if isinstance(value, str) else value
    if not isinstance(values, (list, tuple)):
        return []

    lines = []
    for item in values:
        for line in str(item).splitlines():
            cleaned = re.sub(r"^\s*(?:[•●▪‣◦·*-]\s*)+", "", line).strip()
            if cleaned:
                lines.append(cleaned)
    return lines


def resume_skill_items(values):
    if isinstance(values, str):
        values = [values]
    if not isinstance(values, (list, tuple)):
        return []

    items = []
    seen = set()
    for value in values:
        for part in re.split(r"\s+-\s+|\r?\n", str(value)):
            for item in resume_bullet_lines(part):
                key = item.casefold()
                if key not in seen:
                    seen.add(key)
                    items.append(item)
    return items


def categorize_skills(skills):
    """Deduplicate skills within each category and prevent tools/technical from leaking into soft skills."""
    if not isinstance(skills, dict):
        return {"technical": [], "tools": [], "soft": []}

    technical = resume_skill_items(skills.get("technical", []))
    tech_keys = {item.casefold() for item in technical}

    tools = [
        item
        for item in resume_skill_items(skills.get("tools", []))
        if item.casefold() not in tech_keys
    ]
    non_soft_keys = tech_keys | {item.casefold() for item in tools}

    soft = [
        item
        for item in resume_skill_items(skills.get("soft", []))
        if item.casefold() not in non_soft_keys
    ]

    return {
        "technical": technical,
        "tools": tools,
        "soft": soft,
    }


def _parse_pipe_rows(value, fields):
    rows = []
    for line in value.splitlines():
        if not line.strip():
            continue
        parts = [part.strip() for part in line.split("|", len(fields) - 1)]
        row = {
            field: parts[index] if index < len(parts) else ""
            for index, field in enumerate(fields)
        }
        if "details" in row:
            row["details"] = [
                detail.strip()
                for detail in row["details"].split(";;")
                if detail.strip()
            ]
        if any(value for value in row.values()):
            rows.append(row)
    return rows


def _valid_email(value):
    return bool(re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value.strip()))


def _validate_optional_phone(value):
    phone = str(value or "").strip()
    if not phone:
        return
    digits = re.sub(r"\D", "", phone)
    if not re.fullmatch(r"[+()\d\s.-]+", phone) or not 7 <= len(digits) <= 15:
        raise ValueError("Enter a valid phone number.")


def _validate_optional_url(value, label):
    url = str(value or "").strip()
    if not url:
        return
    candidate = url if "://" in url else f"https://{url}"
    parsed = urlparse(candidate)
    try:
        parsed.port
    except ValueError:
        raise ValueError(f"Enter a valid {label} URL.") from None
    if (
        parsed.scheme not in ("http", "https")
        or not parsed.hostname
        or "." not in parsed.hostname
        or any(character.isspace() for character in url)
    ):
        raise ValueError(f"Enter a valid {label} URL.")


def empty_resume():
    return {
        "personal": {
            "full_name": "",
            "job_title": "",
            "email": "",
            "phone": "",
            "location": "",
            "linkedin": "",
            "portfolio": "",
        },
        "professional_summary": "",
        "education": [],
        "experience": [],
        "skills": {"technical": [], "tools": [], "soft": []},
        "projects": [],
        "certifications": [],
    }


def empty_cover_letter():
    return {
        "applicant": {
            "full_name": "",
            "email": "",
            "phone": "",
            "location": "",
        },
        "target_job": {
            "title": "",
            "company": "",
            "description": "",
        },
        "skills_experience": "",
        "subject": "",
        "body_paragraphs": [],
        "closing": "",
    }


def normalize_resume(value):
    if isinstance(value, str):
        value = json.loads(normalize_json_content(value))
    if not isinstance(value, dict):
        return empty_resume()

    result = empty_resume()
    personal = value.get("personal", {})
    if isinstance(personal, dict):
        for key in result["personal"]:
            if isinstance(personal.get(key), str):
                result["personal"][key] = personal[key]

    if isinstance(value.get("professional_summary"), str):
        result["professional_summary"] = value["professional_summary"].strip()

    pipe_fields = {
        "education": ("degree", "institution", "year", "gpa"),
        "experience": ("role", "company", "dates", "details"),
        "projects": ("name", "technologies", "description"),
    }
    for key, fields in pipe_fields.items():
        section = value.get(key)
        if isinstance(section, list):
            result[key] = section
        elif isinstance(section, str):
            result[key] = _parse_pipe_rows(section, fields)

    certifications = value.get("certifications")
    if isinstance(certifications, list):
        result["certifications"] = certifications
    elif isinstance(certifications, str):
        result["certifications"] = [
            item.strip() for item in certifications.splitlines() if item.strip()
        ]

    skills = value.get("skills", {})
    if isinstance(skills, dict):
        raw_skills = {}
        for key in ("technical", "tools", "soft"):
            values = skills.get(key, [])
            if isinstance(values, list):
                raw_skills[key] = [
                    str(item).strip()
                    for item in values
                    if isinstance(item, str) and item.strip()
                ]
            else:
                raw_skills[key] = []
        result["skills"] = categorize_skills(raw_skills)
    return result


def normalize_cover_letter(value):
    if isinstance(value, str):
        value = json.loads(normalize_json_content(value))
    if not isinstance(value, dict):
        return empty_cover_letter()

    result = empty_cover_letter()
    applicant = value.get("applicant", {})
    target = value.get("target_job", {})

    if isinstance(applicant, dict):
        for key in result["applicant"]:
            if isinstance(applicant.get(key), str):
                result["applicant"][key] = applicant[key]
    if isinstance(target, dict):
        for key in result["target_job"]:
            if isinstance(target.get(key), str):
                result["target_job"][key] = target[key]

    if isinstance(value.get("skills_experience"), str):
        result["skills_experience"] = value["skills_experience"]
    if isinstance(value.get("subject"), str):
        result["subject"] = value["subject"]
    if isinstance(value.get("closing"), str):
        result["closing"] = value["closing"]
    if isinstance(value.get("body_paragraphs"), list):
        result["body_paragraphs"] = [
            str(paragraph).strip()
            for paragraph in value["body_paragraphs"]
            if isinstance(paragraph, str) and paragraph.strip()
        ]
    return result


def validate_resume(resume):
    personal = resume.get("personal", {})
    name = str(personal.get("full_name", "")).strip()
    email = str(personal.get("email", "")).strip()

    if not name:
        raise ValueError("Enter the applicant's full name.")
    if not email or not _valid_email(email):
        raise ValueError("Enter a valid email address.")
    _validate_optional_phone(personal.get("phone"))
    _validate_optional_url(personal.get("linkedin"), "LinkedIn")
    _validate_optional_url(personal.get("portfolio"), "portfolio")

    meaningful_information = (
        resume.get("education")
        or resume.get("experience")
        or resume.get("projects")
        or resume.get("certifications")
        or any(
            resume.get("skills", {}).get(key, [])
            for key in ("technical", "tools", "soft")
        )
    )
    if not meaningful_information:
        raise ValueError(
            "Add education, skills, projects, certifications or experience."
        )
    return True


def validate_cover_letter(letter):
    applicant = letter.get("applicant", {})
    target = letter.get("target_job", {})

    if not str(applicant.get("full_name", "")).strip():
        raise ValueError("Enter the applicant's full name.")
    email = str(applicant.get("email", "")).strip()
    if not email or not _valid_email(email):
        raise ValueError("Enter a valid applicant email address.")
    _validate_optional_phone(applicant.get("phone"))
    if not str(target.get("title", "")).strip():
        raise ValueError("Enter the target job role.")
    if not str(target.get("company", "")).strip():
        raise ValueError("Enter the company name.")
    if not str(target.get("description", "")).strip():
        raise ValueError("Enter the target job description.")
    if not str(letter.get("skills_experience", "")).strip():
        raise ValueError("Enter the applicant's skills and experience.")
    if not letter.get("body_paragraphs"):
        raise ValueError("Generate or enter the cover-letter text.")
    return True
