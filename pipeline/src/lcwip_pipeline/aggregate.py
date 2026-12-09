"""Canonical English LTA reconciliation, funding join, tool ecosystem & corridor exports, and legacy diff."""

from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Optional

import pandas as pd

from .store import PipelineStore

# Canonical tool name normalization map so LLM variants aggregate cleanly
TOOL_CANONICAL_PATTERNS: list[tuple[re.Pattern, str, str]] = [
    (re.compile(r"\bcyclestreets\b", re.I), "CycleStreets", "open_active_travel_tool"),
    (re.compile(r"\b(?:cyipt|cycling infrastructure prioritisation)\b", re.I), "CyIPT", "open_active_travel_tool"),
    (re.compile(r"\b(?:network planning tool|\bNPT\b)\b", re.I), "Network Planning Tool (NPT)", "open_active_travel_tool"),
    (re.compile(r"\b(?:AMAT|active mode assessment tool)\b", re.I), "AMAT (Active Mode Assessment Tool)", "dft_or_ate_official_tool"),
    (re.compile(r"\b(?:route check tool|ATE route check)\b", re.I), "ATE Route Check Tool", "dft_or_ate_official_tool"),
    (re.compile(r"\b(?:junction assessment tool|\bJAT\b)\b", re.I), "Junction Assessment Tool (JAT)", "dft_or_ate_official_tool"),
    (re.compile(r"\b(?:WRAT|walking route audit tool)\b", re.I), "WRAT (Walking Route Audit Tool)", "dft_or_ate_official_tool"),
    (re.compile(r"\b(?:CLoS|cycling level of service)\b", re.I), "CLoS (Cycling Level of Service)", "design_or_audit_tool"),
    (re.compile(r"\b(?:LTN\s*1\s*/\s*20|local\s+transport\s+note\s*1\s*/\s*20)\b", re.I), "LTN 1/20", "dft_or_ate_official_tool"),
    (re.compile(r"\b(?:route\s+selection\s+tool|\bRST\b)\b", re.I), "Route Selection Tool (RST)", "dft_or_ate_official_tool"),
    (re.compile(r"\b(?:WebTAG|TAG\b|transport analysis guidance)\b", re.I), "DfT TAG / WebTAG", "dft_or_ate_official_tool"),
    (re.compile(r"\bWCHAR\b|walking,?\s+cycling\s+and\s+horse", re.I), "WCHAR", "design_or_audit_tool"),
    (re.compile(r"\bhealthy\s+streets\b", re.I), "Healthy Streets", "design_or_audit_tool"),
    (re.compile(r"\b(?:PERS\b|pedestrian environment review)\b", re.I), "PERS", "design_or_audit_tool"),
    (re.compile(r"\b(?:WHO\s+HEAT|health economic assessment tool)\b", re.I), "WHO HEAT", "dft_or_ate_official_tool"),
    (re.compile(r"\bmesh\s+density\b", re.I), "Mesh Density", "design_or_audit_tool"),
    (re.compile(r"\bstrava(?:\s+metro)?\b", re.I), "Strava Metro", "crowdsourced_or_sensor_data"),
    (re.compile(r"\bvivacity\b", re.I), "Vivacity Sensors", "crowdsourced_or_sensor_data"),
    (re.compile(r"\b(?:eco[\s-]counter|automatic cycle counter)\b", re.I), "Automatic Cycle Counters", "crowdsourced_or_sensor_data"),
    (re.compile(r"\bcommonplace\b", re.I), "Commonplace", "crowdsourced_or_sensor_data"),
    (re.compile(r"\b(?:space\s+syntax)\b", re.I), "Space Syntax", "gis_or_spatial_network"),
    (re.compile(r"\bsDNA\b"), "sDNA", "gis_or_spatial_network"),
    (re.compile(r"\bTRACC\b"), "TRACC", "commercial_transport_model"),
    (re.compile(r"\b(?:VISUM|VISSIM)\b", re.I), "PTV VISUM/VISSIM", "commercial_transport_model"),
    (re.compile(r"\bSATURN\b"), "SATURN", "commercial_transport_model"),
    (re.compile(r"\bcadence\b", re.I), "Cadence (City Science)", "consultancy_bespoke_tool"),
    (re.compile(r"\b(?:openstreetmap|\bOSM\b)\b"), "OpenStreetMap", "gis_or_spatial_network"),
    (re.compile(r"\bQGIS\b", re.I), "QGIS", "gis_or_spatial_network"),
    (re.compile(r"\bArcGIS\b", re.I), "ArcGIS", "gis_or_spatial_network"),
    (re.compile(r"\bOS\s+MasterMap|Ordnance\s+Survey\b", re.I), "Ordnance Survey / MasterMap", "gis_or_spatial_network"),
    (re.compile(r"\bSTATS\s*19\b", re.I), "STATS19 Collision Data", "census_or_national_dataset"),
    (re.compile(r"\b(?:2011\s+census|census\s+2011)\b", re.I), "Census 2011", "census_or_national_dataset"),
    (re.compile(r"\b(?:2021\s+census|census\s+2021)\b", re.I), "Census 2021", "census_or_national_dataset"),
    (re.compile(r"\b(?:national travel survey|\bNTS\b)\b", re.I), "National Travel Survey", "census_or_national_dataset"),
    (re.compile(r"\bactive lives\b", re.I), "Active Lives Survey", "census_or_national_dataset"),
    (re.compile(r"\b(?:index of multiple deprivation|\bIMD\b)\b", re.I), "Index of Multiple Deprivation (IMD)", "census_or_national_dataset"),
    (re.compile(r"\bmobile network data\b", re.I), "Mobile Network Data", "crowdsourced_or_sensor_data"),
    (re.compile(r"\bLCWIP\s+(?:technical\s+)?guidance\b", re.I), "DfT LCWIP Technical Guidance", "dft_or_ate_official_tool"),
]

# Known English sub-national transport bodies (should NOT be misattributed to a single county!)
SUBNATIONAL_PATTERNS = re.compile(
    r"\b(?:transport for the south east|TfSE|transport for the north|TfN|midlands connect|"
    r"england'?s economic heartland|peninsula transport|western gateway|transport east)\b",
    re.I,
)


def normalize_tool(name: str, fallback_cat: str) -> tuple[str, str]:
    for pat, canon, cat in TOOL_CANONICAL_PATTERNS:
        if pat.search(name):
            return canon, cat
    return name.strip(), fallback_cat


def _norm_key(s: str) -> str:
    s = s.lower().strip()
    s = re.sub(r"\b(?:council|county|borough|city|district|metropolitan|combined|authority|unitary|royal|of|the|and|&)\b", " ", s)
    s = re.sub(r"[^a-z0-9]+", " ", s).strip()
    return s


def build_lta_resolver(repo_root: Path) -> tuple[list[dict], dict[str, str]]:
    """Load all 78 canonical English LTAs (74 from GeoJSON + 4 missing East Midlands/Lincs LTAs) and build alias map."""
    gj_path = repo_root / "data" / "transport_authorities_2026.geojson"
    gj = json.loads(gj_path.read_text(encoding="utf-8"))
    ltas: list[dict] = []
    alias_to_lta: dict[str, str] = {}

    for feat in gj["features"]:
        props = feat["properties"]
        name = props["name"]
        ltas.append(
            {
                "lta_name": name,
                "name_atf": props.get("name_atf"),
                "cdel_per_year_4yr": props.get("cdel_per_year_4yr"),
                "rdel_per_year_3yr": props.get("rdel_per_year_3yr"),
                "total_over_4yr": props.get("total_over_4yr"),
            }
        )
        candidates = [name, props.get("name_atf") or ""]
        for lad in props.get("lad_lookup") or []:
            if lad.get("lad_name"):
                candidates.append(lad["lad_name"])
            for prev in lad.get("previous_names") or []:
                candidates.append(prev)

        for cand in candidates:
            if not cand:
                continue
            k = _norm_key(cand)
            if k and len(k) >= 3:
                alias_to_lta.setdefault(k, name)
            alias_to_lta.setdefault(cand.lower().strip(), name)

    # Add the 4 real English LTAs omitted from transport_authorities_2026.geojson (bringing total to 78)
    missing_4 = {
        "Leicester": ["Leicester", "Leicester City", "Leicester City Council"],
        "Leicestershire": [
            "Leicestershire", "Leicestershire County Council", "Blaby", "Charnwood",
            "Loughborough", "Harborough", "Hinckley and Bosworth", "Melton",
            "North West Leicestershire", "NWLDC", "Oadby and Wigston",
        ],
        "Rutland": ["Rutland", "Rutland County Council"],
        "Lincolnshire": [
            "Lincolnshire", "Lincolnshire County Council", "Lincoln", "Boston",
            "East Lindsey", "North Kesteven", "South Holland", "South Kesteven", "West Lindsey",
        ],
    }
    lad_alloc_path = repo_root / "data" / "lad_active_travel_allocations.csv"
    lad_alloc = pd.read_csv(lad_alloc_path).set_index("name") if lad_alloc_path.exists() else pd.DataFrame()
    existing_names = {x["lta_name"] for x in ltas}
    for mname, aliases in missing_4.items():
        if mname not in existing_names:
            row_alloc = lad_alloc.loc[mname] if (not lad_alloc.empty and mname in lad_alloc.index) else None
            ltas.append(
                {
                    "lta_name": mname,
                    "name_atf": str(row_alloc["name_atf"]) if row_alloc is not None else mname,
                    "cdel_per_year_4yr": float(row_alloc["cdel_per_year_4yr"]) if row_alloc is not None else None,
                    "rdel_per_year_3yr": float(row_alloc["rdel_per_year_3yr"]) if row_alloc is not None else None,
                    "total_over_4yr": float(row_alloc["total_over_4yr"]) if row_alloc is not None else None,
                }
            )
            for cand in aliases:
                alias_to_lta[_norm_key(cand)] = mname
                alias_to_lta[cand.lower().strip()] = mname

    # Helpful explicit aliases for common shorthand/reorgs
    extra_aliases = {
        "gmca": "Greater Manchester Combined Authority",
        "greater manchester": "Greater Manchester Combined Authority",
        "lcrca": "Liverpool City Region Combined Authority",
        "liverpool city region": "Liverpool City Region Combined Authority",
        "wyca": "West Yorkshire Combined Authority",
        "west yorkshire": "West Yorkshire Combined Authority",
        "syca": "South Yorkshire Combined Authority",
        "south yorkshire": "South Yorkshire Combined Authority",
        "tfwm": "West Midlands Combined Authority",
        "west midlands": "West Midlands Combined Authority",
        "weca": "West of England Combined Authority",
        "west of england": "West of England Combined Authority",
        "cpca": "Cambridgeshire and Peterborough Combined Authority",
        "cambridgeshire peterborough": "Cambridgeshire and Peterborough Combined Authority",
        "greater cambridge": "Cambridgeshire and Peterborough Combined Authority",
        "nemca": "North East Combined Authority",
        "north east": "North East Combined Authority",
        "emcca": "East Midlands Combined Authority",
        "east midlands": "East Midlands Combined Authority",
        "tfl": "Greater London",
        "transport for london": "Greater London",
        "london": "Greater London",
        "bcp": "Bournemouth, Christchurch and Poole",
        "tvca": "Tees Valley Combined Authority",
        "tees valley": "Tees Valley Combined Authority",
        "nycc": "York and North Yorkshire Combined Authority",
        "north yorkshire": "York and North Yorkshire Combined Authority",
        "hull east riding": "Hull and East Yorkshire Combined Authority",
        "east riding": "Hull and East Yorkshire Combined Authority",
        "devon torbay": "Devon and Torbay Combined County Authority",
        "greater lincolnshire": "Greater Lincolnshire Combined County Authority",
        "lancashire": "Lancashire Combined County Authority",
        "cumbria": "Cumberland",
        "carlisle": "Cumberland",
        "workington": "Cumberland",
        "whitehaven": "Cumberland",
        "kendal": "Westmorland and Furness",
        "barrow": "Westmorland and Furness",
        "barrow in furness": "Westmorland and Furness",
        "penrith": "Westmorland and Furness",
        "cambridgeshire": "Cambridgeshire and Peterborough Combined Authority",
        "hull": "Hull and East Yorkshire Combined Authority",
    }
    for k, target in extra_aliases.items():
        # Only register if target is actually in the canonical 74 LTA list
        if any(x["lta_name"] == target for x in ltas):
            alias_to_lta[_norm_key(k)] = target
            alias_to_lta[k] = target

    return ltas, alias_to_lta


def resolve_lta(
    *,
    extracted_ta: Optional[str],
    extracted_las: list[str],
    hint_lta: Optional[str],
    hint_la: Optional[str],
    title: Optional[str],
    alias_to_lta: dict[str, str],
) -> tuple[Optional[str], str]:
    """Return (canonical_lta_name_or_None, resolution_source)."""
    combined_title = f"{extracted_ta or ''} {title or ''}"
    if SUBNATIONAL_PATTERNS.search(combined_title):
        return None, "subnational_transport_body"

    # Special handling for pre-2023 Cumbria County Council LCWIPs split into Cumberland vs Westmorland & Furness
    cumbria_blob = f"{title or ''} {' '.join(extracted_las)} {hint_la or ''}".lower()
    if any(t in cumbria_blob for t in ("kendal", "barrow", "penrith", "windermere", "south lakeland", "eden", "westmorland")):
        return "Westmorland and Furness", "cumbria_reorg:westmorland"
    if any(t in cumbria_blob for t in ("carlisle", "workington", "whitehaven", "allerdale", "copeland", "cumberland")):
        return "Cumberland", "cumbria_reorg:cumberland"

    # Ordered list of candidates to try matching
    probes: list[tuple[str, str]] = []
    if extracted_ta:
        probes.append((extracted_ta, "extracted_ta"))
    for la in extracted_las:
        probes.append((la, "extracted_la"))
    if hint_lta:
        probes.append((hint_lta, "hint_lta"))
    if hint_la:
        probes.append((hint_la, "hint_la"))
    if title:
        probes.append((title, "title_fallback"))

    # Pass A: Exact normalized key match
    for text, src in probes:
        raw_l = text.lower().strip()
        if raw_l in alias_to_lta:
            return alias_to_lta[raw_l], f"{src}:exact"
        nk = _norm_key(text)
        if nk in alias_to_lta:
            return alias_to_lta[nk], f"{src}:norm"

    # Pass B: Longest alias substring match (avoid tiny collisions by requiring len >= 5)
    long_aliases = sorted(
        [(k, v) for k, v in alias_to_lta.items() if len(k) >= 5],
        key=lambda x: len(x[0]),
        reverse=True,
    )
    for text, src in probes:
        nk = f" {_norm_key(text)} "
        for alias_k, target in long_aliases:
            if f" {alias_k} " in nk:
                return target, f"{src}:substr"

    return None, "unmapped"


def run_aggregation(
    repo_root: Path,
    store: PipelineStore,
    model_id: str = "Qwen/Qwen4-35B-A3B",
    schema_version: str = "2026.4-local-basalt",
) -> dict:
    """Aggregate all extractions into analysis-ready CSV/JSON exports + legacy comparison."""
    exports_dir = repo_root / "pipeline" / "data" / "exports"
    exports_dir.mkdir(parents=True, exist_ok=True)

    ltas, alias_to_lta = build_lta_resolver(repo_root)
    lta_df = pd.DataFrame(ltas)

    # Join historical ATF (2020-2025)
    atf_path = repo_root / "data" / "atf_table_aggregated.csv"
    if atf_path.exists():
        atf = pd.read_csv(atf_path)
        atf_cols = [c for c in ["atf24_25", "atf23_24", "atf22_23", "atf21_22", "atf20_21", "atfe20_21"] if c in atf.columns]
        atf["atf_historical_total"] = atf[atf_cols].fillna(0).sum(axis=1)
        lta_df = lta_df.merge(
            atf[["name", "atf_historical_total"] + atf_cols],
            left_on="lta_name",
            right_on="name",
            how="left",
        ).drop(columns=["name"], errors="ignore")

    rows = store.conn.execute(
        """
        SELECT e.*, d.source_origin, d.legacy_idx, d.url, d.raw_path, d.lta_hint, d.local_authority_hint, d.title_hint,
               p.n_pages, p.digital_pages, p.ocr_pages, p.total_chars, p.quality_grade
        FROM extractions e
        JOIN documents d ON e.doc_id = d.doc_id
        LEFT JOIN parses p ON e.doc_id = p.doc_id AND p.parser_engine = 'pymupdf_adaptive'
        WHERE e.model_id = ? AND e.schema_version = ?
        ORDER BY e.doc_id
        """,
        (model_id, schema_version),
    ).fetchall()

    doc_records = []
    tool_records = []
    corridor_records = []
    limitation_records = []

    for r in rows:
        jpath = Path(r["json_path"])
        if not jpath.exists():
            continue
        data = json.loads(jpath.read_text(encoding="utf-8"))
        meta = data["metadata"]
        pt = data["pct_and_tools"]
        corr = data["corridors"]
        qv = data.get("quote_verification") or []
        dsig = data.get("deterministic_signals") or {}
        telem = data.get("telemetry") or {}

        canon_lta, lta_src = resolve_lta(
            extracted_ta=meta.get("transport_authority_name"),
            extracted_las=meta.get("local_authorities_covered") or [],
            hint_lta=r["lta_hint"],
            hint_la=r["local_authority_hint"],
            title=meta.get("report_title") or r["title_hint"],
            alias_to_lta=alias_to_lta,
        )

        # Normalize tools
        seen_canon_tools: set[str] = set()
        for tm in pt.get("other_tools_and_datasets") or []:
            cname, ccat = normalize_tool(tm["tool_name"], tm["category"])
            seen_canon_tools.add(cname)
            tool_records.append(
                {
                    "doc_id": r["doc_id"],
                    "lta_name": canon_lta,
                    "doc_type": meta["doc_type"],
                    "mentions_pct": pt["mentions_pct"],
                    "tool_canonical": cname,
                    "tool_raw": tm["tool_name"],
                    "category": ccat,
                    "role_in_plan": tm["role_in_plan"],
                    "page": tm.get("page"),
                }
            )

        for lim in pt.get("pct_limitations_or_critiques") or []:
            limitation_records.append(
                {
                    "doc_id": r["doc_id"],
                    "lta_name": canon_lta,
                    "report_title": meta.get("report_title"),
                    "publication_year": meta.get("publication_year"),
                    "pct_usage_depth": pt["pct_usage_depth"],
                    "limitation": lim,
                }
            )

        for c in corr.get("priority_corridors") or []:
            corridor_records.append(
                {
                    "doc_id": r["doc_id"],
                    "lta_name": canon_lta,
                    "report_title": meta.get("report_title"),
                    "publication_year": meta.get("publication_year"),
                    "url": r["url"],
                    "corridor_code": c.get("corridor_code"),
                    "corridor_name": c.get("corridor_name"),
                    "settlement": c.get("settlement"),
                    "road_or_endpoints": c.get("road_or_endpoints"),
                    "priority_tier": c.get("priority_tier"),
                    "length_km": c.get("length_km"),
                    "estimated_cost_gbp": c.get("estimated_cost_gbp"),
                    "pct_linked": c.get("pct_linked"),
                    "pct_link_detail": c.get("pct_link_detail"),
                    "delivery_status_in_doc": c.get("delivery_status_in_doc"),
                    "page": c.get("page"),
                }
            )

        q_tot = len(qv)
        q_ver = sum(1 for q in qv if q.get("verified"))
        doc_records.append(
            {
                "doc_id": r["doc_id"],
                "source_origin": r["source_origin"],
                "legacy_idx": r["legacy_idx"],
                "url": r["url"],
                "lta_name": canon_lta,
                "lta_resolution": lta_src,
                "report_title": meta.get("report_title"),
                "doc_type": meta["doc_type"],
                "doc_status": meta.get("doc_status"),
                "publication_year": meta.get("publication_year"),
                "authors_or_consultancies": "; ".join(meta.get("authors_or_consultancies") or []),
                "prepared_in_house": meta.get("prepared_in_house"),
                "is_multipart_package": meta.get("is_multipart_package"),
                "proposed_cycle_network_km": meta.get("proposed_cycle_network_km"),
                "proposed_cycle_routes_count": meta.get("proposed_cycle_routes_count"),
                "total_estimated_cost_gbp": meta.get("total_estimated_cost_gbp"),
                "funding_sources": "; ".join(meta.get("funding_sources_mentioned") or []),
                "n_pages": r["n_pages"],
                "ocr_pages": r["ocr_pages"],
                "total_chars": r["total_chars"],
                "mentions_pct": pt["mentions_pct"],
                "pct_usage_depth": pt["pct_usage_depth"],
                "pct_scenarios_used": "; ".join(pt.get("pct_scenarios_used") or []),
                "pct_layers_used": "; ".join(pt.get("pct_layers_used") or []),
                "pct_roles": "; ".join(pt.get("pct_roles") or []),
                "pct_desire_lines_used": pt.get("pct_desire_lines_used"),
                "pct_in_prioritisation": pt.get("pct_in_prioritisation"),
                "pct_prioritisation_detail": pt.get("pct_prioritisation_detail"),
                "how_pct_was_used": pt.get("how_pct_was_used"),
                "n_pct_limitations": len(pt.get("pct_limitations_or_critiques") or []),
                "n_other_tools": len(seen_canon_tools),
                "other_tools_list": "; ".join(sorted(seen_canon_tools)),
                "custom_tools_developed": pt.get("custom_tools_developed"),
                "n_corridors": len(corr.get("priority_corridors") or []),
                "n_pct_corridors": sum(1 for c in (corr.get("priority_corridors") or []) if c.get("pct_linked")),
                "post_build_eval_mentioned": corr.get("post_build_evaluation_mentioned"),
                "quotes_verified": q_ver,
                "quotes_total": q_tot,
                "regex_pct_hits": dsig.get("explicit_pct_total", 0),
                "disagreement_flags": "; ".join(data.get("disagreement_flags") or []),
                "elapsed_s": telem.get("total_elapsed_s"),
                "prompt_tokens": telem.get("total_prompt_tokens"),
                "cached_tokens": telem.get("total_cached_tokens"),
                "completion_tokens": telem.get("total_completion_tokens"),
            }
        )

    docs_df = pd.DataFrame(doc_records)
    tools_df = pd.DataFrame(tool_records)
    corr_df = pd.DataFrame(corridor_records)
    lim_df = pd.DataFrame(limitation_records)

    docs_df.to_csv(exports_dir / "documents_extracted.csv", index=False)
    tools_df.to_csv(exports_dir / "tools_mentions_long.csv", index=False)
    corr_df.to_csv(exports_dir / "priority_corridors.csv", index=False)
    lim_df.to_csv(exports_dir / "pct_limitations.csv", index=False)

    # Tool ecosystem summary (deduplicated per doc_id + tool_canonical)
    if not tools_df.empty:
        lcwip_tools = (
            tools_df[tools_df["doc_type"].isin(["main_lcwip", "lcwip_technical_appendix", "lcwip_summary_or_consultation"])]
            .drop_duplicates(subset=["doc_id", "tool_canonical"])
        )
        tool_summary = (
            lcwip_tools.groupby(["tool_canonical", "category"], as_index=False)
            .agg(
                n_docs=("doc_id", "nunique"),
                n_ltas=("lta_name", lambda s: s.dropna().nunique()),
                n_docs_with_pct=("mentions_pct", lambda s: int(s.sum())),
            )
            .sort_values(["n_ltas", "n_docs"], ascending=False)
        )
        tool_summary.to_csv(exports_dir / "tools_ecosystem.csv", index=False)
    else:
        tool_summary = pd.DataFrame()

    # Roll up to all 78 canonical English LTAs (supporting multi-LTA joint LCWIPs like Fylde Coast -> Blackpool + Lancashire, WECA -> WECA + North Somerset)
    joint_lta_map = {
        "leg_0137": ["Lancashire", "Blackpool"],
        "leg_0072": ["West of England Combined Authority", "North Somerset"],
        "leg_0079": ["West of England Combined Authority", "North Somerset"],
        "bf_0057_west-of-england-combined": ["West of England Combined Authority", "North Somerset"],
        "bf_0058_west-of-england-combined": ["West of England Combined Authority", "North Somerset"],
    }
    lcwip_types = {"main_lcwip", "lcwip_technical_appendix", "lcwip_summary_or_consultation"}
    lta_stats = []
    for _, lrow in lta_df.iterrows():
        lname = lrow["lta_name"]
        joint_ids = [did for did, targets in joint_lta_map.items() if lname in targets]
        if not docs_df.empty:
            sub_all = docs_df[(docs_df["lta_name"] == lname) | (docs_df["doc_id"].isin(joint_ids))]
        else:
            sub_all = pd.DataFrame()
        sub_lcwip = sub_all[sub_all["doc_type"].isin(lcwip_types)] if not sub_all.empty else pd.DataFrame()
        sub_main = sub_all[sub_all["doc_type"] == "main_lcwip"] if not sub_all.empty else pd.DataFrame()

        # Report BOTH strict LCWIP-family metrics AND all-policy-document metrics (prevents glossy summary brochures from hiding technical strategy/business-case PCT evidence!)
        has_doc = not sub_all.empty
        mentions_pct_all = bool(sub_all["mentions_pct"].any()) if has_doc else None
        mentions_pct_lcwip = bool(sub_lcwip["mentions_pct"].any()) if not sub_lcwip.empty else None
        max_depth_all = int(sub_all["pct_usage_depth"].max()) if has_doc else None
        max_depth_lcwip = int(sub_lcwip["pct_usage_depth"].max()) if not sub_lcwip.empty else None
        pct_prio = bool(sub_all["pct_in_prioritisation"].fillna(False).any()) if has_doc else None

        active = sub_all
        scenarios = sorted(
            {
                s.strip()
                for val in (active["pct_scenarios_used"].dropna() if has_doc else [])
                for s in str(val).split(";")
                if s.strip()
            }
        )
        tools_u = sorted(
            {
                t.strip()
                for val in (active["other_tools_list"].dropna() if has_doc else [])
                for t in str(val).split(";")
                if t.strip()
            }
        )
        years = sorted(active["publication_year"].dropna().astype(int).unique().tolist()) if has_doc else []

        lta_stats.append(
            {
                **lrow.to_dict(),
                "n_docs_total": len(sub_all),
                "n_lcwip_docs": len(sub_lcwip),
                "n_main_lcwips": len(sub_main),
                "has_lcwip_evidence": len(sub_lcwip) > 0,
                "mentions_pct": mentions_pct_all,
                "mentions_pct_lcwip_only": mentions_pct_lcwip,
                "max_pct_depth": max_depth_all,
                "max_pct_depth_lcwip_only": max_depth_lcwip,
                "pct_in_prioritisation": pct_prio,
                "pct_scenarios": "; ".join(scenarios),
                "n_distinct_other_tools": len(tools_u),
                "other_tools": "; ".join(tools_u[:15]),
                "publication_years": "; ".join(map(str, years)),
                "latest_year": max(years) if years else None,
                "n_pct_corridors": int(active["n_pct_corridors"].sum()) if has_doc else 0,
                "used_ocr_recovery": bool((active["ocr_pages"].fillna(0) > 0).any()) if has_doc else False,
            }
        )

    lta_summary_df = pd.DataFrame(lta_stats)
    lta_summary_df.to_csv(exports_dir / "lta_summary.csv", index=False)

    # Compute high-level summary JSON
    assessed_ltas = lta_summary_df[lta_summary_df["n_docs_total"] > 0]
    lcwip_ltas = lta_summary_df[lta_summary_df["has_lcwip_evidence"]]
    pct_ltas = assessed_ltas[assessed_ltas["mentions_pct"] == True]  # noqa: E712

    summary = {
        "model_id": model_id,
        "n_extracted_docs": len(docs_df),
        "n_main_lcwips": int((docs_df["doc_type"] == "main_lcwip").sum()) if not docs_df.empty else 0,
        "n_lcwip_family_docs": int(docs_df["doc_type"].isin(lcwip_types).sum()) if not docs_df.empty else 0,
        "n_docs_mentions_pct": int(docs_df["mentions_pct"].sum()) if not docs_df.empty else 0,
        "n_canonical_ltas": len(lta_summary_df),
        "n_ltas_with_any_doc": len(assessed_ltas),
        "n_ltas_with_lcwip": len(lcwip_ltas),
        "n_ltas_mentions_pct": len(pct_ltas),
        "lta_pct_adoption_rate_pct": round(100.0 * len(pct_ltas) / max(len(assessed_ltas), 1), 1),
        "n_ltas_depth_3_or_4": int((assessed_ltas["max_pct_depth"] >= 3).sum()) if not assessed_ltas.empty else 0,
        "n_ltas_pct_in_prioritisation": int(assessed_ltas["pct_in_prioritisation"].fillna(False).sum()) if not assessed_ltas.empty else 0,
        "n_distinct_other_tools": len(tool_summary),
        "n_priority_corridors": len(corr_df),
        "n_pct_linked_corridors": int(corr_df["pct_linked"].sum()) if not corr_df.empty else 0,
        "n_pct_limitations_extracted": len(lim_df),
        "quote_verification_rate_pct": (
            round(100.0 * docs_df["quotes_verified"].sum() / max(docs_df["quotes_total"].sum(), 1), 1)
            if not docs_df.empty
            else 0.0
        ),
        "total_elapsed_s": round(float(docs_df["elapsed_s"].fillna(0).sum()), 1) if not docs_df.empty else 0.0,
        "mean_elapsed_s_per_doc": round(float(docs_df["elapsed_s"].dropna().mean()), 2) if not docs_df.empty else 0.0,
        "kv_cache_hit_rate_pct": (
            round(100.0 * docs_df["cached_tokens"].sum() / max(docs_df["prompt_tokens"].sum(), 1), 1)
            if not docs_df.empty
            else 0.0
        ),
    }
    (exports_dir / "summary_metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary
