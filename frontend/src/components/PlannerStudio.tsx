import { useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { Bot, Loader2, Send, Sparkles, Wand2 } from "lucide-react";
import { chatWithPlanner, generatePlan } from "../api/client";
import type {
  ChatMessage,
  LLMProviderName,
  ModelOverride,
  PlanGenerateResponse,
  ProfilePayload,
} from "../types/planner";

interface PlannerStudioProps {
  profile: ProfilePayload;
  provider: LLMProviderName;
  onChangeProvider: (next: LLMProviderName) => void;
  modelOverride: ModelOverride;
  onPlanGenerated: (res: PlanGenerateResponse) => void;
}

const QUICK_QUESTIONS = [
  "4.8 上半复刻的知更鸟•晴歌，和 5.0 测试服流萤•末光 / 失乡客，我该怎么分配星琼？",
  "结合 5.0「我见奇旅」8~24 人连战和 Ban 位机制，我最值得优先补谁？",
  "如果第一个小保底歪了，怎么调整 4.8 到 5.0 的抽卡止损路线？",
];

export function PlannerStudio({
  profile,
  provider,
  onChangeProvider,
  modelOverride,
  onPlanGenerated,
}: PlannerStudioProps) {
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [usedMeta, setUsedMeta] = useState<string>("");

  const [chatHistory, setChatHistory] = useState<ChatMessage[]>([]);
  const [chatInput, setChatInput] = useState("");
  const [chatLoading, setChatLoading] = useState(false);

  const handleGenerate = async () => {
    setGenerating(true);
    setError(null);
    try {
      const res = await generatePlan({
        profile,
        provider,
        model_override: modelOverride,
      });
      setUsedMeta(`${res.provider_used} / ${res.model_used}`);
      onPlanGenerated(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "生成规划失败");
    } finally {
      setGenerating(false);
    }
  };

  const handleSendChat = async (presetText?: string) => {
    const text = (presetText ?? chatInput).trim();
    if (!text || chatLoading) return;
    setChatLoading(true);
    setError(null);
    const nextHistory: ChatMessage[] = [...chatHistory, { role: "user", content: text }];
    setChatHistory(nextHistory);
    if (!presetText) setChatInput("");

    try {
      const res = await chatWithPlanner({
        profile,
        plan_markdown: profile.latest_plan_markdown,
        history: chatHistory,
        message: text,
        provider,
        model_override: modelOverride,
      });
      setChatHistory([...nextHistory, { role: "assistant", content: res.reply }]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "对话失败");
    } finally {
      setChatLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Control Bar */}
      <div className="flex flex-col gap-4 rounded-2xl border border-amber-300/25 bg-[#121933]/90 p-5 md:flex-row md:items-center md:justify-between">
        <div>
          <h2 className="flex items-center gap-2 text-lg font-semibold text-amber-200">
            <Sparkles className="h-5 w-5" />
            专属 AI 抽卡规划师
          </h2>
          <p className="mt-1 text-xs text-slate-400">
            已自动注入你的 Box、规则诊断结果与蒙特卡洛抽卡账单，AI 专注权衡「强度与厨力」并输出双路线方案。
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <div className="inline-flex rounded-xl border border-slate-700 bg-slate-950 p-1 text-xs">
            {(
              [
                { id: "deepseek", label: "DeepSeek" },
                { id: "gemini", label: "Google Gemini" },
                { id: "mock", label: "离线预览" },
              ] as const
            ).map((opt) => (
              <button
                key={opt.id}
                onClick={() => onChangeProvider(opt.id)}
                className={`rounded-lg px-3 py-1.5 font-medium transition ${
                  provider === opt.id
                    ? "bg-amber-400 text-slate-950"
                    : "text-slate-300 hover:text-white"
                }`}
              >
                {opt.label}
              </button>
            ))}
          </div>

          <button
            onClick={() => void handleGenerate()}
            disabled={generating}
            className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-amber-400 to-yellow-300 px-5 py-2.5 text-sm font-bold text-slate-950 shadow-lg shadow-amber-500/20 transition hover:brightness-105 disabled:opacity-60"
          >
            {generating ? <Loader2 className="h-4 w-4 animate-spin" /> : <Wand2 className="h-4 w-4" />}
            {generating ? "正在为你推演星轨..." : "生成专属抽卡规划"}
          </button>
        </div>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-4 text-sm text-rose-200">
          {error}
        </div>
      )}

      {/* Generated Markdown Plan */}
      <div className="rounded-2xl border border-slate-700/80 bg-[#10172d]/95 p-6">
        <div className="mb-3 flex items-center justify-between border-b border-slate-800 pb-3">
          <span className="text-sm font-semibold text-slate-200">定制抽卡规划报告</span>
          {usedMeta && <span className="text-xs text-slate-400">引擎：{usedMeta}</span>}
        </div>

        {profile.latest_plan_markdown ? (
          <div className="plan-markdown">
            <ReactMarkdown remarkPlugins={[remarkGfm]}>
              {profile.latest_plan_markdown}
            </ReactMarkdown>
          </div>
        ) : (
          <div className="py-10 text-center text-sm text-slate-400">
            点击上方「生成专属抽卡规划」即可产出完整方案。如果没有先填 API Key，也可以先选「离线预览」体验完整效果。
          </div>
        )}
      </div>

      {/* Multi-turn Follow-up Chat */}
      <div className="rounded-2xl border border-slate-700/80 bg-[#121933]/90 p-5">
        <h3 className="mb-3 flex items-center gap-2 text-base font-semibold text-sky-200">
          <Bot className="h-4 w-4" />
          多轮追问与动态微调
        </h3>

        <div className="mb-3 flex flex-wrap gap-2">
          {QUICK_QUESTIONS.map((q) => (
            <button
              key={q}
              onClick={() => void handleSendChat(q)}
              disabled={chatLoading}
              className="rounded-full border border-slate-700 bg-slate-900/80 px-3 py-1 text-xs text-slate-300 hover:border-amber-400/50 hover:text-amber-200"
            >
              {q}
            </button>
          ))}
        </div>

        {chatHistory.length > 0 && (
          <div className="mb-4 max-h-96 space-y-3 overflow-y-auto rounded-xl border border-slate-800 bg-slate-950/60 p-4">
            {chatHistory.map((msg, i) => (
              <div
                key={i}
                className={`rounded-xl p-3 text-sm ${
                  msg.role === "user"
                    ? "ml-8 bg-amber-400/15 text-amber-100"
                    : "mr-8 bg-slate-900 text-slate-200"
                }`}
              >
                <div className="mb-1 text-[11px] font-semibold text-slate-400">
                  {msg.role === "user" ? "你" : "专属规划师"}
                </div>
                <div className="plan-markdown">
                  <ReactMarkdown remarkPlugins={[remarkGfm]}>{msg.content}</ReactMarkdown>
                </div>
              </div>
            ))}
          </div>
        )}

        <div className="flex gap-2">
          <input
            type="text"
            value={chatInput}
            onChange={(e) => setChatInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                void handleSendChat();
              }
            }}
            placeholder="继续追问，比如：如果我把流萤换成抽大黑塔 2 魂怎么样？"
            className="flex-1 rounded-xl border border-slate-700 bg-slate-950 px-3.5 py-2.5 text-sm text-slate-100 placeholder:text-slate-500 focus:border-amber-400 focus:outline-none"
          />
          <button
            onClick={() => void handleSendChat()}
            disabled={chatLoading || !chatInput.trim()}
            className="inline-flex items-center gap-1.5 rounded-xl bg-sky-400 px-4 py-2.5 text-sm font-semibold text-slate-950 hover:bg-sky-300 disabled:opacity-50"
          >
            {chatLoading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />}
            发送
          </button>
        </div>
      </div>
    </div>
  );
}
