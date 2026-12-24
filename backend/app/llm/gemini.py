from __future__ import annotations

import base64
import re
from typing import Any

import httpx

from app.config import settings


def _mask_secrets(text: str) -> str:
    return re.sub(r"key=[^&\s'\"]+", "key=***", text)


def _build_client(timeout: float) -> httpx.AsyncClient:
    proxy = settings.http_proxy.strip() or None
    return httpx.AsyncClient(timeout=timeout, proxy=proxy)


def _extract_candidate_text(data: dict[str, Any]) -> str:
    candidates = data.get("candidates") or []
    if not candidates:
        block_reason = (data.get("promptFeedback") or {}).get("blockReason")
        raise RuntimeError(f"Gemini 未返回有效内容（blockReason={block_reason}）：{str(data)[:300]}")
    parts = (candidates[0].get("content") or {}).get("parts") or []
    # Skip Gemini 2.5 thinking parts (thought=True) when extracting final text / JSON
    visible = [str(p.get("text", "")) for p in parts if isinstance(p, dict) and not p.get("thought")]
    if not visible:
        visible = [str(p.get("text", "")) for p in parts if isinstance(p, dict)]
    return "".join(visible).strip()


async def gemini_generate_text(
    *,
    api_key: str,
    base_url: str,
    model: str,
    system_prompt: str,
    messages: list[dict[str, str]],
    temperature: float = 0.6,
    timeout: float = 90.0,
) -> str:
    url = f"{base_url.rstrip('/')}/models/{model}:generateContent"
    contents: list[dict[str, Any]] = []
    for msg in messages:
        role = "model" if msg["role"] == "assistant" else "user"
        contents.append({"role": role, "parts": [{"text": msg["content"]}]})

    payload: dict[str, Any] = {
        "systemInstruction": {"parts": [{"text": system_prompt}]},
        "contents": contents,
        "generationConfig": {"temperature": temperature},
    }

    try:
        async with _build_client(timeout) as client:
            resp = await client.post(url, params={"key": api_key}, json=payload)
    except httpx.HTTPError as exc:
        raise RuntimeError(
            f"连接 Google Gemini 网络失败（{type(exc).__name__}）：{_mask_secrets(str(exc))}。"
            "请确认代理已开启（或在 .env 中设置 HTTP_PROXY / GEMINI_BASE_URL）。"
        ) from exc

    if resp.status_code >= 400:
        detail = _mask_secrets(resp.text[:400])
        raise RuntimeError(f"Google Gemini API 调用失败（HTTP {resp.status_code}）：{detail}")

    return _extract_candidate_text(resp.json())


async def gemini_parse_image_json(
    *,
    api_key: str,
    base_url: str,
    model: str,
    prompt: str,
    image_bytes: bytes,
    mime_type: str = "image/jpeg",
    timeout: float = 120.0,
) -> str:
    url = f"{base_url.rstrip('/')}/models/{model}:generateContent"
    encoded = base64.b64encode(image_bytes).decode("ascii")

    gen_config: dict[str, Any] = {
        "temperature": 0.1,
        "responseMimeType": "application/json",
    }
    # Disable heavy thinking on 2.5-flash for fast, clean structured OCR JSON extraction
    if "2.5-flash" in model.lower():
        gen_config["thinkingConfig"] = {"thinkingBudget": 0}

    payload: dict[str, Any] = {
        "contents": [
            {
                "role": "user",
                "parts": [
                    {"text": prompt},
                    {
                        "inlineData": {
                            "mimeType": mime_type,
                            "data": encoded,
                        }
                    },
                ],
            }
        ],
        "generationConfig": gen_config,
    }

    try:
        async with _build_client(timeout) as client:
            resp = await client.post(url, params={"key": api_key}, json=payload)
    except httpx.HTTPError as exc:
        raise RuntimeError(
            f"连接 Google Gemini 识图网络失败（{type(exc).__name__}）：{_mask_secrets(str(exc))}。"
            "请确认代理已开启（或在 .env 中设置 HTTP_PROXY / GEMINI_BASE_URL）。"
        ) from exc

    if resp.status_code >= 400:
        detail = _mask_secrets(resp.text[:400])
        raise RuntimeError(f"Google Gemini 识图调用失败（HTTP {resp.status_code}）：{detail}")

    return _extract_candidate_text(resp.json())
