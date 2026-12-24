from __future__ import annotations

import asyncio
import io
import json
import re
from PIL import Image

from app.core.catalog import GameCatalog
from app.core.trailblazer import get_released_trailblazers
from app.llm.gemini import gemini_parse_image_json
from app.llm.router import _resolve_gemini_cfg
from app.schemas import ModelOverride, ParsedCharacterCandidate, VisionParseResponse
from app.vision.lc_matcher import match_light_cones_for_candidates

ROMAN_TO_INT = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5}
CONFIDENCE_RANK = {"low": 0, "medium": 1, "high": 2}


def _to_rgb(img: Image.Image) -> Image.Image:
    if img.mode == "RGBA":
        background = Image.new("RGB", img.size, (15, 23, 42))
        background.paste(img, mask=img.split()[3])
        return background
    if img.mode != "RGB":
        return img.convert("RGB")
    return img


def slice_screenshot_for_vision(raw_bytes: bytes) -> list[tuple[bytes, str]]:
    """Prepare one or multiple overlapping high-resolution strips for Miyoushe screenshots.

    Miyoushe full-box screenshots are very tall (e.g., aspect ratio 5:1 to 8:1).
    Shrinking the whole image to a single frame crushes horizontal resolution and makes
    character names / eidolon numbers / light cone icons unreadable. Instead, tall images
    are sliced into overlapping vertical strips keeping crisp horizontal width.
    """
    img = _to_rgb(Image.open(io.BytesIO(raw_bytes)))
    width, height = img.size

    # Normalize width into a crisp sweet spot [720, 1440] without distorting aspect ratio.
    if width < 720 and height > width:
        scale = min(2.5, 900 / width)
        img = img.resize((int(width * scale), int(height * scale)), Image.Resampling.LANCZOS)
        width, height = img.size
    elif width > 1440:
        scale = 1440 / width
        img = img.resize((int(width * scale), int(height * scale)), Image.Resampling.LANCZOS)
        width, height = img.size

    # Single frame if not an ultra-tall screenshot
    if height / max(width, 1) <= 1.85:
        out = io.BytesIO()
        img.save(out, format="JPEG", quality=90)
        return [(out.getvalue(), "image/jpeg")]

    # Tall Miyoushe long screenshot -> overlapping horizontal strips (~1.65 * width tall)
    strip_height = max(720, int(width * 1.65))
    overlap = int(strip_height * 0.16)
    step = max(240, strip_height - overlap)

    strips: list[tuple[bytes, str]] = []
    y = 0
    while y < height:
        y2 = min(height, y + strip_height)
        crop = img.crop((0, y, width, y2))
        out = io.BytesIO()
        crop.save(out, format="JPEG", quality=90)
        strips.append((out.getvalue(), "image/jpeg"))
        if y2 >= height:
            break
        y += step

    return strips


def _parse_superimpose(raw_val: object) -> int:
    if isinstance(raw_val, int):
        return max(1, min(5, raw_val))
    text = str(raw_val or "1").strip().upper()
    if text in ROMAN_TO_INT:
        return ROMAN_TO_INT[text]
    digits = re.sub(r"\D", "", text)
    if digits:
        return max(1, min(5, int(digits)))
    return 1


def _build_vision_prompt(catalog: GameCatalog, slice_idx: int, total_slices: int) -> str:
    char_names = "、".join(c.name for c in catalog.characters)
    slice_hint = (
        f"当前是长图切分后的第 {slice_idx + 1}/{total_slices} 段。"
        "如果顶部或底部边缘存在被切掉一半、姓名或星魂看不全的卡片，请跳过半截卡片（相邻切片会完整覆盖它）。"
        if total_slices > 1
        else "当前为单张完整截图。"
    )
    return (
        "你是高精度的《崩坏：星穹铁道》米游社战绩/角色一览截图解析助手。\n"
        f"{slice_hint}\n"
        "请按从左到右、从上到下的顺序，识别本图中所有**完整可见**的角色卡片，输出严格 JSON 对象，不要包含额外说明。\n\n"
        "米游社战绩卡片结构说明（请逐项精准读取）：\n"
        "1. 卡片左侧：角色立绘、左上角【属性图标 + 命途图标】、底部白色【角色名】。\n"
        "   - 特别注意：若名称仅写「开拓者」或「三月七」，请务必识别左上角属性与命途填入 element_cn / path_cn（如 冰/记忆、虚数/同谐、雷/欢愉、虚数/巡猎）。\n"
        "   - 特别注意区分同名 SP 与相近角色：`银狼` vs `银狼LV.999`、`花火` vs `火花`、`黑塔` vs `大黑塔`、`丹恒` vs `丹恒•饮月` vs `丹恒•腾荒`、`知更鸟` vs `知更鸟•晴歌`、`砂金` vs `砂金•戏浪`。\n"
        "2. 卡片右上：`Lv.XX` 为等级，右侧星星图标旁的阿拉伯数字（0~6）为星魂 `eidolon`。\n"
        "3. 卡片右下（光锥区域）：\n"
        "   - 若显示灰色沙漏图标，说明未装备光锥：`has_light_cone: false`, `light_cone_name: null`。\n"
        "   - 若显示光锥缩略图：左上角圆形罗马数字 `I/II/III/IV/V` 对应叠影 `1/2/3/4/5`；底部星数为 `light_cone_rarity`（3/4/5）。\n"
        "   - 由于米游社长图不印光锥文字，仅在非常确定光锥图画时填写 `light_cone_name`，拿不准请填 `null`（后端会自动做本地光锥图标精准比对）。\n"
        "4. 奇缘星魂角标：若角色立绘**右上角**带有黑色圆形星芒角标（如丹恒•饮月、黄泉、景元），请填 `has_ex_rank_badge: true`，否则 `false`。\n\n"
        "输出严格 JSON 格式：\n"
        "{\n"
        '  "summary": "简短说明本段识别到的角色数量",\n'
        '  "characters": [\n'
        "    {\n"
        '      "name": "卡片底部显示的准确角色名",\n'
        '      "element_cn": "物理|火|冰|雷|风|量子|虚数|null",\n'
        '      "path_cn": "毁灭|巡猎|智识|同谐|虚无|存护|丰饶|记忆|欢愉|终末|null",\n'
        '      "eidolon": 0,\n'
        '      "level": 80,\n'
        '      "has_ex_rank_badge": false,\n'
        '      "has_light_cone": true,\n'
        '      "light_cone_name": null,\n'
        '      "light_cone_rarity": 5,\n'
        '      "superimpose": 1,\n'
        '      "confidence": "high | medium | low"\n'
        "    }\n"
        "  ]\n"
        "}\n\n"
        f"标准角色名参考（若图片中出现列表外的新角色，请原样输出图片上的真实姓名）：\n{char_names}\n"
    )


def _safe_int(raw_val: object, default: int, lo: int, hi: int) -> int:
    if isinstance(raw_val, bool):
        return default
    if isinstance(raw_val, (int, float)):
        return max(lo, min(hi, int(round(raw_val))))
    digits = re.sub(r"\D", "", str(raw_val or ""))
    if digits:
        return max(lo, min(hi, int(digits)))
    return default


def _extract_json_block(text: str) -> dict:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    parsed = json.loads(cleaned)
    if isinstance(parsed, list):
        return {"summary": "", "characters": parsed}
    if not isinstance(parsed, dict):
        raise json.JSONDecodeError("Expected JSON object or list", cleaned, 0)
    return parsed


def _merge_candidates(
    batches: list[list[ParsedCharacterCandidate]],
) -> list[ParsedCharacterCandidate]:
    """Deduplicate characters appearing in overlapping slice margins, keeping best match."""
    merged: dict[str, ParsedCharacterCandidate] = {}
    order: list[str] = []

    for batch in batches:
        for cand in batch:
            key = cand.character_id or f"raw:{cand.raw_name.strip().lower()}"
            if key not in merged:
                merged[key] = cand
                order.append(key)
            else:
                prev = merged[key]
                prev_score = (CONFIDENCE_RANK[prev.confidence], 1 if prev.light_cone_id else 0, prev.level)
                curr_score = (CONFIDENCE_RANK[cand.confidence], 1 if cand.light_cone_id else 0, cand.level)
                if curr_score > prev_score:
                    merged[key] = cand

    return [merged[k] for k in order]


async def parse_miyoushe_screenshot(
    *,
    image_bytes: bytes,
    catalog: GameCatalog,
    override: ModelOverride | None = None,
) -> VisionParseResponse:
    api_key, base_url, _, vision_model = _resolve_gemini_cfg(override)
    if not api_key:
        raise ValueError("米游社截图识别需要配置 Google Gemini API Key（可在 .env 或右上角「API 设置」中填写）。")

    strips = slice_screenshot_for_vision(image_bytes)
    total_slices = len(strips)

    async def _parse_one(idx: int, strip_bytes: bytes, mime_type: str) -> tuple[str, list[ParsedCharacterCandidate], list[str]]:
        prompt = _build_vision_prompt(catalog, idx, total_slices)
        raw_text = ""
        last_err: Exception | None = None
        for attempt in range(2):
            try:
                raw_text = await gemini_parse_image_json(
                    api_key=api_key,
                    base_url=base_url,
                    model=vision_model,
                    prompt=prompt,
                    image_bytes=strip_bytes,
                    mime_type=mime_type,
                )
                last_err = None
                break
            except RuntimeError as exc:
                last_err = exc
                if attempt == 0:
                    await asyncio.sleep(1.0)
        if last_err is not None:
            raise last_err

        try:
            parsed = _extract_json_block(raw_text)
        except json.JSONDecodeError as exc:
            raise RuntimeError(
                f"第 {idx + 1}/{total_slices} 段识图未返回合法 JSON：{raw_text[:200]}"
            ) from exc

        cands: list[ParsedCharacterCandidate] = []
        notes: list[str] = []

        raw_chars = parsed.get("characters")
        if not isinstance(raw_chars, list):
            raw_chars = []

        for entry in raw_chars:
            if not isinstance(entry, dict):
                continue
            raw_name = str(entry.get("name", "")).strip()
            if not raw_name:
                continue

            el_hint = entry.get("element_cn")
            path_hint = entry.get("path_cn")
            matched_char = catalog.find_character_by_text(
                raw_name,
                element_hint=str(el_hint) if el_hint else None,
                path_hint=str(path_hint) if path_hint else None,
            )

            has_lc = entry.get("has_light_cone", True)
            if isinstance(has_lc, str):
                has_lc = has_lc.strip().lower() not in ("false", "0", "no", "none", "null")
            raw_lc = entry.get("light_cone_name") if has_lc else None
            if isinstance(raw_lc, str) and raw_lc.strip().lower() in ("null", "none", "无", ""):
                raw_lc = None
            matched_lc = catalog.find_light_cone_by_text(str(raw_lc)) if raw_lc else None

            lc_rarity_raw = entry.get("light_cone_rarity")
            lc_rarity_int = _safe_int(lc_rarity_raw, 0, 0, 5) if has_lc and lc_rarity_raw is not None else 0
            lc_rarity = lc_rarity_int if lc_rarity_int in (3, 4, 5) else None

            eidolon = _safe_int(entry.get("eidolon"), 0, 0, 6)
            level = _safe_int(entry.get("level"), 80, 1, 80)
            superimpose = _parse_superimpose(entry.get("superimpose")) if has_lc else 1
            raw_ex_badge = entry.get("has_ex_rank_badge", False)
            ex_unlocked = bool(
                matched_char
                and matched_char.has_ex_rank
                and (raw_ex_badge is True or str(raw_ex_badge).strip().lower() == "true")
            )

            confidence = entry.get("confidence", "medium")
            if confidence not in ("high", "medium", "low"):
                confidence = "medium"

            if not matched_char:
                confidence = "low"
                notes.append(f"图鉴暂未收录角色「{raw_name}」（可运行 sync_starrailres.py 更新最新目录）")

            cands.append(
                ParsedCharacterCandidate(
                    raw_name=raw_name,
                    character_id=matched_char.id if matched_char else None,
                    matched_name=matched_char.name if matched_char else None,
                    element_cn=matched_char.element_cn if matched_char else (str(el_hint) if el_hint else None),
                    path_cn=matched_char.path_cn if matched_char else (str(path_hint) if path_hint else None),
                    eidolon=eidolon,
                    level=level,
                    ex_rank_unlocked=ex_unlocked,
                    raw_light_cone_name=str(raw_lc) if raw_lc else None,
                    light_cone_id=matched_lc.id if matched_lc else None,
                    matched_light_cone_name=matched_lc.name if matched_lc else None,
                    light_cone_rarity=lc_rarity,
                    superimpose=superimpose,
                    confidence=confidence,
                )
            )

        return str(parsed.get("summary", "")), cands, notes

    # Limit concurrency to avoid rate spikes on long screenshots
    semaphore = asyncio.Semaphore(3)

    async def _bounded(idx: int, strip_bytes: bytes, mime_type: str):
        async with semaphore:
            return await _parse_one(idx, strip_bytes, mime_type)

    results = await asyncio.gather(
        *[_bounded(idx, data, mime) for idx, (data, mime) in enumerate(strips)]
    )

    batches = [r[1] for r in results]
    merged_characters = _merge_candidates(batches)

    # Local visual Light Cone matching on Miyoushe 3-column grid BEFORE appending synthetic Trailblazer rows
    lc_icons_matched = match_light_cones_for_candidates(image_bytes, merged_characters, catalog)

    # Auto-detect Trailblazer hidden multi-path expansion & March 7th hint
    tb_expanded_ids: list[str] = []
    tb_match = next((c for c in merged_characters if c.character_id and c.character_id.startswith("80")), None)
    if tb_match:
        existing_ids = {c.character_id for c in merged_characters if c.character_id}
        for tb in get_released_trailblazers(catalog):
            if tb.id not in existing_ids:
                tb_expanded_ids.append(tb.id)
                merged_characters.append(
                    ParsedCharacterCandidate(
                        raw_name=f"{tb.name}（隐藏命途自动展开）",
                        character_id=tb.id,
                        matched_name=tb.name,
                        element_cn=tb.element_cn,
                        path_cn=tb.path_cn,
                        eidolon=6,
                        level=tb_match.level,
                        confidence="medium",
                    )
                )

    march7th_hint = any(c.character_id == "1001" for c in merged_characters) and not any(
        c.character_id == "1224" for c in merged_characters
    )

    seen_notes: list[str] = []
    for _, _, notes in results:
        for note in notes:
            if note not in seen_notes:
                seen_notes.append(note)

    tb_note = (
        f"（检测到开拓者，已自动联动展开 {len(tb_expanded_ids)} 个隐藏已实装命途，导入后可微调各命途星魂）"
        if tb_expanded_ids
        else ""
    )
    lc_note = f"，本地图标精准匹配 {lc_icons_matched} 把光锥" if lc_icons_matched else ""
    summary = f"共切分 {total_slices} 段识别，汇总去重后共 {len(merged_characters)} 条记录{lc_note}{tb_note}。"
    return VisionParseResponse(
        model_used=vision_model,
        slices_processed=total_slices,
        lc_icons_matched=lc_icons_matched,
        trailblazer_expanded_ids=tb_expanded_ids,
        march7th_hint=march7th_hint,
        characters=merged_characters,
        unmatched_notes=seen_notes,
        raw_summary=summary,
    )
