import json


COVER_LETTER_RESPONSE_FIELDS = {
    "subject": "string",
    "body_paragraphs": ["string"],
    "closing": "string",
}


def build_cover_letter_prompt(letter_data):
    return (
        "Write a professional, tailored cover letter. Use only the facts supplied "
        "by the applicant. Do not invent experience, achievements, employers, "
        "dates, metrics or qualifications.\n\n"
        "Return one valid JSON object and no markdown. Use exactly this shape:\n"
        f"{json.dumps(COVER_LETTER_RESPONSE_FIELDS, ensure_ascii=False)}\n\n"
        "Rules:\n"
        "1. Address the company and target role naturally.\n"
        "2. Connect supplied skills and experience to the job description.\n"
        "3. Keep a confident, professional, concise tone.\n"
        "4. Do not claim requirements or achievements were met if not supplied.\n"
        "5. Include only a closing line in the 'closing' field.\n\n"
        "Applicant and job data:\n"
        f"{json.dumps(letter_data, ensure_ascii=False)}"
    )
