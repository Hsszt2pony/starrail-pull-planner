from __future__ import annotations

from app.core.catalog import get_catalog
from app.core.gacha import (
    char_five_star_prob,
    compute_copies_needed,
    lc_five_star_prob,
    simulate_pull_plan,
)
from app.schemas import OwnedCharacter, PullTarget, ResourceState


def test_pity_curves_match_hsr_rules() -> None:
    assert char_five_star_prob(1) == 0.006
    assert char_five_star_prob(73) == 0.006
    assert char_five_star_prob(74) > 0.06
    assert char_five_star_prob(90) == 1.0

    assert lc_five_star_prob(1) == 0.008
    assert lc_five_star_prob(65) == 0.008
    assert lc_five_star_prob(66) > 0.07
    assert lc_five_star_prob(80) == 1.0


def test_copies_needed_accounts_for_owned_eidolon() -> None:
    owned = {"1308": OwnedCharacter(character_id="1308", eidolon=0)}
    target_e2_s1 = PullTarget(character_id="1308", target_eidolon=2, want_sig_lc=True)
    char_copies, lc_copies = compute_copies_needed(target_e2_s1, owned)
    assert char_copies == 2
    assert lc_copies == 1

    target_new = PullTarget(character_id="1407", target_eidolon=0, want_sig_lc=False)
    char_copies_new, lc_copies_new = compute_copies_needed(target_new, owned)
    assert char_copies_new == 1
    assert lc_copies_new == 0


def test_simulation_guaranteed_hard_pity_worst_case() -> None:
    catalog = get_catalog()
    res = ResourceState(
        stellar_jade=16000,  # 100 pulls
        star_rail_special_pass=10,
        char_pity=50,
        char_guaranteed=True,
        spending_tier="f2p",
    )
    targets = [
        PullTarget(
            character_id="1407",
            target_eidolon=0,
            want_sig_lc=False,
            priority="must_have",
            target_version_offset=0.0,
        )
    ]
    sim = simulate_pull_plan([], res, targets, catalog, trials=1000, seed=42)
    assert sim.current_total_pulls == 110
    assert sim.must_have_worst_case_pulls == 40
    assert sim.must_have_all_probability == 1.0
    assert sim.target_results[0].expected_pulls_needed <= 40


def test_simulation_multiple_targets_probability_order() -> None:
    catalog = get_catalog()
    res = ResourceState(stellar_jade=8000, star_rail_special_pass=0, spending_tier="monthly")
    targets = [
        PullTarget(character_id="1407", target_eidolon=0, want_sig_lc=False, priority="must_have", target_version_offset=0.5),
        PullTarget(character_id="1403", target_eidolon=0, want_sig_lc=True, priority="nice_to_have", target_version_offset=1.0),
    ]
    sim = simulate_pull_plan([], res, targets, catalog, trials=1500, seed=7)
    assert len(sim.target_results) == 2
    assert sim.must_have_all_probability >= sim.all_targets_probability
    assert 0.0 <= sim.all_targets_probability <= 1.0
