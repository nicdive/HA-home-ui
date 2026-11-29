"""Named sound zones for the wall tablet (up to 6 slots)."""

from __future__ import annotations

from typing import Any, Mapping

from .const import HOUSE_SOUND_SLOTS


def guest_sound_name_key(slot: int) -> str:
    return f"sound_{slot}_name"


def guest_sound_entity_key(slot: int) -> str:
    return f"sound_{slot}_entity"


def guest_sound_option_keys() -> tuple[str, ...]:
    keys: list[str] = []
    for slot in range(1, HOUSE_SOUND_SLOTS + 1):
        keys.extend((guest_sound_name_key(slot), guest_sound_entity_key(slot)))
    return tuple(keys)


def parse_guest_sound_mappings(options: Mapping[str, Any] | None) -> list[dict[str, Any]]:
    """Return configured sound zones in slot order. Empty slots are skipped."""
    opts = options or {}
    mapped: list[dict[str, Any]] = []
    for slot in range(1, HOUSE_SOUND_SLOTS + 1):
        entity_id = str(opts.get(guest_sound_entity_key(slot)) or "").strip()
        if not entity_id:
            continue
        name = str(opts.get(guest_sound_name_key(slot)) or "").strip()
        mapped.append({"slot": slot, "name": name, "entity_id": entity_id})
    return mapped
