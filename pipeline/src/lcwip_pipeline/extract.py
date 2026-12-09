"""3-Pass KV-Prefix-Cached Local LLM Document Extractor with Verbatim Quote Grounding.

Key architectural improvements over legacy scripts/04_run_extract.py:
  1. NO regex-based skipping: EVERY valid document goes through all 3 passes, so we capture
     all other transport tools, true PCT non-adopters, consultancies, costs, and corridors.
  2. Prefix-cached multi-pass conversation: Passes 1, 2, and 3 share the exact same
     (system_prompt + document_text) prefix with `x-session-id`, giving instant KV-cache reuse
     on Basalt's 131k-context RTX 5060 Ti server.
  3. Smart page-budgeting for ultra-long PDFs (>320k chars ≈ >80k tokens): retains opening
     front-matter/exec summary, EVERY page hitting PCT/tool/prioritisation signals, plus evenly
     sampled context pages — never truncating blindly at the start of the document.
  4. Automated verbatim quote verification & deterministic regex cross-check flagging.
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Optional

from .basalt_client import BasaltClient, DEFAULT_MODEL
from .schemas import (
    FullDocumentExtraction,
    Pass1Metadata,
    Pass2PCTAndTools,
    Pass3Corridors,
)
from .signals import scan_document_signals, split_pages, verify_quote_in_text


SYSTEM_PROMPT = """You are a rigorous UK transport planning research analyst extracting structured empirical evidence from Local Cycling and Walking Infrastructure Plans (LCWIPs) and related local authority transport documents.

CRITICAL RULES:
1. Ground EVERY field strictly in the provided document text. Never fabricate statistics, quotes, route names, or tools.
2. 'PCT' ONLY counts as the Propensity to Cycle Tool (pct.bike / Lovelace et al.) when referring to cycling demand/propensity modelling. IGNORE 'Primary Care Trust' (NHS PCT), 'Patent Cooperation Treaty', or 'percentage' abbreviations.
3. For verbatim quotes, copy EXACT substrings from the document text without paraphrasing, and record the 1-based page number from the nearest preceding `<!-- PAGE N -->` marker.
4. Distinguish clearly between:
   - main_lcwip (the primary LCWIP report/strategy)
   - lcwip_technical_appendix (standalone appendix, methodology annex, route audit sheet)
   - lcwip_summary_or_consultation (executive summary, consultation brochure, cabinet summary)
   - local_transport_plan / active_travel_strategy / national_guidance / meeting_minutes_or_admin / other.
5. Be thorough when extracting OTHER planning tools & data sources (CycleStreets, AMAT, WRAT, ATE Route Check Tool, JAT, LTN 1/20, Strava Metro, Space Syntax, sDNA, TRACC, Census 2011/2021, STATS19, Vivacity, Eco-Counter, Healthy Streets, WCHAR, Cadence, QGIS, ArcGIS, etc.).
6. Return ONLY valid JSON matching the exact schema requested."""


def build_document_context(markdown_text: str, signals: dict, max_chars: int = 300_000) -> tuple[str, bool]:
    """Return full document text if within context budget, else smart signal-anchored page selection."""
    if len(markdown_text) <= max_chars:
        return markdown_text, False

    pages = split_pages(markdown_text)
    n_pages = len(pages)
    # Priority set of 1-based page numbers
    keep: set[int] = set()
    # 1. Opening executive summary / methodology pages (first 15 pages)
    keep.update(range(1, min(16, n_pages + 1)))
    # 2. All PCT hit pages + ±1 neighbour page
    for p in signals.get("pct_pages", []):
        keep.update([max(1, p - 1), p, min(n_pages, p + 1)])
    # 3. All prioritisation / cost / corridor pages
    for p in signals.get("prioritisation_pages", []):
        keep.add(p)
    # 4. Pages with non-PCT tools (first 3 hits per tool)
    for tpages in signals.get("tool_pages", {}).values():
        keep.update(tpages[:3])
    # 5. Final 4 pages (conclusions / appendices / references)
    keep.update(range(max(1, n_pages - 3), n_pages + 1))

    selected_chunks: list[str] = []
    total_len = 0
    for pnum, ptext in pages:
        if pnum not in keep:
            continue
        chunk = f"<!-- PAGE {pnum} -->\n{ptext}"
        if total_len + len(chunk) > max_chars:
            # Always reserve room for remaining PCT pages even if budget tight
            if pnum not in signals.get("pct_pages", []):
                continue
        selected_chunks.append(chunk)
        total_len += len(chunk)

    header = (
        f"[NOTE: Document has {n_pages} pages ({len(markdown_text):,} chars); "
        f"showing {len(selected_chunks)} signal-selected pages covering front-matter, "
        f"all PCT/tool/prioritisation pages, and conclusions.]\n\n"
    )
    return header + "\n\n".join(selected_chunks), True


def extract_document(
    *,
    doc_id: str,
    markdown_text: str,
    doc_hint: dict,
    client: BasaltClient,
    model: str = DEFAULT_MODEL,
    reasoning_effort: Optional[str] = "low",
    max_context_chars: int = 300_000,
) -> FullDocumentExtraction:
    """Run full 3-pass KV-cached extraction + deterministic verification on a parsed document."""
    t_all = time.perf_counter()
    signals = scan_document_signals(markdown_text)
    doc_text, was_windowed = build_document_context(markdown_text, signals, max_chars=max_context_chars)

    meta_header = (
        f"DOCUMENT METADATA HINTS (verify against actual text):\n"
        f"- doc_id: {doc_id}\n"
        f"- source_url: {doc_hint.get('url') or 'unknown'}\n"
        f"- hint_lta: {doc_hint.get('lta_hint') or 'unknown'}\n"
        f"- hint_title: {doc_hint.get('title_hint') or 'unknown'}\n"
        f"- n_pages: {signals['n_pages_scanned']}\n\n"
        f"DOCUMENT TEXT:\n{doc_text}"
    )

    session_id = f"lcwip-{doc_id}-{model.replace('/', '_')}"

    # Static prefix messages identical byte-for-byte across Passes 1, 2, 3 for guaranteed KV cache hits!
    prefix_msgs = [
        {"role": "user", "content": meta_header},
        {"role": "assistant", "content": "Understood. I have read the full document and am ready to extract structured JSON."},
    ]

    # Pass 1: Metadata, Classification, Consultancy, Network Scale & Costs
    p1_prompt = (
        "TASK (Pass 1 of 3): Classify this document and extract its metadata, authoring consultancies, "
        "covered local/transport authorities, multipart appendix links, proposed cycle/walking network "
        "scale (km and route counts), total capital cost (GBP), and funding sources mentioned."
    )
    pass1, t1 = client.extract_structured(
        system_prompt=SYSTEM_PROMPT,
        user_messages=prefix_msgs + [{"role": "user", "content": p1_prompt}],
        schema_cls=Pass1Metadata,
        model=model,
        session_id=session_id,
        max_tokens=8192,
        reasoning_effort=reasoning_effort,
    )

    # Pass 2: PCT Usage Depth, Scenarios, Prioritisation, Limitations, Quotes & ALL Other Tools
    p2_prompt = (
        "TASK (Pass 2 of 3): Extract ALL evidence regarding:\n"
        "1. The Propensity to Cycle Tool (PCT) — depth (0-4), scenarios, layers, planning roles, "
        "exact prioritisation matrix integration/weights, explicit limitations or critiques of PCT raised "
        "by the authors, and up to 3 EXACT verbatim quotes with page numbers.\n"
        "2. ALL OTHER transport/active-travel tools, audit frameworks, models, and key datasets used "
        "(e.g. CycleStreets, AMAT, WRAT, ATE Route Check Tool, JAT, LTN 1/20, Strava Metro, Space Syntax, "
        "sDNA, TRACC, Healthy Streets, WCHAR, Census 2011/2021, STATS19, Vivacity, Eco-Counter, QGIS, ArcGIS, "
        "Commonplace, Cadence, bespoke consultancy tools)."
    )
    pass2, t2 = client.extract_structured(
        system_prompt=SYSTEM_PROMPT,
        user_messages=prefix_msgs + [{"role": "user", "content": p2_prompt}],
        schema_cls=Pass2PCTAndTools,
        model=model,
        session_id=session_id,
        max_tokens=8192,
        reasoning_effort=reasoning_effort,
    )

    # Pass 3: Named Priority Corridors/Schemes & Post-Build Monitoring/Evaluation
    p3_prompt = (
        "TASK (Pass 3 of 3): Extract up to 12 highest-priority named cycle corridors/routes/schemes from this "
        "document (prioritizing Phase 1 / High Priority schemes and schemes explicitly linked to PCT demand or "
        "PCT-informed scoring) with route codes, settlements, road/endpoint names, lengths (km), costs (GBP), "
        "and delivery status. Also extract whether post-build monitoring & evaluation / cycle counters are specified."
    )
    pass3, t3 = client.extract_structured(
        system_prompt=SYSTEM_PROMPT,
        user_messages=prefix_msgs + [{"role": "user", "content": p3_prompt}],
        schema_cls=Pass3Corridors,
        model=model,
        session_id=session_id,
        max_tokens=8192,
        reasoning_effort=reasoning_effort,
    )

    # Verbatim quote verification against FULL parsed text
    quote_checks = []
    for q in pass2.pct_evidence_quotes:
        chk = verify_quote_in_text(q.quote, markdown_text)
        quote_checks.append({"page": q.page, "quote": q.quote, **chk})

    # Disagreement flagging between deterministic scanner & LLM
    flags: list[str] = []
    explicit_hits = signals["explicit_pct_total"]
    if explicit_hits > 0 and not pass2.mentions_pct:
        if signals["pct_false_positive_hits"] > 0:
            flags.append("regex_pct_disambiguated_false_positive")
        else:
            flags.append("disagreement_regex_yes_llm_no")
    elif explicit_hits == 0 and pass2.mentions_pct:
        flags.append("disagreement_regex_no_llm_yes")

    if pass2.mentions_pct and pass2.pct_usage_depth == 0:
        flags.append("inconsistent_mentions_true_depth_zero")
    if (not pass2.mentions_pct) and pass2.pct_usage_depth > 0:
        flags.append("inconsistent_mentions_false_depth_nonzero")
    if pass2.mentions_pct and quote_checks and not any(c["verified"] for c in quote_checks):
        flags.append("all_pct_quotes_unverified")

    total_elapsed = round(time.perf_counter() - t_all, 3)
    telemetry = {
        "total_elapsed_s": total_elapsed,
        "was_windowed": was_windowed,
        "total_prompt_tokens": t1["prompt_tokens"] + t2["prompt_tokens"] + t3["prompt_tokens"],
        "total_cached_tokens": t1["cached_tokens"] + t2["cached_tokens"] + t3["cached_tokens"],
        "total_completion_tokens": t1["completion_tokens"] + t2["completion_tokens"] + t3["completion_tokens"],
        "total_reasoning_tokens": t1["reasoning_tokens"] + t2["reasoning_tokens"] + t3["reasoning_tokens"],
        "passes": {"pass1": t1, "pass2": t2, "pass3": t3},
    }

    return FullDocumentExtraction(
        doc_id=doc_id,
        model_id=model,
        metadata=pass1,
        pct_and_tools=pass2,
        corridors=pass3,
        quote_verification=quote_checks,
        deterministic_signals={
            "n_pages_scanned": signals["n_pages_scanned"],
            "total_chars": signals["total_chars"],
            "explicit_pct_total": explicit_hits,
            "pct_counts": signals["pct_counts"],
            "pct_false_positive_hits": signals["pct_false_positive_hits"],
            "pct_pages": signals["pct_pages"],
            "tool_counts": signals["tool_counts"],
        },
        disagreement_flags=flags,
        telemetry=telemetry,
    )
