from html import escape
from io import BytesIO
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import HRFlowable, KeepTogether, Paragraph, SimpleDocTemplate, Spacer

from services.document_service import (
    categorize_skills,
    resume_bullet_lines,
    resume_display_summary,
)
from templates.resume_templates import get_template


PDF_FONT_NAME = "CareerCraftNotoSans"
PDF_BOLD_FONT_NAME = f"{PDF_FONT_NAME}-Bold"
_PDF_FONT_PATH = Path(__file__).resolve().parent.parent / "assets" / "NotoSans.ttf"
pdfmetrics.registerFont(TTFont(PDF_FONT_NAME, str(_PDF_FONT_PATH)))
pdfmetrics.registerFont(TTFont(PDF_BOLD_FONT_NAME, str(_PDF_FONT_PATH)))
pdfmetrics.registerFontFamily(
    PDF_FONT_NAME,
    normal=PDF_FONT_NAME,
    bold=PDF_BOLD_FONT_NAME,
    italic=PDF_FONT_NAME,
    boldItalic=PDF_BOLD_FONT_NAME,
)


def _paragraph(value, style):
    escaped = escape(str(value), quote=False)
    return Paragraph(escaped.replace("\n", "<br/>"), style)


def _format_gpa(value):
    gpa = str(value or "").strip()
    if not gpa:
        return ""
    lowered = gpa.casefold()
    if lowered.startswith(("cgpa", "gpa", "grade", "percentage", "score")):
        return gpa
    return f"CGPA: {gpa}"


def _section_header(title, heading_style, rule_color, space_after=4):
    return [
        _paragraph(title, heading_style),
        HRFlowable(
            width="100%",
            thickness=0.8,
            color=rule_color,
            spaceBefore=0,
            spaceAfter=space_after,
        ),
    ]


def resume_to_pdf(resume, template_name="Professional"):
    buffer = BytesIO()
    template = get_template(template_name)
    accent = colors.HexColor(template["accent"])
    text_color = colors.HexColor(template.get("text", "#1e293b"))
    muted_color = colors.HexColor(template.get("muted", "#475569"))

    layout = template["layout"]
    if layout == "modern":
        margins = (0.48, 0.48)
        body_size, body_leading = 9.5, 13.0
        header_align = TA_LEFT
        rule_color = colors.HexColor("#c7d2fe")
        entry_gap = 5
    elif layout == "classic":
        margins = (0.72, 0.72)
        body_size, body_leading = 10.0, 14.0
        header_align = TA_CENTER
        rule_color = colors.HexColor("#111827")
        entry_gap = 6
    else:
        margins = (0.38, 0.38)
        body_size, body_leading = 8.8, 11.4
        header_align = TA_LEFT
        rule_color = colors.HexColor("#cbd5e1")
        entry_gap = 3

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=margins[1] * inch,
        leftMargin=margins[0] * inch,
        topMargin=(0.42 if layout == "modern" else (0.6 if layout == "classic" else 0.34)) * inch,
        bottomMargin=(0.42 if layout == "modern" else (0.6 if layout == "classic" else 0.34)) * inch,
        title=resume.get("title", "Resume"),
    )
    styles = getSampleStyleSheet()
    name_style = ParagraphStyle(
        "name",
        parent=styles["Title"],
        textColor=accent,
        fontName=PDF_BOLD_FONT_NAME,
        fontSize=20 if layout == "modern" else (19 if layout == "classic" else 16),
        leading=24 if layout == "modern" else (22 if layout == "classic" else 19),
        alignment=header_align,
        spaceAfter=3,
    )
    role_header_style = ParagraphStyle(
        "roleHeader",
        parent=styles["BodyText"],
        textColor=muted_color,
        fontName=PDF_BOLD_FONT_NAME,
        fontSize=body_size + 1,
        leading=body_leading + 1,
        alignment=header_align,
        spaceAfter=3,
    )
    heading_style = ParagraphStyle(
        "section",
        parent=styles["Heading2"],
        textColor=accent,
        fontName=PDF_BOLD_FONT_NAME,
        fontSize=10.5 if layout != "one_column_compact" else 9.2,
        leading=13.5 if layout != "one_column_compact" else 11.5,
        spaceBefore=10 if layout == "modern" else (11 if layout == "classic" else 6),
        spaceAfter=2,
        keepWithNext=True,
    )
    body_style = ParagraphStyle(
        "body",
        parent=styles["BodyText"],
        textColor=text_color,
        fontName=PDF_FONT_NAME,
        fontSize=body_size,
        leading=body_leading,
        splitLongWords=1,
    )
    contact_style = ParagraphStyle(
        "contact",
        parent=body_style,
        textColor=muted_color,
        fontSize=max(body_size - 0.6, 8.2),
        alignment=header_align,
        wordWrap="CJK",
        spaceAfter=4,
    )
    entry_primary_style = ParagraphStyle(
        "entryPrimary",
        parent=body_style,
        fontName=PDF_BOLD_FONT_NAME,
        spaceAfter=1,
        keepWithNext=True,
    )
    entry_subtitle_style = ParagraphStyle(
        "entrySubtitle",
        parent=body_style,
        textColor=muted_color,
        spaceAfter=2,
    )
    skill_label_style = ParagraphStyle(
        "skillLabel",
        parent=body_style,
        fontName=PDF_BOLD_FONT_NAME,
        fontSize=max(body_size - 0.4, 8.4),
        spaceBefore=3,
        spaceAfter=1,
        keepWithNext=True,
    )
    bullet_style = ParagraphStyle(
        "bullet",
        parent=body_style,
        leftIndent=12,
        firstLineIndent=-9,
        bulletIndent=0,
        bulletFontName=PDF_FONT_NAME,
        bulletFontSize=body_size,
        spaceAfter=2 if layout != "one_column_compact" else 1,
    )

    personal = resume.get("personal", {})
    story = [
        _paragraph(personal.get("full_name", "Professional Resume"), name_style),
    ]
    job_title = str(personal.get("job_title", "") or "").strip()
    if job_title:
        story.append(_paragraph(job_title, role_header_style))

    contact = "  •  ".join(
        str(personal.get(key, "")).strip()
        for key in ("email", "phone", "location", "linkedin", "portfolio")
        if str(personal.get(key, "")).strip()
    )
    if contact:
        story.append(_paragraph(contact, contact_style))
    story.append(
        HRFlowable(
            width="100%",
            thickness=1.2 if layout != "one_column_compact" else 0.9,
            color=accent,
            spaceBefore=2,
            spaceAfter=6 if layout != "one_column_compact" else 4,
        )
    )

    summary = resume_display_summary(resume.get("professional_summary", ""))
    if summary:
        story.append(
            KeepTogether(
                _section_header("PROFESSIONAL SUMMARY", heading_style, rule_color)
                + [_paragraph(summary, body_style)]
            )
        )

    education = resume.get("education", [])
    edu_items = [
        item
        for item in education
        if any(
            str(item.get(key, "") or "").strip()
            for key in ("degree", "institution", "year", "gpa", "cgpa", "grade")
        )
    ]
    if edu_items:
        edu_header = _section_header("EDUCATION", heading_style, rule_color)
        for idx, item in enumerate(edu_items):
            block = []
            degree = str(item.get("degree", "") or "").strip()
            institution = str(item.get("institution", "") or "").strip()
            year = str(item.get("year", "") or "").strip()
            gpa = _format_gpa(item.get("gpa") or item.get("cgpa") or item.get("grade"))
            if degree:
                block.append(_paragraph(degree, entry_primary_style))
            if institution:
                block.append(_paragraph(institution, body_style))
            if year:
                block.append(_paragraph(year, entry_subtitle_style))
            if gpa:
                block.append(_paragraph(gpa, entry_subtitle_style))
            if idx < len(edu_items) - 1:
                block.append(Spacer(1, entry_gap))
            if idx == 0:
                story.append(KeepTogether(edu_header + block))
            else:
                story.append(KeepTogether(block))

    experience = resume.get("experience", [])
    exp_items = [
        item
        for item in experience
        if str(item.get("role", "") or "").strip()
        or str(item.get("company", "") or "").strip()
        or str(item.get("dates", "") or "").strip()
        or resume_bullet_lines(item.get("details", []))
    ]
    if exp_items:
        exp_header = _section_header("WORK EXPERIENCE", heading_style, rule_color)
        for idx, item in enumerate(exp_items):
            block = []
            role = str(item.get("role", "") or "").strip()
            company = str(item.get("company", "") or "").strip()
            dates = str(item.get("dates", "") or "").strip()
            if role:
                block.append(_paragraph(role, entry_primary_style))
            subtitle = " | ".join(part for part in (company, dates) if part)
            if subtitle:
                block.append(_paragraph(subtitle, entry_subtitle_style))
            for detail in resume_bullet_lines(item.get("details", [])):
                block.append(
                    Paragraph(
                        escape(detail, quote=False),
                        bullet_style,
                        bulletText="•",
                    )
                )
            if idx < len(exp_items) - 1:
                block.append(Spacer(1, entry_gap))
            if idx == 0:
                story.append(KeepTogether(exp_header + block))
            else:
                story.append(KeepTogether(block))

    skills = categorize_skills(resume.get("skills", {}))
    skill_sections = [
        ("TECHNICAL SKILLS", skills["technical"]),
        ("TOOLS", skills["tools"]),
        ("SOFT SKILLS", skills["soft"]),
    ]
    non_empty_skills = [(label, values) for label, values in skill_sections if values]
    if non_empty_skills:
        skills_header = _section_header("SKILLS", heading_style, rule_color)
        for idx, (label, values) in enumerate(non_empty_skills):
            block = [_paragraph(label, skill_label_style)]
            for value in values:
                block.append(
                    Paragraph(
                        escape(value, quote=False),
                        bullet_style,
                        bulletText="•",
                    )
                )
            if idx == 0:
                story.append(KeepTogether(skills_header + block))
            else:
                story.append(KeepTogether(block))

    projects = resume.get("projects", [])
    proj_items = [
        item
        for item in projects
        if str(item.get("name", "") or "").strip()
        or str(item.get("technologies", "") or "").strip()
        or resume_bullet_lines(item.get("description", ""))
    ]
    if proj_items:
        proj_header = _section_header("PROJECTS", heading_style, rule_color)
        for idx, item in enumerate(proj_items):
            block = []
            name = str(item.get("name", "") or "").strip()
            technologies = str(item.get("technologies", "") or "").strip()
            if name:
                block.append(_paragraph(name, entry_primary_style))
            if technologies:
                block.append(_paragraph(technologies, entry_subtitle_style))
            for description in resume_bullet_lines(item.get("description", "")):
                block.append(
                    Paragraph(
                        escape(description, quote=False),
                        bullet_style,
                        bulletText="•",
                    )
                )
            if idx < len(proj_items) - 1:
                block.append(Spacer(1, entry_gap))
            if idx == 0:
                story.append(KeepTogether(proj_header + block))
            else:
                story.append(KeepTogether(block))

    certifications = resume_bullet_lines(resume.get("certifications", []))
    if certifications:
        cert_header = _section_header("CERTIFICATIONS", heading_style, rule_color)
        cert_bullets = [
            Paragraph(
                escape(certification, quote=False),
                bullet_style,
                bulletText="•",
            )
            for certification in certifications
        ]
        story.append(KeepTogether(cert_header + cert_bullets[:1]))
        story.extend(cert_bullets[1:])

    document.build(story)
    return buffer.getvalue()


def cover_letter_to_pdf(letter):
    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=0.75 * inch,
        leftMargin=0.75 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
        title=letter.get("title", "Cover Letter"),
    )
    styles = getSampleStyleSheet()
    name_style = ParagraphStyle(
        "letterName",
        parent=styles["Title"],
        textColor=colors.HexColor("#172554"),
        fontName=PDF_BOLD_FONT_NAME,
        fontSize=16,
    )
    body_style = ParagraphStyle(
        "letterBody",
        parent=styles["BodyText"],
        fontName=PDF_FONT_NAME,
        fontSize=10,
        leading=15,
        spaceAfter=10,
    )

    applicant = letter.get("applicant", {})
    target = letter.get("target_job", {})
    story = [_paragraph(applicant.get("full_name", ""), name_style)]

    contact = " | ".join(
        str(applicant.get(key, "")).strip()
        for key in ("email", "phone", "location")
        if applicant.get(key, "").strip()
    )
    if contact:
        story.append(_paragraph(contact, body_style))

    story.append(Spacer(1, 12))
    if target.get("company"):
        story.append(_paragraph(target["company"], body_style))
    subject = letter.get("subject", "")
    if subject:
        subject_style = ParagraphStyle(
            "letterSubject",
            parent=body_style,
            fontName=PDF_BOLD_FONT_NAME,
        )
        story.append(_paragraph(subject, subject_style))
        story.append(Spacer(1, 6))

    for paragraph in letter.get("body_paragraphs", []):
        story.append(_paragraph(paragraph, body_style))

    closing = letter.get("closing", "")
    if closing:
        story.append(_paragraph(closing, body_style))
    if applicant.get("full_name"):
        story.append(Spacer(1, 8))
        story.append(_paragraph(applicant["full_name"], body_style))

    document.build(story)
    return buffer.getvalue()
