"""
KU IVR — Fee-Year & Exam-Recency Verification
Surfaces ambiguity for human review. Writes nothing to kb.json.
"""

import json
import re
from pathlib import Path
from collections import Counter

GAP_FILL_PATH = Path("data/gap_fill_scrape.json")
KB_PATH = Path("../data/knowledge_base/kb.json")  # adjust if needed
CURRENT_YEAR = 2026

# ── Part 1: Exam schedule date-recency check ────────────────────────────

def check_exam_recency(records):
    print("=" * 70)
    print("EXAM SCHEDULE — DATE RECENCY CHECK")
    print("=" * 70)

    exam_records = [r for r in records if r.get("category") == "exam_schedule"]
    if not exam_records:
        print("No exam_schedule records found in gap_fill_scrape.json.")
        return

    year_pattern = re.compile(r"\b(20[0-9]{2})\b")

    for rec in exam_records:
        blocks = rec.get("filtered_text_blocks", [])
        print(f"\nSource: {rec.get('source_url')}")
        print(f"Total filtered blocks: {len(blocks)}")

        year_counter = Counter()
        blocks_with_years = []
        blocks_without_years = 0

        for block in blocks:
            years_found = year_pattern.findall(block)
            if years_found:
                for y in years_found:
                    year_counter[y] += 1
                blocks_with_years.append((block, years_found))
            else:
                blocks_without_years += 1

        print(f"Blocks with a detectable year: {len(blocks_with_years)}")
        print(f"Blocks with NO year mentioned (undated — needs manual check): {blocks_without_years}")
        print("\nYear distribution across dated blocks:")
        for year, count in sorted(year_counter.items()):
            flag = "  <-- CURRENT" if year == str(CURRENT_YEAR) else ""
            flag = "  <-- FUTURE, check carefully" if int(year) > CURRENT_YEAR else flag
            stale_flag = "  <-- STALE, likely historical notice" if int(year) < CURRENT_YEAR - 1 else ""
            print(f"  {year}: {count} block(s){flag}{stale_flag}")

        current_year_blocks = [b for b, years in blocks_with_years if str(CURRENT_YEAR) in years]
        print(f"\n--> {len(current_year_blocks)} block(s) explicitly mention {CURRENT_YEAR}.")
        print("--> These are your safest candidates for the exam_schedule KB entry.")
        print("--> Sample of current-year blocks (review these by hand):\n")
        for b in current_year_blocks[:8]:
            print(f"    - {b[:150]}")

        if not current_year_blocks:
            print(f"\n  WARNING: zero blocks explicitly mention {CURRENT_YEAR}.")
            print("  Do not assume the undated or older blocks are still valid.")
            print("  This category likely still needs a direct check of the live")
            print("  exam.ku.edu.np notices page, or a call to the Exam Section.")


# ── Part 2: Fee-year cross-check ────────────────────────────────────────

def check_fee_discrepancy(records, kb_entries):
    print("\n" + "=" * 70)
    print("FEE STRUCTURE — BATCH YEAR & DISCREPANCY CHECK")
    print("=" * 70)

    fee_records = [r for r in records if r.get("category") == "general_fee_structure"]
    if not fee_records:
        print("No general_fee_structure records found.")
        return

    batch_pattern = re.compile(r"20\d{2}\s*[-–]\s*20\d{2}")
    amount_pattern = re.compile(r"\b\d{2,3}[,.]?\d{3}\b")

    for rec in fee_records:
        text = rec.get("ocr_text", "")
        if not text:
            continue
        print(f"\nSource: {rec.get('source_url')}")

        batches_found = batch_pattern.findall(text)
        print(f"Batch year labels found in OCR text: {batches_found or 'NONE — batch year unclear, check image directly'}")

        amounts_found = amount_pattern.findall(text)
        print(f"Numeric amounts found (raw, unfiltered — includes phone numbers etc, eyeball these): {amounts_found}")

    # Compare against whatever's currently in kb.json
    existing_fee_entry = next(
        (e for e in kb_entries if e.get("intent") in ("general_fee_structure", "hostel_fee_inquiry")),
        None
    )
    if existing_fee_entry:
        print(f"\nCurrent kb.json entry for '{existing_fee_entry.get('intent')}':")
        print(f"  answer: {existing_fee_entry.get('answer', '')[:200]}")
        print(f"  verified: {existing_fee_entry.get('verified')}")
        print(f"  source_url: {existing_fee_entry.get('source_url', 'not recorded')}")
        print("\n  ACTION NEEDED: this entry's source is not confirmed to be the same")
        print("  batch year as the OCR'd schedule. Do not overwrite it automatically.")
        print("  Manually confirm which batch year applies to a CURRENT (2026) caller")
        print("  before changing this entry — check soe.ku.edu.np/admission or call")
        print("  soe_office@ku.edu.np / +977-11-415100 to ask which fee schedule is")
        print("  active for new admits this year.")
    else:
        print("\nNo existing general_fee_structure/hostel_fee_inquiry entry found in kb.json.")


# ── Main ─────────────────────────────────────────────────────────────────

def main():
    if not GAP_FILL_PATH.exists():
        print(f"ERROR: {GAP_FILL_PATH} not found. Run scrape_ku.py first.")
        return
    with open(GAP_FILL_PATH, encoding="utf-8") as f:
        records = json.load(f)

    kb_entries = []
    if KB_PATH.exists():
        with open(KB_PATH, encoding="utf-8") as f:
            kb_entries = json.load(f)
    else:
        print(f"NOTE: {KB_PATH} not found — skipping kb.json cross-check. "
              f"Adjust KB_PATH at the top of this script if it lives elsewhere.\n")

    check_exam_recency(records)
    check_fee_discrepancy(records, kb_entries)

    print("\n" + "=" * 70)
    print("REMINDER: nothing above was written to kb.json. Review the flagged")
    print("blocks and amounts by hand, then update kb.json yourself with the")
    print("figure/date you've actually confirmed is current.")
    print("=" * 70)


if __name__ == "__main__":
    main()
