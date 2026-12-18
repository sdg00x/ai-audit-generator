"""Scores the site, lists what's working and what's leaking, and sizes the opportunity in £."""
from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field

from .scan import Signals, stale_years

# Rough defaults per industry. Shown in the report as assumptions, never as facts about the business.
DEFAULTS = {
    "trades": {"enquiries": 20, "job_value": 650, "label": "jobs"},
    "salon": {"enquiries": 45, "job_value": 70, "label": "bookings"},
    "clinic": {"enquiries": 30, "job_value": 180, "label": "appointments"},
    "property": {"enquiries": 25, "job_value": 900, "label": "instructions"},
    "hospitality": {"enquiries": 60, "job_value": 45, "label": "bookings"},
    "professional": {"enquiries": 12, "job_value": 1200, "label": "clients"},
    "general": {"enquiries": 20, "job_value": 250, "label": "sales"},
}


@dataclass
class Check:
    ok: bool
    text: str  # plain words, written for a business owner


@dataclass
class Area:
    name: str
    question: str
    checks: list[Check]

    @property
    def score(self) -> int:
        return round(100 * sum(c.ok for c in self.checks) / len(self.checks)) if self.checks else 0


@dataclass
class Opportunity:
    title: str
    why: str
    monthly_value: float


@dataclass
class Audit:
    signals: Signals
    areas: list[Area]
    opportunities: list[Opportunity]
    summary: str
    assumptions: dict = field(default_factory=dict)

    @property
    def score(self) -> int:
        return round(sum(a.score for a in self.areas) / len(self.areas))

    @property
    def monthly_value(self) -> float:
        return sum(o.monthly_value for o in self.opportunities)


def areas(s: Signals) -> list[Area]:
    stale = stale_years(s)
    return [
        Area("Getting found", "Can people find you and trust you?", [
            Check(bool(s.title) and len(s.title) <= 65, "Page title is set and the right length for Google" if s.title and len(s.title) <= 65 else ("No page title, so Google doesn't know what to call you" if not s.title else f"Page title is {len(s.title)} characters, so Google cuts it off at about 60")),
            Check(bool(s.description), "Google has a description to show under your name" if s.description else "No meta description, so Google picks random text from the page"),
            Check(len(s.h1) == 1, "One clear main heading" if len(s.h1) == 1 else f"{len(s.h1) or 'No'} main headings, which confuses search engines"),
            Check(s.mobile_ready, "Works on phones" if s.mobile_ready else "Not set up for phones, where most of your visitors are"),
            Check(s.https, "Secure (https)" if s.https else "Not secure: browsers warn visitors before they even see you"),
            Check(bool(s.reviews), "Reviews are on show" if s.reviews else "No reviews on the site. People check reviews before they call"),
            Check(stale <= 1, "Site looks up to date" if stale <= 1 else f"Footer says {s.copyright_year}, so the site looks {stale} years out of date"),
        ]),
        Area("Turning visitors into enquiries", "When someone lands, is it obvious what to do?", [
            Check(bool(s.ctas), f"Clear buttons like \u201c{s.ctas[0]}\u201d" if s.ctas else "No clear button telling people what to do next"),
            Check(bool(s.booking), "Customers can book online" if s.booking else "No online booking. Every booking needs a call or message back"),
            Check(bool(s.phones), "Phone number is on the page" if s.phones else "No phone number on the page"),
            Check(not s.has_form or s.form_fields <= 6, "Contact form is short" if s.has_form and s.form_fields <= 6 else ("No contact form" if not s.has_form else f"Contact form has {s.form_fields} fields. Every extra field loses people")),
            Check(s.mentions_prices, "Prices or price guide shown" if s.mentions_prices else "No prices, so people message just to ask \u201chow much?\u201d"),
        ]),
        Area("Answering fast", "Does anyone get an answer at 9pm on a Sunday?", [
            Check(bool(s.chat) or s.whatsapp, "Live chat or WhatsApp on the site" if (s.chat or s.whatsapp) else "No chat or WhatsApp. Visitors with a quick question just leave"),
            Check(bool(s.booking) or bool(s.chat), "Out-of-hours visitors can still book or ask" if (s.booking or s.chat) else "Out of hours, there's no way to get an answer until you're back"),
            Check(s.mentions_hours, "Opening hours are shown" if s.mentions_hours else "Opening hours aren't shown"),
        ]),
        Area("Follow-up and tracking", "Do you track and chase enquiries?", [
            Check("Google Analytics" in s.tracking, "Google Analytics is installed" if "Google Analytics" in s.tracking else "No analytics, so you can't see what's working"),
            Check(any(t in s.tracking for t in ("Meta Pixel", "TikTok Pixel")), "Ad pixel installed for retargeting" if any(t in s.tracking for t in ("Meta Pixel", "TikTok Pixel")) else "No ad pixel, so visitors who leave can't be shown your ads again"),
            Check(bool(s.socials), f"Linked to {', '.join(s.socials)}" if s.socials else "No social links"),
            Check(bool(s.emails) or s.has_form, "Captures contact details" if (s.emails or s.has_form) else "Nothing captures a visitor's details to follow up"),
        ]),
    ]


def opportunities(s: Signals, a: list[Area]) -> tuple[list[Opportunity], dict]:
    d = DEFAULTS[s.industry]
    weekly, value, unit = d["enquiries"], d["job_value"], d["label"]
    month = weekly * 4.33
    ops: list[Opportunity] = []
    if not (s.chat or s.whatsapp):
        # assumption: a third of enquiries arrive out of hours and 1 in 5 of those are lost to a slow reply
        ops.append(Opportunity("An AI assistant that answers every enquiry in seconds",
                               f"It replies on WhatsApp, Instagram and your website day and night, answers prices and questions, and books people in. Most {unit} go to whoever replies first.",
                               month * 0.33 * 0.20 * value))
    if not s.booking:
        ops.append(Opportunity("Online booking that fills your diary for you",
                               "Customers pick a time themselves, get reminders, and you stop playing phone tennis.",
                               month * 0.05 * value))
    if s.phones:
        ops.append(Opportunity("An AI receptionist for missed calls",
                               "When you're on a job or with a client, calls are answered, booked or turned into a message. No more missed calls going to the next business on Google.",
                               month * 0.10 * 0.25 * value))
    ops.append(Opportunity("Automatic follow-up on every quote and enquiry",
                           f"People who asked but didn't book get a friendly follow-up at the right time. Old leads get woken up. It's usually the cheapest {unit} you'll ever get.",
                           month * 0.04 * value))
    if not s.reviews:
        ops.append(Opportunity("Review requests sent after every job",
                               "A message goes out at the right moment asking happy customers for a Google review, so your rating climbs on its own.",
                               month * 0.02 * value))
    assumptions = {"enquiries_per_week": weekly, "average_value": value, "unit": unit, "industry": s.industry}
    return sorted(ops, key=lambda o: -o.monthly_value)[:4], assumptions


def template_summary(s: Signals, ar: list[Area], score: int) -> str:
    # on a tie, the area closest to money wins
    priority = ["Answering fast", "Turning visitors into enquiries", "Getting found", "Follow-up and tracking"]
    worst = min(ar, key=lambda x: (x.score, priority.index(x.name) if x.name in priority else 9))
    best = max(ar, key=lambda x: x.score)
    return (f"{s.business_name} scores {score} out of 100. {best.name} is the strongest area at {best.score}. "
            f"The biggest leak is {worst.name.lower()}, which scores {worst.score}. {next((c.text for c in worst.checks if not c.ok), '').rstrip('.')}. "
            "Fixing that is where the quickest money is.")


def ai_summary(s: Signals, ar: list[Area], ops: list[Opportunity], score: int) -> str | None:
    """Optional: Claude writes a sharper, more personal summary. Falls back to the template if anything fails."""
    if not os.environ.get("ANTHROPIC_API_KEY"):
        return None
    try:
        import anthropic
        data = {"business": s.business_name, "industry": s.industry, "headline": s.h1, "score": score,
                "areas": [{"name": x.name, "score": x.score, "issues": [c.text for c in x.checks if not c.ok]} for x in ar],
                "opportunities": [o.title for o in ops]}
        msg = anthropic.Anthropic().messages.create(
            model=os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-5-5"), max_tokens=250,
            system="You write the opening paragraph of a website audit for a UK small business owner. Three sentences, plain spoken English, "
                   "no jargon, no em dashes, no hype. Name the single biggest leak and why it costs them customers. Use only the data given.",
            messages=[{"role": "user", "content": json.dumps(data)}],
        )
        return "".join(b.text for b in msg.content if b.type == "text").strip() or None
    except Exception:  # never let the AI step break the report
        return None


def run(s: Signals) -> Audit:
    ar = areas(s)
    ops, assumptions = opportunities(s, ar)
    score = round(sum(x.score for x in ar) / len(ar))
    summary = ai_summary(s, ar, ops, score) or template_summary(s, ar, score)
    return Audit(s, ar, ops, summary, assumptions)


def to_json(a: Audit) -> str:
    return json.dumps({"signals": asdict(a.signals), "score": a.score, "summary": a.summary,
                       "areas": [{"name": x.name, "score": x.score, "checks": [asdict(c) for c in x.checks]} for x in a.areas],
                       "opportunities": [asdict(o) for o in a.opportunities], "assumptions": a.assumptions}, indent=2)
