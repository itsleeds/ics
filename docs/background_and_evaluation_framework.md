# Background Review and Evaluation Framework: Open-Source Transport Planning Tools, LCWIP Evidence Synthesis, and REF 2029 Impact Evaluation

**Repository:** `/home/robin/github/itsleeds/ics` (branch `refactor/local-ai-pipeline-2026`)  
**Scope:** Synthesis of repository evidence, verbatim analysis of the REF 2021 Impact Case Study, technical and policy review of the Propensity to Cycle Tool (PCT) ecosystem, and a five-pillar evaluation framework to guide both the **REF 2029 Impact Case Study** (`case-study-report.qmd`) and the **academic manuscript** (`paper.qmd`).  
**Companion BibTeX additions:** [`docs/new_references.bib`](./new_references.bib)

---

## 1. Existing Repository Audit & Empirical Baseline

### 1.1 Document Inventory and Current Architecture

The `/home/robin/github/itsleeds/ics` repository integrates three tightly linked streams of work:

1. **REF 2029 Impact Case Study Drafts**
   - [`case-study-report.qmd`](../case-study-report.qmd) and [`ref-ics-for-comment-2026-10-06-v2.docx`](../ref-ics-for-comment-2026-10-06-v2.docx) (and earlier v1): Draft UoA 14 (Geography and Environmental Studies) submission titled *"Transforming Strategic Active Travel Network Planning Internationally"*, claiming an underpinning research period of 2014–2026 and an impact period of 1 August 2020 – 31 December 2028, positioned as a continuation of the University of Leeds REF 2021 ICS.
   - [`index.qmd`](../index.qmd) and [`plan.qmd`](../plan.qmd): Project portal and initial 5-week scoping plan covering stakeholder typology, practitioner surveys, LCWIP text analysis, and international policy discovery.
2. **Academic Manuscript Outline**
   - [`paper.qmd`](../paper.qmd): Structured outline titled *"Open-Source Tools for Policy Delivery: Evidence from English Local Cycling and Walking Infrastructure Plans (LCWIPs) and Active Travel Fund Allocations"* (Robin Lovelace & Tom Auer). Its central thesis is that **national governments establishing capital funds for active travel must concurrently invest in open-source planning tools and data infrastructure** to level analytical inequalities across local authorities and maximise public spending cost-effectiveness.
3. **Reproducible LCWIP Data-Ingest & Funding Pipeline**
   - [`2026-analysis.qmd`](../2026-analysis.qmd), [`2026-notes.md`](../2026-notes.md), [`schema_2026.json`](../schema_2026.json), [`README.md`](../README.md), and `scripts/00_*.py`–`07_*.py`.
   - Merged corpus in [`results/results_flat.csv`](../results/results_flat.csv) (**232 rows**: 228 tagged `2026`, 4 tagged `existing94`; 196 classified `LCWIP`, 10 `LCWIP-related`, 23 `other`, 3 blank). Across all 232 records, `mentions_pct` is `True` for 148 documents (63.8% of all rows; 64.9% of 228 non-null rows), `False` for 80, and blank for 4.
   - Authority-level rollup in [`ranked_analysis_metrics.csv`](../ranked_analysis_metrics.csv) (**75 rows** mapped to Local Transport Authorities [LTAs] via `data/transport_authorities_2026.geojson`, linked to historical 5-year Active Travel Fund [ATF] 2020/21–2024/25 and future 4-year multi-year allocations 2026–2030).

### 1.2 Empirical Snapshot of Current Corpus (`results/results_flat.csv`)

Direct programmatic inspection of `results/results_flat.csv` reveals rich metadata already extracted but not yet analysed in `2026-analysis.qmd` or `case-study-report.qmd`:

- **Usage depth distribution (`pct_usage_depth`, 0–4 scale in `schema_2026.json` v2026.3):**
  - `0 - None`: 80 documents
  - `1 - Passing mention`: 4 documents
  - `2 - Contextual background / data input`: 78 documents
  - `3 - Network design & mapping`: 60 documents
  - `4 - Core prioritisation & funding framework`: 6 documents
  - Blank: 4 documents
- **Functional integration flags:** `pct_desire_lines_used = True` in 111 documents (`False`: 32, blank: 89); `prioritisation_integration = True` in 65 documents (`False`: 59, blank: 108).
- **PCT scenarios cited:** `Go Dutch` (79), `Government Target` (62), `E-bike` (35), `Baseline` (24), `Go Cambridge` (4), `Gender Equality` (1).
- **Co-occurring planning tools (`other_tools_used`, 130 non-empty records):** Dominated by DfT's Route Selection Tool / RST (~81 un-normalised mentions across spelling variants), Walking Route Audit Tool / WRAT (~77), Strava / Strava Metro / Global Heatmap (~38), Active Mode Appraisal Toolkit / AMAT (~15), Early Assessment and Sifting Tool / EAST (11), CyIPT (7), Commonplace (6), CycleStreets (5), Widen My Path (5), Steer's Cycling Potential Index / CPI (5), Rapid Cycleway Prioritisation Tool (4), Cycling Level of Service / CLoS (4), Healthy Streets Design Check (5), Datashine (4), Crashmap (3), and WHO HEAT (2).
- **Document authors / consultancies (`authors`, 75 unique strings):** Sustrans (74 mentions), WSP (58), PJA / Phil Jones Associates (27), Atkins / AtkinsRéalis (15), Steer (8), Urban Movement (4), Systra (3), Mott MacDonald (3), Jacobs (2), AECOM (2), ITP (2), alongside in-house local authority teams (e.g., Devon, Oxfordshire, Cumbria/Cumberland, Hull, Kent, Brighton & Hove, Plymouth).

### 1.3 Critical Methodological & Data-Quality Issues to Resolve

Before submitting `paper.qmd` or locking REF 2029 headline numbers, six concrete issues in the current repository must be fixed:

| # | Issue Identified | Evidence in Repo | Impact / Risk |
|---|---|---|---|
| 1 | **Depth-scale truncation bug** | `schema_2026.json` defines `pct_usage_depth` on a **0–4 scale**, and `results_flat.csv` contains 6 documents scored `4`. However, `2026-analysis.qmd` (lines 467–505) only aggregates levels 1, 2, and 3 (`pct_usage_depth_1/2/3`), silently dropping Level 4 documents from `depth_score_mean`! | Understates the deepest PCT integrations (core prioritisation/funding frameworks). |
| 2 | **Corpus coverage gaps & authority attribution anomalies** | In `ranked_analysis_metrics.csv`, **Greater London**, **Tees Valley CA**, **North Somerset**, **Blackpool**, and **North Lincolnshire** have `n_observations = 0`. Meanwhile, **Greater Manchester CA** (a flagship PCT case study in the narrative) shows only `n_observations = 3`, `n_mentions_pct = 2`, `depth_score_mean = 1`—reflecting missing technical appendices rather than lack of use. | Creates a contradiction between quantitative tables and qualitative case studies; weakens panel credibility. |
| 3 | **Un-normalised funding comparison** | Current headline claim (*"£9.4m vs £4.5m historical; £9.2m vs £3.5m future"*) compares raw authority totals without controlling for population size, authority tier (Combined Authority vs small unitary), or urbanity. | Vulnerable to immediate peer-review rejection ("big metro authorities have both bigger budgets and more technical plans"). |
| 4 | **Engine provenance discrepancy** | `2026-analysis.qmd` and `2026-notes.md` state extraction used local Ollama (`gemma4-12b-hermes`), whereas `README.md` documents `04_run_extract.py --engine gemini --model gemini-3.1-flash-lite`. | Reproducibility requires a single, explicitly versioned model checkpoint and extraction manifest across the full corpus. |
| 5 | **LLM extraction leakage & string fragmentation** | `"Hermes"` appears 3 times in `authors` (likely prompt/model-name leakage or misparsed text); `other_tools_used` and `authors` contain un-normalised duplicates (e.g., `"RST"`, `"Route Selection Tool"`, `"Route Selection Tool (RST)"`; `"Atkins"`, `"AtkinsRéalis"`, `"AtkinsRealis"`). | Distorts tool-ecosystem and consultancy counts until canonicalised and audited. |
| 6 | **Corpus count consistency** | `case-study-report.qmd` cites *"117 published active travel strategies"* (`[C]`), `paper.qmd` cites *"117 candidate documents across 74 LTAs"*, while `results/results_flat.csv` now contains **232 rows** (196 `LCWIP`). | Must reconcile all prose statistics dynamically via inline Quarto/R/Python code chunks sourced from a single frozen dataset release. |

---

## 2. Verbatim Analysis of the REF 2021 Impact Case Study & REF 2029 Continuation Strategy

### 2.1 Anatomy of the University of Leeds REF 2021 Impact Case Study

Retrieved verbatim from the UKRI REF 2021 Impact Case Study database ([`results2021.ref.ac.uk/impact/847d1191-7f25-46ba-a399-b481125edc8f`](https://results2021.ref.ac.uk/impact/847d1191-7f25-46ba-a399-b481125edc8f?page=1)):

- **Title:** *Cycle network policy, planning and investment transformed by the Propensity to Cycle Tool*
- **Submitting Institution:** The University of Leeds (multi-institution project with Universities of Cambridge, Westminster, and LSHTM)
- **Unit of Assessment:** UoA 14 – Geography and Environmental Studies
- **Summary Impact Type:** Societal | **Continued from REF 2014?** No
- **Underpinning Research Subjects:** Urban and Regional Planning; Transportation and Freight Services; Human Geography
- **Grant Funding Listed:** ESRC `ES/L011891/1` (Consumer Data Research Centre, CDRC); plus DfT project funding across four phases from January 2015 totalling **£497,000** (including £118,000 for Leeds OD/route-network methods and £240,000 follow-on DfT contract for national deployment).
- **Countries Listed:** Australia, Ireland, Norway, New Zealand, Portugal, UK: England, UK: Wales.
- **Underpinning Research (6 outputs):**
  1. Lovelace et al. (2017), *JTLU* (`10.5198/jtlu.2016.862`) — PCT open-source system (`pct.bike`).
  2. Aldred, Watson, Lovelace & Woodcock (2017), *TR Part A* (`10.1016/j.tra.2017.11.003`) — stakeholder barriers to cycling investment.
  3. Lovelace, Birkin, Cross & Clarke (2016), *Geographical Analysis* (`10.1111/gean.12081`) — big data regional flow verification.
  4. Lovelace & Ellison (2018), *The R Journal* (`10.32614/RJ-2018-053`) — `stplanr` R package (cited at 88,000 CRAN downloads, top 15% of 16,000 packages).
  5. Morgan & Lovelace (2020), *Environment and Planning B* (`10.1177/2399808320942779`) — `overline` travel flow aggregation algorithm.
  6. Lovelace, Talbot, Morgan & Lucas-Smith (2020), *Transport Findings* (`10.32866/001c.13421`) — pop-up cycleway prioritisation (COVID-19 Rapid Cycleway Prioritisation Tool).

- **Headline Reach & Significance Claims in REF 2021:**
  - **User base:** `>35,000` users of `pct.bike` since 2017 (planners, consultants, advocates, public).
  - **National policy endorsement:** Formally embedded in DfT's *Cycling and Walking Investment Strategy* (CWIS, 2017) under the Infrastructure Act 2015 (`[C]`) and Hansard Parliamentary Written Answer UIN 176625 (8 October 2018, `[A]`).
  - **Local authority uptake:** Documented in **at least 57 of 79** local transport authorities in England and Wales based on workshop and stakeholder-interview logs (`[D]`).
  - **Investment influenced:** Directly influenced design and construction of cycle networks worth **`>£500,000,000`**, including:
    - **TfGM (Greater Manchester):** Informed near-term **£160m** Bee Network cycling strategy, specifically Chorlton–Manchester cycleway (*"improve the lives of 30,000 residents"*) and Oxford Road (`[E]`).
    - **Liverpool City Region (Merseytravel):** Central to **£16m** European funding bid (55 km cycleways) and **>£100m** portfolio across 31 corridors (`[F]`).
    - **Bristol / Cycling UK:** Advocacy "tube-style" cycle map helped secure **£35m** 5-year council commitment (`[B]`).
    - **Walk Ride Bath (`[G]`) & Dorset Council (`[H]`):** Empowerment of civic advocacy and public-sector consultancy fee savings (*"potentially saved tens of millions of pounds in consultancy fees"*).
  - **COVID-19 response:** DfT Economic Advisor confirmed **`75%` of non-London local authorities** used PCT or the Rapid Cycleway Prioritisation Tool to prioritise schemes for the **£250m Emergency Active Travel Fund** (£175m Tranche 2, `[I]`).
  - **Early international interest (exploratory in 2021):** Named actors adapting/exploring PCT: Transport Infrastructure Ireland, Brisbane City Council, NORCE (Norway), Lisbon Metropolitan Region, ViaStrada (New Zealand); plus Cycling Industries Europe (CIE) citing €1B committed in 2020, advocacy for €20B in EU Recovery and Resilience Facility, and €5.2B e-bike proposal (`[J]`).

### 2.2 REF 2029 Rules & Avoiding Double-Counting

Under UKRI's *Initial Decisions on REF 2029* (REF 2023/01) and subsequent sector guidance:

1. **Element rename & weighting:** Impact is renamed **Engagement and Impact (E&I)** at **25%** of the overall score. Engagement is evaluated as a mechanism/pathway explaining *how* impact was co-produced and reached beneficiaries, rather than scored separately.
2. **Continuing case studies:** Units no longer need to formally flag a case study as a "continuation", and the previous 2-star underpinning-research threshold has been removed. **However**, impacts that occurred *exclusively* within the REF 2021 window (pre-August 2020) **cannot be re-claimed**; earlier impacts serve solely as foundational context, and assessment focuses strictly on **new reach, new significance, and further development occurring within the REF 2029 eligibility window** (August 2020 – July/December 2028; note: verify final UKRI census end-date when final Panel Criteria are locked, as initial decisions specified 31 July 2028 while draft `case-study-report.qmd` currently states 31 December 2028).

### 2.3 Gap Matrix: REF 2021 Evidence vs. REF 2029 Required Evidence

| Dimension | REF 2021 Evidence (Pre-Aug 2020) | Current Draft REF 2029 Risk / Overlap | What REF 2029 Must Demonstrate (Post-Aug 2020) |
|---|---|---|---|
| **Underpinning Research** | 6 papers (2016–2020): PCT v1, barriers, Big Data, `stplanr`, `overline`, COVID pop-up tool. | Good start (cites Lovelace 2020, 2021, 2022, 2024; Félix 2025), but omits **Woodcock et al. (2021)**, **Talbot et al. (2022)** (ActDev), and **Wang et al. (2026)** (*Corenet* / NPT Scotland, *J. Transport Geography*). | Foreground the **second-generation methodological leap (2020–2026)**: street-level jittering, all-purpose microsimulation (CRUSE), equity/distributional health-carbon modelling, multimodal bike-transit integration (`biclaR`), and automated core-network synthesis (`Corenet`/NPT). |
| **England Policy & Uptake** | Workshop/interview log showing `≥57/79` LTAs; 2017 CWIS; 2020 EATF (£250m). | Current draft re-uses **TfGM £160m / Chorlton & Oxford Rd** and **LCR £100m / 31 corridors** — **exact figures already claimed in REF 2021 (`[E]`, `[F]`)!** | Replace repeated 2020 examples with **post-2020 statutory institutionalisation**: systematic corpus verification across all 74–75 English LTAs (2020–2026 LCWIPs), Active Travel England (est. Aug 2022) era adoption, post-2020 ATF Tranches 2–5 & CRSTS (£1.5B+) and **2026–2030 multi-year settlements**, plus *new* post-2020 schemes built on corridors identified in post-2020 LCWIPs. |
| **International Reach** | *Promissory / early-stage*: TII, NORCE, Lisbon, ViaStrada "known to have adapted"; CIE 2020 advocacy. | Draft still cites CIE EU Recovery & Resilience allocations (already in REF 2021 `[J]`). | **Operational nationwide deployments with statutory budgets**: Ireland **CRUSE** (`cruse.bike`, live across all 31 LAs, €360m/yr NDP active travel programme); Scotland **NPT & NPW** (`npt.scot`/`npw.scot`, £467k Transport Scotland project, all 32 LAs, £150m+/yr budget, Scottish Transport Awards 2025 finalist); Portugal **biclaR** (18 Lisbon municipalities, 2.87m residents); Norway **NORCE** 2022 commissioned report for Trondheim, Nord-Jæren & Bergen (`hdl:11250/2994058`). |
| **Evidence Rigour** | Self-reported workshop logs (`[D]`) + 8 testimonial letters. | Automated pipeline currently measures mentions and un-normalised raw funding sums; 6 corroborating letters marked *"in discussion"*. | **Triangulated causal & empirical evidence**: (1) audited, quote-grounded national LCWIP synthesis; (2) per-capita & capability-adjusted funding econometrics; (3) post-build physical delivery (OSM/ohsome) and ridership/safety evaluation; (4) **fresh 2025–2027 corroborating letters** from ATE, TII/NTA, Transport Scotland, TML, and post-2020 English Combined/Shire Authorities. |

---

## 3. Technical Lineage of PCT & Policy Ecosystem Review

### 3.1 From PCT v1 to a Modular Open-Source Ecosystem (2015–2026)

A central strength of the Leeds research programme—essential to articulate clearly in both `paper.qmd` and REF 2029—is that the PCT was never a static website, but a **reproducible open-source scientific software stack** whose modular components enabled rapid institutional adaptation:

1. **Foundational Layer (2015–2020):**
   - **Problem diagnosis:** Aldred et al. (2017) documented why English local authorities struggled to invest effectively in cycling (lack of spatial demand evidence, reliance on ad-hoc opportunism, low internal modelling capacity).
   - **PCT web platform (`pct.bike`) & core paper:** Lovelace et al. (2017) introduced an open-source online system mapping 2011 Census commute origin-destination (OD) flows at MSOA and LSOA levels, routed via CycleStreets (`fast` and `quiet` networks) and aggregated via `overline` (Morgan & Lovelace, 2020), outputting four scenarios (`Government Target`, `Gender Equality`, `Go Dutch`, `E-bikes`).
   - **School travel extension:** Goodman et al. (2019, *Journal of Transport & Health*) extended PCT to 7.44 million pupils across 21,443 English state schools using the 2011 National School Census, showing a 22-fold potential increase under `Go Dutch` (1.8% to 41.0% mode share; +57% pupil physical activity; −81 ktCO₂/yr).
   - **Open-access software & conceptual framing:** `stplanr` (Lovelace & Ellison, 2018), `stats19` for road safety (Lovelace et al., 2019), the CRAN `pct` R package (`v0.1.0` in 2019 to `v0.10.0` in March 2025, adding LSOA defaults and 2020 `govtarget`/`godutch`/`ebike` uptake functions), plus conceptual positioning of *"open access transport models"* as a leverage point for shifting from car-centric "predict and provide" to participatory "decide and provide" planning (Lovelace, Parkin & Cohen, 2020; Lovelace, 2021).
   - **COVID-19 rapid response & micro-level prioritisation:** Rapid Cycleway Prioritisation Tool (Lovelace et al., 2020) and the DfT-funded Cycling Infrastructure Prioritisation Toolkit (**CyIPT**, `cyipt.bike`) translating demand into scheme-level infrastructure recommendations and BCRs.

2. **Second-Generation Breakthroughs (2021–2026):**
   - **Distributional equity & individual-level appraisal:** Woodcock, Aldred, Lovelace, Strain & Goodman (2021, *Journal of Transport & Health*) developed an individual-level model underlying PCT's `Near Market` scenario, revealing a pivotal policy tension: while women and ethnic minority commuters have greater latent cycling potential, conventional health/carbon appraisal assigns them lower per-trip monetised benefits (due to shorter trips, lower baseline mortality, and lower car mode share)—highlighting why purely BCR-driven appraisal can conflict with equity objectives.
   - **New housing developments (`ActDev`):** Talbot et al. (2022, *EJTIR*) deployed `actdev.cyipt.bike` to evaluate active travel connectivity of 35+ UK housing developments, directly informing planning scrutiny.
   - **Street-level disaggregation (`Jittering`):** Lovelace, Félix & Carlino (2022, *Findings*) solved centroid-aggregation artifacts (artificial spikes on single connector roads) by stochastically disaggregating OD endpoints onto street nodes/buildings, achieving high-resolution routing without proprietary mobile-phone OD datasets.
   - **All-purpose nationwide microsimulation (`CRUSE` — Ireland):** Lovelace et al. (2024, *European Transport Research Review*) moved beyond commute/school limits by modelling 100% of trip purposes (commute, education, shopping, personal business, leisure, greenway tourism) across all 31 Irish counties (`cruse.bike`), directly supporting TII and NTA's **€360m/year** active travel and greenways programme (€290m NTA + €62m TII greenways/national roads + €8m behavioural).
   - **Multimodal bike-and-ride integration (`biclaR` — Portugal):** Félix, Moura & Lovelace (2025, *Computers, Environment and Urban Systems*) modelled combined cycling + rail/metro trips across all 18 municipalities of the Lisbon Metropolitan Area (2.87m residents; `biclar.tmlmobilidade.pt`) for Transportes Metropolitanos de Lisboa (TML).
   - **Core network generation & workspace (`Corenet` / `NPT Scotland`):** Funded by Transport Scotland (£467k, 2023–2025) with Sustrans Scotland (Walk Wheel Cycle Trust), CycleStreets, and A/B Street, `npt.scot` and `npw.scot` combine jittered multi-purpose demand, existing Cycling Level of Service (LoS), speed/traffic/gradient layers, and the **Corenet** network-prioritisation framework (Wang et al., 2026, *Journal of Transport Geography*, `10.1016/j.jtrangeo.2026.104549`) to guide Scotland's **£150m+/year** active travel budget across all 32 local authorities.
   - **Nordic adaptation (Norway):** Pritchard & Lovelace (2022, NORCE Report 14-2022, `hdl:11250/2994058`) adapted PCT `Go Dutch` and `E-bike` scenarios for Trondheim, Nord-Jæren (Stavanger/Sandnes), and Bergen urban growth packages (*Bymiljøpakken*, *Miljøpakken*, *Miljøløftet*).

### 3.2 UK Active Travel Policy & Governance Context (2017–2026)

Understanding England's statutory architecture explains *why* PCT uptake accelerated and *how* to evaluate it rigorously:

- **CWIS (April 2017) & LCWIP Technical Guidance (April 2017):** Introduced a standardised 6-stage strategic network planning process: (1) Determining Scope, (2) Gathering Information, (3) Network Planning for Cycling, (4) Network Planning for Walking, (5) Prioritising Improvements, and (6) Integration and Monitoring. Crucially, the DfT guidance explicitly bundled three official tools—**PCT** (demand), **Route Selection Tool (RST)** (cycling corridor appraisal), and **Walking Route Audit Tool (WRAT)** (walking audit).
- ***Gear Change* & LTN 1/20 (July 2020):** Marked a step-change in engineering standards (*Coherent, Direct, Safe, Comfortable, Attractive*), banning paint-only lanes from DfT funding and linking capital grants to LTN 1/20 compliance. Yet Hancock & Parkin (2024, *Proc. ICE – Transport*) document severe engineering friction in translating national standards onto constrained local streets.
- **Active Travel England (August 2022) & CWIS2 (July 2022 / March 2023):** Established ATE as a statutory consultee and inspectorate assessing schemes via the **Route Check Tool (RCT)** (16 Critical Safety Issues), **Area Check Tool**, and **Junction Assessment Tool (JAT)**, alongside DfT's **Active Mode Appraisal Toolkit (AMAT)** supporting TAG Unit A5-1.
- **The Capability Gap (NAO 2023, HC 1376):** The National Audit Office's landmark inquiry *Active travel in England* found DfT unlikely to meet 2025 cycling targets, criticised stop-start short-term funding, and revealed that **56% of English local authorities had low capability and ambition** (ATE Capability Ratings 0–1). In response, DfT/ATE shifted toward **multi-year 2026–2030 CDEL/RDEL settlements** tied to ATE Capability Ratings (updated 2025). This institutional diagnosis directly motivates the central hypothesis of `paper.qmd`: *open analytical tools like PCT act as a capability equaliser when local authorities lack modelling teams or consultancy budgets*.

---

## 4. Comprehensive Evaluation Framework: Beyond Mention Counts

Simple binary flags (`mentions_pct`) or raw mention counts cannot distinguish a one-line boilerplate citation from a tool that determined where £50m of segregated cycleways were built—nor can raw funding comparisons isolate tool impact from authority population size. Below is a **five-pillar, fully implementable evaluation framework** designed for `paper.qmd`, `2026-analysis.qmd`, and REF 2029 corroboration.

### Pillar A: Policy Uptake, Functional Depth & Critical Engagement Taxonomy

#### A.1 Refined 0–5 Functional Depth Rubric (Aligning `schema_2026.json` & Analysis)

Replace the current mismatch between 0–4 extraction and 1–3 aggregation with a strict, auditable **6-level ordinal scale** tied to the 6 LCWIP stages:

| Level | Label | Operational Criteria (Must Be Evidenced by Verbatim Quote) | LCWIP Stage |
|---:|---|---|---|
| **0** | **Absent** | No mention of PCT, `pct.bike`, or PCT scenarios/layers. | — |
| **1** | **Contextual / Policy Reference** | Mentions PCT solely as DfT recommended guidance or background literature without showing local data/maps. | Stage 1 |
| **2** | **Baseline Diagnostic / Demand Input** | Extracts PCT regional/LSOA statistics, commute/school potential, or scenario headline targets (e.g., *"Go Dutch shows 18% potential"*) as evidence base. | Stage 2 |
| **3** | **Spatial Network Design & Corridor Alignment** | Uses PCT desire lines (`l`), route network layers (`rnet`), or `Go Dutch` / `E-bike` maps to define, validate, or align proposed cycle corridors. | Stage 3 |
| **4** | **Quantitative Prioritisation & Weighting** | Directly incorporates PCT demand/flow metrics as a weighted criterion in a Multi-Criteria Assessment Framework (MCAF), ranking matrix, or phased delivery schedule (short/medium/long term). | Stage 5 |
| **5** | **Economic Appraisal, Business Case & Monitoring** | Feeds PCT scenario uptake directly into AMAT/TAG BCR calculations, capital funding business cases (ATF/CRSTS/LUF), maintenance hierarchies, or post-implementation monitoring targets. | Stage 6 |

**Implementation:** Upgrade `schema_2026.json` (or derive deterministically from existing structured flags + LLM re-extraction) and fix `2026-analysis.qmd` so all levels 0–5 are tallied and reported as both *authority maximum depth* (best practice within an authority's LCWIP package) and *document mean depth*.

#### A.2 Tracking Explicit Practitioner Critiques & Limitations of PCT (Closing the Research–Impact Feedback Loop)

A uniquely powerful REF 2029 narrative device—and a mark of academic impartiality in `paper.qmd`—is to extract a new field `pct_limitations_noted` capturing **every limitation of PCT explicitly cited by local authorities** in their LCWIPs. Preliminary reading of UK LCWIPs reveals recurring practitioner critiques:
1. **Census 2011 staleness** (pre-new housing growth, pre-COVID commuting patterns);
2. **Commute & school trip bias** (omitting leisure, shopping, utility, and tourist trips—~75–80% of all trips);
3. **Centroid aggregation artifacts** (artificial routing spikes in rural/large MSOAs);
4. **Lack of street-space / junction deliverability data** (PCT shows demand, not engineering feasibility).

Quantifying how frequently these exact critiques appear across 2018–2026 LCWIPs proves two things simultaneously: (a) planners engaged critically and deeply with the tool rather than treating it as a black box, and (b) **Leeds's 2021–2026 research breakthroughs** (`Jittering`, `ActDev`, `CRUSE`, `biclaR`, `NPT/Corenet`) were directly responsive co-produced solutions to documented practitioner needs—directly addressing REF 2029's *Engagement and Impact* criteria.

---

### Pillar B: Counterfactual & Comparative Tool Ecosystem Analysis

PCT never operates in isolation. Inspecting `results_flat.csv` proves that English LCWIPs assemble a multi-tool stack spanning open-source academic tools, statutory government spreadsheets, crowdsourced commercial data, and proprietary consultancy indices.

#### B.1 Tool Ecosystem Taxonomy & Co-Occurrence Matrix

Canonicalise `other_tools_used` into six analytical categories and construct a **Tool Co-Occurrence & Functional Substitution Matrix**:

| Category | Representative Tools Observed in Corpus / UK Practice | Primary LCWIP Stage | Access / Licensing | Relationship to PCT |
|---|---|---|---|---|
| **1. Open Academic Demand & Network Tools** | **PCT**, **CyIPT**, **RCPT**, **ActDev**, **NPT/NPW**, **CRUSE**, **biclaR** | Stages 2–3, 5 | Free, open-source | Core / Leeds family |
| **2. Open Routing & Spatial Network Analytics** | **CycleStreets**, **OpenStreetMap**, **Space Syntax / sDNA** (Cooper & Chiaradia, 2020), **Datashine** | Stages 2–3 | Open / freemium | Underlying engine (`CycleStreets`) or topological complement (`sDNA`) |
| **3. Statutory DfT / ATE Audit & Appraisal Toolkits** | **RST** (81), **WRAT** (77), **AMAT** (15), **EAST** (11), **CLoS** (4), **ATE Route Check Tool / JAT**, **Healthy Streets** (5), **WCHAR** (2), **WHO HEAT** (2) | Stages 3–5 | Free government spreadsheets / web tools | **Strong complements**: PCT identifies *where demand is*; RST/WRAT/RCT audit *street quality*; AMAT monetises *BCR* |
| **4. Crowdsourced & Commercial Telemetry** | **Strava / Strava Metro / Global Heatmap** (38), **Widen My Path** (5), **Commonplace** (6), **Vivacity / Eco-Counter**, **Crashmap** (3) | Stages 2–3 | Commercial / freemium | Partial substitute / validation: reveals *observed* (sport-skewed) cycling vs PCT's *latent* demand (Nelson et al., 2021) |
| **5. Proprietary Consultancy & Commercial Models** | **Steer Cycling Potential Index (CPI)** (5), **TRACC** (accessibility), **TfL Strategic Cycling Analysis (SCA)**, bespoke GIS/gravity models by **WSP, AtkinsRéalis, PJA, AECOM, Systra, Mott MacDonald, City Science** | Stages 2–3, 5 | Proprietary / fee-based | **Direct counterfactual / competitors**: test whether consultancies substitute for or build atop PCT |

#### B.2 Three Testable Ecosystem Hypotheses

1. **H1 — Complementarity vs. Substitution:** Compute Jaccard similarity and phi-correlations between PCT usage and each tool category. Confirm empirically whether PCT is a *demand-side monopoly/standard* complemented by RST/WRAT/AMAT, and identify the exact subset of authorities that *bypassed* PCT (e.g., Greater London via TfL SCA; authorities using Steer CPI or Strava-only baselines) as natural counterfactual cases.
2. **H2 — Consultancy Dependence vs. In-House Empowerment:** Cross-tabulate `authors` (canonicalised into: *In-house LTA*, *Sustrans/NGO*, *Big-4/Tier-1 Engineering Consultancy [WSP, AtkinsRéalis, AECOM, Mott MacDonald, Jacobs, Systra]*, and *Specialist Active Travel Consultancy [PJA, Steer, Urban Movement, ITP]*) against `pct_usage_depth`.
   - *Key question:* Do in-house LTA plans rely more heavily on PCT than Tier-1 consultancy plans, or did Tier-1 consultancies *standardise* on PCT (reducing bespoke modelling billables while increasing analytical consistency)? Note that in `results_flat.csv`, Sustrans (74), WSP (58), and PJA (27) are the top three producers—meaning **embedding PCT into consultancy workflows multiplied its national reach**.
3. **H3 — Narrowing the Capability Gap (ATE Capability Ratings 0–4):** Merge the official **ATE Capability Ratings (2023 & 2025)** (`ate2025capability`) with authority-level PCT depth. Test whether low-capability / resource-constrained authorities (ATE Ratings 0–1, typically rural counties or small unitaries) achieve comparable Stage 2–3 demand-modelling rigour to Rating 3–4 metropolitan Combined Authorities *specifically because PCT is zero-cost and browser-accessible*. Conversely, check whether non-adopters are concentrated in Rating 0–1 authorities (lack of awareness/staff) or Rating 3–4 authorities (bespoke in-house models like TfL).

---

### Pillar C: Funding Leverage, Per-Capita Normalisation & Equity Econometrics

#### C.1 Fixing the Denominator: From Raw Totals to Normalised Econometric Models

The current headline finding (£9.4m vs £4.5m historical ATF) is descriptively intriguing but confounded by authority scale (e.g., Greater Manchester ~2.9m residents vs Isle of Scilly ~2,200 residents). To withstand peer review in *Transport Policy* / *Journal of Transport Geography* and REF scrutiny, assemble an authority-level panel ($N \approx 75$ English LTAs, $t \in [2020, 2030]$) combining:

- **Funding Outcomes (Dependent Variables):**
  1. Historical ATF Tranches 1–5 (2020/21–2024/25): **£ per capita** and **£ per commuter**;
  2. Multi-Year Active Travel Settlements (2026–2030): **CDEL £/capita/yr** and **RDEL £/capita/yr**;
  3. Broader capital streams (sensitivity check): **City Region Sustainable Transport Settlements (CRSTS)** active travel component, **Levelling Up Fund (LUF)** / **Transforming Cities Fund (TCF)** active travel allocations, and **Section 106 / CIL** developer contributions where disclosed.
- **Explanatory Variables:**
  - Binary PCT adoption (`mentions_pct`), **Max/Mean Functional Depth (0–5)**, `prioritisation_integration`, and **years since first LCWIP adoption** (lagged to mitigate reverse causality: does publishing a PCT-backed LCWIP in year $t$ increase funding won in $t+1, t+2$?).
- **Essential Control Variables (All Open UK Government Data):**
  - **Population & geographic area** (ONS Mid-Year Population Estimates; population density);
  - **Authority governance tier** (Mayoral Combined Authority [MCA] vs Shire County vs Unitary vs London);
  - **Urban–Rural Classification** (DEFRA / ONS 2011/2021 Rural–Urban %);
  - **Socioeconomic Deprivation** (MHCLG Index of Multiple Deprivation [IMD] 2019 population-weighted score);
  - **Baseline Cycling & Topography** (Census 2011/2021 cycle commute share; mean PCT hilliness/gradient);
  - **Institutional Capacity** (ATE Capability Rating 2023 & 2025, 0–3/4).

**Model specification:** Estimate both cross-sectional OLS/GLM (with heteroskedasticity-robust SEs) and a **lagged panel specification**:
$$\log\left(\text{ATF\_per\_capita}_{i,t}\right) = \beta_1 \text{PCT\_Depth}_{i,t-1} + \beta_2 \text{ATE\_Rating}_{i,t-1} + \mathbf{X}_i'\boldsymbol{\gamma} + \delta_t + \varepsilon_{i,t}$$
Crucially, **avoid over-claiming direct causality** ("PCT caused councils to get twice the money"); instead frame the result rigorously as **allocative alignment & leverage**: *conditional on population, governance tier, deprivation, and capability rating, how strongly do public active travel funds flow through authorities using open-source demand models?*

#### C.2 Allocative Equity & Investment Leverage Ratio

1. **Spatial Equity Audit:** Compare the distribution of ATF £/capita against **PCT `Go Dutch` latent cycling potential per capita** and **IMD deprivation deciles** across England. Building directly on Woodcock et al. (2021), test whether PCT-adopting authorities direct funding more proportionately toward high-potential, underserved corridors—or whether competitive bidding still favours high-capability affluent authorities (the NAO 2023 critique).
2. **Public R&D Leverage Ratio (Cost-Effectiveness):** Quantify the exact ratio of public software/research investment to influenced capital portfolios, transparently distinguishing *total portfolio influenced* from *conservative attribution shares*:
   - **England PCT:** £497k DfT (+ ESRC CDRC) → embedded in LCWIPs governing **£1.5B+** ATF (2020–2025) and multi-year 2026–2030 settlements (leverage ratio **>3,000:1**).
   - **Scotland NPT:** ~£467k Transport Scotland (2023–2025) → supporting **£150m+/yr** Scottish active travel budget across 32 LAs.
   - **Ireland CRUSE:** Modest TII/DoT research grant → supporting **€360m/yr** (€1.8B over 5 years) NDP active travel & greenways programme across 31 LAs.
   - Even if open planning tools improve capital allocation efficiency (avoiding stranded assets, boosting scheme BCRs, or reducing consultancy baseline fees) by a conservative **1–5%**, the net return to taxpayers exceeds **tens to hundreds of millions of pounds**.

---

### Pillar D: Post-Build Physical Delivery & Quasi-Experimental Outcome Evaluation

The highest-value evidence for both a 4★ REF 2029 Impact Case Study and a top-tier transport journal is proving the full causal chain:

$$\text{Open Tool (PCT)} \longrightarrow \text{Statutory Plan (LCWIP)} \longrightarrow \text{Capital Funding (ATF/CRSTS)} \longrightarrow \text{Built Infrastructure (OSM)} \longrightarrow \text{Behaviour & Safety Outcomes}$$

#### D.1 Spatial Tracking of Built Infrastructure via OpenStreetMap History (`ohsome` / OSHDB)

Leverage HeiGIT's **ohsome API / OSHDB** (Raifer et al., 2019) and validated OSM cycling-inventory methods (Ferster et al., 2020) to measure physical delivery across England (2017–2026):

1. **Infrastructure Extraction:** Query annual snapshots (2017–2026) of high-quality protected cycling infrastructure (`highway=cycleway`, `cycleway=track`, `cycleway:left/right/both=track`, `segregated=yes`, excluding painted advisory lanes `cycleway=lane` to track LTN 1/20 compliance).
2. **Corridor Alignment Index (PCT-to-Ground Concordance):** Spatially intersect newly constructed OSM protected cycleways (2018–2026) with a 50–100 m buffer around each LTA's **PCT top-decile `Go Dutch` / `Government Target` route-network (`rnet`) segments**.
   - Define the **Alignment Ratio**: share of newly built protected cycleway km located on top-decile PCT corridors vs. random/baseline road network expectation.
   - **Test:** Do authorities with Level 3–5 PCT integration build significantly more protected cycleway km—and achieve a higher PCT-corridor Alignment Ratio—than Level 0–1 authorities?
3. **Validation caveat:** OSM mapping completeness improves over time ("mapper effect"). Control for mapper bias by benchmarking against known ATF scheme completion registers (ATE Scheme Tracker / local authority completion reports) and normalising against total OSM road-edit activity per LTA.

#### D.2 Ridership, Mode-Shift, and Road Safety Outcome Datasets

| Outcome Domain | Open / Accessible Datasets (UK) | Key Methodological Guardrails |
|---|---|---|
| **Cycle Traffic Volumes** | DfT Annual Average Daily Flow (AADF) pedal cycle counts; ATE / local permanent counters (Eco-Counter, Vivacity Labs, TfGM, TfL); Strava Metro (where licensed) | Adjust for weather/seasonality; correct Strava demographic/recreational skew using permanent counter calibration (Hong et al., 2020; Nelson et al., 2021). |
| **Population Mode Share** | **ONS Census 2011 vs. Census 2021** MSOA/LSOA travel-to-work; DfT Active Lives Survey (walking & cycling frequency); National Travel Survey (NTS) | **Critical COVID-19 guardrail:** Census 2021 was collected during lockdown (March 2021) with massive work-from-home (WFH) shifts. Always compute cycling share **conditional on commuting outside the home** (`cycling / (total_commuters - WFH)`), and triangulate with 2022–2025 Active Lives and automatic counter panels. |
| **Road Safety (KSI)** | **STATS19** police-reported casualty records via `stats19` R package (Lovelace et al., 2019) | Evaluate pedal-cyclist KSI (Killed or Seriously Injured) counts and exposure-adjusted casualty rates (KSI per million cycle-km) along PCT-prioritised corridors pre- vs post-construction to test "safety in numbers" and LTN 1/20 protection gains. |

#### D.3 Quasi-Experimental Causal Identification Designs

Building directly on established active travel natural-experiment literature—UK **iConnect** (Goodman et al., 2014), Outer London **Mini-Hollands** (Aldred et al., 2019, 2021), Glasgow cycleways (Hong et al., 2020), and European COVID pop-up lanes (Kraus & Koch, 2021, *PNAS*)—implement two complementary causal designs:

1. **Staggered Difference-in-Differences (Callaway & Sant'Anna, 2021):** Exploit staggered timing of LCWIP publication (2018–2025) and ATF Tranche 1–4 infrastructure completion across English LTAs (or MSOA/corridor panels) to estimate group-time average treatment effects $\text{ATT}(g,t)$ on protected OSM cycleway growth, AADF cycle flows, and Active Lives cycling rates, avoiding two-way fixed-effects bias under heterogeneous treatment timing.
2. **Synthetic Control Method (Abadie, 2021):** Construct data-driven synthetic counterfactuals for flagship early/deep adopters (e.g., Greater Manchester, Liverpool City Region, Oxfordshire, West Yorkshire) and international national deployments (e.g., Republic of Ireland post-CRUSE, Scotland post-NPT) using donor pools matched on pre-intervention cycling rates, population density, hilliness, and prior transport spend.

---

### Pillar E: AI-for-Good Meta-Evaluation & Open-Science Auditability

Because `paper.qmd` and the REF 2029 evidence base pioneer an **automated, open-weights LLM document synthesis pipeline**, evaluating the *pipeline itself* constitutes a standalone methodological contribution aligned with computational social science best practice (Gilardi et al., 2023; Ziems et al., 2024; Khraisha et al., 2024; Törnberg, 2025; Pangakis & Wolken, 2025).

#### E.1 Reproducibility & Open-Weights Democratisation (Why Local GPU Matters)

As Ollion et al. (2024, *Nature Machine Intelligence*) warn, relying on proprietary cloud LLM APIs undermines scientific reproducibility through opaque model updates, deprecations, rate-limit throttling, and paywalls. Our own pipeline log ([`2026-notes.md`](../2026-notes.md)) provides an empirical case study of these exact failure modes:
- **Claude CLI:** Hit per-session usage limits after 1–2 parallel extractions.
- **Firecrawl API:** Hit HTTP 402 ("Insufficient credits") at Document 4 (~80 credits/doc ≈ 6,400+ credits needed).
- **Local open-weights GPU (Ollama `gemma4-12b-hermes` / Qwen / Llama):** Executed the entire 200+ document corpus at **£0 marginal API cost**, with pinned model weights/quantisation hash (`Q4_K_M`), deterministic temperature (`0.0`), local raw PDF archival (`data-govuk-2026-raw`), and local plain-text extracts (`data-govuk-2026-md`), satisfying Peng's (2011) gold standard of computational reproducibility.

#### E.2 Mandatory Validation & Zero-Hallucination Audit Protocol

Following Pangakis & Wolken (2025) (*"Automated annotation with generative AI requires validation"*), no LLM-extracted field should enter a peer-reviewed paper or REF submission unvalidated. Implement a **four-step audit protocol**:

1. **Stratified Human Gold-Standard Sample ($n = 40\text{–}50$ documents):** Stratified by document type (`LCWIP`, `LCWIP-related`, `other`), predicted depth (0–5), and publication year. Two transport researchers independently code key fields (`mentions_pct`, `pct_usage_depth`, `pct_scenarios_used`, `pct_desire_lines_used`, `prioritisation_integration`, `other_tools_used`, `authors`), resolving disagreements by consensus.
2. **Inter-Rater & Model-Human Agreement Metrics:** Report field-by-field **Precision, Recall, F1**, **Cohen's $\kappa$** (nominal fields), and **weighted Krippendorff's $\alpha$ / quadratic-weighted $\kappa$** (ordinal `pct_usage_depth`). Pre-register acceptability thresholds (e.g., $\text{F1} \ge 0.90$ for binary `mentions_pct`, $\alpha \ge 0.80$ for ordinal depth).
3. **Programmatic Verbatim-Quote Grounding Check:** Automatically verify that every non-null `pct_usage_quote` appears (exact or fuzzy normalized substring match $\ge 90\%$) inside the corresponding `data-govuk-2026-md/*.md` text file, logging exact page/character offsets. Any ungrounded quote is automatically flagged for human inspection—guaranteeing **zero fabricated quotes** in REF corroborating citations.
4. **Human-Hours & Carbon/Cost Accounting:** Benchmark expert human reading/coding time on the validation sample (mean minutes per 100-page PDF) against local GPU inference runtime and electricity consumption (kWh / gCO₂e via GPU TDP × runtime), quantifying **expert hours saved** (likely ~200–350 hours per national sweep) and demonstrating how local open-weights pipelines enable **continuous longitudinal policy monitoring** across countries (England, Scotland, Ireland, Portugal, Norway) at negligible cost.

---

## 5. Prioritised Implementation Roadmap for `/home/robin/github/itsleeds/ics`

| Priority | Action Item | Target Deliverable | Effort |
|---|---|---|---|
| **P0 (Immediate)** | **Standardise extraction engine & fix depth-score bug:** Re-run or lock a single pinned local open-weights model across all 232+ docs; align `schema_2026.json` (0–5 rubric) with `2026-analysis.qmd`; filter `"Hermes"` artifact; canonicalise `other_tools_used` & `authors`; add `pct_limitations_noted`. | `scripts/`, `2026-analysis.qmd`, `results/results_flat.csv` | 1–2 days |
| **P0 (Immediate)** | **Close LTA corpus gaps:** Verify and ingest missing LCWIPs/strategies for Greater Manchester (technical appendices), Tees Valley CA, North Somerset, Blackpool, North Lincolnshire, and explicitly annotate Greater London (TfL SCA counterfactual). | `scripts/discovered_urls.txt`, `ranked_analysis_metrics.csv` | 1 day |
| **P0 (Immediate)** | **Per-capita & capability-adjusted funding models:** Join ONS population, DEFRA urban/rural, IMD 2019, and ATE Capability Ratings (2025) into `2026-analysis.qmd`; replace raw-sum headline claims with per-capita & regression-adjusted results. | `2026-analysis.qmd`, `paper.qmd`, `case-study-report.qmd` | 1–2 days |
| **P1 (Near-term)** | **Human validation audit ($n=45$) & quote-grounding script:** Write programmatic substring verifier for `pct_usage_quote`; run dual-coder audit and report $\kappa$/F1 table in `paper.qmd` Methods. | `scripts/validate_extractions.py`, `paper.qmd` | 2–3 days |
| **P1 (Near-term)** | **De-duplicate REF 2029 vs REF 2021 claims & secure fresh letters:** Replace repeated 2020 TfGM/LCR/CIE claims in `case-study-report.qmd` with post-Aug 2020 evidence (NPT Scotland + `Wang et al. 2026`, CRUSE Ireland, `biclaR`, Norway 2022, post-2020 English LCWIPs & 2026–2030 ATE settlements); track corroboration letters from ATE, TII/NTA, Transport Scotland, TML, and 2–3 post-2020 English LTAs. | `case-study-report.qmd`, `references.bib` | Ongoing |
| **P2 (Paper Extension)** | **Post-build OSM (`ohsome`) & Census 2011→2021 / STATS19 evaluation:** Compute PCT-to-OSM protected cycleway Alignment Ratio (2017–2026) and staggered DiD across English LTAs to link planning tool adoption to physical delivery and ridership/safety outcomes. | New analysis script + Section in `paper.qmd` | 1–2 weeks |
