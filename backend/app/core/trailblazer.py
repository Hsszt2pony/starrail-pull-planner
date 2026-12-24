from __future__ import annotations

from app.core.catalog import GameCatalog
from app.schemas import CatalogCharacter, OwnedCharacter


def get_released_trailblazers(catalog: GameCatalog) -> list[CatalogCharacter]:
    """Return all officially released Trailblazer path forms (excluding beta forms)."""
    return [
        c
        for c in catalog.characters
        if c.id.startswith("80") and not c.is_beta
    ]


def has_any_trailblazer(owned_characters: list[OwnedCharacter]) -> bool:
    return any(item.character_id.startswith("80") for item in owned_characters)


def get_effective_owned_ids(
    owned_characters: list[OwnedCharacter],
    catalog: GameCatalog,
) -> tuple[set[str], list[CatalogCharacter]]:
    """Expand hidden Trailblazer paths automatically when any Trailblazer form is owned.

    Miyoushe screenshots only display the Trailblazer's currently switched path,
    while in-game the player owns all released Trailblazer paths at the same level.
    """
    owned_ids = {item.character_id for item in owned_characters}
    unlocked_tbs: list[CatalogCharacter] = []

    if has_any_trailblazer(owned_characters):
        unlocked_tbs = get_released_trailblazers(catalog)
        for tb in unlocked_tbs:
            owned_ids.add(tb.id)

    return owned_ids, unlocked_tbs
