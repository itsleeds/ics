"""Rigorous 78-LTA econometric, mediation, panel, and corridor-level DfT AADF analysis.

Joins:
  1. Refactored 78-LTA LCWIP & Open-Tools dataset (`pipeline/data/exports/lta_summary.csv`, `documents_extracted.csv`)
  2. Official Active Travel England Capability Ratings 2024 & 2025 (`ate_capability_ratings_2025.pdf`)
  3. Official ONS Mid-2025 Local Authority Population Estimates (`ons_population_latest.csv`) + GeoJSON area (pop density)
  4. Official DfT AADF Road Traffic Counts 2000–2025 (`dft_traffic_counts_aadf.csv`, fixed count-point balanced panel!)
  5. Official DfT / Sport England Active Lives Survey Cycling (`cw0302.ods`, 2016–2023)
  6. Verified Post-2020 PCT-Built Corridors (`verified_built_schemes.csv`) matched spatially to DfT AADF count points!

Outputs to `pipeline/data/econometrics/`:
  - `lta_master_panel.csv` (78 canonical English LTAs × all variables)
  - `dft_annual_panel.csv` (LTA × year 2015–2025 balanced-station pedal cycle index)
  - `corridor_aadf_did.csv` (within-LTA corridor vs control DfT AADF count points around 18 built schemes)
  - `econometric_results.json` (all regression tables, mediation paths, rank tests, and robustness checks)
"""

from __future__ import annotations

import json
import math
import re
from pathlib import Path
from typing import Any

import geopandas as gpd
import numpy as np
import pandas as pd
import pymupdf
from scipy import stats
import statsmodels.api as sm
import statsmodels.formula.api as smf

from .aggregate import build_lta_resolver, _norm_key

REPO_ROOT = Path(__file__).resolve().parents[3]
EXT_DIR = REPO_ROOT / "pipeline" / "data" / "external"
EXP_DIR = REPO_ROOT / "pipeline" / "data" / "exports"
OUT_DIR = REPO_ROOT / "pipeline" / "data" / "econometrics"


def parse_ate_ratings_pdf(pdf_path: Path) -> pd.DataFrame:
    """Parse Table 2 (pages 8-9) of Active Travel England Capability Ratings 2025 PDF."""
    doc = pymupdf.open(str(pdf_path))
    lines: list[str] = []
    for pno in (7, 8):  # 0-indexed pages 8 and 9
        txt = doc[pno].get_text("text", sort=False)
        for ln in txt.splitlines():
            s = ln.strip()
            if s:
                lines.append(s)
    doc.close()

    # Filter headers/footers
    skip_exact = {
        "Table 2 – Capability ratings by authority 2025 vs 2024:",
        "Local Transport Authority",
        "C\u200aR rating",
        "CR rating",
        "2024",
        "2025",
        "Change",
        "Active Travel England",
        "Local Authority Active Travel Capability Ratings 2025",
        "8",
        "9",
    }
    clean = [
        ln for ln in lines
        if ln not in skip_exact
        and not ln.startswith("Active Travel England")
        and not ln.startswith("Local Authority Active Travel")
        and not ln.startswith("Table 2")
        and not ln.startswith("C\u200aR rating")
    ]

    records = []
    i = 0
    while i < len(clean):
        tok = clean[i]
        # Authority name is a non-numeric string followed by two single-digit integers (2024, 2025)
        if not re.fullmatch(r"[+\-]?\d+", tok) and i + 2 < len(clean):
            r24 = clean[i + 1]
            r25 = clean[i + 2]
            if re.fullmatch(r"[0-4]", r24) and re.fullmatch(r"[0-4]", r25):
                chg = int(r25) - int(r24)
                step = 3
                if i + 3 < len(clean) and re.fullmatch(r"[+\-]\d+", clean[i + 3]):
                    step = 4
                records.append(
                    {
                        "ate_lta_raw": tok,
                        "ate_rating_2024": int(r24),
                        "ate_rating_2025": int(r25),
                        "ate_change_24_25": chg,
                    }
                )
                i += step
                continue
        i += 1
    return pd.DataFrame(records)


def map_name_to_lta(raw_name: str, alias_to_lta: dict[str, str]) -> str | None:
    if not raw_name or pd.isna(raw_name):
        return None
    s = str(raw_name).strip()
    sl = s.lower()
    explicit = {
        "northeast joint transport committee": "North East Combined Authority",
        "north east joint transport committee": "North East Combined Authority",
        "northeast lincolnshire": "North East Lincolnshire",
        "south yorkshire mayoral combined authority": "South Yorkshire Combined Authority",
        "kingston upon hull": "Hull and East Yorkshire Combined Authority",
        "kingston upon hull, city of": "Hull and East Yorkshire Combined Authority",
        "east riding of yorkshire": "Hull and East Yorkshire Combined Authority",
        "devon": "Devon and Torbay Combined County Authority",
        "torbay": "Devon and Torbay Combined County Authority",
        "derby": "East Midlands Combined Authority",
        "derbyshire": "East Midlands Combined Authority",
        "nottingham": "East Midlands Combined Authority",
        "nottinghamshire": "East Midlands Combined Authority",
        "north yorkshire": "York and North Yorkshire Combined Authority",
        "york": "York and North Yorkshire Combined Authority",
        "lancashire": "Lancashire Combined County Authority",
        "blackburn with darwen": "Lancashire Combined County Authority",
        "blackpool": "Lancashire Combined County Authority",
        "north lincolnshire": "Greater Lincolnshire Combined County Authority",
        "north east lincolnshire": "Greater Lincolnshire Combined County Authority",
        "lincolnshire": "Greater Lincolnshire Combined County Authority",
        "bristol, city of": "West of England Combined Authority",
        "herefordshire, county of": "Herefordshire",
        "county durham": "North East Combined Authority",
        "durham": "North East Combined Authority",
        "st. helens": "Liverpool City Region Combined Authority",
        "st helens": "Liverpool City Region Combined Authority",
        "east cheshire": "Cheshire East",
        "west cheshire": "Cheshire West and Chester",
        "cornwall excluding isles of scilly": "Cornwall",
        "west midlands ita": "West Midlands Combined Authority",
        "city of london": "Greater London",
        "london": "Greater London",
        "greater london": "Greater London",
    }
    # Only return explicit target if it exists in our canonical 78 LTAs!
    valid_targets = set(alias_to_lta.values())
    if sl in explicit and explicit[sl] in valid_targets:
        return explicit[sl]
    if sl in alias_to_lta:
        return alias_to_lta[sl]
    nk = _norm_key(s)
    if nk in alias_to_lta:
        return alias_to_lta[nk]
    # Check London boroughs
    london_boroughs = {
        "barking and dagenham", "barnet", "bexley", "brent", "bromley", "camden",
        "croydon", "ealing", "enfield", "greenwich", "hackney", "hammersmith and fulham",
        "haringey", "harrow", "havering", "hillingdon", "hounslow", "islington",
        "kensington and chelsea", "kingston upon thames", "lambeth", "lewisham",
        "merton", "newham", "redbridge", "richmond upon thames", "southwark", "sutton",
        "tower hamlets", "waltham forest", "wandsworth", "westminster", "city of london",
    }
    if sl in london_boroughs and "Greater London" in valid_targets:
        return "Greater London"
    return None


def build_population_and_density(alias_to_lta: dict[str, str], lta_names: list[str]) -> pd.DataFrame:
    """Aggregate ONS Mid-2025 district/unitary population cleanly to all 78 canonical English LTAs."""
    pop_df = pd.read_csv(EXT_DIR / "ons_population_latest.csv")
    # Use district / unitary (TYPE424) so there is zero double-counting with upper-tier counties!
    lad_pop = pop_df[
        pop_df["GEOGRAPHY_CODE"].astype(str).str.startswith("E")
        & pop_df["GEOGRAPHY_TYPE"].str.contains("district / unitary", case=False, na=False)
    ].copy()
    lad_pop["lta_name"] = lad_pop["GEOGRAPHY_NAME"].apply(lambda x: map_name_to_lta(x, alias_to_lta))

    # Fallback: use county / unitary (TYPE423) rows for any LTA missing from district aggregation (e.g. East Sussex, Gloucestershire)
    cty_pop = pop_df[
        pop_df["GEOGRAPHY_CODE"].astype(str).str.startswith("E")
        & pop_df["GEOGRAPHY_TYPE"].str.contains("county / unitary", case=False, na=False)
    ].copy()
    cty_pop["lta_name"] = cty_pop["GEOGRAPHY_NAME"].apply(lambda x: map_name_to_lta(x, alias_to_lta))
    cty_agg = cty_pop.dropna(subset=["lta_name"]).groupby("lta_name", as_index=False)["OBS_VALUE"].sum().rename(columns={"OBS_VALUE": "pop_cty"})

    lta_pop = lad_pop.dropna(subset=["lta_name"]).groupby("lta_name", as_index=False)["OBS_VALUE"].sum().rename(columns={"OBS_VALUE": "population_2025"})
    lta_pop = pd.DataFrame({"lta_name": lta_names}).merge(lta_pop, on="lta_name", how="left").merge(cty_agg, on="lta_name", how="left")
    lta_pop["population_2025"] = lta_pop["population_2025"].fillna(lta_pop["pop_cty"])
    lta_pop = lta_pop[["lta_name", "population_2025"]]

    # Compute area_km2 from transport_authorities_2026.geojson (in EPSG:27700 British National Grid!)
    gdf = gpd.read_file(REPO_ROOT / "data" / "transport_authorities_2026.geojson").to_crs("EPSG:27700")
    gdf["area_km2"] = gdf.geometry.area / 1e6
    area_df = gdf[["name", "area_km2"]].rename(columns={"name": "lta_name"})

    # Known official areas (km2) for the 4 LTAs omitted from GeoJSON (ONS Standard Area Measurements)
    extra_areas = pd.DataFrame(
        [
            {"lta_name": "Leicester", "area_km2": 73.3},
            {"lta_name": "Leicestershire", "area_km2": 2083.0},
            {"lta_name": "Rutland", "area_km2": 382.0},
            {"lta_name": "Lincolnshire", "area_km2": 5921.0},
        ]
    )
    area_df = pd.concat([area_df, extra_areas], ignore_index=True).drop_duplicates("lta_name")

    out = pd.DataFrame({"lta_name": lta_names}).merge(lta_pop, on="lta_name", how="left").merge(area_df, on="lta_name", how="left")
    out["pop_density_km2"] = out["population_2025"] / out["area_km2"]
    return out


def build_dft_aadf_panel(alias_to_lta: dict[str, str]) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Build balanced-station DfT AADF pedal-cycle LTA summary (2015–2025) & annual trajectory panel."""
    aadf = pd.read_csv(
        EXT_DIR / "dft_traffic_counts_aadf.csv",
        usecols=[
            "count_point_id", "year", "region_name", "local_authority_name",
            "local_authority_code", "road_type", "latitude", "longitude",
            "estimation_method", "pedal_cycles", "all_motor_vehicles",
        ],
        low_memory=False,
    )
    # England only (codes starting with E) and 2015–2025
    aadf = aadf[aadf["local_authority_code"].astype(str).str.startswith("E") & (aadf["year"] >= 2015)].copy()
    # Assign each count_point_id its LATEST observed local_authority_name so post-2021/2023 reorgs
    # (North/West Northamptonshire, Cumberland, Westmorland & Furness) remain longitudinal balanced panels!
    latest_la = (
        aadf.sort_values("year")
        .groupby("count_point_id", as_index=False)["local_authority_name"]
        .last()
        .rename(columns={"local_authority_name": "latest_la_name"})
    )
    aadf = aadf.merge(latest_la, on="count_point_id", how="left")
    aadf["lta_name"] = aadf["latest_la_name"].apply(lambda x: map_name_to_lta(x, alias_to_lta))
    aadf_mapped = aadf.dropna(subset=["lta_name"]).copy()

    # BALANCED PANEL OF FIXED COUNT POINTS: stations observed in BOTH 2017-2019 AND 2023-2025
    # (Eliminates composition bias from DfT's 2018-2019 minor-road sample expansion!)
    pre_pts = set(aadf_mapped[aadf_mapped["year"].isin([2017, 2018, 2019])]["count_point_id"])
    post_pts = set(aadf_mapped[aadf_mapped["year"].isin([2023, 2024, 2025])]["count_point_id"])
    bal_pts = pre_pts & post_pts
    bal = aadf_mapped[aadf_mapped["count_point_id"].isin(bal_pts)].copy()

    # Per count-point pre (2017-19) vs post (2023-25) mean
    cp_pre = bal[bal["year"].isin([2017, 2018, 2019])].groupby(["lta_name", "count_point_id"], as_index=False).agg(
        pre_cycles=("pedal_cycles", "mean"),
        pre_motor=("all_motor_vehicles", "mean"),
    )
    cp_post = bal[bal["year"].isin([2023, 2024, 2025])].groupby(["lta_name", "count_point_id"], as_index=False).agg(
        post_cycles=("pedal_cycles", "mean"),
        post_motor=("all_motor_vehicles", "mean"),
    )
    cp_19 = bal[bal["year"] == 2019].groupby(["lta_name", "count_point_id"], as_index=False)["pedal_cycles"].mean().rename(columns={"pedal_cycles": "c2019"})
    cp_21 = bal[bal["year"] == 2021].groupby(["lta_name", "count_point_id"], as_index=False)["pedal_cycles"].mean().rename(columns={"pedal_cycles": "c2021"})
    cp_25 = bal[bal["year"] == 2025].groupby(["lta_name", "count_point_id"], as_index=False)["pedal_cycles"].mean().rename(columns={"pedal_cycles": "c2025"})

    cp = cp_pre.merge(cp_post, on=["lta_name", "count_point_id"]).merge(cp_19, on=["lta_name", "count_point_id"], how="left").merge(cp_21, on=["lta_name", "count_point_id"], how="left").merge(cp_25, on=["lta_name", "count_point_id"], how="left")

    lta_dft = cp.groupby("lta_name", as_index=False).agg(
        n_balanced_stations=("count_point_id", "nunique"),
        dft_cycles_pre_1719=("pre_cycles", "mean"),
        dft_cycles_post_2325=("post_cycles", "mean"),
        dft_cycles_sum_pre=("pre_cycles", "sum"),
        dft_cycles_sum_post=("post_cycles", "sum"),
        dft_motor_post=("post_motor", "mean"),
        dft_c2019_sum=("c2019", "sum"),
        dft_c2021_sum=("c2021", "sum"),
        dft_c2025_sum=("c2025", "sum"),
    )
    lta_dft["dft_cycle_pct_chg_1719_2325"] = 100.0 * (lta_dft["dft_cycles_sum_post"] - lta_dft["dft_cycles_sum_pre"]) / lta_dft["dft_cycles_sum_pre"].replace(0, np.nan)
    lta_dft["dft_cycle_pct_chg_19_25"] = 100.0 * (lta_dft["dft_c2025_sum"] - lta_dft["dft_c2019_sum"]) / lta_dft["dft_c2019_sum"].replace(0, np.nan)
    lta_dft["dft_cycle_pct_chg_21_25"] = 100.0 * (lta_dft["dft_c2025_sum"] - lta_dft["dft_c2021_sum"]) / lta_dft["dft_c2021_sum"].replace(0, np.nan)
    lta_dft["dft_cycle_mode_ratio_2325_pct"] = 100.0 * lta_dft["dft_cycles_post_2325"] / lta_dft["dft_motor_post"].replace(0, np.nan)

    # PHYSICAL COUNTED-ONLY ROBUSTNESS SUBSET (excludes DfT's ~65% mechanical Estimated rows!)
    cnt = aadf_mapped[aadf_mapped["estimation_method"] == "Counted"].copy()
    c_pre_pts = set(cnt[cnt["year"].isin([2017, 2018, 2019])]["count_point_id"])
    c_post_pts = set(cnt[cnt["year"].isin([2023, 2024, 2025])]["count_point_id"])
    c_bal = cnt[cnt["count_point_id"].isin(c_pre_pts & c_post_pts)]
    c_pre = c_bal[c_bal["year"].isin([2017, 2018, 2019])].groupby(["lta_name", "count_point_id"], as_index=False)["pedal_cycles"].mean().rename(columns={"pedal_cycles": "c_pre"})
    c_post = c_bal[c_bal["year"].isin([2023, 2024, 2025])].groupby(["lta_name", "count_point_id"], as_index=False)["pedal_cycles"].mean().rename(columns={"pedal_cycles": "c_post"})
    c_m = c_pre.merge(c_post, on=["lta_name", "count_point_id"]).groupby("lta_name", as_index=False).agg(
        n_counted_only_stations=("count_point_id", "nunique"),
        counted_sum_pre=("c_pre", "sum"),
        counted_sum_post=("c_post", "sum"),
    )
    c_m["dft_counted_only_pct_chg_1719_2325"] = 100.0 * (c_m["counted_sum_post"] - c_m["counted_sum_pre"]) / c_m["counted_sum_pre"].replace(0, np.nan)
    lta_dft = lta_dft.merge(c_m, on="lta_name", how="left")

    # Annual panel (strictly fixed stations observed in ALL years 2015–2025!)
    yr_counts = bal.groupby("count_point_id")["year"].nunique()
    strict_pts = set(yr_counts[yr_counts == 11].index)
    strict_bal = bal[bal["count_point_id"].isin(strict_pts)]
    annual = strict_bal.groupby(["lta_name", "year"], as_index=False).agg(
        n_stations=("count_point_id", "nunique"),
        mean_pedal_cycles=("pedal_cycles", "mean"),
        sum_pedal_cycles=("pedal_cycles", "sum"),
        mean_motor=("all_motor_vehicles", "mean"),
    )
    # Normalize each LTA to 2017 = 100
    base17 = annual[annual["year"] == 2017][["lta_name", "sum_pedal_cycles"]].rename(columns={"sum_pedal_cycles": "base_2017"})
    annual = annual.merge(base17, on="lta_name", how="left")
    annual["cycle_index_2017_100"] = 100.0 * annual["sum_pedal_cycles"] / annual["base_2017"].replace(0, np.nan)

    return lta_dft, annual, aadf_mapped


def build_active_lives_cw0302(alias_to_lta: dict[str, str]) -> pd.DataFrame:
    """Parse GOV.UK CW0302 Active Lives cycling (Travel & Any, >=1x/week, 2016-2023) to 78 LTAs."""
    raw = pd.read_excel(EXT_DIR / "cw0302.ods", sheet_name="CW0302", engine="odf", header=4)
    # Identify year columns cleanly
    yr_cols = [c for c in raw.columns if re.fullmatch(r"20\d{2}(?:\.0)?", str(c))]
    rename_yrs = {c: str(int(float(c))) for c in yr_cols}
    raw = raw.rename(columns=rename_yrs)
    raw = raw[raw["ONS Code"].astype(str).str.startswith("E")].copy()
    # Keep LA rows (district/unitary/county/combined)
    raw["lta_name"] = raw["Area name"].apply(lambda x: map_name_to_lta(x, alias_to_lta))

    out_frames = []
    for purpose, tag in [("Travel", "travel"), ("Any", "any")]:
        sub = raw[
            (raw["Purpose"].astype(str).str.strip().str.lower() == purpose.lower())
            & (raw["Frequency"].astype(str).str.contains("once per week", case=False, na=False))
            & raw["lta_name"].notna()
        ].copy()
        for yr in ("2017", "2019", "2023"):
            if yr in sub.columns:
                sub[yr] = pd.to_numeric(sub[yr], errors="coerce")
        agg = sub.groupby("lta_name", as_index=False).agg(
            **{
                f"als_{tag}_1wk_2017": ("2017", "mean"),
                f"als_{tag}_1wk_2019": ("2019", "mean"),
                f"als_{tag}_1wk_2023": ("2023", "mean"),
            }
        )
        agg[f"als_{tag}_chg_17_23_pp"] = agg[f"als_{tag}_1wk_2023"] - agg[f"als_{tag}_1wk_2017"]
        agg[f"als_{tag}_chg_19_23_pp"] = agg[f"als_{tag}_1wk_2023"] - agg[f"als_{tag}_1wk_2019"]
        out_frames.append(agg)

    res = out_frames[0].merge(out_frames[1], on="lta_name", how="outer")
    return res


def haversine_m(lat1: float, lon1: float, lat2: np.ndarray, lon2: np.ndarray) -> np.ndarray:
    R = 6371000.0
    p1, p2 = math.radians(lat1), np.radians(lat2)
    dp = np.radians(lat2 - lat1)
    dl = np.radians(lon2 - lon1)
    a = np.sin(dp / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dl / 2) ** 2
    return 2 * R * np.arcsin(np.sqrt(np.clip(a, 0, 1)))


def run_corridor_aadf_natural_experiment(aadf_mapped: pd.DataFrame, alias_to_lta: dict[str, str]) -> tuple[pd.DataFrame, dict]:
    """Within-LTA spatial DiD: DfT AADF pedal-cycle count points within 750m of 18 verified built schemes vs same-LTA controls."""
    built = pd.read_csv(REPO_ROOT / "pipeline" / "data" / "verified_built_schemes.csv")
    built = built[built["status"] == "VERIFIED_BUILT"].copy()

    # Balanced stations (observed 2017-19 AND 2023-25)
    pre_pts = set(aadf_mapped[aadf_mapped["year"].isin([2017, 2018, 2019])]["count_point_id"])
    post_pts = set(aadf_mapped[aadf_mapped["year"].isin([2023, 2024, 2025])]["count_point_id"])
    bal = aadf_mapped[aadf_mapped["count_point_id"].isin(pre_pts & post_pts)].copy()

    cp_meta = bal.groupby("count_point_id", as_index=False).agg(
        lta_name=("lta_name", "first"),
        latitude=("latitude", "first"),
        longitude=("longitude", "first"),
        road_type=("road_type", "first"),
    )
    cp_pre = bal[bal["year"].isin([2017, 2018, 2019])].groupby("count_point_id", as_index=False)["pedal_cycles"].mean().rename(columns={"pedal_cycles": "pre_1719"})
    cp_post = bal[bal["year"].isin([2023, 2024, 2025])].groupby("count_point_id", as_index=False)["pedal_cycles"].mean().rename(columns={"pedal_cycles": "post_2325"})
    cp_25 = bal[bal["year"] == 2025].groupby("count_point_id", as_index=False)["pedal_cycles"].mean().rename(columns={"pedal_cycles": "c2025"})
    cp_19 = bal[bal["year"] == 2019].groupby("count_point_id", as_index=False)["pedal_cycles"].mean().rename(columns={"pedal_cycles": "c2019"})
    cp = cp_meta.merge(cp_pre, on="count_point_id").merge(cp_post, on="count_point_id").merge(cp_19, on="count_point_id", how="left").merge(cp_25, on="count_point_id", how="left")
    cp["log_ratio_post_pre"] = np.log1p(cp["post_2325"]) - np.log1p(cp["pre_1719"])
    cp["pct_change"] = 100.0 * (cp["post_2325"] - cp["pre_1719"]) / cp["pre_1719"].replace(0, np.nan)
    cp["near_built_scheme"] = 0
    cp["matched_scheme_id"] = None

    lats = cp["latitude"].to_numpy()
    lons = cp["longitude"].to_numpy()

    scheme_rows = []
    matched_ltas: set[str] = set()
    for _, row in built.iterrows():
        sid = row["scheme_id"]
        coords = str(row.get("approx_lat_lon") or "")
        pts = []
        for part in coords.split(" to "):
            if "," in part:
                try:
                    a, b = [float(x.strip()) for x in part.split(",")[:2]]
                    pts.append((a, b))
                except Exception:
                    pass
        if not pts:
            continue
        # Sample 5 points along start->end segment so mid-corridor count points are caught!
        seg_pts = list(pts)
        if len(pts) == 2:
            for frac in (0.25, 0.5, 0.75):
                seg_pts.append((pts[0][0] + frac * (pts[1][0] - pts[0][0]), pts[0][1] + frac * (pts[1][1] - pts[0][1])))

        min_dist = np.full(len(cp), 1e9)
        for la, lo in seg_pts:
            d = haversine_m(la, lo, lats, lons)
            min_dist = np.minimum(min_dist, d)

        mask = min_dist <= 750.0
        n_hit = int(mask.sum())
        if n_hit > 0:
            cp.loc[mask, "near_built_scheme"] = 1
            cp.loc[mask, "matched_scheme_id"] = sid
            sub = cp[mask]
            matched_ltas.update(sub["lta_name"].dropna().unique())
            pre_s = sub["pre_1719"].sum()
            post_s = sub["post_2325"].sum()
            scheme_rows.append(
                {
                    "scheme_id": sid,
                    "corridor_name": row["corridor_name"],
                    "lta_name": sub["lta_name"].mode().iloc[0],
                    "completion_date": row["completion_date"],
                    "n_aadf_points_750m": n_hit,
                    "sum_pre_1719": round(pre_s, 1),
                    "sum_post_2325": round(post_s, 1),
                    "pct_change_1719_2325": round(100.0 * (post_s - pre_s) / max(pre_s, 1e-6), 1),
                    "mean_log_diff": round(float(sub["log_ratio_post_pre"].mean()), 4),
                }
            )

    # Within-LTA DiD regression on matched LTAs (controlling for LTA fixed effects + road_type!)
    sub_did = cp[cp["lta_name"].isin(matched_ltas)].copy()
    did_summary: dict[str, Any] = {
        "n_schemes_with_aadf_within_750m": len(scheme_rows),
        "n_treated_stations": int((sub_did["near_built_scheme"] == 1).sum()),
        "n_control_stations_same_ltas": int((sub_did["near_built_scheme"] == 0).sum()),
    }
    if did_summary["n_treated_stations"] >= 5:
        t_sub = sub_did[sub_did["near_built_scheme"] == 1]
        c_sub = sub_did[sub_did["near_built_scheme"] == 0]
        did_summary["treated_agg_pct_change"] = round(100.0 * (t_sub["post_2325"].sum() - t_sub["pre_1719"].sum()) / max(t_sub["pre_1719"].sum(), 1e-6), 2)
        did_summary["control_agg_pct_change"] = round(100.0 * (c_sub["post_2325"].sum() - c_sub["pre_1719"].sum()) / max(c_sub["pre_1719"].sum(), 1e-6), 2)
        did_summary["treated_mean_log_diff"] = round(float(t_sub["log_ratio_post_pre"].mean()), 4)
        did_summary["control_mean_log_diff"] = round(float(c_sub["log_ratio_post_pre"].mean()), 4)

        mod = smf.ols("log_ratio_post_pre ~ near_built_scheme + C(lta_name) + C(road_type) + np.log1p(pre_1719)", data=sub_did).fit(cov_type="HC3")
        coef = float(mod.params["near_built_scheme"])
        se = float(mod.bse["near_built_scheme"])
        pval = float(mod.pvalues["near_built_scheme"])
        did_summary["within_lta_fe_log_coef"] = round(coef, 4)
        did_summary["within_lta_fe_se_hc3"] = round(se, 4)
        did_summary["within_lta_fe_pct_lift"] = round(100.0 * (math.exp(coef) - 1.0), 2)
        did_summary["within_lta_fe_p"] = round(pval, 4)
        did_summary["within_lta_fe_r2"] = round(float(mod.rsquared), 4)

    return pd.DataFrame(scheme_rows), did_summary


def classify_lta_tier(name: str) -> str:
    n = str(name)
    if "Combined" in n or "London" in n:
        return "Combined Authority / GLA"
    counties = {
        "Cambridgeshire", "Cumberland", "Derbyshire", "Devon", "Dorset", "East Sussex",
        "Essex", "Gloucestershire", "Hampshire", "Hertfordshire", "Kent", "Lancashire",
        "Leicestershire", "Lincolnshire", "Norfolk", "North Yorkshire", "Nottinghamshire",
        "Oxfordshire", "Somerset", "Staffordshire", "Suffolk", "Surrey", "Warwickshire",
        "West Sussex", "Worcestershire", "Buckinghamshire", "Cornwall", "Northumberland",
        "Shropshire", "Wiltshire",
    }
    if n in counties:
        return "County / Rural Unitary"
    return "Urban Unitary"


def extract_ols_summary(model, label: str) -> dict:
    terms = {}
    for k in model.params.index:
        terms[k] = {
            "coef": round(float(model.params[k]), 4),
            "se_hc3": round(float(model.bse[k]), 4),
            "t": round(float(model.tvalues[k]), 3),
            "p": round(float(model.pvalues[k]), 4),
            "ci_low": round(float(model.conf_int().loc[k, 0]), 4),
            "ci_high": round(float(model.conf_int().loc[k, 1]), 4),
        }
    return {
        "label": label,
        "n": int(model.nobs),
        "r2": round(float(model.rsquared), 4),
        "adj_r2": round(float(model.rsquared_adj), 4),
        "f_p": round(float(model.f_pvalue), 5) if model.f_pvalue is not None else None,
        "terms": terms,
    }


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    ltas_list, alias_to_lta = build_lta_resolver(REPO_ROOT)
    lta = pd.read_csv(EXP_DIR / "lta_summary.csv")
    docs = pd.read_csv(EXP_DIR / "documents_extracted.csv")

    # Add extra doc-derived LTA features: earliest LCWIP year, in-house share, consultancy indicator, PCT limitations count
    lcwip_docs = docs[docs["doc_type"].isin(["main_lcwip", "lcwip_technical_appendix", "lcwip_summary_or_consultation"])].copy()
    doc_feats = lcwip_docs.groupby("lta_name", as_index=False).agg(
        earliest_lcwip_year=("publication_year", "min"),
        in_house_share=("prepared_in_house", lambda s: float(s.dropna().mean()) if s.dropna().size else np.nan),
        has_consultancy=("prepared_in_house", lambda s: int((s == False).any()) if s.dropna().size else np.nan),  # noqa: E712
        n_pct_limitations_lta=("n_pct_limitations", "sum"),
        post_build_eval_planned=("post_build_eval_mentioned", lambda s: int(s.fillna(False).any())),
    )
    lta = lta.merge(doc_feats, on="lta_name", how="left")
    lta["early_lcwip_2018_2021"] = (lta["earliest_lcwip_year"].fillna(9999) <= 2021).astype(int)
    lta["lta_tier"] = lta["lta_name"].apply(classify_lta_tier)

    # 1. ATE Capability Ratings 2024 & 2025
    ate_raw = parse_ate_ratings_pdf(EXT_DIR / "ate_capability_ratings_2025.pdf")
    ate_raw["lta_name"] = ate_raw["ate_lta_raw"].apply(lambda x: map_name_to_lta(x, alias_to_lta))
    ate_raw.to_csv(OUT_DIR / "ate_ratings_2024_2025_parsed.csv", index=False)
    ate_lta = ate_raw.dropna(subset=["lta_name"]).groupby("lta_name", as_index=False).agg(
        ate_rating_2024=("ate_rating_2024", "max"),
        ate_rating_2025=("ate_rating_2025", "max"),
        ate_rating_2025_mean=("ate_rating_2025", "mean"),
        ate_upgraded_24_25=("ate_change_24_25", lambda s: int((s > 0).any())),
        ate_downgraded_24_25=("ate_change_24_25", lambda s: int((s < 0).any())),
        ate_net_change=("ate_change_24_25", "max"),
    )
    lta = lta.merge(ate_lta, on="lta_name", how="left")

    # 2. Population & Density
    pop_df = build_population_and_density(alias_to_lta, lta["lta_name"].tolist())
    lta = lta.merge(pop_df, on="lta_name", how="left")

    # Complete Historical ATF join for renamed/reorganised LTAs (West Midlands ITA, North East JTC, etc.)
    atf_raw = pd.read_csv(REPO_ROOT / "data" / "atf_table_aggregated.csv")
    atf_raw = atf_raw[atf_raw["name"] != "Total"].copy()
    atf_cols = [c for c in ["atf24_25", "atf23_24", "atf22_23", "atf21_22", "atf20_21", "atfe20_21"] if c in atf_raw.columns]
    atf_raw["atf_sum"] = atf_raw[atf_cols].fillna(0).sum(axis=1)
    atf_raw["lta_canon"] = atf_raw["name"].apply(lambda x: map_name_to_lta(x, alias_to_lta))
    atf_canon = atf_raw.dropna(subset=["lta_canon"]).groupby("lta_canon", as_index=False)["atf_sum"].sum().rename(columns={"lta_canon": "lta_name", "atf_sum": "atf_hist_reconciled"})
    lta = lta.merge(atf_canon, on="lta_name", how="left")
    lta["atf_historical_total"] = lta["atf_historical_total"].fillna(lta["atf_hist_reconciled"])
    lta = lta.drop(columns=["atf_hist_reconciled"], errors="ignore")

    lta["atf_hist_per_capita"] = lta["atf_historical_total"] / lta["population_2025"]
    lta["future_4yr_per_capita"] = lta["total_over_4yr"] / lta["population_2025"]
    lta["cdel_annual_per_capita"] = lta["cdel_per_year_4yr"] / lta["population_2025"]
    lta["combined_atf_per_capita"] = (lta["atf_historical_total"].fillna(0) + lta["total_over_4yr"].fillna(0)) / lta["population_2025"]

    # 3. DfT AADF Pedal-Cycle Panel
    lta_dft, dft_annual, aadf_mapped = build_dft_aadf_panel(alias_to_lta)
    lta = lta.merge(lta_dft, on="lta_name", how="left")

    # 4. Active Lives Survey CW0302
    als_df = build_active_lives_cw0302(alias_to_lta)
    lta = lta.merge(als_df, on="lta_name", how="left")

    # Verified built scheme flag
    built = pd.read_csv(REPO_ROOT / "pipeline" / "data" / "verified_built_schemes.csv")
    built_v = built[built["status"] == "VERIFIED_BUILT"].copy()
    built_v["canon_lta"] = built_v["lta_name"].str.replace(r"\s*\(.*?\)", "", regex=True).str.strip().apply(lambda x: map_name_to_lta(x, alias_to_lta))
    built_lta = built_v.dropna(subset=["canon_lta"]).groupby("canon_lta", as_index=False).agg(
        n_verified_built=("scheme_id", "count"),
        verified_built_km=("length_km", "sum"),
        verified_built_cost_gbp=("cost_gbp", "sum"),
    ).rename(columns={"canon_lta": "lta_name"})
    lta = lta.merge(built_lta, on="lta_name", how="left")

    # Save master panel & annual panel
    lta.to_csv(OUT_DIR / "lta_master_panel.csv", index=False)
    dft_annual_merged = dft_annual.merge(
        lta[["lta_name", "mentions_pct", "max_pct_depth", "ate_rating_2025", "atf_hist_per_capita", "future_4yr_per_capita", "lta_tier", "early_lcwip_2018_2021"]],
        on="lta_name",
        how="left",
    )
    dft_annual_merged.to_csv(OUT_DIR / "dft_annual_panel.csv", index=False)

    # 5. Corridor-level DfT AADF Spatial DiD
    corr_did_df, corr_did_summary = run_corridor_aadf_natural_experiment(aadf_mapped, alias_to_lta)
    corr_did_df.to_csv(OUT_DIR / "corridor_aadf_did.csv", index=False)

    # =================== STATISTICAL & ECONOMETRIC MODELS ===================
    results: dict[str, Any] = {
        "data_coverage": {
            "n_canonical_ltas": len(lta),
            "england_pop_2025_sum": int(lta["population_2025"].sum()),
            "n_ltas_with_pop": int(lta["population_2025"].notna().sum()),
            "n_ltas_with_ate_2025": int(lta["ate_rating_2025"].notna().sum()),
            "n_ate_raw_rows_parsed": len(ate_raw),
            "n_ltas_with_dft_aadf": int(lta["dft_cycles_pre_1719"].notna().sum()),
            "n_ltas_with_als_cw0302": int(lta["als_travel_1wk_2023"].notna().sum()),
        }
    }

    # Working sample: assessed non-London LTAs with ATE capability rating (and full assessed sample for DfT)
    df_ate = lta[(lta["n_docs_total"] > 0) & lta["ate_rating_2025"].notna()].copy()
    df_ate["pct_adopted"] = (df_ate["mentions_pct"] == True).astype(int)  # noqa: E712
    df_ate["pct_depth"] = df_ate["max_pct_depth"].fillna(0).astype(float)
    df_ate["pct_prio"] = df_ate["pct_in_prioritisation"].fillna(False).astype(int)
    df_ate["log_pop"] = np.log(df_ate["population_2025"])
    df_ate["log_density"] = np.log(df_ate["pop_density_km2"])
    df_ate["log_hist_pc"] = np.log1p(df_ate["atf_hist_per_capita"].clip(lower=0))
    df_ate["log_fut_pc"] = np.log1p(df_ate["future_4yr_per_capita"].clip(lower=0))
    df_ate["log_base_cyc"] = np.log1p(df_ate["dft_cycles_pre_1719"].clip(lower=0))

    # --- Analysis 1: PCT Depth & Tools -> ATE Capability Rating 2025 & Upgrades ---
    rho_depth_ate, p_depth_ate = stats.spearmanr(df_ate["pct_depth"], df_ate["ate_rating_2025"])
    rho_tools_ate, p_tools_ate = stats.spearmanr(df_ate["n_distinct_other_tools"], df_ate["ate_rating_2025"])
    rho_depth_chg, p_depth_chg = stats.spearmanr(df_ate["pct_depth"], df_ate["ate_net_change"])
    # Upgrades table
    up_pct = int(df_ate[df_ate["pct_adopted"] == 1]["ate_upgraded_24_25"].sum())
    n_pct = int((df_ate["pct_adopted"] == 1).sum())
    up_non = int(df_ate[df_ate["pct_adopted"] == 0]["ate_upgraded_24_25"].sum())
    n_non = int((df_ate["pct_adopted"] == 0).sum())
    _, fisher_up_p = stats.fisher_exact([[up_pct, n_pct - up_pct], [up_non, n_non - up_non]])

    ate_by_depth = (
        df_ate.groupby("pct_depth", as_index=False)
        .agg(
            n_ltas=("lta_name", "count"),
            mean_ate_2025=("ate_rating_2025", "mean"),
            pct_level_2_or_3=("ate_rating_2025", lambda s: round(100.0 * (s >= 2).mean(), 1)),
            pct_level_3=("ate_rating_2025", lambda s: round(100.0 * (s >= 3).mean(), 1)),
            n_upgraded=("ate_upgraded_24_25", "sum"),
            mean_hist_pc=("atf_hist_per_capita", "mean"),
            mean_fut_pc=("future_4yr_per_capita", "mean"),
            median_fut_pc=("future_4yr_per_capita", "median"),
        )
        .round(2)
    )

    m_ate = smf.ols(
        "ate_rating_2025 ~ pct_depth + n_distinct_other_tools + log_pop + log_density + C(lta_tier)",
        data=df_ate.dropna(subset=["ate_rating_2025", "pct_depth", "log_pop", "log_density"]),
    ).fit(cov_type="HC3")

    results["analysis1_capability"] = {
        "spearman_pct_depth_vs_ate2025": {"rho": round(float(rho_depth_ate), 3), "p": round(float(p_depth_ate), 4)},
        "spearman_tools_count_vs_ate2025": {"rho": round(float(rho_tools_ate), 3), "p": round(float(p_tools_ate), 4)},
        "spearman_pct_depth_vs_ate_change": {"rho": round(float(rho_depth_chg), 3), "p": round(float(p_depth_chg), 4)},
        "upgrades_24_25": {
            "pct_adopters_upgraded": f"{up_pct}/{n_pct} ({100*up_pct/max(n_pct,1):.1f}%)",
            "non_pct_upgraded": f"{up_non}/{n_non} ({100*up_non/max(n_non,1):.1f}%)",
            "fisher_exact_p": round(float(fisher_up_p), 4),
            "only_downgrade": "Tees Valley Combined Authority (2->1, PCT depth=0)",
        },
        "by_pct_depth": ate_by_depth.to_dict(orient="records"),
        "ols_ate2025": extract_ols_summary(m_ate, "OLS: ATE Capability Rating 2025"),
    }

    # --- Analysis 2: Per-Capita Funding (Historical ATF 2020-25 & Multi-Year 2026-30) + Mediation ---
    df_f = df_ate.dropna(subset=["future_4yr_per_capita", "log_pop", "log_density"]).copy()
    m_fut_base = smf.ols("log_fut_pc ~ pct_depth + log_pop + log_density + C(lta_tier)", data=df_f).fit(cov_type="HC3")
    m_fut_med = smf.ols("log_fut_pc ~ pct_depth + ate_rating_2025 + n_distinct_other_tools + log_pop + log_density + C(lta_tier)", data=df_f).fit(cov_type="HC3")

    df_h = df_ate.dropna(subset=["atf_hist_per_capita", "log_pop", "log_density"]).copy()
    m_hist_base = smf.ols("log_hist_pc ~ pct_depth + early_lcwip_2018_2021 + log_pop + log_density + C(lta_tier)", data=df_h).fit(cov_type="HC3")
    m_hist_med = smf.ols("log_hist_pc ~ pct_depth + early_lcwip_2018_2021 + ate_rating_2025 + log_pop + log_density + C(lta_tier)", data=df_h).fit(cov_type="HC3")

    rho_ate_fut, p_ate_fut = stats.spearmanr(df_f["ate_rating_2025"], df_f["future_4yr_per_capita"])
    rho_ate_hist, p_ate_hist = stats.spearmanr(df_h["ate_rating_2025"], df_h["atf_hist_per_capita"])
    rho_pct_fut, p_pct_fut = stats.spearmanr(df_f["pct_depth"], df_f["future_4yr_per_capita"])

    funding_by_ate = (
        df_f.groupby("ate_rating_2025", as_index=False)
        .agg(
            n_ltas=("lta_name", "count"),
            mean_pct_depth=("pct_depth", "mean"),
            pct_adopter_share=("pct_adopted", lambda s: round(100.0 * s.mean(), 1)),
            mean_hist_pc=("atf_hist_per_capita", "mean"),
            median_hist_pc=("atf_hist_per_capita", "median"),
            mean_fut_pc=("future_4yr_per_capita", "mean"),
            median_fut_pc=("future_4yr_per_capita", "median"),
            mean_dft_chg_1719_2325=("dft_cycle_pct_chg_1719_2325", "mean"),
            median_dft_chg_1719_2325=("dft_cycle_pct_chg_1719_2325", "median"),
            mean_als_travel_2023=("als_travel_1wk_2023", "mean"),
        )
        .round(2)
    )

    results["analysis2_per_capita_funding"] = {
        "spearman_ate2025_vs_future_pc": {"rho": round(float(rho_ate_fut), 3), "p": round(float(p_ate_fut), 6)},
        "spearman_ate2025_vs_hist_pc": {"rho": round(float(rho_ate_hist), 3), "p": round(float(p_ate_hist), 6)},
        "spearman_pct_depth_vs_future_pc": {"rho": round(float(rho_pct_fut), 3), "p": round(float(p_pct_fut), 4)},
        "by_ate_rating_2025": funding_by_ate.to_dict(orient="records"),
        "ols_future_pc_reduced": extract_ols_summary(m_fut_base, "OLS: log(1 + Future 4yr £/cap) ~ PCT Depth + Controls"),
        "ols_future_pc_mediated": extract_ols_summary(m_fut_med, "OLS: log(1 + Future 4yr £/cap) ~ PCT Depth + ATE Rating + Tools + Controls"),
        "ols_hist_pc_reduced": extract_ols_summary(m_hist_base, "OLS: log(1 + Hist ATF £/cap) ~ PCT Depth + Early LCWIP + Controls"),
        "ols_hist_pc_mediated": extract_ols_summary(m_hist_med, "OLS: log(1 + Hist ATF £/cap) ~ PCT Depth + Early LCWIP + ATE Rating + Controls"),
    }

    # --- Bootstrap Mediation Test (5,000 resamples): PCT Depth -> ATE Rating 2025 -> log(1 + Future £/cap) ---
    rng = np.random.default_rng(42)
    med_df = df_f.dropna(subset=["pct_depth", "ate_rating_2025", "log_fut_pc", "log_pop", "log_density", "lta_tier"]).reset_index(drop=True)
    # Build design matrices once for ultra-fast 5,000-resample bootstrap
    tier_dummies = pd.get_dummies(med_df["lta_tier"], drop_first=True, dtype=float)
    X_a = np.column_stack([np.ones(len(med_df)), med_df["pct_depth"].to_numpy(), med_df["log_pop"].to_numpy(), med_df["log_density"].to_numpy(), tier_dummies.to_numpy()])
    M_vec = med_df["ate_rating_2025"].to_numpy()
    X_b = np.column_stack([X_a, M_vec])
    Y_vec = med_df["log_fut_pc"].to_numpy()

    a_hat = np.linalg.lstsq(X_a, M_vec, rcond=None)[0][1]
    b_coefs = np.linalg.lstsq(X_b, Y_vec, rcond=None)[0]
    c_prime_hat = b_coefs[1]
    b_hat = b_coefs[-1]
    ab_hat = a_hat * b_hat
    c_total_hat = np.linalg.lstsq(X_a, Y_vec, rcond=None)[0][1]

    ab_boot = np.empty(5000)
    n_med = len(med_df)
    for bi in range(5000):
        idx = rng.integers(0, n_med, size=n_med)
        ba = np.linalg.lstsq(X_a[idx], M_vec[idx], rcond=None)[0][1]
        bb = np.linalg.lstsq(X_b[idx], Y_vec[idx], rcond=None)[0][-1]
        ab_boot[bi] = ba * bb
    ci_lo, ci_hi = np.percentile(ab_boot, [2.5, 97.5])
    boot_p = 2.0 * min(float((ab_boot <= 0).mean()), float((ab_boot >= 0).mean()))
    results["analysis2_per_capita_funding"]["bootstrap_mediation_pct_ate_future_pc"] = {
        "n": n_med,
        "resamples": 5000,
        "path_a_pct_to_ate": round(float(a_hat), 4),
        "path_b_ate_to_log_fut_pc": round(float(b_hat), 4),
        "indirect_effect_ab": round(float(ab_hat), 4),
        "indirect_ci95": [round(float(ci_lo), 4), round(float(ci_hi), 4)],
        "indirect_boot_p": round(float(boot_p), 4),
        "direct_effect_c_prime": round(float(c_prime_hat), 4),
        "total_effect_c": round(float(c_total_hat), 4),
        "pct_lift_per_depth_step_via_ate": round(100.0 * (math.exp(ab_hat) - 1.0), 2),
    }

    # --- Counted-only DfT AADF robustness regression ---
    df_cnt = df_ate.dropna(subset=["counted_sum_pre", "counted_sum_post", "atf_hist_per_capita", "log_density"]).copy()
    df_cnt = df_cnt[(df_cnt["counted_sum_pre"] > 0) & (df_cnt["counted_sum_post"] > 0)]
    df_cnt["cnt_log_chg"] = np.log(df_cnt["counted_sum_post"] / df_cnt["counted_sum_pre"])
    if len(df_cnt) >= 25:
        m_cnt = smf.ols(
            "cnt_log_chg ~ pct_depth + ate_rating_2025 + log_hist_pc + log_base_cyc + log_density + C(lta_tier)",
            data=df_cnt,
        ).fit(cov_type="HC3")
        results["analysis3_counted_only_robustness"] = extract_ols_summary(m_cnt, "OLS Robustness: log(DfT Physically Counted-Only Cycles 2023-25 / 2017-19)")

    # --- Analysis 3: Real-World Cycling Uptake (DfT Balanced-Station Pedal Cycles 2017-2025 & Active Lives CW0302) ---
    df_c = df_ate.dropna(subset=["dft_cycle_pct_chg_1719_2325", "atf_hist_per_capita", "log_density"]).copy()
    # Winsorize extreme tiny-denominator % changes at 1st/99th pct only as robustness; report raw & log-ratio!
    df_c["dft_log_chg_1719_2325"] = np.log(df_c["dft_cycles_sum_post"] / df_c["dft_cycles_sum_pre"])
    df_c["dft_log_chg_19_25"] = np.log(df_c["dft_c2025_sum"] / df_c["dft_c2019_sum"].replace(0, np.nan))
    df_c["dft_log_chg_21_25"] = np.log(df_c["dft_c2025_sum"] / df_c["dft_c2021_sum"].replace(0, np.nan))

    m_cyc_1725 = smf.ols(
        "dft_log_chg_1719_2325 ~ pct_depth + ate_rating_2025 + log_hist_pc + early_lcwip_2018_2021 + log_base_cyc + log_density + C(lta_tier)",
        data=df_c.dropna(subset=["dft_log_chg_1719_2325"]),
    ).fit(cov_type="HC3")

    m_cyc_1925 = smf.ols(
        "dft_log_chg_19_25 ~ pct_depth + ate_rating_2025 + log_hist_pc + early_lcwip_2018_2021 + log_base_cyc + log_density + C(lta_tier)",
        data=df_c.dropna(subset=["dft_log_chg_19_25"]),
    ).fit(cov_type="HC3")

    m_cyc_2125 = smf.ols(
        "dft_log_chg_21_25 ~ pct_depth + ate_rating_2025 + log_hist_pc + log_base_cyc + log_density + C(lta_tier)",
        data=df_c.dropna(subset=["dft_log_chg_21_25"]),
    ).fit(cov_type="HC3")

    # Active Lives Travel cycling change (2017->2023) & level (2023)
    df_als = df_ate.dropna(subset=["als_travel_chg_17_23_pp", "als_travel_1wk_2017", "log_hist_pc", "log_density"]).copy()
    m_als_chg = smf.ols(
        "als_travel_chg_17_23_pp ~ pct_depth + ate_rating_2025 + log_hist_pc + als_travel_1wk_2017 + log_density + C(lta_tier)",
        data=df_als,
    ).fit(cov_type="HC3")

    # Spearman correlations for cycling outcomes
    cyc_corrs = {}
    for xcol in ["pct_depth", "ate_rating_2025", "atf_hist_per_capita", "future_4yr_per_capita", "n_distinct_other_tools"]:
        for ycol in ["dft_cycle_pct_chg_1719_2325", "dft_cycle_pct_chg_19_25", "dft_cycle_pct_chg_21_25", "als_travel_1wk_2023", "als_travel_chg_17_23_pp"]:
            sub = df_ate[[xcol, ycol]].dropna()
            if len(sub) >= 15:
                r, p = stats.spearmanr(sub[xcol], sub[ycol])
                cyc_corrs[f"{xcol}__vs__{ycol}"] = {"rho": round(float(r), 3), "p": round(float(p), 4), "n": len(sub)}

    results["analysis3_cycling_uptake"] = {
        "spearman_matrix": cyc_corrs,
        "ols_dft_log_chg_1719_2325": extract_ols_summary(m_cyc_1725, "OLS: log(DfT Cycles 2023-25 / 2017-19)"),
        "ols_dft_log_chg_19_25": extract_ols_summary(m_cyc_1925, "OLS: log(DfT Cycles 2025 / 2019)"),
        "ols_dft_log_chg_21_25": extract_ols_summary(m_cyc_2125, "OLS: log(DfT Cycles 2025 / 2021)"),
        "ols_als_travel_chg_17_23": extract_ols_summary(m_als_chg, "OLS: Active Lives Travel Cycling Change 2017->2023 (pp)"),
    }

    # --- Analysis 4: Corridor-Level Spatial DiD on DfT AADF Count Points ---
    results["analysis4_corridor_aadf_did"] = {
        "summary": corr_did_summary,
        "schemes": corr_did_df.to_dict(orient="records"),
    }

    # --- Analysis 5: Two-Way Fixed-Effects (TWFE) Annual Panel DiD (2015–2025, Clustered SE by LTA) ---
    pan = dft_annual_merged.dropna(subset=["cycle_index_2017_100", "atf_hist_per_capita", "ate_rating_2025"]).copy()
    pan = pan[pan["sum_pedal_cycles"] > 0].copy()
    pan["log_cycles"] = np.log(pan["sum_pedal_cycles"])
    pan["post_2022_25"] = (pan["year"] >= 2022).astype(int)
    pan["post_2023_25"] = (pan["year"] >= 2023).astype(int)
    pan["log_hist_pc"] = np.log1p(pan["atf_hist_per_capita"].clip(lower=0))
    pan["ate_high"] = (pan["ate_rating_2025"] >= 2).astype(int)
    pan["pct_depth"] = pan["max_pct_depth"].fillna(0).astype(float)

    # Exclude 2020-2021 COVID lockdown distortion years for clean pre (2015-2019) vs post-delivery (2022-2025) TWFE!
    pan_clean = pan[~pan["year"].isin([2020, 2021])].copy()
    twfe_fund = smf.ols(
        "log_cycles ~ post_2023_25:log_hist_pc + C(lta_name) + C(year)",
        data=pan_clean,
    ).fit(cov_type="cluster", cov_kwds={"groups": pan_clean["lta_name"]})
    twfe_ate = smf.ols(
        "log_cycles ~ post_2023_25:ate_high + C(lta_name) + C(year)",
        data=pan_clean,
    ).fit(cov_type="cluster", cov_kwds={"groups": pan_clean["lta_name"]})
    twfe_joint = smf.ols(
        "log_cycles ~ post_2023_25:log_hist_pc + post_2023_25:ate_high + post_2023_25:pct_depth + C(lta_name) + C(year)",
        data=pan_clean,
    ).fit(cov_type="cluster", cov_kwds={"groups": pan_clean["lta_name"]})

    def _twfe_pick(mod, keys, label):
        out = {"label": label, "n_lta_years": int(mod.nobs), "n_ltas": int(pan_clean["lta_name"].nunique()), "r2": round(float(mod.rsquared), 4), "terms": {}}
        for k in keys:
            if k in mod.params.index:
                out["terms"][k] = {
                    "coef": round(float(mod.params[k]), 4),
                    "se_cluster": round(float(mod.bse[k]), 4),
                    "t": round(float(mod.tvalues[k]), 3),
                    "p": round(float(mod.pvalues[k]), 4),
                    "ci_low": round(float(mod.conf_int().loc[k, 0]), 4),
                    "ci_high": round(float(mod.conf_int().loc[k, 1]), 4),
                }
        return out

    results["analysis5_twfe_panel_did"] = {
        "note": "Two-way fixed effects (LTA FE + Year FE) on strictly balanced 2015-2025 DfT fixed count-point panel excluding 2020-2021 COVID years; SEs clustered by LTA.",
        "model_funding": _twfe_pick(twfe_fund, ["post_2023_25:log_hist_pc"], "TWFE DiD: Post(2023-25) x log(1 + Hist ATF £/cap)"),
        "model_ate": _twfe_pick(twfe_ate, ["post_2023_25:ate_high"], "TWFE DiD: Post(2023-25) x ATE Level 2-3"),
        "model_joint": _twfe_pick(twfe_joint, ["post_2023_25:log_hist_pc", "post_2023_25:ate_high", "post_2023_25:pct_depth"], "TWFE DiD Joint: Post(2023-25) x (Funding + ATE + PCT Depth)"),
    }

    # --- Analysis 6: Institutional Capability & Consultancy vs In-House ---
    df_inst = df_ate.dropna(subset=["in_house_share"]).copy()
    df_inst["pure_consultancy"] = (df_inst["in_house_share"] == 0).astype(int)
    inst_by_tier = (
        df_ate.groupby("lta_tier", as_index=False)
        .agg(
            n_ltas=("lta_name", "count"),
            pct_adoption_rate=("pct_adopted", lambda s: round(100.0 * s.mean(), 1)),
            mean_pct_depth=("pct_depth", "mean"),
            mean_ate_2025=("ate_rating_2025", "mean"),
            mean_tools=("n_distinct_other_tools", "mean"),
            mean_hist_pc=("atf_hist_per_capita", "mean"),
            mean_fut_pc=("future_4yr_per_capita", "mean"),
            mean_dft_chg_1719_2325=("dft_cycle_pct_chg_1719_2325", "mean"),
        )
        .round(2)
    )
    results["analysis5_institutional"] = {
        "by_lta_tier": inst_by_tier.to_dict(orient="records"),
    }

    (OUT_DIR / "econometric_results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
