"""Unit tests for the refactored lcwip_pipeline."""

from pathlib import Path
from lcwip_pipeline.parse import sniff_file_kind, _cid_garbage_ratio
from lcwip_pipeline.signals import scan_document_signals, verify_quote_in_text
from lcwip_pipeline.extract import build_document_context
from lcwip_pipeline.schemas import Pass2PCTAndTools
from lcwip_pipeline.store import PipelineStore


def test_sniff_file_kind(tmp_path: Path):
    pdf = tmp_path / "a.pdf"
    pdf.write_bytes(b"%PDF-1.7\nhello")
    assert sniff_file_kind(pdf) == "pdf"

    fake_pdf = tmp_path / "broken.pdf"
    fake_pdf.write_text("<!DOCTYPE html><html><body>404 Not Found</body></html>")
    assert sniff_file_kind(fake_pdf) == "html"


def test_signals_and_pct_false_positive():
    md = (
        "<!-- PAGE 1 -->\n"
        "The local NHS Primary Care Trust (PCT) commented on health outcomes.\n"
        "<!-- PAGE 2 -->\n"
        "We applied the Propensity to Cycle Tool (PCT) Go Dutch scenario alongside CycleStreets, "
        "AMAT, WRAT, Strava Metro, and LTN 1/20 to prioritise Phase 1 corridors costing £12.5m.\n"
    )
    sig = scan_document_signals(md)
    assert sig["explicit_pct_total"] == 3  # 2x PCT + 1x Propensity to Cycle Tool
    assert sig["pct_false_positive_hits"] == 1
    assert sig["pct_counts"]["pct_go_dutch"] == 1
    assert "CycleStreets" in sig["tool_counts"]
    assert "AMAT (Active Mode Assessment Tool)" in sig["tool_counts"]
    assert "Strava Metro" in sig["tool_counts"]
    assert 2 in sig["prioritisation_pages"]


def test_quote_verification():
    doc = "<!-- PAGE 5 -->\nThe council used the Propensity to Cycle Tool (Go Dutch scenario) to rank all 14 priority corridors."
    exact = verify_quote_in_text("used the Propensity to Cycle Tool (Go Dutch scenario) to rank", doc)
    assert exact["verified"] is True
    assert exact["match_type"] == "exact"

    halluc = verify_quote_in_text("The mayor invented a flying bicycle simulator in 2029.", doc)
    assert halluc["verified"] is False


def test_smart_windowing_keeps_pct_pages():
    pages = []
    for i in range(1, 80):
        body = ("filler text " * 500)
        if i == 52:
            body = "The Propensity to Cycle Tool (PCT) Go Dutch scenario scored all routes."
        pages.append(f"<!-- PAGE {i} -->\n{body}")
    md = "\n\n".join(pages)
    sig = scan_document_signals(md)
    ctx, windowed = build_document_context(md, sig, max_chars=80_000)
    assert windowed is True
    assert "<!-- PAGE 52 -->" in ctx
    assert "Go Dutch scenario scored all routes" in ctx


def test_store_idempotency(tmp_path: Path):
    with PipelineStore(tmp_path / "test.db") as store:
        store.upsert_document(
            {
                "doc_id": "d1",
                "sha256": "abc",
                "source_origin": "legacy",
                "is_valid_file": 1,
                "true_file_kind": "pdf",
            }
        )
        store.upsert_document(
            {
                "doc_id": "d1",
                "sha256": "abc",
                "source_origin": "legacy",
                "is_valid_file": 1,
                "true_file_kind": "pdf",
                "title_hint": "Updated Title",
            }
        )
        docs = store.get_valid_documents()
        assert len(docs) == 1
        assert docs[0]["title_hint"] == "Updated Title"
