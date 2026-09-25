"""
VirusTotal domain reputation check.

Free API tier: 4 requests/minute, 500/day — plenty for one-off audits.
Get a free key by creating an account at https://www.virustotal.com
then copying your API key from your profile page.

Set it as the VT_API_KEY environment variable (see .env.example).
If no key is set, callers should treat this as unavailable and fall
back to a manual-review item.
"""

import os
import requests

VT_DOMAIN_ENDPOINT = "https://www.virustotal.com/api/v3/domains/{domain}"
TIMEOUT = 15


def is_configured():
    return bool(os.environ.get("VT_API_KEY"))


def check_domain_reputation(domain):
    """
    Looks up VirusTotal's aggregated reputation data for a domain —
    this reflects what dozens of antivirus/security vendors and
    blocklists currently say about the domain, not a fresh scan of
    the page content.

    Returns a dict like:
        {
            "malicious": 0,
            "suspicious": 0,
            "harmless": 68,
            "undetected": 6,
            "reputation": 12,
            "total_engines": 74,
        }
    or {"error": "..."} on failure, or None if no API key is set.
    """
    api_key = os.environ.get("VT_API_KEY")
    if not api_key:
        return None

    headers = {"x-apikey": api_key}
    try:
        resp = requests.get(
            VT_DOMAIN_ENDPOINT.format(domain=domain),
            headers=headers,
            timeout=TIMEOUT,
        )
    except requests.exceptions.RequestException as e:
        return {"error": f"Could not reach VirusTotal API: {e}"}

    if resp.status_code == 401:
        return {"error": "VirusTotal API key was rejected (check VT_API_KEY)"}
    if resp.status_code == 429:
        return {"error": "VirusTotal rate limit hit (free tier: 4 requests/minute). Try again shortly."}
    if resp.status_code != 200:
        return {"error": f"VirusTotal API returned HTTP {resp.status_code}"}

    try:
        data = resp.json()
        stats = data["data"]["attributes"]["last_analysis_stats"]
        reputation = data["data"]["attributes"].get("reputation", 0)
    except (KeyError, ValueError, TypeError) as e:
        return {"error": f"Unexpected VirusTotal response shape: {e}"}

    total = sum(stats.values())
    return {
        "malicious": stats.get("malicious", 0),
        "suspicious": stats.get("suspicious", 0),
        "harmless": stats.get("harmless", 0),
        "undetected": stats.get("undetected", 0),
        "reputation": reputation,
        "total_engines": total,
    }
