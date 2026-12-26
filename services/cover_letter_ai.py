import json

from prompts.cover_letter_prompts import build_cover_letter_prompt
from services.gemini_service import generate_structured_json


def validate_cover_letter_shape(value):
    if not isinstance(value, dict):
        raise ValueError("Gemini returned invalid cover-letter JSON.")

    subject = value.get("subject", "")
    paragraphs = value.get("body_paragraphs", [])
    closing = value.get("closing", "")

    if not isinstance(subject, str):
        subject = ""
    if not isinstance(paragraphs, list):
        paragraphs = []
    if not isinstance(closing, str):
        closing = ""

    return {
        "subject": subject.strip(),
        "body_paragraphs": [
            str(paragraph).strip()
            for paragraph in paragraphs
            if isinstance(paragraph, str) and paragraph.strip()
        ],
        "closing": closing.strip(),
    }


def generate_cover_letter(letter_data):
    text = generate_structured_json(build_cover_letter_prompt(letter_data))
    try:
        generated = json.loads(text)
    except json.JSONDecodeError as error:
        raise ValueError("Gemini returned malformed cover-letter JSON.") from error
    return validate_cover_letter_shape(generated)
