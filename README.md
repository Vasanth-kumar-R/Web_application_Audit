# The Social Flys — Website Audit Tool

*Grow Together.*

A self-hosted web app, branded for **The Social Flys**, that runs a **live
audit of any website**, scores it 1–10 across 8 categories, synthesizes a
**SWOT analysis** from the findings, and exports a branded **PDF report**.

It performs real, automated checks (no fake/random data). Anything that
would require a paid third-party API or human judgment (backlink profiles,
Google Search Console errors, competitor benchmarking, factual accuracy) is
clearly labeled **"manual review"** in the report instead of being guessed at.

---

## What it checks

| Category | Examples of automated checks |
|---|---|
| **Technical Health** | Load time (or real Core Web Vitals via PageSpeed Insights), gzip/brotli compression, mobile viewport tag, robots.txt, sitemap.xml, canonical tag, URL casing/hyphens, redirect chains, broken internal links |
| **SEO** | Title tag length, meta description length, H1 count, header hierarchy, image alt text coverage, next-gen image formats, schema.org / JSON-LD, internal link count, hreflang tags |
| **Social & Sharing** | Open Graph tags (title/description/image/site_name), Twitter/X Card tag, links to 2+ social profiles (Facebook, Instagram, LinkedIn, X, YouTube, TikTok) |
| **Brand Recognition** | Organization schema markup (with logo + `sameAs` social links), "About" page link, copyright/trademark notice, trust signals (testimonials/press mentions). Visual consistency, share-of-voice, and Knowledge Panel presence flagged as manual review |
| **Content Quality** | Word count / thin-content detection, paragraph length (readability). Duplicate content & factual accuracy flagged as manual review |
| **UX / UI** | Navigation element, footer, favicon, form structure. Checkout funnels & visual consistency flagged as manual review |
| **Security** | HTTPS enforced, SSL certificate validity & expiry, HTTP→HTTPS redirect, HSTS / X-Content-Type-Options / CSP headers, real malware/reputation check via VirusTotal |
| **Compliance & Legal** | Privacy Policy link, Terms of Service link, cookie-consent/GDPR mention, `lang` attribute, real WCAG accessibility scan via axe-core |
| **Local SEO** | `LocalBusiness` schema, visible phone number, visible postal address, embedded Google Map. Google Business Profile & NAP-citation consistency flagged as manual review (only meaningfully scored for businesses with a physical location) |
| **Analytics & Tracking** | Google Analytics (GA4), Google Tag Manager, Meta/LinkedIn/TikTok/X pixels, Google Ads conversion tag, Hotjar/Microsoft Clarity heatmap tools |
| **Competitive & Brand** | Always flagged manual — requires Ahrefs/SEMrush/Moz-style API access |
| **SWOT Analysis** | Strengths, Weaknesses, Opportunities and Threats — synthesized automatically from every check result above, not a separate scan |

Each category gets a score from **1–10** based on the percentage of automated
checks that pass. The **Overall Score** is the average of all category scores.
Local SEO in particular will score low for non-local businesses (SaaS, online-only
brands) by design — the report notes this in the relevant check's detail text
rather than hiding the category.

### SWOT Analysis, explained
Rather than a generic template, the SWOT is built directly from what the
scan actually found:
- **Strengths** — passed checks inside categories that scored well
- **Weaknesses** — failed checks in fixable, internal areas (Technical, SEO, Content, UX)
- **Threats** — failed or unverified checks in risk-facing areas (Security, Compliance, Competitive) — framed as external risk exposure, not just a to-do
- **Opportunities** — unresolved items in growth-facing areas (SEO, Content, UX, Analytics), plus quick-win free integrations (see below) that aren't switched on yet

---

## Brand

- **Logo & wordmark**: `static/img/logo.png` (full lockup) and `static/img/bird.png`
  (the origami bird mark alone, background removed) — both sourced from the
  brand assets provided for this build.
- **Palette**: black canvas (`#0a0a0a`), warm white text (`#f3f2ec`), signal
  yellow accent (`#d6d23c`) — sampled from the logo's "Grow Together" tagline.
- **Type**: [Patrick Hand](https://fonts.google.com/specimen/Patrick+Hand)
  (Google Font) for the wordmark and headings, to match the logo's
  handwritten/marker style, paired with **Inter** for body text and UI.
- The PDF report opens on a matching black branded cover page, then switches
  to a light background for the rest of the report (print-friendly, saves ink).

---

## Project structure

```
website_audit_tool/
├── app.py                  # Flask app (routes, PDF download)
├── requirements.txt
├── .env.example             # Copy to .env and add optional API keys
├── utils/
│   ├── audit.py             # The audit engine — all live checks live here
│   ├── swot.py               # Synthesizes the SWOT analysis from audit results
│   ├── pagespeed.py          # Optional: real Core Web Vitals (PageSpeed Insights)
│   ├── accessibility.py      # Optional: real WCAG scan (axe-core + Playwright)
│   ├── virustotal.py         # Optional: real malware/reputation check
│   └── pdf_generator.py      # Builds the branded PDF report with reportlab
├── templates/
│   ├── index.html           # URL input form
│   └── report.html          # Results page (scores + SWOT + findings)
├── static/
│   ├── style.css             # Brand design system (black / white / yellow)
│   ├── img/
│   │   ├── logo.png           # Full "The Social Flys" lockup
│   │   ├── bird.png           # Origami bird mark, transparent background
│   │   └── favicon.png
│   └── vendor/
│       └── axe.min.js         # Bundled axe-core (MPL-2.0), no CDN needed
└── reports/                  # Generated PDFs are written here at runtime
```

---

## Libraries used

| Library | Why |
|---|---|
| **Flask** | Web server / routing / templates |
| **requests** | Fetches the target page, robots.txt, sitemap.xml, HTTP→HTTPS redirect check |
| **beautifulsoup4** + **lxml** | HTML parsing (tags, meta, headers, links, images, schema) |
| **reportlab** | Generates the PDF report (tables, styled text, score colors) |
| **tldextract** | Included for future domain/subdomain-aware features (not required by core checks, safe to remove if unused) |
| Python **ssl** / **socket** (standard library) | Validates the live SSL certificate and expiry date |

---

## Making it "real": optional free integrations

Out of the box, three areas use approximations instead of full external
data. You can upgrade each one for free — the app works fine without
them (it just shows a manual-review note), and upgrades to a real,
live check the moment you configure it. Nothing here is faked either
way; these are opt-in upgrades to accuracy, not a switch between fake
and real data.

| Upgrade | Replaces | Cost | Setup |
|---|---|---|---|
| **Google PageSpeed Insights** | Response-time proxy for speed → real Core Web Vitals (LCP, CLS, Total Blocking Time, Lighthouse score) | Free, 25,000 req/day | Get a key at [developers.google.com/speed/docs/insights/v5/get-started](https://developers.google.com/speed/docs/insights/v5/get-started), then set `GOOGLE_PSI_API_KEY` |
| **axe-core** (bundled locally, no CDN needed) | WCAG manual-review note → real detected violations (critical/serious/moderate/minor) | Free, no key needed | `pip install playwright` then `playwright install chromium` |
| **VirusTotal** | Malware manual-review note → real reputation data from 70+ security vendors | Free, 4 req/min, 500/day | Sign up at [virustotal.com](https://www.virustotal.com), copy your API key from your profile, set `VT_API_KEY` |

### How to set the API keys
1. Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   ```
2. Open `.env` and paste in your keys:
   ```
   GOOGLE_PSI_API_KEY=your-key-here
   VT_API_KEY=your-key-here
   ```
3. That's it — `app.py` loads `.env` automatically via `python-dotenv`
   on startup. No key set for something? That check just falls back
   to a manual-review note, same as before.

### Still gated behind a paid subscription (not included)
Backlink profiles, domain authority, and competitor benchmarking
(Ahrefs/SEMrush/Moz) and private-account data you don't have OAuth
access to (a specific site's Google Search Console or GA4 property)
genuinely require a paid plan or the site owner's login — there's no
free public equivalent, so these stay as manual-review items.

---

## Setup & run instructions

### 1. Requirements
- Python 3.9+
- Internet access (the tool makes live HTTP requests to whatever URL you audit)

### 2. Unzip and enter the project
```bash
unzip website_audit_tool.zip
cd website_audit_tool
```

### 3. Create a virtual environment (recommended)
```bash
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
```

### 4. Install dependencies
```bash
pip install -r requirements.txt
```

### 5. Run the app
```bash
python app.py
```

You should see:
```
 * Running on http://0.0.0.0:5000
```

### 6. Use it
Open **http://localhost:5000** in your browser, enter a URL (e.g.
`example.com` or `https://example.com`), and click **Run audit**.

- The results page shows every category's score and a full checklist of
  passed/failed/manual items.
- Click **Download PDF report** to generate and download a formatted PDF
  copy of the same report.

### 7. (Optional) Use it as a JSON API
There's also a JSON endpoint for integrating into other tools/scripts:

```bash
curl -X POST http://localhost:5000/api/audit \
  -H "Content-Type: application/json" \
  -d '{"url": "example.com"}'
```

This returns the full audit result (all categories, checks, scores) as JSON,
plus a `report_id` you can use with `/download-pdf/<report_id>` to fetch the
matching PDF.

---

## Notes, limits & how to extend

- **In-memory storage**: audit results are kept in memory (a Python dict) so
  the PDF can be regenerated on demand. Restarting the server clears past
  reports. For production use, swap `RESULTS = {}` in `app.py` for a real
  database or Redis cache.
- **Broken link checking** samples up to 12 internal links per page (not the
  whole site) to keep response times reasonable. Increase
  `MAX_LINKS_TO_CHECK` in `utils/audit.py` if you want deeper (slower) scans.
- **Core Web Vitals (LCP/INP/CLS)**: true field/lab data requires a real
  browser (e.g. Google PageSpeed Insights API or Lighthouse/Puppeteer). The
  current "Technical Health" score approximates speed using raw HTTP response
  time. To get real Core Web Vitals, add a call to the free
  [PageSpeed Insights API](https://developers.google.com/speed/docs/insights/v5/get-started)
  inside `utils/audit.py`.
- **Full-site crawling**: this audits a single URL per run. To crawl an
  entire site, wrap `run_audit()` in a loop over sitemap URLs.
- **Backlinks / competitor data / GSC errors**: these need paid API keys
  (Ahrefs, SEMrush, Moz, or Google Search Console OAuth). The code marks
  these as manual-review items rather than fabricating numbers — plug in
  those APIs inside `utils/audit.py` if you have access.
- **Deploying publicly**: run behind `gunicorn`/`waitress` instead of the
  Flask dev server, e.g.:
  ```bash
  pip install gunicorn
  gunicorn -w 2 -b 0.0.0.0:5000 app:app
  ```

---

## License
Use, modify, and extend freely for your own projects.
