import json


RESUME_RESPONSE_FIELDS = {
    "personal": {
        "full_name": "string",
        "job_title": "string",
        "email": "string",
        "phone": "string",
        "location": "string",
        "linkedin": "string",
        "portfolio": "string",
    },
    "professional_summary": "string",
    "education": [
        {"degree": "string", "institution": "string", "year": "string"}
    ],
    "experience": [
        {
            "role": "string",
            "company": "string",
            "dates": "string",
            "details": ["string"],
        }
    ],
    "skills": {
        "technical": ["string"],
        "tools": ["string"],
        "soft": ["string"],
    },
    "projects": [
        {"name": "string", "technologies": "string", "description": "string"}
    ],
    "certifications": ["string"],
}


def build_resume_prompt(resume_data):
    return (
        "Act as a professional resume writer. Improve only the supplied facts. "
        "Do not invent qualifications, achievements, employers, degrees, dates, "
        "projects, certifications or metrics.\n\n"
        "Return one valid JSON object and no markdown. Use exactly this shape:\n"
        f"{json.dumps(RESUME_RESPONSE_FIELDS, ensure_ascii=False)}\n\n"
        "Rules:\n"
        "1. Preserve the applicant's personal and factual information.\n"
        "2. Write concise, professional, ATS-friendly wording.\n"
        "3. Experience details must remain facts supplied by the applicant.\n"
        "4. Fresh graduates and applicants without work experience are valid.\n"
        "5. Improve summaries, project descriptions and bullet wording when useful.\n"
        "6. Do not add years, employers, companies, titles or achievements.\n"
        "7. Return empty arrays for information that was not supplied.\n\n"
        "8. Keep supplied experience and project entries in the same order and "
        "count. Preserve roles, employers, dates, project names and technologies; "
        "rewrite only their descriptions or details.\n"
        "9. Keep technical skills, tools, and soft skills strictly separated. "
        "Never copy tools into soft skills, avoid duplicate skills, and do not "
        "invent skills or qualifications.\n\n"
        "Applicant input:\n"
        f"{json.dumps(resume_data, ensure_ascii=False)}"
    )


def build_skill_suggestion_prompt(resume_data, target_role):
    return (
        "Suggest relevant technical, tool and soft skills for this applicant and "
        "target role. Do not claim the applicant has any skill that is not in "
        "their supplied data unless it is clearly labeled as a suggestion.\n"
        "Return only valid JSON in this shape:\n"
        '{"technical": ["string"], "tools": ["string"], "soft": ["string"]}\n\n'
        f"Target role: {target_role}\n"
        f"Applicant data: {json.dumps(resume_data, ensure_ascii=False)}"
    )
