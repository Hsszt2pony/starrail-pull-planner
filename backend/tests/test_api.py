from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from app.api import routes
from app.main import app
from app.storage.db import ProfileStore


def test_end_to_end_api_with_mock_planner(tmp_path: Path) -> None:
    routes.store = ProfileStore(tmp_path / "test_planner.db")
    client = TestClient(app)

    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    catalog = client.get("/api/catalog")
    assert catalog.status_code == 200
    body = catalog.json()
    assert len(body["characters"]) >= 30
    assert len(body["light_cones"]) >= 20

    icon_resp = client.get("/api/assets/characters/1515.webp")
    assert icon_resp.status_code == 200
    assert icon_resp.headers["content-type"] == "image/webp"
    assert len(icon_resp.content) > 1000

    profile_payload = {
        "profile_id": "test-user",
        "display_name": "测试开拓者",
        "owned_characters": [
            {"character_id": "1310", "eidolon": 0, "level": 80, "light_cone_id": "24000", "superimpose": 5},
            {"character_id": "1303", "eidolon": 0, "level": 80, "light_cone_id": "21004", "superimpose": 5},
            {"character_id": "8005", "eidolon": 6, "level": 80},
            {"character_id": "1301", "eidolon": 6, "level": 80},
        ],
        "owned_light_cones": [],
        "resources": {
            "stellar_jade": 16000,
            "star_rail_special_pass": 20,
            "char_pity": 30,
            "char_guaranteed": False,
            "lc_pity": 0,
            "lc_guaranteed": False,
            "spending_tier": "monthly",
            "extra_pulls_per_version": 0,
        },
        "targets": [
            {
                "character_id": "1407",
                "target_eidolon": 0,
                "want_sig_lc": True,
                "priority": "must_have",
                "target_version_offset": 0.5,
            }
        ],
        "preferences": {
            "meta_weight": 45,
            "endgame_goal": "full_star",
            "custom_notes": "很喜欢遐蝶，希望尽量保住0+1",
        },
    }

    save_resp = client.put("/api/profile/test-user", json=profile_payload)
    assert save_resp.status_code == 200

    plan_resp = client.post(
        "/api/planner/generate",
        json={"profile": profile_payload, "provider": "mock"},
    )
    assert plan_resp.status_code == 200
    plan_data = plan_resp.json()
    assert plan_data["provider_used"] == "mock"
    assert "遐蝶" in plan_data["plan_markdown"]
    assert plan_data["simulation"]["current_total_pulls"] == 120

    chat_resp = client.post(
        "/api/planner/chat",
        json={
            "profile": profile_payload,
            "plan_markdown": plan_data["plan_markdown"],
            "history": [],
            "message": "如果小保底歪了怎么办？",
            "provider": "mock",
        },
    )
    assert chat_resp.status_code == 200
    assert "小保底" in chat_resp.json()["reply"]
