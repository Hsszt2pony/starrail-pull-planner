import { useEffect, useState } from "react";
import {
  Activity,
  Calculator,
  KeyRound,
  LayoutGrid,
  Save,
  Sparkles,
} from "lucide-react";
import {
  diagnoseBox,
  fetchCatalog,
  fetchProviderStatus,
  loadProfile,
  saveProfile,
  simulateGacha,
} from "./api/client";
import { ApiSettingsModal } from "./components/ApiSettingsModal";
import { BoxEditor } from "./components/BoxEditor";
import { DiagnosisPanel } from "./components/DiagnosisPanel";
import { PlannerStudio } from "./components/PlannerStudio";
import { ResourcesAndTargets } from "./components/ResourcesAndTargets";
import type {
  BoxDiagnosis,
  CatalogResponse,
  GachaSimulationResponse,
  LLMProviderName,
  ModelOverride,
  PlanGenerateResponse,
  ProfilePayload,
  ProviderStatusResponse,
} from "./types/planner";

type TabId = "box" | "targets" | "diagnosis" | "planner";

const STORAGE_KEY_OVERRIDE = "starrail_planner_model_override_v1";

const DEFAULT_PROFILE: ProfilePayload = {
  profile_id: "default",
  display_name: "开拓者",
  owned_characters: [],
  owned_light_cones: [],
  resources: {
    stellar_jade: 16000,
    star_rail_special_pass: 15,
    char_pity: 20,
    char_guaranteed: false,
    lc_pity: 0,
    lc_guaranteed: false,
    spending_tier: "monthly",
    extra_pulls_per_version: 0,
  },
  targets: [],
  preferences: {
    meta_weight: 50,
    endgame_goal: "full_star",
    custom_notes: "",
  },
  latest_plan_markdown: "",
};

const SAMPLE_PROFILE_PATCH: Partial<ProfilePayload> = {
  owned_characters: [
    { character_id: "1310", eidolon: 0, level: 80, light_cone_id: "24000", superimpose: 5 },
    { character_id: "1303", eidolon: 0, level: 80, light_cone_id: "21004", superimpose: 5 },
    { character_id: "8005", eidolon: 6, level: 80, light_cone_id: "21018", superimpose: 3 },
    { character_id: "1301", eidolon: 6, level: 80, light_cone_id: "21024", superimpose: 5 },
    { character_id: "1308", eidolon: 0, level: 80, light_cone_id: "23024", superimpose: 1 },
    { character_id: "1106", eidolon: 6, level: 80, light_cone_id: "21015", superimpose: 5 },
    { character_id: "1304", eidolon: 0, level: 80, light_cone_id: "21025", superimpose: 5 },
    { character_id: "1309", eidolon: 0, level: 80, light_cone_id: null, superimpose: 1 },
    { character_id: "8007", eidolon: 6, level: 80, light_cone_id: null, superimpose: 1 },
  ],
  targets: [
    {
      character_id: "1512",
      target_eidolon: 0,
      want_sig_lc: false,
      priority: "must_have",
      target_version_offset: 0.0,
      note: "4.8 上半复刻泛用大拐",
    },
    {
      character_id: "1601",
      target_eidolon: 0,
      want_sig_lc: true,
      priority: "must_have",
      target_version_offset: 1.0,
      note: "5.0 测试服终末主推",
    },
    {
      character_id: "1602",
      target_eidolon: 0,
      want_sig_lc: false,
      priority: "nice_to_have",
      target_version_offset: 1.0,
      note: "5.0 测试服物理同谐大拐",
    },
  ],
};

function loadSavedOverride(): ModelOverride {
  try {
    const raw = localStorage.getItem(STORAGE_KEY_OVERRIDE);
    return raw ? (JSON.parse(raw) as ModelOverride) : {};
  } catch {
    return {};
  }
}

export default function App() {
  const [activeTab, setActiveTab] = useState<TabId>("box");
  const [catalog, setCatalog] = useState<CatalogResponse | null>(null);
  const [providerStatus, setProviderStatus] = useState<ProviderStatusResponse | null>(null);
  const [profile, setProfile] = useState<ProfilePayload>(DEFAULT_PROFILE);
  const [simulation, setSimulation] = useState<GachaSimulationResponse | null>(null);
  const [diagnosis, setDiagnosis] = useState<BoxDiagnosis | null>(null);
  const [provider, setProvider] = useState<LLMProviderName>("mock");
  const [modelOverride, setModelOverride] = useState<ModelOverride>(loadSavedOverride);

  const [settingsOpen, setSettingsOpen] = useState(false);
  const [saving, setSaving] = useState(false);
  const [savedNotice, setSavedNotice] = useState("");
  const [bootError, setBootError] = useState<string | null>(null);

  // Initial load: catalog, provider status, and saved profile
  useEffect(() => {
    void (async () => {
      try {
        const [cat, status, saved] = await Promise.all([
          fetchCatalog(),
          fetchProviderStatus(),
          loadProfile("default"),
        ]);
        setCatalog(cat);
        setProviderStatus(status);
        setProfile(saved);
        if (status.deepseek_configured) {
          setProvider("deepseek");
        } else if (status.gemini_configured) {
          setProvider("gemini");
        }
      } catch (err) {
        setBootError(
          err instanceof Error
            ? `连接后端失败：${err.message}（请先启动 FastAPI 后端服务）`
            : "连接后端失败",
        );
      }
    })();
  }, []);

  // Re-run deterministic simulation & diagnosis whenever box / resources / targets change
  useEffect(() => {
    if (!catalog) return;
    const timer = window.setTimeout(() => {
      const payload = {
        owned_characters: profile.owned_characters,
        resources: profile.resources,
        targets: profile.targets,
      };
      void Promise.all([simulateGacha(payload), diagnoseBox(payload)])
        .then(([sim, diag]) => {
          setSimulation(sim);
          setDiagnosis(diag);
        })
        .catch(() => {
          // Keep previous values on transient failure
        });
    }, 180);

    return () => window.clearTimeout(timer);
  }, [catalog, profile.owned_characters, profile.resources, profile.targets]);

  const handleSaveOverride = (next: ModelOverride) => {
    setModelOverride(next);
    try {
      localStorage.setItem(STORAGE_KEY_OVERRIDE, JSON.stringify(next));
    } catch {
      // Ignore storage quota errors
    }
  };

  const handleManualSave = async () => {
    setSaving(true);
    setSavedNotice("");
    try {
      await saveProfile(profile);
      setSavedNotice("已保存到本地档案");
      window.setTimeout(() => setSavedNotice(""), 2500);
    } catch (err) {
      setSavedNotice(err instanceof Error ? err.message : "保存失败");
    } finally {
      setSaving(false);
    }
  };

  const handleLoadSampleBox = () => {
    setProfile((prev) => ({
      ...prev,
      owned_characters: SAMPLE_PROFILE_PATCH.owned_characters ?? [],
      targets: prev.targets.length > 0 ? prev.targets : (SAMPLE_PROFILE_PATCH.targets ?? []),
    }));
  };

  const handleToggleExRank = (characterId: string, unlocked: boolean) => {
    setProfile((prev) => ({
      ...prev,
      owned_characters: prev.owned_characters.map((o) =>
        o.character_id === characterId ? { ...o, ex_rank_unlocked: unlocked } : o,
      ),
    }));
  };

  const handleChangeLightCone = (
    characterId: string,
    lightConeId: string | null,
    superimpose: number,
  ) => {
    setProfile((prev) => {
      const exists = prev.owned_characters.some((o) => o.character_id === characterId);
      if (!exists) {
        return {
          ...prev,
          owned_characters: [
            ...prev.owned_characters,
            { character_id: characterId, eidolon: 6, level: 80, light_cone_id: lightConeId, superimpose },
          ],
        };
      }
      return {
        ...prev,
        owned_characters: prev.owned_characters.map((o) =>
          o.character_id === characterId
            ? { ...o, light_cone_id: lightConeId, superimpose }
            : o,
        ),
      };
    });
  };

  const handlePlanGenerated = (res: PlanGenerateResponse) => {
    setDiagnosis(res.diagnosis);
    setSimulation(res.simulation);
    setProfile((prev) => ({ ...prev, latest_plan_markdown: res.plan_markdown }));
  };

  const navItems: Array<{ id: TabId; label: string; icon: typeof LayoutGrid }> = [
    { id: "box", label: "1. 我的 Box", icon: LayoutGrid },
    { id: "targets", label: "2. 资源与抽卡意愿", icon: Calculator },
    { id: "diagnosis", label: "3. 体系诊断", icon: Activity },
    { id: "planner", label: "4. 专属 AI 规划师", icon: Sparkles },
  ];

  return (
    <div className="min-h-screen pb-14">
      {/* Top Header */}
      <header className="sticky top-0 z-30 border-b border-amber-300/15 bg-[#0b1020]/90 backdrop-blur-md">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-3.5 sm:px-6">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-amber-300 to-amber-500 text-slate-950 shadow-lg shadow-amber-500/20">
              <Sparkles className="h-5 w-5" />
            </div>
            <div>
              <h1 className="text-base font-bold tracking-wide text-amber-100 sm:text-lg">
                崩坏：星穹铁道 AI 抽卡规划师
              </h1>
              <p className="text-xs text-slate-400">
                强度与厨力兼顾 · 精确保底推演 · Gemini 识图 + DeepSeek 规划
                {catalog?.data_version ? ` · 图鉴 ${catalog.data_version}` : ""}
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2 text-xs">
            <div className="hidden items-center gap-3 rounded-xl border border-slate-800 bg-slate-900/80 px-3 py-1.5 text-slate-300 md:flex">
              <span>
                已录入 <strong className="text-amber-300">{profile.owned_characters.length}</strong> 人
              </span>
              <span className="text-slate-700">|</span>
              <span>
                手头{" "}
                <strong className="text-sky-300">
                  {simulation?.current_total_pulls ??
                    Math.floor(profile.resources.stellar_jade / 160) +
                      profile.resources.star_rail_special_pass}
                </strong>{" "}
                抽
              </span>
              {simulation && simulation.target_results.length > 0 && (
                <>
                  <span className="text-slate-700">|</span>
                  <span>
                    必抽圆梦率{" "}
                    <strong className="text-emerald-300">
                      {(simulation.must_have_all_probability * 100).toFixed(1)}%
                    </strong>
                  </span>
                </>
              )}
            </div>

            <button
              onClick={() => void handleManualSave()}
              disabled={saving}
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-slate-200 hover:border-amber-400/50 hover:text-amber-200"
            >
              <Save className="h-3.5 w-3.5" />
              {savedNotice || (saving ? "保存中..." : "保存档案")}
            </button>

            <button
              onClick={() => setSettingsOpen(true)}
              className="inline-flex items-center gap-1.5 rounded-xl border border-amber-400/40 bg-amber-400/10 px-3 py-2 font-medium text-amber-200 hover:bg-amber-400/20"
            >
              <KeyRound className="h-3.5 w-3.5" />
              API 设置
            </button>
          </div>
        </div>

        {/* Navigation Tabs */}
        <div className="mx-auto flex max-w-7xl gap-1 overflow-x-auto px-4 pb-2.5 sm:px-6">
          {navItems.map((tab) => {
            const Icon = tab.icon;
            const active = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`inline-flex shrink-0 items-center gap-2 rounded-xl px-4 py-2 text-sm font-medium transition ${
                  active
                    ? "bg-amber-400 text-slate-950 shadow"
                    : "text-slate-300 hover:bg-slate-800/80 hover:text-white"
                }`}
              >
                <Icon className="h-4 w-4" />
                {tab.label}
              </button>
            );
          })}
        </div>
      </header>

      {/* Main Content */}
      <main className="mx-auto mt-6 max-w-7xl px-4 sm:px-6">
        {bootError ? (
          <div className="rounded-2xl border border-rose-500/40 bg-rose-500/10 p-6 text-sm text-rose-200">
            <div className="font-semibold">后端服务尚未连接</div>
            <p className="mt-1">{bootError}</p>
          </div>
        ) : !catalog ? (
          <div className="py-20 text-center text-sm text-slate-400">
            正在加载星穹铁道角色与光锥目录...
          </div>
        ) : (
          <>
            {activeTab === "box" && (
              <BoxEditor
                characters={catalog.characters}
                lightCones={catalog.light_cones}
                ownedCharacters={profile.owned_characters}
                onChangeOwned={(owned_characters) =>
                  setProfile((prev) => ({ ...prev, owned_characters }))
                }
                onLoadSampleBox={handleLoadSampleBox}
                modelOverride={modelOverride}
              />
            )}

            {activeTab === "targets" && (
              <ResourcesAndTargets
                characters={catalog.characters}
                banners={catalog.banners}
                resources={profile.resources}
                targets={profile.targets}
                preferences={profile.preferences}
                simulation={simulation}
                onChangeResources={(resources) => setProfile((prev) => ({ ...prev, resources }))}
                onChangeTargets={(targets) => setProfile((prev) => ({ ...prev, targets }))}
                onChangePreferences={(preferences) =>
                  setProfile((prev) => ({ ...prev, preferences }))
                }
              />
            )}

            {activeTab === "diagnosis" && (
              <DiagnosisPanel
                diagnosis={diagnosis}
                characters={catalog.characters}
                lightCones={catalog.light_cones}
                onToggleExRank={handleToggleExRank}
                onChangeLightCone={handleChangeLightCone}
              />
            )}

            {activeTab === "planner" && (
              <PlannerStudio
                profile={profile}
                provider={provider}
                onChangeProvider={setProvider}
                modelOverride={modelOverride}
                onPlanGenerated={handlePlanGenerated}
              />
            )}
          </>
        )}
      </main>

      <ApiSettingsModal
        open={settingsOpen}
        onClose={() => setSettingsOpen(false)}
        override={modelOverride}
        onChange={handleSaveOverride}
        providerStatus={providerStatus}
      />
    </div>
  );
}
