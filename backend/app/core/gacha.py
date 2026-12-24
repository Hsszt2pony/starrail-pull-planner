from __future__ import annotations

import math
import random

from app.core.catalog import GameCatalog
from app.schemas import (
    GachaSimulationResponse,
    OwnedCharacter,
    PullTarget,
    ResourceState,
    SpendingTier,
    TargetSimulationItem,
)

# Per-version (42 days) conservative estimated pulls by spending tier.
PULLS_PER_VERSION: dict[SpendingTier, int] = {
    "f2p": 95,
    "monthly": 120,
    "monthly_bp": 130,
    "whale": 160,
}

# HSR Character Warp probabilities:
# Pulls 1-73: 0.6%, Pulls 74-89: +6% per pull, Pull 90: 100%.
# Conservative featured win rate: 50% (guaranteed on next 5-star after loss).
CHAR_BASE_RATE = 0.006
CHAR_SOFT_PITY_START = 74
CHAR_SOFT_PITY_STEP = 0.06
CHAR_HARD_PITY = 90
CHAR_FEATURED_RATE = 0.50

# HSR Light Cone Warp probabilities:
# Pulls 1-65: 0.8%, Pulls 66-79: +7% per pull, Pull 80: 100%.
# Featured win rate: 75% (guaranteed on next 5-star after loss).
LC_BASE_RATE = 0.008
LC_SOFT_PITY_START = 66
LC_SOFT_PITY_STEP = 0.07
LC_HARD_PITY = 80
LC_FEATURED_RATE = 0.75


def char_five_star_prob(pull_number: int) -> float:
    if pull_number >= CHAR_HARD_PITY:
        return 1.0
    if pull_number >= CHAR_SOFT_PITY_START:
        return min(1.0, CHAR_BASE_RATE + (pull_number - CHAR_SOFT_PITY_START + 1) * CHAR_SOFT_PITY_STEP)
    return CHAR_BASE_RATE


def lc_five_star_prob(pull_number: int) -> float:
    if pull_number >= LC_HARD_PITY:
        return 1.0
    if pull_number >= LC_SOFT_PITY_START:
        return min(1.0, LC_BASE_RATE + (pull_number - LC_SOFT_PITY_START + 1) * LC_SOFT_PITY_STEP)
    return LC_BASE_RATE


def _sample_single_featured(
    rng: random.Random,
    pity: int,
    guaranteed: bool,
    is_light_cone: bool,
) -> tuple[int, int, bool]:
    """Simulate pulls until obtaining 1 featured 5-star.

    Returns: (pulls_spent, new_pity, new_guaranteed).
    """
    pulls_spent = 0
    cur_pity = pity
    cur_guaranteed = guaranteed
    featured_rate = LC_FEATURED_RATE if is_light_cone else CHAR_FEATURED_RATE
    prob_fn = lc_five_star_prob if is_light_cone else char_five_star_prob

    while True:
        pulls_spent += 1
        cur_pity += 1
        if rng.random() < prob_fn(cur_pity):
            cur_pity = 0
            if cur_guaranteed or rng.random() < featured_rate:
                return pulls_spent, 0, False
            cur_guaranteed = True


def _worst_case_pulls(copies: int, pity: int, guaranteed: bool, hard_pity: int) -> int:
    if copies <= 0:
        return 0
    total = 0
    cur_pity = pity
    cur_guaranteed = guaranteed
    for _ in range(copies):
        if cur_guaranteed:
            total += hard_pity - cur_pity
        else:
            total += (hard_pity - cur_pity) + hard_pity
        cur_pity = 0
        cur_guaranteed = False
    return total


def _percentile(sorted_values: list[int], ratio: float) -> int:
    if not sorted_values:
        return 0
    idx = min(len(sorted_values) - 1, max(0, int(math.ceil(len(sorted_values) * ratio)) - 1))
    return sorted_values[idx]


def compute_copies_needed(
    target: PullTarget,
    owned_map: dict[str, OwnedCharacter],
) -> tuple[int, int]:
    owned = owned_map.get(target.character_id)
    if owned is None:
        char_copies = target.target_eidolon + 1
    else:
        char_copies = max(0, target.target_eidolon - owned.eidolon)

    lc_copies = 1 if target.want_sig_lc else 0
    return char_copies, lc_copies


def simulate_pull_plan(
    owned_characters: list[OwnedCharacter],
    resources: ResourceState,
    targets: list[PullTarget],
    catalog: GameCatalog,
    trials: int = 3000,
    seed: int = 42,
) -> GachaSimulationResponse:
    current_pulls = resources.stellar_jade // 160 + resources.star_rail_special_pass
    pulls_per_version = PULLS_PER_VERSION[resources.spending_tier] + resources.extra_pulls_per_version

    active_targets = [t for t in targets if t.priority != "avoid"]
    # Order chronologically; at the same version offset, prioritize must_have first.
    priority_rank = {"must_have": 0, "nice_to_have": 1, "avoid": 2}
    active_targets.sort(key=lambda t: (t.target_version_offset, priority_rank[t.priority]))

    owned_map = {item.character_id: item for item in owned_characters}
    max_horizon = max((t.target_version_offset for t in active_targets), default=0.0)
    horizon_pulls = current_pulls + int(round(max_horizon * pulls_per_version))

    if not active_targets:
        return GachaSimulationResponse(
            current_total_pulls=current_pulls,
            pulls_per_version=pulls_per_version,
            max_horizon_versions=max_horizon,
            total_available_pulls_at_horizon=horizon_pulls,
            must_have_expected_pulls=0,
            must_have_p80_pulls=0,
            must_have_worst_case_pulls=0,
            must_have_all_probability=1.0,
            all_targets_probability=1.0,
            target_results=[],
            assumptions_note=(
                f"角色池按 74 软保底/90 硬保底、50/50 保守口径；光锥池按 66 软保底/80 硬保底、75/25 口径；"
                f"每完整版本（42天）按约 {pulls_per_version} 抽估算。"
            ),
        )

    plan_specs: list[tuple[PullTarget, int, int, int]] = []
    for target in active_targets:
        char_copies, lc_copies = compute_copies_needed(target, owned_map)
        avail = current_pulls + int(round(target.target_version_offset * pulls_per_version))
        plan_specs.append((target, char_copies, lc_copies, avail))

    rng = random.Random(seed)
    per_target_samples: list[list[int]] = [[] for _ in plan_specs]
    per_target_success = [0 for _ in plan_specs]
    must_have_totals: list[int] = []
    must_have_success = 0
    all_targets_success = 0

    for _ in range(trials):
        c_pity = resources.char_pity
        c_guar = resources.char_guaranteed
        l_pity = resources.lc_pity
        l_guar = resources.lc_guaranteed

        cum_spent_all = 0
        cum_spent_must = 0
        all_ok = True
        must_ok = True

        for idx, (target, char_copies, lc_copies, avail) in enumerate(plan_specs):
            spent_here = 0
            for _ in range(char_copies):
                s, c_pity, c_guar = _sample_single_featured(rng, c_pity, c_guar, is_light_cone=False)
                spent_here += s
            for _ in range(lc_copies):
                s, l_pity, l_guar = _sample_single_featured(rng, l_pity, l_guar, is_light_cone=True)
                spent_here += s

            per_target_samples[idx].append(spent_here)
            cum_spent_all += spent_here
            if cum_spent_all <= avail:
                per_target_success[idx] += 1
            else:
                all_ok = False

            if target.priority == "must_have":
                cum_spent_must += spent_here
                if cum_spent_must > avail:
                    must_ok = False

        must_have_totals.append(cum_spent_must)
        if must_ok:
            must_have_success += 1
        if all_ok:
            all_targets_success += 1

    # Compute deterministic worst-case costs sequentially for must-have and per-target.
    results: list[TargetSimulationItem] = []
    wc_c_pity = resources.char_pity
    wc_c_guar = resources.char_guaranteed
    wc_l_pity = resources.lc_pity
    wc_l_guar = resources.lc_guaranteed
    must_worst_total = 0

    for idx, (target, char_copies, lc_copies, avail) in enumerate(plan_specs):
        samples = sorted(per_target_samples[idx])
        mean_pulls = int(round(sum(samples) / len(samples)))
        p80_pulls = _percentile(samples, 0.80)

        wc_char = _worst_case_pulls(char_copies, wc_c_pity, wc_c_guar, CHAR_HARD_PITY)
        if char_copies > 0:
            wc_c_pity = 0
            wc_c_guar = False
        wc_lc = _worst_case_pulls(lc_copies, wc_l_pity, wc_l_guar, LC_HARD_PITY)
        if lc_copies > 0:
            wc_l_pity = 0
            wc_l_guar = False
        wc_here = wc_char + wc_lc

        if target.priority == "must_have":
            must_worst_total += wc_here

        results.append(
            TargetSimulationItem(
                character_id=target.character_id,
                character_name=catalog.get_character_name(target.character_id),
                priority=target.priority,
                target_version_offset=target.target_version_offset,
                char_copies_needed=char_copies,
                lc_copies_needed=lc_copies,
                available_pulls_by_target=avail,
                expected_pulls_needed=mean_pulls,
                p80_pulls_needed=p80_pulls,
                worst_case_pulls_needed=wc_here,
                success_probability=round(per_target_success[idx] / trials, 4),
            )
        )

    must_have_totals.sort()
    must_expected = int(round(sum(must_have_totals) / len(must_have_totals))) if must_have_totals else 0
    must_p80 = _percentile(must_have_totals, 0.80) if must_have_totals else 0

    return GachaSimulationResponse(
        current_total_pulls=current_pulls,
        pulls_per_version=pulls_per_version,
        max_horizon_versions=max_horizon,
        total_available_pulls_at_horizon=horizon_pulls,
        must_have_expected_pulls=must_expected,
        must_have_p80_pulls=must_p80,
        must_have_worst_case_pulls=must_worst_total,
        must_have_all_probability=round(must_have_success / trials, 4),
        all_targets_probability=round(all_targets_success / trials, 4),
        target_results=results,
        assumptions_note=(
            f"蒙特卡洛 {trials} 次模拟；角色池按 74 软保底/90 硬保底、50/50 保守口径；"
            f"光锥池按 66 软保底/80 硬保底、75/25 口径；每完整版本（42天）按约 {pulls_per_version} 抽估算。"
        ),
    )
