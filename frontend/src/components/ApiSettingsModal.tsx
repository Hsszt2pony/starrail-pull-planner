import { X, KeyRound, CheckCircle2 } from "lucide-react";
import type { ModelOverride, ProviderStatusResponse } from "../types/planner";

interface ApiSettingsModalProps {
  open: boolean;
  onClose: () => void;
  override: ModelOverride;
  onChange: (next: ModelOverride) => void;
  providerStatus: ProviderStatusResponse | null;
}

export function ApiSettingsModal({
  open,
  onClose,
  override,
  onChange,
  providerStatus,
}: ApiSettingsModalProps) {
  if (!open) return null;

  const update = (field: keyof ModelOverride, value: string) => {
    onChange({ ...override, [field]: value });
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/80 p-4 backdrop-blur-sm">
      <div className="w-full max-w-xl rounded-2xl border border-amber-300/25 bg-[#111830] p-6 shadow-2xl">
        <div className="mb-4 flex items-center justify-between border-b border-slate-700/70 pb-3">
          <div className="flex items-center gap-2 text-amber-300">
            <KeyRound className="h-5 w-5" />
            <h2 className="text-lg font-semibold">AI 模型与 API 设置</h2>
          </div>
          <button
            onClick={onClose}
            className="rounded-lg p-1 text-slate-400 hover:bg-slate-800 hover:text-slate-100"
            aria-label="关闭设置"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <p className="mb-4 text-xs leading-relaxed text-slate-400">
          这里填写的 Key 仅保存在你的浏览器本地（localStorage），用于请求本地后端时覆盖{" "}
          <code className="rounded bg-slate-800 px-1.5 py-0.5 text-sky-300">.env</code>{" "}
          配置。如果已在根目录 <code className="rounded bg-slate-800 px-1.5 py-0.5 text-sky-300">.env</code>{" "}
          中配置，这里留空即可。
        </p>

        <div className="space-y-5">
          {/* DeepSeek section */}
          <div className="rounded-xl border border-slate-700/70 bg-slate-900/60 p-4">
            <div className="mb-3 flex items-center justify-between">
              <span className="font-medium text-sky-300">DeepSeek（推荐用于规划与对话）</span>
              {providerStatus?.deepseek_configured && (
                <span className="inline-flex items-center gap-1 rounded-full bg-emerald-500/15 px-2.5 py-0.5 text-xs text-emerald-300">
                  <CheckCircle2 className="h-3.5 w-3.5" /> 后端 .env 已配置
                </span>
              )}
            </div>
            <div className="grid gap-3 sm:grid-cols-2">
              <div className="sm:col-span-2">
                <label className="mb-1 block text-xs text-slate-400">DeepSeek API Key</label>
                <input
                  type="password"
                  value={override.deepseek_api_key ?? ""}
                  onChange={(e) => update("deepseek_api_key", e.target.value)}
                  placeholder="sk-..."
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-amber-400 focus:outline-none"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs text-slate-400">模型名称</label>
                <input
                  type="text"
                  value={override.deepseek_model ?? ""}
                  onChange={(e) => update("deepseek_model", e.target.value)}
                  placeholder={providerStatus?.deepseek_model || "deepseek-chat"}
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-amber-400 focus:outline-none"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs text-slate-400">Base URL（可选）</label>
                <input
                  type="text"
                  value={override.deepseek_base_url ?? ""}
                  onChange={(e) => update("deepseek_base_url", e.target.value)}
                  placeholder="https://api.deepseek.com/v1"
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-amber-400 focus:outline-none"
                />
              </div>
            </div>
          </div>

          {/* Google Gemini section */}
          <div className="rounded-xl border border-slate-700/70 bg-slate-900/60 p-4">
            <div className="mb-3 flex items-center justify-between">
              <span className="font-medium text-amber-300">Google AI / Gemini（推荐用于截图识别与规划）</span>
              {providerStatus?.gemini_configured && (
                <span className="inline-flex items-center gap-1 rounded-full bg-emerald-500/15 px-2.5 py-0.5 text-xs text-emerald-300">
                  <CheckCircle2 className="h-3.5 w-3.5" /> 后端 .env 已配置
                </span>
              )}
            </div>
            <div className="grid gap-3 sm:grid-cols-2">
              <div className="sm:col-span-2">
                <label className="mb-1 block text-xs text-slate-400">Gemini API Key</label>
                <input
                  type="password"
                  value={override.gemini_api_key ?? ""}
                  onChange={(e) => update("gemini_api_key", e.target.value)}
                  placeholder="AIza..."
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-amber-400 focus:outline-none"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs text-slate-400">规划模型</label>
                <input
                  type="text"
                  value={override.gemini_planner_model ?? ""}
                  onChange={(e) => update("gemini_planner_model", e.target.value)}
                  placeholder={providerStatus?.gemini_planner_model || "gemini-3.5-flash-lite"}
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-amber-400 focus:outline-none"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs text-slate-400">识图模型</label>
                <input
                  type="text"
                  value={override.gemini_vision_model ?? ""}
                  onChange={(e) => update("gemini_vision_model", e.target.value)}
                  placeholder={providerStatus?.gemini_vision_model || "gemini-3.5-flash-lite"}
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-amber-400 focus:outline-none"
                />
              </div>
              <div className="sm:col-span-2">
                <label className="mb-1 block text-xs text-slate-400">Base URL（如需中转代理可填写）</label>
                <input
                  type="text"
                  value={override.gemini_base_url ?? ""}
                  onChange={(e) => update("gemini_base_url", e.target.value)}
                  placeholder="https://generativelanguage.googleapis.com/v1beta"
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-amber-400 focus:outline-none"
                />
              </div>
            </div>
          </div>
        </div>

        <div className="mt-5 flex justify-end gap-2">
          <button
            onClick={onClose}
            className="rounded-lg bg-amber-400 px-4 py-2 text-sm font-semibold text-slate-950 hover:bg-amber-300"
          >
            完成保存
          </button>
        </div>
      </div>
    </div>
  );
}
