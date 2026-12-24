from __future__ import annotations

from app.core.catalog import get_catalog
from app.core.diagnosis import diagnose_box
from app.core.gacha import simulate_pull_plan
from app.llm.prompts import build_plan_user_prompt, build_planner_system_prompt
from app.schemas import OwnedCharacter, ProfilePayload, PullTarget


def test_legacy_and_incomplete_low_gold_3x_castorice_marked_outdated() -> None:
    catalog = get_catalog()
    # Exact user scenario: E0S0 Castorice + E0S0 Tribbie + E0S0 Sunday + Remembrance TB
    # Missing Evernight (1413), Cyrene (1415), Hyacine (1409) -> MUST NOT be marked viable/dominant!
    owned = [
        OwnedCharacter(character_id="1407", eidolon=0, level=80),  # 遐蝶 0+0
        OwnedCharacter(character_id="1403", eidolon=0, level=80),  # 缇宝 0+0
        OwnedCharacter(character_id="1313", eidolon=0, level=80),  # 星期日 0+0
        OwnedCharacter(character_id="8007", eidolon=6, level=80),  # 开拓者•记忆
        OwnedCharacter(character_id="1414", eidolon=0, level=80),  # 丹恒•腾荒 0+0
    ]
    diag = diagnose_box(owned, [], catalog)
    castorice = next(a for a in diag.archetypes if a.archetype_id == "castorice_mem_3x")
    assert castorice.status == "outdated"
    assert castorice.core_slots_filled == 1
    assert castorice.team_gold_cost < castorice.min_viable_gold
    assert diag.active_complete_teams == 0
    assert len(castorice.slots) == 4


def test_high_gold_4x_elation_fleet_marked_dominant() -> None:
    catalog = get_catalog()
    owned = [
        OwnedCharacter(character_id="1511", eidolon=2, level=80),  # 星神★阿哈 2+0 (3金)
        OwnedCharacter(character_id="1506", eidolon=2, level=80, light_cone_id="23057", superimpose=1),  # 银狼LV.999 2+1 (4金)
        OwnedCharacter(character_id="1502", eidolon=0, level=80),  # 爻光 0+0 (1金)
        OwnedCharacter(character_id="1503", eidolon=2, level=80),  # 真珠 2+0 (3金)
    ]
    diag = diagnose_box(owned, [], catalog)
    elation = next(a for a in diag.archetypes if a.archetype_id == "elation_fleet")
    assert elation.status == "dominant"
    assert elation.core_slots_filled == 4
    assert elation.team_gold_cost == 11
    assert diag.active_complete_teams == 1


def test_trailblazer_hidden_paths_and_prompts_include_gold_slots() -> None:
    catalog = get_catalog()
    profile = ProfilePayload(
        owned_characters=[
            OwnedCharacter(character_id="8007", eidolon=6, level=80),
            OwnedCharacter(character_id="1511", eidolon=2, level=80),
            OwnedCharacter(character_id="1502", eidolon=0, level=80),
            OwnedCharacter(character_id="1503", eidolon=2, level=80),
        ],
        targets=[PullTarget(character_id="1601", target_eidolon=0, priority="must_have", target_version_offset=1.0)],
    )
    diag = diagnose_box(profile.owned_characters, profile.targets, catalog)
    sim = simulate_pull_plan(profile.owned_characters, profile.resources, profile.targets, catalog, trials=500)

    assert "开拓者•欢愉" in diag.trailblazer_paths_unlocked
    assert "开拓者•终末" not in diag.trailblazer_paths_unlocked

    sys_prompt = build_planner_system_prompt()
    user_prompt = build_plan_user_prompt(profile, diag, sim, catalog)

    assert "白名单" in sys_prompt
    assert "我见奇旅" in sys_prompt
    assert "希儿" in sys_prompt
    assert "有效金数" in user_prompt
    assert "流萤•末光" in user_prompt


def test_ex_rank_dhil_promotion_and_off_path_stat_stick_lc() -> None:
    catalog = get_catalog()
    base_team = [
        OwnedCharacter(character_id="1213", eidolon=3, level=80, light_cone_id="23015", superimpose=1, ex_rank_unlocked=False),
        OwnedCharacter(character_id="1313", eidolon=0, level=80, light_cone_id="23034", superimpose=1),
        OwnedCharacter(character_id="1309", eidolon=2, level=80, light_cone_id="23026", superimpose=1),
        OwnedCharacter(character_id="1217", eidolon=1, level=80),
        # 0+0 盾丹跨命途借黄泉专武吃攻击白值
        OwnedCharacter(character_id="1414", eidolon=0, level=80, light_cone_id="23024", superimpose=1),
        OwnedCharacter(character_id="1015", eidolon=1, level=80),
        OwnedCharacter(character_id="1508", eidolon=0, level=80),
        OwnedCharacter(character_id="1306", eidolon=1, level=80),
    ]

    # Without ex_rank_unlocked -> DHIL team must stay outdated
    diag_no_ex = diagnose_box(base_team, [], catalog)
    dhil_no_ex = next(a for a in diag_no_ex.archetypes if a.archetype_id == "ex_rank_dhil")
    assert dhil_no_ex.status == "outdated"
    assert "奇缘星魂" in dhil_no_ex.verdict_reason

    # With ex_rank_unlocked=True -> promoted to dominant!
    base_team[0].ex_rank_unlocked = True
    diag_with_ex = diagnose_box(base_team, [], catalog)
    dhil_with_ex = next(a for a in diag_with_ex.archetypes if a.archetype_id == "ex_rank_dhil")
    assert dhil_with_ex.status == "dominant"
    assert dhil_with_ex.slots[0].ex_rank_unlocked is True

    # Off-path LC on DHPT (1414) in Fate team must be flagged as stat stick without inflating sig LC gold
    fate = next(a for a in diag_with_ex.archetypes if a.archetype_id == "fate_archer_rin")
    dhpt_slot = next(s for s in fate.slots if s.character_id == "1414")
    assert dhpt_slot.off_path_light_cone is True
    assert dhpt_slot.gold_cost == 1
    assert "借白值" in dhpt_slot.investment_tag
    assert dhil_no_ex.needs_ex_rank_char_id == "1213"
    assert dhil_no_ex.needs_ex_rank_char_name == "丹恒•饮月"


def test_cross_team_non_overlapping_assignment_and_arbitration_support() -> None:
    catalog = get_catalog()
    box = [
        # Team 1: Elation Fleet
        OwnedCharacter(character_id="1511", eidolon=2, level=80),
        OwnedCharacter(character_id="1506", eidolon=2, level=80, light_cone_id="23057", superimpose=1),
        OwnedCharacter(character_id="1502", eidolon=0, level=80),
        OwnedCharacter(character_id="1503", eidolon=2, level=80),
        # Team 2: Fate Archer + Rin + Sparkle + DHPT (stat-stick LC)
        OwnedCharacter(character_id="1015", eidolon=1, level=80, light_cone_id="23031", superimpose=1),
        OwnedCharacter(character_id="1508", eidolon=0, level=80),
        OwnedCharacter(character_id="1306", eidolon=1, level=80, light_cone_id="21018", superimpose=5),
        OwnedCharacter(character_id="1414", eidolon=0, level=80, light_cone_id="23024", superimpose=1),
        # Team 3: Ex-Rank DHIL + Sunday + Robin + Huohuo
        OwnedCharacter(character_id="1213", eidolon=3, level=80, light_cone_id="23015", superimpose=1, ex_rank_unlocked=True),
        OwnedCharacter(character_id="1313", eidolon=0, level=80, light_cone_id="23034", superimpose=1),
        OwnedCharacter(character_id="1309", eidolon=2, level=80, light_cone_id="23026", superimpose=1),
        OwnedCharacter(character_id="1217", eidolon=1, level=80),
        # Extra DoT squad that shares Huohuo with DHIL (to test soft overlap note)
        OwnedCharacter(character_id="1410", eidolon=0, level=80),
        OwnedCharacter(character_id="1005", eidolon=0, level=80),
        OwnedCharacter(character_id="1307", eidolon=0, level=80),
    ]

    diag = diagnose_box(box, [], catalog)
    assert diag.active_complete_teams == 3
    by_id = {a.archetype_id: a for a in diag.archetypes}

    elation = by_id["elation_fleet"]
    fate = by_id["fate_archer_rin"]
    dhil = by_id["ex_rank_dhil"]

    assert elation.status == "dominant"
    assert fate.status in ("dominant", "viable")
    assert dhil.status == "dominant"

    # Zero character overlap across all 3 active teams (12 unique characters!)
    all_assigned = [
        s.character_id
        for team in (elation, fate, dhil)
        for s in team.slots
        if s.character_id
    ]
    assert len(all_assigned) == 12
    assert len(set(all_assigned)) == 12
    # Sparkle stays in Fate; DHIL cleanly uses Sunday + Robin + Huohuo
    dhil_ids = {s.character_id for s in dhil.slots}
    assert {"1213", "1313", "1309", "1217"} == dhil_ids

    # Shared member on another archetype produces a gentle overlap note instead of hard failure
    dot = by_id["hysilens_dot_3x"]
    assert any(s.shared_with_teams for s in dot.slots)
    assert len(dot.overlap_notes) >= 1

    # Endgame modes include 异相仲裁
    assert any("异相仲裁" in mode for mode in catalog.banners.endgame_modes)

