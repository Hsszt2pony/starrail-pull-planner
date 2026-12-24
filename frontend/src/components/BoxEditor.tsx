import { useMemo, useRef, useState } from "react";
import {
  Camera,
  Check,
  Search,
  Sparkles,
  Trash2,
  AlertTriangle,
  Loader2,
} from "lucide-react";
import { parseScreenshot } from "../api/client";
import { CharacterAvatar } from "./CharacterAvatar";
import type {
  CatalogCharacter,
  CatalogLightCone,
  ModelOverride,
  OwnedCharacter,
  ParsedCharacterCandidate,
  VisionParseResponse,
} from "../types/planner";

const ELEMENT_STYLES: Record<string, string> = {
  Lightning: "bg-purple-500/20 text-purple-300 border-purple-400/30",
  Fire: "bg-rose-500/20 text-rose-300 border-rose-400/30",
  Ice: "bg-sky-500/20 text-sky-300 border-sky-400/30",
  Wind: "bg-emerald-500/20 text-emerald-300 border-emerald-400/30",
  Quantum: "bg-indigo-500/20 text-indigo-300 border-indigo-400/30",
  Imaginary: "bg-amber-500/20 text-amber-300 border-amber-400/30",
  Physical: "bg-slate-500/20 text-slate-200 border-slate-400/30",
};

interface BoxEditorProps {
  characters: CatalogCharacter[];
  lightCones: CatalogLightCone[];
  ownedCharacters: OwnedCharacter[];
  onChangeOwned: (next: OwnedCharacter[]) => void;
  onLoadSampleBox: () => void;
  modelOverride: ModelOverride;
}

export function BoxEditor({
  characters,
  lightCones,
  ownedCharacters,
  onChangeOwned,
  onLoadSampleBox,
  modelOverride,
}: BoxEditorProps) {
  const [query, setQuery] = useState("");
  const [pathFilter, setPathFilter] = useState("ALL");
  const [onlyOwned, setOnlyOwned] = useState(false);
  const [showBeta, setShowBeta] = useState(false);

  const [parsing, setParsing] = useState(false);
  const [parseError, setParseError] = useState<string | null>(null);
  const [parseResult, setParseResult] = useState<VisionParseResponse | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const ownedMap = useMemo(() => {
    const map = new Map<string, OwnedCharacter>();
    for (const item of ownedCharacters) {
      map.set(item.character_id, item);
    }
    return map;
  }, [ownedCharacters]);

  const pathOptions = useMemo(() => {
    const seen = new Map<string, string>();
    for (const c of characters) {
      seen.set(c.path, c.path_cn);
    }
    return Array.from(seen.entries());
  }, [characters]);

  const releasedTrailblazers = useMemo(
    () => characters.filter((c) => c.id.startsWith("80") && !c.is_beta),
    [characters],
  );

  const hasAnyTrailblazer = useMemo(
    () => ownedCharacters.some((o) => o.character_id.startsWith("80")),
    [ownedCharacters],
  );

  const unlockAllTrailblazerPaths = () => {
    const existingTb = ownedCharacters.find((o) => o.character_id.startsWith("80"));
    const sharedLevel = existingTb?.level ?? 80;
    const next = [...ownedCharacters];
    for (const tb of releasedTrailblazers) {
      if (!ownedMap.has(tb.id)) {
        next.push({
          character_id: tb.id,
          eidolon: 6,
          level: sharedLevel,
          light_cone_id: null,
          superimpose: 1,
        });
      }
    }
    onChangeOwned(next);
  };

  const filteredCharacters = useMemo(() => {
    const q = query.trim().toLowerCase();
    return characters.filter((c) => {
      if (!showBeta && c.is_beta && !ownedMap.has(c.id)) return false;
      if (onlyOwned && !ownedMap.has(c.id)) return false;
      if (pathFilter !== "ALL" && c.path !== pathFilter) return false;
      if (!q) return true;
      const inName = c.name.toLowerCase().includes(q);
      const inAlias = c.aliases.some((a) => a.toLowerCase().includes(q));
      return inName || inAlias || c.element_cn.includes(q) || c.path_cn.includes(q);
    });
  }, [characters, onlyOwned, ownedMap, pathFilter, query, showBeta]);

  const toggleCharacter = (char: CatalogCharacter) => {
    if (ownedMap.has(char.id)) {
      onChangeOwned(ownedCharacters.filter((o) => o.character_id !== char.id));
    } else {
      onChangeOwned([
        ...ownedCharacters,
        {
          character_id: char.id,
          eidolon: 0,
          level: 80,
          light_cone_id: char.sig_light_cone_id || null,
          superimpose: 1,
        },
      ]);
    }
  };

  const updateOwned = (characterId: string, patch: Partial<OwnedCharacter>) => {
    onChangeOwned(
      ownedCharacters.map((o) =>
        o.character_id === characterId ? { ...o, ...patch } : o,
      ),
    );
  };

  const handleUploadScreenshot = async (file: File) => {
    setParsing(true);
    setParseError(null);
    setParseResult(null);
    try {
      const result = await parseScreenshot(file, modelOverride);
      setParseResult(result);
    } catch (err) {
      setParseError(err instanceof Error ? err.message : "截图识别失败");
    } finally {
      setParsing(false);
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  };

  const applyParsedCandidates = (candidates: ParsedCharacterCandidate[]) => {
    const merged = new Map<string, OwnedCharacter>();
    for (const item of ownedCharacters) {
      merged.set(item.character_id, item);
    }
    for (const cand of candidates) {
      if (!cand.character_id) continue;
      merged.set(cand.character_id, {
        character_id: cand.character_id,
        eidolon: cand.eidolon,
        level: cand.level,
        light_cone_id: cand.light_cone_id,
        superimpose: cand.superimpose,
        ex_rank_unlocked: Boolean(cand.ex_rank_unlocked),
      });
    }
    onChangeOwned(Array.from(merged.values()));
    setParseResult(null);
  };

  return (
    <div className="space-y-5">
      {/* Top Action Banner: Miyoushe Upload + Quick Sample */}
      <div className="flex flex-col gap-4 rounded-2xl border border-amber-300/20 bg-[#121933]/90 p-5 md:flex-row md:items-center md:justify-between">
        <div>
          <h2 className="text-lg font-semibold text-amber-200">录入你的角色与光锥 Box</h2>
          <p className="mt-1 text-sm text-slate-400">
            上传米游社战绩/角色一览截图（由 Gemini 识图解析后核对），或者直接在下方卡片墙勾选角色与星魂。
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <input
            ref={fileInputRef}
            type="file"
            accept="image/*"
            className="hidden"
            onChange={(e) => {
              const file = e.target.files?.[0];
              if (file) void handleUploadScreenshot(file);
            }}
          />
          <button
            onClick={() => fileInputRef.current?.click()}
            disabled={parsing}
            className="inline-flex items-center gap-2 rounded-xl bg-amber-400 px-4 py-2.5 text-sm font-semibold text-slate-950 transition hover:bg-amber-300 disabled:opacity-60"
          >
            {parsing ? <Loader2 className="h-4 w-4 animate-spin" /> : <Camera className="h-4 w-4" />}
            {parsing ? "Gemini 识别中..." : "上传米游社截图识别"}
          </button>

          <button
            onClick={onLoadSampleBox}
            className="inline-flex items-center gap-1.5 rounded-xl border border-sky-400/35 bg-sky-500/15 px-3.5 py-2.5 text-sm font-medium text-sky-200 hover:bg-sky-500/25"
          >
            <Sparkles className="h-4 w-4" />
            载入示例账号
          </button>

          {ownedCharacters.length > 0 && (
            <button
              onClick={() => onChangeOwned([])}
              className="inline-flex items-center gap-1.5 rounded-xl border border-rose-400/30 bg-rose-500/10 px-3 py-2.5 text-sm text-rose-300 hover:bg-rose-500/20"
            >
              <Trash2 className="h-4 w-4" />
              清空
            </button>
          )}
        </div>
      </div>

      {/* Vision Parse Error */}
      {parseError && (
        <div className="flex items-start gap-2.5 rounded-xl border border-rose-500/40 bg-rose-500/10 p-4 text-sm text-rose-200">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-rose-400" />
          <span>{parseError}</span>
        </div>
      )}

      {/* Vision Parse Review Panel */}
      {parseResult && (
        <div className="rounded-2xl border border-amber-400/40 bg-amber-500/10 p-5">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 className="font-semibold text-amber-200">
                截图识别完成（{parseResult.model_used}）— 请核对后导入
              </h3>
              {parseResult.raw_summary && (
                <p className="text-xs text-amber-100/80">{parseResult.raw_summary}</p>
              )}
            </div>
            <div className="flex gap-2">
              <button
                onClick={() => setParseResult(null)}
                className="rounded-lg border border-slate-600 px-3 py-1.5 text-xs text-slate-300 hover:bg-slate-800"
              >
                放弃
              </button>
              <button
                onClick={() => applyParsedCandidates(parseResult.characters)}
                className="rounded-lg bg-emerald-400 px-3.5 py-1.5 text-xs font-semibold text-slate-950 hover:bg-emerald-300"
              >
                确认并合并进 Box（{parseResult.characters.filter((c) => c.character_id).length} 名）
              </button>
            </div>
          </div>

          <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
            {parseResult.characters.map((cand, idx) => (
              <div
                key={`${cand.raw_name}-${idx}`}
                className={`rounded-lg border p-2.5 text-xs ${
                  cand.confidence === "low" || !cand.character_id
                    ? "border-rose-400/50 bg-rose-950/40"
                    : "border-slate-700 bg-slate-900/70"
                }`}
              >
                <div className="flex items-center justify-between font-medium">
                  <span className="text-slate-100">
                    {cand.matched_name ?? cand.raw_name}{" "}
                    <span className="text-amber-300">{cand.eidolon}魂</span>
                    {cand.ex_rank_unlocked && (
                      <span className="ml-1 rounded bg-amber-400/20 px-1 py-0.5 text-[10px] text-amber-200">
                        ✦奇缘
                      </span>
                    )}
                  </span>
                  <span
                    className={`rounded px-1.5 py-0.5 text-[10px] ${
                      cand.confidence === "high"
                        ? "bg-emerald-500/20 text-emerald-300"
                        : cand.confidence === "medium"
                          ? "bg-amber-500/20 text-amber-200"
                          : "bg-rose-500/20 text-rose-300"
                    }`}
                  >
                    {cand.confidence === "high" ? "高置信" : cand.confidence === "medium" ? "待核对" : "低置信"}
                  </span>
                </div>
                <div className="mt-1 text-slate-400">
                  光锥：
                  {cand.matched_light_cone_name ||
                    cand.raw_light_cone_name ||
                    (cand.light_cone_rarity ? `${cand.light_cone_rarity}★光锥（待点选）` : "未装备 / 未识别")}
                  {cand.matched_light_cone_name || cand.light_cone_rarity
                    ? `（叠${cand.superimpose}）`
                    : ""}
                </div>
              </div>
            ))}
          </div>

          {parseResult.march7th_hint && (
            <div className="mt-3 flex flex-wrap items-center justify-between gap-2 rounded-lg border border-sky-400/35 bg-sky-500/10 px-3 py-2 text-xs text-sky-200">
              <span>检测到你拥有「三月七（存护）」，如果已解锁「三月七•巡猎」可点击一键补录。</span>
              <button
                onClick={() => {
                  if (!ownedMap.has("1224")) {
                    onChangeOwned([
                      ...ownedCharacters,
                      { character_id: "1224", eidolon: 6, level: 80, light_cone_id: null, superimpose: 1 },
                    ]);
                  }
                }}
                className="rounded-md bg-sky-400 px-2.5 py-1 font-semibold text-slate-950 hover:bg-sky-300"
              >
                + 补录三月七•巡猎
              </button>
            </div>
          )}

          {parseResult.unmatched_notes.length > 0 && (
            <ul className="mt-3 list-disc space-y-1 pl-5 text-xs text-rose-200">
              {parseResult.unmatched_notes.map((n, i) => (
                <li key={i}>{n}</li>
              ))}
            </ul>
          )}
        </div>
      )}

      {/* Trailblazer Hidden Multi-Path Panel */}
      {releasedTrailblazers.length > 0 && (
        <div className="rounded-2xl border border-sky-400/25 bg-[#111a36]/85 p-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <div className="text-sm font-semibold text-sky-200">
                开拓者多命途联动（米游社仅展示当前切换形态）
              </div>
              <p className="mt-0.5 text-xs text-slate-400">
                勾选任意一个开拓者后，规划引擎会自动计入其余已实装命途（同谐 / 记忆 / 欢愉等），并在排深渊双队时自动检测“开拓者分身互斥”。
              </p>
            </div>
            <button
              onClick={unlockAllTrailblazerPaths}
              className="rounded-xl border border-sky-400/40 bg-sky-400/15 px-3 py-1.5 text-xs font-medium text-sky-200 hover:bg-sky-400/25"
            >
              {hasAnyTrailblazer ? "同步展开全部已实装命途" : "一键添加全部已实装开拓者"}
            </button>
          </div>
          <div className="mt-3 flex flex-wrap gap-2">
            {releasedTrailblazers.map((tb) => {
              const ownedTb = ownedMap.get(tb.id);
              return (
                <button
                  key={tb.id}
                  onClick={() => toggleCharacter(tb)}
                  className={`inline-flex items-center gap-1.5 rounded-xl border px-2.5 py-1 text-xs transition ${
                    ownedTb
                      ? "border-amber-400/60 bg-amber-400/15 text-amber-200"
                      : "border-slate-700 bg-slate-900/70 text-slate-400 hover:text-slate-200"
                  }`}
                >
                  <CharacterAvatar icon={tb.icon} name={tb.name} rarity={tb.rarity} size="xs" />
                  <span>{tb.name}</span>
                  <span className="text-[11px] opacity-80">
                    {ownedTb ? `${ownedTb.eidolon}魂` : "未勾选"}
                  </span>
                </button>
              );
            })}
          </div>
        </div>
      )}

      {/* Search & Filter Bar */}
      <div className="flex flex-wrap items-center gap-3">
        <div className="relative min-w-[220px] flex-1">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="搜索角色名 / 黑话别名（如 鸟、泉、大停云）..."
            className="w-full rounded-xl border border-slate-700/80 bg-slate-900/80 py-2 pl-9 pr-3 text-sm text-slate-100 placeholder:text-slate-500 focus:border-amber-400 focus:outline-none"
          />
        </div>

        <select
          value={pathFilter}
          onChange={(e) => setPathFilter(e.target.value)}
          className="rounded-xl border border-slate-700/80 bg-slate-900/80 px-3 py-2 text-sm text-slate-200 focus:border-amber-400 focus:outline-none"
        >
          <option value="ALL">全部命途</option>
          {pathOptions.map(([key, label]) => (
            <option key={key} value={key}>
              {label}
            </option>
          ))}
        </select>

        <label className="inline-flex cursor-pointer items-center gap-2 rounded-xl border border-slate-700/80 bg-slate-900/80 px-3 py-2 text-sm text-slate-200">
          <input
            type="checkbox"
            checked={onlyOwned}
            onChange={(e) => setOnlyOwned(e.target.checked)}
            className="accent-amber-400"
          />
          仅看已拥有（{ownedCharacters.length}）
        </label>

        <label className="inline-flex cursor-pointer items-center gap-2 rounded-xl border border-slate-700/80 bg-slate-900/80 px-3 py-2 text-sm text-slate-300">
          <input
            type="checkbox"
            checked={showBeta}
            onChange={(e) => setShowBeta(e.target.checked)}
            className="accent-fuchsia-400"
          />
          显示测试服前瞻角色
        </label>
      </div>

      {/* Character Card Wall */}
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
        {filteredCharacters.map((char) => {
          const owned = ownedMap.get(char.id);
          const isOwned = Boolean(owned);
          const matchingLcs = lightCones.filter((lc) => lc.path === char.path);
          const offPathFiveStarLcs = lightCones.filter((lc) => lc.path !== char.path && lc.rarity === 5);
          const elementCls = ELEMENT_STYLES[char.element] ?? ELEMENT_STYLES.Physical;

          return (
            <div
              key={char.id}
              className={`flex flex-col justify-between rounded-2xl border p-3.5 transition ${
                isOwned
                  ? "border-amber-400/60 bg-gradient-to-br from-amber-500/12 via-[#151e3c] to-[#10162c] shadow-lg shadow-amber-950/20"
                  : "border-slate-800 bg-[#10172d]/80 hover:border-slate-700"
              }`}
            >
              <div>
                <div className="flex items-start justify-between gap-2">
                  <button
                    onClick={() => toggleCharacter(char)}
                    className="flex flex-1 items-center gap-2.5 text-left"
                  >
                    <CharacterAvatar icon={char.icon} name={char.name} rarity={char.rarity} size="md" />
                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-1">
                        <span className="truncate font-semibold text-slate-100">{char.name}</span>
                        {char.is_beta && (
                          <span className="shrink-0 rounded bg-fuchsia-500/25 px-1.5 py-0.5 text-[10px] font-medium text-fuchsia-200">
                            测试服
                          </span>
                        )}
                        {char.is_enhanced && (
                          <span className="shrink-0 rounded bg-teal-500/25 px-1.5 py-0.5 text-[10px] font-medium text-teal-200">
                            5.0加强
                          </span>
                        )}
                        {char.has_ex_rank && (
                          <span
                            title={char.ex_rank_desc ? `奇缘星魂《${char.ex_rank_name}》：${char.ex_rank_desc}` : "支持奇缘星魂"}
                            className="shrink-0 rounded bg-amber-400/25 px-1.5 py-0.5 text-[10px] font-medium text-amber-200"
                          >
                            奇缘
                          </span>
                        )}
                      </div>
                      <div className="mt-0.5 flex items-center gap-1.5 text-[11px]">
                        <span className={`rounded border px-1.5 py-0.2 ${elementCls}`}>
                          {char.element_cn}
                        </span>
                        <span className="text-slate-400">{char.path_cn}</span>
                      </div>
                    </div>
                  </button>

                  <button
                    onClick={() => toggleCharacter(char)}
                    className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-lg border transition ${
                      isOwned
                        ? "border-amber-400 bg-amber-400 text-slate-950"
                        : "border-slate-700 bg-slate-900 text-slate-500 hover:text-slate-200"
                    }`}
                    title={isOwned ? "取消拥有" : "标记为已拥有"}
                  >
                    <Check className="h-4 w-4" />
                  </button>
                </div>

                {(char.summary || char.kit_summary) && (
                  <p className="mt-2 line-clamp-2 text-xs leading-relaxed text-slate-400">
                    {char.summary || char.kit_summary}
                  </p>
                )}
              </div>

              {owned && (
                <div className="mt-3 space-y-2 border-t border-slate-700/70 pt-2.5 text-xs">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-slate-400">星魂</span>
                    <div className="flex gap-1">
                      {[0, 1, 2, 3, 4, 5, 6].map((e) => (
                        <button
                          key={e}
                          onClick={() => updateOwned(char.id, { eidolon: e })}
                          className={`h-6 w-6 rounded text-xs font-medium ${
                            owned.eidolon === e
                              ? "bg-amber-400 text-slate-950"
                              : "bg-slate-800 text-slate-300 hover:bg-slate-700"
                          }`}
                        >
                          {e}
                        </button>
                      ))}
                    </div>
                  </div>

                  {char.has_ex_rank && (
                    <label
                      title={char.ex_rank_desc ? `《${char.ex_rank_name}》：${char.ex_rank_desc}` : ""}
                      className={`flex cursor-pointer items-center justify-between rounded-lg border px-2.5 py-1.5 text-xs transition ${
                        owned.ex_rank_unlocked
                          ? "border-amber-400/60 bg-amber-400/15 text-amber-200"
                          : "border-slate-700 bg-slate-900/80 text-slate-400 hover:text-slate-200"
                      }`}
                    >
                      <span className="truncate">
                        ✦ 奇缘星魂{char.ex_rank_name ? `·${char.ex_rank_name.slice(0, 6)}` : ""}
                      </span>
                      <input
                        type="checkbox"
                        checked={Boolean(owned.ex_rank_unlocked)}
                        onChange={(e) =>
                          updateOwned(char.id, { ex_rank_unlocked: e.target.checked })
                        }
                        className="accent-amber-400"
                      />
                    </label>
                  )}

                  <div className="flex items-center gap-1.5">
                    <select
                      value={owned.light_cone_id ?? ""}
                      onChange={(e) =>
                        updateOwned(char.id, { light_cone_id: e.target.value || null })
                      }
                      className="min-w-0 flex-1 rounded-lg border border-slate-700 bg-slate-950 px-2 py-1 text-xs text-slate-200 focus:border-amber-400 focus:outline-none"
                    >
                      <option value="">未指定光锥</option>
                      <optgroup label={`同命途光锥（${char.path_cn}）`}>
                        {matchingLcs.map((lc) => (
                          <option key={lc.id} value={lc.id}>
                            [{lc.rarity}★] {lc.name}
                          </option>
                        ))}
                      </optgroup>
                      <optgroup label="跨命途 5★ 光锥（高白值借用）">
                        {offPathFiveStarLcs.map((lc) => (
                          <option key={lc.id} value={lc.id}>
                            [跨·{lc.path_cn}] {lc.name}
                          </option>
                        ))}
                      </optgroup>
                    </select>
                    <select
                      value={owned.superimpose}
                      onChange={(e) =>
                        updateOwned(char.id, { superimpose: Number(e.target.value) })
                      }
                      className="w-16 rounded-lg border border-slate-700 bg-slate-950 px-1.5 py-1 text-xs text-slate-200 focus:border-amber-400 focus:outline-none"
                      title="光锥叠影"
                    >
                      {[1, 2, 3, 4, 5].map((s) => (
                        <option key={s} value={s}>
                          叠{s}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
