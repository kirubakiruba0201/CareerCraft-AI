# Gemini API Integration Approach

CareerCraft AI will use the official `google-genai` Python package and read
`GEMINI_API_KEY` from the environment through `.env`.

Gemini is called only after the user submits a validated form. Generation
uses the installed `google-genai` SDK and structured JSON responses. Generated
content is normalized and displayed for user review before it can be saved or
exported.

## Safety and reliability rules

- Do not send any API key to the browser or place it in source code.
- Show a loading indicator while Gemini is processing.
- Do not show invented fallback content when an API call fails.
- Catch missing-key, authentication, quota, network, and invalid-response errors.
- Show a clear retryable error message.
- Validate or sanitize generated text before displaying or storing it.
- Keep prompts in reusable functions under `prompts/`.

The Gemini SDK will be initialized by a service module rather than inside UI
code. The project will use a Gemini text-generation model available to the
configured API account. The exact model name can be confirmed in Google AI Studio
and should be stored as an environment setting rather than hardcoded across UI
and service modules.

The application uses `google-genai` 3.6.1 with
`client.models.generate_content(...)` and an application/json response MIME type.

The live API key is optional for local development and is not stored in the database.
Missing-key behavior is safe and retryable. Mocked tests verify response parsing,
malformed JSON handling and missing-key handling without requiring an external API
call.
