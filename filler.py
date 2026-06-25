"""
filler.py
Takes the matched fill-plan (from matcher.py) and actually fills the fields
on the live job application page using Playwright. Does NOT submit the form —
that step is left to the human, on purpose.

Usage:
    from filler import fill_form
    fill_form(url, plan)
"""

from playwright.sync_api import sync_playwright


def fill_form(url: str, plan: list[dict], headless: bool = False, wait_seconds: int = 3):
    """
    Opens the URL again and fills in each field from the plan.
    Leaves the browser open at the end so the human can review and submit.
    """
    filled, skipped = [], []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        page = browser.new_page()
        page.goto(url, wait_until="domcontentloaded")
        page.wait_for_timeout(wait_seconds * 1000)

        for item in plan:
            selector = item.get("selector")
            value = item.get("value")
            label = item.get("label", "")

            if value is None:
                skipped.append((label, item.get("skip_reason", "no match")))
                continue

            try:
                el = page.query_selector(selector)
                if not el:
                    skipped.append((label, "selector not found on page"))
                    continue

                tag = el.evaluate("el => el.tagName.toLowerCase()")

                if tag == "select":
                    page.select_option(selector, label=str(value))
                else:
                    page.fill(selector, str(value))

                filled.append((label, value))
            except Exception as e:
                skipped.append((label, f"fill error: {e}"))

        print("\n--- FILL SUMMARY ---")
        print(f"Filled {len(filled)} fields:")
        for label, value in filled:
            print(f"  ✓ {label} -> {value}")

        print(f"\nSkipped {len(skipped)} fields:")
        for label, reason in skipped:
            print(f"  ⚠ {label} -> {reason}")

        print("\nBrowser left open for you to review and submit manually.")
        print("Press Enter in this terminal when you're done to close the browser.")
        input()

        browser.close()

    return {"filled": filled, "skipped": skipped}
