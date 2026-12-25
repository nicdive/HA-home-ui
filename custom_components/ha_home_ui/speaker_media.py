"""Now-playing helpers for Maison sound zones (no HA token in the browser)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Mapping

MEDIA_PLAYER_SEEK = 2


def speaker_view_state(raw: str | None) -> str:
    """playing / paused / idle for a media_player (Alexa, Sonos, …)."""
    fold = str(raw or "").casefold().strip()
    if fold in {"playing", "buffering"}:
        return "playing"
    if fold == "paused":
        return "paused"
    return "idle"


def _speaker_seconds(value: Any) -> float | None:
    try:
        if value is None or value == "":
            return None
        number = float(value)
    except (TypeError, ValueError):
        return None
    if number < 0 or number != number:
        return None
    return number


def _speaker_unix(value: Any) -> float | None:
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        stamp = value if value.tzinfo else value.replace(tzinfo=timezone.utc)
        return stamp.timestamp()
    if isinstance(value, (int, float)):
        number = float(value)
        return number if number == number else None
    text = str(value).strip()
    try:
        return float(text)
    except ValueError:
        pass
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.timestamp()


def speaker_seek_position(value: Any, duration: Any) -> float | None:
    """Clamp a seek target to the current track, or None if invalid."""
    target = _speaker_seconds(value)
    length = _speaker_seconds(duration)
    if target is None or length is None or length <= 0:
        return None
    return min(length, target)


def speaker_now_playing(
    state: str | None, attributes: Mapping[str, Any] | None
) -> dict[str, Any]:
    """Public now-playing fields. Never expose the HA media_player proxy token."""
    attrs = attributes or {}
    view = speaker_view_state(state)
    live = view in {"playing", "paused"}
    title = str(attrs.get("media_title") or "").strip()
    artist = str(attrs.get("media_artist") or "").strip()
    picture = str(
        attrs.get("entity_picture") or attrs.get("entity_picture_local") or ""
    ).strip()
    artwork_id = ""
    if live and picture:
        if "cache=" in picture:
            artwork_id = picture.rsplit("cache=", 1)[-1][:64]
        else:
            artwork_id = picture[-48:]
    duration = _speaker_seconds(attrs.get("media_duration")) if live else None
    position = _speaker_seconds(attrs.get("media_position")) if live else None
    updated = _speaker_unix(attrs.get("media_position_updated_at")) if live else None
    try:
        features = int(attrs.get("supported_features") or 0)
    except (TypeError, ValueError):
        features = 0
    can_seek = bool(
        live and (features & MEDIA_PLAYER_SEEK) and duration is not None and duration > 0
    )
    if duration is not None and duration <= 0:
        duration = None
    if position is not None and duration is not None:
        position = min(duration, position)
    return {
        "media_title": title if live and title else None,
        "media_artist": artist if live and artist else None,
        "has_artwork": bool(live and picture),
        "artwork_id": artwork_id if live and picture else "",
        "media_duration": duration,
        "media_position": position,
        "media_position_updated_at": updated,
        "can_seek": can_seek,
    }
