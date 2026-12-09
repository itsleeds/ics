# Forensic Audit of the Legacy LCWIP/PCT Corpus & Pipeline (2026)

**Repository:** `/home/robin/github/itsleeds/ics` (branch `refactor/local-ai-pipeline-2026`)  
**Audit Scope:** Legacy ingestion scripts (`scripts/`), raw & markdown corpora (`data-govuk-2026-raw/`, `data-govuk-2026-md/`), extraction outputs (`results/extracted/`, `results/extracted_passes/`, `results/results.json`, `results/results_flat.csv`), and England Local Transport Authority (LTA) reference tables (`data/`).  
**Backfill Manifest:** [`pipeline/data/backfill_urls.json`](file:///home/robin/github/itsleeds/ics/pipeline/data/backfill_urls.json) and [`pipeline/data/backfill_urls.csv`](file:///home/robin/github/itsleeds/ics/pipeline/data/backfill_urls.csv) (**75** verified URLs across **29** English LTAs).

---

## 1. Executive Summary & Corpus Inventory

A programmatic, disk-verified forensic audit of the legacy LCWIP/PCT pipeline uncovered **six structural failure modes** that compromise both document-level metadata accuracy and England-wide LTA coverage statistics in `results/results.json` and `results/results_flat.csv`.

### 1.1 Exact Legacy Pipeline Counts (Verified from Disk)

| Pipeline Stage / Artifact | Exact Count | Breakdown / Notes |
|---|---:|---|
| `data/LCWIP_database.json` (legacy seed DB) | **94** | Deduplicates to **90** unique seed URLs in `candidates.json` |
| `scripts/candidates.json` | **199** | `seed-94db`: **90**, `web-search`: **109** |
| `scripts/documents.json` | **240** | `ok`: **219**, `failed`: **20**, `missing`: **1** |
| `data-govuk-2026-raw/` | **231** | `.pdf`: **213**, `.html`: **18** (includes **15** SHA-256 duplicate files across 11 groups) |
| `data-govuk-2026-md/` | **244** | `download_failed`: **21**, `[No extractable text]` / `<100` chars: **7**, `*-combined.md`: **1** |
| `results/extracted/*.json` (excl. `_progress.json`) | **235** | **111** Ollama (`gemma4-12b-hermes`) schema + **124** Gemini 4-pass schema (**48** in `extracted_dups_backup/`) |
| `results/extracted_passes/*.json` | **632** | Pass cache keyed by mutable integer `idx` (**132** `pass3` files disagree with `extracted/*.json`) |
| `results/results_2026_only.json` | **235** | Raw 2026 extraction set |
| `results/results.json` & `results/results_flat.csv` | **232** | `_source_tag == '2026'`: **228**, `_source_tag == 'existing94'`: **4** |
| `data/transport_authorities_2026.geojson` | **74** | Missing **4** English LTAs (**Leicester**, **Leicestershire**, **Rutland**, **Lincolnshire**) vs **78** actual 2026 English LTAs |

### 1.2 Headline Severity Summary

1. **Catastrophic Pass-Cache Cross-Contamination (33 confirmed corrupted records; 132 pass-cache drifts):** Because `03_build_documents.py` re-sorts `documents.json` alphabetically by URL and assigns sequential `idx` integers while `04_run_extract.py` caches `results/extracted_passes/{sidx}_pass{1..4}.json` by `idx` (not URL hash), inserting new URLs caused `04_run_extract.py` to silently graft Pass 1–4 metadata from *different councils* onto shifted URLs — including populating **5 failed downloads** with full extracted metadata from unrelated authorities.
2. **Regex Pre-Filter Blind Spot (81 / 235 = 34.5% documents skipped):** `04_run_extract.py` skips LLM Passes 1, 2, and 4 whenever a narrow regex finds zero PCT hits, forcing `other_tools_used = null` on **81/81** (100%) and `prioritisation_integration` / `specific_evidence_of_impact = null` on **80/81** non-PCT documents, while missing legitimate variants (`PCTx6` in Blackburn with Darwen).
3. **Hard Character Truncation Causing Confirmed False Negatives:** `02_download_and_md.py` truncates `.md` text at **200,000 chars** (**33** documents truncated) and `04_run_extract.py` truncates LLM inputs at **120,000 chars** for Gemini (**87** documents) and **80,000 chars** for OpenRouter (**119** documents). In North Somerset/West of England (`0119-CD7-47`), the first PCT mention appears at **char 224,678**, causing a verified false negative (`mentions_pct = False`). Two further PDFs (`0114` TravelWest at char 186,484; `0208` Dorset ATIP Dec 2025 at char 136,193) have their first PCT mention beyond Gemini's 120k cutoff.
4. **OCR / Scanned / Broken PDF & HTML-as-PDF Blind Spot:** **9** PDFs have **0.0 chars/page** in `pdftotext` (Portsmouth's 58-page main LCWIP draft + all 8 Isles of Scilly PDFs), **1** HTML page was saved as a `.pdf` (`0141` Wiltshire), **5** West Yorkshire files are `0 B` empty `.pdf`s, **1** PDF has 15.07% custom-glyph encoding garbage (`0101` Brentwood Appendix D), and **18** raw files are `.html` pages (including 4 EngagementHQ viewer stubs that missed `/download`).
5. **Mixed Engines, Schema Fragmentation & Lookup Table Bugs:** `results/extracted/` mixes **111** Ollama (`gemma4-12b-hermes`) records with **124** Gemini (`gemini-3.1-flash-lite`, silently overriding `--model gemini-2.5-flash` in `04_run_extract.py:150`). `data/transport_authorities_2026.geojson` omits **4 English LTAs** (Leicester, Leicestershire, Rutland, Lincolnshire), and `data/la_transport_authority_lookup.csv` mis-maps Berkshire → Surrey, West Berkshire → Reading, TfSE → Hampshire, and Leicestershire/Rutland → East Midlands Combined Authority.
6. **Non-LCWIP / Appendix Pollution & England Coverage Gaps:** **40** records in `results.json` are non-LCWIPs (DfT LTN 1/20, Capability Ratings 2025, Sheffield Cycle Forum Notes, Bedford 2010 strategy, Southampton walking-only LWIP, AtkinsRéalis homepage) and **39** are appendices/technical annexes. Across **78** English LTAs, **4** have zero documents, **1** has scanned-only PDFs, **5** have only non-LCWIP/appendix/broken records, **7** have `mentions_pct = False` (suspect false negatives or missing technical appendices), and **15** have only 2018–2021 LCWIPs.

---

## 2. Detailed Forensic Findings by Failure Mode

### 2.1 (a) Regex Pre-Filter Blind Spot (`scripts/04_run_extract.py`)

In `scripts/04_run_extract.py` (lines 85–99 and 324–342), `pre_extraction_pct_scan()` checks only three patterns (`\bPCT\b`, `Propensity\s+to\s+Cycle\s+Tool`, `pct\.bike`). When `total_mentions == 0`, the script **skips LLM Passes 1, 2, and 4 entirely** and writes hardcoded `null` values.

- **Documents skipped by pre-filter:** **81 / 235** (`34.5%`) of `results/extracted/*.json` have `n_mentions_pct == 0`.
- **Lost non-PCT intelligence across all 81 skipped documents:**
  - `other_tools_used`: **81 / 81** (`100%`) forced to `null` — making it impossible to know what alternative planning tools (e.g., Strava Metro, WRAT, RST, AMAT, CyIPT, Census 2021 O-D models, MapInfo/QGIS bespoke scoring) were used by authorities that did *not* cite PCT.
  - `prioritisation_integration`: **80 / 81** (`98.8%`) forced to `null`.
  - `specific_evidence_of_impact`: **80 / 81** (`98.8%`) forced to `null`.
- **Regex boundary false negatives & false-positive risks:**
  - `0199-BwD-LCWIP-Phase-3-Prioritisation-report.md` (Blackburn with Darwen): contains `"Cycling demand (PCTx6)"`, missed by `\bPCT\b` because `x` is a word character (required a manual override in `scripts/cleanup_results.py:78-97`).
  - `0219-local-cycling-and-walking-programme-executive-summary-pdf.md` (Tees Valley): contains `"propensity to cycle"` (without `"Tool"`), missed by `Propensity\s+to\s+Cycle\s+Tool`.
  - `0229-activetravelstrategy-pdf.md` (Bedford 2010): contains `"PCTs and local transport teams"` referring to **NHS Primary Care Trusts**, demonstrating why raw acronym regexes without semantic disambiguation risk false positives.
- **Query truncation in discovery (`scripts/00_search_authorities.py:164`):** `queries = queries[:9]` silently drops district and historical-name queries for large shire counties (e.g., Kent, Essex, Lancashire, Hampshire, Hertfordshire, Surrey each have 10–12 constituent districts).

---

### 2.2 (b) OCR / Scanned / Corrupted / Truncated PDF Audit (`data-govuk-2026-raw/` & `data-govuk-2026-md/`)

Every one of the **231** files in `data-govuk-2026-raw/` (`213 .pdf`, `18 .html`) and **244** files in `data-govuk-2026-md/` was programmatically inspected using magic-byte checks, `pdfinfo`, `pdftotext`, SHA-256 hashing, and character-encoding analysis.

#### HTML Pages & Zero-Byte Files Saved with `.pdf` Extension (6 files)

Because `02_download_and_md.py:189` checks `is_pdf = ("pdf" in ctype.lower()) or u.lower().endswith(".pdf") or raw.startswith(b"%PDF")`, soft-404/WAF HTML responses served at `.pdf` URLs are saved as `.pdf`.

| Raw Filename | Size (Bytes) | Actual Content / Failure | Source URL |
|---|---:|---|---|
| `0141-Wiltshire-Local-Cycling-and-Walking-Infr.pdf` | 32,096 | `<!DOCTYPE html>` page saved as `.pdf` | `https://cms.wiltshire.gov.uk/documents/s215882/Wiltshire%20Local%20Cycling%20and%20Walking%20Infrastructure%20Plan.pdf` |
| `wy_758f1d04.pdf` | 0 | Empty 0-byte file | *(orphan West Yorkshire fetch artifact)* |
| `wy_82018fd3.pdf` | 0 | Empty 0-byte file | *(orphan West Yorkshire fetch artifact)* |
| `wy_c6f65780.pdf` | 0 | Empty 0-byte file | *(orphan West Yorkshire fetch artifact)* |
| `wy_dfa5d0bd.pdf` | 0 | Empty 0-byte file | *(orphan West Yorkshire fetch artifact)* |
| `wy_e445d015.pdf` | 0 | Empty 0-byte file | *(orphan West Yorkshire fetch artifact)* |

#### Scanned / Zero-Text PDFs (`< 100` chars/page via `pdftotext`: 9 files — ALL `0.0` chars/page)

| Raw Filename | Size (Bytes) | Pages | `pdftotext` Chars | `.md` Body Len | Authority & Impact |
|---|---:|---:|---:|---:|---|
| `0076-LCWIP-Draft-for-consultation-web-pdf.pdf` | 8,426,821 | 58 | **0** | 79 (`[No extractable text]`) | **Portsmouth** main LCWIP draft — completely unscanned image PDF |
| `0177-Introduction-and-Forward-0-pdf.pdf` | 2,177,048 | 5 | **0** | 6,130 *(manual/OCR)* | **Isles of Scilly** — no native PDF text layer |
| `0178-Stage-1-Determining-Scope-0-pdf.pdf` | 1,012,752 | 3 | **0** | 74 (`[No extractable text]`) | **Isles of Scilly** Stage 1 — zero extracted text |
| `0179-Stage-2-Gathering-Information-0-pdf.pdf` | 1,257,696 | 4 | **0** | 8,337 *(manual/OCR)* | **Isles of Scilly** Stage 2 — no native PDF text layer |
| `0180-Stage-3-Network-Planning-for-Cycling-0-p.pdf` | 1,473,464 | 5 | **0** | 12,420 *(manual/OCR)* | **Isles of Scilly** Stage 3 — no native PDF text layer |
| `0181-Stage-3-4-Walking-and-Cycling-Assessment.pdf` | 1,331,802 | 4 | **0** | 83 (`[No extractable text]`) | **Isles of Scilly** Stage 3 & 4 — zero extracted text |
| `0182-Stage-4-Network-Planning-for-Walking-0-p.pdf` | 2,314,881 | 6 | **0** | 10,307 *(manual/OCR)* | **Isles of Scilly** Stage 4 — no native PDF text layer |
| `0183-Stage-5-Prioritising-Improvements-0-pdf.pdf` | 3,631,815 | 10 | **0** | 20,710 *(manual/OCR)* | **Isles of Scilly** Stage 5 — no native PDF text layer |
| `0184-Stage-6-Policy-Integration-and-Applicati.pdf` | 2,973,269 | 2 | **0** | 2,135 *(manual/OCR)* | **Isles of Scilly** Stage 6 — no native PDF text layer |

#### Custom-Glyph Encoding Garbage & High-PUA PDFs

- **Severe encoding garbage (1 file):** `0101-brentwood-Appendix_D.pdf` (45 pages, 53,645 chars) has **15.07% non-ASCII garbled glyphs** (broken ToUnicode CMap), making text-layer extraction unreadable and forcing ad-hoc page-image vision scanning (`scripts/scan_brentwood_vision.py`).
- **Elevated Private Use Area (PUA) glyph noise (43 files with `>50` PUA chars):** Highest counts occur in `0131-06928-LCWIP-Report-20250203-compressed-p.pdf` (South Hams/West Devon: 5,414 PUA chars across 598 pp), `0001-LCR-LCWIP-Final-pdf.pdf` (Liverpool City Region: 1,172 PUA chars, 2.14% non-ASCII), `0230-surrey-20heath...pdf` (1,116 PUA chars), `0075`/`0232` Epsom & Ewell (1,087 PUA chars), and `0231` Tandridge (1,010 PUA chars).

#### Hard Truncation Blind Spots (Confirmed PCT Loss!)

| Truncation Cutoff | Source Script & Line | Affected Docs | Confirmed Impact on PCT Detection |
|---|---|---:|---|
| **200,000 chars** | `scripts/02_download_and_md.py:209` (`body[:200000]`) | **33** | **`0119-CD7-47-West-of-England-Local-Cycling-and.pdf`** (231,733 chars): first PCT mention at **char 224,678** → truncated away → **false negative (`mentions_pct=False`)** |
| **120,000 chars** | `scripts/04_run_extract.py:156,170` (`doc_text[:120000]`) | **87** | **`0114-LCWIP-pdf.pdf`** (WECA TravelWest, first PCT at **char 186,484**) and **`0208-dorsetatipdec2025-pdf.pdf`** (Dorset ATIP Dec 2025, first PCT at **char 136,193**): Gemini never saw the PCT passages |
| **80,000 chars** | `scripts/04_run_extract.py:123` (`doc_text[:80000]`) | **119** | Additionally drops PCT passages in **`0022`** (West Sussex, char 93,820) and **`0096`** (TfSE, char 89,728) |

#### Download Failures (21 `.md` files) & HTML Stubs (18 raw `.html` files)

- **21 `download_failed` markdown files:**
  - **HTTP 404 (13):** Luton old URL (`0027`), 5 old West Yorkshire `westyorks-ca.gov.uk/media/` PDFs (`0042, 0043, 0045, 0046, 0048`), Lancaster (`0081`), 4 Wiltshire PDFs (`0120` Amesbury, `0121` Devizes, `0122` Trowbridge, `0140` Wiltshire Exec Summary), Farnham (`0124`), Norwich CitizenSpace (`0144`), Hertfordshire Active Travel Strategy (`0145`).
  - **HTTP 403 WAF/Bot-Blocked (7):** Tunbridge Wells Phase 2 (`0037`) & Phase 1 (`0176`), Loughborough Exec Summary (`0058`), Broads Authority (`0072`), Horsham (`0089`), Winchester (`0123`).
  - **SSL/Connection Failure (1):** Kent `kccmedia.kent.gov.uk` (`0142`).
- **18 raw `.html` files (non-PDF stubs):**
  - **4 EngagementHQ document viewer pages** (15–22 KB HTML wrappers downloaded without `/download`): `0013-25696.html` (RBWM), `0059-85658.html` (Hull), `0077-84124.html` (Oxfordshire Carterton), `0090-72175.html` (Kent KCWIP).
  - **3 Devon SharePoint HTML shells** (`0041`, `0049`, `0165`, yielding only 57–84 chars of text).
  - **1 Consultancy homepage junk download:** `0085-www-atkinsrealis-com.html` (462 KB AtkinsRéalis corporate homepage).
  - **10 Council HTML landing/news pages** instead of PDFs: `0078` (Isles of Scilly), `0082` (Cambridgeshire), `0083` (Swindon), `0091` (Devon), `0092` (Somerset), `0094` (Hertfordshire), `0095` (Three Rivers news item), `0098` (Plymouth), `0125` (Guildford), `0138` (Folkestone & Hythe).
- **Exact SHA-256 duplicate raw PDFs:** **11 groups / 15 redundant files** in `data-govuk-2026-raw/` (e.g., 3 identical 1.17 MB copies of Devon Countywide LCWIP `0127`/`0128`/`0162`; 2 identical 31.9 MB copies of Epsom & Ewell `0075`/`0232`; 2 identical 24.8 MB copies of Fylde Coast `0173`/`0202`; 2 identical 5.88 MB copies of Staffordshire `0018`/`0111`; 2 copies each of Banbury, Mid Sussex, Three Rivers, Watford, Rutland, West Yorkshire).

---

### 2.3 (c) Non-LCWIP & Appendix Pollution (`results/results.json`)

Out of **232** merged records in `results/results.json`:

- **40 non-LCWIP / non-main records** (`doc_type != 'LCWIP'` or non-LCWIP content):
  - **National & sub-national non-LTA documents (3):** `idx=4` DfT *Cycle Infrastructure Design (LTN 1/20)*, `idx=5` DfT *Local Authority Active Travel Capability Ratings 2025*, `idx=91` TfSE *Regional Active Travel Strategy and Action Plan Evidence Base 2025*.
  - **Corporate homepage junk (1):** `existing94` record pointing to `https://www.atkinsrealis.com` (Fylde Coast entry).
  - **Committee/forum minutes, annual reports, walking-only or pre-PCT strategies (12+):** `idx=240` Sheffield *Cycle Forum Notes (2018)*, `idx=229` *Bedford's Active Travel Strategy (2011–2021)* (written 2010, pre-PCT), `idx=210` *Southampton Local Walking Infrastructure Plan (LWIP)* (walking-only, omits cycling!), `idx=3` & `idx=29` GMCA Annual Report 2025 & Transport Delivery Plan 2027–2037, `idx=99` WYCA Project Approvals, `idx=16` Hull 2025 Survey Summary Results, `idx=33` Kirklees Draft Transport Strategy, `idx=220` South Yorkshire Draft Strategy webpage.
  - **Failed-download shells retained as `other`/`null` (12+):** old 404 WYCA URLs (`idx=186–190`), Wiltshire 404s (`idx=192–194`), Winchester (`idx=123`), Hertfordshire (`idx=131`), Honiton (`idx=132`).
- **39 standalone appendices, annexes, stage reports, or executive summaries** — several LTAs (Blackburn with Darwen, York, Tees Valley, Isles of Scilly) had *only* a phase/stage/summary document rather than their main LCWIP report.

---

### 2.4 (d) Authority Coverage Gaps Across All 78 English LTAs

#### Critical Bug in Reference GeoJSON & Lookup Tables

1. **`data/transport_authorities_2026.geojson` has only 74 features — missing 4 entire English LTAs:**
   Cross-checking against `data/lad_active_travel_allocations.csv` (80 funding authorities, where Derby, Derbyshire, Nottingham, and Nottinghamshire roll up into East Midlands Combined Authority → 77 + Greater London = **78** 2026 English LTAs) proves that **4 English LTAs are completely absent** from `data/transport_authorities_2026.geojson`:
   - **Leicester** (Unitary Authority, `E06000016`)
   - **Leicestershire** (County Council, `E10000018`)
   - **Rutland** (Unitary Authority, `E06000017`)
   - **Lincolnshire** (County Council, `E10000019`)
2. **Severe mis-mappings in `data/la_transport_authority_lookup.csv` & `scripts/07_ta_stats.py`:**
   - `"Reading Borough Council, Wokingham Borough Council, West Berkshire Council"` → mapped to **Surrey** (line 71)!
   - `"West Berkshire Council"` → mapped to **Reading** (line 90)!
   - `"Bracknell Forest, Reading, ... Brighton & Hove"` (16 TfSE authorities) → mapped to **Hampshire** (line 9)!
   - `"Multiple (including Milton Keynes, Nottinghamshire, Gloucestershire)"` → mapped to **Gloucestershire** (line 58)!
   - `Leicestershire`, `Blaby`, `North West Leicestershire`, `Rutland` → mapped to **East Midlands Combined Authority** (lines 5, 54, 55, 62, 75 & `07_ta_stats.py:85-86`), even though EMCCA's `lad_lookup` only contains Derby, Derbyshire, Nottingham, and Nottinghamshire!
   - Uses obsolete TA names (`Cumbria`, `North East Joint Transport Committee`) that do not match the 2026 GeoJSON (`Cumberland`, `Westmorland and Furness`, `North East Combined Authority`).

#### Complete 78-LTA Coverage Classification (Using Clean URL-Verified Attribution)

| Coverage Bucket | Count | English LTAs |
|---|---:|---|
| **1. ZERO_DOCS (Missing LTA)** | **4** | **Greater London**, **Leicester** *(missing from GeoJSON)*, **Lincolnshire** *(missing from GeoJSON)*, **North Lincolnshire** |
| **2. FAILED / STUB / SCANNED-ONLY** | **1** | **Isles of Scilly** *(all 8 PDFs have 0.0 chars/page + 1 HTML page)* |
| **3. NON-LCWIP / APPENDIX-ONLY** | **5** | **Bedford** *(only 2010 strategy)*, **Greater Manchester CA** *(only Annual Report / Delivery Plan / 2019 Challenge Fund)*, **Herefordshire** *(committee paper)*, **Luton** *(2026 PDF has null `doc_type`/`report_name`; old URL 404)*, **South Yorkshire CA** *(only 2018 Cycle Forum notes + draft webpage)* |
| **4. PCT_FALSE_SUSPECT** *(0 PCT hits across OK PDFs)* | **7** | **Central Bedfordshire** *(Ampthill & Flitwick only)*, **Norfolk** *(5 OK PDFs, all 0 PCT; Norwich 404)*, **Southampton** *(walking-only LWIP!)*, **Staffordshire** *(duplicate main PDF, missing Appendix B GIS Analytics)*, **Stoke-on-Trent** *(draft 2025–35 only)*, **Swindon** *(2022 LCWIP only; PCT is in Local Plan Transport Assessment Appendix C)*, **Tees Valley CA** *(15-page Exec Summary only)* |
| **5. OLD_LCWIP_ONLY (2018–2021)** | **15** | **Cheshire East** (2021), **Cheshire West and Chester** (2020), **East Midlands CA** (D2N2 2021), **East Riding of Yorkshire** (Anlaby 2021), **East Sussex** (2020), **Essex** (Basildon 2021 + Brentwood), **North East Lincolnshire** (2019 strategy update), **North Somerset** (2020/21 WECA), **Portsmouth** (2020 — main LCWIP PDF is 58p 0-char scan!), **Reading** (2020), **Slough** (2021), **Torbay** (2020), **Warrington** (2019), **West Berkshire** (2021), **West of England CA** (2020/21) |
| **6. COVERED_OK_PCT_TRUE (2022–2026)** | **46** | Blackburn with Darwen *(Phase 3 only, mis-titled Shildon)*, Blackpool *(joint Fylde Coast)*, BCP, Bracknell Forest, Brighton & Hove, Buckinghamshire, Cambridgeshire & Peterborough CA, Cornwall, Cumberland, Devon, Dorset, Gloucestershire, Hampshire *(Winchester 403)*, Hertfordshire, Isle of Wight, Kent *(Tunbridge Wells 403, KCWIP HTML stub)*, Kingston upon Hull, Lancashire *(Lancaster 404)*, Leicestershire *(missing from GeoJSON; Loughborough 403)*, Liverpool City Region CA, Medway, Milton Keynes, North East CA *(Durham/Sunderland only — missing Newcastle/Northumberland/Tyneside)*, North Northamptonshire, North Yorkshire, Oxfordshire, Plymouth, Rutland *(missing from GeoJSON)*, Shropshire, Somerset, Southend-on-Sea, Suffolk, Surrey *(Farnham 404)*, Telford & Wrekin, Thurrock, Warwickshire, West Midlands CA, West Northamptonshire, West Sussex *(Horsham 403)*, West Yorkshire CA *(5 old URLs 404)*, Westmorland & Furness, Wiltshire *(4 URLs 404 + 1 HTML-as-PDF)*, Windsor & Maidenhead *(EHQ HTML stub)*, Wokingham, Worcestershire, York *(Annex A Evidence Report only)* |

---

### 2.5 (e) Schema Drift, Mixed Engines & Pass-Cache Cross-Contamination

1. **Catastrophic `idx`-keyed pass-cache contamination (`04_run_extract.py` + `03_build_documents.py`):**
   - **132** files in `results/extracted_passes/*_pass3.json` have a different `report_name` than the corresponding `results/extracted/{sidx}.json`.
   - **33** records in `results/results.json` fail programmatic URL-vs-text consistency verification. Notable examples of cross-authority corruption currently live in `results/results_flat.csv`:

| `idx` | Actual Document URL (True Authority) | Corrupted `local_authority_name` / `report_name` in `results.json` | Failure Cause |
|---:|---|---|---|
| 9 | `centrallocalplan.lancashire.gov.uk/.../it03-central-lancashire...` (Lancashire) | **Herefordshire Council** / *Herefordshire LCWIP* | `idx` shift pass reuse |
| 10 | `cms.wiltshire.gov.uk/.../Wiltshire...pdf` (Wiltshire — HTML-as-PDF!) | **Crawley Borough Council** / *Crawley LCWIP* | `idx` shift pass reuse |
| 15 | `dartford.moderngov.co.uk/.../Appendix A...pdf` (Kent / Dartford) | **Durham County Council** / *Durham City LCWIP* | `idx` shift pass reuse |
| 18 | `democracy.blackburn.gov.uk/.../BwD LCWIP Phase 3...` (Blackburn) | Blackburn / ***LOCAL CYCLING AND WALKING INFRASTRUCTURE PLAN Shildon*** | `idx` shift pass reuse |
| 20 | `democracy.devon.gov.uk/.../Devon LCWIPs Final.pdf` (Devon) | **Epsom & Ewell Borough Council** / *Epsom & Ewell LCWIP* | `idx` shift pass reuse |
| 32 | `democracy.kent.gov.uk/.../Active Travel...` (Kent) | **North Yorkshire County Council** / *Malton and Norton LCWIP* | `idx` shift pass reuse |
| 40, 44 | `devoncc.sharepoint.com/...` (Barnstaple & Teignbridge, Devon) | Devon / ***Penrith*** & ***Congleton, Macclesfield & Wilmslow*** | `idx` shift pass reuse |
| 51 | `kccmedia.kent.gov.uk/...` (Kent — **DOWNLOAD FAILED**) | **Oxfordshire County Council** / *Carterton LCWIP* | Failed download got shifted pass3! |
| 60 | `localplan.gravesham.gov.uk/.../Gravesham...` (Kent) | `None` / *TfSE RATSAP Evidence Base* | `idx` shift pass reuse |
| 61 | `meetings.maidstone.gov.uk/.../LCWIP Report.pdf` (Kent / Maidstone) | **Portsmouth City Council** / *Portsmouth Background Report* | `idx` shift pass reuse |
| 74 | `norfolk.citizenspace.com/.../Norwich_LCWIP...` (Norfolk — **FAILED**) | **Cumbria County Council** / *Cumbria Technical Report* | Failed download got shifted pass3! |
| 75 | `northnorthants.moderngov.co.uk/...` (North Northants) | North Northants / ***Whitehaven Technical Report*** | `idx` shift pass reuse |
| 77 | `ottertrail.org/.../LCWIP_Plan_December_2024.pdf` (Devon) | **Basildon Borough Council** / *BBC LCWIP Plus* | `idx` shift pass reuse |
| 82,84,86,87 | `somersetcc.sharepoint.com/...` (Somerset) | Somerset / ***Ipswich***, ***Loughborough***, ***Knowsley***, ***Mid Sussex*** | `idx` shift pass reuse |
| 98 | `westyorkshire.moderngov.co.uk/...` (West Yorkshire CA) | WYCA / ***Rutland County Council LCWIP*** | `idx` shift pass reuse |
| 101 | `ashford.gov.uk/.../lcwip-ashford.pdf` (Kent / Ashford) | **Staffordshire County Council** / *Newcastle-under-Lyme LCWIP* | `idx` shift pass reuse |
| 107 | `brixworthparishcouncil.gov.uk/...` (West Northants) | West Northants / ***Thurrock LCWIP*** | `idx` shift pass reuse |
| 119, 120 | `folkestone-hythe.gov.uk` (Kent) & `guildford.gov.uk` (Surrey) | **Plymouth City Council** / *Plymouth LCWIP* | `idx` shift pass reuse |
| 125,128,129 | `hertfordshire.gov.uk/...` (Dacorum, North Herts, Three Rivers) | Herts / ***Redditch LCWIP 2025*** (2x) & ***Hull LCWIP 2025*** | `idx` shift pass reuse |
| 136 | `lancashire.gov.uk/media/951846/lancaster.pdf` (**DOWNLOAD FAILED**) | **Wiltshire Council** | Failed download got shifted pass3! |
| 139 | `luton.gov.uk/.../lcwip.pdf` (**DOWNLOAD FAILED**) | Luton / ***Hull LCWIP (Consultation Draft June 2025)*** | Failed download got shifted pass3! |

2. **Mixed Extraction Engines & Silent Model Override:**
   - **111** JSONs in `results/extracted/` have legacy Ollama (`gemma4-12b-hermes`) keys (`_idx`, `_url`, `_source`, `_download_status`, `has_text_layer`, `extraction_notes`).
   - **124** JSONs have Gemini 4-pass keys (`url`, `md_file`, `raw_file`, no `has_text_layer`).
   - `04_run_extract.py:149-150` silently rewrites `--model gemini-2.5-flash` and `gemini-3.6-flash` to `gemini-3.1-flash-lite`.
3. **Schema Inconsistencies:**
   - **227 / 232** records in `results.json` have conflicting `mentions_pct` vs `pct_mentioned` values (legacy 94-DB used `pct_mentioned`, 2026 used `mentions_pct`).
   - Only **184 / 235** extracted files have `is_multipart` / `linked_documents` (the newest 51 were never processed by `06_detect_multipart.py`).
   - `06_detect_multipart.py:89` populates missing `authors` with `note.split(" ")[0]`, producing truncated nonsense strings (`West`, `BCP`, `Brighton`, `Blackburn`, `Cambridgeshire`, `GM`, `Hermes`).
   - `05_aggregate.py:24` and `dedupe_extracted.py:19` strip all query parameters (`re.sub(r"[?#].*$", "", u)`), risking collisions on SharePoint/ModernGov URLs with `?id=` or `?SourceUrl=`.

---

## 3. Enriched & Verified England Backfill Manifest Summary

To close every identified England LTA gap, replace non-LCWIPs/appendices, fix broken downloads, resolve `mentions_pct = False` false-negative suspects, and capture 2022–2026 updates, we performed active web discovery and programmatically verified HTTP reachability and `Content-Type` (`%PDF` header checks) for all candidates.

The verified manifest is saved at:
- **JSON:** [`pipeline/data/backfill_urls.json`](file:///home/robin/github/itsleeds/ics/pipeline/data/backfill_urls.json)
- **CSV:** [`pipeline/data/backfill_urls.csv`](file:///home/robin/github/itsleeds/ics/pipeline/data/backfill_urls.csv)

### 3.1 Manifest Breakdown (**75** Verified Entries across **29** English LTAs)

| Dimension | Breakdown |
|---|---|
| **HTTP Verification** | **64** `HTTP 200` (of which **59** verified direct `application/pdf`, **5** official HTML web-publication/portal pages) · **11** `HTTP 403` (live official council PDFs behind bot/Cloudflare WAF — flagged for headless-browser download) · **0** `HTTP 404` |
| **By `reason`** | `2024_2026_update`: **23** · `replace_appendix`: **15** · `missing_lta`: **14** · `false_negative_check`: **14** · `fix_failed_download`: **9** |
| **By `doc_role`** | `main_lcwip`: **32** · `updated_lcwip`: **22** · `evidence_base`: **11** · `technical_appendix`: **10** |

### 3.2 Key LTA Gaps Closed by the Backfill Manifest

| Priority Tier | LTA | Gap in Legacy Corpus | Verified Backfill Discovery (Highlights) |
|---|---|---|---|
| **Missing LTA** | **Greater London** (`E12000007`) | Zero docs | TfL *Cycling Action Plan* (`200 PDF`), *Travel in London 2025 Active Travel Trends* (`200 PDF`), *TfL Liveable Neighbourhoods Guidance* (`200 PDF`), *Richmond Cycling Strategy* (`200 PDF`), *Heathrow LCWIP Apr 2023* (`200 PDF`), *Kingston LIP 2025–28* (`403 WAF`) |
| **Missing LTA** | **Leicester** (`E06000016`) | Zero docs + missing from GeoJSON | *Leicester's LCWIP Document* (`choosehowyoumove.co.uk`, `200 PDF`) + *Leicester LTP4 Evidence Base* (`200 PDF`) |
| **Missing LTA** | **Lincolnshire** (`E10000019`) | Zero docs + missing from GeoJSON | *Lincolnshire Cycling Strategy* (`200 PDF`), *Walking Strategy* (`200 PDF`), *LTP5 Consultation Draft* (EHQ `/download`, `200 PDF`), *ROWIP 2025–35 Appendix D (Town LCWIPs)* (`200 PDF`) |
| **Missing LTA** | **North Lincolnshire** (`E06000013`) | Zero docs | Confirmed no standalone LCWIP published yet; added official *Scunthorpe Walking & Cycling Network Consultation* (`200`) + *2025 Air Quality Annual Status Report* documenting LCWIP development action (`200`) |
| **Replace Non-LCWIP** | **Greater Manchester CA** (`E47000001`) | Only Annual Report / Delivery Plan | TfGM *Bee Network Proposal FINAL* (`200 PDF`), *Bee Network Delivery Plan / Change a Region to Change a Nation* (`200 PDF`), *Made to Move* (`200 PDF`), *Manchester Active Travel Strategy* (`403 WAF`) |
| **Replace Non-LCWIP** | **South Yorkshire CA** (`E47000002`) | Only 2018 Cycle Forum notes + draft webpage | *Sheffield Walking, Wheeling & Cycling Investment Plan (Apr 2025)* (`200 PDF`), *Rotherham Cycling Strategy* (`200 PDF`), *Active Travel Barnsley Strategy* (`200 PDF`), *SYMCA ATIP* & *2025 Board Strategy* (`403 WAF`) |
| **Replace Non-LCWIP** | **Bedford** (`E06000055`) | Only 2010 strategy (pre-PCT) | Official *Bedford Local Walking, Wheeling & Cycling Infrastructure Plan (WWCIP)* portal (`200 HTML` — LCWIP currently in development/consultation) |
| **Replace Appendix** | **Blackburn with Darwen** (`E06000008`) | Phase 3 only (mis-titled Shildon) | All 4 Final V2.02 PDFs (`bwdconnect.org.uk`, `200 PDF`): Phase 1 Baseline, Phase 2 Blackburn Network Planning, Phase 2 Darwen Network Planning, Prioritisation Draft V2.06 |
| **Replace Appendix** | **York** (`E06000014`) | Annex A Background Evidence only | *York LCWIP Annex B: Priority Cycle Links & Core Walking Zones* (`200 PDF`) |
| **Fix Scanned / 403 / 404** | **Portsmouth**, **Hampshire**, **Surrey**, **Wiltshire**, **Norfolk**, **Lancashire**, **West Sussex**, **Leicestershire** | 58p 0-char scan (Portsmouth); 403/404s | Direct live `200 PDF`s for **Winchester** (`localplan.winchester.gov.uk`), **Waverley/Farnham** (`modgov.waverley.gov.uk`), **Greater Norwich** (`norfolk.citizenspace.com`); plus live WAF-gated `403` URLs for Portsmouth Adopted Summary Final, Salisbury Sept 2024, Trowbridge Final, Lancaster, Horsham, Leicestershire |
| **False-Negative Checks (`pct=False`)** | **Southampton**, **Staffordshire**, **Central Bedfordshire**, **Swindon**, **Stoke-on-Trent**, **West of England CA** | Walking-only LWIP (Southampton); missing GIS/PCT appendices | *Cycling Southampton 2017–2027* (`200 PDF`) + *Updated Final Draft LTP 2025* (`200 PDF`); Staffordshire *Appendix B GIS Analytics Technical Note* & *Appendix F Prioritisation* + 3 town audits (`200 PDF`); Central Beds *Leighton-Linslade* & *Biggleswade/Potton/Sandy LCWIPs* (`200 PDF`); Swindon *Local Plan Transport Assessment Appendix C (PCT Commute Layers)* (`200 PDF`); Stoke *IDP Aug 2026* (`200 PDF`); WECA *Full LCWIP Jan 2021* + *Appendices 1 & 2* (`200 PDF`) |
| **2024–2026 Updates** | **North East CA**, **Essex**, **Cheshire East**, **East Midlands CA**, **North Somerset**, **BCP** | 2019–2021 only or narrow town coverage | Northumberland Strategic Overview (`200 PDF`), North & South Tyneside LCWIP web publications (`200`), Essex County Summary + Harlow & Gilston LCWIP Refresh Sept 2026 (`200 PDF`), 10 Cheshire East Active Travel/Town LCWIPs (`200 PDF`), 4 D2N2 constituent Delivery Programmes (`200 PDF`), North Somerset Active Travel Strategy (`200 PDF`), BCP Technical Report Appendices A–E (`403 WAF`) |

---

## 4. Concrete Recommendations for the New Local AI Pipeline

1. **Key ALL artifacts and caches by deterministic URL/content hash (SHA-256), NEVER mutable `idx`:** Eliminates the 132-file pass-cache drift and 33 cross-authority contamination bugs permanently.
2. **Preserve query strings for CMS/SharePoint/ModernGov URLs uniformly across every stage** (`01` through `05`).
3. **Remove the hard character caps (`200k` / `120k` / `80k`) and regex pre-filter gating:** Run structured extraction on *every* document using full text (or chunked map-reduce with targeted PCT-mention windows) so `other_tools_used`, `authors`, `length`, `cost`, and late-document PCT citations (like WECA char 224k and Dorset char 136k) are never lost.
4. **Validate `%PDF` magic bytes + chars/page (`<100` chars/page or `>5%` non-ASCII) at ingest:** Automatically route HTML-as-PDF responses to failure/Playwright retry, and route scanned/garbled PDFs (Portsmouth `0076`, Isles of Scilly `0177–0184`, Brentwood `0101`) to local OCR / VLM vision extraction.
5. **Fix the England LTA GeoJSON & lookup table before any spatial/funding analysis:** Add **Leicester**, **Leicestershire**, **Rutland**, and **Lincolnshire** to `transport_authorities_2026.geojson` (74 → **78** English LTAs) and replace `la_transport_authority_lookup.csv` with a validated ONS LAD-to-LTA lookup table.
6. **Enforce a single consistent extraction engine & strict Pydantic/JSON schema** with explicit `doc_role` filtering (`main_lcwip` vs `technical_appendix` vs `non_lcwip`) so national guidance (LTN 1/20) and forum notes cannot inflate LTA statistics.
