# Job Application Autofiller (v1)

A voice-controlled* AI agent that reduces the manual mouse/keyboard work of
applying to jobs. Give it your resume and a job posting link — it parses
the form, matches your resume data to the right fields by **meaning** (not
exact string match), and fills it in for you. You review and hit submit.

*Voice input lands in v2 (see "Roadmap" below) — v1 takes a typed command so
the core pipeline can be proven first.

## Why this exists

Job application forms label the same field a dozen different ways
("Full Legal Name" vs "First Name"/"Last Name" vs "Name"), and most ATS
platforms (Greenhouse, Lever, Workday) render fields dynamically with JS,
so naive autofill scripts break. The interesting engineering problem here
isn't "fill a text box" — it's robust field detection + semantic matching.

## Architecture

```
resume.txt --> resume_parser.py --> structured JSON
                                          |
job URL --> form_extractor.py --> list of form fields (label, type, selector)
                                          |
                              matcher.py (Claude API: match by meaning)
                                          |
                                  fill-plan (field -> value)
                                          |
                              filler.py (Playwright fills the live page)
                                          |
                          Browser stays open -> YOU review & submit
```

## Setup

```bash
pip install -r requirements.txt
playwright install chromium   # downloads the browser Playwright drives

export ANTHROPIC_API_KEY="your-key-here"
```

## Run it

```bash
python main.py --resume sample_resume.txt --url "https://boards.greenhouse.io/some-company/jobs/12345"
```

What happens:
1. Your resume gets parsed into structured JSON (printed to console)
2. A browser window opens at the job URL and all fillable fields are detected
3. Claude matches your resume data to those fields by meaning
4. The browser fills in the matched fields live, in front of you
5. It pauses so you can review everything before you submit manually

## Testing individual pieces

Each module can be run standalone while you're building/debugging:

```bash
python resume_parser.py                                  # test resume parsing alone
python form_extractor.py "https://some-job-url.com"      # test field detection alone
python matcher.py                                         # test matching with dummy data
```

## Design decisions worth mentioning in an interview

- **No auto-submit, on purpose.** Submitting to a real employer's ATS without
  human review is risky (typos, wrong job applied to, bot-detection flags).
  Keeping a human-in-the-loop checkpoint is a deliberate safety design choice,
  not a missing feature.
- **Matching by meaning, not string matching.** A regex/keyword matcher would
  break on the first ATS that phrases a field unusually. Using an LLM for the
  matching step is what makes this generalize across Greenhouse, Lever,
  Workday, etc. without per-site config.
- **Selector-first extraction.** Each detected field carries a CSS selector
  computed once at extraction time, so the fill step doesn't have to
  re-guess what element a label refers to.

## Known limitations (be upfront about these)

- Some ATS platforms run bot-detection and may flag automated form
  interaction — worth testing carefully and disclosing if this becomes a
  real product.
- File upload fields (resume/cover letter attachments) are currently
  skipped — Playwright *can* handle file inputs, just not wired up in v1.
- CAPTCHAs are not handled (no tool should try to bypass these).
- Field label detection uses several fallback heuristics but won't be
  perfect on every custom-styled ATS theme.

## Roadmap (v2+)

1. **Voice input** — swap the typed `--resume`/`--url` args for a Web Speech
   API front-end: "Apply my resume to this job listing" triggers the same
   pipeline.
2. **Voice/text confirmation** — agent reads back what it filled before you
   submit.
3. **Browser extension wrapper** — so it runs inline in your normal browsing
   session instead of a separate script window.
4. **File upload support** — attach resume/cover letter PDF automatically.

## Files

| File | Purpose |
|---|---|
| `resume_parser.py` | Resume text -> structured JSON via Claude API |
| `form_extractor.py` | Opens a job URL, lists all fillable fields via Playwright |
| `matcher.py` | Matches resume JSON to form fields by meaning via Claude API |
| `filler.py` | Fills the live form via Playwright, leaves it open for review |
| `main.py` | Orchestrates the full pipeline end-to-end |
| `sample_resume.txt` | Sample resume for testing |
