# Empirical Verification of Built Cycling Infrastructure Prioritised Using the Propensity to Cycle Tool (PCT) in English LCWIPs

**Prepared:** 9 December 2026  
**Source Corpus:** `/home/robin/github/itsleeds/ics/data-govuk-2026-raw/` (231 English LCWIP PDFs)  
**Structured Datasets:**  
- `/home/robin/github/itsleeds/ics/pipeline/data/verified_built_schemes.json`  
- `/home/robin/github/itsleeds/ics/pipeline/data/verified_built_schemes.csv`

---

## 1. Executive Summary

A central evidentiary gap in evaluating the real-world impact of the **Propensity to Cycle Tool (PCT)**—both for peer-reviewed transport planning research and for **REF 2029 Impact Case Study** verification—is demonstrating whether cycling corridors *explicitly identified, scored, or prioritised using the PCT* inside published English Local Cycling and Walking Infrastructure Plans (LCWIPs) have progressed beyond strategy documents into **physically constructed, opened infrastructure on the ground**, and whether those built corridors possess **before/after monitoring data** suitable for rigorous causal post-build evaluation.

To address this gap conservatively and reproducibly, we deeply read **15 substantive PCT-using English LCWIP PDFs** directly from `data-govuk-2026-raw/` (using `pymupdf` with `sort=False` rather than relying on secondary CSV metadata) across **13 distinct Local Transport Authorities (LTAs) / regional partnerships spanning 7 of England's 8 non-London regions**. From these documents we audited **25 specific PCT-prioritised corridors** against independent delivery records (council completion announcements, Active Travel England / DfT Active Travel Fund [ATF], Transforming Cities Fund [TCF], CRSTS, and Future High Streets Fund awards, local/trade press, and live OpenStreetMap Overpass API way queries).

### Headline Empirical Findings

| Metric | Verified Result |
| :--- | :--- |
| **LCWIP PDFs deeply read (direct `pymupdf` audit)** | **15 PDFs** (published 2018–2023) across **13 distinct LTAs/partnerships** |
| **PCT-prioritised corridors audited** | **25 named corridors** across **7 English regions** (WM, YH, EM, NW, SE, SW, NE) |
| **`VERIFIED_BUILT` schemes (independent opening proof)** | **18 schemes across 10 distinct LTAs** |
| **`UNDER_CONSTRUCTION_OR_FUNDED` schemes** | **3 schemes** (Birmingham A456, Adur A259, Plymouth A3064) |
| **`PLANNED_ONLY_OR_UNVERIFIED` schemes** | **4 schemes** (Bradford A650, Abingdon Ock St/Drayton Rd, Workington–Seaton, Durham Shildon) |
| **Post-August 2020 (REF 2029 eligible) `VERIFIED_BUILT`** | **18 / 18 (100%)** — opening dates span **Feb 2021 to Oct 2026** |
| **Total verified built corridor length** | **~31.75 km** of new/upgraded cycling & active travel infrastructure |
| **Reported capital investment (verified built)** | **£109.31 million** total across 14 costed schemes (**~£46.0m** in standalone active travel builds; **£63.3m** in integrated multimodal/public realm packages such as A34 Perry Barr & Broadmarsh/Maid Marian Way) |
| **Published post-build cycling increases already reported** | **+125%** on Coventry Binley Cycleway (175–401 daily trips, VivaCity/Council monitoring); **~+41%** on Solihull B4102 Blossomfield Road |
| **Live OSM Overpass confirmation (5 flagship corridors sampled)** | All 5 confirmed physically mapped in live OSM (25–247 `highway=cycleway` / `cycleway=track|lane` ways per corridor bbox) |

**Bottom line:** The PCT has moved decisively beyond paper planning. Across at least **10 distinct English LTAs**, specific corridors that were quantitatively identified, scored, or appraised using the PCT (under *Government Target*, *Government Target Near Market*, *Government Target Equality*, *Go Dutch*, *E-Bikes*, and the PCT-powered *Rapid Cycleway Prioritisation Tool*) have been **physically built and opened since February 2021**—creating an immediately evaluable cohort of natural experiments for REF 2029 and quasi-experimental post-build impact research.

---

## 2. Methodology & Verification Protocol

### 2.1 Why Direct PDF Reading Was Mandatory (Data Integrity Check)
Preliminary inspection of legacy `/home/robin/github/itsleeds/ics/results/results_flat.csv` revealed occasional filename-to-metadata misalignments (for example, certain `raw_file` paths in `results_flat.csv` pointed to different authorities than the listed `report_name`). To eliminate any risk of misattribution, **every single LCWIP citation in this report and accompanying dataset was verified directly against the raw PDF in `/home/robin/github/itsleeds/ics/data-govuk-2026-raw/`** using Python `pymupdf` (`page.get_text("text", sort=False)`). Both printed report page numbers and PDF page indices are recorded verbatim.

### 2.2 Three-Pillar Triangulation Standard
Every audited corridor had to pass three strict evidentiary checks:

1. **Pillar 1 — Verbatim LCWIP–PCT Link:** Exact document filename, publication year (verified from cover page and PDF metadata), page/section reference, PCT scenario(s) used, and verbatim quote demonstrating that the PCT informed corridor identification, desire-line selection, multi-criteria prioritisation scoring, or economic appraisal (BCR/AMAT).
2. **Pillar 2 — Independent Physical Completion Proof:** Conservative classification into three mutually exclusive statuses:
   - `VERIFIED_BUILT`: Concrete, verifiable public proof of physical completion and public opening (council completion press release, scheme completion webpage, DfT/ATE/combined authority delivery update, or independent press opening report) with opening date and canonical resolved URL.
   - `UNDER_CONSTRUCTION_OR_FUNDED`: Capital funding confirmed and scheme actively under construction or formally programmed in an adopted capital programme, without confirmed full-corridor completion.
   - `PLANNED_ONLY_OR_UNVERIFIED`: Remains in feasibility, public consultation, design, or unfunded pipeline (or completion cannot be independently verified).
3. **Pillar 3 — Post-Build Evaluation Readiness & Spatial Indexing:** Verification of automatic cycle counters (ACCs), VivaCity AI optical sensors, Eco-Counters, open data portals (`wmcycledata.com`, Leeds Data Mill North, Oxfordshire real-time tracker), DfT AADF count proximity, and start/end lat–lon + SWNE bounding boxes (`bbox_swne`) ready for immediate **OpenStreetMap `ohsome` historical geometry diffs** and **Controlled Interrupted Time Series (CITS)** analysis. A live Overpass API probe (`https://maps.mail.ru/osm/tools/overpass/api/interpreter`) was also executed on five flagship corridors to verify current on-the-ground OSM cycleway mapping.

---

## 3. Master Comparative Summary Table (25 Audited Corridors across 13 LTAs)

| ID | LTA / Authority | Corridor & Roads | LCWIP Doc (Year) | PCT Scenario | Status | Completion / Opening | Length (km) | Cost (£) | REF 2029 (Post-Aug 2020) | Post-Build Data & Reported Change |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| **WMCA-01** | WMCA (Coventry) | **Binley Cycleway** (A428 Binley Rd, Clifford Bridge Rd) | `0216` (2018) | Gov Target (+5.5% mode shift) | `VERIFIED_BUILT` | 2022–mid-2026 (progressive) | 6.00 | £8.60m | **YES** | VivaCity AI + ACCs + `wmcycledata.com`; **+125% cyclists** (175–401/day); OSM: 137 ways |
| **WMCA-02** | WMCA (Coventry) | **Coundon Cycleway & Coundon Park Ext.** (B4098 Coundon Rd / Barker's Butts Ln) | `0216` (2018) | Gov Target (high propensity) | `VERIFIED_BUILT` | 2022–mid-2025 | 4.25 | £2.20m+ | **YES** | Coventry ACCs + VivaCity + `wmcycledata.com` + DfT AADF |
| **WMCA-03** | WMCA (Birmingham) | **A34 Perry Barr Cycleway Extension** (A34 Birchfield / Walsall Rd) | `0216` (2018) | Gov Target (+5.5% growth) | `VERIFIED_BUILT` | Jul 2022 (pre-CWG) | 2.00 | £27.10m* | **YES** | Birmingham ACCs + VivaCity + `wmcycledata.com`; OSM: 78 ways |
| **WMCA-04** | WMCA (Solihull) | **B4102 Blossomfield Road Cycleway** (Dickens Heath–Solihull) | `0216` (2018) | Gov Target (+6.5% mode shift) | `VERIFIED_BUILT` | Early 2022 (kerb upgrade Jul 2026) | 2.00 | £0.50m† | **YES** | Solihull ACC/sensors + `wmcycledata.com`; **~+41% cycling**; OSM: 48 ways |
| **WMCA-05** | WMCA (Birmingham) | A456 Hagley Road Phase 1 (Five Ways–Portland Rd) | `0216` (2018) | Gov Target (+4.3% growth) | `UNDER_CONSTRUCTION_OR_FUNDED` | Prog. 2026/27–2028/29 | 3.50 | TBC | YES | Baseline ACCs & AADF (consultation closed Nov 2025) |
| **WYCA-01** | WYCA (Leeds) | **Clay Pit Lane & Roseville Rd Feeder** (Regent St–Chapel Allerton / Chapeltown) | `0222` (2019) | 2011 Census + Go Dutch + CyIPT | `VERIFIED_BUILT` | 14 Jun 2021 (Roseville Sept 2020) | 1.30 | £6.30m‡ | **YES** | Leeds ACCs (Data Mill North open data; ~+8% city-wide); OSM: 247 ways |
| **WYCA-02** | WYCA (Bradford) | Bradford to Birkenshaw (A650 Wakefield Rd / Tong St) | `0226` (2019) | 2011 Census + Go Dutch | `PLANNED_ONLY_OR_UNVERIFIED` | Phased design / consultation | 6.50 | TBC | YES | Baseline Bradford ACCs & AADF (A650) |
| **D2N2-01** | D2N2 (Nottingham) | **Waterside Bridge** (River Trent Crossing) | `0019` (2021) | Gov Target, Near Market & E-Bikes | `VERIFIED_BUILT` | 2 Jun 2026 | 0.09 | £18.00m | **YES** | Nottingham VivaCity AI + ACCs (clean June 2026 step-change); OSM: 25 ways |
| **D2N2-02** | D2N2 (Nottingham) | **Broadmarsh / Canal St & Maid Marian Way** | `0019` (2021) | Gov Target, Near Market & E-Bikes | `VERIFIED_BUILT` | 2022–2024 & Jul–Sep 2025 | 1.80 | £28.90m* | **YES** | Nottingham VivaCity AI (40+ sensors) + ACCs + AADF |
| **D2N2-03** | D2N2 (Derbys/Notts) | **Bennerley Viaduct** (Great Northern Greenway, Ilkeston–Awsworth) | `0019` (2021) | Gov Target, Near Market & E-Bikes | `VERIFIED_BUILT` | 13 Jan 2022 (ramp Feb 2026) | 0.43 | £1.70m | **YES** | Trail/visitor counters (Friends of Bennerley Viaduct / Sustrans) |
| **D2N2-04** | D2N2 (Notts CC) | **A612 Colwick Loop Road Cycle & Walking Path** | `0019` (2021) | Gov Target, Near Market & E-Bikes | `VERIFIED_BUILT` | Summer 2024 | 0.80 | £1.25m | **YES** | Notts CC ACCs + DfT AADF (A612) |
| **PCC-01** | Portsmouth CC | **Eastern Road Active Travel Route Phase 1** (Corridor 602a) | `0086` (2020) | Gov Target (Equality) | `VERIFIED_BUILT` | Feb 2022 | 1.50 | £0.45m+ | **YES** | Portsmouth permanent Eastern Rd ACC + DfT AADF (A2030) |
| **PCC-02** | Portsmouth CC | **Goldsmith Avenue / East–West Corridor** (Corridor 801) | `0086` (2020) | Gov Target (Equality) | `VERIFIED_BUILT` | Apr 2024 | 2.50 | TCF/ATF | **YES** | Portsmouth ACC network + DfT AADF (Goldsmith Ave) |
| **WSX-01** | West Sussex (A&W) | **A24 Worthing–Findon Valley & Findon Village** (Route 310) | `0087` (2020) | Gov Target & Go Dutch (Commute & School) | `VERIFIED_BUILT` | 2023 (ATF2) | 2.00 | Part of £2.35m | **YES** | West Sussex ACCs + DfT AADF (A24) |
| **WSX-02** | West Sussex (A&W) | A259 Shoreham to Hove Active Travel Scheme (Routes 200/210) | `0087` (2020) | Gov Target & Go Dutch | `UNDER_CONSTRUCTION_OR_FUNDED` | Prelim. design complete; Capital Prog. | 3.50 | TBC | YES | NCN2 Brooklands Park ACC (637/day baseline) + AADF |
| **OXF-01** | Oxfordshire CC | **Kidlington Roundabout & A4260 Oxford Rd / Bicester Rd** | `0029` (2022) | Go Dutch (23%) & E-Bikes (28%) | `VERIFIED_BUILT` | Aug 2024 | 1.20 | £4.90m | **YES** | Oxfordshire ACCs + VivaCity real-time tracker + AADF (A4260) |
| **OXF-02** | Oxfordshire CC | Abingdon Ock St (A415) & Drayton Rd (B4017) | `0030` (2023) | E-Bikes, Go Dutch Schools, PCT Rapid Tool | `PLANNED_ONLY_OR_UNVERIFIED` | ATF3 feasibility only; build pending | 1.60 | ATF3 feas. | YES | Baseline Oxfordshire ACCs & AADF (heritage constraint) |
| **CHE-01** | Cheshire East | **Wilmslow Manchester Road Phase 1** (Route W1) | `0035` (2021) | Gov Target (+177% Wilmslow) & Go Dutch | `VERIFIED_BUILT` | Mar 2026 (Ph.2 started Oct 2026) | 1.20 | £1.97m | **YES** | Cheshire East ACCs + AADF (ATE ATF4 mandatory monitoring) |
| **LCR-01** | LCRCA (Wirral) | **Fender Lane Cycleway** (Leasowe–Seacombe Corridor) | `0001` (2020) | Gov Target & Go Dutch | `VERIFIED_BUILT` | Jun 2022 | 1.20 | £0.205m | **YES** | Wirral Committee count reviews, Merseyside Monitoring, LCR W&C Index |
| **LCR-02** | LCRCA (Halton) | **Silver Jubilee Bridge Separated Cycleway** (Runcorn Links) | `0001` (2020) | Gov Target & Go Dutch | `VERIFIED_BUILT` | Feb 2021 | 0.48 | Part of >£40m* | **YES** | Halton/LCRCA ACCs + LCR Walking & Cycling Index |
| **ESX-01** | East Sussex CC | **Eastbourne Town Centre Phase 2a/2b** (Station–Seafront) | `0206` (2020) | Go Dutch Fast Routes (Commute & School) | `VERIFIED_BUILT` | Jan–Oct 2026 | 0.60 | £6.06m* | **YES** | ESCC monitoring counters (note: public realm/pedestrianisation primary) |
| **RDG-01** | Reading BC | **Shinfield Road Cycleway** (South Reading Strategic Corridor) | `0071` (2020) | PCT Commuter Flows + Annual Surveys | `VERIFIED_BUILT` | 2023–2025 | 2.40 | £1.18m | **YES** | Reading Annual Monitoring Surveys + ACCs + AADF (Appendix G external) |
| **PLY-01** | Plymouth CC | St Budeaux–Dockyard (A3064 Wolseley Rd, Cycle Route 4) | `0148` (2021) | Gov Target (Top 30 routes in 8-factor MCA) | `UNDER_CONSTRUCTION_OR_FUNDED` | Phased TCF 2023–2025 (full open unverified) | 3.20 | £3.60m | YES | Plymouth ACCs + DfT AADF (A3064) |
| **CUM-01** | Cumberland (Cumbria) | Workington–Seaton & NCN72 North (Calva Brow / Seaton Rd) | `0008` (2022) | Gov Target Near Market & All Scenarios | `PLANNED_ONLY_OR_UNVERIFIED` | Prog. 2026/27 priority block | 3.00 | TBC | YES | DfT AADF (A596); local ACCs limited |
| **DUR-01** | Durham CC | Shildon LCWIP Priority Routes (Mill Rd / Westlea Rd) | `0014` (2022) | Gov Target Near Market (7% MCA weight) | `PLANNED_ONLY_OR_UNVERIFIED` | Active travel pipeline | 2.25 | TBC | YES | DfT AADF (A688); minimal local ACCs |

*\*Includes wider multimodal highway, structural refurbishment, or town-centre public realm package cost. †Permanent kerbing upgrade cost (2026); initial 2022 light-segregation build funded separately via ATF. ‡Package cost for inner-north Leeds walking & cycling improvements.*

---

## 4. Deep LTA-by-LTA Empirical Evidence Dossiers

### 4.1 West Midlands Combined Authority (WMCA) — 4 `VERIFIED_BUILT`, 1 `UNDER_CONSTRUCTION_OR_FUNDED`
- **LCWIP Document:** *West Midlands Local Cycling and Walking Infrastructure Plan: LCWIP Report* (Atkins for Transport for West Midlands, **August 2018**; `0216-west-midlands-local-cycling-and-walking-infrastructure-plan.pdf`, 255 pp.).
- **Substantive PCT Integration:** Section 3.4 (*Propensity to Cycle Tool Analysis*, Report pp. 29–36) applies the PCT under the DfT Cycling Delivery Plan target (doubling cycling / Government Target) across all seven West Midlands constituent authorities to test whether local authority priorities match high-propensity corridors. Table 15 (pp. 41–45) explicitly tags each audited corridor as PCT-identified (notably flagging Corridor 9, *Balsall Common–Stonebridge*, as *"Not identified through the PCT analysis"*, proving genuine discrimination). Table 22 (pp. 74–76 / PDF pp. 97–99) scores corridors out of 30 using quantitative PCT mode-share growth percentages, and Table 23 (p. 78 / PDF p. 101) assigns Short-Term (2018–2021) delivery priorities.

1. **`WMCA-01` — Binley Cycleway, Coventry (A428 Binley Road, Corridor 4): `VERIFIED_BUILT`**
   - *Verbatim PCT Quote (pp. 42, 75):* `"Identified as a key cycle corridor with high propensity for cycling through the PCT analysis... PCT analysis identifies a 5.5% cycling mode shift increase."` (Table 22 Score: 21/30; Short-Term Priority, Table 23).
   - *Construction Evidence:* **6.0 km** (3.75 miles) two-way kerb-segregated LTN 1/20 cycleway from Gosford Green / Coventry University to University Hospital Coventry & Warwickshire (UHCW), approved at **£8.6 million** (TCF / ATF / WMCA). Progressive section openings ran from 2022 through 2025, with the final Clifford Bridge Road section completing in **mid-2026**. Live OSM Overpass query (`52.403,-1.497,52.424,-1.436`) verified **137 mapped cycleway/track ways** (e.g., OSM ways `23217669`, `23221752`, `23222191`).
   - *Post-Build Data & Impact:* **Gold-standard evaluation site.** Coventry City Council and VivaCity Labs deployed AI optical sensors along Binley Road ([VivaCity case study](https://vivacitylabs.com/north-america/coventry-city-council-using-vivacity-ai-powered-data/)). Coventry City Council monitoring reports a **+125% increase in cyclists** on completed segments, averaging **175 to 401 daily bike journeys** ([Coventry CC](https://www.coventry.gov.uk/cycling-1/segregated-cycleways/3); [WMCA](https://www.wmca.org.uk/news/work-started-on-8-6m-cycle-route-in-coventry/); [`wmcycledata.com`](https://wmcycledata.com/counters)).

2. **`WMCA-02` — Coundon Cycleway & Coundon Park Extension, Coventry (B4098, Corridor 3): `VERIFIED_BUILT`**
   - *Verbatim PCT Quote (p. 42):* `"Identified as a key cycle corridor with high propensity for cycling through the PCT analysis. Strategically important for cycling through discussions with Coventry City Council."`
   - *Construction Evidence:* Core **2.75 km** segregated Coundon Cycleway (Coundon Road / Barker's Butts Lane) completed 2022–2024 as Coventry's flagship air-quality segregated route, followed by an additional **1.5 km** segregated Coundon Park–Keresley extension (**£2.2m** ATF via TfWM) completed and opened in **mid-2025** ([Coventry CC](https://www.coventry.gov.uk/cycling-1/segregated-cycleways/6); [Keresley Extension](https://www.coventry.gov.uk/cycling-1/segregated-cycleways/7)).

3. **`WMCA-03` — A34 Perry Barr Cycleway Extension, Birmingham (Corridor 2): `VERIFIED_BUILT`**
   - *Verbatim PCT Quote (pp. 41, 74):* `"Identified as a high propensity corridor for cycling through the PCT analysis... PCT analysis shows a 5.5% growth with cycle infrastructure investment."` (Table 22 Score: 23/30; Short-Term Priority).
   - *Construction Evidence:* Following demolition of the Perry Barr flyover in early 2021, the continuous two-way kerb-segregated A34 cycleway extension (~2.0 km extension into Perry Barr / One Stop, integrated with A34 Sprint BRT) was completed by **July 2022** ahead of the Birmingham 2022 Commonwealth Games as part of the **£27.1m** A34 Perry Barr Highway & Regeneration Scheme ([Highways Magazine](https://www.highwaysmagazine.co.uk/news/local-road-network/birminghams-perry-barr-flyover-removed); [Birmingham CC FAQ](https://www.birmingham.gov.uk/download/downloads/id/18237/perry_barr_a34_highways_phase_2_-_faqs.pdf)). Live OSM Overpass query confirmed **78 mapped cycleway/track ways** along `52.505,-1.915,52.530,-1.895`. Monitored via Birmingham ACCs / `wmcycledata.com`.

4. **`WMCA-04` — B4102 Blossomfield Road Cycleway, Solihull (Corridor 10): `VERIFIED_BUILT`**
   - *Verbatim PCT Quote (pp. 44, 76):* `"Identified as a key cycling corridor with high propensity for cycling through the PCT analysis... Route has strong growth potential. PCT indicates mode shift growth of 6.5%."` (Table 22 Score: 22/30; Short-Term Priority).
   - *Construction Evidence:* **~2.0 km** (1.2 miles, Dorchester Road/Tudor Grange to Widney Lane) initially built with bolt-down orca/wand light segregation and opened in **early 2022**; upgraded to permanent concrete kerbing starting **July 2026** (**£500,000** ATF/WMCA) ([Solihull MBC](https://www.solihull.gov.uk/news/2026/safety-upgrades-begin-along-blossomfield-road-cycle-route); [road.cc](https://road.cc/content/news/solihull-cycle-lane-improvements-316689); [Your Voice Solihull](https://yourvoicesolihull.uk.engagementhq.com/blossomfield-road-cycle-route-maintenance-scheme)). Live OSM Overpass confirmed **48 cycleway/track ways** on `Blossomfield Road`.
   - *Post-Build Data & Impact:* Solihull post-implementation sensor monitoring reported an **approximate +41% increase in cycling** following initial delivery, providing a rare dual-phase natural experiment (light segregation in 2022 -> full concrete kerb upgrade in 2026!).

5. **`WMCA-05` — A456 Hagley Road Phase 1, Birmingham (Corridor 1): `UNDER_CONSTRUCTION_OR_FUNDED`**
   - *Verbatim PCT Quote (p. 74):* Ranked **#1 overall (24/30)** in Table 22 (`"High propensity for cycling with future investment (4.3% mode share growth)"`).
   - *Status:* Public consultation on Phase 1 (Five Ways to Portland Road, combining 24-hour Sprint bus lanes and a segregated north-side cycle track) closed **November 2025**, with Sprint/CRSTS Phase 1A capital budgets programmed across **2026/27–2028/29** ([TfWM](https://www.tfwm.org.uk/who-we-are/what-we-do/hagley-road/)).

---

### 4.2 West Yorkshire Combined Authority (WYCA — Leeds & Bradford) — 1 `VERIFIED_BUILT`, 1 `PLANNED_ONLY_OR_UNVERIFIED`
- **LCWIP Documents:** *Leeds Local Cycling and Walking Infrastructure Plan: Phase 1* (Final Report, **November 2019**, `0222-leeds-phase-one-local-cycling-walking-infrastructure-pl.pdf`, 50 pp.) and *Bradford LCWIP: Phase 1* (Draft Report, **June 2019**, `0226-download.pdf`, 52 pp.).
- **Substantive PCT + CyIPT Integration:** Table 3.2 (Leeds Report p. 28 / PDF p. 30) explicitly integrates **PCT 2011 Census (LSOA)**, **PCT Go Dutch (LSOA)**, and **CyIPT** (both developed at ITS Leeds). Table 3.3 (p. 32 / PDF p. 34) quantifies every shortlisted desire line with exact PCT existing and Go Dutch on-route cyclist counts: Desire Line #1 *Leeds to Chapel Allerton* (124 existing -> **732 Go Dutch**) and #3 *Leeds to Chapeltown* (170 existing -> **878 Go Dutch**), yielding Priority Route 1 (*Regent Street to Chapel Allerton*) and Priority Route 2 (*A61 to Oakwood*).

6. **`WYCA-01` — Leeds North-East Feeder: Clay Pit Lane & Roseville Road: `VERIFIED_BUILT`**
   - *Construction Evidence:* **Clay Pit Lane** (connecting Chapeltown Road and Meanwood Road to Woodhouse Lane and the Inner Ring Road) opened officially on **14 June 2021**—**1.3 km** of fully segregated unidirectional cycle tracks (0.7 km NB, 0.8 km SB) delivered within a **£6.3m–£6.9m** Connecting Leeds / CityConnect package ([WYCA Your Voice](https://www.yourvoice.westyorks-ca.gov.uk/clay-pit-lane-cycle-improvements); [BikeBiz](https://bikebiz.com/new-cycle-route-launches-in-leeds-city-centre/)). Complementary bollard-segregated cycle lanes on **Roseville Road** (linking Regent Street to Roundhay Road) were installed from September 2020 ([Leeds CC](https://www.leeds.gov.uk/parking-roads-and-travel/connecting-leeds-and-transforming-travel/cycling/cycling-strategy-and-development)). Live OSM Overpass confirmed **247 mapped cycleway/track ways** in `53.800,-1.548,53.816,-1.530`. *(Conservative caveat: outer stretches along A61/A58 towards Chapel Allerton and Oakwood remain phased.)*
   - *Post-Build Data:* **Open-access Leeds ACC telemetry** published via Data Mill North ([Leeds Data](https://leedsdata.co.uk/pages/getting-around)), showing ~8% city-wide multi-year cycling growth and enabling direct corridor-level before/after extraction.

7. **`WYCA-02` — Bradford to Birkenshaw (A650 Wakefield Road / Tong Street): `PLANNED_ONLY_OR_UNVERIFIED`**
   - *Status:* Selected as Bradford Priority Route 1 (p. 34 / PDF p. 36) from PCT-ranked desire lines. While Bradford delivered other TCF schemes (Hall Ings / Thornton Road), the specific **A650 Wakefield Road / Tong Street** corridor remains in phased consultation and technical assessment ([WYCA Your Voice](https://www.yourvoice.westyorks-ca.gov.uk/wakefield-road-tong-street)).

---

### 4.3 D2N2 (Nottingham, Derby, Nottinghamshire & Derbyshire) — 4 `VERIFIED_BUILT`
- **LCWIP Document:** *D2N2 Local Cycling and Walking Infrastructure Plan* (**April 2021**, `0019-d2n2localcyclingandwalkinginfrastructure.pdf`, 163 pp.).
- **Substantive PCT Integration:** Section 2.3.8 (p. 27) builds a bespoke GIS commuter demand model from open-source PCT data; Section 6.1.2 (pp. 55–56 & Technical Appendix pp. 113–115) executes the entire regional **Benefit–Cost Ratio (BCR) appraisal** directly on three PCT scenarios (**Government Target, Government Target Near Market, and E-Bikes**, yielding adjusted BCRs of **1.36 to 8.05**); Section 8 (pp. 101–102 / PDF pp. 104–105) embeds PCT Government Target car-to-cycle mode shift directly into the Carbon & Air Quality prioritisation indicator. Page 40 enumerates the *Short-term Priority Project Corridors* for the Derby–Nottingham urban core.

8. **`D2N2-01` — Nottingham Waterside Bridge (River Trent Crossing): `VERIFIED_BUILT`**
   - *Construction Evidence:* Listed verbatim on p. 40 (*"River Trent Crossing"*). Officially opened on **2 June 2026**—an **85–87 m** long, 4 m wide traffic-free pedestrian and cycle bridge over the River Trent (Nottingham's first new Trent crossing since 1958), funded at **£18.0 million** via the Derby & Nottingham Transforming Cities Fund ([Cycling UK](https://www.cyclinguk.org/group/post/waterside-bridge-nottingham); [Transport Nottingham](https://www.transportnottingham.com/project/pedestrian-and-cycle-bridge/)). Live OSM Overpass confirmed **25 cycleway ways** around the bridgeheads (`52.942,-1.132,52.949,-1.116`).
   - *Post-Build Data:* Ideal brand-new June 2026 step-change natural experiment with Nottingham's **VivaCity AI sensor network** and adjacent bridge counts.

9. **`D2N2-02` — Nottingham City Centre Cycle Corridors (Broadmarsh / Canal Street & Maid Marian Way): `VERIFIED_BUILT`**
   - *Construction Evidence:* Listed verbatim on p. 40 (*"Nottingham City Centre Cycle Corridors e.g. Broadmarsh Redevelopment"*). **Canal Street** kerb-segregated cycleway & cross-city links completed **2022–2024** (~£20m TCF public realm/streets package) ([Transport Nottingham](https://www.transportnottingham.com/project/cross-city-cycle-routes/)); **Maid Marian Way** roundabout-to-T-junction transformation with segregated cycle lanes completed **July–September 2025** (**£8.9m** Future High Streets Fund) ([Transport Nottingham](https://www.transportnottingham.com/new-era-for-maid-marian-way-safer-crossings-greener-spaces-better-connections/)). Supported by Nottingham's **VivaCity AI sensor network** ([VivaCity Nottingham](https://www.transportnottingham.com/project/vivacity-sensors/)).

10. **`D2N2-03` — Bennerley Viaduct Active Travel Restoration (Ilkeston–Awsworth): `VERIFIED_BUILT`**
    - *Construction Evidence:* Listed verbatim on p. 40 (*"Ilkeston and Ripley/Belper to Derby (Great Northern Greenway & Bennerley Viaduct)"*). Opened **13 January 2022** (**0.43 km** restored Grade II* viaduct deck, **£1.7m** raised by Railway Paths Ltd, Railway Heritage Trust & partners; Awsworth accessible ramp completed **February 2026**) ([Railway Paths Ltd](https://www.railwaypaths.org.uk/our-achievements/bennerley-viaduct/); [Wikipedia](https://en.wikipedia.org/wiki/Bennerley_Viaduct)).

11. **`D2N2-04` — A612 Colwick Loop Road Cycle & Walking Path (Nottinghamshire): `VERIFIED_BUILT`**
    - *Construction Evidence:* Listed verbatim on p. 40 (*"A612 Corridor (Colwick)"*). Widened 3 m-wide off-carriageway shared-use cycleway/footway (~0.8 km, First Avenue to Private Road No. 1), funded at **£1.25 million** via DfT Active Travel Fund; 23-week construction started February 2024 and completed **summer 2024** ([Nottingham Post](https://www.nottinghampost.com/news/local-news/a612-colwick-loop-road-roadworks-8962490)).

---

### 4.4 Portsmouth City Council — 2 `VERIFIED_BUILT`
- **LCWIP Document:** *Portsmouth City Council LCWIP: Background Report* (WSP, **May 2020**, `0086-Background-Report-pdf.pdf`, 62 pp.).
- **Substantive PCT Integration:** Table 5.1 (p. 36) explicitly incorporates **Propensity to Cycle Tool Government Target (Equality)** cycling growth scenario (OD pairs within 800 m of corridor) as a core quantitative scoring criterion. Table 5.2 (p. 39) ranks the top 11 corridors; Table 8.1 (p. 55) designates Shorter-Term delivery sections.

12. **`PCC-01` — Eastern Road Active Travel Route Phase 1 (Corridor 602a): `VERIFIED_BUILT`**
    - *LCWIP Link:* Corridor 602 ranked =6th (Score 59, p. 39); Table 8.1 (p. 55) lists *602a: Eastern Road shared-use path* as Shorter-Term Priority.
    - *Construction Evidence:* Phase 1 (Airport Service Road to Burrfields Road, ~1.5 km path widening & lighting relocation) completed **early February 2022** with **£450,000+** DfT Active Travel Fund ([Travel Portsmouth](https://travel.portsmouth.gov.uk/schemes/eastern_road_phase1/)). Permanent Portsmouth ACC located on Eastern Road.

13. **`PCC-02` — Goldsmith Avenue / East–West Active Travel Corridor (Corridor 801): `VERIFIED_BUILT`**
    - *LCWIP Link:* Corridor 801 (*Eastney to Naval Dockyard*) ranked **=2nd city-wide (Score 61, p. 39)**; Table 8.1 (p. 55) lists *Frensham Road and Goldsmith Avenue* as Shorter-Term Priority.
    - *Construction Evidence:* Goldsmith Avenue and sequential East–West corridor links (Victoria Road North & Bradford Road, ~2.5 km) were completed by **April 2024** under Portsmouth's TCF (£55.6m regional grant) and ATF delivery programme ([Travel Portsmouth](https://travel.portsmouth.gov.uk/east-west-active-travel-route/); [Portsmouth TCF](https://www.portsmouth.gov.uk/services/parking-roads-and-travel/transport-strategies-policies-and-funds/transforming-cities-fund)).

---

### 4.5 West Sussex County Council (Adur & Worthing Councils) — 1 `VERIFIED_BUILT`, 1 `UNDER_CONSTRUCTION_OR_FUNDED`
- **LCWIP Document:** *Adur & Worthing Local Cycling & Walking Infrastructure Plan* (**October 2020**, `0087-Media-158651-smxx-pdf.pdf`, 60 pp.).
- **Substantive PCT Integration:** Extensive PCT modelling across both **Commute** and **School** datasets under **Government Target** and **Go Dutch** scenarios (pp. 14–17 and dedicated charts/maps on pp. 46–52). Page 15 states: `"The proposed network has been visually tested against the Propensity to Cycle data and there is a high degree of correlation between the two networks"`. Page 40 defines just three Primary Cycle Routes: **200**, **210**, and **310**.

14. **`WSX-01` — A24 Worthing to Findon Valley & Findon Village Cycleway (Primary Route 310): `VERIFIED_BUILT`**
    - *Construction Evidence:* **2.0 km** shared-use cycleway/walkway linking Findon Valley and Findon Village along the A24 completed in **2023** under **DfT Active Travel Fund Tranche 2** (part of £2.35m West Sussex ATF2 package) ([West Sussex CC](https://www.westsussex.gov.uk/roads-and-travel/travel-and-public-transport/sustainable-transport/active-travel-projects/); [Sussex Local](https://sussexlocal.net/work-on-three-active-travel-schemes/)).

15. **`WSX-02` — A259 Shoreham to Hove Active Travel Scheme (Primary Routes 200/210, NCN2): `UNDER_CONSTRUCTION_OR_FUNDED`**
    - *Status:* Preliminary design for a protected two-way cycle track on the south side of A259 completed and added to West Sussex County Council's Capital Programme ([West Sussex CC](https://www.westsussex.gov.uk/roads-and-travel/roadworks-and-projects/road-projects/a259-shoreham-to-hove-active-travel-scheme/)). Baseline NCN2 count already documented in LCWIP p. 23 (637 weekday cyclists at Brooklands Park in 2018).

---

### 4.6 Oxfordshire County Council (Kidlington & Abingdon) — 1 `VERIFIED_BUILT`, 1 `PLANNED_ONLY_OR_UNVERIFIED`
- **LCWIP Documents:** *Kidlington LCWIP* (**January 2022**, `0029-Kidlington-LCWIP-pdf.pdf`, 88 pp.) and *Abingdon LCWIP* (**January 2023**, `0030-Abingdon-LCWIP-pdf.pdf`, 85 pp.).

16. **`OXF-01` — Kidlington Roundabout & A4260 Oxford Road / Bicester Road: `VERIFIED_BUILT`**
    - *Verbatim PCT Quote (`0029`, pp. 25–26):* `"Figure 13 show the key cycle routes assuming the 'Go Dutch' scenario. It can be seen that Oxford Road, Banbury Road and Bicester Road represent the route sections with the greatest use."` (Table 10 quantifies full health/YLL/CO₂e benefits across Baseline 6%, Gov Target 10%, Go Dutch 23%, and E-Bikes 28%).
    - *Construction Evidence:* Completed and opened **August 2024** (construction Jan–Aug 2024) at **£4.9 million** (Housing & Growth Deal + S106, completing the North Oxford Corridor programme): two-way circulating cycle track around Kidlington Roundabout, 3.5 m shared-use paths, signal-controlled parallel crossings on Oxford Rd, Bicester Rd & Frieze Way, and 30 mph speed reduction ([Oxfordshire CC News](https://news.oxfordshire.gov.uk/north-oxford-travel-improvements-complete/); [Oxford Mail](https://www.oxfordmail.co.uk/news/24495845.new-bus-lanes-lower-speed-limit-kidlington-roundabout/)). Monitored via Oxfordshire's real-time VivaCity/ACC network ([Oxfordshire Real-Time Tracker](https://news.oxfordshire.gov.uk/new-experimental-website-launched-to-track-journeys-in-oxfordshire-in-real-time/)).

17. **`OXF-02` — Abingdon Ock Street (A415) & Drayton Road (B4017): `PLANNED_ONLY_OR_UNVERIFIED`**
    - *Verbatim PCT Quote (`0030`, p. 23):* `"The Rapid Cycleway Prioritisation Tool... highlights Ock Street in Abingdon as a 'top ranked new cycleway' based on projected cycling flows from the PCT... The results for Abingdon from this tool... have already been used to help secure funding through the DfT's Active Travel Fund Tranche 3 for feasibility and preliminary design."`
    - *Why This Non-Build Matters:* This is an exceptionally clear **documentary causal chain** from PCT -> Rapid Cycleway Prioritisation Tool -> DfT ATF Tranche 3 funding award, while also candidly demonstrating **real-world delivery friction**: narrow historic road widths and conservation area constraints have kept full carriageway segregation along Ock Street and Drayton Road in the unfunded capital pipeline ([Let's Talk Oxfordshire](https://letstalk.oxfordshire.gov.uk/15268/widgets/44131/documents/32983)).

---

### 4.7 Cheshire East Council — 1 `VERIFIED_BUILT`
- **LCWIP Document:** *LCWIP: Congleton, Macclesfield and Wilmslow* (**February 2021**, `0035-Local-Cycling-and-Walking-Infrastructure.pdf`, 135 pp.).
- **Substantive PCT Integration:** Table 3-2 (p. 9 / PDF p. 15) uses PCT Government Target to project **+177% cycle commuting growth in Wilmslow** (+119% Macclesfield, +116% Congleton); Section 3.9 (p. 20 / PDF p. 26) and Appendix B (p. 64 / PDF p. 96) apply Baseline, Government Target, and Go Dutch desire lines to specify **Route W1 (Wilmslow town centre to Handforth via Manchester Road, PDF p. 73)**.

18. **`CHE-01` — Wilmslow Manchester Road Active Travel Scheme Phase 1 (Route W1): `VERIFIED_BUILT`**
    - *Construction Evidence:* **Phase 1 (Northern Section, ~1.2 km of 2.4 km corridor)** completed **March 2026** (Phase 2 commenced October 2026): LTN 1/20 segregated two-way cycleway, Stanneylands junction signalised pedestrian/cyclist crossings, floating bus stop islands, and 40->30 mph speed limit reduction. Funded directly by Active Travel England: **£1,297,882 (ATF4, 2023) + £673,786 (ATF4 Extension, 2024) = £1,971,668** ([Cheshire East Press Release](https://www.cheshireeast.gov.uk/council_and_democracy/council_information/media_hub/media_releases/safer-walking-and-cycling-route-takes-shape-as-first-phase-of-works-completes.aspx); [Cheshire East Active Travel](https://www.cheshireeast.gov.uk/highways_and_roads/cycling_in_cheshire_east/active-travel-in-cheshire-east.aspx)). *(Note: Congleton Route C1 Park Lane/Ayrshire Way toucan crossing also completed Spring 2025.)*

---

### 4.8 Liverpool City Region Combined Authority (LCRCA) — 2 `VERIFIED_BUILT`
- **LCWIP Document:** *Liverpool City Region Combined Authority LCWIP* (**January 2020** PDF creation / uploaded 2023; `0001-LCR-LCWIP-Final-pdf.pdf`, 44 pp.).
- **Substantive PCT Integration:** Section 2.2.2 (p. 16) uses **PCT Government Target & Go Dutch** alongside local cordon counts to define 31 strategic corridors (p. 22) and prioritise Phase 1 corridors (p. 34), explicitly naming *Leasowe–Seacombe Ferry Terminal (3.7 km)* and *Runcorn Links*.

19. **`LCR-01` — Fender Lane Cycleway (Leasowe–Seacombe Corridor, Wirral): `VERIFIED_BUILT`**
    - *Construction Evidence:* Opened **June 2022** (~1.2 km dual carriageway lane reallocation creating segregated cycle lanes between Moreton/Leasowe and Bidston, LCR Route 9) at an initial capital cost of **£204,500** (DfT EATF/ATF) ([Wirral Council Committee Report](https://democracy.wirral.gov.uk/documents/s50131174/Committe%20report%20-%20Fender%20Lane.pdf); [Birkenhead News](https://www.birkenhead.news/fender-lane-cycle-route-is-miles-better-for-active-travel/)). Tracked via Wirral committee reviews and the [LCR Walking & Cycling Index](https://www.walkwheelcycletrust.org.uk/the-walking-and-cycling-index/liverpool-city-region-walking-and-cycling-index/).

20. **`LCR-02` — Silver Jubilee Bridge Separated Cycleway (Runcorn Links, Halton): `VERIFIED_BUILT`**
    - *Construction Evidence:* Reopened **February 2021** with dedicated, physically separated cycle and footway tracks across the **0.48 km** River Mersey span (reallocated from former 4-lane highway carriageway after Mersey Gateway opened) within a >£40m DfT/LCRCA structural refurbishment ([LCRCA News](https://www.liverpoolcityregion-ca.gov.uk/news/halton-on-track-for-new-liverpool-city-region-cycle-route); [Balfour Beatty](https://www.balfourbeatty.com/what-we-do/projects/silver-jubilee-bridge-runcorn/)).

---

### 4.9 East Sussex County Council — 1 `VERIFIED_BUILT`
- **LCWIP Document:** *‘Get Cycling & Walking’ — East Sussex LCWIP Part 2* (**September 2020**, `0206-cycling-walking-infrastructure-plan.pdf`, 106 pp.).
- **Substantive PCT Integration:** Applies **PCT ‘Go Dutch Fast Routes’** (Commuting & Schools scenarios) to Eastbourne/Polegate/Hailsham (p. 36: >1,000 cyclists/day on A2290 & A259) and Lewes (p. 31), coupled with AMAT BCR appraisal (Table 25, pp. 93–94).

21. **`ESX-01` — Eastbourne Town Centre Phase 2a & 2b (Station–Terminus Road–Seafront): `VERIFIED_BUILT`**
    - *Construction Evidence:* Prioritised in Table 24–25 (pp. 91, 93; BCR 1.94–2.05). Completed **January–October 2026** (**£6.055m** Phase 2a via Local Growth Fund, Active Travel England & ESCC + Levelling Up Fund Phase 2b) ([East Sussex Highways](https://live.eastsussexhighways.com/highway-schemes/eastbourne-town-centre-phase-2); [Phase 2a FAQ](https://live.eastsussexhighways.com/downloads/file/289/eastbourne-phase-2a-faq-s)). *(Transparency note: primarily a town-centre pedestrianisation and public realm scheme, where local cycle campaigners noted cycle-access compromises. Separately, National Highways opened the complementary 14.5 km, £12m segregated A27 Lewes–Polegate cycleway in late 2022/early 2023 along the corridor referenced on p. 34.)*

---

### 4.10 Reading Borough Council — 1 `VERIFIED_BUILT`
- **LCWIP Document:** *Reading Local Cycling & Walking Infrastructure Plan 2020–30* (**March 2020**, `0071-Local-Cycling-and-Walking-Infrastructure.pdf`, 41 pp.).
- **Substantive PCT Integration:** Section 5.15 (p. 28) explicitly prioritises cycling infrastructure using `"Walking and cycling flows from Readings Annual Monitoring Surveys around the Town Centre and the Propensity to Cycle Tool – categorised by flows."` *(Methodological caveat: Figure 5.1 p. 25 maps the South Reading Strategic corridor along Shinfield Road, while the individual route schedule sits in external Appendix G not bundled into `0071`.)*

22. **`RDG-01` — Shinfield Road Active Travel Cycleway (B3270): `VERIFIED_BUILT`**
    - *Construction Evidence:* **~2.4 km** segregated cycle lanes on both sides of Shinfield Road (Christchurch Green to Shinfield Rise), early-release cycle signals, and footway widening, funded at **£1.179 million** (DfT ATF Tranche 2); construction began late 2022 with main sections opening in **2023** and finishing/drainage snagging completed by **2025** ([Reading BC News](https://www.reading.gov.uk/news/first-sections-of-cycling-and-walking-improvements-on-shinfield-road-nearing-completion/); [Scheme Page](https://www.reading.gov.uk/vehicles-roads-and-transport/transport-strategy/reading-transport-strategy-2040/walking-and-cycling/schemes-and-initiatives/shinfield-road-active-travel-improvements/)).

---

### 4.11 Plymouth, Cumberland (Workington) & Durham (Shildon) — Funded / Pipeline Comparisons
To avoid cherry-picking only built successes, we retained three additional regions whose LCWIPs exhibit explicit quantitative PCT integration but where full-corridor completion is still in progress or pending:

23. **`PLY-01` — Plymouth St Budeaux to Devonport Dockyard (Cycle Route 4, A3064 Wolseley Rd): `UNDER_CONSTRUCTION_OR_FUNDED`**  
    - *LCWIP (`0148`, 2021, pp. 11, 15, 28):* Loads top-30 PCT Government Target straight-line routes into an 8-factor spatial MCA. Backed by **£1.0m–£3.6m** TCF funding for 3.2 km shared-use path along Wolseley Rd; St Budeaux Interchange started Feb 2024 ([Plymouth CC](https://www.plymouth.gov.uk/news/whopping-windfall-walkers-cyclists-and-greener-travel)). Marked conservatively as `UNDER_CONSTRUCTION_OR_FUNDED` pending explicit full-corridor completion confirmation.

24. **`CUM-01` — Workington to Seaton & NCN72 North (Cumberland): `PLANNED_ONLY_OR_UNVERIFIED`**  
    - *LCWIP (`0008`, July 2022, pp. 8, 36–37 / PDF pp. 12, 40–41):* Explicitly notes Calva Brow / Workington Rd / Seaton Rd `"appears to be the most popular route in all current and future scenarios in the Propensity to Cycle Tool (PCT)"` and uses PCT Government Target Near Market in Table 5.1 scoring. Programmed for 2026/27 priority block / Town Deal pipeline ([Cumberland LCWIP](https://www.cumberland.gov.uk/sites/default/files/2025-04/workington_lcwip_document.pdf)).

25. **`DUR-01` — Shildon Priority Routes (Durham): `PLANNED_ONLY_OR_UNVERIFIED`**  
    - *LCWIP (`0014`, Sept 2022, pp. 10, 18–19, PDF pp. 17, 35–36):* Assigns **7% weighting** to PCT Government Target Near Market in Durham's prioritisation matrix. Remains in DCC's active travel pipeline ([Durham CC](https://www.durham.gov.uk/activetravel)). *(Quality audit note: PDF Appendix p. 36 contains a WSP copy-paste artefact naming Seaham's "Dalton Park" inside the Shildon table—illustrating why direct PDF inspection is vital.)*

---

## 5. REF 2029 Boundary Audit (Post-August 2020 Impact Eligibility)

For **REF 2029**, impact evidence must demonstrate *new* reach and significance occurring **after 31 July 2020** (avoiding double-counting with the REF 2021 assessment window). All **18 `VERIFIED_BUILT`** schemes in this dataset were physically completed and opened **between February 2021 and October 2026**:

| Delivery Year | Verified Built Schemes Opened (All Post-Aug 2020) | Count |
| :--- | :--- | :---: |
| **2021** | `LCR-02` Silver Jubilee Bridge (Feb 2021); `WYCA-01` Leeds Clay Pit Lane (Jun 2021) | **2** |
| **2022** | `D2N2-03` Bennerley Viaduct (Jan 2022); `PCC-01` Portsmouth Eastern Rd Ph.1 (Feb 2022); `WMCA-04` Solihull Blossomfield Rd initial (early 2022); `LCR-01` Wirral Fender Lane (Jun 2022); `WMCA-03` Birmingham A34 Perry Barr (Jul 2022) | **5** |
| **2023** | `WSX-01` West Sussex A24 Worthing–Findon (2023); `RDG-01` Reading Shinfield Rd main sections (2023–2025) | **2** |
| **2024** | `PCC-02` Portsmouth Goldsmith Ave / East–West (Apr 2024); `D2N2-04` A612 Colwick Loop Rd (Aug 2024); `OXF-01` Kidlington Roundabout A4260 (Aug 2024); `D2N2-02` Nottingham Broadmarsh/Canal St (2022–2024) | **4** |
| **2025** | `WMCA-02` Coventry Coundon Park–Keresley Ext. (mid-2025); `D2N2-02` Nottingham Maid Marian Way (Jul–Sep 2025) | **2** |
| **2026** | `CHE-01` Wilmslow Manchester Rd Ph.1 (Mar 2026); `D2N2-01` Nottingham Waterside Bridge (Jun 2026); `WMCA-01` Coventry Binley Cycleway final section (mid-2026); `WMCA-04` Blossomfield Rd permanent kerbs (started Jul 2026); `ESX-01` Eastbourne Town Centre Ph.2 (Jan–Oct 2026) | **4** *(+1 upgrade)* |

*(Note: `WMCA-01` and `D2N2-02` span multi-year phased completions; total unique `VERIFIED_BUILT` schemes = **18**, all 100% post-August 2020.)*

---

## 6. Post-Build Evaluation Readiness & Causal Research Roadmap

To move beyond descriptive reporting and test empirically **whether PCT-prioritised infrastructure actually delivers the mode shift predicted by PCT scenarios**, our audit identifies **Tier 1 Natural Experiments** ready for immediate quantitative post-build evaluation combining **Controlled Interrupted Time Series (CITS) / Difference-in-Differences (DiD)** on counter telemetry with **OpenStreetMap `ohsome` historical geometry diffs** (2018 vs. 2026):

### Tier 1 — Immediate High-Rigour Evaluation Candidates (Continuous Counters + Strong LTN 1/20 Build)
1. **Coventry Binley Cycleway (`WMCA-01`)** — **Best single UK case study.** Explicit PCT forecast (+5.5% mode shift), 6.0 km kerb-segregated build (2022–2026), VivaCity AI sensors + `wmcycledata.com` open counters, +125% early observed increase. Enables direct validation of *observed vs. PCT-predicted* daily flows along A428.
2. **Solihull B4102 Blossomfield Road (`WMCA-04`)** — Unique **two-step dose-response natural experiment**: light segregation (2022, ~+41% uplift) upgraded to full permanent concrete kerbing (July 2026), with Solihull/WMCA sensor telemetry (`wmcycledata.com`).
3. **Leeds Clay Pit Lane / North-East Corridor (`WYCA-01`)** — Opened June 2021 with **publicly downloadable open ACC time series** on Data Mill North (`leedsdata.co.uk`) and explicit PCT Go Dutch (732–878 cyclists/day) + CyIPT predictions in the 2019 LCWIP.
4. **Nottingham Waterside Bridge & Broadmarsh/Maid Marian Way (`D2N2-01`, `D2N2-02`)** — Brand-new June 2026 River Trent active travel bridge (£18m) plus 2022–2025 city-centre segregated tracks, instrumented by Nottingham's **40+ VivaCity AI optical sensors** and directly tied to PCT Government Target & E-Bikes BCR modelling.
5. **Oxfordshire Kidlington Roundabout / A4260 (`OXF-01`)** — Opened August 2024 (£4.9m), directly named as the #1 PCT Go Dutch / E-Bike corridor in Kidlington's 2022 LCWIP, instrumented by Oxfordshire's real-time VivaCity/ACC network.
6. **Portsmouth Eastern Road & Goldsmith Avenue (`PCC-01`, `PCC-02`)** — Long-running Portsmouth permanent ACCs bracketing February 2022 and April 2024 completions on corridors quantitatively ranked via PCT Government Target (Equality).
7. **Cheshire East Wilmslow Manchester Road (`CHE-01`)** — Phase 1 completed March 2026 (£1.97m ATE ATF4/4E), directly tied to PCT's +177% Wilmslow growth projection; subject to mandatory Active Travel England post-build monitoring.

### Methodological Lessons for Causal Attribution
- **Delivery lag is 3–7 years:** Early LCWIPs (2018–2021: WMCA, Leeds, Portsmouth, LCR, West Sussex, Reading, D2N2, Cheshire East) account for **17 of the 18** verified built schemes, whereas 2022–2023 LCWIPs (Abingdon, Workington, Shildon) are mostly still in feasibility or pre-construction—confirming that post-build evaluation must focus on the **2018–2022 LCWIP cohort**.
- **PCT acts as a funding catalyst, not a guarantee of buildability:** As Abingdon's Ock Street (`OXF-02`) demonstrates, PCT and the PCT-derived Rapid Cycleway Prioritisation Tool demonstrably helped unlock DfT Active Travel Fund Tranche 3 feasibility funding, yet historic carriageway widths and political/conservation constraints can still delay capital construction. Including both `VERIFIED_BUILT` and stalled corridors in future research avoids survivor bias and allows rigorous study of **implementation attrition** between PCT prioritisation and LTN 1/20 delivery.
