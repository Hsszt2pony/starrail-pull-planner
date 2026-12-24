from __future__ import annotations

import logging
import re

from fastapi import APIRouter, File, Form, HTTPException, Response, UploadFile

from app.config import settings
from app.core.catalog import get_catalog
from app.core.diagnosis import diagnose_box
from app.core.gacha import simulate_pull_plan
from app.llm.router import run_planner, run_planner_chat
from app.schemas import (
    BoxDiagnosis,
    CatalogResponse,
    GachaSimulationRequest,
    GachaSimulationResponse,
    ModelOverride,
    PlanChatRequest,
    PlanChatResponse,
    PlanGenerateRequest,
    PlanGenerateResponse,
    ProfilePayload,
    ProviderStatusResponse,
    VisionParseResponse,
)
from app.storage.db import ProfileStore
from app.vision.parser import parse_miyoushe_screenshot

router = APIRouter(prefix="/api")
store = ProfileStore()
logger = logging.getLogger(__name__)


def _safe_error_text(exc: Exception) -> str:
    return re.sub(r"key=[^&\s'\"]+", "key=***", str(exc))


@router.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok", "service": "starrail-pull-planner"}


@router.get("/assets/characters/{character_id}.webp")
def get_character_icon(character_id: str) -> Response:
    if not re.fullmatch(r"[A-Za-z0-9_-]+", character_id):
        raise HTTPException(status_code=400, detail="非法角色 ID")
    icon_path = settings.data_dir / "assets" / "characters" / f"{character_id}.webp"
    if not icon_path.exists():
        raise HTTPException(status_code=404, detail="未找到该角色头像")
    return Response(
        content=icon_path.read_bytes(),
        media_type="image/webp",
        headers={"Cache-Control": "public, max-age=86400"},
    )


@router.get("/assets/light_cones/{light_cone_id}.webp")
def get_light_cone_icon(light_cone_id: str) -> Response:
    if not re.fullmatch(r"[A-Za-z0-9_-]+", light_cone_id):
        raise HTTPException(status_code=400, detail="非法光锥 ID")
    icon_path = settings.data_dir / "assets" / "light_cones" / f"{light_cone_id}.webp"
    if not icon_path.exists():
        raise HTTPException(status_code=404, detail="未找到该光锥图标")
    return Response(
        content=icon_path.read_bytes(),
        media_type="image/webp",
        headers={"Cache-Control": "public, max-age=86400"},
    )


@router.get("/providers/status", response_model=ProviderStatusResponse)
def get_provider_status() -> ProviderStatusResponse:
    return ProviderStatusResponse(
        gemini_configured=bool(settings.gemini_api_key.strip()),
        deepseek_configured=bool(settings.deepseek_api_key.strip()),
        gemini_planner_model=settings.gemini_planner_model,
        gemini_vision_model=settings.gemini_vision_model,
        deepseek_model=settings.deepseek_model,
    )


@router.get("/catalog", response_model=CatalogResponse)
def get_game_catalog() -> CatalogResponse:
    return get_catalog().to_response()


@router.get("/profile/{profile_id}", response_model=ProfilePayload)
def load_profile(profile_id: str = "default") -> ProfilePayload:
    return store.get_profile(profile_id)


@router.put("/profile/{profile_id}", response_model=ProfilePayload)
def update_profile(profile_id: str, payload: ProfilePayload) -> ProfilePayload:
    payload.profile_id = profile_id
    return store.save_profile(payload)


@router.post("/gacha/simulate", response_model=GachaSimulationResponse)
def simulate_gacha(request: GachaSimulationRequest) -> GachaSimulationResponse:
    catalog = get_catalog()
    return simulate_pull_plan(
        owned_characters=request.owned_characters,
        resources=request.resources,
        targets=request.targets,
        catalog=catalog,
    )


@router.post("/box/diagnose", response_model=BoxDiagnosis)
def diagnose_player_box(request: GachaSimulationRequest) -> BoxDiagnosis:
    catalog = get_catalog()
    return diagnose_box(
        owned_characters=request.owned_characters,
        targets=request.targets,
        catalog=catalog,
    )


@router.post("/planner/generate", response_model=PlanGenerateResponse)
async def generate_plan(request: PlanGenerateRequest) -> PlanGenerateResponse:
    catalog = get_catalog()
    diagnosis = diagnose_box(
        owned_characters=request.profile.owned_characters,
        targets=request.profile.targets,
        catalog=catalog,
    )
    simulation = simulate_pull_plan(
        owned_characters=request.profile.owned_characters,
        resources=request.profile.resources,
        targets=request.profile.targets,
        catalog=catalog,
    )

    try:
        provider_used, model_used, plan_markdown = await run_planner(
            provider=request.provider,
            profile=request.profile,
            diagnosis=diagnosis,
            simulation=simulation,
            catalog=catalog,
            override=request.model_override,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    # Persist latest generated plan to the profile store.
    profile_copy = request.profile.model_copy(deep=True)
    profile_copy.latest_plan_markdown = plan_markdown
    store.save_profile(profile_copy)

    return PlanGenerateResponse(
        provider_used=provider_used,
        model_used=model_used,
        diagnosis=diagnosis,
        simulation=simulation,
        plan_markdown=plan_markdown,
    )


@router.post("/planner/chat", response_model=PlanChatResponse)
async def planner_chat(request: PlanChatRequest) -> PlanChatResponse:
    catalog = get_catalog()
    diagnosis = diagnose_box(
        owned_characters=request.profile.owned_characters,
        targets=request.profile.targets,
        catalog=catalog,
    )
    simulation = simulate_pull_plan(
        owned_characters=request.profile.owned_characters,
        resources=request.profile.resources,
        targets=request.profile.targets,
        catalog=catalog,
    )

    try:
        provider_used, model_used, reply = await run_planner_chat(
            provider=request.provider,
            profile=request.profile,
            diagnosis=diagnosis,
            simulation=simulation,
            catalog=catalog,
            plan_markdown=request.plan_markdown,
            history=request.history,
            message=request.message,
            override=request.model_override,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return PlanChatResponse(
        provider_used=provider_used,
        model_used=model_used,
        reply=reply,
    )


@router.post("/vision/parse-screenshot", response_model=VisionParseResponse)
async def parse_screenshot(
    file: UploadFile = File(...),
    gemini_api_key: str = Form(default=""),
    gemini_base_url: str = Form(default=""),
    gemini_vision_model: str = Form(default=""),
) -> VisionParseResponse:
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="请上传 PNG / JPG / WEBP 等图片格式的米游社截图。")

    raw_bytes = await file.read()
    if len(raw_bytes) > 15 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="图片大小超过 15MB 限制，请压缩后再试。")

    override = ModelOverride(
        gemini_api_key=gemini_api_key or None,
        gemini_base_url=gemini_base_url or None,
        gemini_vision_model=gemini_vision_model or None,
    )
    try:
        return await parse_miyoushe_screenshot(
            image_bytes=raw_bytes,
            catalog=get_catalog(),
            override=override,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=_safe_error_text(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=_safe_error_text(exc)) from exc
    except Exception as exc:
        logger.exception("Unexpected error during screenshot parsing")
        raise HTTPException(
            status_code=500,
            detail=f"识图服务内部异常（{type(exc).__name__}）：{_safe_error_text(exc)}",
        ) from exc
