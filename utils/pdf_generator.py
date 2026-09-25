"""
Generates a polished, branded PDF audit report from the audit result
dict produced by utils.audit.run_audit().

Matches the web application design 1:1:
- Dark sleek canvas (#0a0a0a background across ALL pages)
- Subtle logo bird outline watermark on background
- Signal yellow (#d6d23c) accents and crisp white typography
- Comprehensive Agency Fix Plan ("What We Will Fix to Reach 9+ Rating Breakdown")
"""

import os

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak,
    Image,
    KeepTogether,
)

BRAND_BLACK = colors.HexColor("#0a0a0a")
BRAND_PANEL = colors.HexColor("#141414")
BRAND_PANEL_RAISED = colors.HexColor("#1b1b1b")
BRAND_LINE = colors.HexColor("#2a2a2a")
BRAND_YELLOW = colors.HexColor("#d6d23c")
BRAND_YELLOW_DIM = colors.HexColor("#b5b12f")
BRAND_WHITE = colors.HexColor("#f3f2ec")
BRAND_GREY = colors.HexColor("#9a9a93")
BRAND_GREY_DIM = colors.HexColor("#6d6d67")
BRAND_GREEN = colors.HexColor("#5bb582")
BRAND_RED = colors.HexColor("#e2685a")

STATIC_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "static", "img")
LOGO_PATH = os.path.join(STATIC_DIR, "logo.png")
BIRD_PATH = os.path.join(STATIC_DIR, "bird.png")
WATERMARK_PATH = os.path.join(STATIC_DIR, "bird_watermark.png")


def score_color(score):
    if score >= 8:
        return BRAND_GREEN
    if score >= 6:
        return BRAND_YELLOW
    return BRAND_RED


def _draw_dark_background_with_watermark(canvas, doc):
    """Fills page with black (#0a0a0a) and draws the subtle bird outline watermark."""
    canvas.saveState()
    # Paint background black
    canvas.setFillColor(BRAND_BLACK)
    canvas.rect(0, 0, doc.pagesize[0], doc.pagesize[1], fill=1, stroke=0)

    # Draw bird watermark in canvas center
    wm_path = WATERMARK_PATH if os.path.exists(WATERMARK_PATH) else BIRD_PATH
    if os.path.exists(wm_path):
        wm_size = 14 * cm
        x = (doc.pagesize[0] - wm_size) / 2
        y = (doc.pagesize[1] - wm_size) / 2
        try:
            canvas.drawImage(
                wm_path,
                x,
                y,
                width=wm_size,
                height=wm_size,
                mask="auto",
                preserveAspectRatio=True,
            )
        except Exception:
            pass
    canvas.restoreState()


def build_pdf(result, output_path):
    # Ensure watermark exists
    if not os.path.exists(WATERMARK_PATH) and os.path.exists(BIRD_PATH):
        try:
            from PIL import Image as PILImage
            img = PILImage.open(BIRD_PATH).convert('RGBA')
            wm = PILImage.new('RGBA', img.size)
            for x_p in range(img.width):
                for y_p in range(img.height):
                    r, g, b, a = img.getpixel((x_p, y_p))
                    if a > 0:
                        wm.putpixel((x_p, y_p), (r, g, b, int(a * 0.08)))
            wm.save(WATERMARK_PATH, 'PNG')
        except Exception:
            pass

    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        topMargin=1.6 * cm,
        bottomMargin=1.6 * cm,
        leftMargin=1.6 * cm,
        rightMargin=1.6 * cm,
        title="The Social Flys — Website Audit Report",
    )

    styles = getSampleStyleSheet()
    
    # Custom Dark Theme Paragraph Styles
    styles.add(ParagraphStyle(name="CoverTitle", fontSize=26, leading=30, spaceAfter=6,
                               fontName="Helvetica-Bold", textColor=BRAND_WHITE, alignment=1))
    styles.add(ParagraphStyle(name="CoverSub", fontSize=11, textColor=BRAND_GREY, spaceAfter=4, alignment=1))
    styles.add(ParagraphStyle(name="CoverTagline", fontSize=12, textColor=BRAND_YELLOW, spaceAfter=6, alignment=1))
    styles.add(ParagraphStyle(name="CoverScore", fontSize=54, leading=58, fontName="Helvetica-Bold",
                               textColor=BRAND_YELLOW, alignment=1, spaceBefore=24))

    styles.add(ParagraphStyle(name="DocHeaderTitle", fontSize=18, leading=22, fontName="Helvetica-Bold",
                               textColor=BRAND_WHITE, spaceAfter=2))
    styles.add(ParagraphStyle(name="DocHeaderSub", fontSize=10, textColor=BRAND_GREY, spaceAfter=14))

    styles.add(ParagraphStyle(name="SectionHeading", fontSize=14, leading=18, spaceBefore=14, spaceAfter=8,
                               fontName="Helvetica-Bold", textColor=BRAND_YELLOW))
    styles.add(ParagraphStyle(name="SubSectionHeading", fontSize=11, leading=15, spaceBefore=10, spaceAfter=6,
                               fontName="Helvetica-Bold", textColor=BRAND_WHITE))

    styles.add(ParagraphStyle(name="CheckPass", fontSize=9.5, leading=13, textColor=BRAND_GREEN))
    styles.add(ParagraphStyle(name="CheckFail", fontSize=9.5, leading=13, textColor=BRAND_RED))
    styles.add(ParagraphStyle(name="CheckManual", fontSize=9.5, leading=13, textColor=BRAND_GREY))
    styles.add(ParagraphStyle(name="DetailText", fontSize=8.5, leading=11, textColor=BRAND_GREY, leftIndent=12))

    styles.add(ParagraphStyle(name="SwotHeading", fontSize=11, fontName="Helvetica-Bold", spaceAfter=4, textColor=BRAND_WHITE))
    styles.add(ParagraphStyle(name="SwotItem", fontSize=8.7, leading=12, textColor=BRAND_WHITE))
    styles.add(ParagraphStyle(name="SwotSummary", fontSize=9.5, leading=13, textColor=BRAND_WHITE,
                               spaceAfter=10, backColor=BRAND_PANEL))

    styles.add(ParagraphStyle(name="FixTitle", fontSize=10, leading=13, fontName="Helvetica-Bold", textColor=BRAND_YELLOW))
    styles.add(ParagraphStyle(name="FixText", fontSize=8.8, leading=12, textColor=BRAND_WHITE))
    styles.add(ParagraphStyle(name="FixMeta", fontSize=8, leading=10, textColor=BRAND_GREY))

    story = []

    # ---------------- COVER PAGE (black canvas + logo) ----------------
    story.append(Spacer(1, 3 * cm))
    if os.path.exists(LOGO_PATH):
        try:
            img = Image(LOGO_PATH, width=9 * cm, height=9 * cm * (295 / 1045))
            img.hAlign = "CENTER"
            story.append(img)
        except Exception:
            story.append(Paragraph("THE SOCIAL FLYS", styles["CoverTitle"]))
    else:
        story.append(Paragraph("THE SOCIAL FLYS", styles["CoverTitle"]))

    story.append(Spacer(1, 0.8 * cm))
    story.append(Paragraph("WEBSITE AUDIT REPORT", styles["CoverSub"]))
    story.append(Paragraph(f"{result['url']}", styles["CoverTagline"]))
    story.append(Paragraph(f"Audited on {result['audited_at']}", styles["CoverSub"]))

    if result.get("error"):
        story.append(Spacer(1, 1 * cm))
        styles.add(ParagraphStyle(name="CoverError", fontSize=12, textColor=BRAND_RED, alignment=1))
        story.append(Paragraph(f"Could not complete audit: {result['error']}", styles["CoverError"]))
        doc.build(story, onFirstPage=_draw_dark_background_with_watermark, onLaterPages=_draw_dark_background_with_watermark)
        return output_path

    overall = result["overall_score"]
    story.append(Paragraph(f"{overall}<font size=20>/10</font>", styles["CoverScore"]))

    verdict = "Healthy" if overall >= 8 else ("Needs attention" if overall >= 6 else "At risk")
    story.append(Paragraph(f"OVERALL HEALTH RATING: {verdict.upper()}", styles["CoverSub"]))

    story.append(PageBreak())

    # ---------------- HEADER & CATEGORY OVERVIEW ----------------
    story.append(Paragraph("Audit Overview & Breakdown", styles["DocHeaderTitle"]))
    story.append(Paragraph(f"Target URL: {result['url']}  &middot;  Report Date: {result['audited_at']}", styles["DocHeaderSub"]))

    cat_rows = [[
        Paragraph("<font color='#d6d23c'><b>Category</b></font>", styles["FixText"]),
        Paragraph("<font color='#d6d23c'><b>Current Rating</b></font>", styles["FixText"]),
        Paragraph("<font color='#d6d23c'><b>Status</b></font>", styles["FixText"])
    ]]

    for cat in result["categories"].values():
        c_score = cat["score"]
        status_txt = "Healthy" if c_score >= 8 else ("Needs Attention" if c_score >= 6 else "At Risk")
        c_color = "#5bb582" if c_score >= 8 else ("#d6d23c" if c_score >= 6 else "#e2685a")
        cat_rows.append([
            Paragraph(f"<b>{cat['name']}</b>", styles["FixText"]),
            Paragraph(f"<font color='{c_color}'><b>{c_score} / 10</b></font>", styles["FixText"]),
            Paragraph(f"<font color='{c_color}'>{status_txt}</font>", styles["FixText"]),
        ])

    summary_table = Table(cat_rows, colWidths=[9 * cm, 4 * cm, 4.5 * cm])
    summary_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), BRAND_PANEL_RAISED),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [BRAND_PANEL, BRAND_BLACK]),
        ("GRID", (0, 0), (-1, -1), 0.5, BRAND_LINE),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    story.append(summary_table)
    story.append(Spacer(1, 14))

    # ---------------- SWOT ANALYSIS ----------------
    if result.get("swot"):
        swot = result["swot"]
        story.append(Paragraph("SWOT Strategic Synthesis", styles["SectionHeading"]))
        story.append(Paragraph(swot["summary"], styles["SwotSummary"]))

        def bullet_list(items, text_color="#f3f2ec"):
            p_style = ParagraphStyle(name=f"SwotList_{text_color}", fontSize=8.5, leading=12, textColor=colors.HexColor(text_color))
            return Paragraph("<br/>".join(f"&#8226; {i}" for i in items), p_style)

        s_head = Paragraph("<font color='#5bb582'><b>STRENGTHS</b></font>", styles["SwotHeading"])
        w_head = Paragraph("<font color='#e2685a'><b>WEAKNESSES</b></font>", styles["SwotHeading"])
        o_head = Paragraph("<font color='#d6d23c'><b>OPPORTUNITIES</b></font>", styles["SwotHeading"])
        t_head = Paragraph("<font color='#9a9a93'><b>THREATS</b></font>", styles["SwotHeading"])

        row1 = Table(
            [[s_head, w_head], [bullet_list(swot["strengths"]), bullet_list(swot["weaknesses"])]],
            colWidths=[8.7 * cm, 8.8 * cm],
        )
        row1.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#0f1f16")),
            ("BACKGROUND", (1, 0), (1, -1), colors.HexColor("#210f0d")),
            ("BOX", (0, 0), (-1, -1), 0.5, BRAND_LINE),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, BRAND_LINE),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ]))

        row2 = Table(
            [[o_head, t_head], [bullet_list(swot["opportunities"]), bullet_list(swot["threats"])]],
            colWidths=[8.7 * cm, 8.8 * cm],
        )
        row2.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#212009")),
            ("BACKGROUND", (1, 0), (1, -1), colors.HexColor("#141414")),
            ("BOX", (0, 0), (-1, -1), 0.5, BRAND_LINE),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, BRAND_LINE),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ]))

        story.append(KeepTogether([row1, Spacer(1, 6), row2]))

    story.append(PageBreak())

    # ---------------- AGENCY ACTION PLAN & 9+ TARGET BREAKDOWN ----------------
    if result.get("fix_plan"):
        plan = result["fix_plan"]
        story.append(Paragraph("Agency Action Plan & 9+ Target Rating Breakdown", styles["DocHeaderTitle"]))
        story.append(Paragraph(plan["guarantee_text"], styles["DocHeaderSub"]))
        story.append(Spacer(1, 4))

        for cat_plan in plan["categories"]:
            c_name = cat_plan["name"]
            c_curr = cat_plan["current_score"]
            c_targ = cat_plan["target_score"]
            c_imp = cat_plan["impact"]
            c_time = cat_plan["timeframe"]

            # Category Header Bar inside table
            header_text = (
                f"<b>{c_name}</b>  &nbsp;|&nbsp; Current Rating: "
                f"<font color='#d6d23c'><b>{c_curr}/10</b></font> &rarr; "
                f"Target Rating: <font color='#5bb582'><b>{c_targ}/10</b></font> "
                f"&nbsp;[Priority: {c_imp} &middot; Timeline: {c_time}]"
            )
            
            fixes_bullets = "<br/>".join(f"&bull; {fix}" for fix in cat_plan["fixes"])
            
            plan_table = Table(
                [
                    [Paragraph(header_text, styles["FixTitle"])],
                    [Paragraph(fixes_bullets, styles["FixText"])]
                ],
                colWidths=[17.5 * cm]
            )
            plan_table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (0, 0), BRAND_PANEL_RAISED),
                ("BACKGROUND", (0, 1), (0, 1), BRAND_PANEL),
                ("BOX", (0, 0), (-1, -1), 0.5, BRAND_LINE),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ]))

            story.append(KeepTogether([plan_table, Spacer(1, 8)]))

        story.append(PageBreak())

    # ---------------- DETAILED AUDIT FINDINGS ----------------
    story.append(Paragraph("Detailed Audit Findings by Category", styles["DocHeaderTitle"]))
    story.append(Spacer(1, 4))

    for cat in result["categories"].values():
        c_score = cat["score"]
        c_color = "#5bb582" if c_score >= 8 else ("#d6d23c" if c_score >= 6 else "#e2685a")
        story.append(Paragraph(
            f"<b>{cat['name']}</b> &nbsp;&mdash;&nbsp; <font color='{c_color}'><b>{c_score}/10</b></font>",
            styles["SectionHeading"]
        ))

        for check in cat["checks"]:
            if check["passed"] is True:
                symbol = "&#10004;"  # checkmark
                style = styles["CheckPass"]
            elif check["passed"] is False:
                symbol = "&#10008;"  # cross
                style = styles["CheckFail"]
            else:
                symbol = "&bull;"
                style = styles["CheckManual"]

            story.append(Paragraph(f"{symbol} {check['label']}", style))
            if check.get("detail"):
                story.append(Paragraph(check["detail"], styles["DetailText"]))
        
        story.append(Spacer(1, 6))

    story.append(Spacer(1, 14))
    story.append(Paragraph(
        "Note: Items marked with '&bull;' represent manual-review checks or items requiring proprietary "
        "third-party APIs (Search Console, Ahrefs, GMB).",
        styles["DetailText"]
    ))

    doc.build(story, onFirstPage=_draw_dark_background_with_watermark, onLaterPages=_draw_dark_background_with_watermark)
    return output_path
