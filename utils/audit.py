"""
Website Audit Engine
---------------------
Performs real, live checks against a target URL across marketing,
technical, and compliance categories: Technical Health, SEO, Social &
Sharing, Brand Recognition, Content Quality, UX/UI, Security,
Compliance, Local SEO, Analytics & Tracking, and Competitive & Brand
Alignment.

Each category returns a score from 1-10 plus a list of findings
(passed checks and issues found). An overall score is the average
of all category scores.

NOTE: Some checks that require paid/authenticated third-party data
(e.g. full backlink profiles, Google Search Console crawl errors,
competitor benchmarking, Google Business Profile data, GA4 event-level
conversion tracking) cannot be measured from a single anonymous HTTP
request. Those items are marked as "Manual / API required" in the
results rather than faked.
"""

import re
import ssl
import socket
import json
import time
from datetime import datetime
from urllib.parse import urlparse, urljoin

import requests
from bs4 import BeautifulSoup

from utils import pagespeed
from utils import accessibility
from utils import virustotal
from utils.swot import generate_swot

USER_AGENT = "Mozilla/5.0 (compatible; WebsiteAuditBot/1.0; +https://example.com/bot)"
TIMEOUT = 8
MAX_LINKS_TO_CHECK = 12


def clamp_score(x, lo=1, hi=10):
    return max(lo, min(hi, round(x, 1)))


def normalize_url(url):
    url = url.strip()
    if not re.match(r"^https?://", url, re.I):
        url = "https://" + url
    return url


def parse_ld_json(soup):
    """Parses every JSON-LD block on the page into plain dicts, flattening
    @graph wrappers and arrays. Silently skips malformed blocks."""
    schemas = []
    for tag in soup.find_all("script", attrs={"type": "application/ld+json"}):
        try:
            data = json.loads(tag.string or tag.get_text())
        except Exception:
            continue
        items = data if isinstance(data, list) else [data]
        for item in items:
            if isinstance(item, dict) and isinstance(item.get("@graph"), list):
                schemas.extend([g for g in item["@graph"] if isinstance(g, dict)])
            elif isinstance(item, dict):
                schemas.append(item)
    return schemas


def schema_types(schemas):
    types = set()
    for s in schemas:
        t = s.get("@type")
        if isinstance(t, list):
            types.update(str(x) for x in t)
        elif isinstance(t, str):
            types.add(t)
    return types


class Category:
    """Helper to accumulate pass/fail checks and compute a 1-10 score."""

    def __init__(self, name):
        self.name = name
        self.checks = []  # list of (label, passed(bool or None), detail)

    def add(self, label, passed, detail=""):
        self.checks.append({"label": label, "passed": passed, "detail": detail})

    def score(self):
        scored = [c for c in self.checks if c["passed"] is not None]
        if not scored:
            return 5.0
        pts = sum(1 for c in scored if c["passed"])
        pct = pts / len(scored)
        return clamp_score(1 + pct * 9)

    def to_dict(self):
        return {
            "name": self.name,
            "score": self.score(),
            "checks": self.checks,
        }


def fetch(url):
    start = time.time()
    resp = requests.get(
        url,
        headers={"User-Agent": USER_AGENT},
        timeout=TIMEOUT,
        allow_redirects=True,
    )
    elapsed = time.time() - start
    return resp, elapsed


def check_ssl_cert(hostname, port=443):
    try:
        ctx = ssl.create_default_context()
        with socket.create_connection((hostname, port), timeout=TIMEOUT) as sock:
            with ctx.wrap_socket(sock, server_hostname=hostname) as ssock:
                cert = ssock.getpeercert()
                not_after = cert.get("notAfter")
                expiry = datetime.strptime(not_after, "%b %d %H:%M:%S %Y %Z")
                days_left = (expiry - datetime.utcnow()).days
                return True, days_left
    except Exception:
        return False, None


def run_audit(raw_url):
    url = normalize_url(raw_url)
    parsed = urlparse(url)
    hostname = parsed.netloc.split(":")[0]

    result = {
        "url": url,
        "audited_at": datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"),
        "categories": {},
        "overall_score": None,
        "error": None,
    }

    try:
        resp, load_time = fetch(url)
    except requests.exceptions.SSLError as e:
        result["error"] = f"SSL error connecting to site: {e}"
        return result
    except requests.exceptions.RequestException as e:
        result["error"] = f"Could not reach site: {e}"
        return result

    html = resp.text
    soup = BeautifulSoup(html, "lxml")
    body_text = soup.get_text(separator=" ", strip=True)
    text_lower = body_text.lower()
    footer = soup.find("footer")
    ld_schemas = parse_ld_json(soup)
    ld_types = schema_types(ld_schemas)

    # ---------------- TECHNICAL HEALTH ----------------
    tech = Category("Technical Health")

    psi_data = pagespeed.get_core_web_vitals(url) if pagespeed.is_configured() else None

    if psi_data and not psi_data.get("error"):
        # Real Core Web Vitals from Google PageSpeed Insights (Lighthouse)
        tech.add(
            "Lighthouse performance score (PageSpeed Insights)",
            psi_data["performance_score"] >= 50,
            f"{psi_data['performance_score']}/100 (mobile)",
        )
        if psi_data.get("lcp_seconds") is not None:
            tech.add(
                "Largest Contentful Paint (LCP) under 2.5s",
                psi_data["lcp_seconds"] <= 2.5,
                f"{psi_data['lcp_seconds']}s (Google's 'good' threshold is \u2264 2.5s)",
            )
        if psi_data.get("cls") is not None:
            tech.add(
                "Cumulative Layout Shift (CLS) under 0.1",
                psi_data["cls"] <= 0.1,
                f"{psi_data['cls']} (Google's 'good' threshold is \u2264 0.1)",
            )
        if psi_data.get("tbt_ms") is not None:
            tech.add(
                "Total Blocking Time under 200ms (proxy for INP)",
                psi_data["tbt_ms"] <= 200,
                f"{psi_data['tbt_ms']}ms \u2014 real INP needs field data from Chrome UX Report",
            )
    elif psi_data and psi_data.get("error"):
        tech.add("Core Web Vitals (PageSpeed Insights)", None, f"PSI lookup failed: {psi_data['error']}")
        tech.add("Page load time under 2.5s (fallback proxy)", load_time < 2.5, f"{load_time:.2f}s raw response time")
    else:
        tech.add("Page load time under 2.5s (proxy \u2014 set GOOGLE_PSI_API_KEY for real Core Web Vitals)",
                  load_time < 2.5, f"{load_time:.2f}s raw response time")
        tech.add("Page load time under 4s (proxy)", load_time < 4.0, f"{load_time:.2f}s raw response time")

    content_encoding = resp.headers.get("Content-Encoding", "")
    tech.add("Compression enabled (gzip/br)", content_encoding in ("gzip", "br", "deflate"),
              content_encoding or "No Content-Encoding header found")

    viewport = soup.find("meta", attrs={"name": "viewport"})
    tech.add("Mobile viewport meta tag present", viewport is not None,
              viewport.get("content") if viewport else "Missing <meta name='viewport'>")

    # robots.txt
    try:
        robots_resp = requests.get(urljoin(url, "/robots.txt"), headers={"User-Agent": USER_AGENT}, timeout=TIMEOUT)
        robots_ok = robots_resp.status_code == 200 and len(robots_resp.text.strip()) > 0
    except requests.exceptions.RequestException:
        robots_ok = False
    tech.add("robots.txt present", robots_ok)

    # sitemap.xml
    try:
        sitemap_resp = requests.get(urljoin(url, "/sitemap.xml"), headers={"User-Agent": USER_AGENT}, timeout=TIMEOUT)
        sitemap_ok = sitemap_resp.status_code == 200 and (
            "<urlset" in sitemap_resp.text or "<sitemapindex" in sitemap_resp.text
        )
    except requests.exceptions.RequestException:
        sitemap_ok = False
    tech.add("XML sitemap present", sitemap_ok)

    canonical = soup.find("link", attrs={"rel": "canonical"})
    tech.add("Canonical tag present", canonical is not None)

    # URL structure
    path = parsed.path
    url_lower_ok = path == path.lower()
    url_underscore_ok = "_" not in path
    tech.add("URL is lowercase", url_lower_ok, path)
    tech.add("URL uses hyphens, not underscores", url_underscore_ok, path)

    # redirect chain
    n_redirects = len(resp.history)
    tech.add("No excessive redirect chains (<=1)", n_redirects <= 1, f"{n_redirects} redirect(s) followed")

    # broken links (sample)
    links = [a.get("href") for a in soup.find_all("a", href=True)]
    internal_links = []
    for href in links:
        full = urljoin(url, href)
        if urlparse(full).netloc == parsed.netloc and full not in internal_links:
            internal_links.append(full)
    sample = internal_links[:MAX_LINKS_TO_CHECK]
    broken = []
    for link in sample:
        try:
            r = requests.head(link, headers={"User-Agent": USER_AGENT}, timeout=5, allow_redirects=True)
            if r.status_code >= 400:
                r2 = requests.get(link, headers={"User-Agent": USER_AGENT}, timeout=5)
                if r2.status_code >= 400:
                    broken.append((link, r2.status_code))
            elif r.status_code == 405:
                pass
        except requests.exceptions.RequestException:
            broken.append((link, "unreachable"))
    tech.add(
        f"No broken internal links (sampled {len(sample)} of {len(internal_links)})",
        len(broken) == 0,
        "; ".join(f"{l} ({c})" for l, c in broken[:5]) if broken else "All sampled links OK",
    )

    result["categories"]["technical"] = tech.to_dict()

    # ---------------- SEO ----------------
    seo = Category("SEO")
    title_tag = soup.find("title")
    title_text = title_tag.text.strip() if title_tag else ""
    seo.add("Title tag present", bool(title_text))
    seo.add("Title tag length 10-60 chars", 10 <= len(title_text) <= 60, f"{len(title_text)} chars: \"{title_text[:70]}\"")

    meta_desc = soup.find("meta", attrs={"name": "description"})
    desc_text = meta_desc.get("content", "").strip() if meta_desc else ""
    seo.add("Meta description present", bool(desc_text))
    seo.add("Meta description length 50-160 chars", 50 <= len(desc_text) <= 160, f"{len(desc_text)} chars")

    h1s = soup.find_all("h1")
    seo.add("Exactly one H1 tag", len(h1s) == 1, f"{len(h1s)} H1 tag(s) found")

    headers_found = any(soup.find_all(f"h{i}") for i in range(2, 7))
    seo.add("Subheadings (H2-H6) used", headers_found)

    imgs = soup.find_all("img")
    imgs_missing_alt = [i for i in imgs if not i.get("alt", "").strip()]
    seo.add(
        "Images have alt text",
        len(imgs) == 0 or len(imgs_missing_alt) / max(len(imgs), 1) < 0.2,
        f"{len(imgs_missing_alt)} of {len(imgs)} images missing alt text",
    )

    modern_img_formats = any(
        (src.get("src", "").lower().endswith((".webp", ".avif")) if src else False)
        for src in imgs
    )
    seo.add("Next-gen image formats (WebP/AVIF) in use", modern_img_formats or len(imgs) == 0,
              "No WebP/AVIF images detected" if not modern_img_formats else "Found next-gen formats")

    schema_tags = soup.find_all("script", attrs={"type": "application/ld+json"})
    seo.add("Structured data (schema.org) present", len(schema_tags) > 0, f"{len(schema_tags)} JSON-LD block(s) found")

    seo.add("Sufficient internal links for equity flow", len(internal_links) >= 5, f"{len(internal_links)} internal links found")

    hreflang_tags = soup.find_all("link", attrs={"rel": "alternate", "hreflang": True})
    seo.add(
        "hreflang tags for international/multi-language targeting",
        True if hreflang_tags else None,
        f"{len(hreflang_tags)} hreflang tag(s) found" if hreflang_tags else "None found \u2014 only relevant if targeting multiple countries/languages",
    )

    result["categories"]["seo"] = seo.to_dict()

    # ---------------- SOCIAL & SHARING ----------------
    social = Category("Social & Sharing")

    og_title = soup.find("meta", property="og:title")
    og_desc = soup.find("meta", property="og:description")
    og_image = soup.find("meta", property="og:image")
    og_site_name = soup.find("meta", property="og:site_name")

    social.add("Open Graph title tag (og:title)", og_title is not None)
    social.add("Open Graph description tag (og:description)", og_desc is not None)
    social.add(
        "Open Graph image tag (og:image)",
        og_image is not None,
        "Set \u2014 controls the preview image when shared on Facebook/LinkedIn" if og_image
        else "Missing \u2014 shared links will show no preview image, hurting click-through",
    )
    social.add("Site name declared (og:site_name)", og_site_name is not None)

    twitter_card = soup.find("meta", attrs={"name": "twitter:card"})
    social.add("Twitter/X Card tag present", twitter_card is not None)

    social_platform_patterns = {
        "Facebook": ("facebook.com",),
        "Instagram": ("instagram.com",),
        "LinkedIn": ("linkedin.com",),
        "X / Twitter": ("twitter.com", "x.com"),
        "YouTube": ("youtube.com",),
        "TikTok": ("tiktok.com",),
    }
    all_hrefs = " ".join(a.get("href", "") for a in soup.find_all("a", href=True))
    linked_platforms = [
        name for name, patterns in social_platform_patterns.items()
        if any(p in all_hrefs for p in patterns)
    ]
    social.add(
        "Links to at least 2 social profiles",
        len(linked_platforms) >= 2,
        f"Found: {', '.join(linked_platforms)}" if linked_platforms else "No social profile links found on the page",
    )

    social.add(
        "Manual review: posting cadence & engagement on social accounts",
        None,
        "Requires checking the live social accounts or a social listening tool",
    )

    result["categories"]["social"] = social.to_dict()

    # ---------------- BRAND RECOGNITION ----------------
    brand = Category("Brand Recognition")

    org_types = {t for t in ld_types if "Organization" in t or "LocalBusiness" in t or t == "Corporation"}
    has_org_schema = bool(org_types)
    org_obj = next(
        (s for s in ld_schemas if (
            s.get("@type") in org_types
            or (isinstance(s.get("@type"), list) and org_types & set(s.get("@type")))
        )),
        None,
    )
    brand.add(
        "Organization schema markup present",
        has_org_schema,
        f"Type(s) found: {', '.join(org_types)}" if org_types else "No Organization/LocalBusiness schema found",
    )

    has_logo_in_schema = bool(org_obj and org_obj.get("logo"))
    brand.add(
        "Organization schema includes a logo",
        has_logo_in_schema if has_org_schema else None,
        "Helps Google show your logo in the Knowledge Panel and search results" if has_org_schema
        else "No Organization schema to check \u2014 add one to unlock this",
    )

    same_as = org_obj.get("sameAs") if org_obj else None
    same_as_count = len(same_as) if isinstance(same_as, list) else (1 if same_as else 0)
    brand.add(
        "Organization schema links official social profiles (sameAs)",
        (same_as_count >= 2) if has_org_schema else None,
        f"{same_as_count} sameAs link(s) found" if has_org_schema else "No Organization schema to check",
    )

    about_link = any(re.search(r"\babout\b", (a.get_text() or ""), re.I) for a in soup.find_all("a"))
    brand.add("\"About\" / brand story page linked in navigation", about_link)

    footer_text_lower = footer.get_text(" ", strip=True).lower() if footer else ""
    has_copyright = bool(re.search(r"\u00a9|copyright|all rights reserved", footer_text_lower))
    brand.add(
        "Copyright / trademark notice in footer",
        has_copyright if footer else None,
        "No <footer> element found to check" if not footer else None,
    )

    trust_keywords = ["testimonial", "as seen on", "featured in", "our clients", "trusted by", "case stud"]
    has_trust_signals = any(k in text_lower for k in trust_keywords)
    brand.add(
        "Trust signals present (testimonials, press mentions, client logos)",
        has_trust_signals,
    )

    brand.add(
        "Manual review: visual brand consistency (logo, colors, fonts across pages)",
        None,
        "Requires manual review across multiple pages",
    )
    brand.add(
        "Manual review: brand share-of-voice / mentions across the web",
        None,
        "Requires a brand-monitoring tool (Google Alerts, Mention, Brand24)",
    )
    brand.add(
        "Manual review: Google Knowledge Panel presence",
        None,
        "Search the brand name on Google to check \u2014 influenced by Wikipedia/Wikidata + sameAs schema",
    )

    result["categories"]["brand"] = brand.to_dict()

    # ---------------- CONTENT QUALITY ----------------
    content = Category("Content Quality")
    word_count = len(re.findall(r"\b\w+\b", body_text))
    content.add("Page has substantial content (300+ words)", word_count >= 300, f"{word_count} words")
    content.add("Page is not extremely thin (100+ words)", word_count >= 100, f"{word_count} words")

    paragraphs = soup.find_all("p")
    avg_len = (
        sum(len(p.get_text()) for p in paragraphs) / len(paragraphs) if paragraphs else 0
    )
    content.add("Paragraphs are reasonably concise (readability)", avg_len < 500 if paragraphs else None,
                f"Average paragraph length: {avg_len:.0f} chars")

    content.add("Manual review: factual accuracy & up-to-date info", None, "Requires human/editorial review")
    content.add("Manual review: duplicate content across pages/sites", None, "Requires Copyscape/Siteliner or similar tool")
    content.add("Manual review: content gaps vs buyer journey", None, "Requires content/keyword-gap analysis tool")

    result["categories"]["content"] = content.to_dict()

    # ---------------- UX / UI ----------------
    ux = Category("UX / UI")
    nav = soup.find("nav") or soup.find(attrs={"role": "navigation"})
    ux.add("Navigation element present", nav is not None)

    forms = soup.find_all("form")
    ux.add("Forms present are structured with inputs", all(f.find("input") for f in forms) if forms else None,
           f"{len(forms)} form(s) found" if forms else "No forms detected on page")

    ux.add("Footer present", footer is not None)

    has_favicon = soup.find("link", rel=lambda x: x and "icon" in x.lower())
    ux.add("Favicon defined", has_favicon is not None)

    ux.add("Manual review: checkout / conversion funnel", None, "Requires manual click-through testing")
    ux.add("Manual review: visual brand consistency", None, "Requires manual/visual review across pages")
    ux.add("Manual review: interactive elements (sliders, popups)", None, "Requires manual/browser testing")

    result["categories"]["ux"] = ux.to_dict()

    # ---------------- SECURITY ----------------
    security = Category("Security")
    is_https = parsed.scheme == "https"
    security.add("Site served over HTTPS", is_https)

    if is_https:
        valid_cert, days_left = check_ssl_cert(hostname)
        security.add("Valid SSL certificate", valid_cert,
                      f"{days_left} days until expiry" if valid_cert else "Could not validate certificate")
    else:
        security.add("Valid SSL certificate", False, "Site is not using HTTPS")

    # http -> https redirect check
    try:
        http_url = "http://" + hostname + parsed.path
        r_http = requests.get(http_url, headers={"User-Agent": USER_AGENT}, timeout=TIMEOUT, allow_redirects=True)
        redirects_to_https = r_http.url.startswith("https://")
    except requests.exceptions.RequestException:
        redirects_to_https = None
    security.add("HTTP forces redirect to HTTPS", redirects_to_https)

    headers = resp.headers
    security.add("HSTS header (Strict-Transport-Security)", "Strict-Transport-Security" in headers)
    security.add("X-Content-Type-Options header", "X-Content-Type-Options" in headers)
    security.add("Content-Security-Policy or X-Frame-Options header",
                 ("Content-Security-Policy" in headers) or ("X-Frame-Options" in headers))

    security.add("Manual review: CMS/plugin version updates", None, "Requires backend/admin access")

    if virustotal.is_configured():
        vt_result = virustotal.check_domain_reputation(hostname)
        if vt_result and not vt_result.get("error"):
            security.add(
                "No malicious flags on domain (VirusTotal)",
                vt_result["malicious"] == 0,
                f"{vt_result['malicious']} of {vt_result['total_engines']} security vendors flag this domain as malicious",
            )
            security.add(
                "No suspicious flags on domain (VirusTotal)",
                vt_result["suspicious"] == 0,
                f"{vt_result['suspicious']} of {vt_result['total_engines']} vendors flag this domain as suspicious",
            )
        elif vt_result and vt_result.get("error"):
            security.add("Malware/reputation scan (VirusTotal)", None, f"Lookup failed: {vt_result['error']}")
    else:
        security.add(
            "Manual review: malware scan",
            None,
            "Set VT_API_KEY env var (free at virustotal.com) to enable this automatically",
        )

    result["categories"]["security"] = security.to_dict()

    # ---------------- COMPLIANCE & LEGAL ----------------
    compliance = Category("Compliance & Legal")
    has_privacy_link = any("privacy" in (a.get_text() or "").lower() for a in soup.find_all("a"))
    compliance.add("Privacy Policy link found", has_privacy_link)

    has_terms_link = any(
        ("terms" in (a.get_text() or "").lower()) or ("conditions" in (a.get_text() or "").lower())
        for a in soup.find_all("a")
    )
    compliance.add("Terms of Service link found", has_terms_link)

    cookie_keywords = ["cookie", "gdpr", "consent"]
    has_cookie_mention = any(k in text_lower for k in cookie_keywords) or bool(
        soup.find(attrs={"class": re.compile("cookie", re.I)})
    )
    compliance.add("Cookie consent / GDPR notice present", has_cookie_mention)

    html_tag = soup.find("html")
    compliance.add("Language attribute set (lang=)", bool(html_tag and html_tag.get("lang")))

    if accessibility.is_available():
        axe_result = accessibility.run_axe_audit(url)
        if axe_result and not axe_result.get("error"):
            compliance.add(
                "No critical accessibility violations (axe-core)",
                axe_result["critical_count"] == 0,
                f"{axe_result['critical_count']} critical, {axe_result['serious_count']} serious "
                f"of {axe_result['violation_count']} total violations found",
            )
            compliance.add(
                "No serious accessibility violations (axe-core)",
                axe_result["serious_count"] == 0,
                "; ".join(
                    f"{v['id']} ({v['impact']}, {v['node_count']} elements)"
                    for v in axe_result["violations"][:5]
                ) or "No violations found",
            )
        elif axe_result and axe_result.get("error"):
            compliance.add("WCAG accessibility scan (axe-core)", None, f"Scan failed: {axe_result['error']}")
        else:
            compliance.add("WCAG accessibility scan (axe-core)", None,
                            "Run: playwright install chromium")
    else:
        compliance.add(
            "Manual review: full WCAG accessibility audit",
            None,
            "Install with: pip install playwright && playwright install chromium",
        )

    result["categories"]["compliance"] = compliance.to_dict()

    # ---------------- LOCAL SEO ----------------
    local = Category("Local SEO")

    local_biz_types = {
        t for t in ld_types
        if "LocalBusiness" in t or t in (
            "Restaurant", "Store", "ProfessionalService", "MedicalBusiness", "HomeAndConstructionBusiness",
        )
    }
    has_local_schema = bool(local_biz_types)
    local.add(
        "LocalBusiness schema markup present",
        has_local_schema,
        f"Type(s) found: {', '.join(local_biz_types)}" if local_biz_types
        else "None found \u2014 only relevant for businesses with a physical location",
    )

    phone_found = bool(re.search(r"(\+?\d[\d\-\s\(\)]{7,}\d)", body_text))
    local.add("Phone number visible on page", phone_found)

    address_found = bool(re.search(
        r"\b\d{1,5}\s+[\w\s]{2,30}\b(street|st\.|avenue|ave\.|road|rd\.|suite|ste\.|blvd|drive|dr\.)\b",
        body_text, re.I,
    ))
    local.add("Postal address visible on page", address_found)

    has_map_embed = any("google.com/maps" in (iframe.get("src") or "") for iframe in soup.find_all("iframe"))
    local.add("Embedded Google Map found", has_map_embed)

    local.add(
        "Manual review: Google Business Profile completeness & reviews",
        None,
        "Requires the Google Business Profile API or a manual check of the listing",
    )
    local.add(
        "Manual review: NAP consistency across directories",
        None,
        "Requires a citation-tracking tool (e.g. Moz Local, BrightLocal) across Yelp, BBB, etc.",
    )

    result["categories"]["local_seo"] = local.to_dict()

    # ---------------- ANALYTICS & TRACKING ----------------
    analytics = Category("Analytics & Tracking")
    scripts = soup.find_all("script")
    script_srcs = " ".join([s.get("src", "") for s in scripts]) + " ".join([s.string or "" for s in scripts if s.string])

    has_ga4 = bool(re.search(r"gtag\(|googletagmanager\.com/gtag|G-[A-Z0-9]{6,}", script_srcs))
    analytics.add("Google Analytics (GA4) detected", has_ga4)

    has_gtm = "googletagmanager.com/gtm.js" in script_srcs or "GTM-" in script_srcs
    analytics.add("Google Tag Manager detected", has_gtm)

    has_pixel = bool(re.search(r"connect\.facebook\.net|fbq\(", script_srcs))
    analytics.add("Meta/Facebook Pixel detected", has_pixel or None if not has_pixel else True,
                  "Not detected (optional)" if not has_pixel else "Detected")

    has_linkedin = "snap.licdn.com" in script_srcs or "_linkedin_partner_id" in script_srcs
    analytics.add("LinkedIn Insight Tag detected", True if has_linkedin else None,
                  "Detected" if has_linkedin else "Not detected (optional \u2014 useful for B2B retargeting)")

    has_tiktok = "analytics.tiktok.com" in script_srcs or "ttq.load" in script_srcs
    analytics.add("TikTok Pixel detected", True if has_tiktok else None,
                  "Detected" if has_tiktok else "Not detected (optional)")

    has_x_pixel = "static.ads-twitter.com" in script_srcs or "twq(" in script_srcs
    analytics.add("X (Twitter) Pixel detected", True if has_x_pixel else None,
                  "Detected" if has_x_pixel else "Not detected (optional)")

    has_google_ads = bool(re.search(r"AW-\d{6,}", script_srcs)) or "googleadservices.com" in script_srcs
    analytics.add("Google Ads conversion tag detected", True if has_google_ads else None,
                  "Detected" if has_google_ads else "Not detected (needed if running Google Ads campaigns)")

    has_heatmap = "static.hotjar.com" in script_srcs or "clarity.ms" in script_srcs
    analytics.add("Session recording / heatmap tool detected (Hotjar/Clarity)", True if has_heatmap else None,
                  "Detected" if has_heatmap else "Not detected \u2014 valuable for CRO and UX research")

    analytics.add("Manual review: conversion goal / event tracking accuracy", None, "Requires GA4/GTM admin access to verify")
    analytics.add("Manual review: funnel drop-off analysis", None, "Requires analytics account access")

    result["categories"]["analytics"] = analytics.to_dict()

    # ---------------- COMPETITIVE & BRAND (flagged manual) ----------------
    competitive = Category("Competitive & Brand Alignment")
    competitive.add("Manual review: competitor benchmarking (speed, DA, rankings)", None, "Requires Ahrefs/SEMrush/Moz API")
    competitive.add("Manual review: feature gap analysis vs competitors", None, "Requires manual competitor review")
    competitive.add("Manual review: outdated branding / expired promo codes", None, "Requires manual content review")
    result["categories"]["competitive"] = competitive.to_dict()

    # ---------------- OVERALL ----------------
    scores = [c["score"] for c in result["categories"].values()]
    result["overall_score"] = clamp_score(sum(scores) / len(scores))

    result["meta"] = {
        "status_code": resp.status_code,
        "load_time_seconds": round(load_time, 2),
        "word_count": word_count,
        "internal_links_found": len(internal_links),
        "images_found": len(imgs),
    }

    result["integrations"] = {
        "pagespeed_insights": "configured" if pagespeed.is_configured() else "not configured (set GOOGLE_PSI_API_KEY)",
        "axe_accessibility": "available" if accessibility.is_available() else "not available (pip install playwright && playwright install chromium)",
        "virustotal": "configured" if virustotal.is_configured() else "not configured (set VT_API_KEY)",
    }

    result["swot"] = generate_swot(result)
    from utils.fix_plan import generate_fix_plan
    result["fix_plan"] = generate_fix_plan(result)

    return result
