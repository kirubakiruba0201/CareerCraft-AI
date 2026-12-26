import json

import pytest

import services.resume_ai as resume_ai
import services.cover_letter_ai as cover_letter_ai
import services.gemini_service as gemini_service
from google import genai
from google.genai import errors


class FakeResponse:
    def __init__(self, text):
        self.text = text


class FakeModels:
    def __init__(self):
        self.last_request = None
        self.error = None

    def generate_content(self, **kwargs):
        if self.error:
            raise self.error
        self.last_request = kwargs
        return FakeResponse('{"ok": true}')


class FakeClient:
    def __init__(self):
        self.models = FakeModels()


def test_generate_structured_json_constructs_sdk_request(monkeypatch):
    fake_client = FakeClient()
    client_options = {}

    monkeypatch.setattr(gemini_service, "GEMINI_API_KEY", "test-only-key")

    def create_client(api_key=None, http_options=None):
        client_options["timeout"] = http_options.timeout
        return fake_client

    monkeypatch.setattr(
        genai,
        "Client",
        create_client,
    )

    result = gemini_service.generate_structured_json(
        "Generate structured test JSON",
        model="test-model",
    )

    assert result == '{"ok": true}'
    assert fake_client.models.last_request["model"] == "test-model"
    assert fake_client.models.last_request["contents"] == (
        "Generate structured test JSON"
    )
    assert (
        fake_client.models.last_request["config"].response_mime_type
        == "application/json"
    )
    assert client_options["timeout"] == 30_000


def test_generate_structured_json_uses_configured_model(monkeypatch):
    fake_client = FakeClient()

    monkeypatch.setattr(gemini_service, "GEMINI_API_KEY", "test-only-key")
    monkeypatch.setattr(
        genai,
        "Client",
        lambda api_key=None, http_options=None: fake_client,
    )

    result = gemini_service.generate_structured_json(
        'Return {"ok": true} as JSON.'
    )

    assert result == '{"ok": true}'
    assert fake_client.models.last_request["model"] == "gemini-3.5-flash-lite"


def test_empty_gemini_response_has_safe_error(monkeypatch):
    fake_client = FakeClient()
    fake_client.models.generate_content = lambda **kwargs: FakeResponse("")

    monkeypatch.setattr(gemini_service, "GEMINI_API_KEY", "test-only-key")
    monkeypatch.setattr(
        genai,
        "Client",
        lambda api_key=None, http_options=None: fake_client,
    )

    try:
        gemini_service.generate_structured_json("test prompt")
    except gemini_service.GeminiResponseError as error:
        assert "empty" in str(error).lower()
        assert "test-only-key" not in str(error)
    else:
        raise AssertionError("Empty Gemini response should be rejected.")


def test_resume_generation_uses_editable_validated_json(monkeypatch):
    generated = {
        "personal": {"full_name": "Maya"},
        "professional_summary": "Motivated developer.",
        "education": [],
        "experience": [],
        "skills": {"technical": ["Python"], "tools": [], "soft": []},
        "projects": [],
        "certifications": [],
    }
    monkeypatch.setattr(
        resume_ai,
        "generate_structured_json",
        lambda prompt: json.dumps(generated),
    )

    result = resume_ai.generate_resume(
        {"personal": {"full_name": "Maya"}}
    )

    assert result["professional_summary"] == "Motivated developer."
    assert result["skills"]["technical"] == ["Python"]


def test_resume_generation_rejects_malformed_json(monkeypatch):
    monkeypatch.setattr(
        resume_ai,
        "generate_structured_json",
        lambda prompt: '{"professional_summary":',
    )

    try:
        resume_ai.generate_resume({})
    except ValueError as error:
        assert "malformed" in str(error)
    else:
        raise AssertionError("Malformed Gemini JSON should be rejected.")


def test_skill_suggestions_are_normalized(monkeypatch):
    monkeypatch.setattr(
        resume_ai,
        "generate_structured_json",
        lambda prompt: json.dumps(
            {
                "technical": ["Python", "SQL", ""],
                "tools": ["Git"],
                "soft": ["Communication"],
            }
        ),
    )

    result = resume_ai.suggest_skills(
        {"skills": {"technical": ["Python"]}},
        "Python Developer",
    )

    assert result["technical"] == ["Python", "SQL"]
    assert result["tools"] == ["Git"]
    assert result["soft"] == ["Communication"]


def test_cover_letter_generation_returns_editable_sections(monkeypatch):
    generated = {
        "subject": "Application for Python Developer",
        "body_paragraphs": ["First paragraph.", "Second paragraph."],
        "closing": "Sincerely",
    }
    prompts = []
    monkeypatch.setattr(
        cover_letter_ai,
        "generate_structured_json",
        lambda prompt: prompts.append(prompt) or json.dumps(generated),
    )

    result = cover_letter_ai.generate_cover_letter(
        {
            "target_job": {
                "title": "Python Developer",
                "company": "Example Company",
                "description": "Build Python APIs and maintain SQL services.",
            }
        }
    )

    assert result["body_paragraphs"] == [
        "First paragraph.",
        "Second paragraph.",
    ]
    assert "Build Python APIs and maintain SQL services." in prompts[0]


def test_missing_gemini_key_returns_safe_error(monkeypatch):
    monkeypatch.setattr(gemini_service, "GEMINI_API_KEY", "")

    try:
        gemini_service.generate_structured_json("test prompt")
    except gemini_service.GeminiConfigurationError as error:
        assert "GEMINI_API_KEY" in str(error)
        assert "test prompt" not in str(error)
    else:
        raise AssertionError("Missing Gemini key should be rejected.")


@pytest.mark.parametrize(
    ("status_code", "expected_error", "safe_message"),
    [
        (403, gemini_service.GeminiConfigurationError, "credentials"),
        (404, gemini_service.GeminiConfigurationError, "not found"),
        (429, gemini_service.GeminiRateLimitError, "rate limit"),
        (504, gemini_service.GeminiTimeoutError, "timed out"),
    ],
)
def test_gemini_api_errors_are_categorized_without_exposing_secrets(
    monkeypatch,
    status_code,
    expected_error,
    safe_message,
):
    fake_client = FakeClient()
    fake_client.models.error = errors.ClientError(
        status_code,
        {"error": {"message": "sensitive provider detail"}},
    )
    monkeypatch.setattr(gemini_service, "GEMINI_API_KEY", "never-print-this-key")
    monkeypatch.setattr(
        genai,
        "Client",
        lambda api_key=None, http_options=None: fake_client,
    )

    with pytest.raises(expected_error) as error:
        gemini_service.generate_structured_json("minimal request")

    assert safe_message in str(error.value).lower()
    assert "never-print-this-key" not in str(error.value)
    assert "sensitive provider detail" not in str(error.value)


def test_gemini_transport_timeout_has_retryable_error(monkeypatch):
    fake_client = FakeClient()
    fake_client.models.error = TimeoutError("network timed out")
    monkeypatch.setattr(gemini_service, "GEMINI_API_KEY", "test-only-key")
    monkeypatch.setattr(
        genai,
        "Client",
        lambda api_key=None, http_options=None: fake_client,
    )

    with pytest.raises(gemini_service.GeminiTimeoutError):
        gemini_service.generate_structured_json("minimal request")
