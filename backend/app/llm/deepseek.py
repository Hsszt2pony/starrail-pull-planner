from __future__ import annotations

import httpx

from app.config import settings


async def deepseek_chat(
    *,
    api_key: str,
    base_url: str,
    model: str,
    messages: list[dict[str, str]],
    temperature: float = 0.6,
    timeout: float = 90.0,
) -> str:
    url = f"{base_url.rstrip('/')}/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
    }
    proxy = settings.http_proxy.strip() or None
    try:
        async with httpx.AsyncClient(timeout=timeout, proxy=proxy) as client:
            resp = await client.post(url, headers=headers, json=payload)
    except httpx.HTTPError as exc:
        raise RuntimeError(f"连接 DeepSeek 网络失败（{type(exc).__name__}）：{exc}") from exc

    if resp.status_code >= 400:
        detail = resp.text[:400]
        raise RuntimeError(f"DeepSeek API 调用失败（HTTP {resp.status_code}）：{detail}")

    data = resp.json()
    try:
        content = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise RuntimeError(f"DeepSeek 返回格式异常：{str(data)[:300]}") from exc

    return content.strip()
