"""Parse and apply Maison display order lists."""

from __future__ import annotations

from typing import Any, Iterable, Mapping


def parse_order(raw: Any) -> list[str]:
    """Return unique entity ids from a newline or comma separated setting."""
    if isinstance(raw, (list, tuple)):
        parts = [str(item) for item in raw]
    else:
        text = str(raw or "").replace(",", "\n")
        parts = text.splitlines()
    ordered: list[str] = []
    seen: set[str] = set()
    for part in parts:
        entity_id = part.strip()
        if entity_id and entity_id not in seen:
            seen.add(entity_id)
            ordered.append(entity_id)
    return ordered


def order_text(entity_ids: Iterable[str]) -> str:
    return "\n".join(parse_order(list(entity_ids)))


def apply_order(entity_ids: Iterable[str], order: Iterable[str]) -> list[str]:
    """Keep configured ids, sorted by the order list, then original order."""
    ids = [str(entity_id) for entity_id in entity_ids if str(entity_id or "").strip()]
    rank = {entity_id: index for index, entity_id in enumerate(parse_order(list(order)))}
    fallback = len(rank)
    indexed = list(enumerate(ids))
    indexed.sort(key=lambda row: (rank.get(row[1], fallback), row[0]))
    return [entity_id for _, entity_id in indexed]


def option_ids(options: Mapping[str, Any], key: str) -> list[str]:
    value = options.get(key) or []
    if isinstance(value, str):
        return parse_order(value)
    if isinstance(value, (list, tuple)):
        return parse_order(list(value))
    return []


def openings_order_ids(options: Mapping[str, Any]) -> list[str]:
    saved = parse_order(options.get("openings_order"))
    if saved:
        return saved
    return (
        option_ids(options, "openings")
        + option_ids(options, "gates")
        + option_ids(options, "garages")
    )


def lights_order_ids(options: Mapping[str, Any]) -> list[str]:
    saved = parse_order(options.get("lights_order"))
    if saved:
        return saved
    return option_ids(options, "lights")
