from __future__ import annotations

from app.core.catalog import GameCatalog
from app.schemas import BoxDiagnosis, GachaSimulationResponse, ProfilePayload


def generate_mock_plan(
    profile: ProfilePayload,
    diagnosis: BoxDiagnosis,
    simulation: GachaSimulationResponse,
    catalog: GameCatalog,
) -> str:
    meta_w = profile.preferences.meta_weight
    waifu_w = 100 - meta_w
    style_desc = (
        "偏向现役深渊与「我见奇旅」强度"
        if meta_w >= 65
        else ("偏向厨力与XP满足" if meta_w <= 35 else "强度与厨力均衡兼顾")
    )

    active_complete = [
        f"{a.archetype_name}（{a.team_gold_cost}金）"
        for a in diagnosis.archetypes
        if a.tier == "active" and a.status in ("dominant", "viable")
    ]
    active_outdated = [
        f"{a.archetype_name}（仅{a.core_slots_filled}/{a.total_slots}核心·{a.team_gold_cost}金）"
        for a in diagnosis.archetypes
        if a.tier == "active" and a.status == "outdated"
    ]
    legacy_owned = [a.archetype_name for a in diagnosis.archetypes if a.tier == "legacy" and a.owned_dps]

    lines: list[str] = [
        "> **当前为离线规则预览版（Mock 模式）**：所有概率、星魂/金数门槛诊断与 4.8→5.0 排期均来自本地引擎。"
        "切换至 **Google Gemini** 或 **DeepSeek** 即可结合 `nanoka.cc` 技能原文生成深度专属方案。\n",
        "## 一、账号现役战力与 5.0「我见奇旅」备战诊断",
        f"- **Box 概览**：已录入 **{diagnosis.total_owned}** 名角色（5★ **{diagnosis.five_star_count}** 名），"
        f"其中现役 4.8/5.0 达标主力队 **{diagnosis.active_complete_teams} 支**。",
        f"- **5.0「我见奇旅」备战度（取代下线的虚构叙事）**：{diagnosis.qilv_readiness.tier_label}。",
        f"- **规划倾向**：强度 **{meta_w}%** / 厨力 **{waifu_w}%**（{style_desc}）。",
    ]
    for gap in diagnosis.key_gaps:
        lines.append(f"- **核心判断**：{gap}")
    if active_complete:
        lines.append(f"- **现役达标主力队**：{'、'.join(active_complete)}")
    if active_outdated:
        lines.append(f"- **跨版本残缺/低金已淘汰体系**：{'、'.join(active_outdated)}")
    if legacy_owned:
        lines.append(f"- **退环境历史体系（仅作奇旅凑人数，不建议再抽）**：{'、'.join(legacy_owned)}")

    lines.append("\n## 二、厨力红线与抽卡资源账单")
    lines.append(
        f"- **手头可用资源**：**{simulation.current_total_pulls} 抽**"
        f"（角色池已垫 {profile.resources.char_pity} 抽{'·大保底' if profile.resources.char_guaranteed else '·小保底'}，"
        f"光锥池已垫 {profile.resources.lc_pity} 抽{'·大保底' if profile.resources.lc_guaranteed else '·小保底'}）。"
    )
    lines.append(
        f"- **未来增量估算**：按当前档位每版本约 **{simulation.pulls_per_version} 抽**，"
        f"在规划终点（+{simulation.max_horizon_versions} 版本）累计约 **{simulation.total_available_pulls_at_horizon} 抽**。"
    )
    if simulation.target_results:
        lines.append(
            f"- **必抽本命总账**：期望约 **{simulation.must_have_expected_pulls} 抽** / "
            f"80% 安全线 **{simulation.must_have_p80_pulls} 抽** / "
            f"极限保底 **{simulation.must_have_worst_case_pulls} 抽** → "
            f"**必抽全部圆梦概率：{simulation.must_have_all_probability * 100:.1f}%**。"
        )
    else:
        lines.append("- 你尚未在「资源与意愿」里选择具体卡池目标，下方先按 4.8 → 5.0 真实排期列出重点观察窗口。")

    lines.append("\n## 三、按时间排期的双路线抽卡规划（仅限明确排期卡池）")
    lines.append("### 1. 近期可抽卡池排期参考")
    for b in catalog.banners.upcoming_banners:
        names = [catalog.get_character_name(cid) for cid in b.character_ids] + b.satellite_names
        lines.append(f"- **{b.version}（{b.date_window}）**：{'、'.join(names)} — {b.note}")

    if simulation.target_results:
        lines.append("\n### 2. 你的目标顺序推演（期望 vs 保底）")
        for item in simulation.target_results:
            tag = "【必抽红线】" if item.priority == "must_have" else "【备选】"
            lc_txt = " + 专武" if item.lc_copies_needed else ""
            lines.append(
                f"- **+{item.target_version_offset} 版本 · {item.character_name}** {tag}："
                f"补 {item.char_copies_needed} 金{lc_txt}，期望 ~{item.expected_pulls_needed} 抽 / "
                f"80%线 {item.p80_pulls_needed} 抽 / 保底 {item.worst_case_pulls_needed} 抽"
                f"（届时累计约 {item.available_pulls_by_target} 抽，顺序圆梦率 **{item.success_probability * 100:.1f}%**）。"
            )

    lines.append("\n## 四、4.8~5.0 现役配队与星魂/专武建议")
    if diagnosis.xp_synergies:
        for syn in diagnosis.xp_synergies:
            owned_txt = "、".join(syn.owned_teammates) if syn.owned_teammates else "暂缺现成核心队友"
            miss_txt = "、".join(syn.recommended_missing_teammates) if syn.recommended_missing_teammates else "核心搭档已齐"
            lines.append(
                f"- **{syn.character_name}**：已有协同队友 `{owned_txt}`；可关注搭档 `{miss_txt}`。建议：{syn.investment_tip}"
            )
    else:
        lines.append("- 推荐从第 2 页「卡池排期速览」一键勾选 4.8 复刻（如知更鸟•晴歌、砂金•戏浪）或 5.0 测试服目标（流萤•末光、失乡客）进行精算。")

    lines.append("\n## 五、测试服/前瞻风险预警与歪池应变策略")
    lines.append("- **测试服与卫星声明**：5.0 测试服（流萤•末光、失乡客、老角色加强）及 5.1~5.4 社区卫星爆料数值与排期仍可能调整，下池前请以官方前瞻为准。")
    lines.append(f"- **避坑提醒**：{catalog.banners.free_exchange_shop}")
    if diagnosis.trailblazer_conflict_warnings:
        for w in diagnosis.trailblazer_conflict_warnings:
            lines.append(f"- **开拓者互斥提醒**：{w}")

    return "\n".join(lines)


def generate_mock_chat_reply(
    message: str,
    simulation: GachaSimulationResponse,
    diagnosis: BoxDiagnosis,
) -> str:
    return (
        f"（离线预览模式）收到你的追问：「{message}」。\n\n"
        f"结合你当前的精确账单与 4.8→5.0 诊断：手头 **{simulation.current_total_pulls} 抽**，"
        f"已成型现役主力体系 **{diagnosis.active_complete_teams} 支**，"
        f"「我见奇旅」备战度为 **{diagnosis.qilv_readiness.tier_label}**，"
        f"必抽目标全部落地概率约 **{simulation.must_have_all_probability * 100:.1f}%**。\n\n"
        "切换到 **Google Gemini** 或 **DeepSeek** 后，规划师会严格按 4.8→5.0 卡池白名单与真实技能原文为你做细粒度解答。"
    )
