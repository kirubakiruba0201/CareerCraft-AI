import re
from docx import Document
from io import BytesIO

from exports.pdf_export import (
    PDF_BOLD_FONT_NAME,
    PDF_FONT_NAME,
    cover_letter_to_pdf,
    resume_to_pdf,
)
from exports.word_export import (
    cover_letter_to_docx,
    resume_to_docx,
)
import exports.pdf_export as pdf_export


def sample_resume():
    return {
        "personal": {
            "full_name": "Maya Kumar",
            "job_title": "Python Developer",
            "email": "maya@example.com",
            "phone": "555-0100",
            "location": "New York",
            "linkedin": "linkedin.example/maya",
            "portfolio": "maya.example",
        },
        "professional_summary": "Recent computer science graduate.",
        "education": [
            {
                "degree": "BSc Computer Science",
                "institution": "Example University",
                "year": "2025",
            }
        ],
        "experience": [],
        "skills": {
            "technical": ["Python", "SQL"],
            "tools": ["Git"],
            "soft": ["Communication"],
        },
        "projects": [
            {
                "name": "CareerCraft AI",
                "technologies": "Python, Streamlit",
                "description": "Resume generation application.",
            }
        ],
        "certifications": ["Python Fundamentals"],
    }


def sample_cover_letter():
    return {
        "applicant": {
            "full_name": "Maya Kumar",
            "email": "maya@example.com",
            "phone": "555-0100",
            "location": "New York",
        },
        "target_job": {
            "title": "Python Developer",
            "company": "Example Company",
            "description": "Python and SQL experience.",
        },
        "skills_experience": "Python and SQL project experience.",
        "subject": "Application for Python Developer",
        "body_paragraphs": [
            "I am writing to apply for the Python Developer role.",
            "My projects demonstrate practical Python and SQL experience.",
        ],
        "closing": "Sincerely",
    }


def _flatten_story(items):
    flattened = []
    for item in items:
        if hasattr(item, "_content"):
            flattened.extend(_flatten_story(item._content))
        else:
            flattened.append(item)
    return flattened


def capture_resume_pdf_story(monkeypatch, resume, template_name="Professional"):
    captured = []

    class CaptureDocument:
        def __init__(self, *args, **kwargs):
            pass

        def build(self, story):
            captured.extend(_flatten_story(story))

    with monkeypatch.context() as patch:
        patch.setattr(pdf_export, "SimpleDocTemplate", CaptureDocument)
        resume_to_pdf(resume, template_name)
    return captured


def test_resume_pdf_and_word_exports_for_fresh_graduate():
    resume = sample_resume()

    pdf_bytes = resume_to_pdf(resume, "Modern")
    docx_bytes = resume_to_docx(resume, "Modern")

    assert pdf_bytes.startswith(b"%PDF")
    assert len(docx_bytes) > 100

    document = Document(BytesIO(docx_bytes))
    text = "\n".join(paragraph.text for paragraph in document.paragraphs)
    assert "Maya Kumar" in text
    assert "CareerCraft AI" in text
    assert "Python" in text


def test_cover_letter_pdf_and_word_exports():
    letter = sample_cover_letter()

    pdf_bytes = cover_letter_to_pdf(letter)
    docx_bytes = cover_letter_to_docx(letter)

    assert pdf_bytes.startswith(b"%PDF")
    assert len(docx_bytes) > 100

    document = Document(BytesIO(docx_bytes))
    text = "\n".join(paragraph.text for paragraph in document.paragraphs)
    assert "Maya Kumar" in text
    assert "Python Developer" in text


def test_long_resume_exports_finish_with_content():
    resume = sample_resume()
    resume["professional_summary"] = "Graduate summary. " * 100
    resume["experience"] = [
        {
            "role": "Intern",
            "company": "Example",
            "dates": "2025",
            "details": ["Completed a long project." * 30],
        }
    ]
    resume["projects"] = [
        {
            "name": "Long Project",
            "technologies": "Python",
            "description": "Detailed project description. " * 100,
        }
    ]

    pdf_bytes = resume_to_pdf(resume, "Compact")
    docx_bytes = resume_to_docx(resume, "Compact")

    assert pdf_bytes.startswith(b"%PDF")
    assert len(pdf_bytes) > 1000
    assert len(docx_bytes) > 1000


def test_unicode_font_renders_accented_latin_and_rupee_in_pdf_and_docx():
    resume = sample_resume()
    resume["personal"]["full_name"] = "José Álvarez"
    resume["professional_summary"] = "Managed a ₹25,000 budget."

    pdf_bytes = resume_to_pdf(resume, "Modern")
    font = pdf_export.pdfmetrics.getFont(PDF_FONT_NAME)
    missing_glyph = font.face.charToGlyph[ord("?")]
    for codepoint in (0x00E9, 0x00C1, 0x20B9):
        glyph = font.face.charToGlyph.get(codepoint)
        assert glyph is not None
        assert glyph != missing_glyph
    assert b"/FontFile2" in pdf_bytes

    docx = Document(BytesIO(resume_to_docx(resume, "Modern")))
    text = "\n".join(paragraph.text for paragraph in docx.paragraphs)
    assert "José Álvarez" in text
    assert "₹25,000" in text
    assert all(
        run.font.name == "Noto Sans"
        for paragraph in docx.paragraphs
        for run in paragraph.runs
        if run.text
    )

    letter = sample_cover_letter()
    letter["applicant"]["full_name"] = "José Álvarez"
    letter["body_paragraphs"] = ["Application budget: ₹25,000."]
    cover_pdf = cover_letter_to_pdf(letter)
    assert b"/FontFile2" in cover_pdf
    cover_docx = Document(BytesIO(cover_letter_to_docx(letter)))
    cover_text = "\n".join(paragraph.text for paragraph in cover_docx.paragraphs)
    assert "José Álvarez" in cover_text
    assert "₹25,000" in cover_text


def test_long_resume_pdf_has_multiple_pages():
    resume = sample_resume()
    resume["professional_summary"] = "Long content. " * 500

    for template in ("Modern", "Professional", "Compact"):
        pdf_bytes = resume_to_pdf(resume, template)
        assert len(re.findall(rb"/Type\s*/Page(?!s)\b", pdf_bytes)) > 1


def test_resume_templates_have_distinct_docx_layouts():
    resume = sample_resume()

    modern = Document(BytesIO(resume_to_docx(resume, "Modern")))
    professional = Document(BytesIO(resume_to_docx(resume, "Professional")))
    compact = Document(BytesIO(resume_to_docx(resume, "Compact")))

    assert len(modern.tables) == 0
    assert len(professional.tables) == 0
    assert len(compact.tables) == 0

    assert modern.sections[0].left_margin != professional.sections[0].left_margin
    assert compact.sections[0].top_margin < professional.sections[0].top_margin
    assert modern.paragraphs[0].alignment != professional.paragraphs[0].alignment


def test_resume_templates_have_distinct_pdf_layouts():
    resume = sample_resume()

    modern = resume_to_pdf(resume, "Modern")
    professional = resume_to_pdf(resume, "Professional")
    compact = resume_to_pdf(resume, "Compact")

    assert modern.startswith(b"%PDF")
    assert professional.startswith(b"%PDF")
    assert compact.startswith(b"%PDF")
    assert len({modern, professional, compact}) == 3


def test_resume_pdf_includes_all_education_and_project_content(monkeypatch):
    resume = sample_resume()
    resume["education"][0]["gpa"] = "8.69"
    resume["education"].append(
        {
            "degree": "MSc Data Science",
            "institution": "Second University",
            "year": "2026",
        }
    )
    resume["projects"].append(
        {
            "name": "Analytics Dashboard",
            "technologies": "Python, Plotly",
            "description": "A second project with its complete description.",
        }
    )

    story = capture_resume_pdf_story(monkeypatch, resume)
    paragraphs = [item for item in story if hasattr(item, "getPlainText")]
    text = [item.getPlainText() for item in paragraphs]

    assert "BSc Computer Science" in text
    assert "Example University" in text
    assert "2025" in text
    assert "CGPA: 8.69" in text
    assert "MSc Data Science" in text
    assert "Second University" in text
    assert "2026" in text
    assert "BSc Computer Science | Example University | 2025" not in text
    assert "Institution (Year)" not in text
    assert "CareerCraft AI" in text
    assert "Python, Streamlit" in text
    assert "Resume generation application." in text
    assert "Analytics Dashboard" in text
    assert "Python, Plotly" in text
    assert "A second project with its complete description." in text


def test_resume_pdf_formats_skills_and_certifications_as_clean_bullets(monkeypatch):
    resume = sample_resume()
    resume["skills"] = {
        "technical": ["Python - SQL", "- Git", "front-end"],
        "tools": ["Docker"],
        "soft": ["Communication"],
    }
    resume["certifications"] = ["• AWS Certified", "- Google UX Certificate"]

    story = capture_resume_pdf_story(monkeypatch, resume)
    paragraphs = [item for item in story if hasattr(item, "getPlainText")]
    text = [item.getPlainText() for item in paragraphs]
    bullets = [item for item in paragraphs if item.bulletText == "•"]

    assert all(label in text for label in ("TECHNICAL SKILLS", "TOOLS", "SOFT SKILLS"))
    assert all(
        skill in text
        for skill in (
            "Python",
            "SQL",
            "Git",
            "front-end",
            "Docker",
            "Communication",
        )
    )
    assert "Python - SQL" not in text
    assert "AWS Certified" in text
    assert "Google UX Certificate" in text
    assert len(bullets) == 9


def test_resume_pdf_wraps_long_contact_urls_without_losing_unicode(monkeypatch):
    resume = sample_resume()
    resume["personal"]["linkedin"] = (
        "https://linkedin.com/in/" + ("longprofile" * 18)
    )
    resume["personal"]["full_name"] = "José Álvarez"
    resume["professional_summary"] = "Experience in India: ₹25,000 budget."

    pdf_bytes = resume_to_pdf(resume)
    story = capture_resume_pdf_story(monkeypatch, resume)
    contact = next(
        item
        for item in story
        if hasattr(item, "getPlainText")
        and "linkedin.com/in/" in item.getPlainText()
    )
    _, wrapped_height = contact.wrap(180, 10000)

    assert pdf_bytes.startswith(b"%PDF")
    assert b"/FontFile2" in pdf_bytes
    assert len(re.findall(rb"/Type\s*/Page(?!s)\b", pdf_bytes)) >= 1
    assert wrapped_height > contact.style.leading


def test_all_templates_keep_resume_content_and_section_formatting_consistent(
    monkeypatch,
):
    resume = sample_resume()
    resume["professional_summary"] = (
        "2. Professional summary\n"
        "Built reliable products for global customers."
    )
    resume["experience"] = [
        {
            "role": "Junior Software Developer",
            "company": "TechNova Solutions",
            "dates": "January 2025 – Present",
            "details": [
                "Built a secure API.",
                "1. Improved response times by 30%.",
            ],
        }
    ]
    resume["projects"] = [
        {
            "name": "Hiring Platform",
            "technologies": "Python, React",
            "description": "Designed the workflow.\nAdded accessible forms.",
        },
        {
            "name": "Resume Parser",
            "technologies": "FastAPI",
            "description": "2. Parsed structured resumes.",
        },
    ]
    templates = ("Modern", "Professional", "Compact")
    pdf_text_by_template = []
    docx_text_by_template = []

    for template in templates:
        pdf_bytes = resume_to_pdf(resume, template)
        assert pdf_bytes.startswith(b"%PDF")
        story = capture_resume_pdf_story(monkeypatch, resume, template)
        paragraphs = [item for item in story if hasattr(item, "getPlainText")]
        pdf_text = [item.getPlainText() for item in paragraphs]
        pdf_bullets = {
            item.getPlainText()
            for item in paragraphs
            if item.bulletText == "•"
        }
        pdf_text_by_template.append(pdf_text)

        docx = Document(BytesIO(resume_to_docx(resume, template)))
        docx_text = [
            paragraph.text
            for paragraph in docx.paragraphs
            if paragraph.text
        ]
        docx_text.extend(
            cell.text
            for table in docx.tables
            for row in table.rows
            for cell in row.cells
            if cell.text
        )
        docx_text_by_template.append(sorted(docx_text))

        assert "Built reliable products for global customers." in pdf_text
        assert "2. Professional summary" not in pdf_text
        assert "Junior Software Developer" in pdf_text
        assert "TechNova Solutions | January 2025 – Present" in pdf_text
        assert "1. Improved response times by 30%." in pdf_text
        assert " | - " not in "\n".join(pdf_text)
        assert pdf_text[
            pdf_text.index("Junior Software Developer") + 1
        ] == "TechNova Solutions | January 2025 – Present"
        assert "Hiring Platform" in pdf_text
        assert "Python, React" in pdf_text
        assert "Designed the workflow." in pdf_text
        assert "Added accessible forms." in pdf_text
        assert "Resume Parser" in pdf_text
        assert "FastAPI" in pdf_text
        assert "2. Parsed structured resumes." in pdf_text
        assert {
            "Built a secure API.",
            "1. Improved response times by 30%.",
            "Designed the workflow.",
            "Added accessible forms.",
            "2. Parsed structured resumes.",
        }.issubset(pdf_bullets)

        paragraphs = docx.paragraphs
        paragraph_text = [paragraph.text for paragraph in paragraphs]
        assert "Built reliable products for global customers." in paragraph_text
        assert "2. Professional summary" not in paragraph_text
        assert "Junior Software Developer" in paragraph_text
        assert "TechNova Solutions | January 2025 – Present" in paragraph_text
        assert "1. Improved response times by 30%." in paragraph_text
        assert "Hiring Platform" in paragraph_text
        assert "Python, React" in paragraph_text
        assert "Designed the workflow." in paragraph_text
        assert "Added accessible forms." in paragraph_text
        assert "Resume Parser" in paragraph_text
        assert "FastAPI" in paragraph_text
        assert "2. Parsed structured resumes." in paragraph_text
        for description in (
            "Built a secure API.",
            "1. Improved response times by 30%.",
            "Designed the workflow.",
            "Added accessible forms.",
            "2. Parsed structured resumes.",
        ):
            matching = [
                paragraph
                for paragraph in paragraphs
                if paragraph.text == description
            ]
            assert len(matching) == 1
            assert matching[0].style.name == "List Bullet"

    assert pdf_text_by_template[0] == pdf_text_by_template[1]
    assert pdf_text_by_template[1] == pdf_text_by_template[2]
    assert docx_text_by_template[0] == docx_text_by_template[1]
    assert docx_text_by_template[1] == docx_text_by_template[2]


def test_cover_letter_pdf_subject_uses_bold_style(monkeypatch):
    captured = []

    class FakeDocument:
        def __init__(self, *args, **kwargs):
            pass

        def build(self, story):
            pass

    def capture_paragraph(value, style):
        captured.append((value, style))
        return value

    monkeypatch.setattr(pdf_export, "SimpleDocTemplate", FakeDocument)
    monkeypatch.setattr(pdf_export, "_paragraph", capture_paragraph)

    pdf_export.cover_letter_to_pdf(
        {
            "applicant": {"full_name": "Maya", "email": "", "phone": "", "location": ""},
            "target_job": {"company": "Example"},
            "subject": "Application for Python Developer",
            "body_paragraphs": ["Body"],
            "closing": "Sincerely",
        }
    )

    subject_entries = [
        (value, style)
        for value, style in captured
        if value == "Application for Python Developer"
    ]
    assert len(subject_entries) == 1
    assert subject_entries[0][1].fontName == PDF_BOLD_FONT_NAME
