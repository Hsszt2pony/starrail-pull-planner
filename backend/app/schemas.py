from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field


SpendingTier = Literal["f2p", "monthly", "monthly_bp", "whale"]
TargetPriority = Literal["must_have", "nice_to_have", "avoid"]
EndgameGoal = Literal["casual", "full_star", "low_cycle"]
LLMProviderName = Literal["deepseek", "gemini", "mock"]


# --- Catalog & Meta Schemas ---


class CatalogCharacter(BaseModel):
    id: str
    name: str
    rarity: int
    element: str
    element_cn: str
    path: str
    path_cn: str
    icon: str = ""
    is_beta: bool = False
    is_enhanced: bool = False
    has_ex_rank: bool = False
    ex_rank_name: str = ""
    ex_rank_desc: str = ""
    aliases: list[str] = Field(default_factory=list)
    roles: list[str] = Field(default_factory=list)
    archetypes: list[str] = Field(default_factory=list)
    sig_light_cone_id: str = ""
    key_investments: str = ""
    synergy_ids: list[str] = Field(default_factory=list)
    summary: str = ""
    kit_summary: str = ""


class CatalogLightCone(BaseModel):
    id: str
    name: str
    rarity: int
    path: str
    path_cn: str
    icon: str = ""
    is_beta: bool = False


class BannerEntry(BaseModel):
    version: str
    phase: str = ""
    date_window: str = ""
    confidence: Literal["official", "beta", "leak"] = "official"
    offset_versions: float = 0.0
    character_ids: list[str] = Field(default_factory=list)
    satellite_names: list[str] = Field(default_factory=list)
    note: str = ""


class BannerMeta(BaseModel):
    current_version: str = ""
    meta_label: str = ""
    environment_summary: str = ""
    endgame_modes: list[str] = Field(default_factory=list)
    retired_modes: list[str] = Field(default_factory=list)
    free_exchange_shop: str = ""
    upcoming_banners: list[BannerEntry] = Field(default_factory=list)


class ArchetypeSlotRule(BaseModel):
    role_label: str
    required: bool = False
    require_ex_rank: bool = False
    core_ids: list[str] = Field(default_factory=list)
    fallback_ids: list[str] = Field(default_factory=list)
    investment_note: str = ""


class ArchetypeRule(BaseModel):
    id: str
    name: str
    tier: Literal["active", "legacy"] = "active"
    era: str = ""
    min_viable_gold: int = 4
    min_dominant_gold: int = 7
    min_core_slots_required: int = 3
    description: str
    slots: list[ArchetypeSlotRule] = Field(default_factory=list)


class CatalogResponse(BaseModel):
    data_version: str = ""
    characters: list[CatalogCharacter]
    light_cones: list[CatalogLightCone]
    archetypes: list[ArchetypeRule]
    banners: BannerMeta


# --- Player Box, Resources & Targets ---


class OwnedCharacter(BaseModel):
    character_id: str
    eidolon: int = Field(0, ge=0, le=6)
    level: int = Field(80, ge=1, le=80)
    light_cone_id: str | None = None
    superimpose: int = Field(1, ge=1, le=5)
    ex_rank_unlocked: bool = False


class OwnedLightCone(BaseModel):
    light_cone_id: str
    superimpose: int = Field(1, ge=1, le=5)
    count: int = Field(1, ge=1, le=20)


class ResourceState(BaseModel):
    stellar_jade: int = Field(0, ge=0, le=500000)
    star_rail_special_pass: int = Field(0, ge=0, le=5000)
    char_pity: int = Field(0, ge=0, le=89)
    char_guaranteed: bool = False
    lc_pity: int = Field(0, ge=0, le=79)
    lc_guaranteed: bool = False
    spending_tier: SpendingTier = "monthly"
    extra_pulls_per_version: int = Field(0, ge=0, le=1000)


class PullTarget(BaseModel):
    character_id: str
    target_eidolon: int = Field(0, ge=0, le=6)
    want_sig_lc: bool = False
    priority: TargetPriority = "must_have"
    target_version_offset: float = Field(0.5, ge=0.0, le=6.0)
    note: str = ""


class PlannerPreferences(BaseModel):
    meta_weight: int = Field(50, ge=0, le=100)
    endgame_goal: EndgameGoal = "full_star"
    custom_notes: str = ""


class ProfilePayload(BaseModel):
    profile_id: str = "default"
    display_name: str = "开拓者"
    owned_characters: list[OwnedCharacter] = Field(default_factory=list)
    owned_light_cones: list[OwnedLightCone] = Field(default_factory=list)
    resources: ResourceState = Field(default_factory=ResourceState)
    targets: list[PullTarget] = Field(default_factory=list)
    preferences: PlannerPreferences = Field(default_factory=PlannerPreferences)
    latest_plan_markdown: str = ""


# --- Simulation & Diagnosis Schemas ---


class TargetSimulationItem(BaseModel):
    character_id: str
    character_name: str
    priority: TargetPriority
    target_version_offset: float
    char_copies_needed: int
    lc_copies_needed: int
    available_pulls_by_target: int
    expected_pulls_needed: int
    p80_pulls_needed: int
    worst_case_pulls_needed: int
    success_probability: float  # 0.0 to 1.0


class GachaSimulationRequest(BaseModel):
    owned_characters: list[OwnedCharacter] = Field(default_factory=list)
    resources: ResourceState = Field(default_factory=ResourceState)
    targets: list[PullTarget] = Field(default_factory=list)


class GachaSimulationResponse(BaseModel):
    current_total_pulls: int
    pulls_per_version: int
    max_horizon_versions: float
    total_available_pulls_at_horizon: int
    must_have_expected_pulls: int
    must_have_p80_pulls: int
    must_have_worst_case_pulls: int
    must_have_all_probability: float
    all_targets_probability: float
    target_results: list[TargetSimulationItem] = Field(default_factory=list)
    assumptions_note: str = ""


TeamRatingStatus = Literal["dominant", "viable", "outdated", "incomplete", "missing"]


class TeamSlotEvaluation(BaseModel):
    role_label: str
    required: bool = False
    fill_type: Literal["core", "fallback", "missing"] = "missing"
    character_id: str | None = None
    character_name: str | None = None
    character_icon: str = ""
    eidolon: int | None = None
    level: int | None = None
    ex_rank_unlocked: bool = False
    light_cone_id: str | None = None
    light_cone_name: str | None = None
    light_cone_rarity: int | None = None
    off_path_light_cone: bool = False
    superimpose: int | None = None
    investment_tag: str = ""
    gold_cost: int = 0
    ideal_core_names: list[str] = Field(default_factory=list)
    upcoming_banner_names: list[str] = Field(default_factory=list)
    shared_with_teams: list[str] = Field(default_factory=list)
    swap_alternatives: list[str] = Field(default_factory=list)
    investment_note: str = ""


class ArchetypeStatus(BaseModel):
    archetype_id: str
    archetype_name: str
    tier: Literal["active", "legacy"] = "active"
    era: str = ""
    description: str = ""
    status: TeamRatingStatus = "missing"
    core_slots_filled: int = 0
    total_slots_filled: int = 0
    total_slots: int = 4
    team_gold_cost: int = 0
    min_viable_gold: int = 4
    min_dominant_gold: int = 7
    min_core_slots_required: int = 3
    verdict_reason: str = ""
    needs_ex_rank_char_id: str | None = None
    needs_ex_rank_char_name: str | None = None
    overlap_notes: list[str] = Field(default_factory=list)
    slots: list[TeamSlotEvaluation] = Field(default_factory=list)
    official_recommended_teams: list[str] = Field(default_factory=list)
    owned_dps: list[str] = Field(default_factory=list)
    owned_supports: list[str] = Field(default_factory=list)
    owned_sustains: list[str] = Field(default_factory=list)
    missing_key_suggestions: list[str] = Field(default_factory=list)


class QilvReadiness(BaseModel):
    ready_level70_plus_count: int = 0
    tier_label: str = ""
    element_counts: dict[str, int] = Field(default_factory=dict)
    path_counts: dict[str, int] = Field(default_factory=dict)
    weak_coverage_alerts: list[str] = Field(default_factory=list)


class TargetSynergyHint(BaseModel):
    character_id: str
    character_name: str
    priority: TargetPriority
    owned_teammates: list[str] = Field(default_factory=list)
    recommended_missing_teammates: list[str] = Field(default_factory=list)
    investment_tip: str = ""


class BoxDiagnosis(BaseModel):
    total_owned: int
    five_star_count: int
    main_dps_count: int
    support_count: int
    sustain_count: int
    active_complete_teams: int = 0
    qilv_readiness: QilvReadiness = Field(default_factory=QilvReadiness)
    trailblazer_paths_unlocked: list[str] = Field(default_factory=list)
    trailblazer_conflict_warnings: list[str] = Field(default_factory=list)
    archetypes: list[ArchetypeStatus] = Field(default_factory=list)
    key_gaps: list[str] = Field(default_factory=list)
    xp_synergies: list[TargetSynergyHint] = Field(default_factory=list)


# --- LLM Planner, Chat & Vision Schemas ---


class ModelOverride(BaseModel):
    gemini_api_key: str | None = None
    gemini_base_url: str | None = None
    gemini_planner_model: str | None = None
    gemini_vision_model: str | None = None
    deepseek_api_key: str | None = None
    deepseek_base_url: str | None = None
    deepseek_model: str | None = None


class PlanGenerateRequest(BaseModel):
    profile: ProfilePayload
    provider: LLMProviderName = "mock"
    model_override: ModelOverride | None = None


class PlanGenerateResponse(BaseModel):
    provider_used: str
    model_used: str
    diagnosis: BoxDiagnosis
    simulation: GachaSimulationResponse
    plan_markdown: str


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class PlanChatRequest(BaseModel):
    profile: ProfilePayload
    plan_markdown: str = ""
    history: list[ChatMessage] = Field(default_factory=list)
    message: str
    provider: LLMProviderName = "mock"
    model_override: ModelOverride | None = None


class PlanChatResponse(BaseModel):
    provider_used: str
    model_used: str
    reply: str


class ParsedCharacterCandidate(BaseModel):
    raw_name: str
    character_id: str | None = None
    matched_name: str | None = None
    element_cn: str | None = None
    path_cn: str | None = None
    eidolon: int = Field(0, ge=0, le=6)
    level: int = Field(80, ge=1, le=80)
    ex_rank_unlocked: bool = False
    raw_light_cone_name: str | None = None
    light_cone_id: str | None = None
    matched_light_cone_name: str | None = None
    light_cone_rarity: int | None = None
    superimpose: int = Field(1, ge=1, le=5)
    confidence: Literal["high", "medium", "low"] = "medium"


class VisionParseResponse(BaseModel):
    model_used: str
    slices_processed: int = 1
    lc_icons_matched: int = 0
    trailblazer_expanded_ids: list[str] = Field(default_factory=list)
    march7th_hint: bool = False
    characters: list[ParsedCharacterCandidate] = Field(default_factory=list)
    unmatched_notes: list[str] = Field(default_factory=list)
    raw_summary: str = ""


class ProviderStatusResponse(BaseModel):
    gemini_configured: bool
    deepseek_configured: bool
    gemini_planner_model: str
    gemini_vision_model: str
    deepseek_model: str
