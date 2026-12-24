"""Local Light Cone icon visual matcher for Miyoushe 3-column full-Box screenshots.

Detects the 3-column card grid purely with Pillow, crops each card's bottom-right Light Cone
artwork, and compares against cached official nanoka.cc Light Cone icons (`data/assets/light_cones/`).
Zero extra LLM token cost; works for signature 5-star LCs, Herta Shop LCs, 4-star LCs, and even
cross-path 5-star high-ATK stat-stick LCs (e.g., DHPT wearing Acheron's signature LC).
"""

from __future__ import annotations

from functools import lru_cache
import io
import math
from pathlib import Path

from PIL import Image

from app.core.catalog import GameCatalog
from app.schemas import ParsedCharacterCandidate


def _composite_white_and_trim(im: Image.Image) -> Image.Image:
    rgba = im.convert("RGBA")
    bg = Image.new("RGB", rgba.size, (255, 255, 255))
    bg.paste(rgba, mask=rgba.split()[3])
    bbox = rgba.split()[3].getbbox()
    return bg.crop(bbox) if bbox else bg


def _rgb_norm_vec(rgb_im: Image.Image, size: int = 16) -> list[float]:
    small = rgb_im.resize((size, size), Image.Resampling.BILINEAR)
    flat = [v / 255.0 for rgb in small.get_flattened_data() for v in rgb]
    mean = sum(flat) / len(flat)
    centered = [x - mean for x in flat]
    norm = math.sqrt(sum(x * x for x in centered)) or 1.0
    return [x / norm for x in centered]


def _is_empty_hourglass(crop: Image.Image) -> bool:
    """Detect Miyoushe's pale grey empty-slot hourglass icon (very low color saturation & contrast)."""
    small = crop.resize((16, 16), Image.Resampling.BILINEAR)
    pixels = list(small.get_flattened_data())
    sat_sum = sum(max(r, g, b) - min(r, g, b) for r, g, b in pixels) / len(pixels)
    dark_count = sum(1 for r, g, b in pixels if (r + g + b) / 3 < 190)
    return sat_sum < 10.0 and dark_count < 18


@lru_cache(maxsize=2)
def _load_lc_ref_vectors(assets_dir_str: str) -> dict[str, list[float]]:
    lc_dir = Path(assets_dir_str) / "light_cones"
    if not lc_dir.exists():
        return {}
    vecs: dict[str, list[float]] = {}
    for path in lc_dir.glob("*.webp"):
        try:
            im = Image.open(path)
            vecs[path.stem] = _rgb_norm_vec(_composite_white_and_trim(im))
        except Exception:  # noqa: BLE001
            continue
    return vecs


def detect_miyoushe_grid(im: Image.Image) -> tuple[list[tuple[int, int]], list[tuple[int, int]]]:
    """Detect (row_y_spans, col_x_spans) of Miyoushe 3-column character cards."""
    rgb = im.convert("RGB")
    w, h = rgb.size
    if h / max(w, 1) < 1.5:
        return [], []

    px = rgb.load()
    x_start = int(w * 0.06)
    x_end = int(w * 0.94)
    span_w = max(1, x_end - x_start)

    # Row bands: card rows contain dark/saturated pixels vs uniform light-beige gaps
    row_has_content: list[float] = []
    step_x = max(1, w // 180)
    samples_per_row = max(1, len(range(x_start, x_end, step_x)))
    for y in range(h):
        active = 0
        for x in range(x_start, x_end, step_x):
            r, g, b = px[x, y]
            if (max(r, g, b) - min(r, g, b) > 14) or ((r + g + b) / 3 < 222):
                active += 1
        row_has_content.append(active / samples_per_row)

    min_row_h = max(35, int(w * 0.18))
    y_top = int(w * 0.35)
    y_bottom = max(y_top + min_row_h, int(h - w * 0.22))

    rows: list[tuple[int, int]] = []
    in_band = False
    start = y_top
    for y in range(y_top, min(h, y_bottom)):
        if row_has_content[y] > 0.10 and not in_band:
            start = y
            in_band = True
        elif row_has_content[y] <= 0.10 and in_band:
            if y - start >= min_row_h:
                rows.append((start, y))
            in_band = False
    if in_band and (min(h, y_bottom) - start) >= min_row_h:
        rows.append((start, min(h, y_bottom)))

    if not rows:
        return [], []

    # Column bands sampled across first few card rows
    sample_ys: list[int] = []
    for ry1, ry2 in rows[: min(4, len(rows))]:
        step_y = max(1, (ry2 - ry1) // 24)
        sample_ys.extend(range(ry1 + 4, ry2 - 4, step_y))

    col_spans: list[tuple[int, int]] = []
    if sample_ys:
        min_col_w = int(w * 0.20)
        in_c = False
        cs = 0
        for x in range(w):
            act = 0
            for y in sample_ys:
                r, g, b = px[x, y]
                avg = (r + g + b) / 3
                if (max(r, g, b) - min(r, g, b) > 12) or avg < 224 or avg > 249:
                    act += 1
            ratio = act / len(sample_ys)
            if ratio > 0.30 and not in_c:
                cs = x
                in_c = True
            elif ratio <= 0.30 and in_c:
                if x - cs >= min_col_w:
                    col_spans.append((cs, x))
                in_c = False
        if in_c and w - cs >= min_col_w:
            col_spans.append((cs, w))

    return rows, col_spans


def match_light_cones_for_candidates(
    image_bytes: bytes,
    candidates: list[ParsedCharacterCandidate],
    catalog: GameCatalog,
) -> int:
    """Populate missing `light_cone_id` on parsed Miyoushe candidates via local icon matching.

    Returns the number of Light Cones matched.
    """
    ref_vecs = _load_lc_ref_vectors(str(catalog.data_dir / "assets"))
    if not ref_vecs or not candidates:
        return 0

    im = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    rows, cols = detect_miyoushe_grid(im)
    if len(cols) != 3 or not rows:
        return 0

    max_cells = len(rows) * 3
    if len(candidates) > max_cells + 3:
        return 0

    matched_count = 0
    for idx, cand in enumerate(candidates):
        if idx >= max_cells:
            break
        # Respect already-matched Light Cone or explicitly empty slot (light_cone_rarity is None & no raw name)
        if cand.light_cone_id:
            continue

        r_i, c_i = divmod(idx, 3)
        ry1, ry2 = rows[r_i]
        cx1, cx2 = cols[c_i]
        cw, ch = cx2 - cx1, ry2 - ry1

        base_crop = im.crop((
            cx1 + int(cw * 0.62),
            ry1 + int(ch * 0.44),
            cx1 + int(cw * 0.94),
            ry1 + int(ch * 0.84),
        ))
        if _is_empty_hourglass(base_crop):
            continue

        # Micro-shift crop ensemble (5-point cross) to absorb JPEG/grid jitter quickly
        dx_step = max(1, int(cw * 0.02))
        dy_step = max(1, int(ch * 0.02))
        shift_vecs: list[list[float]] = []
        for dx, dy in ((0, 0), (-dx_step, 0), (dx_step, 0), (0, -dy_step), (0, dy_step)):
            x1 = max(0, cx1 + int(cw * 0.62) + dx)
            y1 = max(0, ry1 + int(ch * 0.44) + dy)
            x2 = min(im.size[0], cx1 + int(cw * 0.94) + dx)
            y2 = min(im.size[1], ry1 + int(ch * 0.84) + dy)
            if x2 > x1 + 8 and y2 > y1 + 8:
                shift_vecs.append(_rgb_norm_vec(im.crop((x1, y1, x2, y2))))

        char_obj = catalog.characters_by_id.get(cand.character_id) if cand.character_id else None
        char_path = char_obj.path if char_obj else None
        sig_lc_id = char_obj.sig_light_cone_id if char_obj else ""
        kit_rec_names = set((catalog.kits_by_id.get(cand.character_id or "") or {}).get("recommended_light_cones") or [])

        best_id: str | None = None
        best_score = -1.0
        best_raw_sim = -1.0

        for lcid, rv in ref_vecs.items():
            lc_obj = catalog.light_cones_by_id.get(lcid)
            if not lc_obj:
                continue

            # Best cosine similarity across micro-shifts
            raw_sim = max(sum(a * b for a, b in zip(sv, rv)) for sv in shift_vecs)

            # Soft priors: strong rarity consistency (when Gemini reads 5/4/3 stars),
            # gentle tie-breaking for same path and character signature/recommended LC.
            # Keeps cross-path 5-star stat sticks (e.g., DHPT wearing Acheron's LC) accurate!
            bonus = 0.0
            if cand.light_cone_rarity and lc_obj.rarity == cand.light_cone_rarity:
                bonus += 0.06
            elif cand.light_cone_rarity and lc_obj.rarity != cand.light_cone_rarity:
                bonus -= 0.06

            if char_path and lc_obj.path == char_path:
                bonus += 0.012
            if lcid == sig_lc_id or lc_obj.name in kit_rec_names:
                bonus += 0.025

            score = raw_sim + bonus
            if score > best_score:
                best_score = score
                best_raw_sim = raw_sim
                best_id = lcid

        if best_id and best_raw_sim >= 0.62:
            lc_obj = catalog.light_cones_by_id[best_id]
            cand.light_cone_id = lc_obj.id
            cand.matched_light_cone_name = lc_obj.name
            cand.light_cone_rarity = lc_obj.rarity
            matched_count += 1

    return matched_count
