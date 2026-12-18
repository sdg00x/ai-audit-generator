"""Renders the audit as a 3-page A4 PDF: the score, the findings, and what to fix first."""
from __future__ import annotations

from datetime import date
from html import escape

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph

from .audit import Audit

INK, MUTED, LINE, SOFT = HexColor("#14161a"), HexColor("#6b7280"), HexColor("#e5e7eb"), HexColor("#f6f7f9")
ACCENT, ACCENT_SOFT, GOOD = HexColor("#f26a1b"), HexColor("#fff1e8"), HexColor("#16a34a")
W, H = A4
M = 52  # page margin


def _p(c: Canvas, text: str, x: float, y: float, width: float, size=10.5, color=INK, leading=None, bold=False) -> float:
    """Draw wrapped text with its top at y. Returns the y below it."""
    style = ParagraphStyle("p", fontName="Helvetica-Bold" if bold else "Helvetica", fontSize=size, leading=leading or size * 1.45, textColor=color)
    para = Paragraph(text, style)
    _, h = para.wrap(width, 1000)
    para.drawOn(c, x, y - h)
    return y - h


def _chrome(c: Canvas, a: Audit, page: int, brand: str):
    c.setFillColor(ACCENT)
    c.rect(0, H - 6, W, 6, stroke=0, fill=1)
    c.setFont("Helvetica-Bold", 10); c.setFillColor(INK)
    c.drawString(M, H - 34, brand.upper())
    c.setFont("Helvetica", 9); c.setFillColor(MUTED)
    c.drawRightString(W - M, H - 34, f"{a.signals.business_name} · website and enquiry audit")
    c.setStrokeColor(LINE); c.line(M, 46, W - M, 46)
    c.drawString(M, 32, f"Prepared {date.today():%d %B %Y} for {a.signals.business_name}")
    c.drawRightString(W - M, 32, f"{page} / 3")


def _ring(c: Canvas, cx: float, cy: float, r: float, score: int):
    c.setLineWidth(11); c.setStrokeColor(SOFT); c.circle(cx, cy, r, stroke=1, fill=0)
    c.setStrokeColor(ACCENT if score < 70 else GOOD)
    p = c.beginPath(); p.arc(cx - r, cy - r, cx + r, cy + r, startAng=90, extent=-3.6 * score)
    c.drawPath(p, stroke=1, fill=0)
    c.setLineWidth(1); c.setFillColor(INK); c.setFont("Helvetica-Bold", 34)
    c.drawCentredString(cx, cy - 6, str(score))
    c.setFont("Helvetica", 9); c.setFillColor(MUTED); c.drawCentredString(cx, cy - 22, "out of 100")


def _mark(c: Canvas, x: float, y: float, ok: bool):
    c.setFillColor(GOOD if ok else ACCENT); c.circle(x, y, 5.5, stroke=0, fill=1)
    c.setStrokeColor(HexColor("#ffffff")); c.setLineWidth(1.4)
    if ok:
        p = c.beginPath(); p.moveTo(x - 2.6, y); p.lineTo(x - 0.6, y - 2); p.lineTo(x + 2.8, y + 2.2); c.drawPath(p, stroke=1, fill=0)
    else:
        c.line(x - 2.2, y - 2.2, x + 2.2, y + 2.2); c.line(x - 2.2, y + 2.2, x + 2.2, y - 2.2)
    c.setLineWidth(1)


def gbp(v: float) -> str:
    return f"£{v:,.0f}"


def page_one(c: Canvas, a: Audit, brand: str):
    _chrome(c, a, 1, brand)
    y = H - 100
    c.setFont("Helvetica", 11); c.setFillColor(ACCENT); c.drawString(M, y, "WEBSITE AND ENQUIRY AUDIT")
    y = _p(c, escape(a.signals.business_name), M, y - 10, W - 2 * M - 170, size=28, leading=32, bold=True)
    y = _p(c, escape(a.signals.url), M, y - 6, 300, size=10, color=MUTED)
    _ring(c, W - M - 70, H - 160, 52, a.score)

    y = _p(c, escape(a.summary), M, H - 250, W - 2 * M, size=12, leading=18)

    y -= 30
    c.setFont("Helvetica-Bold", 12); c.setFillColor(INK); c.drawString(M, y, "Scores by area")
    y -= 22
    for ar in a.areas:
        c.setFont("Helvetica", 10.5); c.setFillColor(INK); c.drawString(M, y, ar.name)
        c.setFillColor(MUTED); c.setFont("Helvetica", 9); c.drawString(M, y - 13, ar.question)
        bx, bw = M + 250, W - 2 * M - 300
        c.setFillColor(SOFT); c.roundRect(bx, y - 6, bw, 9, 4, stroke=0, fill=1)
        c.setFillColor(ACCENT if ar.score < 70 else GOOD); c.roundRect(bx, y - 6, max(9, bw * ar.score / 100), 9, 4, stroke=0, fill=1)
        c.setFillColor(INK); c.setFont("Helvetica-Bold", 10.5); c.drawRightString(W - M, y - 4, str(ar.score))
        y -= 40

    y -= 10
    c.setFillColor(ACCENT_SOFT); c.roundRect(M, y - 92, W - 2 * M, 92, 14, stroke=0, fill=1)
    c.setFillColor(MUTED); c.setFont("Helvetica", 10); c.drawString(M + 20, y - 26, "Revenue you could be winning back each month, up to")
    c.setFillColor(ACCENT); c.setFont("Helvetica-Bold", 30); c.drawString(M + 20, y - 62, gbp(a.monthly_value))
    _p(c, "Based on typical numbers for your industry. Page 3 shows the working and what we'd fix first.", M + 260, y - 44, W - 2 * M - 280, size=9.5, color=MUTED)


def page_two(c: Canvas, a: Audit, brand: str):
    _chrome(c, a, 2, brand)
    y = H - 100
    c.setFont("Helvetica-Bold", 20); c.setFillColor(INK); c.drawString(M, y, "What we found")
    y = _p(c, "Green is working. Orange is costing you enquiries.", M, y - 10, 400, size=10, color=MUTED) - 18
    for ar in a.areas:
        c.setFont("Helvetica-Bold", 12.5); c.setFillColor(INK); c.drawString(M, y, ar.name)
        c.setFont("Helvetica-Bold", 12.5); c.setFillColor(ACCENT if ar.score < 70 else GOOD); c.drawRightString(W - M, y, f"{ar.score}/100")
        y -= 8
        c.setStrokeColor(LINE); c.line(M, y, W - M, y)
        y -= 6
        for ch in sorted(ar.checks, key=lambda x: x.ok):
            _mark(c, M + 6, y - 7, ch.ok)
            y = _p(c, escape(ch.text), M + 20, y, W - 2 * M - 20, size=10, color=INK if not ch.ok else MUTED) - 5
        y -= 18


def page_three(c: Canvas, a: Audit, brand: str, cta_url: str):
    _chrome(c, a, 3, brand)
    y = H - 100
    c.setFont("Helvetica-Bold", 20); c.setFillColor(INK); c.drawString(M, y, "What we'd fix first")
    y = _p(c, "In order of how much money each one brings back.", M, y - 10, 400, size=10, color=MUTED) - 18
    for i, o in enumerate(a.opportunities, 1):
        top = y
        c.setFillColor(ACCENT); c.setFont("Helvetica-Bold", 22); c.drawString(M, y - 20, f"{i}")
        y2 = _p(c, escape(o.title), M + 30, y, W - 2 * M - 170, size=12.5, bold=True)
        y2 = _p(c, escape(o.why), M + 30, y2 - 4, W - 2 * M - 170, size=10, color=MUTED)
        c.setFillColor(INK); c.setFont("Helvetica-Bold", 14); c.drawRightString(W - M, top - 14, f"~{gbp(o.monthly_value)}")
        c.setFillColor(MUTED); c.setFont("Helvetica", 8.5); c.drawRightString(W - M, top - 27, "a month")
        y = min(y2, top - 34) - 16
        c.setStrokeColor(LINE); c.line(M + 30, y + 8, W - M, y + 8)

    s = a.assumptions
    y = _p(c, f"How we worked it out: we assumed about {s['enquiries_per_week']} enquiries a week and an average of {gbp(s['average_value'])} per "
              f"{s['unit'][:-1]}, which is typical for {s['industry']} businesses. Your real numbers will move these figures up or down, "
              "and we'll use them on the call.", M, y - 4, W - 2 * M, size=8.5, color=MUTED) - 26

    box = 150
    y = max(y, 70 + box)
    c.setFillColor(INK); c.roundRect(M, y - box, W - 2 * M, box, 16, stroke=0, fill=1)
    c.setFillColor(HexColor("#ffffff")); c.setFont("Helvetica-Bold", 18)
    c.drawString(M + 26, y - 42, "Want this built for you?")
    _p(c, "Every fix on this page is something we set up and run for you, joined up with the tools you already use. "
          "Book a free 20 minute call and we'll go through your numbers.", M + 26, y - 56, W - 2 * M - 52, size=10.5, color=HexColor("#d1d5db"))
    c.setFillColor(ACCENT); c.roundRect(M + 26, y - box + 22, 230, 32, 10, stroke=0, fill=1)
    c.setFillColor(HexColor("#ffffff")); c.setFont("Helvetica-Bold", 11)
    c.drawString(M + 42, y - box + 34, f"Book a call  \u2192  {cta_url.replace('https://', '')}")
    c.linkURL(cta_url, (M + 26, y - box + 22, M + 256, y - box + 54), relative=0)


def render(a: Audit, out: str, brand: str = "AYSTO", cta_url: str = "https://aystoai.com"):
    c = Canvas(out, pagesize=A4)
    c.setTitle(f"{a.signals.business_name} website and enquiry audit")
    c.setAuthor(brand)
    page_one(c, a, brand); c.showPage()
    page_two(c, a, brand); c.showPage()
    page_three(c, a, brand, cta_url); c.showPage()
    c.save()
