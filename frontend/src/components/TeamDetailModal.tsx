import { useEffect } from "react";
import { AlertTriangle, CalendarClock, CheckCircle2, Coins, ShieldAlert, Sparkles, X } from "lucide-react";
import { CharacterAvatar } from "./CharacterAvatar";
import type {
  ArchetypeStatus,
  CatalogCharacter,
  CatalogLightCone,
  TeamRatingStatus,
} from "../types/planner";

const STATUS_META: Record<TeamRatingStatus, { label: string; cls: string }> = {
  dominant: { label: "现役完全体 · 高金主力", cls: "bg-emerald-500/20 text-emerald-300 border-emerald-400/40" },
  viable: { label: "现役可用 · 中坚主力", cls: "bg-sky-500/20 text-sky-200 border-sky-400/40" },
  outdated: { label: "残缺 / 数值已淘汰", cls: "bg-rose-500/20 text-rose-200 border-rose-400/40" },
  incomplete: { label: "拼图不足 · 未启动", cls: "bg-amber-500/20 text-amber-200 border-amber-400/40" },
  missing: { label: "暂未开启", cls: "bg-slate-700/40 text-slate-400 border-slate-700" },
};

interface TeamDetailModalProps {
  team: ArchetypeStatus | null;
  characters: CatalogCharacter[];
  lightCones: CatalogLightCone[];
  onClose: () => void;
  onToggleExRank: (characterId: string, unlocked: boolean) => void;
  onChangeLightCone: (characterId: string, lightConeId: string | null, superimpose: number) => void;
}

export function TeamDetailModal({
  team,
  characters,
  lightCones,
  onClose,
  onToggleExRank,
  onChangeLightCone,
}: TeamDetailModalProps) {
  useEffect(() => {
    if (!team) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [team, onClose]);

  if (!team) return null;

  const badge = STATUS_META[team.status];
  const isLegacy = team.tier === "legacy";
  const goldPct = isLegacy
    ? 0
    : Math.min(100, Math.round((team.team_gold_cost / Math.max(1, team.min_dominant_gold)) * 100));

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/80 p-4 backdrop-blur-sm"
      onClick={onClose}
    >
      <div
        className="max-h-[90vh] w-full max-w-3xl overflow-y-auto rounded-2xl border border-amber-300/30 bg-[#10172f] p-6 shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="flex items-start justify-between gap-3 border-b border-slate-800 pb-4">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h2 className="text-lg font-bold text-amber-100">{team.archetype_name}</h2>
              {team.era && (
                <span className="rounded-md border border-slate-700 bg-slate-900 px-2 py-0.5 text-[11px] text-slate-300">
                  {team.era}
                </span>
              )}
              <span className={`rounded-full border px-2.5 py-0.5 text-xs font-medium ${badge.cls}`}>
                {badge.label}
              </span>
            </div>
            {team.description && (
              <p className="mt-1.5 text-xs leading-relaxed text-slate-400">{team.description}</p>
            )}
          </div>
          <button
            onClick={onClose}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 hover:text-slate-100"
            aria-label="关闭详情"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Numerical & Investment Threshold Bar */}
        <div className="mt-4 grid gap-3 sm:grid-cols-3">
          <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-3">
            <div className="text-[11px] text-slate-400">核心阵位完整度</div>
            <div className="mt-1 flex items-baseline gap-1.5">
              <span
                className={`text-xl font-bold ${
                  team.core_slots_filled >= team.min_core_slots_required
                    ? "text-emerald-300"
                    : "text-rose-300"
                }`}
              >
                {team.core_slots_filled} / {team.total_slots}
              </span>
              <span className="text-[11px] text-slate-500">
                （达标需 ≥{team.min_core_slots_required} 核心位）
              </span>
            </div>
          </div>

          <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-3">
            <div className="flex items-center gap-1 text-[11px] text-slate-400">
              <Coins className="h-3.5 w-3.5 text-amber-300" />
              全队限定有效金数
            </div>
            <div className="mt-1 flex items-baseline gap-1.5">
              <span
                className={`text-xl font-bold ${
                  isLegacy
                    ? "text-slate-400"
                    : team.team_gold_cost >= team.min_dominant_gold
                      ? "text-emerald-300"
                      : team.team_gold_cost >= team.min_viable_gold
                        ? "text-sky-300"
                        : "text-rose-300"
                }`}
              >
                {team.team_gold_cost} 金
              </span>
              {!isLegacy && (
                <span className="text-[11px] text-slate-500">
                  现役线 {team.min_viable_gold} 金 / 完全体 {team.min_dominant_gold} 金
                </span>
              )}
            </div>
          </div>

          <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-3">
            <div className="text-[11px] text-slate-400">上场编队进度（含平替）</div>
            <div className="mt-1 text-xl font-bold text-slate-100">
              {team.total_slots_filled} / {team.total_slots} 人
            </div>
            {!isLegacy && (
              <div className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-slate-800">
                <div
                  className={`h-full rounded-full ${
                    team.status === "dominant"
                      ? "bg-emerald-400"
                      : team.status === "viable"
                        ? "bg-sky-400"
                        : "bg-rose-400"
                  }`}
                  style={{ width: `${goldPct}%` }}
                />
              </div>
            )}
          </div>
        </div>

        {/* Verdict Banner + 1-Click Ex-Rank Unlock */}
        <div
          className={`mt-4 flex flex-wrap items-start justify-between gap-3 rounded-xl border p-3.5 text-xs leading-relaxed ${
            team.status === "dominant"
              ? "border-emerald-400/35 bg-emerald-500/10 text-emerald-100"
              : team.status === "viable"
                ? "border-sky-400/35 bg-sky-500/10 text-sky-100"
                : team.status === "outdated"
                  ? "border-rose-400/40 bg-rose-500/10 text-rose-100"
                  : "border-amber-400/35 bg-amber-500/10 text-amber-100"
          }`}
        >
          <div className="flex flex-1 items-start gap-2.5">
            {team.status === "dominant" || team.status === "viable" ? (
              <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
            ) : team.status === "outdated" ? (
              <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-rose-300" />
            ) : (
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-300" />
            )}
            <div>
              <div className="font-semibold">4.8 / 5.0 实战数值判定</div>
              <p className="mt-0.5 opacity-95">{team.verdict_reason}</p>
            </div>
          </div>

          {team.needs_ex_rank_char_id && (
            <button
              type="button"
              onClick={() => onToggleExRank(team.needs_ex_rank_char_id!, true)}
              className="shrink-0 rounded-xl bg-amber-400 px-3.5 py-2 text-xs font-bold text-slate-950 shadow hover:bg-amber-300"
            >
              ✦ 一键点亮「{team.needs_ex_rank_char_name}」奇缘星魂
            </button>
          )}
        </div>

        {/* Multi-team flexible sharing notes */}
        {team.overlap_notes && team.overlap_notes.length > 0 && (
          <div className="mt-3 rounded-xl border border-amber-400/30 bg-amber-500/10 p-3 text-xs text-amber-100">
            <div className="font-semibold text-amber-200">多路高难柔性替补提示（异相仲裁 / 混沌 / 奇旅）</div>
            <ul className="mt-1 space-y-0.5">
              {team.overlap_notes.map((n, i) => (
                <li key={i}>• {n}</li>
              ))}
            </ul>
          </div>
        )}

        {/* 4-Slot Detailed Lineup Cards (with inline LC & Ex-Rank quick edit!) */}
        <div className="mt-5">
          <div className="mb-3 flex items-center justify-between">
            <h3 className="text-sm font-semibold text-slate-200">
              4 人标准阵位与星魂 / 光锥分布（可直接在此补录专武或点亮奇缘）
            </h3>
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            {team.slots.map((slot, idx) => {
              const cardStyle =
                slot.fill_type === "core"
                  ? "border-emerald-400/40 bg-emerald-500/8"
                  : slot.fill_type === "fallback"
                    ? "border-amber-400/40 bg-amber-500/8"
                    : "border-dashed border-slate-700 bg-slate-950/60";

              const charObj = slot.character_id
                ? characters.find((c) => c.id === slot.character_id)
                : undefined;
              const matchingLcs = charObj
                ? lightCones.filter((lc) => lc.path === charObj.path)
                : [];
              const offPathFiveStars = charObj
                ? lightCones.filter((lc) => lc.path !== charObj.path && lc.rarity === 5)
                : [];

              return (
                <div key={`${slot.role_label}-${idx}`} className={`rounded-xl border p-3.5 ${cardStyle}`}>
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-200">
                      <span className="flex h-5 w-5 items-center justify-center rounded-md bg-slate-800 text-[11px] text-amber-200">
                        {idx + 1}
                      </span>
                      <span>{slot.role_label}</span>
                      {slot.required && (
                        <span className="rounded bg-rose-500/20 px-1.5 py-0.5 text-[10px] text-rose-200">
                          必选核心
                        </span>
                      )}
                    </div>
                    <span
                      className={`rounded-full px-2 py-0.5 text-[10px] font-medium ${
                        slot.fill_type === "core"
                          ? "bg-emerald-500/20 text-emerald-300"
                          : slot.fill_type === "fallback"
                            ? "bg-amber-500/20 text-amber-200"
                            : "bg-rose-500/20 text-rose-300"
                      }`}
                    >
                      {slot.fill_type === "core"
                        ? "核心达标"
                        : slot.fill_type === "fallback"
                          ? "低配平替"
                          : "阵位空缺"}
                    </span>
                  </div>

                  {slot.character_name && slot.character_id ? (
                    <div className="mt-2.5 space-y-2">
                      <div className="flex items-center gap-2.5">
                        <CharacterAvatar
                          icon={slot.character_icon}
                          name={slot.character_name}
                          rarity={charObj?.rarity ?? 5}
                          size="md"
                        />
                        <div className="min-w-0 flex-1">
                          <div className="flex flex-wrap items-center justify-between gap-1.5">
                            <span className="text-base font-bold text-slate-100">
                              {slot.character_name}
                            </span>
                            <span className="rounded-lg bg-slate-900 px-2 py-0.5 text-xs font-semibold text-amber-300">
                              {slot.investment_tag} · {slot.gold_cost}金
                            </span>
                          </div>
                          <div className="mt-0.5 text-[11px] text-slate-400">
                            Lv.{slot.level ?? 80}
                            {slot.off_path_light_cone && (
                              <span className="ml-1.5 text-sky-300">· 跨命途高白值光锥</span>
                            )}
                          </div>
                        </div>
                      </div>

                      {/* Inline Quick Light Cone Editor (skip synthetic Trailblazers if not explicitly owned? Still works!) */}
                      <div className="flex items-center gap-1.5">
                        <select
                          value={slot.light_cone_id ?? ""}
                          onChange={(e) =>
                            onChangeLightCone(
                              slot.character_id!,
                              e.target.value || null,
                              slot.superimpose ?? 1,
                            )
                          }
                          className="min-w-0 flex-1 rounded-lg border border-slate-700 bg-slate-950 px-2 py-1 text-xs text-slate-200 focus:border-amber-400 focus:outline-none"
                        >
                          <option value="">未指定光锥（点击速选专武）</option>
                          <optgroup label={`同命途光锥（${charObj?.path_cn ?? ""}）`}>
                            {matchingLcs.map((lc) => (
                              <option key={lc.id} value={lc.id}>
                                [{lc.rarity}★] {lc.name}
                              </option>
                            ))}
                          </optgroup>
                          <optgroup label="跨命途 5★ 光锥（高白值借用）">
                            {offPathFiveStars.map((lc) => (
                              <option key={lc.id} value={lc.id}>
                                [跨·{lc.path_cn}] {lc.name}
                              </option>
                            ))}
                          </optgroup>
                        </select>
                        <select
                          value={slot.superimpose ?? 1}
                          onChange={(e) =>
                            onChangeLightCone(
                              slot.character_id!,
                              slot.light_cone_id ?? null,
                              Number(e.target.value),
                            )
                          }
                          className="w-16 rounded-lg border border-slate-700 bg-slate-950 px-1.5 py-1 text-xs text-slate-200 focus:border-amber-400 focus:outline-none"
                        >
                          {[1, 2, 3, 4, 5].map((s) => (
                            <option key={s} value={s}>
                              叠{s}
                            </option>
                          ))}
                        </select>
                      </div>

                      {/* Inline Ex-Rank toggle if eligible */}
                      {charObj?.has_ex_rank && (
                        <button
                          type="button"
                          onClick={() =>
                            onToggleExRank(slot.character_id!, !slot.ex_rank_unlocked)
                          }
                          className={`inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1 text-[11px] font-medium transition ${
                            slot.ex_rank_unlocked
                              ? "border-amber-400/60 bg-amber-400/20 text-amber-200"
                              : "border-slate-700 bg-slate-900 text-slate-300 hover:border-amber-400/50 hover:text-amber-200"
                          }`}
                        >
                          <span>
                            {slot.ex_rank_unlocked
                              ? `✦ 已解锁奇缘星魂《${charObj.ex_rank_name}》（点击取消）`
                              : `☆ 点亮奇缘星魂《${charObj.ex_rank_name}》`}
                          </span>
                        </button>
                      )}

                      {slot.shared_with_teams && slot.shared_with_teams.length > 0 && (
                        <div className="text-[11px] text-amber-200">
                          与「{slot.shared_with_teams.join("、")}」共用
                          {slot.swap_alternatives && slot.swap_alternatives.length > 0
                            ? ` · 可灵活替补：${slot.swap_alternatives.join(" / ")}`
                            : ""}
                        </div>
                      )}

                      {slot.fill_type === "fallback" && slot.ideal_core_names.length > 0 && (
                        <div className="text-[11px] text-amber-200">
                          理想核心缺失：{slot.ideal_core_names.join(" / ")}
                        </div>
                      )}
                    </div>
                  ) : (
                    <div className="mt-2.5">
                      <div className="text-sm font-medium text-rose-200">
                        缺：{slot.ideal_core_names.join(" / ") || "待补位"}
                      </div>
                    </div>
                  )}

                  {slot.upcoming_banner_names.length > 0 && slot.fill_type !== "core" && (
                    <div className="mt-2 inline-flex items-center gap-1 rounded-md border border-sky-400/35 bg-sky-500/15 px-2 py-0.5 text-[11px] text-sky-200">
                      <CalendarClock className="h-3 w-3" />
                      近期 4.8/5.0 有池：{slot.upcoming_banner_names.join(" / ")}
                    </div>
                  )}

                  {slot.investment_note && (
                    <p className="mt-2 border-t border-slate-800/80 pt-1.5 text-[11px] leading-relaxed text-slate-400">
                      {slot.investment_note}
                    </p>
                  )}
                </div>
              );
            })}
          </div>
        </div>

        {/* Official nanoka.cc recommended lineups */}
        {team.official_recommended_teams.length > 0 && (
          <div className="mt-5 rounded-xl border border-slate-800 bg-slate-950/60 p-3.5 text-xs">
            <div className="mb-1.5 flex items-center gap-1.5 font-semibold text-sky-200">
              <Sparkles className="h-3.5 w-3.5" />
              官方参考完整配队（来自 nanoka.cc 离线数据）
            </div>
            <ul className="space-y-1 text-slate-300">
              {team.official_recommended_teams.map((line, i) => (
                <li key={i}>• {line}</li>
              ))}
            </ul>
          </div>
        )}

        <div className="mt-4 text-[11px] text-slate-500">
          金数口径：限定 5★ 本体与星魂各计 1 金，同命途限定 5★ 光锥按叠影计金；免费开拓者、4★、常驻 5★、黑塔光锥、跨命途借白值光锥及 4.8 活动白送耀嘉音 0 魂均计 0 金。
        </div>
      </div>
    </div>
  );
}
