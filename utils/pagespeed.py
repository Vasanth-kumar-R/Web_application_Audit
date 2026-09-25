"""
Google PageSpeed Insights (PSI) integration.

Free API, no billing account required for the free tier (25,000
requests/day). Get a key at:
https://developers.google.com/speed/docs/insights/v5/get-started

Set it as the GOOGLE_PSI_API_KEY environment variable (see .env.example).
If no key is set, callers should treat this as unavailable and fall back
to the response-time proxy already used in utils/audit.py.
"""

import os
import requests

PSI_ENDPOINT = "https://www.googleapis.com/pagespeedonline/v5/runPagespeed"
TIMEOUT = 30  # PSI can be slow — it runs a real Lighthouse pass server-side


def is_configured():
    return bool(os.environ.get("GOOGLE_PSI_API_KEY"))


def get_core_web_vitals(url, strategy="mobile"):
    """
    Calls the real PageSpeed Insights API and returns actual Core Web
    Vitals field/lab data, or None if unavailable (no key, quota, error).

    Returns a dict like:
    {
        "performance_score": 87,          # 0-100 Lighthouse performance score
        "lcp_seconds": 1.8,                # Largest Contentful Paint
        "cls": 0.02,                       # Cumulative Layout Shift
        "tbt_ms": 120,                      # Total Blocking Time (proxy for INP)
        "fcp_seconds": 1.1,                 # First Contentful Paint
        "strategy": "mobile",
    }
    """
    api_key = os.environ.get("GOOGLE_PSI_API_KEY")
    if not api_key:
        return None

    params = {
        "url": url,
        "key": api_key,
        "strategy": strategy,
        "category": "performance",
    }

    try:
        resp = requests.get(PSI_ENDPOINT, params=params, timeout=TIMEOUT)
        if resp.status_code != 200:
            return {"error": f"PSI API returned HTTP {resp.status_code}: {resp.text[:200]}"}
        data = resp.json()
    except requests.exceptions.RequestException as e:
        return {"error": f"Could not reach PageSpeed Insights API: {e}"}
    except ValueError:
        return {"error": "PageSpeed Insights API returned an unreadable response"}

    try:
        lighthouse = data["lighthouseResult"]
        audits = lighthouse["audits"]
        perf_score = round(lighthouse["categories"]["performance"]["score"] * 100)

        lcp = audits.get("largest-contentful-paint", {}).get("numericValue")
        cls = audits.get("cumulative-layout-shift", {}).get("numericValue")
        tbt = audits.get("total-blocking-time", {}).get("numericValue")
        fcp = audits.get("first-contentful-paint", {}).get("numericValue")

        return {
            "performance_score": perf_score,
            "lcp_seconds": round(lcp / 1000, 2) if lcp is not None else None,
            "cls": round(cls, 3) if cls is not None else None,
            "tbt_ms": round(tbt) if tbt is not None else None,
            "fcp_seconds": round(fcp / 1000, 2) if fcp is not None else None,
            "strategy": strategy,
        }
    except (KeyError, TypeError) as e:
        return {"error": f"Unexpected PSI response shape: {e}"}
