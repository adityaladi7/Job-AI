"""
main.py
Orchestrates the full pipeline:
  command (text for now, voice later) -> resume parse -> form extract -> match -> fill

Run:
    python main.py --resume sample_resume.txt --url "https://example.com/careers/123"

v1 takes a typed command for simplicity. Voice input (Web Speech API) is a
separate, swappable front-end you can bolt on later -- the backend pipeline
below doesn't change.
"""

import argparse
import json

from resume_parser import parse_resume
from form_extractor import extract_fields
from matcher import match_fields
from filler import fill_form


def run_pipeline(resume_path: str, url: str, headless: bool = False):
    print(f"[1/4] Parsing resume: {resume_path}")
    with open(resume_path, "r") as f:
        resume_text = f.read()
    resume_data = parse_resume(resume_text)
    print(json.dumps(resume_data, indent=2))

    print(f"\n[2/4] Extracting form fields from: {url}")
    fields = extract_fields(url, headless=headless)
    print(f"Found {len(fields)} fields:")
    for f_ in fields:
        print(f"  - {f_['label']} ({f_['tag']}/{f_['type']})")

    print("\n[3/4] Matching resume data to form fields...")
    plan = match_fields(resume_data, fields)
    print(json.dumps(plan, indent=2))

    print("\n[4/4] Filling the form (browser will open)...")
    summary = fill_form(url, plan, headless=headless)

    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Voice-driven job application autofiller (v1, text command)")
    parser.add_argument("--resume", required=True, help="Path to resume text file")
    parser.add_argument("--url", required=True, help="Job application URL")
    parser.add_argument("--headless", action="store_true", help="Run browser headless (no visible window)")
    args = parser.parse_args()

    run_pipeline(args.resume, args.url, headless=args.headless)
