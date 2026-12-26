# CareerCraft AI Architecture

## Overview

The application uses Streamlit for the interface and application session
navigation. Python modules keep database access, authentication, AI calls,
document generation and UI pages separate.

## Module responsibilities

- `app.py`: application entry point and page/session routing.
- `config/`: environment and application settings.
- `database/`: SQLite connection, schema initialization, and parameterized data operations.
- `authentication/`: password hashing, login, logout, and access checks.
- `modules/`: Streamlit UI pages and shared document components.
- `services/`: Gemini workflows and document validation.
- `prompts/`: prompt templates for resume, cover-letter and skill generation.
- `templates/`: resume template layout definitions.
- `exports/`: ReportLab PDF and python-docx Word export.
- `assets/`: CSS styling.
- `tests/`: authentication, database, generation, and export tests.

## Request flow

1. Streamlit receives a form submission.
2. The UI module validates input.
3. A service combines validated user data with a prompt.
4. Gemini AI returns generated text.
5. The UI shows the result for review and editing.
6. The database stores the approved document and its owner.
7. Export modules convert the approved content to PDF or Word.

## Session rules

Only the authenticated user's ID will be read from Streamlit session state.
Every document query will include that user's ID. Passwords will be hashed with
bcrypt and will never be stored in plaintext.

## Final delivery UI

The unauthenticated application uses login-first authentication pages. Authenticated
users receive a collapsible Streamlit sidebar with Home, Resume Builder,
Cover Letter Builder, My Profile, Settings and Logout.

Each builder is independent and uses the existing SQLite document tables with the
authenticated user's ID.

The unauthenticated entry point is a login-first SaaS-style interface. Authenticated
pages use a branded application header and collapsible sidebar. The Home page
displays workspace metrics (saved resumes, saved cover letters, and profile
completion). New drafts in the Resume and Cover Letter builders automatically
pre-fill contact details from `user_profiles` and the authenticated session.
Settings exposes only account and session information supported by the current
application.
