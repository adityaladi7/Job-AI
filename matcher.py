"""
matcher.py
Given parsed resume JSON and a list of extracted form fields, asks Claude to
match each form field to the right resume value by MEANING (not exact string
matching) since ATS forms label things inconsistently
(e.g. "Full Legal Name" vs "First Name" vs "Name").

Usage:
    from matcher import match_fields
    plan = match_fields(resume_json, form_fields)
"""

import json
import anthropic

MODEL = "claude-sonnet-4-6"

SYSTEM_PROMPT = """You are matching a job application form's fields to a candidate's
resume data. You will be given:
1. RESUME_DATA — structured info about the candidate
2. FORM_FIELDS — a list of fields detected on the job application page, each with
   a "label", "tag", "type", and "selector"

For each form field, decide what resume value (if any) belongs there. Match by
MEANING, not exact text — e.g. "Full Legal Name" maps to full_name, "Current
Employer" maps to current_company, "Tell us about yourself" maps to summary.

If a field doesn't clearly correspond to anything in the resume (e.g. "How did
you hear about us?", a cover letter upload, a consent checkbox), set "value" to
null and "skip_reason" to a short explanation.

Return ONLY a JSON array, no preamble, no markdown fences, in this exact shape:

[
  {
    "selector": "<copied exactly from the input FORM_FIELDS>",
    "label": "<copied exactly from the input FORM_FIELDS>",
    "value": "<the text to fill in, or null>",
    "skip_reason": "<null if filled, otherwise a short reason>"
  }
]
"""


def match_fields(resume_data: dict, form_fields: list[dict]) -> list[dict]:
    client = anthropic.Anthropic()

    user_content = json.dumps(
        {"RESUME_DATA": resume_data, "FORM_FIELDS": form_fields}, indent=2
    )

    response = client.messages.create(
        model=MODEL,
        max_tokens=4000,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_content}],
    )

    raw_text = response.content[0].text.strip()

    if raw_text.startswith("```"):
        raw_text = raw_text.strip("`")
        if raw_text.startswith("json"):
            raw_text = raw_text[4:]
        raw_text = raw_text.strip()

    try:
        return json.loads(raw_text)
    except json.JSONDecodeError as e:
        raise ValueError(f"Failed to parse JSON from model output:\n{raw_text}") from e


if __name__ == "__main__":
    # Quick manual test with dummy data
    dummy_resume = {
        "full_name": "Aditya Gaur",
        "first_name": "Aditya",
        "last_name": "Gaur",
        "email": "bunny@example.com",
        "phone": "+91-98765-43210",
    }
    dummy_fields = [
        {"label": "Full Legal Name", "tag": "input", "type": "text", "name": "name", "id": "name", "selector": "#name"},
        {"label": "Email Address", "tag": "input", "type": "email", "name": "email", "id": "email", "selector": "#email"},
        {"label": "How did you hear about us?", "tag": "select", "type": "select", "name": "source", "id": "source", "selector": "#source"},
    ]
    plan = match_fields(dummy_resume, dummy_fields)
    print(json.dumps(plan, indent=2))
