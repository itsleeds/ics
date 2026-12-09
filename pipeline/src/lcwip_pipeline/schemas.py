"""Strict Pydantic v2 schemas for refactored LCWIP extraction, parsing, and benchmarking."""

from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, Field, ConfigDict


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


DocType = Literal[
    "main_lcwip",
    "lcwip_technical_appendix",
    "lcwip_summary_or_consultation",
    "local_transport_plan",
    "active_travel_strategy",
    "national_guidance",
    "meeting_minutes_or_admin",
    "other",
]

DocStatus = Literal[
    "adopted",
    "final",
    "draft",
    "consultation",
    "updated_edition",
    "unknown",
]

PCTUsageDepth = Literal[0, 1, 2, 3, 4]
# 0 = None (no valid Propensity to Cycle Tool mention; ignores Primary Care Trust etc.)
# 1 = Passing mention (named in background/glossary/bibliography without substantive application)
# 2 = Contextual evidence / data input (cited to illustrate baseline/potential cycling demand or maps)
# 3 = Network design & corridor mapping (PCT desire lines / route network used to define or validate corridors)
# 4 = Core prioritisation & funding framework (PCT directly integrated into scoring/ranking matrix or business case/BCR)

PCTScenario = Literal[
    "Baseline",
    "Government Target",
    "Go Dutch",
    "E-bike",
    "Go Cambridge",
    "Gender Equality",
    "Near Market",
    "School Travel",
]

PCTLayer = Literal[
    "zones",
    "desire_lines",
    "route_network",
    "lsoa",
    "msoa",
    "commute",
    "schools",
]

PCTRole = Literal[
    "background_context",
    "demand_baseline",
    "corridor_identification",
    "desire_line_validation",
    "network_alignment",
    "prioritisation_scoring",
    "business_case_bcr",
    "funding_bid",
    "public_engagement",
]

ToolCategory = Literal[
    "open_active_travel_tool",
    "dft_or_ate_official_tool",
    "design_or_audit_tool",
    "commercial_transport_model",
    "gis_or_spatial_network",
    "crowdsourced_or_sensor_data",
    "census_or_national_dataset",
    "consultancy_bespoke_tool",
    "other",
]


class EvidenceQuote(StrictModel):
    page: Optional[int] = Field(
        default=None,
        description="1-based PDF page number from <!-- PAGE N --> marker where quote appears.",
    )
    quote: str = Field(
        description="Exact verbatim short quote (10-45 words) copied directly from the document text.",
    )


class ToolMention(StrictModel):
    tool_name: str = Field(
        description="Name of the planning tool, model, audit framework, or key spatial dataset (e.g. 'CycleStreets', 'AMAT', 'WRAT', 'ATE Route Check Tool', 'Strava Metro', 'LTN 1/20', 'Space Syntax', 'TRACC', 'Census 2011', 'STATS19')."
    )
    category: ToolCategory = Field(description="Canonical category of the tool or data source.")
    role_in_plan: str = Field(
        description="Concise 1-sentence description of how this tool or dataset was used in the document."
    )
    page: Optional[int] = Field(default=None, description="1-based page number of primary mention.")


class PriorityCorridor(StrictModel):
    corridor_code: Optional[str] = Field(
        default=None,
        description="Route/corridor ID from plan if given (e.g. 'C1', 'CR04', 'Route 3').",
    )
    corridor_name: str = Field(
        description="Named cycle route, corridor, or scheme (e.g. 'A64 York Road Cycle Superhighway', 'Abingdon to Oxford Corridor')."
    )
    settlement: Optional[str] = Field(
        default=None, description="Town, city, or borough served by this corridor."
    )
    road_or_endpoints: Optional[str] = Field(
        default=None, description="Key roads, junctions, or origin-destination endpoints if stated."
    )
    priority_tier: Literal["high_or_phase1", "medium_or_phase2", "long_term", "unranked"] = Field(
        default="unranked",
        description="Priority tier or delivery phase assigned in the plan.",
    )
    length_km: Optional[float] = Field(default=None, description="Corridor length in km if stated.")
    estimated_cost_gbp: Optional[float] = Field(
        default=None, description="Estimated capital cost in GBP if stated (numeric, e.g. 2500000 for £2.5m)."
    )
    pct_linked: bool = Field(
        description="True ONLY if the document links this specific corridor/scheme to PCT demand, PCT desire lines, or a PCT-informed priority score."
    )
    pct_link_detail: Optional[str] = Field(
        default=None,
        description="Short explanation of how PCT informed this corridor (e.g. 'Top 10% Go Dutch corridor', 'scored 5/5 on PCT potential').",
    )
    delivery_status_in_doc: Optional[str] = Field(
        default=None,
        description="Status mentioned in the plan (e.g. 'funded via ATF4', 'in construction', 'proposed', 'completed').",
    )
    page: Optional[int] = Field(default=None, description="1-based page number where corridor is listed.")


class Pass1Metadata(StrictModel):
    report_title: Optional[str] = Field(default=None, description="Full official title of the document.")
    doc_type: DocType = Field(description="Document classification.")
    doc_status: DocStatus = Field(default="unknown", description="Adoption/draft status.")
    publication_year: Optional[int] = Field(
        default=None, description="4-digit publication year (e.g. 2023), or null if unstated."
    )
    publication_date: Optional[str] = Field(
        default=None, description="Publication date string as stated (e.g. 'March 2024' or '2024-03-15')."
    )
    local_authorities_covered: list[str] = Field(
        default_factory=list,
        description="Local authorities, boroughs, districts, counties, or combined authorities covered by this document.",
    )
    transport_authority_name: Optional[str] = Field(
        default=None,
        description="Primary Local Transport Authority (County, Unitary, Combined Authority, or TfL) responsible for the plan.",
    )
    authors_or_consultancies: list[str] = Field(
        default_factory=list,
        description="Organisations/consultancies authoring or supporting the plan (e.g. 'AtkinsRealis', 'AECOM', 'WSP', 'PJA', 'Sustrans', 'Mott MacDonald', 'Systra', 'Sweco', 'Stantec', 'City Science', or council name if in-house).",
    )
    prepared_in_house: Optional[bool] = Field(
        default=None,
        description="True if authored solely in-house by council/LTA staff; False if external consultancy involved; null if unclear.",
    )
    is_multipart_package: Optional[bool] = Field(
        default=None,
        description="True if document explicitly references separate LCWIP appendices, technical annexes, or companion volumes.",
    )
    linked_appendices: list[str] = Field(
        default_factory=list,
        description="Names of separate appendices or companion documents referenced.",
    )
    proposed_cycle_network_km: Optional[float] = Field(
        default=None, description="Total proposed cycle network length in kilometres (numeric) if explicitly stated."
    )
    proposed_cycle_routes_count: Optional[int] = Field(
        default=None, description="Total number of proposed cycle routes/corridors if explicitly stated."
    )
    proposed_walking_zones_or_routes_count: Optional[int] = Field(
        default=None, description="Total number of proposed walking zones/corridors if explicitly stated."
    )
    total_estimated_cost_gbp: Optional[float] = Field(
        default=None,
        description="Total estimated capital cost of the proposed LCWIP network in GBP (numeric, e.g. 45000000 for £45m).",
    )
    cost_verbatim: Optional[str] = Field(
        default=None, description="Verbatim cost statement from document if present."
    )
    funding_sources_mentioned: list[str] = Field(
        default_factory=list,
        description="Funding programmes mentioned (e.g. 'Active Travel Fund', 'ATF', 'CRSTS', 'Transforming Cities Fund', 'Levelling Up Fund', 'Section 106', 'CIL', 'BSIP').",
    )


class Pass2PCTAndTools(StrictModel):
    mentions_pct: bool = Field(
        description="True ONLY if the document genuinely mentions the Propensity to Cycle Tool (PCT / pct.bike). Must be False if 'PCT' only refers to Primary Care Trust, percentage, or unrelated acronym."
    )
    pct_disambiguation_note: Optional[str] = Field(
        default=None,
        description="Note if 'PCT' appeared with a non-cycling meaning (e.g. Primary Care Trust) or was only inferred via a figure/caption.",
    )
    pct_usage_depth: PCTUsageDepth = Field(
        description="0=None, 1=Passing mention, 2=Contextual evidence/data input, 3=Network design & corridor mapping, 4=Core prioritisation scoring & funding/business case framework."
    )
    pct_scenarios_used: list[PCTScenario] = Field(
        default_factory=list,
        description="Explicitly referenced PCT scenarios.",
    )
    pct_layers_used: list[PCTLayer] = Field(
        default_factory=list,
        description="Explicitly referenced PCT spatial layers or trip purposes.",
    )
    pct_roles: list[PCTRole] = Field(
        default_factory=list,
        description="Specific planning roles fulfilled by the PCT in this document.",
    )
    pct_desire_lines_used: Optional[bool] = Field(
        default=None,
        description="True if PCT-generated desire lines were specifically used; False if not; null if PCT not mentioned.",
    )
    pct_in_prioritisation: Optional[bool] = Field(
        default=None,
        description="True if PCT outputs were directly integrated into the route prioritisation matrix, scoring, or ranking.",
    )
    pct_prioritisation_detail: Optional[str] = Field(
        default=None,
        description="Exact weighting, score criteria, or mechanism by which PCT entered prioritisation (e.g. '25% weight in effectiveness score').",
    )
    how_pct_was_used: Optional[str] = Field(
        default=None,
        description="Concise 2-4 sentence evidence-grounded synthesis of how PCT was used.",
    )
    pct_limitations_or_critiques: list[str] = Field(
        default_factory=list,
        description="Explicit limitations, caveats, or critiques of the PCT raised by the document authors (e.g. 'relies on 2011 Census', 'commute-only excludes leisure/utility trips', 'underestimates rural demand', 'post-COVID homeworking shifts').",
    )
    pct_evidence_quotes: list[EvidenceQuote] = Field(
        default_factory=list,
        description="Up to 3 short verbatim quotes (copied EXACTLY from the text) demonstrating PCT usage, depth, or limitations.",
    )
    other_tools_and_datasets: list[ToolMention] = Field(
        default_factory=list,
        description="All OTHER transport/active-travel planning tools, audit frameworks, models, and key datasets used in the plan (exclude PCT itself).",
    )
    custom_tools_developed: Optional[str] = Field(
        default=None,
        description="Description of any bespoke/custom analytical tool developed specifically for this plan, or null.",
    )


class Pass3Corridors(StrictModel):
    priority_corridors: list[PriorityCorridor] = Field(
        default_factory=list,
        description="Up to 12 highest-priority named cycle corridors/routes/schemes from the plan, prioritizing those linked to PCT or Phase 1/High priority delivery.",
    )
    post_build_evaluation_mentioned: bool = Field(
        default=False,
        description="True if the plan specifies a monitoring & evaluation (M&E) plan, cycle counters, or post-build assessment framework.",
    )
    monitoring_methods: list[str] = Field(
        default_factory=list,
        description="Monitoring/evaluation data sources mentioned (e.g. 'Automatic Cycle Counters', 'Vivacity sensors', 'Strava Metro', 'manual counts', 'Active Lives Survey').",
    )


class FullDocumentExtraction(StrictModel):
    doc_id: str
    model_id: str
    schema_version: str = "2026.4-local-basalt"
    metadata: Pass1Metadata
    pct_and_tools: Pass2PCTAndTools
    corridors: Pass3Corridors
    quote_verification: list[dict] = Field(default_factory=list)
    deterministic_signals: dict = Field(default_factory=dict)
    disagreement_flags: list[str] = Field(default_factory=list)
    telemetry: dict = Field(default_factory=dict)
