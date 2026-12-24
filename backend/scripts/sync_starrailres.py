"""离线同步脚本：从开源仓库 StarRailRes 拉取最新角色与光锥客观档案到本地 data/catalog/。

自动支持 GitHub API 原始内容接口与 raw.githubusercontent.com 双源回退，适应国内网络环境。

用法（项目根目录执行）：
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\sync_starrailres.py
"""

from __future__ import annotations

import json
from pathlib import Path

import httpx

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CATALOG_DIR = PROJECT_ROOT / "data" / "catalog"

SOURCES = [
    (
        "https://api.github.com/repos/Mar-7th/StarRailRes/contents/index_new/cn/{filename}",
        {"Accept": "application/vnd.github.raw+json", "User-Agent": "starrail-pull-planner"},
    ),
    (
        "https://raw.githubusercontent.com/Mar-7th/StarRailRes/master/index_new/cn/{filename}",
        {"User-Agent": "starrail-pull-planner"},
    ),
]

ELEMENT_CN_MAP = {
    "Physical": "物理",
    "Fire": "火",
    "Ice": "冰",
    "Thunder": "雷",
    "Lightning": "雷",
    "Wind": "风",
    "Quantum": "量子",
    "Imaginary": "虚数",
}

PATH_CN_MAP = {
    "Warrior": ("Destruction", "毁灭"),
    "Rogue": ("Hunt", "巡猎"),
    "Mage": ("Erudition", "智识"),
    "Shaman": ("Harmony", "同谐"),
    "Warlock": ("Nihility", "虚无"),
    "Knight": ("Preservation", "存护"),
    "Priest": ("Abundance", "丰饶"),
    "Memory": ("Remembrance", "记忆"),
    "Elation": ("Elation", "欢愉"),
}

# Preserve one canonical Trailblazer ID per path (avoid male/female duplicates in Box UI).
PREFERRED_TRAILBLAZER_IDS = {"8001", "8003", "8005", "8007", "8009"}


def _fetch_json(client: httpx.Client, filename: str) -> dict:
    last_err: Exception | None = None
    for template, headers in SOURCES:
        url = template.format(filename=filename)
        try:
            resp = client.get(url, headers=headers)
            if resp.status_code == 200 and resp.content.strip():
                return resp.json()
        except Exception as exc:  # noqa: BLE001
            last_err = exc
    raise RuntimeError(f"无法拉取 {filename}，所有数据源均不可达：{last_err}")


def sync() -> None:
    print("正在从 StarRailRes 拉取最新中文角色与光锥目录...")
    with httpx.Client(timeout=30.0, follow_redirects=True) as client:
        chars_raw = _fetch_json(client, "characters.json")
        lcs_raw = _fetch_json(client, "light_cones.json")

    characters = []
    seen_trailblazer_paths: set[str] = set()

    for cid, item in sorted(chars_raw.items()):
        cid_str = str(cid)
        raw_name = str(item.get("name", "")).strip()
        raw_path = str(item.get("path", ""))
        path_key, path_cn = PATH_CN_MAP.get(raw_path, (raw_path, raw_path or "未知"))

        if not raw_name or raw_name == "{NICKNAME}":
            # Deduplicate male/female Trailblazer variants for the same path
            if path_key in seen_trailblazer_paths:
                continue
            if cid_str.startswith("800") and cid_str not in PREFERRED_TRAILBLAZER_IDS:
                # Check if preferred odd ID exists; if so skip the even twin
                odd_twin = str(int(cid_str) - 1)
                if odd_twin in chars_raw:
                    continue
            seen_trailblazer_paths.add(path_key)
            name = f"开拓者•{path_cn}"
        else:
            name = raw_name

        raw_el = str(item.get("element", ""))
        el_key = "Lightning" if raw_el == "Thunder" else raw_el
        el_cn = ELEMENT_CN_MAP.get(raw_el, raw_el)

        characters.append(
            {
                "id": cid_str,
                "name": name,
                "rarity": int(item.get("rarity", 4)),
                "element": el_key,
                "element_cn": el_cn,
                "path": path_key,
                "path_cn": path_cn,
                "icon": str(item.get("icon", "")),
            }
        )

    characters.sort(key=lambda c: (-c["rarity"], c["id"]))

    light_cones = []
    for lcid, item in sorted(lcs_raw.items()):
        name = str(item.get("name", "")).strip()
        if not name:
            continue
        raw_path = str(item.get("path", ""))
        path_key, path_cn = PATH_CN_MAP.get(raw_path, (raw_path, raw_path or "未知"))
        light_cones.append(
            {
                "id": str(lcid),
                "name": name,
                "rarity": int(item.get("rarity", 3)),
                "path": path_key,
                "path_cn": path_cn,
                "icon": str(item.get("icon", "")),
            }
        )

    light_cones.sort(key=lambda lc: (-lc["rarity"], lc["id"]))

    CATALOG_DIR.mkdir(parents=True, exist_ok=True)
    (CATALOG_DIR / "characters.json").write_text(
        json.dumps(characters, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (CATALOG_DIR / "light_cones.json").write_text(
        json.dumps(light_cones, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"同步完成：共写入 {len(characters)} 名角色、{len(light_cones)} 张光锥到 {CATALOG_DIR}")


if __name__ == "__main__":
    sync()
