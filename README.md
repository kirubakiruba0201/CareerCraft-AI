# CareerCraft AI

CareerCraft AI is a Python and Streamlit web application for creating, refining, saving, and exporting tailored resumes and cover letters with Google Gemini AI assistance.

## Key Features

- **User Authentication & Isolation:** Registration, login, and logout with `bcrypt` password hashing and per-user SQLite data isolation (`users`, `user_profiles`, `resumes`, `cover_letters`).
- **Workspace Dashboard:** Home view summarizing saved resumes, saved cover letters, and profile completion with quick-launch cards.
- **Profile Management & Auto-Fill:** Store contact details (phone, location, LinkedIn, portfolio) once in **My Profile** and automatically pre-fill new resumes and cover letters.
- **Resume Builder:**
  - Dynamic table editors (`st.data_editor`) for Education (with optional CGPA/Grade), Work Experience (optional for fresh graduates), and Projects.
  - Three distinct resume templates (**Modern**, **Professional**, **Compact**) with vertical formatting and matching live preview, PDF, and Word exports.
  - Categorized and deduplicated skills (**Technical Skills**, **Tools**, **Soft Skills**).
  - Non-destructive Gemini AI suggestions: review, edit, accept, or reject generated summary, experience, project, and skill suggestions without silently overwriting your draft.
- **Cover Letter Builder:**
  - Role- and company-targeted cover letter drafting with editable subject, paragraphs, and closing.
  - Non-destructive Gemini AI draft suggestions alongside your current text.
- **PDF & Word Exports:**
  - Export validated resumes and cover letters to **PDF** (`reportlab`) and **Word (.docx)** (`python-docx`).
  - Embedded `NotoSans.ttf` ensures Unicode support (including accented Latin characters and the Indian Rupee symbol `₹`).

## Technologies Used

- **Frontend / UI:** Python 3.13, Streamlit
- **AI Integration:** Google Gemini API (`google-genai`)
- **Database:** SQLite3 (parameterized queries, per-user isolation)
- **Authentication:** `bcrypt` password hashing
- **Document Export:** `reportlab` (PDF), `python-docx` (Word)
- **Configuration & Testing:** `python-dotenv`, `pytest`, `streamlit.testing.v1.AppTest`

## Architecture Overview

The application separates UI pages, business/AI services, database access, prompt templates, and document exporters:

```text
CareerCraft AI/
├── app.py                     # Streamlit entry point, sidebar navigation, Home dashboard
├── authentication/            # bcrypt hashing, validation, login/logout session state
├── config/                    # Environment configuration (.env loading)
├── database/                  # SQLite connection, schema initialization, parameterized CRUD
├── documentation/             # Architecture, database schema, and Gemini integration docs
├── exports/                   # ReportLab PDF and python-docx Word exporters
├── modules/                   # Streamlit UI pages (auth, builders, profile, settings)
├── prompts/                   # Reusable Gemini prompt builders
├── services/                  # Gemini API client, document normalization & validation
├── templates/                 # Resume template definitions (Modern, Professional, Compact)
├── tests/                     # Pytest suite (auth, DB, CRUD, Gemini mocks, exports, AppTest)
├── assets/                    # CSS styling and Noto Sans font
├── .streamlit/config.toml       # Streamlit theme configuration
├── .env.example               # Environment variable template
└── requirements.txt           # Python dependencies
```

Additional technical documentation:
- [Architecture Overview](documentation/architecture.md)
- [Database Schema](documentation/database_schema.md)
- [Gemini Integration](documentation/gemini_integration.md)

## Installation Instructions (Windows)

```powershell
git clone <your-repository-url>
cd "CareerCraft AI"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Environment Configuration

Copy the environment template and add your Gemini API key:

```powershell
Copy-Item .env.example .env
```

Edit `.env` and replace `your_gemini_api_key_here` with your own key from Google AI Studio:

```env
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-3.5-flash-lite
APP_ENV=development
```

> **Security note:** Never commit `.env`, `.streamlit/secrets.toml`, or `careercraft.db` to version control. All three are excluded in `.gitignore`.

## How to Run the Application

```powershell
.\.venv\Scripts\Activate.ps1
streamlit run app.py
```

Then open the local URL printed by Streamlit (typically `http://localhost:8501`) in your browser.

## Testing Instructions

The test suite uses isolated temporary SQLite databases and mocked Gemini responses, so it never modifies `careercraft.db` or requires live API calls:

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

## Screenshots

> Add screenshots of your running application to `docs/screenshots/` (or `assets/screenshots/`) before publishing, or capture them after launching `streamlit run app.py`.

- **Login & Workspace Home:** `![Workspace Home](assets/screenshots/home.png)` *(placeholder)*
- **Resume Builder (Modern / Professional / Compact):** `![Resume Builder](assets/screenshots/resume_builder.png)` *(placeholder)*
- **Cover Letter Builder:** `![Cover Letter Builder](assets/screenshots/cover_letter_builder.png)` *(placeholder)*
