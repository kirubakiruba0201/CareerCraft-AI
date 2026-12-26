from google import genai
from google.genai import errors, types
from requests.exceptions import Timeout as RequestsTimeout

from config.settings import GEMINI_API_KEY, GEMINI_MODEL


class GeminiConfigurationError(RuntimeError):
    pass


class GeminiResponseError(RuntimeError):
    pass


class GeminiTimeoutError(GeminiResponseError):
    pass


class GeminiRateLimitError(GeminiResponseError):
    pass


def generate_structured_json(prompt, model=None):
    if not GEMINI_API_KEY or GEMINI_API_KEY.strip().startswith(
        "your_gemini_api_key"
    ):
        raise GeminiConfigurationError(
            "Gemini is not configured. Add GEMINI_API_KEY to the environment."
        )

    try:
        client = genai.Client(
            api_key=GEMINI_API_KEY,
            http_options=types.HttpOptions(timeout=30_000),
        )
        response = client.models.generate_content(
            model=model or GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.2,
            ),
        )
    except errors.APIError as error:
        if error.code == 429:
            raise GeminiRateLimitError(
                "Gemini rate limit reached. Wait briefly and try again."
            ) from error
        error_message = str(getattr(error, "message", "")).casefold()
        invalid_key = error.code == 400 and any(
            phrase in error_message
            for phrase in ("api key not valid", "invalid api key")
        )
        if error.code in (401, 403) or invalid_key:
            raise GeminiConfigurationError(
                "Gemini rejected the configured credentials or model access."
            ) from error
        if error.code in (408, 504):
            raise GeminiTimeoutError(
                "Gemini request timed out. Try again."
            ) from error
        if error.code == 404:
            raise GeminiConfigurationError(
                "The configured Gemini model or API resource was not found (HTTP 404)."
            ) from error
        raise GeminiResponseError(
            f"Gemini request failed with HTTP status {error.code}."
        ) from error
    except (TimeoutError, RequestsTimeout) as error:
        raise GeminiTimeoutError(
            "Gemini request timed out. Try again."
        ) from error
    except Exception as error:
        raise GeminiResponseError(
            "Gemini could not generate content because of a network or service error."
        ) from error

    text = getattr(response, "text", None)
    if not text:
        raise GeminiResponseError("Gemini returned an empty response.")
    return text
