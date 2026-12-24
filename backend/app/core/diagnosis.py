from __future__ import annotations

from collections import Counter

from app.core.catalog import GameCatalog
from app.core.trailblazer import get_effective_owned_ids
from app.schemas import (
    ArchetypeRule,
    ArchetypeStatus,
    BoxDiagnosis,
    OwnedCharacter,
    PullTarget,
    QilvReadiness,
    TargetSynergyHint,
    TeamRatingStatus,
    TeamSlotEvaluation,
)

CORE_ELEMENTS = ("物理", "火", "冰", "雷", "风", "量子", "虚数")
CORE_PATHS = ("欢愉", "记忆", "同谐", "毁灭", "巡猎", "智识", "虚无", "存护", "丰饶")
MODERN_TOP_SUPPORTS = {"1512", "1515", "1602", "1502", "1415", "1403", "1412", "1321", "1507"}
MODERN_TOP_SUSTAINS = {"1503", "1513", "1409", "1414", "1222"}

# Standard 5-star characters and standard/Herta 5-star light cones do not inflate limited gold cost.
STANDARD_FIVE_STAR_CHAR_IDS = {"1003", "1004", "1101", "1104", "1107", "1209", "1211"}
STANDARD_FIVE_STAR_LC_IDS = {"23000", "23002", "23003", "23004", "23005", "23012", "23013"}
FREE_E0_LIMITED_CHAR_IDS = {"1515"}  # 4.8 活动免费白送耀嘉音本体


def _is_limited_five_star_lc(lc_id: str | None, catalog: GameCatalog) -> bool:
    if not lc_id:
        return False
    lc = catalog.light_cones_by_id.get(lc_id)
    if not lc or lc.rarity < 5:
        return False
    if lc.id.startswith("24") or lc.id in STANDARD_FIVE_STAR_LC_IDS:
        return False
    return True


def _compute_member_gold_and_tag(
    owned: OwnedCharacter,
    catalog: GameCatalog,
) -> tuple[int, str, str | None, int | None, bool]:
    """Return (limited_gold_cost, investment_tag, lc_name, lc_rarity, off_path_lc)."""
    char = catalog.characters_by_id.get(owned.character_id)
    lc = catalog.light_cones_by_id.get(owned.light_cone_id) if owned.light_cone_id else None
    lc_name = lc.name if lc else None
    lc_rarity = lc.rarity if lc else None
    off_path = bool(char and lc and lc.path != char.path)

    # Off-path 5-star light cones (e.g., DHPT borrowing Acheron's 635 ATK LC as a stat stick)
    # should NOT inflate this character's dedicated signature LC gold cost.
    is_lim_lc = (not off_path) and _is_limited_five_star_lc(owned.light_cone_id, catalog)
    lc_gold = owned.superimpose if is_lim_lc else 0
    lc_num = owned.superimpose if is_lim_lc else 0
    ex_suffix = "·奇缘" if (owned.ex_rank_unlocked and char and char.has_ex_rank) else ""
    stat_stick_suffix = "(借白值)" if off_path else ""

    if not char or char.rarity < 5:
        return lc_gold, f"{owned.eidolon}魂(4★){stat_stick_suffix}", lc_name, lc_rarity, off_path

    if char.id.startswith("80"):
        return lc_gold, f"免费{owned.eidolon}魂{stat_stick_suffix}", lc_name, lc_rarity, off_path

    if char.id in STANDARD_FIVE_STAR_CHAR_IDS:
        return lc_gold, f"常驻{owned.eidolon}+{lc_num}{stat_stick_suffix}", lc_name, lc_rarity, off_path

    if char.id in FREE_E0_LIMITED_CHAR_IDS:
        char_gold = owned.eidolon
        tag = f"白送0+{lc_num}" if owned.eidolon == 0 else f"{owned.eidolon}+{lc_num}"
        return char_gold + lc_gold, f"{tag}{stat_stick_suffix}", lc_name, lc_rarity, off_path

    char_gold = 1 + owned.eidolon
    return char_gold + lc_gold, f"{owned.eidolon}+{lc_num}{ex_suffix}{stat_stick_suffix}", lc_name, lc_rarity, off_path


def _evaluate_qilv_readiness(
    owned_characters: list[OwnedCharacter],
    catalog: GameCatalog,
) -> QilvReadiness:
    """Evaluate readiness for 5.0 permanent mode '我见奇旅' (8-24 units + Ban mechanics)."""
    ready_chars = [item for item in owned_characters if item.level >= 70]
    ready_count = len(ready_chars)

    if ready_count >= 24:
        tier_label = f"已达最高档 24 人练度门槛（共 {ready_count} 名 Lv.70+ 角色）"
    elif ready_count >= 16:
        tier_label = f"已达中高档 16 人门槛（{ready_count} 名 Lv.70+，距最高档 24 人还差 {24 - ready_count} 人）"
    elif ready_count >= 8:
        tier_label = f"已达入门 8 人门槛（{ready_count} 名 Lv.70+，距高难多队门槛仍需拉升练度池）"
    else:
        tier_label = f"Lv.70+ 角色仅 {ready_count} 名（距「我见奇旅」基础 8 人编队还差 {8 - ready_count} 人）"

    el_counter: Counter[str] = Counter({el: 0 for el in CORE_ELEMENTS})
    path_counter: Counter[str] = Counter({p: 0 for p in CORE_PATHS})

    for item in ready_chars:
        char = catalog.characters_by_id.get(item.character_id)
        if not char:
            continue
        el_counter[char.element_cn] += 1
        path_counter[char.path_cn] += 1

    alerts: list[str] = []
    if ready_count == 0:
        alerts.append("尚未录入 Lv.70+ 角色，请先录入 Box 以评估「我见奇旅」8~24 人编队深度与 Ban 位抗性。")
    else:
        weak_els = [el for el in CORE_ELEMENTS if el_counter[el] <= 2]
        if weak_els:
            alerts.append(f"属性厚度偏薄（Lv.70+ ≤2人）：{'、'.join(weak_els)}——遇「我见奇旅」属性限制或优势期可能受限。")
        if path_counter["存护"] + path_counter["丰饶"] < 4:
            alerts.append("Lv.70+ 存护/丰饶生存位总数偏少（<4 名），多队连战或单生存命途被 Ban 时容错偏低。")
        if path_counter["欢愉"] == 0 and path_counter["记忆"] <= 1:
            alerts.append("4.x 欢愉与记忆命途高练角色稀缺，面对 4.8~5.0 新环境与命途轮换压力较大。")
        if not alerts:
            alerts.append("高练角色池厚度与属性/命途覆盖较均衡，应对「我见奇旅」多队连战与 Ban 位轮换容错率良好。")

    return QilvReadiness(
        ready_level70_plus_count=ready_count,
        tier_label=tier_label,
        element_counts=dict(el_counter),
        path_counts=dict(path_counter),
        weak_coverage_alerts=alerts,
    )


def _evaluate_archetype(
    rule: ArchetypeRule,
    owned_map: dict[str, OwnedCharacter],
    effective_owned_ids: set[str],
    tb_level: int,
    banner_char_ids: set[str],
    catalog: GameCatalog,
    globally_used_by: dict[str, str] | None = None,
) -> tuple[ArchetypeStatus, list[str], list[str]]:
    """Evaluate a single 4-slot archetype with exact eidolon/gold-cost thresholds and cross-team conflict avoidance.

    Returns (ArchetypeStatus, used_trailblazer_ids_if_viable_or_dominant, assigned_member_ids_if_active).
    """
    globally_used_by = globally_used_by or {}
    used_in_team: set[str] = set()
    slot_evals: list[TeamSlotEvaluation] = []
    core_slots_filled = 0
    total_slots_filled = 0
    team_gold_cost = 0
    primary_dps_filled = False
    missing_required_ex_rank_ids: list[str] = []
    missing_required_ex_rank_names: list[str] = []

    owned_dps: list[str] = []
    owned_supports: list[str] = []
    owned_sustains: list[str] = []
    missing_suggestions: list[str] = []
    overlap_notes: list[str] = []
    tb_ids_used: list[str] = []

    def _get_effective_owned(cid: str) -> OwnedCharacter | None:
        if cid in owned_map:
            return owned_map[cid]
        if cid in effective_owned_ids and cid.startswith("80"):
            return OwnedCharacter(character_id=cid, eidolon=6, level=tb_level)
        return None

    def _pick_best(candidate_ids: list[str]) -> tuple[OwnedCharacter | None, list[str]]:
        """Pick best candidate, strongly preferring characters not already locked by another active team,
        while also collecting flexible owned swap alternatives instead of rigidly failing."""
        best_item: OwnedCharacter | None = None
        best_score: tuple[int, int, int, int] = (-1, -1, -1, -1)
        all_owned_names: list[str] = []

        for rank_idx, cid in enumerate(candidate_ids):
            if cid in used_in_team:
                continue
            item = _get_effective_owned(cid)
            if not item:
                continue
            all_owned_names.append(catalog.get_character_name(cid))
            gold, _, _, _, _ = _compute_member_gold_and_tag(item, catalog)
            unused_flag = 1 if cid not in globally_used_by else 0
            # Strongly prefer non-overlapping teammates so multi-team modes (异相仲裁 / 混沌 / 奇旅) stay conflict-free
            score = (unused_flag, gold, item.eidolon, -rank_idx)
            if score > best_score:
                best_score = score
                best_item = item

        swaps = [n for n in all_owned_names if not best_item or n != catalog.get_character_name(best_item.character_id)]
        return best_item, swaps

    for slot_idx, slot in enumerate(rule.slots):
        ideal_names = [catalog.get_character_name(cid) for cid in slot.core_ids]
        banner_names = [catalog.get_character_name(cid) for cid in slot.core_ids if cid in banner_char_ids]

        picked, core_swaps = _pick_best(slot.core_ids)
        fill_type = "core"
        fb_swaps: list[str] = []
        if picked is None:
            picked, fb_swaps = _pick_best(slot.fallback_ids)
            fill_type = "fallback" if picked is not None else "missing"
        else:
            # Also gather unused fallback options as flexible swaps in case of multi-team sharing
            for fcid in slot.fallback_ids:
                if fcid not in used_in_team and fcid != picked.character_id and _get_effective_owned(fcid):
                    fname = catalog.get_character_name(fcid)
                    if fname not in core_swaps:
                        fb_swaps.append(fname)

        swap_alternatives = [*core_swaps, *fb_swaps][:3]

        if picked is not None:
            used_in_team.add(picked.character_id)
            total_slots_filled += 1
            if fill_type == "core":
                core_slots_filled += 1
            if slot_idx == 0 and fill_type == "core":
                primary_dps_filled = True
            if picked.character_id.startswith("80"):
                tb_ids_used.append(picked.character_id)

            gold, tag, lc_name, lc_rarity, off_path_lc = _compute_member_gold_and_tag(picked, catalog)
            team_gold_cost += gold
            char_obj = catalog.characters_by_id.get(picked.character_id)
            char_name = char_obj.name if char_obj else picked.character_id
            char_icon = char_obj.icon if char_obj else ""
            display_label = f"{char_name}({tag})"

            shared_teams: list[str] = []
            if picked.character_id in globally_used_by and rule.tier == "active":
                other_team = globally_used_by[picked.character_id]
                shared_teams.append(other_team)
                alt_hint = f"，多路本可灵活换成 {' / '.join(swap_alternatives)}" if swap_alternatives else ""
                overlap_notes.append(f"「{char_name}」与「{other_team}」共用{alt_hint}")

            if slot.require_ex_rank and not picked.ex_rank_unlocked:
                missing_required_ex_rank_ids.append(picked.character_id)
                missing_required_ex_rank_names.append(char_name)

            if slot_idx == 0:
                owned_dps.append(display_label)
            elif "生存" in slot.role_label:
                owned_sustains.append(display_label)
            else:
                owned_supports.append(display_label)

            if fill_type == "fallback" and slot.required and ideal_names:
                missing_suggestions.append(
                    f"{slot.role_label}缺核心「{'/'.join(ideal_names[:2])}」（当前用 {char_name} 平替，战力受损）"
                )

            slot_evals.append(
                TeamSlotEvaluation(
                    role_label=slot.role_label,
                    required=slot.required,
                    fill_type=fill_type,
                    character_id=picked.character_id,
                    character_name=char_name,
                    character_icon=char_icon,
                    eidolon=picked.eidolon,
                    level=picked.level,
                    ex_rank_unlocked=picked.ex_rank_unlocked,
                    light_cone_id=picked.light_cone_id,
                    light_cone_name=lc_name,
                    light_cone_rarity=lc_rarity,
                    off_path_light_cone=off_path_lc,
                    superimpose=picked.superimpose if lc_name else None,
                    investment_tag=tag,
                    gold_cost=gold,
                    ideal_core_names=ideal_names,
                    upcoming_banner_names=banner_names,
                    shared_with_teams=shared_teams,
                    swap_alternatives=swap_alternatives,
                    investment_note=slot.investment_note,
                )
            )
        else:
            if rule.tier == "active" and ideal_names:
                hint_names = [
                    f"{n}（近期有池）" if n in banner_names else n
                    for n in ideal_names[:2]
                ]
                missing_suggestions.append(f"缺{slot.role_label}：{' / '.join(hint_names)}")
            slot_evals.append(
                TeamSlotEvaluation(
                    role_label=slot.role_label,
                    required=slot.required,
                    fill_type="missing",
                    ideal_core_names=ideal_names,
                    upcoming_banner_names=banner_names,
                    investment_note=slot.investment_note,
                )
            )

    # Determine honest 5-tier status considering BOTH slot completeness AND limited gold investment!
    total_slots = len(rule.slots) or 4
    verdict_reason = ""
    status: TeamRatingStatus

    if rule.tier == "legacy":
        if primary_dps_filled:
            status = "outdated"
            verdict_reason = (
                f"历史老体系（当前 {team_gold_cost} 金），在 4.8/5.0 血量膨胀下已退环境，"
                "不计入现役深渊主力，仅建议在 5.0「我见奇旅」中凑练度池，切勿再投入星琼。"
            )
            missing_suggestions = [verdict_reason]
        else:
            status = "missing"
            verdict_reason = "已退环境历史体系且未拥有主C，无需关注。"
            missing_suggestions = []
    else:
        if not primary_dps_filled:
            status = "incomplete" if core_slots_filled >= 1 else "missing"
            lead_names = [catalog.get_character_name(cid) for cid in (rule.slots[0].core_ids if rule.slots else [])]
            verdict_reason = f"缺少核心主C「{' / '.join(lead_names[:2])}」，体系尚未启动。"
        elif missing_required_ex_rank_names:
            status = "outdated"
            verdict_reason = (
                f"「{' / '.join(missing_required_ex_rank_names)}」尚未勾选解锁【奇缘星魂】——"
                "未解锁奇缘星魂的老版主C在 4.8 深渊已退环境；若游戏内已解锁，请在「1. 我的 Box」点亮其「奇缘星魂」开关。"
            )
        elif core_slots_filled < rule.min_core_slots_required:
            status = "outdated"
            verdict_reason = (
                f"核心拼图严重残缺（仅齐 {core_slots_filled}/{total_slots} 个核心位，至少需 {rule.min_core_slots_required} 个核心位，"
                f"当前仅 {team_gold_cost} 金），在 4.8/5.0 深渊中数值明显掉队/已淘汰。"
            )
        elif team_gold_cost < rule.min_viable_gold:
            status = "outdated"
            verdict_reason = (
                f"队伍有效金数偏低（当前 {team_gold_cost} 金 < {rule.era or '现役'}最低 {rule.min_viable_gold} 金门槛），"
                "低金星魂/光锥配置在当前深渊已吃力，仅建议用于「我见奇旅」对策或补强。"
            )
        elif total_slots_filled >= total_slots and team_gold_cost >= rule.min_dominant_gold:
            status = "dominant"
            verdict_reason = (
                f"核心位 {core_slots_filled}/{total_slots} 齐备，全队限定有效金数达 {team_gold_cost} 金（≥{rule.min_dominant_gold} 金高配线），"
                "属于 4.8/5.0 顶级现役完全体主力队。"
            )
        else:
            status = "viable"
            verdict_reason = (
                f"核心位 {core_slots_filled}/{total_slots} 达标，当前 {team_gold_cost} 金（已过 {rule.min_viable_gold} 金现役线，"
                f"距 {rule.min_dominant_gold} 金完全体可按需补专武/强拐），适合作为现役主力或二三队。"
            )

    # Pull official nanoka.cc recommended teams for the lead character(s)
    official_teams: list[str] = []
    if rule.slots:
        for lead_cid in rule.slots[0].core_ids[:2]:
            kit = catalog.kits_by_id.get(lead_cid)
            if not kit:
                continue
            for t_members in (kit.get("recommended_teams") or [])[:2]:
                t_str = " + ".join(t_members)
                if t_str and t_str not in official_teams:
                    official_teams.append(t_str)

    arch_status = ArchetypeStatus(
        archetype_id=rule.id,
        archetype_name=rule.name,
        tier=rule.tier,
        era=rule.era,
        description=rule.description,
        status=status,
        core_slots_filled=core_slots_filled,
        total_slots_filled=total_slots_filled,
        total_slots=total_slots,
        team_gold_cost=team_gold_cost,
        min_viable_gold=rule.min_viable_gold,
        min_dominant_gold=rule.min_dominant_gold,
        min_core_slots_required=rule.min_core_slots_required,
        verdict_reason=verdict_reason,
        needs_ex_rank_char_id=missing_required_ex_rank_ids[0] if missing_required_ex_rank_ids else None,
        needs_ex_rank_char_name=missing_required_ex_rank_names[0] if missing_required_ex_rank_names else None,
        overlap_notes=overlap_notes,
        slots=slot_evals,
        official_recommended_teams=official_teams[:3],
        owned_dps=owned_dps,
        owned_supports=owned_supports,
        owned_sustains=owned_sustains,
        missing_key_suggestions=missing_suggestions[:3],
    )
    active_tb_ids = tb_ids_used if (rule.tier == "active" and status in ("dominant", "viable")) else []
    assigned_ids = list(used_in_team) if (rule.tier == "active" and status in ("dominant", "viable")) else []
    return arch_status, active_tb_ids, assigned_ids


def diagnose_box(
    owned_characters: list[OwnedCharacter],
    targets: list[PullTarget],
    catalog: GameCatalog,
) -> BoxDiagnosis:
    effective_owned_ids, unlocked_tbs = get_effective_owned_ids(owned_characters, catalog)
    owned_map = {item.character_id: item for item in owned_characters}
    explicit_ids = set(owned_map.keys())
    tb_level = next((item.level for item in owned_characters if item.character_id.startswith("80")), 80)

    five_star_count = 0
    main_dps_count = 0
    support_count = 0
    sustain_count = 0
    modern_support_count = 0
    modern_sustain_count = 0

    for item in owned_characters:
        char = catalog.characters_by_id.get(item.character_id)
        if not char:
            continue
        if char.rarity == 5:
            five_star_count += 1
        if char.id in MODERN_TOP_SUPPORTS:
            modern_support_count += 1
        if char.id in MODERN_TOP_SUSTAINS:
            modern_sustain_count += 1

        roles = set(char.roles)
        if not roles:
            if char.path in ("Preservation", "Abundance"):
                roles.add("sustain")
            elif char.path == "Harmony":
                roles.add("support")
            elif char.path in ("Destruction", "Hunt", "Erudition", "Elation", "Finality"):
                roles.add("main_dps")
        if "main_dps" in roles:
            main_dps_count += 1
        if "support" in roles:
            support_count += 1
        if "sustain" in roles:
            sustain_count += 1

    banner_char_ids: set[str] = set()
    for b in catalog.banners.upcoming_banners:
        banner_char_ids.update(b.character_ids)

    # Cross-team smart non-overlapping assignment across active teams:
    # Evaluate active rules in canonical specificity order (so tight core teams like Elation & Fate
    # lock their dedicated supports first, letting flexible teams like Ex-Rank DHIL cleanly take
    # Sunday + Robin + Huohuo with ZERO overlap for 3-team modes like 异相仲裁!).
    globally_used_by: dict[str, str] = {}
    archetype_statuses: list[ArchetypeStatus] = []
    active_complete_teams = 0
    tb_demand_map: dict[str, list[str]] = {}

    for rule in catalog.archetypes:
        arch_status, used_tb_ids, assigned_ids = _evaluate_archetype(
            rule, owned_map, effective_owned_ids, tb_level, banner_char_ids, catalog, globally_used_by
        )
        archetype_statuses.append(arch_status)
        if rule.tier == "active" and arch_status.status in ("dominant", "viable"):
            active_complete_teams += 1
            for mid in assigned_ids:
                globally_used_by.setdefault(mid, rule.name)
        for tb_id in used_tb_ids:
            tb_demand_map.setdefault(tb_id, []).append(rule.name)

    tier_order = {"active": 0, "legacy": 1}
    status_order = {"dominant": 0, "viable": 1, "incomplete": 2, "outdated": 3, "missing": 4}
    archetype_statuses.sort(key=lambda item: (tier_order[item.tier], status_order[item.status], -item.team_gold_cost))

    # Trailblazer multi-path awareness & conflict detection
    tb_unlocked_names = [c.name for c in unlocked_tbs]
    tb_conflict_warnings: list[str] = []
    if len(unlocked_tbs) > 1:
        if len(tb_demand_map) >= 2:
            parts = [
                f"{catalog.get_character_name(tb_id)}（{'/'.join(teams)}）"
                for tb_id, teams in tb_demand_map.items()
            ]
            tb_conflict_warnings.append(
                "开拓者命途互斥预警：你的多支现役主力队同时依赖不同命途的开拓者——"
                + " 与 ".join(parts)
                + "，但深渊上下半无法同时派出两个开拓者，抽卡时可优先考虑替位辅助（如 4.8 知更鸟•晴歌、5.0 失乡客）。"
            )
        else:
            explicit_tbs = [cid for cid in explicit_ids if cid.startswith("80")]
            if len(explicit_tbs) == 1:
                tb_conflict_warnings.append(
                    f"开拓者多命途已联动：已自动将全部已实装命途（{' / '.join(tb_unlocked_names)}）纳入可用配队池；"
                    "注意 5.0 还将免费解锁「开拓者•终末」，但双队实战同时仅可上场 1 个开拓者命途。"
                )

    qilv = _evaluate_qilv_readiness(owned_characters, catalog)

    key_gaps: list[str] = []
    if len(owned_characters) == 0:
        key_gaps.append("当前 Box 为空：建议先勾选已有角色或上传米游社截图，再生成 4.8 → 5.0 专属规划。")
    else:
        dominant_names = [a.archetype_name for a in archetype_statuses if a.tier == "active" and a.status == "dominant"]
        viable_names = [a.archetype_name for a in archetype_statuses if a.tier == "active" and a.status == "viable"]
        outdated_active = [a.archetype_name for a in archetype_statuses if a.tier == "active" and a.status == "outdated"]

        if active_complete_teams == 0:
            key_gaps.append(
                "当前 Box 尚无达标（核心位齐+金数达标）的 4.8/5.0 现役深渊主力队，"
                "建议把星琼集中投向 4.8 现役核心（艾莲/知更鸟•晴歌）或留票押注 5.0 新世代「流萤•末光 + 失乡客」。"
            )
        elif active_complete_teams == 1:
            ready_list = "、".join(dominant_names + viable_names)
            key_gaps.append(
                f"当前仅 1 支现役主力队达标（{ready_list}），应对混沌/末日上下半与 5.0「我见奇旅」急需在 4.8~5.0 补齐第 2 支现役高强度队伍。"
            )
        elif active_complete_teams == 2:
            ready_list = "、".join(dominant_names + viable_names)
            key_gaps.append(
                f"已拥有 2 支达标现役主力队（{ready_list}），足以应对混沌回忆与末日幻影；若追求「异相仲裁」三路骑士+王棋满星，可在 4.8~5.0 补齐第 3 支独立主力队或点亮高配奇缘星魂队。"
            )
        else:
            ready_list = "、".join(dominant_names + viable_names)
            key_gaps.append(
                f"已拥有 {active_complete_teams} 支达标且可灵活拆配的现役主力队（{ready_list}），兼顾混沌/末日/异相仲裁三路骑士，可从容为 5.0 终末新体系与 5.2 周年庆蓄力。"
            )

        if outdated_active:
            key_gaps.append(
                f"以下跨版本体系因缺核心拼图或全员低金已被淘汰/吃力：{'、'.join(outdated_active)}——切勿再盲目追投老体系，直接转向 4.8/5.0 新池更划算。"
            )

        if modern_support_count < 2:
            key_gaps.append(
                "4.x~5.0 现役顶级通用拐偏少，建议重点留意 4.8 上半复刻的「知更鸟•晴歌」（至 1/13）与 5.0 测试服物理同谐「失乡客」。"
            )
        if modern_sustain_count < 2 and sustain_count < 4:
            key_gaps.append(
                "现役高容错生存位偏紧（风堇、丹恒•腾荒、真珠、4.8 下半复刻砂金•戏浪、5.0 加强灵砂），应对「我见奇旅」多队连战需留意生存位厚度。"
            )
        if qilv.ready_level70_plus_count < 16:
            key_gaps.append(f"5.0「我见奇旅」备战提醒：{qilv.tier_label}。")

    xp_synergies: list[TargetSynergyHint] = []
    for target in targets:
        if target.priority == "avoid":
            continue
        char = catalog.characters_by_id.get(target.character_id)
        if not char:
            continue
        owned_mates = [catalog.get_character_name(sid) for sid in char.synergy_ids if sid in effective_owned_ids]
        missing_mates = [catalog.get_character_name(sid) for sid in char.synergy_ids if sid not in effective_owned_ids]
        tip = char.key_investments or char.summary or char.kit_summary
        if char.is_beta:
            tip = f"[5.0 测试服·数据可能调整] {tip}" if tip else "[5.0 测试服] 将依据 nanoka.cc 技能与星魂原文进行分析"
        xp_synergies.append(
            TargetSynergyHint(
                character_id=char.id,
                character_name=char.name,
                priority=target.priority,
                owned_teammates=owned_mates,
                recommended_missing_teammates=missing_mates[:4],
                investment_tip=tip,
            )
        )

    return BoxDiagnosis(
        total_owned=len(owned_characters),
        five_star_count=five_star_count,
        main_dps_count=main_dps_count,
        support_count=support_count,
        sustain_count=sustain_count,
        active_complete_teams=active_complete_teams,
        qilv_readiness=qilv,
        trailblazer_paths_unlocked=tb_unlocked_names,
        trailblazer_conflict_warnings=tb_conflict_warnings,
        archetypes=archetype_statuses,
        key_gaps=key_gaps,
        xp_synergies=xp_synergies,
    )
