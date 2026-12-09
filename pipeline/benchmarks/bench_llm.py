"""Controlled Benchmark B: Local LLM Structured Extraction on RTX 5060 Ti via Basalt.

Compares:
  1. deterministic_regex (baseline — no LLM)
  2. Qwen/Qwen4-35B-A3B (NVFP4, reasoning_effort='low')
  3. Qwen/Qwen4-35B-A3B-Q8 (UD-Q8_K_XL, reasoning_effort='low')

Evaluates against a hand-verified gold standard (`pipeline/benchmarks/gold_standard.json`) on:
  - mentions_pct F1 / accuracy
  - doc_type exact accuracy
  - pct_usage_depth MAE & within-1 accuracy
  - pct_in_prioritisation accuracy
  - pct_scenarios_used set Jaccard / F1
  - other_tools recall against canonical ground-truth tools
  - verbatim quote verification rate (%)
  - wall-clock seconds/doc, KV cache hit %, peak VRAM (MiB), mean power (W), energy (Wh), GBP electricity cost (@ £0.25/kWh).
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import pandas as pd

from lcwip_pipeline.aggregate import normalize_tool
from lcwip_pipeline.basalt_client import BasaltClient, DEFAULT_BASE_URL
from lcwip_pipeline.extract import extract_document
from lcwip_pipeline.signals import scan_document_signals
from lcwip_pipeline.store import PipelineStore
from lcwip_pipeline.telemetry import GpuMonitor

REPO_ROOT = Path(__file__).resolve().parents[2]
DB_PATH = REPO_ROOT / "pipeline" / "data" / "lcwip.db"
OUT_DIR = REPO_ROOT / "pipeline" / "benchmarks"
GOLD_PATH = OUT_DIR / "gold_standard.json"

UK_ELECTRICITY_GBP_PER_KWH = 0.25


def set_f1(pred: set[str], gold: set[str]) -> float:
    if not gold and not pred:
        return 1.0
    if not gold or not pred:
        return 0.0
    inter = len(pred & gold)
    if inter == 0:
        return 0.0
    p = inter / len(pred)
    r = inter / len(gold)
    return round(2 * p * r / (p + r), 3)


def eval_prediction(pred: dict[str, Any], gold: dict[str, Any]) -> dict[str, Any]:
    g_pct = bool(gold["mentions_pct"])
    p_pct = bool(pred["mentions_pct"])

    g_depth = int(gold["pct_usage_depth"])
    p_depth = int(pred["pct_usage_depth"])

    g_scen = {s.lower() for s in gold.get("pct_scenarios_used", [])}
    p_scen = {s.lower() for s in pred.get("pct_scenarios_used", [])}

    g_tools = {normalize_tool(t, "other")[0].lower() for t in gold.get("key_other_tools", [])}
    p_tools = {normalize_tool(t, "other")[0].lower() for t in pred.get("other_tools", [])}
    tool_recall = round(len(g_tools & p_tools) / max(len(g_tools), 1), 3) if g_tools else 1.0

    g_prio = gold.get("pct_in_prioritisation")
    p_prio = pred.get("pct_in_prioritisation")
    prio_match = int(bool(g_prio) == bool(p_prio)) if g_prio is not None else 1

    return {
        "mentions_pct_correct": int(g_pct == p_pct),
        "mentions_pct_tp": int(g_pct and p_pct),
        "mentions_pct_fp": int((not g_pct) and p_pct),
        "mentions_pct_fn": int(g_pct and (not p_pct)),
        "doc_type_correct": int(pred.get("doc_type") == gold.get("doc_type")),
        "depth_abs_err": abs(g_depth - p_depth),
        "depth_within_1": int(abs(g_depth - p_depth) <= 1),
        "prio_correct": prio_match,
        "scenarios_f1": set_f1(p_scen, g_scen),
        "key_tools_recall": tool_recall,
        "quote_verified_rate": pred.get("quote_verified_rate", 0.0),
    }


def run_regex_baseline(md_text: str) -> dict[str, Any]:
    t0 = time.perf_counter()
    sig = scan_document_signals(md_text)
    dt = time.perf_counter() - t0
    mentions = sig["explicit_pct_total"] > 0 and sig["pct_false_positive_hits"] == 0
    scenarios = []
    if sig["pct_counts"]["pct_go_dutch"] > 0:
        scenarios.append("Go Dutch")
    if sig["pct_counts"]["pct_gov_target"] > 0:
        scenarios.append("Government Target")
    if sig["pct_counts"]["pct_ebike_scenario"] > 0:
        scenarios.append("E-bike")
    if sig["pct_counts"]["pct_go_cambridge"] > 0:
        scenarios.append("Go Cambridge")
    depth = 0 if not mentions else (3 if sig["explicit_pct_total"] >= 5 else 2)
    return {
        "mentions_pct": mentions,
        "doc_type": "main_lcwip",  # regex cannot reliably distinguish doc types
        "pct_usage_depth": depth,
        "pct_in_prioritisation": bool(mentions and sig["prioritisation_pages"]),
        "pct_scenarios_used": scenarios,
        "other_tools": list(sig["tool_counts"].keys()),
        "quote_verified_rate": 0.0,
        "elapsed_s": round(dt, 4),
        "prompt_tokens": 0,
        "cached_tokens": 0,
        "completion_tokens": 0,
    }


def main() -> None:
    if not GOLD_PATH.exists():
        raise FileNotFoundError(f"Missing gold standard file: {GOLD_PATH}")

    gold_items = json.loads(GOLD_PATH.read_text(encoding="utf-8"))
    configs = [
        {"name": "deterministic_regex", "model": None, "reasoning_effort": None},
        {"name": "Qwen4-35B-A3B-NVFP4 (low)", "model": "Qwen/Qwen4-35B-A3B", "reasoning_effort": "low"},
        {"name": "Qwen4-35B-A3B-Q8 (low)", "model": "Qwen/Qwen4-35B-A3B-Q8", "reasoning_effort": "low"},
    ]

    detailed_rows = []
    summary_rows = []

    with PipelineStore(DB_PATH) as store, BasaltClient(base_url=DEFAULT_BASE_URL) as client:
        for cfg in configs:
            cname = cfg["name"]
            print(f"\n=== Benchmarking: {cname} on {len(gold_items)} gold documents ===")
            cfg_rows = []
            with GpuMonitor() as gpu:
                for g in gold_items:
                    doc_id = g["doc_id"]
                    row_db = store.conn.execute(
                        """
                        SELECT d.*, p.md_path
                        FROM documents d
                        JOIN parses p ON d.doc_id = p.doc_id AND p.parser_engine = 'pymupdf_adaptive'
                        WHERE d.doc_id = ?
                        """,
                        (doc_id,),
                    ).fetchone()
                    if not row_db:
                        print(f"  [SKIP] {doc_id} not parsed yet")
                        continue
                    md_text = Path(row_db["md_path"]).read_text(encoding="utf-8", errors="ignore")

                    if cfg["model"] is None:
                        pred = run_regex_baseline(md_text)
                    else:
                        ext = extract_document(
                            doc_id=doc_id,
                            markdown_text=md_text,
                            doc_hint=dict(row_db),
                            client=client,
                            model=cfg["model"],
                            reasoning_effort=cfg["reasoning_effort"],
                        )
                        q_tot = len(ext.quote_verification)
                        q_ver = sum(1 for q in ext.quote_verification if q.get("verified"))
                        pred = {
                            "mentions_pct": ext.pct_and_tools.mentions_pct,
                            "doc_type": ext.metadata.doc_type,
                            "pct_usage_depth": ext.pct_and_tools.pct_usage_depth,
                            "pct_in_prioritisation": ext.pct_and_tools.pct_in_prioritisation,
                            "pct_scenarios_used": ext.pct_and_tools.pct_scenarios_used,
                            "other_tools": [t.tool_name for t in ext.pct_and_tools.other_tools_and_datasets],
                            "quote_verified_rate": round(q_ver / max(q_tot, 1), 3) if q_tot else (1.0 if not ext.pct_and_tools.mentions_pct else 0.0),
                            "elapsed_s": ext.telemetry["total_elapsed_s"],
                            "prompt_tokens": ext.telemetry["total_prompt_tokens"],
                            "cached_tokens": ext.telemetry["total_cached_tokens"],
                            "completion_tokens": ext.telemetry["total_completion_tokens"],
                        }

                    scores = eval_prediction(pred, g)
                    rec = {
                        "config": cname,
                        "doc_id": doc_id,
                        "elapsed_s": pred["elapsed_s"],
                        "prompt_tokens": pred["prompt_tokens"],
                        "cached_tokens": pred["cached_tokens"],
                        "completion_tokens": pred["completion_tokens"],
                        "pred_mentions_pct": pred["mentions_pct"],
                        "gold_mentions_pct": g["mentions_pct"],
                        "pred_depth": pred["pct_usage_depth"],
                        "gold_depth": g["pct_usage_depth"],
                        "pred_doc_type": pred["doc_type"],
                        "gold_doc_type": g["doc_type"],
                        **scores,
                    }
                    cfg_rows.append(rec)
                    detailed_rows.append(rec)
                    print(
                        f"  {doc_id} | {pred['elapsed_s']:5.1f}s | pct={pred['mentions_pct']}/{g['mentions_pct']} "
                        f"| d={pred['pct_usage_depth']}/{g['pct_usage_depth']} | type={pred['doc_type']}/{g['doc_type']} "
                        f"| scen_f1={scores['scenarios_f1']} | tools_rec={scores['key_tools_recall']} | q_ver={scores['quote_verified_rate']}"
                    )

            gsum = gpu.summary()
            cdf = pd.DataFrame(cfg_rows)
            if cdf.empty:
                continue
            tp = int(cdf["mentions_pct_tp"].sum())
            fp = int(cdf["mentions_pct_fp"].sum())
            fn = int(cdf["mentions_pct_fn"].sum())
            prec = tp / max(tp + fp, 1)
            rec_s = tp / max(tp + fn, 1)
            f1 = 2 * prec * rec_s / max(prec + rec_s, 1e-9)
            energy_wh = gsum.get("energy_wh") or 0.0
            cost_gbp = (energy_wh / 1000.0) * UK_ELECTRICITY_GBP_PER_KWH

            summary_rows.append(
                {
                    "config": cname,
                    "n_docs": len(cdf),
                    "pct_f1": round(f1, 3),
                    "pct_accuracy": round(float(cdf["mentions_pct_correct"].mean()), 3),
                    "doc_type_accuracy": round(float(cdf["doc_type_correct"].mean()), 3),
                    "depth_mae": round(float(cdf["depth_abs_err"].mean()), 3),
                    "depth_within_1_acc": round(float(cdf["depth_within_1"].mean()), 3),
                    "prio_accuracy": round(float(cdf["prio_correct"].mean()), 3),
                    "scenarios_mean_f1": round(float(cdf["scenarios_f1"].mean()), 3),
                    "key_tools_mean_recall": round(float(cdf["key_tools_recall"].mean()), 3),
                    "quote_verified_mean": round(float(cdf["quote_verified_rate"].mean()), 3),
                    "mean_s_per_doc": round(float(cdf["elapsed_s"].mean()), 2),
                    "total_s": round(float(cdf["elapsed_s"].sum()), 1),
                    "kv_cache_hit_pct": round(100.0 * cdf["cached_tokens"].sum() / max(cdf["prompt_tokens"].sum(), 1), 1),
                    "peak_vram_mib": gsum.get("peak_vram_mib"),
                    "mean_power_w": gsum.get("mean_power_w"),
                    "energy_wh": round(energy_wh, 4),
                    "est_cost_gbp_per_250_docs": round(cost_gbp * (250.0 / max(len(cdf), 1)), 4),
                }
            )

    pd.DataFrame(detailed_rows).to_csv(OUT_DIR / "llm_benchmark_detailed.csv", index=False)
    sdf = pd.DataFrame(summary_rows)
    sdf.to_csv(OUT_DIR / "llm_benchmark_summary.csv", index=False)
    (OUT_DIR / "llm_benchmark_results.json").write_text(
        json.dumps({"summary": summary_rows, "detailed": detailed_rows}, indent=2),
        encoding="utf-8",
    )
    print("\n=== LLM BENCHMARK SUMMARY ===")
    print(sdf.to_string(index=False))


if __name__ == "__main__":
    main()
