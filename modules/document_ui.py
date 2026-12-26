from html import escape

import streamlit as st

from services.document_service import (
    categorize_skills,
    resume_bullet_lines,
    resume_display_summary,
)


def section_heading(title, caption=None):
    st.markdown(
        f'<div class="document-section-heading"><h2>{escape(str(title))}</h2>'
        f'{f"<p>{escape(str(caption))}</p>" if caption else ""}</div>',
        unsafe_allow_html=True,
    )


def status_message():
    message = st.session_state.pop("document_status", None)
    message_type = st.session_state.pop("document_status_type", "info")
    if message:
        getattr(st, message_type)(message)


def get_resume_template_preview_class(template_name):
    return {
        "Modern": "template-modern",
        "Professional": "template-professional",
        "Compact": "template-compact",
    }.get(template_name, "template-professional")


def _format_gpa(value):
    gpa = str(value or "").strip()
    if not gpa:
        return ""
    lowered = gpa.casefold()
    if lowered.startswith(("cgpa", "gpa", "grade", "percentage", "score")):
        return gpa
    return f"CGPA: {gpa}"


def _bullet_list_html(items):
    if not items:
        return ""
    lis = "".join(f"<li>{escape(item)}</li>" for item in items)
    return f'<ul class="resume-bullets">{lis}</ul>'


def build_resume_preview_html(resume, template_name="Professional"):
    personal = resume.get("personal", {})
    layout_class = get_resume_template_preview_class(template_name)

    parts = [f'<div class="document-preview {layout_class}">']
    full_name = str(personal.get("full_name", "") or "").strip() or "Professional Resume"
    parts.append('<header class="resume-header">')
    parts.append(f'<h1 class="resume-name">{escape(full_name)}</h1>')

    job_title = str(personal.get("job_title", "") or "").strip()
    if job_title:
        parts.append(f'<div class="resume-role-title">{escape(job_title)}</div>')

    contact_items = [
        str(personal.get(key, "") or "").strip()
        for key in ("email", "phone", "location", "linkedin", "portfolio")
        if str(personal.get(key, "") or "").strip()
    ]
    if contact_items:
        contact_html = " &bull; ".join(escape(item) for item in contact_items)
        parts.append(f'<div class="resume-contact">{contact_html}</div>')
    parts.append("</header>")

    summary = resume_display_summary(resume.get("professional_summary", ""))
    if summary:
        parts.append('<section class="resume-section">')
        parts.append('<h2 class="resume-section-title">PROFESSIONAL SUMMARY</h2>')
        parts.append(f'<p class="resume-summary">{escape(summary)}</p>')
        parts.append("</section>")

    education = resume.get("education", [])
    if education:
        edu_blocks = []
        for item in education:
            degree = str(item.get("degree", "") or "").strip()
            institution = str(item.get("institution", "") or "").strip()
            year = str(item.get("year", "") or "").strip()
            gpa = _format_gpa(item.get("gpa") or item.get("cgpa") or item.get("grade"))
            if not any((degree, institution, year, gpa)):
                continue
            lines = []
            if degree:
                lines.append(f'<div class="resume-entry-primary">{escape(degree)}</div>')
            if institution:
                lines.append(f'<div class="resume-entry-secondary">{escape(institution)}</div>')
            if year:
                lines.append(f'<div class="resume-entry-meta">{escape(year)}</div>')
            if gpa:
                lines.append(f'<div class="resume-entry-meta">{escape(gpa)}</div>')
            edu_blocks.append(f'<div class="resume-entry">{"".join(lines)}</div>')
        if edu_blocks:
            parts.append('<section class="resume-section">')
            parts.append('<h2 class="resume-section-title">EDUCATION</h2>')
            parts.extend(edu_blocks)
            parts.append("</section>")

    experience = resume.get("experience", [])
    if experience:
        exp_blocks = []
        for item in experience:
            role = str(item.get("role", "") or "").strip()
            company = str(item.get("company", "") or "").strip()
            dates = str(item.get("dates", "") or "").strip()
            details = resume_bullet_lines(item.get("details", []))
            if not any((role, company, dates, details)):
                continue
            lines = []
            if role:
                lines.append(f'<div class="resume-entry-primary">{escape(role)}</div>')
            subtitle = " | ".join(part for part in (company, dates) if part)
            if subtitle:
                lines.append(f'<div class="resume-entry-subtitle">{escape(subtitle)}</div>')
            if details:
                lines.append(_bullet_list_html(details))
            exp_blocks.append(f'<div class="resume-entry">{"".join(lines)}</div>')
        if exp_blocks:
            parts.append('<section class="resume-section">')
            parts.append('<h2 class="resume-section-title">WORK EXPERIENCE</h2>')
            parts.extend(exp_blocks)
            parts.append("</section>")

    skills = categorize_skills(resume.get("skills", {}))
    skill_groups = (
        ("TECHNICAL SKILLS", skills["technical"]),
        ("TOOLS", skills["tools"]),
        ("SOFT SKILLS", skills["soft"]),
    )
    if any(values for _, values in skill_groups):
        parts.append('<section class="resume-section">')
        parts.append('<h2 class="resume-section-title">SKILLS</h2>')
        for label, values in skill_groups:
            if values:
                parts.append('<div class="resume-skill-group">')
                parts.append(f'<div class="resume-skill-label">{escape(label)}</div>')
                parts.append(_bullet_list_html(values))
                parts.append("</div>")
        parts.append("</section>")

    projects = resume.get("projects", [])
    if projects:
        proj_blocks = []
        for item in projects:
            name = str(item.get("name", "") or "").strip()
            technologies = str(item.get("technologies", "") or "").strip()
            descriptions = resume_bullet_lines(item.get("description", ""))
            if not any((name, technologies, descriptions)):
                continue
            lines = []
            if name:
                lines.append(f'<div class="resume-entry-primary">{escape(name)}</div>')
            if technologies:
                lines.append(f'<div class="resume-entry-subtitle">{escape(technologies)}</div>')
            if descriptions:
                lines.append(_bullet_list_html(descriptions))
            proj_blocks.append(f'<div class="resume-entry">{"".join(lines)}</div>')
        if proj_blocks:
            parts.append('<section class="resume-section">')
            parts.append('<h2 class="resume-section-title">PROJECTS</h2>')
            parts.extend(proj_blocks)
            parts.append("</section>")

    certifications = resume_bullet_lines(resume.get("certifications", []))
    if certifications:
        parts.append('<section class="resume-section">')
        parts.append('<h2 class="resume-section-title">CERTIFICATIONS</h2>')
        parts.append(_bullet_list_html(certifications))
        parts.append("</section>")

    parts.append("</div>")
    return "".join(parts)


def render_resume_preview(resume, template_name="Professional"):
    st.markdown(
        build_resume_preview_html(resume, template_name),
        unsafe_allow_html=True,
    )


def render_cover_letter_preview(letter):
    applicant = letter.get("applicant", {})
    target = letter.get("target_job", {})

    st.markdown('<div class="document-preview">', unsafe_allow_html=True)
    st.markdown(f"# {applicant.get('full_name', 'Applicant')}")
    contact = "  |  ".join(
        str(applicant.get(key, "")).strip()
        for key in ("email", "phone", "location")
        if applicant.get(key, "").strip()
    )
    if contact:
        st.caption(contact)
    if target.get("company"):
        st.markdown(f"**{target['company']}**")
    if letter.get("subject"):
        st.markdown(f"### {letter['subject']}")

    for paragraph in letter.get("body_paragraphs", []):
        st.write(paragraph)

    if letter.get("closing"):
        st.write(letter["closing"])
    if applicant.get("full_name"):
        st.write(applicant["full_name"])
    st.markdown("</div>", unsafe_allow_html=True)
