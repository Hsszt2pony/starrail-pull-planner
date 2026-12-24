import type {
  BoxDiagnosis,
  CatalogResponse,
  ChatMessage,
  GachaSimulationResponse,
  LLMProviderName,
  ModelOverride,
  OwnedCharacter,
  PlanChatResponse,
  PlanGenerateResponse,
  ProfilePayload,
  ProviderStatusResponse,
  PullTarget,
  ResourceState,
  VisionParseResponse,
} from "../types/planner";

async function requestJson<T>(url: string, init?: RequestInit): Promise<T> {
  const resp = await fetch(url, {
    headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
    ...init,
  });
  if (!resp.ok) {
    let detail = `请求失败 (${resp.status})`;
    try {
      const errBody = await resp.json();
      if (errBody?.detail) {
        detail = typeof errBody.detail === "string" ? errBody.detail : JSON.stringify(errBody.detail);
      }
    } catch {
      // Ignore parse errors for non-JSON error pages
    }
    throw new Error(detail);
  }
  return (await resp.json()) as T;
}

export function fetchCatalog(): Promise<CatalogResponse> {
  return requestJson<CatalogResponse>("/api/catalog");
}

export function fetchProviderStatus(): Promise<ProviderStatusResponse> {
  return requestJson<ProviderStatusResponse>("/api/providers/status");
}

export function loadProfile(profileId = "default"): Promise<ProfilePayload> {
  return requestJson<ProfilePayload>(`/api/profile/${encodeURIComponent(profileId)}`);
}

export function saveProfile(profile: ProfilePayload): Promise<ProfilePayload> {
  return requestJson<ProfilePayload>(`/api/profile/${encodeURIComponent(profile.profile_id)}`, {
    method: "PUT",
    body: JSON.stringify(profile),
  });
}

export function simulateGacha(payload: {
  owned_characters: OwnedCharacter[];
  resources: ResourceState;
  targets: PullTarget[];
}): Promise<GachaSimulationResponse> {
  return requestJson<GachaSimulationResponse>("/api/gacha/simulate", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function diagnoseBox(payload: {
  owned_characters: OwnedCharacter[];
  resources: ResourceState;
  targets: PullTarget[];
}): Promise<BoxDiagnosis> {
  return requestJson<BoxDiagnosis>("/api/box/diagnose", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function generatePlan(payload: {
  profile: ProfilePayload;
  provider: LLMProviderName;
  model_override?: ModelOverride;
}): Promise<PlanGenerateResponse> {
  return requestJson<PlanGenerateResponse>("/api/planner/generate", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function chatWithPlanner(payload: {
  profile: ProfilePayload;
  plan_markdown: string;
  history: ChatMessage[];
  message: string;
  provider: LLMProviderName;
  model_override?: ModelOverride;
}): Promise<PlanChatResponse> {
  return requestJson<PlanChatResponse>("/api/planner/chat", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function parseScreenshot(
  file: File,
  override?: ModelOverride,
): Promise<VisionParseResponse> {
  const formData = new FormData();
  formData.append("file", file);
  if (override?.gemini_api_key) formData.append("gemini_api_key", override.gemini_api_key);
  if (override?.gemini_base_url) formData.append("gemini_base_url", override.gemini_base_url);
  if (override?.gemini_vision_model) formData.append("gemini_vision_model", override.gemini_vision_model);

  const resp = await fetch("/api/vision/parse-screenshot", {
    method: "POST",
    body: formData,
  });
  if (!resp.ok) {
    let detail = `截图识别失败 (${resp.status})`;
    try {
      const errBody = await resp.json();
      if (errBody?.detail) detail = String(errBody.detail);
    } catch {
      // Ignore
    }
    throw new Error(detail);
  }
  return (await resp.json()) as VisionParseResponse;
}
