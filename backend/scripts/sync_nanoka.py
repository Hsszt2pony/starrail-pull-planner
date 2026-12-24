"""离线同步脚本（主数据源）：从 hsr.nanoka.cc 同步最新正式服 + 测试服角色/光锥名录与核心技能/星魂摘要。

功能：
1. 读取 static.nanoka.cc/manifest.json 自动识别正式服版本（live）与最新测试服版本（latest）。
2. 拉取全量角色（去重开拓者男女体，支持欢愉/终末等全部命途，标注 is_beta 与 is_enhanced）与全量光锥。
3. 为最新 4.x 角色、测试服角色、加强老角色与关键开拓者形态拉取中文技能/星魂原文，自动代入倍率并清洗标签，写入 data/catalog/kits.json。
4. 若 nanoka.cc 暂时不可达，可退回运行 backend/scripts/sync_starrailres.py。

用法（项目根目录执行）：
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\sync_nanoka.py
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\sync_nanoka.py --all-kits
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import time

import httpx

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CATALOG_DIR = PROJECT_ROOT / "data" / "catalog"
ASSETS_CHAR_DIR = PROJECT_ROOT / "data" / "assets" / "characters"
ASSETS_LC_DIR = PROJECT_ROOT / "data" / "assets" / "light_cones"
BASE_URL = "https://static.nanoka.cc"
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) starrail-pull-planner"}
KNOWN_EX_RANK_IDS = {"1213", "1308", "1204"}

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
    "Finality": ("Finality", "终末"),
}

PREFERRED_TRAILBLAZER_IDS = {"8001", "8003", "8005", "8007", "8009", "8011"}

SKILL_TYPE_LABELS = {
    "Normal": "普攻",
    "BPSkill": "战技",
    "Ultra": "终结技",
    "Talent": "天赋",
    "Maze": "秘技",
    "Servant": "忆灵技",
}


def strip_rich_tags(text: str) -> str:
    cleaned = re.sub(r"<[^>]+>", "", text or "")
    cleaned = cleaned.replace("\\n", "\n")
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()


def render_hsr_template(text: str, params: list[float] | None) -> str:
    if not text:
        return ""
    params = params or []

    def _replace(match: re.Match[str]) -> str:
        idx = int(match.group(1)) - 1
        fmt = match.group(2)
        pct = match.group(3) == "%"
        if idx < 0 or idx >= len(params):
            return match.group(0)
        val = float(params[idx])
        if pct:
            val *= 100.0
        if fmt == "i":
            num = str(int(round(val)))
        elif fmt == "f1":
            num = f"{val:.1f}"
        elif fmt == "f2":
            num = f"{val:.2f}"
        else:
            num = f"{val:.1f}".rstrip("0").rstrip(".")
        return f"{num}%" if pct else num

    rendered = re.sub(r"#(\d+)\[([a-z0-9]+)\](%?)", _replace, text)
    return strip_rich_tags(rendered)


def parse_rarity(raw_rank: object, default: int = 4) -> int:
    text = str(raw_rank or "")
    match = re.search(r"(\d)$", text)
    return int(match.group(1)) if match else default


def fetch_json_retry(url: str, retries: int = 4, timeout: float = 25.0) -> dict:
    last_err: Exception | None = None
    for attempt in range(retries):
        try:
            with httpx.Client(timeout=timeout, follow_redirects=True, headers=HEADERS) as client:
                resp = client.get(url)
            if resp.status_code == 200 and resp.content.strip():
                return resp.json()
            last_err = RuntimeError(f"HTTP {resp.status_code} for {url}")
        except Exception as exc:  # noqa: BLE001
            last_err = exc
        time.sleep(0.8 * (attempt + 1))
    raise RuntimeError(f"拉取失败 {url}: {last_err}")


def extract_character_kit(
    detail: dict,
    char_id: str,
    name: str,
    is_beta: bool,
    char_name_map: dict[str, str],
    lc_name_map: dict[str, str],
) -> dict:
    skills_out: list[dict[str, str]] = []
    seen_skill_names: set[str] = set()
    raw_skills = detail.get("skills") or {}

    for sk in raw_skills.values():
        if not isinstance(sk, dict):
            continue
        sk_name = strip_rich_tags(str(sk.get("name") or ""))
        if not sk_name or sk_name in seen_skill_names:
            continue
        sk_type = str(sk.get("type") or "")
        type_label = strip_rich_tags(str(sk.get("type_name") or "")) or SKILL_TYPE_LABELS.get(sk_type, "天赋/特性")
        # Pick standard Lv.10 (or Lv.6 for Basic Attack, or max available <=10)
        levels = sk.get("level") or {}
        preferred_lv = "6" if sk_type == "Normal" else "10"
        lv_entry = levels.get(preferred_lv)
        if not lv_entry and levels:
            lv_keys = sorted(levels.keys(), key=lambda x: int(x) if str(x).isdigit() else 0)
            lv_entry = levels[lv_keys[-1]]
        params = (lv_entry or {}).get("param_list") or []
        desc = render_hsr_template(str(sk.get("desc") or sk.get("simple_desc") or ""), params)
        if not desc:
            continue
        seen_skill_names.add(sk_name)
        skills_out.append(
            {
                "type": type_label,
                "name": sk_name,
                "desc": desc[:320],
            }
        )
        if len(skills_out) >= 6:
            break

    ranks_out: list[dict[str, str]] = []
    raw_ranks = detail.get("ranks") or {}
    for rk_key in sorted(raw_ranks.keys(), key=lambda x: int(x) if str(x).isdigit() else 99):
        rk = raw_ranks[rk_key]
        if not isinstance(rk, dict):
            continue
        rk_name = strip_rich_tags(str(rk.get("name") or ""))
        rk_desc = render_hsr_template(str(rk.get("desc") or ""), rk.get("param_list") or [])
        if rk_desc:
            ranks_out.append({"eidolon": str(rk_key), "name": rk_name, "desc": rk_desc[:260]})

    # Official recommended teams & lightcones from nanoka.cc (AvatarRecommend)
    rec_teams: list[list[str]] = []
    for team_entry in (detail.get("teams") or [])[:2]:
        if not isinstance(team_entry, dict):
            continue
        members = [
            char_name_map.get(str(mid), str(mid))
            for mid in (team_entry.get("member_list") or [])
        ]
        if members:
            rec_teams.append([name, *members])

    rec_lcs: list[str] = [
        lc_name_map.get(str(lcid), str(lcid))
        for lcid in (detail.get("lightcones") or [])[:3]
        if str(lcid) in lc_name_map
    ]

    # Extract official ex_ranks (奇缘星魂) if present
    ex_rank_name = ""
    ex_rank_desc = ""
    raw_ex = detail.get("ex_ranks") or {}
    if isinstance(raw_ex, dict) and raw_ex:
        first_ex = next(iter(raw_ex.values()))
        if isinstance(first_ex, dict):
            ex_rank_name = strip_rich_tags(str(first_ex.get("name") or ""))
            ex_rank_desc = render_hsr_template(
                str(first_ex.get("desc") or ""),
                first_ex.get("param_list") or [],
            )[:320]

    # Build a crisp one-line summary for cards/UI
    summary_parts = [f"{s['type']}「{s['name']}」" for s in skills_out[:3]]
    short_summary = " / ".join(summary_parts)

    return {
        "id": char_id,
        "name": name,
        "is_beta": is_beta,
        "has_enhanced": bool(detail.get("enhanced")),
        "has_ex_rank": bool(ex_rank_name),
        "ex_rank_name": ex_rank_name,
        "ex_rank_desc": ex_rank_desc,
        "short_summary": short_summary,
        "recommended_teams": rec_teams,
        "recommended_light_cones": rec_lcs,
        "skills": skills_out,
        "eidolons": ranks_out,
    }


def download_character_icon(cid: str, force: bool = False) -> bool:
    ASSETS_CHAR_DIR.mkdir(parents=True, exist_ok=True)
    target = ASSETS_CHAR_DIR / f"{cid}.webp"
    if target.exists() and target.stat().st_size > 500 and not force:
        return True
    url = f"{BASE_URL}/assets/hsr/avatarroundicon/{cid}.webp"
    for attempt in range(3):
        try:
            with httpx.Client(timeout=20.0, follow_redirects=True, headers=HEADERS) as client:
                resp = client.get(url)
            if resp.status_code == 200 and len(resp.content) > 500:
                target.write_bytes(resp.content)
                return True
            if resp.status_code == 404:
                return False
        except Exception:  # noqa: BLE001
            time.sleep(0.6 * (attempt + 1))
    return False


def download_light_cone_icon(lcid: str, force: bool = False) -> bool:
    ASSETS_LC_DIR.mkdir(parents=True, exist_ok=True)
    target = ASSETS_LC_DIR / f"{lcid}.webp"
    if target.exists() and target.stat().st_size > 500 and not force:
        return True
    urls = [
        f"{BASE_URL}/assets/hsr/itemfigures/{lcid}.webp",
        f"{BASE_URL}/assets/hsr/lightconemediumicon/{lcid}.webp",
    ]
    for url in urls:
        for attempt in range(2):
            try:
                with httpx.Client(timeout=20.0, follow_redirects=True, headers=HEADERS) as client:
                    resp = client.get(url)
                if resp.status_code == 200 and len(resp.content) > 500:
                    if "lightconemediumicon" in url:
                        from io import BytesIO
                        from PIL import Image

                        im = Image.open(BytesIO(resp.content)).convert("RGBA")
                        if max(im.size) > 160:
                            im.thumbnail((160, 160), Image.Resampling.LANCZOS)
                        im.save(target, format="WEBP", quality=85)
                    else:
                        target.write_bytes(resp.content)
                    return True
                if resp.status_code == 404:
                    break
            except Exception:  # noqa: BLE001
                time.sleep(0.6 * (attempt + 1))
    return False


def sync(all_kits: bool = False, kits_only: bool = False, skip_icons: bool = False) -> None:
    if kits_only and (CATALOG_DIR / "characters.json").exists() and (CATALOG_DIR / "light_cones.json").exists():
        meta_path = CATALOG_DIR / "source_meta.json"
        meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
        live_ver = str(meta.get("live_version", "4.8"))
        latest_ver = str(meta.get("latest_version", "4.8.51"))
        characters = json.loads((CATALOG_DIR / "characters.json").read_text(encoding="utf-8"))
        light_cones = json.loads((CATALOG_DIR / "light_cones.json").read_text(encoding="utf-8"))
        print(f"使用本地已同步目录（{live_ver} / {latest_ver}），仅增量刷新技能、官方配队与光锥推荐...")
    else:
        print("正在连接 static.nanoka.cc 读取星穹铁道版本清单...")
        manifest = fetch_json_retry(f"{BASE_URL}/manifest.json")
        hsr_info = manifest["hsr"]
        live_ver = str(hsr_info["live"])
        latest_ver = str(hsr_info["latest"])
        new_char_ids = {str(x) for x in hsr_info.get("new", {}).get("character", [])}
        new_lc_ids = {str(x) for x in hsr_info.get("new", {}).get("lightcone", [])}
        print(f"检测到版本：正式服 {live_ver} | 最新（含测试服） {latest_ver}")

        latest_chars = fetch_json_retry(f"{BASE_URL}/hsr/{latest_ver}/character.json")
        latest_lcs = fetch_json_retry(f"{BASE_URL}/hsr/{latest_ver}/lightcone.json")
        try:
            live_chars = fetch_json_retry(f"{BASE_URL}/hsr/{live_ver}/character.json", retries=2, timeout=20.0)
        except Exception:  # noqa: BLE001
            live_chars = {}
        try:
            live_lcs = fetch_json_retry(f"{BASE_URL}/hsr/{live_ver}/lightcone.json", retries=2, timeout=20.0)
        except Exception:  # noqa: BLE001
            live_lcs = {}

        characters = []
        seen_tb_paths: set[str] = set()

        for cid, item in sorted(latest_chars.items()):
            cid_str = str(cid)
            raw_name = strip_rich_tags(str(item.get("zh") or item.get("en") or ""))
            raw_path = str(item.get("baseType") or "")
            path_key, path_cn = PATH_CN_MAP.get(raw_path, (raw_path, raw_path or "未知"))
            raw_el = str(item.get("damageType") or "")
            el_key = "Lightning" if raw_el == "Thunder" else raw_el
            el_cn = ELEMENT_CN_MAP.get(raw_el, raw_el)

            if not raw_name or raw_name == "{NICKNAME}":
                if path_key in seen_tb_paths:
                    continue
                if cid_str.startswith("80") and cid_str not in PREFERRED_TRAILBLAZER_IDS:
                    odd_twin = str(int(cid_str) - 1)
                    if odd_twin in latest_chars:
                        continue
                seen_tb_paths.add(path_key)
                name = f"开拓者•{path_cn}"
            else:
                name = raw_name

            is_beta = (item.get("release") is None) or (bool(live_chars) and cid_str not in live_chars)
            is_enhanced = (cid_str in new_char_ids) and not is_beta
            rarity = parse_rarity(item.get("rank"), default=4)

            characters.append(
                {
                    "id": cid_str,
                    "name": name,
                    "rarity": rarity,
                    "element": el_key,
                    "element_cn": el_cn,
                    "path": path_key,
                    "path_cn": path_cn,
                    "icon": f"icon/character/{cid_str}.png",
                    "is_beta": is_beta,
                    "is_enhanced": is_enhanced,
                }
            )

        characters.sort(key=lambda c: (c["is_beta"], -c["rarity"], c["id"]))

        light_cones = []
        for lcid, item in sorted(latest_lcs.items()):
            lcid_str = str(lcid)
            name = strip_rich_tags(str(item.get("zh") or item.get("en") or ""))
            if not name:
                continue
            raw_path = str(item.get("baseType") or "")
            path_key, path_cn = PATH_CN_MAP.get(raw_path, (raw_path, raw_path or "未知"))
            rarity = parse_rarity(item.get("rank"), default=3)
            is_beta = bool(live_lcs) and (lcid_str not in live_lcs) or (lcid_str in new_lc_ids and not live_lcs)
            light_cones.append(
                {
                    "id": lcid_str,
                    "name": name,
                    "rarity": rarity,
                    "path": path_key,
                    "path_cn": path_cn,
                    "icon": f"icon/light_cone/{lcid_str}.png",
                    "is_beta": is_beta,
                }
            )

        light_cones.sort(key=lambda lc: (lc["is_beta"], -lc["rarity"], lc["id"]))

    # Fetch cleaned Chinese skill, official teams & ex_ranks for latest/beta/enhanced/Trailblazer/ex_rank characters
    if all_kits:
        kit_targets = characters
    else:
        kit_targets = [
            c
            for c in characters
            if c["is_beta"]
            or c["is_enhanced"]
            or c["id"] in KNOWN_EX_RANK_IDS
            or c["id"].startswith(("14", "15", "16", "80"))
            or c["id"] in ("1014", "1015")
        ]

    char_name_map = {c["id"]: c["name"] for c in characters}
    lc_name_map = {lc["id"]: lc["name"] for lc in light_cones}

    print(f"正在拉取 {len(kit_targets)} 名最新/测试服/开拓者角色的中文技能、官方配队与星魂详情...")
    kits: dict[str, dict] = {}
    failed_kits: list[str] = []

    def _fetch_one_kit(c: dict) -> tuple[str, dict | None]:
        url = f"{BASE_URL}/hsr/{latest_ver}/zh/character/{c['id']}.json"
        try:
            detail = fetch_json_retry(url, retries=3, timeout=20.0)
            return c["id"], extract_character_kit(
                detail, c["id"], c["name"], c["is_beta"], char_name_map, lc_name_map
            )
        except Exception:  # noqa: BLE001
            return c["id"], None

    with ThreadPoolExecutor(max_workers=6) as pool:
        futures = [pool.submit(_fetch_one_kit, c) for c in kit_targets]
        for fut in as_completed(futures):
            cid_res, kit_data = fut.result()
            if kit_data:
                kits[cid_res] = kit_data
            else:
                failed_kits.append(cid_res)

    # Merge ex_ranks metadata and local icon URLs into characters.json
    for c in characters:
        kit = kits.get(c["id"]) or {}
        c["has_ex_rank"] = bool(kit.get("has_ex_rank"))
        c["ex_rank_name"] = str(kit.get("ex_rank_name") or "")
        c["ex_rank_desc"] = str(kit.get("ex_rank_desc") or "")

    downloaded_icons = 0
    downloaded_lc_icons = 0
    if not skip_icons:
        print(f"正在下载/校验 {len(characters)} 位角色头像到本地 data/assets/characters/ ...")
        with ThreadPoolExecutor(max_workers=8) as pool:
            futs = {pool.submit(download_character_icon, c["id"]): c for c in characters}
            for fut in as_completed(futs):
                c = futs[fut]
                if fut.result():
                    c["icon"] = f"/api/assets/characters/{c['id']}.webp"
                    downloaded_icons += 1
        print(f"角色头像就绪：{downloaded_icons}/{len(characters)}")

        print(f"正在下载/校验 {len(light_cones)} 张光锥图标到本地 data/assets/light_cones/ ...")
        with ThreadPoolExecutor(max_workers=8) as pool:
            futs_lc = {pool.submit(download_light_cone_icon, lc["id"]): lc for lc in light_cones}
            for fut in as_completed(futs_lc):
                lc = futs_lc[fut]
                if fut.result():
                    lc["icon"] = f"/api/assets/light_cones/{lc['id']}.webp"
                    downloaded_lc_icons += 1
        print(f"光锥图标就绪：{downloaded_lc_icons}/{len(light_cones)}")

    CATALOG_DIR.mkdir(parents=True, exist_ok=True)
    (CATALOG_DIR / "characters.json").write_text(
        json.dumps(characters, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (CATALOG_DIR / "light_cones.json").write_text(
        json.dumps(light_cones, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (CATALOG_DIR / "kits.json").write_text(
        json.dumps(kits, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (CATALOG_DIR / "source_meta.json").write_text(
        json.dumps(
            {
                "source": "hsr.nanoka.cc",
                "live_version": live_ver,
                "latest_version": latest_ver,
                "data_version_label": f"正式服 {live_ver} / 测试服 {latest_ver}",
                "synced_at": datetime.now(timezone.utc).isoformat(),
                "character_count": len(characters),
                "light_cone_count": len(light_cones),
                "kit_count": len(kits),
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(
        f"同步完成：{len(characters)} 名角色（含 {sum(1 for c in characters if c['is_beta'])} 名测试服）、"
        f"{len(light_cones)} 张光锥、{len(kits)} 份技能星魂摘要已写入 {CATALOG_DIR}"
    )
    if failed_kits:
        print(f"注意：以下 {len(failed_kits)} 个角色技能详情拉取失败（不影响基础名录）：{failed_kits}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Sync HSR catalog, kits, ex_ranks & icons from hsr.nanoka.cc")
    parser.add_argument("--all-kits", action="store_true", help="缓存全部角色的技能与星魂摘要")
    parser.add_argument("--kits-only", action="store_true", help="复用本地目录，仅增量刷新技能、奇缘星魂与头像")
    parser.add_argument("--skip-icons", action="store_true", help="跳过角色头像下载")
    args = parser.parse_args()
    sync(all_kits=args.all_kits, kits_only=args.kits_only, skip_icons=args.skip_icons)
