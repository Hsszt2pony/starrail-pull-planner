from __future__ import annotations

import io
from PIL import Image

from app.core.catalog import get_catalog
from app.schemas import ParsedCharacterCandidate
from app.vision.parser import (
    _extract_json_block,
    _merge_candidates,
    _parse_superimpose,
    slice_screenshot_for_vision,
)


def test_catalog_alias_sp_and_nanoka_beta_kits() -> None:
    catalog = get_catalog()
    assert catalog.find_character_by_text("鸟").name == "知更鸟"
    assert catalog.find_character_by_text("大停云").name == "忘归人"
    assert catalog.find_character_by_text("阮梅").name == "阮•梅"

    # Distinct SP and similar-named characters must NOT collide
    assert catalog.find_character_by_text("花火").id == "1306"
    assert catalog.find_character_by_text("火花").id == "1501"
    assert catalog.find_character_by_text("银狼").id == "1006"
    assert catalog.find_character_by_text("银狼LV.999").id == "1506"
    assert catalog.find_character_by_text("黑塔").id == "1013"
    assert catalog.find_character_by_text("大黑塔").id == "1401"
    assert catalog.find_character_by_text("丹恒").id == "1002"
    assert catalog.find_character_by_text("丹恒•饮月").id == "1213"
    assert catalog.find_character_by_text("丹恒•腾荒").id == "1414"

    # Latest live character from nanoka.cc (耀嘉音)
    yao = catalog.find_character_by_text("耀嘉音")
    assert yao is not None and yao.id == "1515" and not yao.is_beta

    # Beta character from nanoka.cc (流萤•末光) + cached kit summary
    ff_beta = catalog.find_character_by_text("流萤•末光")
    assert ff_beta is not None and ff_beta.is_beta
    kit_text = catalog.format_kit_for_prompt("1601")
    assert "测试服" in kit_text and "流萤•末光" in kit_text

    # Trailblazer path disambiguation from Miyoushe icon hint
    tb_mem = catalog.find_character_by_text("开拓者", element_hint="冰", path_hint="记忆")
    assert tb_mem is not None and tb_mem.id == "8007"
    tb_ela = catalog.find_character_by_text("开拓者", element_hint="雷", path_hint="欢愉")
    assert tb_ela is not None and tb_ela.id == "8009"

    assert catalog.find_light_cone_by_text("行于流逝的岸").id == "23024"


def test_extract_json_block_and_roman_superimpose() -> None:
    raw = '```json\n{"summary": "ok", "characters": [{"name": "流萤", "eidolon": 2}]}\n```'
    parsed = _extract_json_block(raw)
    assert parsed["summary"] == "ok"
    assert parsed["characters"][0]["eidolon"] == 2

    assert _parse_superimpose("I") == 1
    assert _parse_superimpose("III") == 3
    assert _parse_superimpose("V") == 5
    assert _parse_superimpose(4) == 4


def test_tall_miyoushe_screenshot_auto_slices_and_merges() -> None:
    img = Image.new("RGB", (319, 2000), (240, 240, 240))
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    strips = slice_screenshot_for_vision(buf.getvalue())
    assert len(strips) >= 4
    first_strip = Image.open(io.BytesIO(strips[0][0]))
    assert first_strip.size[0] >= 700

    c_low = ParsedCharacterCandidate(raw_name="流萤", character_id="1310", matched_name="流萤", eidolon=1, confidence="low")
    c_high = ParsedCharacterCandidate(raw_name="流萤", character_id="1310", matched_name="流萤", eidolon=1, confidence="high")
    merged = _merge_candidates([[c_low], [c_high]])
    assert len(merged) == 1
    assert merged[0].confidence == "high"


def test_lc_matcher_empty_hourglass_and_lc_asset_endpoint() -> None:
    from fastapi.testclient import TestClient

    from app.main import app
    from app.vision.lc_matcher import _is_empty_hourglass

    # Pale grey uniform box looks like empty hourglass slot
    empty_img = Image.new("RGB", (32, 32), (242, 240, 238))
    assert _is_empty_hourglass(empty_img) is True

    # Colorful high-contrast art should NOT be treated as empty
    colorful_img = Image.new("RGB", (32, 32), (30, 80, 210))
    assert _is_empty_hourglass(colorful_img) is False

    client = TestClient(app)
    resp = client.get("/api/assets/light_cones/23024.webp")
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "image/webp"

    bad = client.get("/api/assets/light_cones/..bad.webp")
    assert bad.status_code == 400
