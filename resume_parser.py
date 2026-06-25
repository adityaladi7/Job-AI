"""
resume_parser.py
Parses a raw resume (plain text) into structured JSON using the Claude API.

Usage:
    from resume_parser import parse_resume
    data = parse_resume(open("sample_resume.txt").read())
"""

import os
import json
import anthropic

MODEL = "claude-sonnet-4-6"

SYSTEM_PROMPT = """You are a resume parser. Extract structured information from the
resume text provided and return ONLY a JSON object, with no preamble, no markdown
fences, no commentary. If a field isn't present in the resume, use an empty string
or empty list as appropriate. Use this exact schema:

{
  "full_name": "",
  "first_name": "",
  "last_name": "",
  "email": "",
  "phone": "",
  "location": "",
  "linkedin_url": "",
  "portfolio_url": "",
  "current_title": "",
  "current_company": "",
  "years_of_experience": 0,
  "summary": "",
  "skills": [],
  "work_history": [
    {
      "title": "",
      "company": "",
      "start_date": "",
      "end_date": "",
      "description": ""
    }
  ],
  "education": [
    {
      "degree": "",
      "institution": "",
      "graduation_year": ""
    }
  ]
}
"""


def parse_resume(resume_text: str) -> dict:
    """Send resume text to Claude and get back structured JSON."""
    client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from env

    response = client.messages.create(
        model=MODEL,
        max_tokens=2000,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": resume_text}],
    )

    raw_text = response.content[0].text.strip()

    # Safety net in case the model wraps output in markdown fences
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
    # Quick manual test
    sample_path = os.path.join(os.path.dirname(__file__), "sample_resume.txt")
    with open(sample_path, "r") as f:
        text = f.read()

    parsed = parse_resume(text)
    print(json.dumps(parsed, indent=2))
