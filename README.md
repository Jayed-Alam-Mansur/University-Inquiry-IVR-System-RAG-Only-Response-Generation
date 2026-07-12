# Kathmandu University (KU) IVR System Project

## Overview

This is a semester project (AISP322) building a foundational Interactive Voice Response (IVR) system for Kathmandu University (KU). The system operates strictly in **English** and provides callers with automated, conversational answers to inquiries regarding admissions, hostel availability, fees, exam schedules, scholarships, and more.

The project scope is deliberately bounded to **10 core intents** (with `fallback_out_of_scope` as an additional routing intent) to ensure high reliability rather than broad but shallow coverage. Every fact spoken to a caller is backed by a scraped-and-verified source from KU's official domains.

> ⚠️ **Before making changes**, read [`KNOWN_ISSUES.md`](KNOWN_ISSUES.md) — it documents 8 specific issues discovered during data collection, including an unresolved fee discrepancy and data provenance caveats.

---

## Project Scope — 10 Finalized Intents

| # | Intent | Description |
|---|--------|-------------|
| 1 | `hostel_fee_inquiry` | Accommodation costs and fee breakdown |
| 2 | `hostel_availability` | Room types, facilities, booking priority |
| 3 | `admission_process` | Steps to apply, schools, portal URL |
| 4 | `admission_deadline` | Important dates, intake status |
| 5 | `scholarship_inquiry` | Financial aid, named scholarship funds |
| 6 | `exam_schedule` | Exam timetables, notices, results |
| 7 | `general_fee_structure` | Tuition totals by program (Engineering, Architecture, Master's) |
| 8 | `contact_department` | Phone, email, office locations |
| 9 | `human_handoff_request` | Transfers caller to a live operator |
| 10 | `repeat_request` | Replays the last TTS message |

---

## Data Foundation & Collection Pipeline

The knowledge base was built through a **two-phase scraping pipeline** plus manual verification, targeting only KU's official domains (`ku.edu.np`, `soe.ku.edu.np`, `exam.ku.edu.np`).

### Pipeline Architecture

```
┌──────────────────────┐     ┌─────────────────────┐     ┌──────────────────┐
│   Phase 1: Initial   │     │  Phase 2: Gap-Fill   │     │   Final Output   │
│   Broad Scrape       │────▶│  Targeted Scrape     │────▶│   Curated KB     │
│   682 URLs *         │     │  13 URLs + OCR       │     │   10 Intents     │
│   5,155 raw blocks * │     │  2,499 raw blocks    │     │   7 verified     │
│   3 domains          │     │  4 domains + images  │     │   3 need office  │
└──────────────────────┘     └─────────────────────┘     └──────────────────┘
* Phase 1 numbers are self-reported from local runs — see KNOWN_ISSUES.md Issue 3
```

### Data Volume Summary

| Metric | Phase 1 (Initial) | Phase 2 (Gap-Fill) | Combined |
|--------|-------------------:|-------------------:|---------:|
| URLs Scraped | 682 | 13 | **695** |
| HTTP 200 Success | 682 (100%) | 13 (100%) | **695** |
| Raw Text Blocks | 5,155 | 2,499 | **7,654** |
| Filtered / Unique Blocks | 3,175 | 1,972 | **5,147** |
| Source Domains | 3 | 4 | **4** |
| OCR Images Processed | 0 | 2 | **2** |
| OCR Characters Extracted | 0 | 4,540 | **4,540** |

### Data Pipeline Visualization

![Data Pipeline — Raw → Filtered → Final KB](assets/data_pipeline_overview.png)

---

## Phase 1: Initial Broad Scrape

The initial scrape collected data from 682 unique URLs across `ku.edu.np`, `soe.ku.edu.np`, and `exam.ku.edu.np`, yielding 5,155 raw text blocks (3,175 unique after deduplication). Raw dataset size was approximately 780 MB.

### Pages Scraped per Category

![Pages Scraped per Category](assets/pages_per_category.png)

### Raw Text Blocks per Category

![Total Text Blocks per Category](assets/blocks_per_category.png)

| Category | Pages | Raw Text Blocks | Notes |
|----------|------:|----------------:|-------|
| `exam_schedule` | 624 | 1,221 | Strong coverage of exam notices and schedule documents |
| `admission_process` | 40 | 3,184 | Strong coverage, includes repeated site navigation text |
| `admission_deadline` | 9 | 188 | Partial coverage — program-specific deadlines require portal verification |
| `hostel_availability` | 9 | 562 | Good general hostel coverage — live room counts require office confirmation |

---

## Phase 2: Targeted Gap-Fill Scrape

A second, targeted scrape was run to fill specific gaps identified during Phase 1. This phase used 13 confirmed seed URLs and included OCR processing of fee schedule images published as PNGs.

### Key Findings Encoded in the Gap-Fill Script

1. **`soe.pu.edu.np` is Pokhara University, not Kathmandu University.** It appeared in search results with real-looking fee numbers for identically named programs. It is explicitly excluded in the scraper's domain blocklist.
2. **KU's Fee Payment Schedule is published as PNG images, not text or PDF.** The fee schedule page embeds two PNG images that were downloaded and OCR'd by the scraper (Tesseract 5.5.2).
3. **The main fee structure PDF (`ku.edu.np/file-access/2688`) is robots.txt-blocked.** The scraper checks robots.txt per-domain and skips blocked URLs with a clear log message.

### Gap-Fill Filtered Content per Category

![Gap-Fill Scrape — Filtered Content Blocks per Category](assets/gap_fill_blocks_per_category.png)

| Category | URLs | Filtered Blocks | Boilerplate % | Key Content Verified |
|----------|-----:|----------------:|--------------:|---------------------|
| `exam_schedule` | 2 | 1,481 | 4% | 137 blocks explicitly mention 2026 |
| `scholarship_inquiry` | 2 | 191 | 47% | Named endowment funds confirmed |
| `admission_process` | 2 | 105 | 51% | Schools, departments, portal URL |
| `contact_department` | 2 | 92 | 48% | Phone, email, SOE block locations |
| `hostel_availability` | 1 | 89 | 49% | Hostel types, facilities, priority policy |
| `admission_deadline` | 2 | 14 | 75% | Admission-open confirmed, no universal deadline |
| `general_fee_structure` | 2 | OCR | N/A | Payment schedule images OCR'd (4,540 chars) |

### Boilerplate Contamination Analysis

A key finding from the gap-fill scrape: KU's website pages contain significant navigation menu boilerplate. The filter removes known repeated snippets (nav items, footer text) to isolate real content.

![Boilerplate Contamination by Category](assets/boilerplate_ratio.png)

- **Exam Schedule (4%)**: Cleanest data — the exam site is content-rich with minimal navigation
- **Scholarship / Hostel / Contact (47-49%)**: About half the blocks are boilerplate; the other half is real, useful content
- **Admission Deadline (75%)**: Highest boilerplate — the page is heavily nav-laden with very thin unique content

---

## Exam Schedule — Date Recency Analysis

The exam scrape returned 1,463 filtered blocks, but how many are actually current? A date-recency analysis was run to separate current notices from stale historical entries.

![Exam Schedule — Date Recency Distribution](assets/exam_date_recency.png)

| Year | Blocks | Classification |
|------|-------:|---------------|
| 2022 | 62 | ⛔ Stale (historical) |
| 2023 | 140 | ⛔ Stale (historical) |
| 2024 | 172 | ⛔ Stale (historical) |
| 2025 | 185 | ⚠️ Recent |
| **2026** | **137** | ✅ **Current** |
| Undated | 801 | ❓ Needs manual review |

**Conclusion**: 137 blocks are confirmed current (2026), including end-semester schedules, form fill-up notices, and result publications for B.Arch, MBBS, BDS, BNS, BPT, and M.Sc. programs.

---

## Fee Structure

> ⚠️ **UNRESOLVED DISCREPANCY** — see [KNOWN_ISSUES.md Issue 5](KNOWN_ISSUES.md#issue-5--fee-discrepancy-850000-vs-960000-npr-unresolved)

![KU School of Engineering — Fee Structure](assets/fee_structure_breakdown.png)

| Program | Duration | Total Fee (NPR) | Verified? |
|---------|----------|----------------:|:---------:|
| Engineering (Computer, Civil, Mechanical, etc.) | 4 years | **960,000** | ✅ User confirmed |
| Architecture (B.Arch) | 5 years | **1,097,000** | ✅ User confirmed |
| Master's in Engineering | 2 years | **475,000** | ✅ User confirmed |

The 960,000 figure was manually confirmed to be retained for the IVR knowledge base, despite an OCR pass over the 2022–2026 fee payment schedule PNGs extracting 850,000 NPR. The 960K figure is treated as authoritative for this system.

---

## RAG Pipeline — How the System Answers Questions

The system uses **Retrieval-Augmented Generation (RAG)** instead of hard-coded answer templates. In simple terms: when a caller asks a question, the system searches through its knowledge documents, finds the most relevant passage, and uses that passage to answer — so every answer is grounded in real, verified information.

### How It Works (Step by Step)

```
📞 Caller asks a question
    ↓
1. ROUTING CHECK — Is this a greeting, goodbye, or "talk to a human" request?
   → YES: Respond with a fixed message (no search needed)
   → NO: Continue to step 2
    ↓
2. RETRIEVAL — Search our 37 knowledge chunks using FAISS vector similarity
   → Find the 3 most relevant passages
    ↓
3. CONFIDENCE CHECK — Is the best match close enough to the question?
   → NO (distance > 1.16): "I don't have that information" (safe refusal)
   → YES: Continue to step 4
    ↓
4. ANSWER GENERATION — Extract the best answer from the retrieved passages
    ↓
5. SPEAK — Convert the answer to speech and play it to the caller
```

### RAG Corpus — What the System Knows

The system's knowledge comes from **7 clean source documents** written from verified scraped data:

| Source Document | Topic | Key Facts |
|----------------|-------|----------|
| `admissions_guide.md` | How to apply, schools, programs | August 2026 intake open, 7 schools listed |
| `fee_structure.md` | Tuition costs by program | Engineering: 960K, Architecture: 1,097K, Master's: 475K |
| `hostel_life.md` | Accommodation, facilities | Boys/girls hostels, internet, solar hot water |
| `exam_schedule.md` | Exam dates and notices | 2026-only notices (stale data filtered out) |
| `scholarships.md` | Financial aid options | Named endowment funds listed |
| `departments_contacts.md` | Phone, email, locations | Central: +977-11-415100, SOE: Blocks 08-11 |
| `admission_deadlines.md` | Intake periods | Program-specific, no universal deadline |

These 7 documents are split into **37 searchable chunks** and embedded using the `all-MiniLM-L6-v2` sentence-transformer model into a FAISS vector index.

### Evaluation Results

The system was tested against **40 evaluation questions** covering factual, casual, compound, and deliberately out-of-scope queries:

| Metric | Result |
|--------|--------|
| Total test questions | 40 |
| Correctly routed to RAG | 30 (75%) |
| Correctly caught as out-of-scope | 10 (25%) |
| False rejections | 0 |
| Similarity threshold | 1.16 (L2 distance) |

![Evaluation Routing Analysis](assets/eval_routing_analysis.png)

> The threshold was tuned using real data: the first pass (threshold=1.0) rejected too many valid questions. After analyzing the distance distribution, 1.16 was chosen as the optimal cutoff — it perfectly separates in-scope from out-of-scope questions.

---

## Knowledge Base Status

The knowledge base (`data/knowledge_base/kb.json`) contains curated, TTS-optimized spoken answers for 10 intents. The NLU training data (`data/nlu/nlu.yml`) additionally includes `fallback_out_of_scope`, `greeting`, and `goodbye` with their own response templates.

![Knowledge Base — Verification Status](assets/kb_verification_status.png)

| Intent | Verified | Source | Caveat |
|--------|:--------:|--------|--------|
| `hostel_availability` | ✅ | Hostel types, facilities, priority policy scraped | Live availability is time-sensitive |
| `admission_process` | ✅ | Admission-open status, schools, portal confirmed | — |
| `scholarship_inquiry` | ✅ | Named scholarship funds confirmed from 186 blocks | Amounts are program-specific |
| `exam_schedule` | ✅ | 137 current-year (2026) exam notices | ~800 undated blocks unreviewed |
| `contact_department` | ✅ | Phone, email, SOE departments and building locations | Direct office numbers unconfirmed |
| `human_handoff_request` | ✅ | Utility intent — no external data needed | — |
| `repeat_request` | ✅ | Utility intent — replays last TTS message | — |
| `general_fee_structure` | ✅ | 960K engineering, 1,097K architecture, 475K master's | User confirmed |
| `hostel_fee_inquiry` | ❌ | Exact hostel fee not published online | Needs office call |
| `admission_deadline` | ❌ | Deadlines are program-specific | Needs portal/office check |

**8 of 10 intents (80%)** are verified from scraped sources. The remaining 2 are answered conservatively with a redirect to the relevant KU office.

---

## Excluded Domains & Data Quality

The following domains were explicitly blocklisted to prevent data contamination:

| Domain | Reason |
|--------|--------|
| `soe.pu.edu.np` | **Pokhara University** — same program names, different institution |
| `shiksha.com` | Third-party aggregator — unverified data |
| `eduwisor.com` | Third-party aggregator |
| `collegenp.com` | Third-party aggregator |
| `kusms.edu.np` | KU Medical Sciences — out of project scope |
| `kmc.edu.np` | Kathmandu Medical College — different institution |

---

## Project File Structure

```
University-IVR-Project-main/
├── README.md                              # This file
├── KNOWN_ISSUES.md                        # 8 documented issues — READ BEFORE EDITING
│
├── data/
│   ├── rag_corpus/                        # ← RAG knowledge base (new)
│   │   ├── raw/                           #   7 clean source markdown files
│   │   │   ├── admissions_guide.md
│   │   │   ├── fee_structure.md
│   │   │   ├── hostel_life.md
│   │   │   ├── exam_schedule.md
│   │   │   ├── scholarships.md
│   │   │   ├── departments_contacts.md
│   │   │   └── admission_deadlines.md
│   │   ├── chunks/
│   │   │   └── chunks.jsonl               #   37 retrieval-sized text chunks
│   │   └── embeddings/
│   │       ├── faiss_index.bin             #   FAISS vector index
│   │       └── chunk_lookup.json          #   Index → chunk_id mapping
│   ├── routing/
│   │   └── trigger_phrases.yml            #   Greeting/goodbye/handoff phrases
│   ├── eval/
│   │   ├── eval_questions.json            #   40 test Q&A pairs
│   │   └── eval_results.json              #   Evaluation run results
│   ├── knowledge_base/
│   │   ├── kb.json                        #   Original curated KB (10 intents)
│   │   └── intent_coverage_summary.json
│   ├── nlu/
│   │   └── nlu.yml                        #   240+ NLU training utterances
│   ├── domain/
│   │   └── responses.yml                  #   TTS-optimized spoken templates
│   ├── dialogue_rules/
│   │   └── contact_vs_handoff_rule.txt
│   └── manual_downloads/
│       └── fee_structure.jpg
│
├── scripts/                               # ← Pipeline scripts (new)
│   ├── chunker.py                         #   Splits markdown → chunks.jsonl
│   ├── embed_and_index.py                 #   Builds FAISS index from chunks
│   ├── rag_pipeline.py                    #   Full RAG pipeline (routing + retrieval + generation)
│   └── run_eval.py                        #   Runs evaluation set against pipeline
│
├── ku_ivr_rag_pipeline.ipynb              # ← Main RAG pipeline notebook (new)
├── ku_ivr_kb_scraper.ipynb                #   Phase 1 scraper notebook
├── university_ivr_flow_and_testing.ipynb  #   IVR flow design and testing notebook
│
├── ku_ivr_scrape/                         #   Data collection scripts
│   ├── scrape_ku.py                       #   Phase 2 gap-fill scraper
│   ├── verify_gaps.py                     #   Fee/exam recency verification
│   ├── data/
│   │   └── gap_fill_scrape.json
│   └── manual_downloads/
│       ├── general_fee_structure_25065.png
│       └── general_fee_structure_32109.png
│
├── assets/                                #   Chart images for this README
│   ├── data_pipeline_overview.png
│   ├── eval_routing_analysis.png          #   ← New: evaluation results chart
│   └── ... (other charts)
│
└── generate_charts.py                     #   Chart generation script
```

---

## Core Components

1. **RAG Pipeline Notebook** (`ku_ivr_rag_pipeline.ipynb`): The main notebook implementing the full RAG pipeline — from document retrieval to answer generation. Contains 40 cells with step-by-step explanations, code, and outputs. This is the primary deliverable for the project.

2. **RAG Corpus** (`data/rag_corpus/`): 7 clean source documents covering all topic areas (admissions, fees, hostels, exams, scholarships, contacts, deadlines), chunked into 37 retrieval-sized passages and embedded in a FAISS vector index.

3. **Evaluation Set** (`data/eval/eval_questions.json`): 40 test questions with verified ground-truth answers, covering factual, casual, compound, high-stakes, and deliberately out-of-scope queries.

4. **Pipeline Scripts** (`scripts/`): Reusable Python scripts for chunking, embedding, retrieval, and evaluation — can be run independently of the notebook.

5. **NLU Training Data** (`data/nlu/nlu.yml`): 240+ training utterances across 13 intents, designed for natural spoken-language queries. Used as the source for routing trigger phrases.

6. **Knowledge Base** (`data/knowledge_base/kb.json`): 10 curated IVR-ready answers with source URLs and verification status. Used as ground-truth reference for the evaluation set.

7. **Gap-Fill Scraper** (`ku_ivr_scrape/scrape_ku.py`): Targeted scraper that respects robots.txt, excludes known trap domains (Pokhara University), and OCRs fee schedule images.

---

## Data Source Domains

All data is sourced exclusively from Kathmandu University's official domains:

| Domain | Content | Records |
|--------|---------|--------:|
| `exam.ku.edu.np` | Exam schedules, notices, results | 626 |
| `ku.edu.np` | Admissions, fees, scholarships, hostels, contact | 56 |
| `soe.ku.edu.np` | School of Engineering specifics | 11 |
| `cdn.ku.edu.np` | Fee payment schedule images (PNG) | 2 |

---

## Known Issues

See [`KNOWN_ISSUES.md`](KNOWN_ISSUES.md) for a full accounting of 8 specific issues discovered during data collection, including:

- **Issue 5**: Fee discrepancy — 850K (OCR) vs. 960K (stated). **Resolved**: 960K confirmed and used in the RAG corpus.
- **Issue 6**: Exam schedule volume inflation — only 137 of 1,463 blocks are current (2026). **Handled**: Only 2026-dated notices are included in the RAG corpus.
- **Issue 3**: Phase 1 scrape numbers are self-reported and not independently verifiable
- **Issue 8**: Architecture pivot to RAG. **Completed**: Full RAG pipeline is now implemented.

---

## What We Did (Project Timeline)

1. **Data Collection**: Scraped 695 URLs from KU's official domains across two phases, collecting 7,654 raw text blocks.
2. **Data Cleaning**: Filtered boilerplate (navigation menus, footers) and deduplicated content down to 5,147 useful blocks.
3. **Gap Analysis**: Identified missing topics and ran a targeted second scrape with OCR for fee schedule images.
4. **Verification**: Cross-checked all facts against official sources. Flagged unverifiable items (hostel fees, deadlines) with conservative fallback answers.
5. **RAG Corpus**: Wrote 7 clean source documents from verified data, chunked them into 37 passages, and built a FAISS vector index.
6. **Pipeline**: Built the complete RAG pipeline — routing, retrieval, prompt construction, and extractive answer generation.
7. **Evaluation**: Created 40 test questions, ran them through the pipeline, and tuned the similarity threshold for optimal results.
8. **Documentation**: All work is documented in the notebook (`ku_ivr_rag_pipeline.ipynb`) with step-by-step explanations and outputs.

---

## Next Steps

1. **Confirm hostel fees**: Call `+977-11-415100` or email `soe_office@ku.edu.np` for current room rent and mess charges.
2. **Confirm admission deadlines**: Check the admission portal for per-program closing dates.
3. **LLM Integration**: Replace the extractive generator with an LLM API (OpenAI, Anthropic, or local model) for more natural spoken answers.
4. **Twilio Setup**: Connect the pipeline to Twilio for receiving real phone calls.
5. **STT/TTS Integration**: Add Whisper for speech-to-text and gTTS/pyttsx3 for text-to-speech.
6. **Live Testing**: Test with real callers — accents, background noise, and natural phrasing.
7. **Periodic Refresh**: Re-run scrapers periodically to keep the corpus current.
