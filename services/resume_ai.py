import json

from prompts.resume_prompts import (
    build_resume_prompt,
    build_skill_suggestion_prompt,
)
from services.gemini_service import generate_structured_json


def validate_resume_shape(value):
    if not isinstance(value, dict):
        raise ValueError("Gemini returned invalid resume JSON.")

    value.setdefault("personal", {})
    value.setdefault("professional_summary", "")
    value.setdefault("education", [])
    value.setdefault("experience", [])
    value.setdefault("skills", {})
    value.setdefault("projects", [])
    value.setdefault("certifications", [])

    value["personal"] = value["personal"] if isinstance(value["personal"], dict) else {}
    value["skills"] = value["skills"] if isinstance(value["skills"], dict) else {}
    value["skills"].setdefault("technical", [])
    value["skills"].setdefault("tools", [])
    value["skills"].setdefault("soft", [])

    for key in ("education", "experience", "projects", "certifications"):
        if not isinstance(value[key], list):
            value[key] = []
    for key in ("technical", "tools", "soft"):
        if not isinstance(value["skills"][key], list):
            value["skills"][key] = []

    return value


def generate_resume(resume_data):
    text = generate_structured_json(build_resume_prompt(resume_data))
    try:
        generated = json.loads(text)
    except json.JSONDecodeError as error:
        raise ValueError("Gemini returned malformed resume JSON.") from error
    return validate_resume_shape(generated)


def suggest_skills(resume_data, target_role):
    text = generate_structured_json(
        build_skill_suggestion_prompt(resume_data, target_role)
    )
    try:
        suggestions = json.loads(text)
    except json.JSONDecodeError as error:
        raise ValueError("Gemini returned malformed skill suggestions.") from error

    if not isinstance(suggestions, dict):
        raise ValueError("Gemini returned invalid skill suggestions.")

    normalized = {"technical": [], "tools": [], "soft": []}
    for key in normalized:
        value = suggestions.get(key, [])
        if isinstance(value, list):
            normalized[key] = [
                str(item).strip()
                for item in value
                if isinstance(item, str) and item.strip()
            ]
    return normalized
