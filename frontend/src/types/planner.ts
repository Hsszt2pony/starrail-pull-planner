export type SpendingTier = "f2p" | "monthly" | "monthly_bp" | "whale";
export type TargetPriority = "must_have" | "nice_to_have" | "avoid";
export type EndgameGoal = "casual" | "full_star" | "low_cycle";
export type LLMProviderName = "deepseek" | "gemini" | "mock";

export interface CatalogCharacter {
  id: string;
  name: string;
  rarity: number;
  element: string;
  element_cn: string;
  path: string;
  path_cn: string;
  icon: string;
  is_beta?: boolean;
  is_enhanced?: boolean;
  has_ex_rank?: boolean;
  ex_rank_name?: string;
  ex_rank_desc?: string;
  aliases: string[];
  roles: string[];
  archetypes: string[];
  sig_light_cone_id: string;
  key_investments: string;
  synergy_ids: string[];
  summary: string;
  kit_summary?: string;
}

export interface CatalogLightCone {
  id: string;
  name: string;
  rarity: number;
  path: string;
  path_cn: string;
  icon: string;
  is_beta?: boolean;
}

export interface BannerEntry {
  version: string;
  phase?: string;
  date_window?: string;
  confidence?: "official" | "beta" | "leak";
  offset_versions: number;
  character_ids: string[];
  satellite_names?: string[];
  note: string;
}

export interface BannerMeta {
  current_version?: string;
  meta_label: string;
  environment_summary: string;
  endgame_modes?: string[];
  retired_modes?: string[];
  free_exchange_shop?: string;
  upcoming_banners: BannerEntry[];
}

export interface ArchetypeSlotRule {
  role_label: string;
  required: boolean;
  core_ids: string[];
  fallback_ids: string[];
  investment_note: string;
}

export interface ArchetypeRule {
  id: string;
  name: string;
  tier?: "active" | "legacy";
  era?: string;
  min_viable_gold?: number;
  min_dominant_gold?: number;
  min_core_slots_required?: number;
  description: string;
  slots?: ArchetypeSlotRule[];
}

export interface CatalogResponse {
  data_version?: string;
  characters: CatalogCharacter[];
  light_cones: CatalogLightCone[];
  archetypes: ArchetypeRule[];
  banners: BannerMeta;
}

export interface OwnedCharacter {
  character_id: string;
  eidolon: number;
  level: number;
  light_cone_id: string | null;
  superimpose: number;
  ex_rank_unlocked?: boolean;
}

export interface OwnedLightCone {
  light_cone_id: string;
  superimpose: number;
  count: number;
}

export interface ResourceState {
  stellar_jade: number;
  star_rail_special_pass: number;
  char_pity: number;
  char_guaranteed: boolean;
  lc_pity: number;
  lc_guaranteed: boolean;
  spending_tier: SpendingTier;
  extra_pulls_per_version: number;
}

export interface PullTarget {
  character_id: string;
  target_eidolon: number;
  want_sig_lc: boolean;
  priority: TargetPriority;
  target_version_offset: number;
  note: string;
}

export interface PlannerPreferences {
  meta_weight: number;
  endgame_goal: EndgameGoal;
  custom_notes: string;
}

export interface ProfilePayload {
  profile_id: string;
  display_name: string;
  owned_characters: OwnedCharacter[];
  owned_light_cones: OwnedLightCone[];
  resources: ResourceState;
  targets: PullTarget[];
  preferences: PlannerPreferences;
  latest_plan_markdown: string;
}

export interface TargetSimulationItem {
  character_id: string;
  character_name: string;
  priority: TargetPriority;
  target_version_offset: number;
  char_copies_needed: number;
  lc_copies_needed: number;
  available_pulls_by_target: number;
  expected_pulls_needed: number;
  p80_pulls_needed: number;
  worst_case_pulls_needed: number;
  success_probability: number;
}

export interface GachaSimulationResponse {
  current_total_pulls: number;
  pulls_per_version: number;
  max_horizon_versions: number;
  total_available_pulls_at_horizon: number;
  must_have_expected_pulls: number;
  must_have_p80_pulls: number;
  must_have_worst_case_pulls: number;
  must_have_all_probability: number;
  all_targets_probability: number;
  target_results: TargetSimulationItem[];
  assumptions_note: string;
}

export type TeamRatingStatus = "dominant" | "viable" | "outdated" | "incomplete" | "missing";

export interface TeamSlotEvaluation {
  role_label: string;
  required: boolean;
  fill_type: "core" | "fallback" | "missing";
  character_id: string | null;
  character_name: string | null;
  character_icon?: string;
  eidolon: number | null;
  level: number | null;
  ex_rank_unlocked?: boolean;
  light_cone_id?: string | null;
  light_cone_name: string | null;
  light_cone_rarity: number | null;
  off_path_light_cone?: boolean;
  superimpose: number | null;
  investment_tag: string;
  gold_cost: number;
  ideal_core_names: string[];
  upcoming_banner_names: string[];
  shared_with_teams?: string[];
  swap_alternatives?: string[];
  investment_note: string;
}

export interface ArchetypeStatus {
  archetype_id: string;
  archetype_name: string;
  tier?: "active" | "legacy";
  era?: string;
  description?: string;
  status: TeamRatingStatus;
  core_slots_filled: number;
  total_slots_filled: number;
  total_slots: number;
  team_gold_cost: number;
  min_viable_gold: number;
  min_dominant_gold: number;
  min_core_slots_required: number;
  verdict_reason: string;
  needs_ex_rank_char_id?: string | null;
  needs_ex_rank_char_name?: string | null;
  overlap_notes?: string[];
  slots: TeamSlotEvaluation[];
  official_recommended_teams: string[];
  owned_dps: string[];
  owned_supports: string[];
  owned_sustains: string[];
  missing_key_suggestions: string[];
}

export interface QilvReadiness {
  ready_level70_plus_count: number;
  tier_label: string;
  element_counts: Record<string, number>;
  path_counts: Record<string, number>;
  weak_coverage_alerts: string[];
}

export interface TargetSynergyHint {
  character_id: string;
  character_name: string;
  priority: TargetPriority;
  owned_teammates: string[];
  recommended_missing_teammates: string[];
  investment_tip: string;
}

export interface BoxDiagnosis {
  total_owned: number;
  five_star_count: number;
  main_dps_count: number;
  support_count: number;
  sustain_count: number;
  active_complete_teams?: number;
  qilv_readiness?: QilvReadiness;
  trailblazer_paths_unlocked?: string[];
  trailblazer_conflict_warnings?: string[];
  archetypes: ArchetypeStatus[];
  key_gaps: string[];
  xp_synergies: TargetSynergyHint[];
}

export interface ModelOverride {
  gemini_api_key?: string;
  gemini_base_url?: string;
  gemini_planner_model?: string;
  gemini_vision_model?: string;
  deepseek_api_key?: string;
  deepseek_base_url?: string;
  deepseek_model?: string;
}

export interface PlanGenerateResponse {
  provider_used: string;
  model_used: string;
  diagnosis: BoxDiagnosis;
  simulation: GachaSimulationResponse;
  plan_markdown: string;
}

export interface ChatMessage {
  role: "user" | "assistant";
  content: string;
}

export interface PlanChatResponse {
  provider_used: string;
  model_used: string;
  reply: string;
}

export interface ParsedCharacterCandidate {
  raw_name: string;
  character_id: string | null;
  matched_name: string | null;
  element_cn?: string | null;
  path_cn?: string | null;
  eidolon: number;
  level: number;
  ex_rank_unlocked?: boolean;
  raw_light_cone_name: string | null;
  light_cone_id: string | null;
  matched_light_cone_name: string | null;
  light_cone_rarity?: number | null;
  superimpose: number;
  confidence: "high" | "medium" | "low";
}

export interface VisionParseResponse {
  model_used: string;
  slices_processed?: number;
  lc_icons_matched?: number;
  trailblazer_expanded_ids?: string[];
  march7th_hint?: boolean;
  characters: ParsedCharacterCandidate[];
  unmatched_notes: string[];
  raw_summary: string;
}

export interface ProviderStatusResponse {
  gemini_configured: boolean;
  deepseek_configured: boolean;
  gemini_planner_model: string;
  gemini_vision_model: string;
  deepseek_model: string;
}
