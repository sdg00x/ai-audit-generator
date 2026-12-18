"""
Website in, 3-page audit PDF out.

    python -m auditgen https://example-business.co.uk --out audit.pdf
    python -m auditgen https://example.co.uk --html saved-page.html --out audit.pdf
"""
from __future__ import annotations

import argparse
from pathlib import Path

from . import audit, pdf
from .scan import fetch, scan


def main() -> None:
    ap = argparse.ArgumentParser(description="Generate a website and enquiry audit PDF for a business")
    ap.add_argument("url", nargs="?", help="website to audit")
    ap.add_argument("--html", help="audit a saved HTML file instead of fetching")
    ap.add_argument("--out", default="audit.pdf")
    ap.add_argument("--json", help="also write the raw findings as JSON")
    ap.add_argument("--brand", default="AYSTO")
    ap.add_argument("--cta", default="https://aystoai.com", help="link for the 'book a call' button")
    args = ap.parse_args()
    if not args.url and not args.html:
        ap.error("give a URL or --html")

    url = args.url or "https://example.co.uk"
    html = Path(args.html).read_text() if args.html else fetch(url)
    result = audit.run(scan(html, url))
    pdf.render(result, args.out, brand=args.brand, cta_url=args.cta)
    if args.json:
        Path(args.json).write_text(audit.to_json(result))
    print(f"{result.signals.business_name}: {result.score}/100, ~£{result.monthly_value:,.0f}/month opportunity. Wrote {args.out}")


if __name__ == "__main__":
    main()
