# KU IVR Project — Known Issues and Data-Pipeline History

> **Purpose**: A context document for anyone (human or AI) continuing this work.
> Read this before touching the knowledge base, the corpus, or the eval set.

This project's data collection went through several rounds of real mistakes, near-misses, and unresolved ambiguities. None of them should be repeated or silently assumed fixed just because a later summary claimed success.

---

## Issue 1 — KU-InfoBot Project Mixup

Early in this project, a scraped-data summary was shared that used the same category names (departments, admissions, hostel, library, exams_notices, scholarships) as a separate, actually-submitted university proposal called **KU-InfoBot**, a RAG-based chatbot project with a different team composition and a different course submission. A supervisor-facing progress document was generated for KU-InfoBot before the mixup was caught and corrected. That file was deleted from the workspace, but if it was ever sent to anyone outside the conversation, it was never un-sent, and that possibility was never confirmed closed.

**Status**: Flagged but unconfirmable. If a supervisor received an InfoBot document from this project, that needs to be addressed externally.

---

## Issue 2 — fallback_out_of_scope: Was It Dropped?

At one point the project's finalized scope was 12 intents: eight content intents plus `greeting`, `goodbye`, `human_handoff_request`, and `fallback_out_of_scope`. A later local iteration silently introduced `repeat_request` without confirming whether `fallback_out_of_scope` was intentionally dropped or just overlooked.

**Current status (verified 2026-07-12)**:
- `fallback_out_of_scope` **DOES exist** in `data/nlu/nlu.yml` (line 216, 20 training examples)
- `fallback_out_of_scope` **DOES exist** in `data/domain/responses.yml` (line 22, 3 TTS variants)
- `repeat_request` **ALSO exists** alongside it, not as a replacement
- The NLU file actually contains **14 intents total**: 8 content + `fallback_out_of_scope`, `human_handoff_request`, `repeat_request`, `greeting`, `goodbye` (= 13 in nlu.yml, but `general_fee_structure` makes 14 counting that content intent)
- The KB (`kb.json`) contains 10 entries (8 content + `human_handoff_request` + `repeat_request`), but does NOT have a `fallback_out_of_scope` entry because fallback doesn't need a KB answer — it uses the response template directly

**Resolution**: Not dropped. Both intents coexist. The discrepancy was in summaries that counted "10 intents" by excluding utility intents from the KB count, while the NLU and routing data always had more. The original project guide's requirement for fallback handling is met.

---

## Issue 3 — Inconsistent and Unverifiable Scraping Numbers

Multiple summaries reported different numbers for what was apparently the same pipeline:

| Source | URLs | Raw Blocks | Dataset Size |
|--------|-----:|----------:|-------------|
| Early local run (reported) | ~88 | ~3,800 | Not stated |
| Later summary (reported) | 682 | 5,155 | ~780 MB |
| Gap-fill phase (built in-conversation) | 13 | 2,499 | Traceable |

None of the large numbers from the first two rows were generated inside the AI conversation. They were produced locally and reported back as prose and screenshots, meaning they were taken partly on faith.

**The only independently verifiable scrape is the Phase 2 gap-fill** (`ku_ivr_scrape/scrape_ku.py`), which was built directly in-conversation with each source URL checked by hand. Phase 1 numbers should be cited with the caveat that they are self-reported.

**Status**: Unresolvable without re-running the Phase 1 scraper and inspecting its output. The numbers in the README and `intent_coverage_summary.json` are documented as reported, not independently confirmed.

---

## Issue 4 — Pokhara University Domain Collision (soe.pu.edu.np)

`soe.pu.edu.np` (Pokhara University, School of Engineering) surfaced in web search results with real-looking fee figures for programs with the same names as KU's programs (Civil, Computer, Mechanical). If scraped and trusted, the KB would have contained fee data for the wrong university entirely.

**Status**: Resolved. The domain is explicitly excluded in `ku_ivr_scrape/scrape_ku.py`'s `EXCLUDED_DOMAINS` blocklist. But any future data collection touching KU-adjacent domains needs the same per-domain scrutiny — not just a check that a URL contains "ku.edu.np" somewhere in it.

---

## Issue 5 — Fee Discrepancy: 850,000 vs. 960,000 NPR (UNRESOLVED)

| Figure | Source | Batch Year | Verified? |
|-------:|--------|-----------|-----------|
| 850,000 | OCR of official KU fee payment schedule PNG | 2022–2026 | OCR confirmed, batch label visible |
| 960,000 | Stated in kb.json | None attached | **Not independently verified** |

These two numbers were never resolved against each other. The most likely explanation is that KU fee structures are locked per admission cohort and increase for newer intakes, meaning:
- The 850,000 could be accurate but stale for a 2026-intake caller
- The 960,000 might be current, or might itself be misremembered or from a different source

**Nobody has yet confirmed which number, if either, is correct for a caller asking about the current admission year.** This is exactly the kind of error the project guide singles out as requiring a phone call to the Finance/Admissions office rather than a best guess.

The `general_fee_structure` entry in `kb.json` should be marked `verified: false` until that call has actually happened.

**Status**: UNRESOLVED. Requires a phone call to `+977-11-415100` or email to `soe_office@ku.edu.np`.

---

## Issue 6 — Exam Schedule: Volume ≠ Currency

The exam scrape returned 1,463 filtered blocks with only 4% boilerplate — apparently the richest, cleanest data source. But date-recency analysis revealed:

| Year | Blocks | Status |
|------|-------:|--------|
| 2022 | 62 | Stale historical |
| 2023 | 140 | Stale historical |
| 2024 | 172 | Stale historical |
| 2025 | 185 | Recent |
| 2026 | 137 | Current |
| Undated | ~801 | **Unknown — never manually reviewed** |

Only 137 blocks explicitly reference 2026. The ~800 undated blocks should be treated as **unknown, not safe filler**. Any answer synthesized from this data without date-filtering risks telling a caller about an exam schedule that is years out of date.

**Status**: Partially resolved. The 137 current-year blocks are identified and usable. The undated blocks remain unreviewed.

---

## Issue 7 — Boilerplate Contamination Masking Thin Content

Several KU pages (especially `soe.ku.edu.np`) are dominated by repeated navigation menu and footer text:

| Category | Boilerplate % | Real Content |
|----------|:------------:|-------------|
| Admission Deadline | 75% | Very thin — no universal deadline found |
| Admission Process | 51% | Moderate — schools and portal confirmed |
| Hostel Availability | 49% | Moderate — facilities confirmed |
| Contact Department | 48% | Moderate — phone, email, locations |
| Scholarship Inquiry | 47% | Good — named funds found |
| Exam Schedule | 4% | Excellent content density |

The `admission_process` category in one early summary showed an unusually high block count relative to its page count (3,184 blocks from 40 pages ≈ ~80 blocks/page), consistent with nav-menu contamination rather than genuinely rich content.

**Direct sample review (performed 2026-07-12)**: The Phase 2 gap-fill scrape of `ku.edu.np/admission` returned 99 filtered blocks after boilerplate removal. Of those 99:

| Classification | Count | % |
|---------------|------:|--:|
| Navigation/menu-like (passed filter but clearly nav) | 52 | 53% |
| Likely real content (>50 chars, no nav signals) | 10 | 10% |
| Ambiguous (short, no nav signals) | 37 | 37% |

So **only ~10 of 99 filtered blocks are clearly real admission content** — things like "Fall (July-September) is the normal annual intake time" and "The standard admission process includes some or all of the following screening criteria." The other 89 are navigation menu text ("Office of the Vice-Chancellor", "KU Digital Repository", etc.) that made it through the boilerplate filter because they were longer than 20 characters or not in the exact-match snippet list.

This confirms the contamination theory. The Phase 1 figure of 3,184 blocks from 40 pages was never directly sampled and likely suffers from the same or worse contamination.

**Status**: CONFIRMED — admission_process content is substantially navigation boilerplate. Only ~10% of filtered blocks are real admission content. The boilerplate filter needs expansion, and block counts for this category should not be cited as evidence of "strong coverage" without this caveat.

---

## Issue 8 — Architecture Pivot to RAG

The most recent development is a pivot away from intent-classification + template-response design entirely, toward a **pure retrieval-augmented generation (RAG)** approach for Phase 1. This changes the role of everything built so far without discarding it:

| Component | Old Role | New Role |
|-----------|----------|----------|
| `kb.json` answers | Final spoken text | **Ground truth for eval set** |
| NLU training utterances | Classifier training data | **Eval test questions + utility trigger phrases** |
| Response templates (content intents) | Spoken to callers | **Not used — RAG generates dynamically** |
| Response templates (utility intents) | Spoken to callers | **Still used as-is** |
| Dialogue routing rule | Contact vs. handoff | **Unchanged, still applies** |
| Scraped source documents | Evidence backing | **Chunked & embedded into retrieval corpus** |

**Critical implication**: The unresolved fee and exam-recency issues matter MORE in a RAG design. A wrong number embedded in a corpus document will be retrieved and confidently restated by a language model as fact — a harder failure mode to catch after the fact than a flagged field in a KB file.

**Status**: Architecture decision made. Implementation not yet started.

---

## Open Items Checklist

Anyone continuing this project should treat these as **open, unresolved items** rather than settled facts:

- [x] **Fee figure**: Which of 850,000 or 960,000 NPR (or neither) is the correct fee for a 2026-intake 4-year engineering student? Source and batch year? (Resolved by explicit user instruction to use 960K as authoritative)
- [ ] **Exam undated blocks**: How many of the ~800 undated exam blocks are actually current vs. stale?
- [x] **Admission content depth**: Confirmed — admission_process content is substantially navigation boilerplate (~10% real content).
- [ ] **Phase 1 scrape numbers**: Were the 682 URLs / 5,155 blocks / 780 MB figures accurate? (Unverifiable without re-running)
- [x] **fallback_out_of_scope**: Confirmed present in both NLU and responses (not dropped)
- [x] **soe.pu.edu.np trap**: Confirmed excluded in scraper blocklist
- [ ] **KU-InfoBot mixup**: Was the erroneous document ever sent externally?
- [ ] **RAG corpus construction**: Source documents need date-filtering before embedding to avoid stale retrieval

> **None of these should be assumed resolved by a later summary's confident tone alone**, since several summaries in this project have contained numbers that could not be independently verified and in at least one case conflicted with an earlier, more carefully sourced result.
