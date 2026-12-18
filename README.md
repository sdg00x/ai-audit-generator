# AI Audit Generator

Give it a business's website. It reads the site, scores how well it wins and handles enquiries, puts a £ figure on what's leaking, and produces a branded 3-page PDF audit you can send before a sales call.

Made for agencies doing outreach: a personalised audit in the first message gets far more replies than "we do websites and AI".

| Page 1: the score | Page 2: what we found | Page 3: what to fix first |
|---|---|---|
| ![Page 1](docs/page-1.png) | ![Page 2](docs/page-2.png) | ![Page 3](docs/page-3.png) |

The sample is for a made-up plumbing company, generated from `tests/fixtures/northside-plumbing.html`. See the full PDF in [`examples/sample-audit.pdf`](examples/sample-audit.pdf).

## What it checks

Four areas, scored out of 100, every check written in plain words a business owner understands:

- **Getting found**: page title, Google description, headings, works on phones, https, reviews on show, out of date footer
- **Turning visitors into enquiries**: clear call to action, online booking, phone number, contact form length, prices shown
- **Answering fast**: live chat or WhatsApp, anything that works out of hours, opening hours shown
- **Follow-up and tracking**: Google Analytics, ad pixels for retargeting, socials, capturing contact details

It also works out the industry from the page (trades, salon, clinic, property, hospitality, professional services), since that changes the typical enquiry volume and job value used for the £ figures.

## How the £ figures work

Each opportunity is sized from simple, stated assumptions for the industry: enquiries a week, average job value, and a conservative share that's lost today (slow replies out of hours, no online booking, missed calls, no follow-up). The assumptions are printed on page 3, so it never pretends to know the business's real numbers. The call is where you swap in theirs.

## AI

With `ANTHROPIC_API_KEY` set, Claude writes the opening summary from the findings, in plain spoken English. Without a key, a template writes it. The AI only ever sees the scan results, and if the call fails the report still builds, so it never breaks a batch run.

## Run it

```bash
pip install -r requirements.txt
python -m auditgen https://some-business.co.uk --out audit.pdf
python -m auditgen https://some-business.co.uk --html saved-page.html --out audit.pdf   # offline
python -m auditgen https://some-business.co.uk --brand "Your Agency" --cta https://your-site.com/book --json findings.json
python -m pytest
```

## Stack

Python, BeautifulSoup for reading the page, ReportLab for drawing the PDF (vector, small file, prints sharp), Claude for the summary.

## Ideas for next

Batch mode over a CSV of leads, PageSpeed scores from Google's API, checking the Google Business Profile, and a short screen-recorded video walk-through of the PDF for cold email replies.

---

Built by **Samuel Ayo**. Want an audit like this for your business, or this tool running for your agency? [aystoai.com](https://aystoai.com)
