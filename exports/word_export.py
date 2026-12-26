from io import BytesIO

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor

from services.document_service import (
    categorize_skills,
    resume_bullet_lines,
    resume_display_summary,
)
from templates.resume_templates import get_template


DOCX_FONT_NAME = "Noto Sans"


def _apply_unicode_font(document, default_font=DOCX_FONT_NAME, preserve_fonts=()):
    for style_name in ("Normal", "Title", "Heading 1", "Heading 2", "Heading 3"):
        document.styles[style_name].font.name = default_font

    for paragraph in document.paragraphs:
        for run in paragraph.runs:
            if run.font.name not in preserve_fonts:
                run.font.name = default_font


def _add_bottom_border(paragraph, color_hex="CBD5E1", size="6"):
    p_pr = paragraph._p.get_or_add_pPr()
    p_bdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), size)
    bottom.set(qn("w:space"), "3")
    bottom.set(qn("w:color"), color_hex.lstrip("#"))
    p_bdr.append(bottom)
    p_pr.append(p_bdr)


def _format_gpa(value):
    gpa = str(value or "").strip()
    if not gpa:
        return ""
    lowered = gpa.casefold()
    if lowered.startswith(("cgpa", "gpa", "grade", "percentage", "score")):
        return gpa
    return f"CGPA: {gpa}"


def _add_section_heading(document, title, accent, border_hex, layout):
    paragraph = document.add_paragraph()
    paragraph.paragraph_format.keep_with_next = True
    paragraph.paragraph_format.space_before = Pt(
        10 if layout == "modern" else (11 if layout == "classic" else 6)
    )
    paragraph.paragraph_format.space_after = Pt(4 if layout != "one_column_compact" else 2)
    run = paragraph.add_run(title)
    run.bold = True
    run.font.color.rgb = accent
    run.font.size = Pt(10.5 if layout != "one_column_compact" else 9.5)
    if layout == "classic":
        run.font.name = "Cambria"
    _add_bottom_border(paragraph, color_hex=border_hex, size="6")
    return paragraph


def _accent_rgb(template_name):
    template = get_template(template_name)
    value = template["accent"].lstrip("#")
    return RGBColor(
        int(value[0:2], 16),
        int(value[2:4], 16),
        int(value[4:6], 16),
    )


def resume_to_docx(resume, template_name="Professional"):
    document = Document()
    template = get_template(template_name)
    accent = _accent_rgb(template_name)
    layout = template["layout"]

    if layout == "modern":
        border_hex = "C7D2FE"
        body_pt = 9.5
        margin_pts = (36, 36, 32, 32)
        header_align = WD_ALIGN_PARAGRAPH.LEFT
        muted_rgb = RGBColor(71, 85, 105)
    elif layout == "classic":
        border_hex = "111827"
        body_pt = 10.0
        margin_pts = (54, 54, 48, 48)
        header_align = WD_ALIGN_PARAGRAPH.CENTER
        muted_rgb = RGBColor(55, 65, 81)
    else:
        border_hex = "CBD5E1"
        body_pt = 9.0
        margin_pts = (28, 28, 24, 24)
        header_align = WD_ALIGN_PARAGRAPH.LEFT
        muted_rgb = RGBColor(71, 85, 105)

    for section in document.sections:
        section.left_margin = Pt(margin_pts[0])
        section.right_margin = Pt(margin_pts[1])
        section.top_margin = Pt(margin_pts[2])
        section.bottom_margin = Pt(margin_pts[3])

    personal = resume.get("personal", {})
    heading = document.add_heading(
        personal.get("full_name", "Professional Resume"),
        level=0,
    )
    heading.alignment = header_align
    heading.paragraph_format.space_after = Pt(2)
    for run in heading.runs:
        run.font.color.rgb = accent
        if layout == "modern":
            run.font.size = Pt(20)
        elif layout == "classic":
            run.font.name = "Cambria"
            run.font.size = Pt(18)
        else:
            run.font.size = Pt(15)

    job_title = str(personal.get("job_title", "") or "").strip()
    if job_title:
        title_p = document.add_paragraph()
        title_p.alignment = header_align
        title_p.paragraph_format.space_before = Pt(0)
        title_p.paragraph_format.space_after = Pt(2)
        title_run = title_p.add_run(job_title)
        title_run.bold = True
        title_run.font.size = Pt(body_pt + 0.5)
        title_run.font.color.rgb = muted_rgb

    contact = "  •  ".join(
        str(personal.get(key, "")).strip()
        for key in ("email", "phone", "location", "linkedin", "portfolio")
        if str(personal.get(key, "")).strip()
    )
    contact_p = document.add_paragraph()
    contact_p.alignment = header_align
    contact_p.paragraph_format.space_before = Pt(0)
    contact_p.paragraph_format.space_after = Pt(6 if layout != "one_column_compact" else 3)
    if contact:
        c_run = contact_p.add_run(contact)
        c_run.font.size = Pt(max(body_pt - 0.5, 8.5))
        c_run.font.color.rgb = muted_rgb
    _add_bottom_border(contact_p, color_hex=template["accent"], size="10")

    summary = resume_display_summary(resume.get("professional_summary", ""))
    if summary:
        _add_section_heading(document, "PROFESSIONAL SUMMARY", accent, border_hex, layout)
        p = document.add_paragraph(summary)
        p.paragraph_format.space_after = Pt(4 if layout != "one_column_compact" else 2)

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
        _add_section_heading(document, "EDUCATION", accent, border_hex, layout)
        for item in edu_items:
            degree = str(item.get("degree", "") or "").strip()
            institution = str(item.get("institution", "") or "").strip()
            year = str(item.get("year", "") or "").strip()
            gpa = _format_gpa(item.get("gpa") or item.get("cgpa") or item.get("grade"))
            if degree:
                p = document.add_paragraph()
                p.paragraph_format.keep_with_next = True
                p.paragraph_format.space_before = Pt(2)
                p.paragraph_format.space_after = Pt(1)
                r = p.add_run(degree)
                r.bold = True
            if institution:
                p = document.add_paragraph(institution)
                p.paragraph_format.space_after = Pt(1)
            if year:
                p = document.add_paragraph(year)
                p.paragraph_format.space_after = Pt(1 if gpa else 4)
            if gpa:
                p = document.add_paragraph(gpa)
                p.paragraph_format.space_after = Pt(4)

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
        _add_section_heading(document, "WORK EXPERIENCE", accent, border_hex, layout)
        for item in exp_items:
            role = str(item.get("role", "") or "").strip()
            company = str(item.get("company", "") or "").strip()
            dates = str(item.get("dates", "") or "").strip()
            if role:
                p = document.add_paragraph()
                p.paragraph_format.keep_with_next = True
                p.paragraph_format.space_before = Pt(2)
                p.paragraph_format.space_after = Pt(1)
                p.add_run(role).bold = True
            subtitle = " | ".join(part for part in (company, dates) if part)
            if subtitle:
                sub_p = document.add_paragraph()
                sub_p.paragraph_format.space_after = Pt(2)
                sub_run = sub_p.add_run(subtitle)
                sub_run.italic = True
                sub_run.font.color.rgb = muted_rgb
            for detail in resume_bullet_lines(item.get("details", [])):
                bp = document.add_paragraph(detail, style="List Bullet")
                bp.paragraph_format.space_after = Pt(1.5)

    skills = categorize_skills(resume.get("skills", {}))
    if any(skills.get(key, []) for key in ("technical", "tools", "soft")):
        _add_section_heading(document, "SKILLS", accent, border_hex, layout)
        for label, key in (
            ("TECHNICAL SKILLS", "technical"),
            ("TOOLS", "tools"),
            ("SOFT SKILLS", "soft"),
        ):
            values = skills.get(key, [])
            if values:
                label_p = document.add_paragraph()
                label_p.paragraph_format.keep_with_next = True
                label_p.paragraph_format.space_before = Pt(2)
                label_p.paragraph_format.space_after = Pt(1)
                label_p.add_run(label).bold = True
                for value in values:
                    bp = document.add_paragraph(value, style="List Bullet")
                    bp.paragraph_format.space_after = Pt(1)

    projects = resume.get("projects", [])
    proj_items = [
        item
        for item in projects
        if str(item.get("name", "") or "").strip()
        or str(item.get("technologies", "") or "").strip()
        or resume_bullet_lines(item.get("description", ""))
    ]
    if proj_items:
        _add_section_heading(document, "PROJECTS", accent, border_hex, layout)
        for item in proj_items:
            name = str(item.get("name", "") or "").strip()
            technologies = str(item.get("technologies", "") or "").strip()
            if name:
                p = document.add_paragraph()
                p.paragraph_format.keep_with_next = True
                p.paragraph_format.space_before = Pt(2)
                p.paragraph_format.space_after = Pt(1)
                p.add_run(name).bold = True
            if technologies:
                tech_p = document.add_paragraph()
                tech_p.paragraph_format.space_after = Pt(2)
                tech_run = tech_p.add_run(technologies)
                tech_run.italic = True
                tech_run.font.color.rgb = muted_rgb
            for description in resume_bullet_lines(item.get("description", "")):
                bp = document.add_paragraph(description, style="List Bullet")
                bp.paragraph_format.space_after = Pt(1.5)

    certifications = resume_bullet_lines(resume.get("certifications", []))
    if certifications:
        _add_section_heading(document, "CERTIFICATIONS", accent, border_hex, layout)
        for value in certifications:
            bp = document.add_paragraph(value, style="List Bullet")
            bp.paragraph_format.space_after = Pt(1.5)

    for paragraph in document.paragraphs:
        if layout == "one_column_compact":
            paragraph.paragraph_format.line_spacing = 1.08
            paragraph.paragraph_format.space_before = Pt(min(paragraph.paragraph_format.space_before.pt if paragraph.paragraph_format.space_before else 1, 4))
            paragraph.paragraph_format.space_after = Pt(min(paragraph.paragraph_format.space_after.pt if paragraph.paragraph_format.space_after else 1.5, 2))
        else:
            paragraph.paragraph_format.line_spacing = 1.15
        for run in paragraph.runs:
            if run.font.size is None:
                run.font.size = Pt(body_pt)

    _apply_unicode_font(document, preserve_fonts=("Cambria",))
    buffer = BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def cover_letter_to_docx(letter):
    document = Document()

    applicant = letter.get("applicant", {})
    heading = document.add_heading(
        applicant.get("full_name", "Applicant"),
        level=0,
    )
    heading.runs[0].font.color.rgb = RGBColor(23, 37, 84)

    contact = " | ".join(
        str(applicant.get(key, "")).strip()
        for key in ("email", "phone", "location")
        if applicant.get(key, "").strip()
    )
    if contact:
        document.add_paragraph(contact)

    target = letter.get("target_job", {})
    if target.get("company"):
        document.add_paragraph(target["company"])

    subject = letter.get("subject", "")
    if subject:
        document.add_heading(subject, level=1)

    for paragraph in letter.get("body_paragraphs", []):
        document.add_paragraph(paragraph)

    closing = letter.get("closing", "")
    if closing:
        document.add_paragraph(closing)
    if applicant.get("full_name"):
        document.add_paragraph(applicant["full_name"])

    _apply_unicode_font(document)
    buffer = BytesIO()
    document.save(buffer)
    return buffer.getvalue()
