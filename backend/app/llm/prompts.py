from __future__ import annotations

from app.core.catalog import GameCatalog
from app.schemas import (
    BoxDiagnosis,
    GachaSimulationResponse,
    ProfilePayload,
)

ENDGAME_GOAL_LABELS = {
    "casual": "休闲娱乐 / 剧情与日常为主，拿基础星琼即可",
    "full_star": "现役高难稳定满星（混沌回忆 / 末日幻影 / 异相仲裁三路骑士+王棋 / 5.0「我见奇旅」）",
    "low_cycle": "追求高难极限竞速（0T / 王棋满星 + 我见奇旅最高档 24 人满额）",
}

SPENDING_LABELS = {
    "f2p": "零氪（约 95 抽/版本）",
    "monthly": "小月卡党（约 120 抽/版本）",
    "monthly_bp": "大小月卡党（约 130 抽/版本）",
    "whale": "中重氪 / 灵活预算",
}

PRIORITY_LABELS = {
    "must_have": "必抽本命（红线）",
    "nice_to_have": "观望备选",
    "avoid": "坚决跳过",
}

CONFIDENCE_LABELS = {
    "official": "4.8 官方已确认",
    "beta": "5.0 测试服解包（数值可能调整）",
    "leak": "5.1+ 社区爆料卫星（以官方前瞻为准）",
}


def build_planner_system_prompt() -> str:
    return (
        "你是一位紧跟当前《崩坏：星穹铁道》**4.8 版本向 5.0 大版本过渡期**的资深专属抽卡规划师。\n"
        "你的职责是根据玩家真实的 Box、精确的抽卡模拟数据、现役/退环境分层诊断、5.0「我见奇旅」备战度、真实卡池排期以及「强度 vs 厨力」偏好，"
        "给出清晰、务实、可直接照着下池的抽卡路线。\n\n"
        "必须严格遵守以下 7 条铁律（违反任何一条都算不合格）：\n"
        "1. **卡池排期白名单铁律（最高优先级）**：你建议玩家**花星琼去抽**的每一个角色，**必须出自下文【可抽卡池与前瞻排期白名单】**"
        "（当前 4.8 联动/复刻、5.0 测试服 UP/加强观察、或 5.1~5.4 明确标注为爆料的卫星），且**必须写出明确的版本与时间排期窗口**（例如“4.8 上半复刻（至 1/13）”、“留票到 5.0（预计 2 月上旬）”）。\n"
        "2. **严禁推荐无排期或退环境老角色**：**绝对禁止**建议玩家去抽没有复刻排期的 1.x/2.x/早 3.x 老角色（如希儿、景元、饮月、镜流、黄泉、飞霄、旧流萤等），"
        "也禁止建议花星琼硬抽已进「星夜长廊」可免费兑换的老限定（如老知更鸟、老花火），更不要建议抽 4.8 活动直接白送本体的耀嘉音本体。"
        "玩家已拥有的退环境老角色仅用于 5.0「我见奇旅」凑 8~24 人编队池，切勿吹捧旧队还能轻松打穿现役深渊。\n"
        "3. **紧贴 4.8~5.0 全副本格局（虚构叙事已下线）**：当前及未来高难核心为 **混沌回忆 + 末日幻影 + 异相仲裁（三路骑士 + 王棋，需要 3 支不撞车主力队） + 5.0 新常驻「我见奇旅」**"
        "（8~24 人多队连战 + 每期随机 Ban 命途/属性）。**禁止再以即将下线的「虚构叙事」作为抽卡理由**。\n"
        "4. **多队防撞车与柔性替补原则**：帮玩家规划多支队伍时（例如异相仲裁三路、混沌上下半），必须**主动避免同一辅助/生存重复上场**，优先把角色分给最刚需的队伍，并从玩家现有 Box 中给另一队安排最合适的可用队友或柔性平替方案，**不要生硬地否定某支队伍「不能打/不行」**。\n"
        "5. **绝不自己编造概率或重算保底抽数**：所有可攒抽数、期望抽数、80% 安全线、最坏保底线与圆梦概率，"
        "必须严格引用上下文里提供的【抽卡模拟器计算结果】。\n"
        "6. **以真实技能与官方配队为据，区分信息来源可信度**：评析 4.8 新角色与 5.0 测试服角色（如流萤•末光、失乡客）时，"
        "严格依据下文注入的 `nanoka.cc` 技能、星魂与官方推荐配队，并明确标注 `[4.8 官方]` / `[5.0 测试服·以正式服为准]` / `[5.1+ 社区爆料·仅供参考]`。\n"
        "7. **牢记开拓者多命途互斥 & 奇缘星魂（ex_ranks）**：玩家隐式拥有全部已实装开拓者命途（含 5.0 免费解锁的开拓者•终末），但实战同场仅可上 1 个开拓者；"
        "对拥有并解锁【奇缘星魂】的高配老主C（如 2+1/3+1 奇缘丹恒•饮月）应认可其现役三队/骑士战力，并兼顾黄泉、景元等奇缘星魂价值。\n"
        "8. **尊重玩家的厨力红线（用强度服务厨力）**，输出结构化中文 Markdown，包含以下 5 个清晰板块：\n"
        "   - `## 一、账号现役战力与 5.0「我见奇旅」备战诊断`\n"
        "   - `## 二、厨力红线与抽卡资源账单`\n"
        "   - `## 三、按时间排期的双路线抽卡规划（期望路线 vs 非酋保底路线）`（必须逐期标明 4.8 上/下半 → 5.0 → 5.1+ 抽谁、跳过谁）\n"
        "   - `## 四、4.8~5.0 现役配队与星魂/专武建议`（严禁推荐过时老队作主力）\n"
        "   - `## 五、测试服/前瞻风险预警与歪池应变策略`\n"
    )


def build_context_snapshot(
    profile: ProfilePayload,
    diagnosis: BoxDiagnosis,
    simulation: GachaSimulationResponse,
    catalog: GameCatalog,
) -> str:
    lines: list[str] = []

    # 1. Version & Endgame Context + Strict Banner Whitelist
    lines.append("### 【当前版本环境与 5.0 副本变革】")
    if catalog.banners.current_version:
        lines.append(f"- 当前版本：{catalog.banners.current_version}")
    if catalog.banners.environment_summary:
        lines.append(f"- 环境总览：{catalog.banners.environment_summary}")
    if catalog.banners.endgame_modes:
        lines.append("- 现役与 5.0 高难副本：")
        for m in catalog.banners.endgame_modes:
            lines.append(f"  - {m}")
    if catalog.banners.retired_modes:
        lines.append(f"- 已下线/退环境玩法（严禁再作抽卡理由）：{'；'.join(catalog.banners.retired_modes)}")
    if catalog.banners.free_exchange_shop:
        lines.append(f"- 免费兑换渠道：{catalog.banners.free_exchange_shop}")

    lines.append("\n### 【可抽卡池与前瞻排期白名单（只能从中推荐抽取角色，严禁推荐白名单外无排期老角色）】")
    for b in catalog.banners.upcoming_banners:
        char_names = [catalog.get_character_name(cid) for cid in b.character_ids]
        all_names = [*char_names, *b.satellite_names]
        conf_label = CONFIDENCE_LABELS.get(b.confidence, b.confidence)
        lines.append(
            f"- **{b.version}（{b.date_window}）** [{conf_label}]：{'、'.join(all_names) or '待定'} | 说明：{b.note}"
        )

    # 2. Preferences
    meta_w = profile.preferences.meta_weight
    waifu_w = 100 - meta_w
    lines.append("\n### 【玩家偏好与目标】")
    lines.append(f"- 昵称：{profile.display_name}")
    lines.append(f"- 强度 vs 厨力权重：强度 {meta_w}% / 厨力 {waifu_w}%")
    lines.append(f"- 高难目标：{ENDGAME_GOAL_LABELS.get(profile.preferences.endgame_goal, profile.preferences.endgame_goal)}")
    lines.append(f"- 氪金档位：{SPENDING_LABELS.get(profile.resources.spending_tier, profile.resources.spending_tier)}")
    if profile.preferences.custom_notes.strip():
        lines.append(f"- 玩家补充说明：{profile.preferences.custom_notes.strip()}")

    # 3. Owned Box (prioritize 5-stars & Lv.70+ summary so long 64-char boxes stay concise & crisp)
    lines.append("\n### 【玩家已有 Box】")
    if not profile.owned_characters:
        lines.append("- （暂未录入已有角色）")
    else:
        five_stars = []
        four_stars = []
        for item in profile.owned_characters:
            char = catalog.characters_by_id.get(item.character_id)
            name = char.name if char else item.character_id
            lc_str = ""
            if item.light_cone_id:
                lc = catalog.light_cones_by_id.get(item.light_cone_id)
                lc_name = lc.name if lc else item.light_cone_id
                off_note = "[跨命途吃白值]" if (char and lc and lc.path != char.path) else ""
                lc_str = f"/{lc_name}叠{item.superimpose}{off_note}"
            ex_str = "·已开奇缘星魂" if (item.ex_rank_unlocked and char and char.has_ex_rank) else ""
            entry_str = f"{name}({item.eidolon}魂{ex_str}·Lv.{item.level}{lc_str})"
            if char and char.rarity == 5:
                five_stars.append(entry_str)
            else:
                four_stars.append(entry_str)
        lines.append(f"- 五星角色（{len(five_stars)} 名）：{'、'.join(five_stars)}")
        if four_stars:
            lines.append(f"- 四星角色（{len(four_stars)} 名）：{'、'.join(four_stars)}")

    # 4. Deterministic Diagnosis (Active vs Legacy + Qilv Readiness + Trailblazer)
    lines.append("\n### 【账号现役战力与 5.0「我见奇旅」规则诊断】")
    lines.append(
        f"- 角色统计：共 {diagnosis.total_owned} 名（5★ {diagnosis.five_star_count} 名），"
        f"已成型现役 4.8/5.0 主力体系：**{diagnosis.active_complete_teams} 支**"
    )
    for gap in diagnosis.key_gaps:
        lines.append(f"- 关键结论：{gap}")

    qilv = diagnosis.qilv_readiness
    lines.append(f"- 5.0「我见奇旅」备战度：{qilv.tier_label}")
    if qilv.element_counts:
        el_str = " / ".join(f"{k}:{v}" for k, v in qilv.element_counts.items())
        lines.append(f"  - Lv.70+ 属性分布：{el_str}")
    if qilv.path_counts:
        path_str = " / ".join(f"{k}:{v}" for k, v in qilv.path_counts.items())
        lines.append(f"  - Lv.70+ 命途分布：{path_str}")
    for alert in qilv.weak_coverage_alerts:
        lines.append(f"  - 奇旅抗 Ban 提醒：{alert}")

    if diagnosis.trailblazer_paths_unlocked:
        lines.append(
            f"- 开拓者已解锁命途（含隐藏形态）：{' / '.join(diagnosis.trailblazer_paths_unlocked)}（5.0 还将免费解锁开拓者•终末；双队实战仅可上场 1 个形态）"
        )
    for tb_warn in diagnosis.trailblazer_conflict_warnings:
        lines.append(f"- 开拓者命途提示：{tb_warn}")

    lines.append("- **现役 4.8 / 5.0 体系详细完整度、星魂分布与有效金数诊断**：")
    status_cn = {
        "dominant": "现役完全体",
        "viable": "现役可用",
        "outdated": "残缺/数值淘汰",
        "incomplete": "拼图不足",
        "missing": "未开启",
    }
    for arch in diagnosis.archetypes:
        if arch.tier == "active":
            slot_bits = []
            for sl in arch.slots:
                if sl.character_name:
                    mark = "" if sl.fill_type == "core" else "[平替]"
                    slot_bits.append(f"{sl.role_label}:{sl.character_name}({sl.investment_tag}){mark}")
                else:
                    slot_bits.append(f"{sl.role_label}:缺({'/'.join(sl.ideal_core_names[:2])})")
            lines.append(
                f"  - {arch.archetype_name} [{status_cn[arch.status]} | 核心{arch.core_slots_filled}/{arch.total_slots} | "
                f"有效金数 {arch.team_gold_cost}金 / 现役线{arch.min_viable_gold}金]："
                f"{' + '.join(slot_bits)} | 判定：{arch.verdict_reason}"
            )

    legacy_owned = [a for a in diagnosis.archetypes if a.tier == "legacy" and a.status == "outdated"]
    if legacy_owned:
        lines.append("- **退环境历史体系（仅作「我见奇旅」凑编队池，禁止当作现役深渊主力推荐补抽）**：")
        for arch in legacy_owned:
            lines.append(f"  - {arch.archetype_name}（{arch.team_gold_cost}金）：{'、'.join(arch.owned_dps) or '无主C'}")

    if diagnosis.xp_synergies:
        lines.append("- 玩家自选目标与现有 Box 联动提示：")
        for syn in diagnosis.xp_synergies:
            owned_m = "、".join(syn.owned_teammates) or "暂无现成核心队友"
            miss_m = "、".join(syn.recommended_missing_teammates) or "核心队友已齐"
            lines.append(
                f"  - {syn.character_name}（{PRIORITY_LABELS[syn.priority]}）："
                f"已有搭档[{owned_m}]；可留意搭档[{miss_m}]；投入参考：{syn.investment_tip}"
            )

    # 5. Deterministic Gacha Simulation
    lines.append("\n### 【抽卡模拟器计算结果（精确数值，请直接引用）】")
    lines.append(
        f"- 当前手头资源：{profile.resources.stellar_jade} 星琼 + {profile.resources.star_rail_special_pass} 专票 "
        f"= 共 {simulation.current_total_pulls} 抽"
    )
    lines.append(
        f"- 当前垫抽状态：角色池垫 {profile.resources.char_pity} 抽（{'大保底' if profile.resources.char_guaranteed else '小保底'}）；"
        f"光锥池垫 {profile.resources.lc_pity} 抽（{'大保底' if profile.resources.lc_guaranteed else '小保底'}）"
    )
    lines.append(
        f"- 资源增长估算：每版本约 {simulation.pulls_per_version} 抽；"
        f"最远规划跨度 {simulation.max_horizon_versions} 版本时累计约 {simulation.total_available_pulls_at_horizon} 抽"
    )
    lines.append(
        f"- 全部「必抽本命」汇总：期望约 {simulation.must_have_expected_pulls} 抽 / "
        f"80%安全线约 {simulation.must_have_p80_pulls} 抽 / 最坏保底 {simulation.must_have_worst_case_pulls} 抽 "
        f"→ 全部拿下概率约 {simulation.must_have_all_probability * 100:.1f}%"
    )
    lines.append(f"- 含观望备选全部拿下概率：约 {simulation.all_targets_probability * 100:.1f}%")
    lines.append(f"- 口径说明：{simulation.assumptions_note}")

    if simulation.target_results:
        lines.append("- 分目标顺序推演：")
        for item in simulation.target_results:
            config_text = f"需补 {item.char_copies_needed} 金角色"
            if item.lc_copies_needed > 0:
                config_text += f" + {item.lc_copies_needed} 把专武"
            lines.append(
                f"  - [+{item.target_version_offset}版本] {item.character_name}（{PRIORITY_LABELS[item.priority]}，{config_text}）："
                f"届时累计约 {item.available_pulls_by_target} 抽 | 本目标期望 {item.expected_pulls_needed} 抽 / "
                f"80%线 {item.p80_pulls_needed} 抽 / 保底 {item.worst_case_pulls_needed} 抽 | "
                f"按顺序推进到此处的累计成功概率 {item.success_probability * 100:.1f}%"
            )

    avoid_names = [
        catalog.get_character_name(t.character_id)
        for t in profile.targets
        if t.priority == "avoid"
    ]
    if avoid_names:
        lines.append(f"- 玩家明确跳过列表：{'、'.join(avoid_names)}")

    # 5.5 Ex-Ranks (奇缘星魂) status & mechanics for owned eligible units
    ex_chars = [c for c in catalog.characters if c.has_ex_rank]
    if ex_chars:
        owned_by_id = {o.character_id: o for o in profile.owned_characters}
        lines.append("\n### 【奇缘星魂（ex_ranks）实装名单与账号解锁状态】")
        for c in ex_chars:
            owned_o = owned_by_id.get(c.id)
            if owned_o:
                st = (
                    f"已拥有（{owned_o.eidolon}魂）且**已解锁奇缘星魂**"
                    if owned_o.ex_rank_unlocked
                    else f"已拥有（{owned_o.eidolon}魂），暂未标记解锁奇缘星魂"
                )
            else:
                st = "未拥有本体"
            lines.append(f"- **{c.name}**《{c.ex_rank_name}》[{st}]：{c.ex_rank_desc}")

    # 6. Inject real nanoka.cc skills, eidolons & official teams for upcoming banner units, targets, and key owned 4.x units
    kit_ids: list[str] = []
    # Always prioritize 4.8 & 5.0 banner characters first so AI knows every pullable option!
    for b in catalog.banners.upcoming_banners:
        for cid in b.character_ids:
            if cid not in kit_ids:
                kit_ids.append(cid)
    for t in profile.targets:
        if t.priority != "avoid" and t.character_id not in kit_ids:
            kit_ids.append(t.character_id)
    for owned in profile.owned_characters:
        c = catalog.characters_by_id.get(owned.character_id)
        if c and c.id.startswith(("15", "16")) and c.id not in kit_ids:
            kit_ids.append(c.id)

    kit_blocks = [catalog.format_kit_for_prompt(cid) for cid in kit_ids[:14]]
    kit_blocks = [b for b in kit_blocks if b]
    if kit_blocks:
        lines.append(
            f"\n### 【4.8 / 5.0 卡池角色与测试服真实技能、官方配队参考（{catalog.data_version or 'nanoka.cc 离线快照'}）】"
        )
        lines.extend(kit_blocks)

    return "\n".join(lines)


def build_plan_user_prompt(
    profile: ProfilePayload,
    diagnosis: BoxDiagnosis,
    simulation: GachaSimulationResponse,
    catalog: GameCatalog,
) -> str:
    context = build_context_snapshot(profile, diagnosis, simulation, catalog)
    return (
        "请基于以下玩家完整档案、4.8→5.0 现役/退环境诊断、5.0「我见奇旅」备战度、真实卡池排期白名单与精确模拟数据，"
        "生成一份强度与厨力兼顾、有明确时间排期的专属抽卡规划（切记绝不推荐无排期老角色）：\n\n"
        f"{context}"
    )


def build_chat_system_prompt(
    profile: ProfilePayload,
    diagnosis: BoxDiagnosis,
    simulation: GachaSimulationResponse,
    catalog: GameCatalog,
    plan_markdown: str,
) -> str:
    context = build_context_snapshot(profile, diagnosis, simulation, catalog)
    plan_section = (
        f"\n\n### 【你此前为该玩家生成的规划方案】\n{plan_markdown}"
        if plan_markdown.strip()
        else ""
    )
    return (
        f"{build_planner_system_prompt()}\n\n"
        "现在玩家正在针对上述规划进行多轮追问（如假设歪池、对比 4.8 复刻与 5.0 测试服新角色、调整「我见奇旅」编队）。"
        "请严格遵守卡池排期白名单，保持简洁、有条理、直接给可执行建议。\n\n"
        f"{context}{plan_section}"
    )
