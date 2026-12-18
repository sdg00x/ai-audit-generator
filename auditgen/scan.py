"""Reads a business website and pulls out the signals that matter for winning and handling enquiries."""
from __future__ import annotations

import re
import urllib.request
from dataclasses import dataclass, field
from datetime import date
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

UA = "Mozilla/5.0 (compatible; AuditGen/1.0; +https://aystoai.com)"

BOOKING = ["calendly.com", "fresha.com", "booksy.com", "treatwell", "setmore.com", "acuityscheduling", "square.site/book",
           "simplybook", "timely", "cliniko", "bookings", "book online", "book now", "book a", "schedule a"]
CHAT = ["intercom", "tidio", "crisp.chat", "drift.com", "tawk.to", "livechat", "zendesk", "hubspot.com/conversations", "chatbot"]
WHATSAPP = ["wa.me/", "api.whatsapp.com", "whatsapp://"]
REVIEWS = ["trustpilot", "google reviews", "checkatrade", "reviews.io", "feefo", "yell.com/reviews", "rated-people", "★"]
TRACKING = {"Google Analytics": ["gtag(", "googletagmanager.com", "google-analytics.com"], "Meta Pixel": ["connect.facebook.net", "fbq("],
            "TikTok Pixel": ["analytics.tiktok.com"], "Hotjar": ["hotjar"]}
SOCIAL = {"Instagram": "instagram.com", "Facebook": "facebook.com", "TikTok": "tiktok.com", "LinkedIn": "linkedin.com", "YouTube": "youtube.com"}
INDUSTRIES = {
    "trades": ["plumb", "heating", "boiler", "electric", "roof", "builder", "kitchen fit", "gas safe", "joiner", "landscap"],
    "salon": ["hair", "salon", "braids", "nails", "lash", "brows", "barber", "beauty"],
    "clinic": ["dental", "dentist", "clinic", "physio", "aesthetic", "botox", "osteopath", "chiropract", "skin"],
    "property": ["letting", "estate agent", "property management", "landlord", "lettings"],
    "hospitality": ["restaurant", "menu", "table booking", "cafe", "bar ", "takeaway"],
    "professional": ["accountant", "solicitor", "law firm", "bookkeep", "mortgage", "financial advis"],
}
PHONE = re.compile(r"(?:\+44\s?\(?0?\)?|\b0)\d{2,4}[\s-]?\d{3,4}[\s-]?\d{3,4}\b")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")


@dataclass
class Signals:
    url: str
    business_name: str
    industry: str
    title: str = ""
    description: str = ""
    h1: list[str] = field(default_factory=list)
    https: bool = False
    mobile_ready: bool = False
    phones: list[str] = field(default_factory=list)
    emails: list[str] = field(default_factory=list)
    has_form: bool = False
    form_fields: int = 0
    booking: list[str] = field(default_factory=list)
    chat: list[str] = field(default_factory=list)
    whatsapp: bool = False
    reviews: list[str] = field(default_factory=list)
    tracking: list[str] = field(default_factory=list)
    socials: list[str] = field(default_factory=list)
    ctas: list[str] = field(default_factory=list)
    copyright_year: int | None = None
    images: int = 0
    images_missing_alt: int = 0
    words: int = 0
    mentions_hours: bool = False
    mentions_prices: bool = False


def fetch(url: str, timeout: float = 15) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html"})
    with urllib.request.urlopen(req, timeout=timeout) as res:  # noqa: S310 (URL comes from the operator)
        return res.read(3_000_000).decode(res.headers.get_content_charset() or "utf-8", errors="replace")


def _found(text: str, needles: list[str]) -> list[str]:
    return sorted({n.strip() for n in needles if n in text})


def scan(html: str, url: str) -> Signals:
    soup = BeautifulSoup(html, "html.parser")
    raw = html.lower()
    for tag in soup(["script", "style", "noscript"]):
        tag.extract()
    text = " ".join(soup.get_text(" ").split())
    low = text.lower()

    title = (soup.title.string or "").strip() if soup.title else ""
    og = soup.find("meta", property="og:site_name")
    name = (og.get("content") if og else None) or re.split(r"\s[|\-–·]\s", title)[0] or urlparse(url).netloc
    desc = soup.find("meta", attrs={"name": "description"})
    year = [int(y) for y in re.findall(r"(?:©|copyright)\s*(?:\d{4}\s*[-–]\s*)?(\d{4})", low)]
    hrefs = " ".join(a.get("href", "") for a in soup.find_all("a")).lower()
    imgs = soup.find_all("img")
    forms = soup.find_all("form")
    industry = max(INDUSTRIES, key=lambda k: sum(low.count(w) for w in INDUSTRIES[k]))
    if not any(w in low for w in INDUSTRIES[industry]):
        industry = "general"

    ctas = []
    for el in soup.find_all(["a", "button"]):
        t = " ".join(el.get_text(" ").split())
        if 2 < len(t) < 40 and re.search(r"\b(book|call|quote|contact|get|enquire|start|order|buy|free)\b", t, re.I):
            ctas.append(t)

    return Signals(
        url=url,
        business_name=name.strip(),
        industry=industry,
        title=title,
        description=desc.get("content", "").strip() if desc else "",
        h1=[" ".join(h.get_text(" ").split()) for h in soup.find_all("h1")][:3],
        https=url.lower().startswith("https://"),
        mobile_ready=bool(soup.find("meta", attrs={"name": "viewport"})),
        phones=sorted(set(PHONE.findall(text)))[:3],
        emails=sorted({e for e in EMAIL.findall(text + " " + hrefs.replace("mailto:", " ")) if not e.endswith((".png", ".jpg"))})[:3],
        has_form=bool(forms),
        form_fields=max((sum(1 for i in f.find_all(["input", "textarea", "select"]) if i.get("type", "text") not in ("submit", "hidden", "button")) for f in forms), default=0),
        booking=_found(raw, BOOKING),
        chat=_found(raw, CHAT),
        whatsapp=any(w in hrefs or w in raw for w in WHATSAPP),
        reviews=_found(raw, REVIEWS),
        tracking=[k for k, needles in TRACKING.items() if any(n in raw for n in needles)],
        socials=[k for k, d in SOCIAL.items() if d in hrefs],
        ctas=list(dict.fromkeys(ctas))[:6],
        copyright_year=max(year) if year else None,
        images=len(imgs),
        images_missing_alt=sum(1 for i in imgs if not (i.get("alt") or "").strip()),
        words=len(text.split()),
        mentions_hours=bool(re.search(r"\b(mon|monday)\b.{0,40}\b\d{1,2}(:\d{2})?\s?(am|pm)?", low)) or "opening hours" in low,
        mentions_prices=bool(re.search(r"£\s?\d", text)) or "price" in low,
    )


def stale_years(s: Signals, today: date | None = None) -> int:
    if not s.copyright_year:
        return 0
    return max(0, (today or date.today()).year - s.copyright_year)


def absolute(url: str, href: str) -> str:
    return urljoin(url, href)
