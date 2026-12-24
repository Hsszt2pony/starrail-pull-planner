import { useState } from "react";
import { Calculator, CalendarClock, Heart, Plus, Shield, Swords, Trash2 } from "lucide-react";
import { CharacterAvatar } from "./CharacterAvatar";
import type {
  BannerMeta,
  CatalogCharacter,
  EndgameGoal,
  GachaSimulationResponse,
  PlannerPreferences,
  PullTarget,
  ResourceState,
  SpendingTier,
  TargetPriority,
} from "../types/planner";

interface ResourcesAndTargetsProps {
  characters: CatalogCharacter[];
  banners: BannerMeta;
  resources: ResourceState;
  targets: PullTarget[];
  preferences: PlannerPreferences;
  simulation: GachaSimulationResponse | null;
  onChangeResources: (next: ResourceState) => void;
  onChangeTargets: (next: PullTarget[]) => void;
  onChangePreferences: (next: PlannerPreferences) => void;
}

const OFFSET_OPTIONS = [
  { value: 0.0, label: "当前上半（+0）" },
  { value: 0.5, label: "当前下半（+0.5版本）" },
  { value: 1.0, label: "下版本上半（+1.0版本）" },
  { value: 1.5, label: "下版本下半（+1.5版本）" },
  { value: 2.0, label: "下下版本（+2.0版本）" },
  { value: 3.0, label: "远期规划（+3.0版本）" },
];

export function ResourcesAndTargets({
  characters,
  banners,
  resources,
  targets,
  preferences,
  simulation,
  onChangeResources,
  onChangeTargets,
  onChangePreferences,
}: ResourcesAndTargetsProps) {
  const fiveStars = characters.filter((c) => c.rarity === 5);
  const [selectedCharId, setSelectedCharId] = useState(fiveStars[0]?.id ?? "");

  const addTargetById = (characterId: string, offsetVersions = 0.5) => {
    if (!characterId) return;
    if (targets.some((t) => t.character_id === characterId)) return;
    onChangeTargets([
      ...targets,
      {
        character_id: characterId,
        target_eidolon: 0,
        want_sig_lc: false,
        priority: "must_have",
        target_version_offset: offsetVersions,
        note: "",
      },
    ]);
  };

  const addTarget = () => {
    addTargetById(selectedCharId, 0.5);
  };

  const updateTarget = (characterId: string, patch: Partial<PullTarget>) => {
    onChangeTargets(
      targets.map((t) => (t.character_id === characterId ? { ...t, ...patch } : t)),
    );
  };

  const removeTarget = (characterId: string) => {
    onChangeTargets(targets.filter((t) => t.character_id !== characterId));
  };

  const getCharName = (id: string) => characters.find((c) => c.id === id)?.name ?? id;

  const waifuWeight = 100 - preferences.meta_weight;

  return (
    <div className="grid gap-6 lg:grid-cols-12">
      {/* Left Column: Resources + Strength/Waifu Preferences */}
      <div className="space-y-5 lg:col-span-5">
        {/* Resources Card */}
        <div className="rounded-2xl border border-slate-700/80 bg-[#121933]/90 p-5">
          <h3 className="mb-4 flex items-center gap-2 text-base font-semibold text-amber-200">
            <Calculator className="h-4 w-4" />
            当前星琼与保底状态
          </h3>

          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs text-slate-400">当前星琼</label>
              <input
                type="number"
                min={0}
                value={resources.stellar_jade}
                onChange={(e) =>
                  onChangeResources({
                    ...resources,
                    stellar_jade: Math.max(0, Number(e.target.value) || 0),
                  })
                }
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-amber-400 focus:outline-none"
              />
            </div>

            <div>
              <label className="mb-1 block text-xs text-slate-400">星轨专票</label>
              <input
                type="number"
                min={0}
                value={resources.star_rail_special_pass}
                onChange={(e) =>
                  onChangeResources({
                    ...resources,
                    star_rail_special_pass: Math.max(0, Number(e.target.value) || 0),
                  })
                }
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-amber-400 focus:outline-none"
              />
            </div>

            <div>
              <label className="mb-1 block text-xs text-slate-400">角色池已垫抽数 (0-89)</label>
              <input
                type="number"
                min={0}
                max={89}
                value={resources.char_pity}
                onChange={(e) =>
                  onChangeResources({
                    ...resources,
                    char_pity: Math.min(89, Math.max(0, Number(e.target.value) || 0)),
                  })
                }
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-amber-400 focus:outline-none"
              />
              <label className="mt-1.5 inline-flex cursor-pointer items-center gap-1.5 text-xs text-slate-300">
                <input
                  type="checkbox"
                  checked={resources.char_guaranteed}
                  onChange={(e) =>
                    onChangeResources({ ...resources, char_guaranteed: e.target.checked })
                  }
                  className="accent-amber-400"
                />
                角色池当前为大保底
              </label>
            </div>

            <div>
              <label className="mb-1 block text-xs text-slate-400">光锥池已垫抽数 (0-79)</label>
              <input
                type="number"
                min={0}
                max={79}
                value={resources.lc_pity}
                onChange={(e) =>
                  onChangeResources({
                    ...resources,
                    lc_pity: Math.min(79, Math.max(0, Number(e.target.value) || 0)),
                  })
                }
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-amber-400 focus:outline-none"
              />
              <label className="mt-1.5 inline-flex cursor-pointer items-center gap-1.5 text-xs text-slate-300">
                <input
                  type="checkbox"
                  checked={resources.lc_guaranteed}
                  onChange={(e) =>
                    onChangeResources({ ...resources, lc_guaranteed: e.target.checked })
                  }
                  className="accent-amber-400"
                />
                光锥池当前为大保底
              </label>
            </div>

            <div className="sm:col-span-2">
              <label className="mb-1 block text-xs text-slate-400">氪金预算档位</label>
              <select
                value={resources.spending_tier}
                onChange={(e) =>
                  onChangeResources({
                    ...resources,
                    spending_tier: e.target.value as SpendingTier,
                  })
                }
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-amber-400 focus:outline-none"
              >
                <option value="f2p">零氪党（约 95 抽 / 版本）</option>
                <option value="monthly">小月卡党（约 120 抽 / 版本）</option>
                <option value="monthly_bp">大小月卡党（约 130 抽 / 版本）</option>
                <option value="whale">中重氪 / 预算灵活（约 160+ 抽 / 版本）</option>
              </select>
            </div>
          </div>
        </div>

        {/* Strength vs Waifu Balance Card */}
        <div className="rounded-2xl border border-slate-700/80 bg-[#121933]/90 p-5">
          <h3 className="mb-4 flex items-center gap-2 text-base font-semibold text-amber-200">
            <Heart className="h-4 w-4 text-rose-400" />
            强度与厨力天平
          </h3>

          <div className="mb-2 flex items-center justify-between text-xs font-medium">
            <span className="flex items-center gap-1 text-rose-300">
              <Heart className="h-3.5 w-3.5" /> 厨力 / XP {waifuWeight}%
            </span>
            <span className="flex items-center gap-1 text-sky-300">
              强度 / 性价比 {preferences.meta_weight}% <Swords className="h-3.5 w-3.5" />
            </span>
          </div>

          <input
            type="range"
            min={0}
            max={100}
            step={5}
            value={preferences.meta_weight}
            onChange={(e) =>
              onChangePreferences({
                ...preferences,
                meta_weight: Number(e.target.value),
              })
            }
            className="w-full accent-amber-400"
          />

          <div className="mt-4 space-y-3">
            <div>
              <label className="mb-1 block text-xs text-slate-400">高难深渊目标</label>
              <select
                value={preferences.endgame_goal}
                onChange={(e) =>
                  onChangePreferences({
                    ...preferences,
                    endgame_goal: e.target.value as EndgameGoal,
                  })
                }
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-amber-400 focus:outline-none"
              >
                <option value="casual">休闲体验，拿基础星琼即可</option>
                <option value="full_star">现役高难稳定满星（混沌 / 末日 / 异相仲裁三路 / 5.0 我见奇旅）</option>
                <option value="low_cycle">追求高难 0T / 王棋满星 + 我见奇旅 24 人满额</option>
              </select>
            </div>

            <div>
              <label className="mb-1 block text-xs text-slate-400">
                给专属规划师的悄悄话（补充你的 XP、讨厌的手感或配队偏好）
              </label>
              <textarea
                rows={3}
                value={preferences.custom_notes}
                onChange={(e) =>
                  onChangePreferences({ ...preferences, custom_notes: e.target.value })
                }
                placeholder="例：非常喜欢遐蝶和流萤，希望哪怕预算紧也能先保住遐蝶 0+1，不喜欢频繁切目标的手感……"
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 placeholder:text-slate-500 focus:border-amber-400 focus:outline-none"
              />
            </div>
          </div>
        </div>
      </div>

      {/* Right Column: Banner Schedule Quick-Add + Pull Targets + Live Gacha Simulator */}
      <div className="space-y-5 lg:col-span-7">
        {/* 4.8 -> 5.0 -> 5.x Schedule Quick-Add */}
        {banners.upcoming_banners.length > 0 && (
          <div className="rounded-2xl border border-sky-400/25 bg-[#121933]/90 p-4">
            <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
              <h3 className="flex items-center gap-2 text-sm font-semibold text-sky-200">
                <CalendarClock className="h-4 w-4" />
                4.8 → 5.0 → 5.x 真实卡池排期与前瞻（点击一键加入目标）
              </h3>
              {banners.current_version && (
                <span className="text-[11px] text-slate-400">{banners.current_version}</span>
              )}
            </div>
            <div className="space-y-2.5">
              {banners.upcoming_banners.map((b, idx) => {
                const badgeCls =
                  b.confidence === "official"
                    ? "bg-emerald-500/20 text-emerald-300 border-emerald-400/30"
                    : b.confidence === "beta"
                      ? "bg-fuchsia-500/20 text-fuchsia-200 border-fuchsia-400/30"
                      : "bg-amber-500/20 text-amber-200 border-amber-400/30";
                const badgeLabel =
                  b.confidence === "official"
                    ? "4.8 官方"
                    : b.confidence === "beta"
                      ? "5.0 测试服"
                      : "5.1+ 爆料";
                return (
                  <div
                    key={`${b.version}-${idx}`}
                    className="rounded-xl border border-slate-800 bg-slate-950/60 p-3 text-xs"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex items-center gap-2">
                        <span className={`rounded border px-1.5 py-0.5 text-[10px] font-medium ${badgeCls}`}>
                          {badgeLabel}
                        </span>
                        <span className="font-semibold text-slate-100">{b.version}</span>
                        {b.date_window && <span className="text-slate-400">{b.date_window}</span>}
                      </div>
                    </div>
                    <div className="mt-2 flex flex-wrap gap-1.5">
                      {b.character_ids.map((cid) => {
                        const already = targets.some((t) => t.character_id === cid);
                        const ch = characters.find((c) => c.id === cid);
                        return (
                          <button
                            key={cid}
                            onClick={() => addTargetById(cid, b.offset_versions)}
                            disabled={already}
                            className={`inline-flex items-center gap-1.5 rounded-lg border px-2 py-1 text-xs font-medium transition ${
                              already
                                ? "border-emerald-400/40 bg-emerald-500/15 text-emerald-300"
                                : "border-amber-400/40 bg-amber-400/10 text-amber-200 hover:bg-amber-400/20"
                            }`}
                          >
                            {ch && <CharacterAvatar icon={ch.icon} name={ch.name} rarity={ch.rarity} size="xs" />}
                            <span>{already ? `✓ ${getCharName(cid)}` : `+ ${getCharName(cid)}`}</span>
                          </button>
                        );
                      })}
                      {b.satellite_names?.map((sat) => (
                        <span
                          key={sat}
                          className="rounded-lg border border-slate-700 bg-slate-900 px-2.5 py-1 text-xs text-slate-300"
                        >
                          {sat}
                        </span>
                      ))}
                    </div>
                    {b.note && <p className="mt-1.5 text-[11px] leading-relaxed text-slate-400">{b.note}</p>}
                  </div>
                );
              })}
            </div>
          </div>
        )}

        {/* Pull Target List */}
        <div className="rounded-2xl border border-slate-700/80 bg-[#121933]/90 p-5">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
            <h3 className="text-base font-semibold text-amber-200">抽卡目标与意愿清单</h3>
            <div className="flex items-center gap-2">
              <select
                value={selectedCharId}
                onChange={(e) => setSelectedCharId(e.target.value)}
                className="rounded-xl border border-slate-700 bg-slate-950 px-3 py-1.5 text-sm text-slate-100 focus:border-amber-400 focus:outline-none"
              >
                {fiveStars.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.is_beta ? "[测试服] " : ""}
                    {c.name}（{c.element_cn}·{c.path_cn}）
                  </option>
                ))}
              </select>
              <button
                onClick={addTarget}
                className="inline-flex items-center gap-1 rounded-xl bg-amber-400 px-3 py-1.5 text-sm font-semibold text-slate-950 hover:bg-amber-300"
              >
                <Plus className="h-4 w-4" /> 添加目标
              </button>
            </div>
          </div>

          {targets.length === 0 ? (
            <div className="rounded-xl border border-dashed border-slate-700 p-6 text-center text-sm text-slate-400">
              还没有添加想抽的角色。从右上角选一位你心动的角色加入清单，下方会自动帮你算清圆梦概率。
            </div>
          ) : (
            <div className="space-y-3">
              {targets.map((target) => (
                <div
                  key={target.character_id}
                  className="rounded-xl border border-slate-700/80 bg-slate-900/70 p-3.5"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="flex items-center gap-2 font-semibold text-slate-100">
                      {(() => {
                        const ch = characters.find((c) => c.id === target.character_id);
                        return ch ? (
                          <CharacterAvatar icon={ch.icon} name={ch.name} rarity={ch.rarity} size="sm" />
                        ) : null;
                      })()}
                      {getCharName(target.character_id)}
                      {characters.find((c) => c.id === target.character_id)?.is_beta && (
                        <span className="rounded bg-fuchsia-500/25 px-1.5 py-0.5 text-[10px] font-medium text-fuchsia-200">
                          测试服
                        </span>
                      )}
                    </span>
                    <div className="flex flex-wrap items-center gap-2 text-xs">
                      <select
                        value={target.priority}
                        onChange={(e) =>
                          updateTarget(target.character_id, {
                            priority: e.target.value as TargetPriority,
                          })
                        }
                        className={`rounded-lg border px-2 py-1 font-medium focus:outline-none ${
                          target.priority === "must_have"
                            ? "border-rose-400/50 bg-rose-500/20 text-rose-200"
                            : target.priority === "nice_to_have"
                              ? "border-sky-400/50 bg-sky-500/20 text-sky-200"
                              : "border-slate-600 bg-slate-800 text-slate-400"
                        }`}
                      >
                        <option value="must_have">必抽本命（红线）</option>
                        <option value="nice_to_have">观望备选</option>
                        <option value="avoid">坚决跳过</option>
                      </select>

                      <select
                        value={target.target_eidolon}
                        onChange={(e) =>
                          updateTarget(target.character_id, {
                            target_eidolon: Number(e.target.value),
                          })
                        }
                        className="rounded-lg border border-slate-700 bg-slate-950 px-2 py-1 text-slate-200"
                      >
                        {[0, 1, 2, 4, 6].map((e) => (
                          <option key={e} value={e}>
                            目标 {e} 魂
                          </option>
                        ))}
                      </select>

                      <label className="inline-flex cursor-pointer items-center gap-1 rounded-lg border border-slate-700 bg-slate-950 px-2 py-1 text-slate-200">
                        <input
                          type="checkbox"
                          checked={target.want_sig_lc}
                          onChange={(e) =>
                            updateTarget(target.character_id, { want_sig_lc: e.target.checked })
                          }
                          className="accent-amber-400"
                        />
                        含专武
                      </label>

                      <select
                        value={target.target_version_offset}
                        onChange={(e) =>
                          updateTarget(target.character_id, {
                            target_version_offset: Number(e.target.value),
                          })
                        }
                        className="rounded-lg border border-slate-700 bg-slate-950 px-2 py-1 text-slate-200"
                      >
                        {OFFSET_OPTIONS.map((opt) => (
                          <option key={opt.value} value={opt.value}>
                            {opt.label}
                          </option>
                        ))}
                      </select>

                      <button
                        onClick={() => removeTarget(target.character_id)}
                        className="rounded-lg p-1 text-slate-400 hover:bg-rose-500/20 hover:text-rose-300"
                        title="移除"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Deterministic Gacha Simulator Panel */}
        <div className="rounded-2xl border border-amber-300/25 bg-[#121933]/90 p-5">
          <div className="mb-4 flex items-center justify-between">
            <h3 className="flex items-center gap-2 text-base font-semibold text-amber-200">
              <Shield className="h-4 w-4 text-emerald-300" />
              实时蒙特卡洛抽卡账单（纯数学引擎，零幻觉）
            </h3>
            {simulation && (
              <span className="text-xs text-slate-400">
                每版本 +{simulation.pulls_per_version} 抽
              </span>
            )}
          </div>

          {simulation ? (
            <div className="space-y-4">
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                <div className="rounded-xl bg-slate-900/80 p-3">
                  <div className="text-xs text-slate-400">手头现存</div>
                  <div className="mt-1 text-xl font-bold text-amber-300">
                    {simulation.current_total_pulls} 抽
                  </div>
                </div>
                <div className="rounded-xl bg-slate-900/80 p-3">
                  <div className="text-xs text-slate-400">终点累计</div>
                  <div className="mt-1 text-xl font-bold text-sky-300">
                    {simulation.total_available_pulls_at_horizon} 抽
                  </div>
                </div>
                <div className="rounded-xl bg-slate-900/80 p-3">
                  <div className="text-xs text-slate-400">必抽期望 / 80%线</div>
                  <div className="mt-1 text-lg font-bold text-slate-100">
                    {simulation.must_have_expected_pulls} / {simulation.must_have_p80_pulls}
                  </div>
                </div>
                <div className="rounded-xl bg-slate-900/80 p-3">
                  <div className="text-xs text-slate-400">必抽全部圆梦率</div>
                  <div
                    className={`mt-1 text-xl font-bold ${
                      simulation.must_have_all_probability >= 0.8
                        ? "text-emerald-300"
                        : simulation.must_have_all_probability >= 0.5
                          ? "text-amber-300"
                          : "text-rose-300"
                    }`}
                  >
                    {(simulation.must_have_all_probability * 100).toFixed(1)}%
                  </div>
                </div>
              </div>

              {simulation.target_results.length > 0 && (
                <div className="space-y-2.5">
                  {simulation.target_results.map((item) => {
                    const pct = Math.round(item.success_probability * 1000) / 10;
                    const barColor =
                      pct >= 80 ? "bg-emerald-400" : pct >= 50 ? "bg-amber-400" : "bg-rose-400";
                    return (
                      <div
                        key={item.character_id}
                        className="rounded-xl border border-slate-800 bg-slate-950/70 p-3 text-xs"
                      >
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <div className="font-medium text-slate-100">
                            <span className="mr-1.5 text-amber-300">
                              +{item.target_version_offset}版
                            </span>
                            {item.character_name}
                            <span className="ml-2 text-slate-400">
                              需补 {item.char_copies_needed} 金
                              {item.lc_copies_needed > 0 ? " + 专武" : ""}
                            </span>
                          </div>
                          <div className="text-slate-300">
                            届时可用 <strong>{item.available_pulls_by_target}</strong> 抽 · 期望{" "}
                            <strong>{item.expected_pulls_needed}</strong> 抽 · 保底{" "}
                            <strong>{item.worst_case_pulls_needed}</strong> 抽
                          </div>
                        </div>
                        <div className="mt-2 flex items-center gap-2">
                          <div className="h-2 flex-1 overflow-hidden rounded-full bg-slate-800">
                            <div
                              className={`h-full rounded-full transition-all ${barColor}`}
                              style={{ width: `${Math.min(100, pct)}%` }}
                            />
                          </div>
                          <span className="w-14 text-right font-semibold text-slate-200">
                            {pct.toFixed(1)}%
                          </span>
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}

              <p className="text-[11px] leading-relaxed text-slate-500">
                {simulation.assumptions_note}
              </p>
            </div>
          ) : (
            <div className="text-sm text-slate-400">正在计算模拟账单...</div>
          )}
        </div>
      </div>
    </div>
  );
}
