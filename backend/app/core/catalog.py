from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.config import settings
from app.schemas import (
    ArchetypeRule,
    BannerMeta,
    CatalogCharacter,
    CatalogLightCone,
    CatalogResponse,
)


def _normalize_text(text: str) -> str:
    cleaned = re.sub(r"[\s·•\.\-—_（）()&★☆]+", "", text.strip().lower())
    return cleaned


class GameCatalog:
    def __init__(self, data_dir: Path | None = None) -> None:
        self.data_dir = data_dir or settings.data_dir
        self.data_version: str = ""
        self.characters: list[CatalogCharacter] = []
        self.characters_by_id: dict[str, CatalogCharacter] = {}
        self.character_exact: dict[str, CatalogCharacter] = {}
        self.character_aliases: dict[str, CatalogCharacter] = {}
        self.kits_by_id: dict[str, dict[str, Any]] = {}

        self.light_cones: list[CatalogLightCone] = []
        self.light_cones_by_id: dict[str, CatalogLightCone] = {}
        self.light_cone_lookup: dict[str, CatalogLightCone] = {}

        self.archetypes: list[ArchetypeRule] = []
        self.banners: BannerMeta = BannerMeta()

        self._load()

    def _load(self) -> None:
        source_meta_path = self.data_dir / "catalog" / "source_meta.json"
        if source_meta_path.exists():
            source_meta = json.loads(source_meta_path.read_text(encoding="utf-8"))
            self.data_version = str(source_meta.get("data_version_label", ""))

        raw_chars = json.loads(
            (self.data_dir / "catalog" / "characters.json").read_text(encoding="utf-8")
        )
        raw_lcs = json.loads(
            (self.data_dir / "catalog" / "light_cones.json").read_text(encoding="utf-8")
        )
        kits_path = self.data_dir / "catalog" / "kits.json"
        if kits_path.exists():
            self.kits_by_id = json.loads(kits_path.read_text(encoding="utf-8"))

        char_meta_path = self.data_dir / "meta" / "character_meta.json"
        raw_char_meta = (
            json.loads(char_meta_path.read_text(encoding="utf-8"))
            if char_meta_path.exists()
            else {}
        )
        archetypes_path = self.data_dir / "meta" / "archetypes.json"
        raw_archetypes = (
            json.loads(archetypes_path.read_text(encoding="utf-8"))
            if archetypes_path.exists()
            else []
        )
        banners_path = self.data_dir / "meta" / "banners.json"
        raw_banners = (
            json.loads(banners_path.read_text(encoding="utf-8"))
            if banners_path.exists()
            else {}
        )

        for item in raw_chars:
            meta = raw_char_meta.get(item["id"], {})
            kit = self.kits_by_id.get(item["id"], {})
            local_icon = self.data_dir / "assets" / "characters" / f"{item['id']}.webp"
            icon_url = f"/api/assets/characters/{item['id']}.webp" if local_icon.exists() else item.get("icon", "")
            merged = {
                **item,
                **meta,
                "icon": icon_url,
                "has_ex_rank": bool(item.get("has_ex_rank") or kit.get("has_ex_rank")),
                "ex_rank_name": str(item.get("ex_rank_name") or kit.get("ex_rank_name") or ""),
                "ex_rank_desc": str(item.get("ex_rank_desc") or kit.get("ex_rank_desc") or ""),
                "kit_summary": str(kit.get("short_summary", "")),
            }
            char = CatalogCharacter.model_validate(merged)
            self.characters.append(char)
            self.characters_by_id[char.id] = char
            self.character_exact[_normalize_text(char.name)] = char
            for alias in char.aliases:
                self.character_aliases[_normalize_text(alias)] = char

        for item in raw_lcs:
            lc = CatalogLightCone.model_validate(item)
            self.light_cones.append(lc)
            self.light_cones_by_id[lc.id] = lc
            self.light_cone_lookup[_normalize_text(lc.name)] = lc

        self.archetypes = [ArchetypeRule.model_validate(a) for a in raw_archetypes]
        self.banners = BannerMeta.model_validate(raw_banners)

    def to_response(self) -> CatalogResponse:
        return CatalogResponse(
            data_version=self.data_version,
            characters=self.characters,
            light_cones=self.light_cones,
            archetypes=self.archetypes,
            banners=self.banners,
        )

    def get_character_name(self, character_id: str) -> str:
        char = self.characters_by_id.get(character_id)
        return char.name if char else character_id

    def get_light_cone_name(self, light_cone_id: str | None) -> str:
        if not light_cone_id:
            return ""
        lc = self.light_cones_by_id.get(light_cone_id)
        return lc.name if lc else light_cone_id

    def format_kit_for_prompt(self, character_id: str) -> str:
        kit = self.kits_by_id.get(character_id)
        char = self.characters_by_id.get(character_id)
        if not kit or not char:
            return ""
        beta_tag = " [测试服·数值/机制以正式服为准]" if char.is_beta else ""
        enh_tag = " [5.0测试服已加强]" if char.is_enhanced else ""
        lines = [f"- **{char.name}**（{char.rarity}★ {char.element_cn}·{char.path_cn}{beta_tag}{enh_tag}）："]
        rec_teams = kit.get("recommended_teams") or []
        if rec_teams:
            teams_txt = " ｜ ".join(" + ".join(t) for t in rec_teams[:2])
            lines.append(f"  - 官方推荐配队：{teams_txt}")
        rec_lcs = kit.get("recommended_light_cones") or []
        if rec_lcs:
            lines.append(f"  - 推荐光锥：{' / '.join(rec_lcs[:3])}")
        for sk in (kit.get("skills") or [])[:4]:
            lines.append(f"  - {sk['type']}「{sk['name']}」：{sk['desc']}")
        key_ranks = [r for r in (kit.get("eidolons") or []) if str(r.get("eidolon")) in ("1", "2", "6")]
        if key_ranks:
            rank_bits = "；".join(f"{r['eidolon']}魂：{r['desc'][:110]}" for r in key_ranks)
            lines.append(f"  - 关键星魂：{rank_bits}")
        if char.has_ex_rank and char.ex_rank_desc:
            lines.append(f"  - 奇缘星魂《{char.ex_rank_name}》：{char.ex_rank_desc}")
        return "\n".join(lines)

    def find_character_by_text(
        self,
        raw_name: str,
        *,
        element_hint: str | None = None,
        path_hint: str | None = None,
    ) -> CatalogCharacter | None:
        key = _normalize_text(raw_name)
        if not key:
            return None

        # 1. Special disambiguation for Trailblazer ("开拓者") & March 7th ("三月七")
        if key in ("开拓者", "主角", "星", "穹"):
            candidates = [c for c in self.characters if c.id.startswith("80")]
            if path_hint:
                norm_p = _normalize_text(path_hint)
                for c in candidates:
                    if _normalize_text(c.path_cn) == norm_p or _normalize_text(c.path) == norm_p:
                        return c
            if element_hint:
                norm_e = _normalize_text(element_hint)
                for c in candidates:
                    if _normalize_text(c.element_cn) == norm_e or _normalize_text(c.element) == norm_e:
                        return c
            return self.characters_by_id.get("8007") or self.characters_by_id.get("8005") or (candidates[0] if candidates else None)

        if key == "三月七" and (path_hint or element_hint):
            norm_p = _normalize_text(path_hint or "")
            norm_e = _normalize_text(element_hint or "")
            if norm_p in ("巡猎", "hunt") or norm_e in ("虚数", "imaginary"):
                return self.characters_by_id.get("1224") or self.character_exact.get("三月七")
            if norm_p in ("存护", "preservation") or norm_e in ("冰", "ice"):
                return self.characters_by_id.get("1001") or self.character_exact.get("三月七")

        # 2. Exact canonical match (prevents SP collisions like 银狼 vs 银狼LV.999, 黑塔 vs 大黑塔)
        if key in self.character_exact:
            return self.character_exact[key]

        # 3. Exact curated alias match
        if key in self.character_aliases:
            return self.character_aliases[key]

        return None

    def find_light_cone_by_text(self, raw_name: str | None) -> CatalogLightCone | None:
        if not raw_name:
            return None
        key = _normalize_text(raw_name)
        if not key:
            return None
        if key in self.light_cone_lookup:
            return self.light_cone_lookup[key]
        if len(key) >= 4:
            for norm_name, lc in self.light_cone_lookup.items():
                if key in norm_name or norm_name in key:
                    return lc
        return None


@lru_cache(maxsize=1)
def get_catalog() -> GameCatalog:
    return GameCatalog()
