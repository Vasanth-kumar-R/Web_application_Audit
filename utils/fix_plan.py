"""
Agency Fix & Optimization Roadmap Generator
-------------------------------------------
Generates an actionable, category-by-category agency fix plan ("What We Will Fix")
designed to elevate every category rating to 9.0+ and overall score to 9.5+.
"""

CATEGORY_FIX_TEMPLATES = {
    "technical": {
        "name": "Technical Health",
        "target_score": 9.5,
        "impact": "CRITICAL",
        "timeframe": "1-2 Days",
        "default_fixes": [
            "Enable server-side Brotli / Gzip compression to reduce transfer payload size by up to 70%.",
            "Optimize Core Web Vitals: reduce LCP to <2.0s, eliminate CLS layout shifts, and lower blocking time.",
            "Scan and resolve all broken internal links (404s) and establish clean 301 redirect rules.",
            "Generate dynamically updating XML sitemap (sitemap.xml) and optimize robots.txt file.",
            "Enforce canonical tags across all pages to prevent duplicate content indexing.",
        ]
    },
    "seo": {
        "name": "SEO & Organic Visibility",
        "target_score": 9.8,
        "impact": "CRITICAL",
        "timeframe": "2-3 Days",
        "default_fixes": [
            "Craft high-CTR Title Tags (50-60 chars) and Meta Descriptions (140-160 chars) with target keywords.",
            "Establish strict heading hierarchy: ensure exactly 1 H1 per page and structured H2-H4 tags.",
            "Convert legacy images to WebP/AVIF formats and add descriptive alt text for search crawlers.",
            "Inject rich Schema.org JSON-LD markup (Organization, WebSite, Article, FAQ, Breadcrumbs).",
            "Optimize internal link architecture to distribute page authority to priority conversion pages.",
        ]
    },
    "social": {
        "name": "Social & Sharing",
        "target_score": 9.5,
        "impact": "HIGH",
        "timeframe": "1 Day",
        "default_fixes": [
            "Implement Open Graph protocol (og:title, og:image, og:description, og:site_name) for social feeds.",
            "Configure Twitter/X Card meta tags (summary_large_image) for rich previews.",
            "Add verified links to all active brand social media channels in the global header/footer.",
            "Integrate one-click social sharing buttons on blog posts and key content assets.",
        ]
    },
    "brand": {
        "name": "Brand Recognition & Trust",
        "target_score": 9.5,
        "impact": "HIGH",
        "timeframe": "1-2 Days",
        "default_fixes": [
            "Implement Organization schema with official logo URL and sameAs social profile verification.",
            "Create and link dedicated About Us / Brand Story section in main navigation.",
            "Integrate social proof elements: client logos, customer testimonials, press mentions, case studies.",
            "Standardize footer copyright, trademark notices, and brand identity metadata.",
        ]
    },
    "content": {
        "name": "Content Quality & Depth",
        "target_score": 9.5,
        "impact": "HIGH",
        "timeframe": "2-4 Days",
        "default_fixes": [
            "Expand thin content pages into 800+ word comprehensive guides addressing buyer search intent.",
            "Improve scannability with concise paragraphs, bullet points, callout boxes, and subheadings.",
            "Perform keyword gap analysis to capture high-value search queries missed by competitors.",
            "Establish content refresh workflow to maintain accuracy and search relevance.",
        ]
    },
    "ux": {
        "name": "UX / UI & Conversion Rate",
        "target_score": 9.6,
        "impact": "CRITICAL",
        "timeframe": "2-3 Days",
        "default_fixes": [
            "Redesign navigation menu & mobile drawer for seamless, intuitive site exploration.",
            "Optimize form conversion funnels: simplify inputs, add inline validation and clear CTAs.",
            "Configure multi-resolution SVG/PNG favicons and app touch icons for all platforms.",
            "Enhance visual contrast ratios, typography scale, and button hover micro-interactions.",
        ]
    },
    "security": {
        "name": "Security & Site Integrity",
        "target_score": 10.0,
        "impact": "CRITICAL",
        "timeframe": "1 Day",
        "default_fixes": [
            "Enforce full HTTPS SSL/TLS encryption with automatic HTTP-to-HTTPS 301 redirection.",
            "Configure Strict-Transport-Security (HSTS) headers with includeSubDomains and preload.",
            "Deploy security headers: X-Content-Type-Options, X-Frame-Options, and Content-Security-Policy (CSP).",
            "Set up automated domain reputation monitoring and malware defense integration.",
        ]
    },
    "compliance": {
        "name": "Compliance & Accessibility",
        "target_score": 9.6,
        "impact": "HIGH",
        "timeframe": "1-2 Days",
        "default_fixes": [
            "Draft and link comprehensive Privacy Policy and Terms of Service legal documents.",
            "Deploy GDPR / CCPA compliant cookie consent banner with granular user consent management.",
            "Remediate WCAG 2.1 AA accessibility issues: screen-reader ARIA tags, contrast, keyboard focus.",
            "Set HTML lang attribute and structural landmark tags across all templates.",
        ]
    },
    "local_seo": {
        "name": "Local SEO & Presence",
        "target_score": 9.5,
        "impact": "MEDIUM",
        "timeframe": "1 Day",
        "default_fixes": [
            "Implement LocalBusiness Schema.org markup including NAP, operating hours, and coordinates.",
            "Embed responsive interactive Google Map on contact and store locator pages.",
            "Synchronize Google Business Profile details (NAP) with website footer and contact data.",
            "Audit and align directory listings (Yelp, BBB, Apple Maps) for citation consistency.",
        ]
    },
    "analytics": {
        "name": "Analytics & Tracking",
        "target_score": 10.0,
        "impact": "HIGH",
        "timeframe": "1 Day",
        "default_fixes": [
            "Install Google Analytics 4 (GA4) with custom conversion event tracking (forms, phone clicks, leads).",
            "Deploy Google Tag Manager (GTM) for centralized, fast script management.",
            "Configure ad tracking pixels: Meta (Facebook) Pixel, LinkedIn Insight Tag, Google Ads tag.",
            "Integrate Microsoft Clarity / Hotjar session recordings and heatmaps for CRO insights.",
        ]
    },
    "competitive": {
        "name": "Competitive & Market Alignment",
        "target_score": 9.5,
        "impact": "MEDIUM",
        "timeframe": "2 Days",
        "default_fixes": [
            "Execute competitor benchmarking report analyzing page speed, domain authority, and keyword overlap.",
            "Implement feature and content gap improvements offered by top 3 industry leaders.",
            "Ensure promotional banners, pricing, and campaign offers are updated across all channels.",
        ]
    }
}


def generate_fix_plan(audit_result):
    """
    Takes an audit result dict and builds a strategic Agency Fix Plan.
    Returns a dict with overall agency target score and category breakdown.
    """
    categories_input = audit_result.get("categories", {})
    plan = {
        "agency_name": "The Social Flys",
        "tagline": "Grow Together",
        "target_overall_score": 9.6,
        "current_overall_score": audit_result.get("overall_score", 5.0),
        "guarantee_text": (
            "The Social Flys 9+ Excellence Blueprint: Our specialized digital agency team will execute "
            "the technical, structural, and marketing optimizations below to elevate every category rating "
            "to 9.0+ and maximize your website's conversion, organic search traffic, and security."
        ),
        "categories": []
    }

    for key, cat_data in categories_input.items():
        name = cat_data.get("name", key.replace("_", " ").title())
        current_score = cat_data.get("score", 5.0)
        checks = cat_data.get("checks", [])

        # Find template
        template = CATEGORY_FIX_TEMPLATES.get(key, {
            "name": name,
            "target_score": 9.5,
            "impact": "HIGH",
            "timeframe": "1-2 Days",
            "default_fixes": ["Perform technical and content optimizations to achieve 9.0+ rating."]
        })

        # Identify specific failed or unverified checks to prioritize
        failed_checks = [c for c in checks if c.get("passed") is False]
        manual_checks = [c for c in checks if c.get("passed") is None]

        priority_fixes = []
        for fc in failed_checks:
            detail = f" — {fc['detail']}" if fc.get("detail") else ""
            priority_fixes.append(f"FIX ISSUE: {fc['label']}{detail}")

        # Combine priority fixes with default agency fixes
        all_fixes = priority_fixes + template["default_fixes"]
        # Deduplicate while preserving order
        unique_fixes = []
        for f in all_fixes:
            if f not in unique_fixes:
                unique_fixes.append(f)

        plan["categories"].append({
            "key": key,
            "name": template["name"],
            "current_score": current_score,
            "target_score": template["target_score"],
            "impact": template["impact"],
            "timeframe": template["timeframe"],
            "status_label": "Fixes Required" if current_score < 9.0 else "Optimal",
            "fixes": unique_fixes[:5]  # Top 5 concise action items
        })

    return plan
