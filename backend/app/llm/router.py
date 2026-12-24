from __future__ import annotations

from app.config import settings
from app.core.catalog import GameCatalog
from app.llm.deepseek import deepseek_chat
from app.llm.gemini import gemini_generate_text
from app.llm.mock import generate_mock_chat_reply, generate_mock_plan
from app.llm.prompts import (
    build_chat_system_prompt,
    build_plan_user_prompt,
    build_planner_system_prompt,
)
from app.schemas import (
    BoxDiagnosis,
    ChatMessage,
    GachaSimulationResponse,
    LLMProviderName,
    ModelOverride,
    ProfilePayload,
)


def _resolve_deepseek_cfg(override: ModelOverride | None) -> tuple[str, str, str]:
    api_key = (override.deepseek_api_key if override and override.deepseek_api_key else settings.deepseek_api_key).strip()
    base_url = (override.deepseek_base_url if override and override.deepseek_base_url else settings.deepseek_base_url).strip()
    model = (override.deepseek_model if override and override.deepseek_model else settings.deepseek_model).strip()
    return api_key, base_url, model


def _resolve_gemini_cfg(override: ModelOverride | None) -> tuple[str, str, str, str]:
    api_key = (override.gemini_api_key if override and override.gemini_api_key else settings.gemini_api_key).strip()
    base_url = (override.gemini_base_url if override and override.gemini_base_url else settings.gemini_base_url).strip()
    planner_model = (
        override.gemini_planner_model if override and override.gemini_planner_model else settings.gemini_planner_model
    ).strip()
    vision_model = (
        override.gemini_vision_model if override and override.gemini_vision_model else settings.gemini_vision_model
    ).strip()
    return api_key, base_url, planner_model, vision_model


async def run_planner(
    *,
    provider: LLMProviderName,
    profile: ProfilePayload,
    diagnosis: BoxDiagnosis,
    simulation: GachaSimulationResponse,
    catalog: GameCatalog,
    override: ModelOverride | None = None,
) -> tuple[str, str, str]:
    """Returns (provider_used, model_used, plan_markdown)."""
    if provider == "mock":
        return "mock", "offline-rule-engine", generate_mock_plan(profile, diagnosis, simulation, catalog)

    system_prompt = build_planner_system_prompt()
    user_prompt = build_plan_user_prompt(profile, diagnosis, simulation, catalog)

    if provider == "deepseek":
        api_key, base_url, model = _resolve_deepseek_cfg(override)
        if not api_key:
            raise ValueError("尚未配置 DeepSeek API Key，请在 .env 或页面右上角「API 设置」中填写，或先切换到「离线预览模式」。")
        text = await deepseek_chat(
            api_key=api_key,
            base_url=base_url,
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )
        return "deepseek", model, text

    if provider == "gemini":
        api_key, base_url, planner_model, _ = _resolve_gemini_cfg(override)
        if not api_key:
            raise ValueError("尚未配置 Google Gemini API Key，请在 .env 或页面右上角「API 设置」中填写，或先切换到「离线预览模式」。")
        text = await gemini_generate_text(
            api_key=api_key,
            base_url=base_url,
            model=planner_model,
            system_prompt=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
        )
        return "gemini", planner_model, text

    raise ValueError(f"不支持的模型引擎：{provider}")


async def run_planner_chat(
    *,
    provider: LLMProviderName,
    profile: ProfilePayload,
    diagnosis: BoxDiagnosis,
    simulation: GachaSimulationResponse,
    catalog: GameCatalog,
    plan_markdown: str,
    history: list[ChatMessage],
    message: str,
    override: ModelOverride | None = None,
) -> tuple[str, str, str]:
    if provider == "mock":
        return "mock", "offline-rule-engine", generate_mock_chat_reply(message, simulation, diagnosis)

    system_prompt = build_chat_system_prompt(profile, diagnosis, simulation, catalog, plan_markdown)
    chat_messages = [{"role": m.role, "content": m.content} for m in history[-10:]]
    chat_messages.append({"role": "user", "content": message})

    if provider == "deepseek":
        api_key, base_url, model = _resolve_deepseek_cfg(override)
        if not api_key:
            raise ValueError("尚未配置 DeepSeek API Key，请在 .env 或页面右上角「API 设置」中填写。")
        text = await deepseek_chat(
            api_key=api_key,
            base_url=base_url,
            model=model,
            messages=[{"role": "system", "content": system_prompt}, *chat_messages],
        )
        return "deepseek", model, text

    if provider == "gemini":
        api_key, base_url, planner_model, _ = _resolve_gemini_cfg(override)
        if not api_key:
            raise ValueError("尚未配置 Google Gemini API Key，请在 .env 或页面右上角「API 设置」中填写。")
        text = await gemini_generate_text(
            api_key=api_key,
            base_url=base_url,
            model=planner_model,
            system_prompt=system_prompt,
            messages=chat_messages,
        )
        return "gemini", planner_model, text

    raise ValueError(f"不支持的模型引擎：{provider}")
