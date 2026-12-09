"""Deterministic, transparent regex & keyword scanner for PCT, broader transport tools, and scheme signals.

IMPORTANT: Unlike the legacy pipeline, this scanner NEVER skips LLM extraction.
Instead it provides:
  1. Page-level signal anchors for smart chunking of ultra-long documents (>85k tokens).
  2. Deterministic mention counts & cross-checks to flag LLM/regex disagreements (e.g. Primary Care Trust false positives or missed PCT references).
  3. Comprehensive 45+ transport planning tool & dataset detection across the entire corpus.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List, Tuple


PAGE_SPLIT_RE = re.compile(r"<!--\s*PAGE\s+(\d+)\s*-->")

PCT_PATTERNS: Dict[str, re.Pattern] = {
    "propensity_to_cycle_tool": re.compile(r"\bpropensity\s+to\s+cycle(?:\s+tool)?\b", re.IGNORECASE),
    "pct_acronym": re.compile(r"\bPCT\b"),
    "pct_bike_url": re.compile(r"pct\.bike", re.IGNORECASE),
    "pct_go_dutch": re.compile(r"\bgo\s+dutch\b", re.IGNORECASE),
    "pct_ebike_scenario": re.compile(r"\be-?bikes?\s+scenario\b", re.IGNORECASE),
    "pct_gov_target": re.compile(r"\bgovernment\s+target\s+(?:scenario|cycling)\b", re.IGNORECASE),
    "pct_go_cambridge": re.compile(r"\bgo\s+cambridge\b", re.IGNORECASE),
}

PCT_FALSE_POSITIVE_RE = re.compile(
    r"\b(?:primary\s+care\s+trust|patent\s+cooperation\s+treaty|nhs\s+pct)\b",
    re.IGNORECASE,
)

# Canonical tool/dataset regex dictionary for England LCWIPs
TOOL_PATTERNS: Dict[str, Tuple[str, re.Pattern]] = {
    # Open active travel tools
    "CycleStreets": ("open_active_travel_tool", re.compile(r"\bcyclestreets\b", re.IGNORECASE)),
    "CyIPT": ("open_active_travel_tool", re.compile(r"\b(?:cyipt|cycling\s+infrastructure\s+prioritisation\s+toolkit)\b", re.IGNORECASE)),
    "Network Planning Tool (NPT)": ("open_active_travel_tool", re.compile(r"\bnetwork\s+planning\s+tool\b", re.IGNORECASE)),
    "OpenStreetMap": ("gis_or_spatial_network", re.compile(r"\b(?:openstreetmap|\bOSM\b)\b")),
    "QGIS": ("gis_or_spatial_network", re.compile(r"\bQGIS\b", re.IGNORECASE)),
    "ArcGIS": ("gis_or_spatial_network", re.compile(r"\bArcGIS\b", re.IGNORECASE)),
    "Space Syntax": ("gis_or_spatial_network", re.compile(r"\bspace\s+syntax\b", re.IGNORECASE)),
    "sDNA": ("gis_or_spatial_network", re.compile(r"\bsDNA\b")),
    "Streetmix": ("design_or_audit_tool", re.compile(r"\bstreetmix\b", re.IGNORECASE)),
    # DfT / ATE official tools & guidance
    "AMAT (Active Mode Assessment Tool)": ("dft_or_ate_official_tool", re.compile(r"\b(?:AMAT|active\s+mode\s+assessment\s+tool)\b", re.IGNORECASE)),
    "ATE Route Check Tool": ("dft_or_ate_official_tool", re.compile(r"\b(?:route\s+check\s+tool|active\s+travel\s+england\s+route\s+check)\b", re.IGNORECASE)),
    "Junction Assessment Tool (JAT)": ("dft_or_ate_official_tool", re.compile(r"\b(?:junction\s+assessment\s+tool|\bJAT\b)\b")),
    "WRAT (Walking Route Audit Tool)": ("dft_or_ate_official_tool", re.compile(r"\b(?:WRAT|walking\s+route\s+audit\s+tool)\b", re.IGNORECASE)),
    "CLoS (Cycling Level of Service)": ("design_or_audit_tool", re.compile(r"\b(?:CLoS|cycling\s+level\s+of\s+service)\b", re.IGNORECASE)),
    "LTN 1/20": ("dft_or_ate_official_tool", re.compile(r"\bLTN\s*1\s*/\s*20\b", re.IGNORECASE)),
    "DfT LCWIP Technical Guidance": ("dft_or_ate_official_tool", re.compile(r"\bLCWIP\s+(?:technical\s+)?guidance\b", re.IGNORECASE)),
    "TAG / WebTAG": ("dft_or_ate_official_tool", re.compile(r"\b(?:WebTAG|TAG\s+unit|transport\s+analysis\s+guidance)\b", re.IGNORECASE)),
    "WCHAR": ("design_or_audit_tool", re.compile(r"\b(?:WCHAR|walking,?\s+cycling\s+and\s+horse[\s-]riding)\b", re.IGNORECASE)),
    "Healthy Streets": ("design_or_audit_tool", re.compile(r"\bhealthy\s+streets\b", re.IGNORECASE)),
    "PERS (Pedestrian Environment Review System)": ("design_or_audit_tool", re.compile(r"\b(?:pedestrian\s+environment\s+review\s+system|\bPERS\b)\b")),
    "HEAT (WHO Health Economic Assessment Tool)": ("dft_or_ate_official_tool", re.compile(r"\b(?:health\s+economic\s+assessment\s+tool|WHO\s+HEAT)\b", re.IGNORECASE)),
    "Mesh Density Tool": ("design_or_audit_tool", re.compile(r"\bmesh\s+density\b", re.IGNORECASE)),
    # Commercial / consultancy tools
    "TRACC": ("commercial_transport_model", re.compile(r"\bTRACC\b")),
    "PTV VISUM/VISSIM": ("commercial_transport_model", re.compile(r"\b(?:VISUM|VISSIM)\b", re.IGNORECASE)),
    "SATURN": ("commercial_transport_model", re.compile(r"\bSATURN\b")),
    "Cadence (City Science)": ("consultancy_bespoke_tool", re.compile(r"\b(?:cadence\s+360|city\s+science\s+cadence|city\s+science)\b", re.IGNORECASE)),
    "Commonplace": ("crowdsourced_or_sensor_data", re.compile(r"\bcommonplace\b", re.IGNORECASE)),
    "Sustrans Network Assessment": ("consultancy_bespoke_tool", re.compile(r"\bsustrans\b", re.IGNORECASE)),
    # Data sources
    "Strava Metro": ("crowdsourced_or_sensor_data", re.compile(r"\bstrava(?:\s+metro)?\b", re.IGNORECASE)),
    "Vivacity Labs Sensors": ("crowdsourced_or_sensor_data", re.compile(r"\bvivacity\b", re.IGNORECASE)),
    "Eco-Counter / Automatic Cycle Counters": ("crowdsourced_or_sensor_data", re.compile(r"\b(?:eco[\s-]counter|automatic\s+cycle\s+counter|\bACC\b)\b", re.IGNORECASE)),
    "Census 2011": ("census_or_national_dataset", re.compile(r"\b2011\s+census|census\s+2011\b", re.IGNORECASE)),
    "Census 2021": ("census_or_national_dataset", re.compile(r"\b2021\s+census|census\s+2021\b", re.IGNORECASE)),
    "STATS19 Collision Data": ("census_or_national_dataset", re.compile(r"\bSTATS\s*19\b", re.IGNORECASE)),
    "National Travel Survey (NTS)": ("census_or_national_dataset", re.compile(r"\bnational\s+travel\s+survey\b", re.IGNORECASE)),
    "Active Lives Survey": ("census_or_national_dataset", re.compile(r"\bactive\s+lives\s+survey\b", re.IGNORECASE)),
    "Index of Multiple Deprivation (IMD)": ("census_or_national_dataset", re.compile(r"\b(?:index\s+of\s+multiple\s+deprivation|\bIMD\b)\b")),
    "Mobile Network Data": ("crowdsourced_or_sensor_data", re.compile(r"\bmobile\s+network\s+data\b", re.IGNORECASE)),
    "OS MasterMap": ("gis_or_spatial_network", re.compile(r"\b(?:OS\s+MasterMap|Ordnance\s+Survey\s+MasterMap)\b", re.IGNORECASE)),
    "DFT Traffic Counts": ("census_or_national_dataset", re.compile(r"\bDfT\s+(?:traffic\s+)?counts?\b", re.IGNORECASE)),
}

PRIORITISATION_RE = re.compile(
    r"\b(?:prioritis(?:ation|ed|ing)|multi[\s-]criteria|scoring\s+matrix|short[\s-]term\s+priorit|phase\s*1|corridor\s+(?:ranking|score|priorit)|cost\s+estimate|£\s*\d+(?:\.\d+)?\s*(?:m|million|k))\b",
    re.IGNORECASE,
)


def split_pages(markdown_text: str) -> List[Tuple[int, str]]:
    """Split page-anchored markdown (`<!-- PAGE N -->`) into (page_num, text) pairs."""
    matches = list(PAGE_SPLIT_RE.finditer(markdown_text))
    if not matches:
        return [(1, markdown_text)]
    pages: List[Tuple[int, str]] = []
    for idx, m in enumerate(matches):
        page_num = int(m.group(1))
        start = m.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(markdown_text)
        pages.append((page_num, markdown_text[start:end].strip()))
    return pages


def scan_document_signals(markdown_text: str) -> dict:
    """Scan full parsed markdown and return transparent deterministic counts & page anchors."""
    pages = split_pages(markdown_text)
    pct_counts: Dict[str, int] = {k: 0 for k in PCT_PATTERNS}
    pct_pages: List[int] = []
    pct_false_positive_hits = 0

    tool_counts: Dict[str, int] = {}
    tool_pages: Dict[str, List[int]] = {}
    prioritisation_pages: List[int] = []

    for page_num, ptext in pages:
        page_has_pct = False
        for key, pat in PCT_PATTERNS.items():
            hits = len(pat.findall(ptext))
            if hits:
                pct_counts[key] += hits
                if key in ("propensity_to_cycle_tool", "pct_acronym", "pct_bike_url"):
                    page_has_pct = True
        if page_has_pct:
            pct_pages.append(page_num)
        pct_false_positive_hits += len(PCT_FALSE_POSITIVE_RE.findall(ptext))

        for tname, (_cat, tpat) in TOOL_PATTERNS.items():
            thits = len(tpat.findall(ptext))
            if thits:
                tool_counts[tname] = tool_counts.get(tname, 0) + thits
                tool_pages.setdefault(tname, []).append(page_num)

        if PRIORITISATION_RE.search(ptext):
            prioritisation_pages.append(page_num)

    explicit_pct_total = (
        pct_counts["propensity_to_cycle_tool"]
        + pct_counts["pct_acronym"]
        + pct_counts["pct_bike_url"]
    )

    return {
        "n_pages_scanned": len(pages),
        "total_chars": len(markdown_text),
        "pct_counts": pct_counts,
        "explicit_pct_total": explicit_pct_total,
        "pct_false_positive_hits": pct_false_positive_hits,
        "pct_pages": pct_pages,
        "tool_counts": tool_counts,
        "tool_pages": tool_pages,
        "prioritisation_pages": prioritisation_pages,
    }


def verify_quote_in_text(quote: str, full_text: str) -> dict:
    """Verify whether a claimed verbatim quote matches the parsed document text."""
    if not quote or not full_text:
        return {"verified": False, "match_type": "empty"}

    def norm(s: str) -> str:
        s = re.sub(r"<!--\s*PAGE\s+\d+\s*-->", " ", s)
        s = re.sub(r"[\s\-\u00ad\u2010-\u2015]+", " ", s)
        s = re.sub(r"[^\w\s]", "", s)
        return s.lower().strip()

    if quote.strip() in full_text:
        return {"verified": True, "match_type": "exact"}

    nq = norm(quote)
    nt = norm(full_text)
    if len(nq) >= 15 and nq in nt:
        return {"verified": True, "match_type": "normalized_substring"}

    # Check 6-word sliding anchor overlap for minor OCR/markdown formatting differences
    words = nq.split()
    if len(words) >= 8:
        chunks = [" ".join(words[i : i + 6]) for i in range(0, len(words) - 5, 2)]
        hits = sum(1 for c in chunks if c in nt)
        ratio = hits / max(len(chunks), 1)
        if ratio >= 0.6:
            return {"verified": True, "match_type": f"fuzzy_ngram_{ratio:.2f}"}
        return {"verified": False, "match_type": f"unverified_ngram_{ratio:.2f}"}

    return {"verified": False, "match_type": "unverified"}
