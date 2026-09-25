"""
Builds a SWOT analysis (Strengths, Weaknesses, Opportunities, Threats)
directly from the live audit results — not a separate live check, but
a strategic synthesis of what the automated checks already found.

Logic:
- STRENGTHS  = passed checks inside categories that scored well (>=7)
- WEAKNESSES = failed checks inside internal/fixable categories
               (Technical, SEO, Content, UX)
- THREATS    = failed checks AND unresolved manual-review items inside
               risk-facing categories (Security, Compliance, Competitive)
               — these are framed as external/risk exposure, since an
               unpatched vulnerability or unknown competitive position
               is a threat, not just a to-do
- OPPORTUNITIES = manual-review / not-yet-configured items inside
               growth-facing categories (SEO, Content, UX, Analytics),
               plus quick-win integrations (PSI/axe/VirusTotal) that
               aren't configured yet
"""

RISK_CATEGORIES = {"Security", "Compliance & Legal", "Competitive & Brand Alignment"}
GROWTH_CATEGORIES = {
    "SEO", "Content Quality", "UX / UI", "Analytics & Tracking",
    "Social & Sharing", "Brand Recognition", "Local SEO",
}

MAX_ITEMS = 6

# Friendlier, more strategic rewording for common check labels.
# Falls back to the raw label + detail when no mapping exists.
REPHRASE = {
    "Site served over HTTPS": "Site is not served over HTTPS \u2014 browsers actively warn visitors away from unencrypted sites",
    "Valid SSL certificate": "SSL certificate is missing or invalid \u2014 visitors may see security warnings",
    "HTTP forces redirect to HTTPS": "Insecure HTTP version stays reachable, splitting traffic and SEO signal away from the secure site",
    "HSTS header (Strict-Transport-Security)": "No HSTS header \u2014 leaves a window for downgrade/man-in-the-middle attacks",
    "Privacy Policy link found": "No visible Privacy Policy \u2014 exposes the business to regulatory and trust risk",
    "Terms of Service link found": "No visible Terms of Service \u2014 leaves the business without clear legal protection",
    "Cookie consent / GDPR notice present": "No cookie consent notice \u2014 potential GDPR/CCPA compliance gap",
    "Title tag present": "Missing page title \u2014 hurts click-through from search results",
    "Meta description present": "Missing meta description \u2014 search engines write their own, often less compelling, snippet",
    "Structured data (schema.org) present": "No structured data \u2014 missing out on rich snippets (star ratings, FAQs) in search results",
    "Images have alt text": "Images missing alt text \u2014 lost SEO value and inaccessible to screen-reader users",
    "Google Analytics (GA4) detected": "No analytics detected \u2014 decisions are being made without visitor data",
    "Google Tag Manager detected": "No tag manager detected \u2014 every new tracking pixel needs a code change",
    "Manual review: full WCAG accessibility audit": "Accessibility hasn't been verified \u2014 install the free axe-core integration to check WCAG compliance",
    "Manual review: malware scan": "No malware/reputation monitoring in place \u2014 enable the free VirusTotal integration",
    "Manual review: competitor benchmarking (speed, DA, rankings)": "No visibility into how competitors are performing on speed, authority, or rankings",
    "Manual review: feature gap analysis vs competitors": "Unclear what competitors offer that this site doesn't yet",
    "Manual review: content gaps vs buyer journey": "Content gaps against the buyer journey haven't been mapped \u2014 room to capture more search intent",
    "Manual review: duplicate content across pages/sites": "Duplicate content hasn't been checked \u2014 risk of diluted rankings if present",
    "Page is not extremely thin (100+ words)": "Very little text content on the page \u2014 limited substance for both users and search engines",
}


def _friendly(check):
    label = check["label"]
    if label in REPHRASE:
        return REPHRASE[label]
    if check.get("detail"):
        return f"{label} \u2014 {check['detail']}"
    return label


def generate_swot(result):
    strengths, weaknesses, opportunities, threats = [], [], [], []

    for cat in result["categories"].values():
        name = cat["name"]
        score = cat["score"]

        for check in cat["checks"]:
            passed = check["passed"]

            if passed is True and score >= 7:
                strengths.append(f"{name}: {check['label']}")

            elif passed is False:
                if name in RISK_CATEGORIES:
                    threats.append(f"{name}: {_friendly(check)}")
                else:
                    weaknesses.append(f"{name}: {_friendly(check)}")

            elif passed is None:
                if name in RISK_CATEGORIES:
                    threats.append(f"{name}: {_friendly(check)}")
                elif name in GROWTH_CATEGORIES:
                    opportunities.append(f"{name}: {_friendly(check)}")

    # Quick-win opportunities: free integrations not yet switched on
    integrations = result.get("integrations", {})
    if "not configured" in integrations.get("pagespeed_insights", ""):
        opportunities.append("Enable the free PageSpeed Insights integration for real Core Web Vitals data")
    if "not available" in integrations.get("axe_accessibility", ""):
        opportunities.append("Enable the free axe-core integration for an automated WCAG accessibility check")
    if "not configured" in integrations.get("virustotal", ""):
        opportunities.append("Enable the free VirusTotal integration for ongoing malware/reputation monitoring")

    def dedup_cap(items, cap=MAX_ITEMS):
        seen = []
        for i in items:
            if i not in seen:
                seen.append(i)
        return seen[:cap]

    strengths = dedup_cap(strengths)
    weaknesses = dedup_cap(weaknesses)
    opportunities = dedup_cap(opportunities)
    threats = dedup_cap(threats)

    # Fallbacks so a quadrant is never left empty
    if not strengths:
        strengths.append("No standout strengths detected yet \u2014 most categories are scoring in the mid range")
    if not weaknesses:
        weaknesses.append("No major fixable weaknesses detected in the automated checks")
    if not opportunities:
        opportunities.append("No obvious quick-win opportunities detected \u2014 most growth areas are already covered")
    if not threats:
        threats.append("No immediate security or compliance risks detected in the automated checks")

    overall = result["overall_score"]
    if overall >= 8:
        summary = "Overall the site is in strong shape \u2014 focus on the few remaining gaps below to stay ahead."
    elif overall >= 6:
        summary = "The site has a solid foundation with clear, fixable gaps \u2014 addressing the weaknesses and threats below would meaningfully raise the score."
    else:
        summary = "Several foundational issues need attention \u2014 prioritize the threats and weaknesses below before investing further in growth."

    return {
        "summary": summary,
        "strengths": strengths,
        "weaknesses": weaknesses,
        "opportunities": opportunities,
        "threats": threats,
    }
