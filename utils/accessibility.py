"""
Real accessibility (WCAG) scanning using axe-core, the same engine used
by Chrome DevTools' Lighthouse accessibility audit and WAVE.

Runs axe-core inside an actual headless Chromium browser via Playwright,
so it sees the fully-rendered DOM (including JS-injected content) rather
than just the raw HTML.

Requires (one-time setup):
    pip install playwright
    playwright install chromium

If Playwright or its browser binary isn't installed, functions here
return None so the caller can fall back to a "manual review" item
instead of crashing.

axe-core itself is bundled locally at static/vendor/axe.min.js
(MPL-2.0 licensed, from https://github.com/dequelabs/axe-core) so no
internet fetch to a CDN is needed at scan time.
"""

import os

AXE_JS_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "static", "vendor", "axe.min.js",
)


def is_available():
    try:
        import playwright  # noqa: F401
    except ImportError:
        return False
    return os.path.exists(AXE_JS_PATH)


def run_axe_audit(url, timeout_ms=20000):
    """
    Loads the URL in headless Chromium, injects axe-core, and runs a
    real accessibility scan.

    Returns a dict:
        {
            "violations": [ {id, impact, description, help_url, node_count}, ... ],
            "violation_count": int,
            "critical_count": int,
            "serious_count": int,
        }
    or a dict with an "error" key if the browser/axe run failed, or
    None if Playwright isn't installed at all.
    """
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return None

    if not os.path.exists(AXE_JS_PATH):
        return {"error": "axe.min.js not found at static/vendor/axe.min.js"}

    with open(AXE_JS_PATH, "r", encoding="utf-8") as f:
        axe_source = f.read()

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            page.set_default_timeout(timeout_ms)
            page.goto(url, wait_until="load", timeout=timeout_ms)
            page.add_script_tag(content=axe_source)
            results = page.evaluate(
                """
                async () => {
                    const r = await axe.run(document, {
                        resultTypes: ['violations']
                    });
                    return r.violations;
                }
                """
            )
            browser.close()
    except Exception as e:
        first_line = str(e).strip().splitlines()[0] if str(e).strip() else type(e).__name__
        return {"error": f"Accessibility scan failed: {first_line}"}

    violations = []
    critical = serious = 0
    for v in results:
        impact = v.get("impact", "minor")
        if impact == "critical":
            critical += 1
        elif impact == "serious":
            serious += 1
        violations.append({
            "id": v.get("id"),
            "impact": impact,
            "description": v.get("description"),
            "help_url": v.get("helpUrl"),
            "node_count": len(v.get("nodes", [])),
        })

    # Worst-impact-first ordering
    order = {"critical": 0, "serious": 1, "moderate": 2, "minor": 3}
    violations.sort(key=lambda v: order.get(v["impact"], 4))

    return {
        "violations": violations,
        "violation_count": len(violations),
        "critical_count": critical,
        "serious_count": serious,
    }
