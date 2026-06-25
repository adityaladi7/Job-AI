"""
form_extractor.py
Opens a job application URL with Playwright and extracts all fillable
form fields (inputs, textareas, selects) along with their best-guess labels.

Usage:
    from form_extractor import extract_fields
    fields = extract_fields("https://example.com/careers/apply/123")
"""

from playwright.sync_api import sync_playwright


def _get_label_for(page, element_handle) -> str:
    """Try several strategies to find a human-readable label for a field."""
    # 1) <label for="id">
    field_id = element_handle.get_attribute("id")
    if field_id:
        label = page.query_selector(f'label[for="{field_id}"]')
        if label:
            text = label.inner_text().strip()
            if text:
                return text

    # 2) aria-label
    aria_label = element_handle.get_attribute("aria-label")
    if aria_label:
        return aria_label.strip()

    # 3) placeholder
    placeholder = element_handle.get_attribute("placeholder")
    if placeholder:
        return placeholder.strip()

    # 4) nearest preceding text (common in ATS forms without proper <label>)
    try:
        nearby = element_handle.evaluate(
            """(el) => {
                let node = el.closest('div, li, fieldset');
                if (!node) return '';
                let text = node.innerText || '';
                return text.split('\\n')[0].trim();
            }"""
        )
        if nearby:
            return nearby[:80]
    except Exception:
        pass

    # 5) name attribute as last resort
    return element_handle.get_attribute("name") or "(unlabeled field)"


def extract_fields(url: str, headless: bool = False, wait_seconds: int = 3) -> list[dict]:
    """
    Opens the given URL and returns a list of field descriptors:
    [{ "label": ..., "tag": "input", "type": "text", "name": ..., "id": ..., "selector": ... }, ...]

    headless=False by default so you can watch it work / log in if needed.
    """
    fields = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        page = browser.new_page()
        page.goto(url, wait_until="domcontentloaded")
        page.wait_for_timeout(wait_seconds * 1000)  # let JS-heavy ATS forms render

        selector = "input, textarea, select"
        elements = page.query_selector_all(selector)

        for idx, el in enumerate(elements):
            tag = el.evaluate("el => el.tagName.toLowerCase()")
            input_type = el.get_attribute("type") or ("textarea" if tag == "textarea" else tag)

            # Skip hidden, submit, and button-type inputs — not data fields
            if input_type in ("hidden", "submit", "button", "image", "file"):
                continue

            visible = el.is_visible()
            if not visible:
                continue

            label = _get_label_for(page, el)
            name = el.get_attribute("name") or ""
            field_id = el.get_attribute("id") or ""

            # Build a selector we can reuse later to fill this exact field
            if field_id:
                css_selector = f"#{field_id}"
            elif name:
                css_selector = f'[name="{name}"]'
            else:
                css_selector = f"{selector} >> nth={idx}"

            fields.append(
                {
                    "label": label,
                    "tag": tag,
                    "type": input_type,
                    "name": name,
                    "id": field_id,
                    "selector": css_selector,
                }
            )

        browser.close()

    return fields


if __name__ == "__main__":
    import sys
    import json

    if len(sys.argv) < 2:
        print("Usage: python form_extractor.py <job_url>")
        sys.exit(1)

    url = sys.argv[1]
    result = extract_fields(url)
    print(json.dumps(result, indent=2))
