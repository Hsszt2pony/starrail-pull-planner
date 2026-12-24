import { useState } from "react";
import {
  AlertCircle,
  Archive,
  CheckCircle2,
  ChevronRight,
  Coins,
  Compass,
  Sparkles,
  Users,
} from "lucide-react";
import type {
  BoxDiagnosis,
  CatalogCharacter,
  CatalogLightCone,
  TeamRatingStatus,
} from "../types/planner";
import { CharacterAvatar } from "./CharacterAvatar";
import { TeamDetailModal } from "./TeamDetailModal";

interface DiagnosisPanelProps {
  diagnosis: BoxDiagnosis | null;
  characters: CatalogCharacter[];
  lightCones: CatalogLightCone[];
  onToggleExRank: (characterId: string, unlocked: boolean) => void;
  onChangeLightCone: (characterId: string, lightConeId: string | null, superimpose: number) => void;
}

const STATUS_BADGE: Record<TeamRatingStatus, { label: string; cls: string }> = {
  dominant: { label: "现役完全体", cls: "bg-emerald-500/20 text-emerald-300 border-emerald-400/35" },
  viable: { label: "现役可用", cls: "bg-sky-500/20 text-sky-200 border-sky-400/35" },
  outdated: { label: "残缺/已淘汰", cls: "bg-rose-500/20 text-rose-200 border-rose-400/35" },
  incomplete: { label: "拼图不足", cls: "bg-amber-500/20 text-amber-200 border-amber-400/35" },
  missing: { label: "暂未开启", cls: "bg-slate-700/40 text-slate-400 border-slate-700" },
};

export function DiagnosisPanel({
  diagnosis,
  characters,
  lightCones,
  onToggleExRank,
  onChangeLightCone,
}: DiagnosisPanelProps) {
  const [selectedTeamId, setSelectedTeamId] = useState<string | null>(null);

  if (!diagnosis) {
    return <div className="text-sm text-slate-400">正在加载 4.8 → 5.0 数值与体系诊断...</div>;
  }

  const selectedTeam = selectedTeamId
    ? (diagnosis.archetypes.find((a) => a.archetype_id === selectedTeamId) ?? null)
    : null;

  const activeArchetypes = diagnosis.archetypes.filter((a) => (a.tier ?? "active") === "active");
  const legacyArchetypes = diagnosis.archetypes.filter((a) => a.tier === "legacy");
  const qilv = diagnosis.qilv_readiness;
  const qilvPct = Math.min(100, Math.round(((qilv?.ready_level70_plus_count ?? 0) / 24) * 100));

  return (
    <div className="space-y-6">
      {/* Top Counters */}
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-5">
        {[
          { label: "已录入角色", value: diagnosis.total_owned, accent: "text-slate-100" },
          { label: "五星角色", value: diagnosis.five_star_count, accent: "text-amber-300" },
          {
            label: "现役达标主力队",
            value: diagnosis.active_complete_teams ?? 0,
            accent: "text-emerald-300",
          },
          {
            label: "奇旅可用 (Lv.70+)",
            value: qilv?.ready_level70_plus_count ?? 0,
            accent: "text-sky-300",
          },
          { label: "生存位总数", value: diagnosis.sustain_count, accent: "text-violet-300" },
        ].map((stat) => (
          <div
            key={stat.label}
            className="rounded-2xl border border-slate-800 bg-[#121933]/90 p-4 text-center"
          >
            <div className="text-xs text-slate-400">{stat.label}</div>
            <div className={`mt-1 text-2xl font-bold ${stat.accent}`}>{stat.value}</div>
          </div>
        ))}
      </div>

      {/* Key Gaps + Trailblazer Multi-Path */}
      <div className="rounded-2xl border border-amber-300/25 bg-[#121933]/90 p-5">
        <h3 className="mb-3 flex items-center gap-2 text-base font-semibold text-amber-200">
          <AlertCircle className="h-4 w-4" />
          4.8 → 5.0 账号结构与数值诊断要点
        </h3>
        <ul className="space-y-2 text-sm text-slate-200">
          {diagnosis.key_gaps.map((gap, i) => (
            <li key={i} className="flex items-start gap-2">
              <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-amber-300" />
              <span>{gap}</span>
            </li>
          ))}
        </ul>

        {diagnosis.trailblazer_paths_unlocked && diagnosis.trailblazer_paths_unlocked.length > 0 && (
          <div className="mt-4 rounded-xl border border-sky-400/25 bg-sky-500/10 p-3.5 text-xs text-sky-100">
            <div className="font-semibold text-sky-200">
              开拓者已联动命途（含隐藏形态）：{diagnosis.trailblazer_paths_unlocked.join(" / ")}
            </div>
            {diagnosis.trailblazer_conflict_warnings?.map((warn, idx) => (
              <p key={idx} className="mt-1.5 leading-relaxed text-amber-200">
                {warn}
              </p>
            ))}
          </div>
        )}
      </div>

      {/* 5.0 "我见奇旅" Readiness Panel */}
      {qilv && (
        <div className="rounded-2xl border border-fuchsia-400/30 bg-[#131836]/90 p-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="flex items-center gap-2 text-base font-semibold text-fuchsia-200">
              <Compass className="h-4 w-4" />
              5.0 新常驻副本「我见奇旅」备战度（取代下线的虚构叙事）
            </h3>
            <span className="rounded-full bg-fuchsia-500/20 px-3 py-0.5 text-xs font-medium text-fuchsia-200">
              {qilv.tier_label}
            </span>
          </div>

          <div className="mt-3">
            <div className="mb-1 flex justify-between text-[11px] text-slate-400">
              <span>练度池进度（门槛：入门 8 人 / 中档 16 人 / 最高档 24 人）</span>
              <span>{qilv.ready_level70_plus_count} / 24+</span>
            </div>
            <div className="h-2.5 overflow-hidden rounded-full bg-slate-800">
              <div
                className="h-full rounded-full bg-gradient-to-r from-sky-400 via-fuchsia-400 to-emerald-400 transition-all"
                style={{ width: `${qilvPct}%` }}
              />
            </div>
          </div>

          <div className="mt-4 grid gap-3 md:grid-cols-2">
            <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-3">
              <div className="mb-2 text-xs font-medium text-slate-300">Lv.70+ 属性分布（防属性 Ban）</div>
              <div className="flex flex-wrap gap-1.5 text-xs">
                {Object.entries(qilv.element_counts).map(([el, cnt]) => (
                  <span
                    key={el}
                    className={`rounded-lg border px-2 py-0.5 ${
                      cnt <= 2
                        ? "border-rose-400/40 bg-rose-500/15 text-rose-200"
                        : "border-slate-700 bg-slate-900 text-slate-200"
                    }`}
                  >
                    {el} {cnt}
                  </span>
                ))}
              </div>
            </div>

            <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-3">
              <div className="mb-2 text-xs font-medium text-slate-300">Lv.70+ 命途分布（防命途 Ban）</div>
              <div className="flex flex-wrap gap-1.5 text-xs">
                {Object.entries(qilv.path_counts).map(([p, cnt]) => (
                  <span
                    key={p}
                    className={`rounded-lg border px-2 py-0.5 ${
                      cnt <= 1
                        ? "border-amber-400/40 bg-amber-500/15 text-amber-200"
                        : "border-slate-700 bg-slate-900 text-slate-200"
                    }`}
                  >
                    {p} {cnt}
                  </span>
                ))}
              </div>
            </div>
          </div>

          {qilv.weak_coverage_alerts.length > 0 && (
            <ul className="mt-3 space-y-1 text-xs text-amber-200/90">
              {qilv.weak_coverage_alerts.map((al, i) => (
                <li key={i}>• {al}</li>
              ))}
            </ul>
          )}
        </div>
      )}

      {/* XP Synergies */}
      {diagnosis.xp_synergies.length > 0 && (
        <div className="rounded-2xl border border-rose-400/25 bg-[#121933]/90 p-5">
          <h3 className="mb-3 flex items-center gap-2 text-base font-semibold text-rose-200">
            <Sparkles className="h-4 w-4" />
            目标角色与现有 Box 联动（用强度服务厨力）
          </h3>
          <div className="grid gap-3 md:grid-cols-2">
            {diagnosis.xp_synergies.map((syn) => (
              <div
                key={syn.character_id}
                className="rounded-xl border border-slate-700/80 bg-slate-900/70 p-4 text-sm"
              >
                <div className="font-semibold text-amber-200">{syn.character_name}</div>
                <div className="mt-1.5 text-xs text-emerald-300">
                  现有现成队友：{syn.owned_teammates.join("、") || "暂无"}
                </div>
                <div className="mt-1 text-xs text-sky-300">
                  可关注搭档：{syn.recommended_missing_teammates.join("、") || "核心搭档已齐"}
                </div>
                <p className="mt-2 text-xs leading-relaxed text-slate-400">{syn.investment_tip}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Active 4.8 / 5.0 Archetypes (Clickable for 4-Slot Team Breakdown) */}
      <div>
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <h3 className="flex items-center gap-2 text-base font-semibold text-emerald-200">
            <Users className="h-4 w-4 text-emerald-300" />
            现役 4.8 / 5.0 深渊体系（按核心位完整度 + 有效金数严审）
          </h3>
          <span className="text-xs text-slate-400">点击任意卡片查看 4 人详细队伍与星魂分布</span>
        </div>

        <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
          {activeArchetypes.map((arch) => {
            const badge = STATUS_BADGE[arch.status];
            return (
              <div
                key={arch.archetype_id}
                role="button"
                tabIndex={0}
                onClick={() => setSelectedTeamId(arch.archetype_id)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" || e.key === " ") setSelectedTeamId(arch.archetype_id);
                }}
                className={`group flex cursor-pointer flex-col justify-between rounded-2xl border p-4 text-left transition hover:-translate-y-0.5 hover:border-amber-400/60 hover:shadow-lg hover:shadow-amber-950/20 ${
                  arch.status === "outdated"
                    ? "border-rose-500/35 bg-[#191428]/90"
                    : arch.status === "dominant"
                      ? "border-emerald-400/35 bg-[#101c33]/95"
                      : "border-slate-700/80 bg-[#121933]/95"
                }`}
              >
                <div className="w-full">
                  <div className="flex items-start justify-between gap-2">
                    <span className="font-semibold text-slate-100 group-hover:text-amber-200">
                      {arch.archetype_name}
                    </span>
                    <span className={`shrink-0 rounded-full border px-2.5 py-0.5 text-xs ${badge.cls}`}>
                      {badge.label}
                    </span>
                  </div>

                  {/* Key Numerical Metrics Strip */}
                  <div className="mt-2.5 flex flex-wrap items-center gap-2 text-[11px]">
                    <span
                      className={`rounded-md border px-2 py-0.5 font-medium ${
                        arch.core_slots_filled >= arch.min_core_slots_required
                          ? "border-emerald-400/30 bg-emerald-500/10 text-emerald-300"
                          : "border-rose-400/35 bg-rose-500/10 text-rose-200"
                      }`}
                    >
                      核心 {arch.core_slots_filled}/{arch.total_slots}（需≥{arch.min_core_slots_required}）
                    </span>
                    <span
                      className={`inline-flex items-center gap-1 rounded-md border px-2 py-0.5 font-medium ${
                        arch.team_gold_cost >= arch.min_viable_gold
                          ? "border-amber-400/35 bg-amber-400/10 text-amber-200"
                          : "border-rose-400/35 bg-rose-500/10 text-rose-200"
                      }`}
                    >
                      <Coins className="h-3 w-3" />
                      {arch.team_gold_cost} 金 / 现役线 {arch.min_viable_gold} 金
                    </span>
                  </div>

                  {/* Compact 4-Slot Member Pills */}
                  <div className="mt-3 grid grid-cols-2 gap-1.5 text-[11px]">
                    {arch.slots.map((slot, idx) => (
                      <div
                        key={idx}
                        className={`flex items-center gap-1.5 truncate rounded-lg border px-2 py-1 ${
                          slot.fill_type === "core"
                            ? "border-emerald-400/30 bg-slate-900/90 text-slate-100"
                            : slot.fill_type === "fallback"
                              ? "border-amber-400/35 bg-amber-500/10 text-amber-100"
                              : "border-dashed border-slate-700 bg-slate-950/60 text-slate-500"
                        }`}
                      >
                        {slot.character_name ? (
                          <>
                            <CharacterAvatar
                              icon={slot.character_icon}
                              name={slot.character_name}
                              rarity={5}
                              size="xs"
                            />
                            <span className="truncate">
                              {slot.character_name}{" "}
                              <span className="text-amber-300">{slot.investment_tag}</span>
                              {slot.fill_type === "fallback" && (
                                <span className="ml-0.5 text-[10px] text-amber-200">[替]</span>
                              )}
                            </span>
                          </>
                        ) : (
                          <span className="truncate">缺 {slot.ideal_core_names[0] ?? slot.role_label}</span>
                        )}
                      </div>
                    ))}
                  </div>

                  <p className="mt-2.5 line-clamp-2 text-[11px] leading-relaxed text-slate-400">
                    {arch.verdict_reason}
                  </p>
                </div>

                <div className="mt-3 flex w-full items-center justify-between gap-2 border-t border-slate-800/80 pt-2 text-[11px]">
                  {arch.needs_ex_rank_char_id ? (
                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        onToggleExRank(arch.needs_ex_rank_char_id!, true);
                      }}
                      className="rounded-lg bg-amber-400 px-2.5 py-1 text-[11px] font-bold text-slate-950 hover:bg-amber-300"
                    >
                      ✦ 一键点亮奇缘星魂
                    </button>
                  ) : (
                    <span />
                  )}
                  <span className="inline-flex items-center gap-1 font-medium text-sky-300 group-hover:text-amber-300">
                    <span>查看 4 人详细队伍与改光锥</span>
                    <ChevronRight className="h-3.5 w-3.5" />
                  </span>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Legacy / Retired Archetypes (Also Clickable!) */}
      {legacyArchetypes.length > 0 && (
        <div>
          <h3 className="mb-3 flex items-center gap-2 text-sm font-semibold text-slate-400">
            <Archive className="h-4 w-4" />
            退环境历史体系（不计入现役深渊主力，仅用于「我见奇旅」凑编队人数，切勿花票补抽）
          </h3>
          <div className="grid gap-3 md:grid-cols-3">
            {legacyArchetypes.map((arch) => (
              <button
                key={arch.archetype_id}
                type="button"
                onClick={() => setSelectedTeamId(arch.archetype_id)}
                className="group rounded-2xl border border-slate-800/80 bg-slate-950/50 p-3.5 text-left opacity-85 transition hover:border-slate-600 hover:opacity-100"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-sm font-medium text-slate-300 group-hover:text-amber-200">
                    {arch.archetype_name}
                  </span>
                  <span className="shrink-0 rounded-full border border-slate-700 bg-slate-800/80 px-2 py-0.5 text-[11px] text-slate-400">
                    退环境 · {arch.team_gold_cost}金
                  </span>
                </div>
                <div className="mt-2 text-xs text-slate-400">
                  已有：{arch.owned_dps.join("、") || "无主C"}
                  {arch.owned_supports.length > 0 ? ` / ${arch.owned_supports.slice(0, 2).join("、")}` : ""}
                </div>
                <p className="mt-1.5 line-clamp-2 text-[11px] leading-relaxed text-slate-500">
                  {arch.description}
                </p>
              </button>
            ))}
          </div>
        </div>
      )}

      <TeamDetailModal
        team={selectedTeam}
        characters={characters}
        lightCones={lightCones}
        onClose={() => setSelectedTeamId(null)}
        onToggleExRank={onToggleExRank}
        onChangeLightCone={onChangeLightCone}
      />
    </div>
  );
}
