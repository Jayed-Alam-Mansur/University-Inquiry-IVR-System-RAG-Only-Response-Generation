"""
KU IVR System — Confirmed-URL Data Gap-Filler
Only touches domains and URLs verified during this project's research phase.
"""

import requests
from bs4 import BeautifulSoup
from urllib.robotparser import RobotFileParser
from urllib.parse import urlparse
import json
import time
import re
from datetime import datetime, timezone
from pathlib import Path
from collections import Counter

# ── Config ────────────────────────────────────────────────────────────────

HEADERS = {
    "User-Agent": "KU-IVR-Student-Project/1.0 (AISP322 semester project; contact via KU email)"
}
DELAY_SECONDS = 2.5
OUTPUT_DIR = Path("data")
MANUAL_DIR = Path("manual_downloads")

# Confirmed-good seed URLs, tagged by intent. Only ku.edu.np and its real
# subdomains. Do NOT add soe.pu.edu.np or any non-ku.edu.np domain here.
SEED_URLS = {
    "admission_process": [
        "https://ku.edu.np/admission",
        "https://soe.ku.edu.np/admission",
    ],
    "admission_deadline": [
        "https://soe.ku.edu.np/admission",  # deadlines usually live inline here
        "https://soe.ku.edu.np/academic-calendar",
    ],
    "scholarship_inquiry": [
        "https://ku.edu.np/scholarships-aid",
        "https://soe.ku.edu.np/scholarship",
    ],
    "hostel_availability": [
        "https://ku.edu.np/student-hostels",
    ],
    "exam_schedule": [
        "https://exam.ku.edu.np/?page_id=8120",
        "https://exam.ku.edu.np",
    ],
    "contact_department": [
        "https://soe.ku.edu.np/about-us",
        "https://ku.edu.np/contact/school?site_name=kuhome",
    ],
    # These two are IMAGE-based, handled by download_and_ocr(), not scrape_page()
    "general_fee_structure_IMAGES": [
        "https://cdn.ku.edu.np/Cnlzrag-Fpurqhyr-HAT-Cebtenzf-FbF-FbR_0011660795161.wct/3/Payment-Schedule-UNG-Programs-SoS-SoE_001",
        "https://cdn.ku.edu.np/Cnlzrag-Fpurqhyr-HAT-Cebtenzf-FbF-FbR_0021660795161.wct/3/Payment-Schedule-UNG-Programs-SoS-SoE_002",
    ],
}

# Anything on this list gets skipped even if discovered via a link on a real page.
EXCLUDED_DOMAINS = {
    "soe.pu.edu.np",       # Pokhara University — NOT Kathmandu University. Confirmed trap.
    "shiksha.com",
    "eduwisor.com",
    "argroupofeducation.com",
    "rmcedu.com",
    "satyamevedu.co.in",
    "collegenp.com",
    "kusms.edu.np",        # School of Medical Sciences — different constituent school, out of scope
    "kmc.edu.np",
}

# Boilerplate lines that repeat on nearly every ku.edu.np / soe.ku.edu.np page
# (nav menu, footer). Filtered out before counting "real" content blocks.
# Extend this list if you spot more repeats in your own run's output.
KNOWN_BOILERPLATE_SNIPPETS = [
    "About Us", "Message from the Dean", "Board & Committees", "Collaborative Institutes",
    "Quality Assessment and Accreditation", "Academics", "Admission", "Scholarship",
    "Academic Calendar", "Brochure Archives", "Courses", "Programs",
    "Collaborative Programs", "Current Candidates", "Ph.D Program", "M.S by Research",
    "Research", "Centers & Labs", "Publications", "Research Programs", "Energize Nepal",
    "Students Section", "Fee Structure", "Fee Payment Schedule", "Student Clubs",
    "Students Feedback Section", "News & Notices", "Career", "Students Highlights",
    "News", "Notices", "Procurement", "Upcoming Events", "Contact Us",
    "KU Home", "Dhulikhel, Kavre", "soe_office@ku.edu.np", "+977-11-415100",
    "Fax:", "P.O Box: 6250", "Copyright All Right Reserved",
]

robots_cache = {}


def is_allowed(url: str) -> bool:
    """Check robots.txt before fetching. Cache per-domain to avoid refetching it."""
    parsed = urlparse(url)
    domain = parsed.netloc
    if domain in EXCLUDED_DOMAINS:
        return False
    if domain not in robots_cache:
        rp = RobotFileParser()
        rp.set_url(f"{parsed.scheme}://{domain}/robots.txt")
        try:
            rp.read()
        except Exception:
            robots_cache[domain] = None  # couldn't fetch robots.txt — be conservative below
            return True
        robots_cache[domain] = rp
    rp = robots_cache[domain]
    if rp is None:
        return True
    return rp.can_fetch(HEADERS["User-Agent"], url)


def clean_text(text: str) -> bool:
    """Return True if this text block is likely real content, not boilerplate."""
    stripped = text.strip()
    if len(stripped) < 20:
        return False
    for snippet in KNOWN_BOILERPLATE_SNIPPETS:
        if stripped == snippet:
            return False
    return True


def scrape_page(url: str, category: str) -> dict:
    record = {
        "id": f"{category}_{abs(hash(url)) % 100000}",
        "category": category,
        "source_url": url,
        "fetched_at_utc": datetime.now(timezone.utc).isoformat(),
        "status_code": None,
        "raw_text_blocks": [],
        "filtered_text_blocks": [],
        "requires_manual_verification": True,
    }

    if not is_allowed(url):
        record["status_code"] = "BLOCKED_BY_ROBOTS_OR_EXCLUDED"
        print(f"  [BLOCKED] {url}")
        return record

    try:
        resp = requests.get(url, headers=HEADERS, timeout=15)
        record["status_code"] = resp.status_code
        if resp.status_code != 200:
            print(f"  [HTTP {resp.status_code}] {url}")
            return record

        soup = BeautifulSoup(resp.text, "html.parser")
        for tag in soup(["script", "style", "nav", "footer"]):
            tag.decompose()

        blocks = [t.get_text(" ", strip=True) for t in soup.find_all(["p", "li", "td", "h1", "h2", "h3"])]
        blocks = [b for b in blocks if b]
        record["raw_text_blocks"] = blocks
        record["filtered_text_blocks"] = [b for b in blocks if clean_text(b)]

        boilerplate_ratio = 1 - (len(record["filtered_text_blocks"]) / max(len(blocks), 1))
        print(f"  [OK] {url} — {len(blocks)} raw blocks, "
              f"{len(record['filtered_text_blocks'])} after filtering "
              f"({boilerplate_ratio:.0%} boilerplate)")

    except requests.RequestException as e:
        record["status_code"] = f"ERROR: {e}"
        print(f"  [ERROR] {url} — {e}")

    return record


def download_and_ocr(url: str, category: str) -> dict:
    """For the fee payment schedule images. Downloads + OCRs, does not guess content."""
    import pytesseract
    from PIL import Image
    from io import BytesIO

    record = {
        "id": f"{category}_{abs(hash(url)) % 100000}",
        "category": category,
        "source_url": url,
        "fetched_at_utc": datetime.now(timezone.utc).isoformat(),
        "status_code": None,
        "ocr_text": None,
        "requires_manual_verification": True,  # OCR output MUST be human-checked before use
    }
    try:
        resp = requests.get(url, headers=HEADERS, timeout=20)
        record["status_code"] = resp.status_code
        if resp.status_code == 200:
            img = Image.open(BytesIO(resp.content))
            local_path = MANUAL_DIR / f"{record['id']}.png"
            img.save(local_path)
            record["ocr_text"] = pytesseract.image_to_string(img)
            print(f"  [OCR] {url} -> saved to {local_path}, "
                  f"{len(record['ocr_text'])} chars extracted — MUST BE HUMAN-VERIFIED")
    except Exception as e:
        record["status_code"] = f"ERROR: {e}"
        print(f"  [ERROR] {url} — {e}")
    return record


def main():
    OUTPUT_DIR.mkdir(exist_ok=True)
    MANUAL_DIR.mkdir(exist_ok=True)
    all_records = []

    for category, urls in SEED_URLS.items():
        print(f"\n=== {category} ===")
        for url in urls:
            if category.endswith("_IMAGES"):
                record = download_and_ocr(url, category.replace("_IMAGES", ""))
            else:
                record = scrape_page(url, category)
            all_records.append(record)
            time.sleep(DELAY_SECONDS)

    out_path = OUTPUT_DIR / "gap_fill_scrape.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(all_records, f, indent=2, ensure_ascii=False)

    print(f"\n\nSaved {len(all_records)} records to {out_path}")

    # Quick summary: which categories still have nothing usable
    print("\n=== Coverage Summary ===")
    by_category = Counter(r["category"] for r in all_records)
    for cat, count in by_category.items():
        cat_records = [r for r in all_records if r["category"] == cat]
        has_content = any(
            r.get("filtered_text_blocks") or r.get("ocr_text") for r in cat_records
        )
        status = "HAS CONTENT — needs human review before kb.json" if has_content else "STILL EMPTY — needs manual office visit"
        print(f"  {cat}: {count} URL(s) fetched — {status}")

    print("\nReminder: nothing here goes into kb.json as verified:true until a human")
    print("reads the filtered_text_blocks / ocr_text and confirms it's accurate,")
    print("current, and actually answers the intent.")


if __name__ == "__main__":
    main()
