from pathlib import Path

from auditgen import audit, pdf
from auditgen.scan import scan

FIX = Path(__file__).parent / "fixtures"
tired = scan((FIX / "northside-plumbing.html").read_text(), "http://www.northside-plumbing.example")
good = scan((FIX / "glow-salon.html").read_text(), "https://glowhair.example")


def test_scan_reads_the_tired_trades_site():
    assert tired.business_name == "Northside Plumbing & Heating"
    assert tired.industry == "trades"
    assert not tired.https and not tired.mobile_ready
    assert len(tired.h1) == 2
    assert "020 7946 0321" in tired.phones
    assert tired.form_fields == 9  # submit button not counted
    assert tired.copyright_year == 2021
    assert tired.booking == [] and tired.chat == [] and not tired.whatsapp
    assert tired.socials == ["Facebook"]
    assert tired.images_missing_alt == 2


def test_scan_reads_the_good_salon_site():
    assert good.business_name == "Glow Hair Lounge"  # from og:site_name
    assert good.industry == "salon"
    assert good.whatsapp and good.booking
    assert set(good.tracking) >= {"Google Analytics", "Meta Pixel"}
    assert good.mentions_prices and good.mentions_hours
    assert good.reviews


def test_good_site_scores_higher_and_has_fewer_leaks():
    a, b = audit.run(tired), audit.run(good)
    assert b.score > a.score + 40
    assert a.monthly_value > b.monthly_value
    titles = [o.title for o in a.opportunities]
    assert titles[0].startswith("An AI assistant")  # no chat + no booking means slow replies are the biggest leak


def test_summary_names_the_worst_area_without_ai(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    a = audit.run(tired)
    assert "answering fast" in a.summary
    assert "22 out of 100" in a.summary


def test_pdf_has_three_pages(tmp_path):
    out = tmp_path / "a.pdf"
    pdf.render(audit.run(tired), str(out))
    data = out.read_bytes()
    assert data.startswith(b"%PDF")
    assert data.count(b"/Type /Page\n") + data.count(b"/Type /Page ") + data.count(b"/Type /Page>") >= 3 or b"/Count 3" in data
