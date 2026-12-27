"""Unauthenticated house-tablet HTTP API and static Maison web app."""

from __future__ import annotations

import asyncio
import json
import logging
from pathlib import Path
from typing import Any

from homeassistant.components.http import HomeAssistantView

from .branding import brand_climate_fans, brand_from_options, brand_heat_only, safe_manifest_start
from .const import DOMAIN
from .lan import ip_is_lan
from .entity_order import apply_order, lights_order_ids, openings_order_ids
from .entity_kinds import (
    KIND_ALARM,
    KIND_CAMERA,
    KIND_CHARGER,
    KIND_CLIMATE,
    KIND_DOORBELL,
    KIND_GARAGE,
    KIND_GATE,
    KIND_LIGHT,
    KIND_LOCK,
    KIND_OPENING,
    KIND_OUTDOOR,
    KIND_POOL_LIGHT,
    KIND_POOL_PH,
    KIND_POOL_TEMP,
    KIND_SCENE,
    KIND_SHUTTER,
    KIND_SPEAKER,
    KIND_TV,
    classify_entity,
    is_tv_remote_command,
)
from .guest_tv import async_ensure_neo_route, mapping_for_atv
from .opening_view import (
    infer_opening_type,
    is_shutter_opening,
    opening_cover_kind,
    opening_image,
    opening_label,
    pair_openings_with_shutters,
    parse_opening_state,
)

_LOGGER = logging.getLogger(__name__)
_WWW = Path(__file__).resolve().parent / "www"
_HTTP_READY = f"{DOMAIN}_http_ready"

_COMMAND_KINDS = {
    KIND_LIGHT,
    KIND_POOL_LIGHT,
    KIND_SCENE,
    KIND_GARAGE,
    KIND_GATE,
    KIND_SHUTTER,
    KIND_LOCK,
    KIND_ALARM,
    KIND_SPEAKER,
    KIND_TV,
}

_OFF_HVAC = frozenset({"off", "idle"})
_HVAC_ON_ORDER = ("heat", "cool", "heat_cool", "fan_only", "dry", "auto")
HOUSE_HEAT = "heat"
HOUSE_COOL = "cool"
_COOL_STATES = frozenset({"on", "true", "1", "cool", "cooling", "climatisation", "clim", "cold"})
_HEAT_STATES = frozenset({"off", "false", "0", "heat", "heating", "chauffage", "hot"})
_RINGING_STATES = frozenset({"on", "true", "ringing", "pressed", "detected", "1"})


def async_setup_http(hass: Any) -> None:
    if hass.data.get(_HTTP_READY):
        return
    hass.data[_HTTP_READY] = True
    hass.http.register_view(HousePageView())
    hass.http.register_view(HouseServiceWorkerView())
    hass.http.register_view(HouseManifestView())
    hass.http.register_view(HouseStateView())
    hass.http.register_view(HouseStreamView())
    hass.http.register_view(HouseClimateView())
    hass.http.register_view(HouseCommandView())
    hass.http.register_view(HouseSnapshotView())
    register = getattr(hass.http, "async_register_static_paths", None)
    if register is not None:
        from homeassistant.components.http import StaticPathConfig

        hass.async_create_task(register([StaticPathConfig(f"/{DOMAIN}/static", str(_WWW), False)]))
    else:
        hass.http.register_static_path(f"/{DOMAIN}/static", str(_WWW), cache_headers=False)


def _runtime(hass: Any) -> Any | None:
    return hass.data.get(DOMAIN)


def _json_error(view: HomeAssistantView, status: int, code: str, **extra: Any):
    return view.json({"error": code, **extra}, status_code=status)


def _request_host(request: Any) -> str:
    return str(getattr(request, "host", None) or request.headers.get("Host") or "")


def _client_ip(request: Any) -> str:
    peer = str(getattr(request, "remote", None) or "").strip()
    forwarded = str(request.headers.get("X-Forwarded-For") or "").strip()
    if forwarded:
        first = forwarded.split(",")[0].strip()
        if first and (not peer or ip_is_lan(peer)):
            return first
    return peer


def house_lan_allowed(request: Any, runtime: Any) -> bool:
    host = _request_host(request).split(":")[0].casefold()
    if host and host in runtime.public_hostnames():
        return False
    return ip_is_lan(_client_ip(request))


def _token_from_request(request: Any) -> str:
    header = str(request.headers.get("X-Ha-Home-Ui-Token") or "").strip()
    if header:
        return header
    return str(request.rel_url.query.get("token") or "").strip()


async def _bound(request: Any) -> tuple[Any, Any | None, str | None]:
    """Return (hass, runtime, error_code). error_code is None when authorized."""
    hass = request.app["hass"]
    runtime = _runtime(hass)
    if runtime is None:
        return hass, None, "not_loaded"
    token = _token_from_request(request)
    if not runtime.is_house_token(token):
        return hass, runtime, "invalid_token"
    if not house_lan_allowed(request, runtime):
        return hass, runtime, "lan_only"
    return hass, runtime, None


def _auth_error(view: HomeAssistantView, code: str | None):
    if code == "not_loaded":
        return _json_error(view, 503, "not_loaded")
    if code == "lan_only":
        return _json_error(view, 403, "lan_only")
    return _json_error(view, 403, "invalid_token")


def _as_float(value: Any) -> float | None:
    try:
        if value is None or value == "":
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def _area_name(hass: Any, entity_id: str) -> str:
    try:
        from homeassistant.helpers import area_registry as ar, device_registry as dr, entity_registry as er

        entity = er.async_get(hass).async_get(entity_id)
        area_id = getattr(entity, "area_id", None) if entity else None
        if not area_id and entity is not None and entity.device_id:
            device = dr.async_get(hass).async_get(entity.device_id)
            area_id = getattr(device, "area_id", None) if device else None
        if area_id:
            area = ar.async_get(hass).async_get_area(area_id)
            if area and area.name:
                return str(area.name)
    except Exception:  # noqa: BLE001
        return "Maison"
    return "Maison"


def _cover_command_kind(hass: Any, entity_id: str, kind: str | None) -> str | None:
    if kind in {KIND_GARAGE, KIND_GATE, KIND_SHUTTER}:
        return kind
    state = hass.states.get(entity_id)
    name = None
    device_class = None
    opening_type = None
    if state is not None:
        name = state.attributes.get("friendly_name")
        device_class = state.attributes.get("device_class")
        opening_type = state.attributes.get("opening_type")
    cover_kind = opening_cover_kind(
        entity_id,
        kind=kind,
        name=name,
        device_class=str(device_class or "") or None,
        opening_type=str(opening_type or "") or None,
    )
    if cover_kind == "gate":
        return KIND_GATE
    if cover_kind == "garage":
        return KIND_GARAGE
    return None


def _entity_kind(hass: Any, entity_id: str, forced: dict[str, str] | None = None) -> str | None:
    state = hass.states.get(entity_id)
    name = None
    device_class = None
    unit = None
    if state is not None:
        name = state.attributes.get("friendly_name")
        device_class = state.attributes.get("device_class")
        unit = state.attributes.get("unit_of_measurement")
    return classify_entity(
        entity_id,
        device_class=device_class,
        name=name,
        unit=unit,
        forced=(forced or {}).get(entity_id),
    )


def _group_entities(hass: Any, allowed: list[str], forced: dict[str, str]) -> dict[str, list[str]]:
    grouped: dict[str, list[str]] = {}
    for entity_id in allowed:
        kind = _entity_kind(hass, entity_id, forced)
        if not kind:
            continue
        grouped.setdefault(kind, []).append(entity_id)
    return grouped


def _ids(grouped: dict[str, list[str]], kind: str) -> list[str]:
    return list(grouped.get(kind) or [])


def resolve_house_mode(switch_state: str | None, climate_modes: list[str]) -> str:
    fold = str(switch_state or "").casefold()
    if fold in _COOL_STATES:
        return HOUSE_COOL
    if fold in _HEAT_STATES:
        return HOUSE_HEAT
    coolish = sum(1 for mode in climate_modes if str(mode).casefold() in {"cool", "cooling"})
    heatish = sum(1 for mode in climate_modes if str(mode).casefold() in {"heat", "heating"})
    if coolish > heatish:
        return HOUSE_COOL
    return HOUSE_HEAT


def house_mode_label(mode: str) -> str:
    return "Chauffage" if mode == HOUSE_HEAT else "Climatisation"


def pick_hvac_on(available: list[str], preferred: str | None = None) -> str:
    by_fold = {mode.casefold(): mode for mode in available if mode}
    if preferred:
        fold = preferred.casefold()
        if fold not in _OFF_HVAC and fold in by_fold:
            return by_fold[fold]
    for candidate in _HVAC_ON_ORDER:
        if candidate in by_fold:
            return by_fold[candidate]
    for mode in available:
        if mode and mode.casefold() not in _OFF_HVAC:
            return mode
    return "heat"


def _switch_state(hass: Any, runtime: Any) -> str | None:
    entity_id = runtime.house_mode_entity_id()
    if not entity_id:
        return None
    state = hass.states.get(entity_id)
    return None if state is None else str(state.state)


def _house_mode(hass: Any, runtime: Any, climates: list[str]) -> str:
    modes = []
    for entity_id in climates:
        state = hass.states.get(entity_id)
        if state is not None:
            modes.append(str(state.state))
    return resolve_house_mode(_switch_state(hass, runtime), modes)


def _serialize_climate(hass: Any, entity_id: str, *, house_mode: str, allow_fans: bool = True) -> dict[str, Any] | None:
    state = hass.states.get(entity_id)
    if state is None:
        return None
    attrs = state.attributes or {}
    hvac = str(state.state)
    on = hvac.casefold() not in _OFF_HVAC
    fan_list = list(attrs.get("fan_modes") or [])
    supports_fan = bool(allow_fans and fan_list)
    fan_level = 2
    current_fan = str(attrs.get("fan_mode") or "").casefold()
    for idx, aliases in ((1, ("low", "min", "1")), (2, ("medium", "med", "mid", "2")), (3, ("high", "max", "3"))):
        if any(alias in current_fan for alias in aliases):
            fan_level = idx
            break
    return {
        "entity_id": entity_id,
        "name": str(attrs.get("friendly_name") or entity_id),
        "on": on,
        "measured": attrs.get("current_temperature"),
        "setpoint": attrs.get("temperature"),
        "min": attrs.get("min_temp", 16),
        "max": attrs.get("max_temp", 28),
        "fan": fan_level,
        "supports_fan": supports_fan,
        "hvac_mode": hvac,
        "mode": house_mode,
        "mode_label": house_mode_label(house_mode),
    }


def _serialize_lock(hass: Any, entity_id: str) -> dict[str, Any] | None:
    state = hass.states.get(entity_id)
    if state is None:
        return None
    status = str(state.state)
    return {
        "entity_id": entity_id,
        "name": str(state.attributes.get("friendly_name") or entity_id),
        "locked": status == "locked",
        "state": status,
    }


def _brightness_pct(raw: float | None) -> int | None:
    if raw is None:
        return None
    return max(0, min(100, int(round(float(raw) / 255.0 * 100.0))))


def _serialize_light(hass: Any, entity_id: str) -> dict[str, Any] | None:
    state = hass.states.get(entity_id)
    if state is None:
        return None
    attrs = state.attributes or {}
    brightness = _as_float(attrs.get("brightness"))
    pct_attr = _as_float(attrs.get("brightness_pct"))
    if pct_attr is not None:
        brightness_pct = max(0, min(100, int(round(pct_attr))))
    else:
        brightness_pct = _brightness_pct(brightness)
    return {
        "entity_id": entity_id,
        "name": str(attrs.get("friendly_name") or entity_id),
        "group": _area_name(hass, entity_id),
        "on": str(state.state) == "on",
        "brightness": None if brightness is None else int(round(brightness)),
        "brightness_pct": brightness_pct,
        "dimmable": brightness is not None or pct_attr is not None or "brightness" in attrs,
        "state": str(state.state),
    }


def _serialize_scene(hass: Any, entity_id: str) -> dict[str, Any] | None:
    state = hass.states.get(entity_id)
    if state is None:
        return None
    return {
        "entity_id": entity_id,
        "name": str(state.attributes.get("friendly_name") or entity_id),
    }


def _serialize_cover(hass: Any, entity_id: str, kind: str) -> dict[str, Any] | None:
    state = hass.states.get(entity_id)
    if state is None:
        return None
    status = str(state.state)
    return {
        "entity_id": entity_id,
        "name": str(state.attributes.get("friendly_name") or entity_id),
        "kind": kind,
        "open": status in {"open", "opening"},
        "moving": status in {"opening", "closing"},
        "state": status,
    }


def _serialize_alarm(hass: Any, entity_id: str) -> dict[str, Any] | None:
    state = hass.states.get(entity_id)
    if state is None:
        return None
    raw = str(state.state)
    if raw.startswith("armed"):
        mapped = "armed"
    elif raw == "pending":
        mapped = "pending"
    elif raw == "triggered":
        mapped = "triggered"
    else:
        mapped = "disarmed"
    return {
        "entity_id": entity_id,
        "name": str(state.attributes.get("friendly_name") or entity_id),
        "state": mapped,
        "raw": raw,
    }


def _serialize_camera(hass: Any, entity_id: str) -> dict[str, Any] | None:
    state = hass.states.get(entity_id)
    if state is None:
        return None
    return {
        "entity_id": entity_id,
        "name": str(state.attributes.get("friendly_name") or entity_id),
        "state": str(state.state),
    }


def _serialize_doorbell(hass: Any, entity_id: str) -> dict[str, Any] | None:
    state = hass.states.get(entity_id)
    if state is None:
        return None
    raw = str(state.state).casefold()
    ringing = raw in _RINGING_STATES
    return {
        "entity_id": entity_id,
        "name": str(state.attributes.get("friendly_name") or entity_id),
        "ringing": ringing,
        "state": "ringing" if ringing else "idle",
    }


def _serialize_opening(
    hass: Any,
    entity_id: str,
    *,
    kind: str | None = None,
    locale: str = "fr",
) -> dict[str, Any] | None:
    state = hass.states.get(entity_id)
    if state is None:
        return None
    name = str(state.attributes.get("friendly_name") or entity_id)
    device_class = str(state.attributes.get("device_class") or "")
    opening_type = infer_opening_type(
        name=name,
        entity_id=entity_id,
        device_class=device_class,
        opening_type=str(state.attributes.get("opening_type") or ""),
        kind=kind,
    )
    is_open, shutter_open = parse_opening_state(state.state, state.attributes)
    if entity_id.startswith("cover."):
        position = _as_float(state.attributes.get("current_position"))
        if position is not None:
            is_open = position > 5
    opened = bool(is_open)
    image = str(state.attributes.get("image") or "").strip() or opening_image(
        opening_type, is_open, shutter_open
    )
    label = str(state.attributes.get("label") or "").strip() or opening_label(
        opening_type, is_open, shutter_open, locale=locale
    )
    area = str(state.attributes.get("area") or "").strip() or _area_name(hass, entity_id)
    raw_state = str(state.state)
    cover_kind = opening_cover_kind(
        entity_id,
        kind=kind,
        name=name,
        device_class=device_class,
        opening_type=opening_type,
    )
    return {
        "entity_id": entity_id,
        "name": str(state.attributes.get("display_name") or name),
        "device_class": device_class,
        "opening_type": opening_type,
        "open": opened,
        "shutter_open": shutter_open,
        "moving": raw_state in {"opening", "closing"},
        "state": "open" if opened else "closed",
        "label": label,
        "image": image,
        "area": area,
        "kind": cover_kind or kind or "opening",
        "controllable": bool(cover_kind),
        "is_shutter": is_shutter_opening(
            entity_id,
            name=name,
            device_class=device_class,
            kind=kind,
        ),
    }


def _serialize_charger(hass: Any, entity_id: str) -> dict[str, Any] | None:
    state = hass.states.get(entity_id)
    if state is None:
        return None
    raw = str(state.state).casefold()
    mapped = "free"
    if any(token in raw for token in ("charg", "en_charge")):
        mapped = "charging"
    elif any(token in raw for token in ("finish", "complete", "charged", "done")):
        mapped = "finished"
    elif any(token in raw for token in ("plugged", "connected", "preparing", "ready")):
        mapped = "plugged"
    elif any(token in raw for token in ("fault", "error")):
        mapped = "fault"
    level = None
    for key in ("battery_level", "soc", "state_of_charge", "percentage"):
        value = _as_float(state.attributes.get(key))
        if value is not None:
            level = max(0, min(100, int(round(value))))
            break
    return {
        "entity_id": entity_id,
        "name": str(state.attributes.get("friendly_name") or entity_id),
        "state": mapped,
        "level": level,
    }


def _serialize_speaker(hass: Any, entity_id: str, name: str | None = None) -> dict[str, Any] | None:
    state = hass.states.get(entity_id)
    if state is None:
        return None
    volume = _as_float(state.attributes.get("volume_level"))
    return {
        "entity_id": entity_id,
        "name": name or str(state.attributes.get("friendly_name") or entity_id),
        "state": str(state.state),
        "volume": 0 if volume is None else int(round(volume * 100)),
        "muted": bool(state.attributes.get("is_volume_muted")),
    }


def _linked_remote_entity_id(hass: Any, media_entity_id: str) -> str | None:
    try:
        from homeassistant.helpers import entity_registry as er

        media = er.async_get(hass).async_get(media_entity_id)
        if media is None or not media.device_id:
            return None
        for entry in er.async_get(hass).entities.values():
            if entry.device_id == media.device_id and entry.domain == "remote":
                return entry.entity_id
    except Exception:  # noqa: BLE001
        return None
    return None


def _serialize_tv(
    hass: Any,
    entity_id: str,
    *,
    name: str | None = None,
    mapping: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    state = hass.states.get(entity_id)
    if state is None:
        return None
    volume = _as_float(state.attributes.get("volume_level"))
    raw = str(state.state).casefold()
    on = raw not in {"off", "standby", "unavailable", "unknown"}
    return {
        "entity_id": entity_id,
        "name": name or str((mapping or {}).get("name") or state.attributes.get("friendly_name") or entity_id),
        "state": "on" if on else "off",
        "volume": 0 if volume is None else int(round(volume * 100)),
        "muted": bool(state.attributes.get("is_volume_muted")),
        "supports_remote": bool(_linked_remote_entity_id(hass, entity_id)),
    }


def _serialize_metric(hass: Any, entity_id: str, kind: str, label: str) -> dict[str, Any] | None:
    state = hass.states.get(entity_id)
    if state is None:
        return None
    return {
        "entity_id": entity_id,
        "kind": kind,
        "label": label,
        "value": _as_float(state.state),
        "unit": state.attributes.get("unit_of_measurement"),
        "state": str(state.state),
    }


def _serialize_openings(hass: Any, runtime: Any, grouped: dict[str, list[str]]) -> list[dict[str, Any]]:
    locale = str((runtime.brand() or {}).get("locale") or "fr")
    items: list[dict[str, Any]] = []
    seen: set[str] = set()

    def add(entity_id: str, kind: str | None = None) -> None:
        if not entity_id or entity_id in seen:
            return
        item = _serialize_opening(hass, entity_id, kind=kind, locale=locale)
        if item:
            seen.add(entity_id)
            items.append(item)

    for entity_id in _ids(grouped, KIND_OPENING):
        add(entity_id, "opening")
    for entity_id in _ids(grouped, KIND_GATE):
        add(entity_id, "gate")
    for entity_id in _ids(grouped, KIND_GARAGE):
        add(entity_id, "garage")
    shutter_pool = list(items)
    for entity_id in _ids(grouped, KIND_SHUTTER):
        if entity_id in seen:
            continue
        item = _serialize_opening(hass, entity_id, kind="shutter", locale=locale)
        if item:
            seen.add(entity_id)
            shutter_pool.append(item)
    items = pair_openings_with_shutters(shutter_pool, locale=locale)
    order = openings_order_ids(runtime.entry.options)
    by_id = {str(item.get("entity_id")): item for item in items}
    return [by_id[entity_id] for entity_id in apply_order(by_id, order) if entity_id in by_id]


def _serialize_house_state(hass: Any, runtime: Any) -> dict[str, Any]:
    allowed = runtime.allowed_entity_ids()
    forced = runtime.forced_kind_map()
    grouped = _group_entities(hass, allowed, forced)
    climates = _ids(grouped, KIND_CLIMATE)
    lights = apply_order(_ids(grouped, KIND_LIGHT), lights_order_ids(runtime.entry.options))
    house_mode = _house_mode(hass, runtime, climates)
    brand = runtime.brand()
    if brand_heat_only(brand):
        house_mode = HOUSE_HEAT
    allow_fans = brand_climate_fans(brand)

    metrics = []
    for entity_id in _ids(grouped, KIND_OUTDOOR):
        item = _serialize_metric(hass, entity_id, KIND_OUTDOOR, "Extérieur")
        if item:
            metrics.append(item)
    for entity_id in _ids(grouped, KIND_POOL_TEMP):
        item = _serialize_metric(hass, entity_id, KIND_POOL_TEMP, "Eau")
        if item:
            metrics.append(item)
    for entity_id in _ids(grouped, KIND_POOL_PH):
        item = _serialize_metric(hass, entity_id, KIND_POOL_PH, "pH")
        if item:
            metrics.append(item)

    speakers = []
    sound_map = {item["entity_id"]: item for item in runtime.guest_sound_mappings()}
    if sound_map:
        for mapping in runtime.guest_sound_mappings():
            entity_id = mapping["entity_id"]
            item = _serialize_speaker(hass, entity_id, name=mapping.get("name") or None)
            if item:
                speakers.append(item)
    else:
        for entity_id in _ids(grouped, KIND_SPEAKER):
            item = _serialize_speaker(hass, entity_id)
            if item:
                speakers.append(item)

    tvs = []
    tv_mappings = runtime.guest_tv_mappings()
    if tv_mappings:
        allowed_set = set(allowed)
        for mapping in tv_mappings:
            entity_id = str(mapping.get("atv_entity_id") or "")
            if entity_id not in allowed_set:
                continue
            item = _serialize_tv(hass, entity_id, name=str(mapping.get("name") or "") or None, mapping=mapping)
            if item:
                tvs.append(item)
    else:
        for entity_id in _ids(grouped, KIND_TV):
            item = _serialize_tv(hass, entity_id)
            if item:
                tvs.append(item)

    return {
        "house": True,
        "guest": runtime.house_name(),
        "brand": brand,
        "mode": house_mode,
        "mode_label": house_mode_label(house_mode),
        "metrics": metrics,
        "climates": [
            item
            for entity_id in climates
            if (item := _serialize_climate(hass, entity_id, house_mode=house_mode, allow_fans=allow_fans))
        ],
        "lights": [item for entity_id in lights if (item := _serialize_light(hass, entity_id))],
        "scenes": [item for entity_id in _ids(grouped, KIND_SCENE) if (item := _serialize_scene(hass, entity_id))],
        "locks": [item for entity_id in _ids(grouped, KIND_LOCK) if (item := _serialize_lock(hass, entity_id))],
        "garages": [
            item
            for entity_id in _ids(grouped, KIND_GARAGE)
            if (item := _serialize_cover(hass, entity_id, KIND_GARAGE))
        ],
        "gates": [
            item for entity_id in _ids(grouped, KIND_GATE) if (item := _serialize_cover(hass, entity_id, KIND_GATE))
        ],
        "shutters": [
            item
            for entity_id in _ids(grouped, KIND_SHUTTER)
            if (item := _serialize_cover(hass, entity_id, KIND_SHUTTER))
        ],
        "alarms": [item for entity_id in _ids(grouped, KIND_ALARM) if (item := _serialize_alarm(hass, entity_id))],
        "pool_lights": [
            item for entity_id in _ids(grouped, KIND_POOL_LIGHT) if (item := _serialize_light(hass, entity_id))
        ],
        "chargers": [
            item for entity_id in _ids(grouped, KIND_CHARGER) if (item := _serialize_charger(hass, entity_id))
        ],
        "doorbells": [
            item for entity_id in _ids(grouped, KIND_DOORBELL) if (item := _serialize_doorbell(hass, entity_id))
        ],
        "openings": _serialize_openings(hass, runtime, grouped),
        "cameras": [
            item for entity_id in _ids(grouped, KIND_CAMERA) if (item := _serialize_camera(hass, entity_id))
        ],
        "speakers": speakers,
        "tvs": tvs,
        "informations": {},
        "weather": None,
    }


def _serialize_command_result(hass: Any, entity_id: str, kind: str) -> dict[str, Any] | None:
    if kind in {KIND_LIGHT, KIND_POOL_LIGHT}:
        return _serialize_light(hass, entity_id)
    if kind == KIND_SCENE:
        return _serialize_scene(hass, entity_id)
    if kind in {KIND_GARAGE, KIND_GATE, KIND_SHUTTER}:
        return _serialize_cover(hass, entity_id, kind)
    if kind == KIND_LOCK:
        return _serialize_lock(hass, entity_id)
    if kind == KIND_ALARM:
        return _serialize_alarm(hass, entity_id)
    if kind == KIND_SPEAKER:
        return _serialize_speaker(hass, entity_id)
    if kind == KIND_TV:
        return _serialize_tv(hass, entity_id)
    return None


async def _async_speaker_command(hass: Any, entity_id: str, action: str, value: Any) -> None:
    data = {"entity_id": entity_id}
    if action == "volume":
        level = _as_float(value)
        if level is None:
            raise ValueError("bad_action")
        await hass.services.async_call(
            "media_player",
            "volume_set",
            {**data, "volume_level": max(0.0, min(100.0, level)) / 100.0},
            blocking=True,
        )
        return
    if action == "mute":
        await hass.services.async_call(
            "media_player", "volume_mute", {**data, "is_volume_muted": True}, blocking=True
        )
        return
    if action == "unmute":
        await hass.services.async_call(
            "media_player", "volume_mute", {**data, "is_volume_muted": False}, blocking=True
        )
        return
    service = {"play": "media_play", "pause": "media_pause", "stop": "media_stop"}.get(action)
    if not service:
        raise ValueError("bad_action")
    await hass.services.async_call("media_player", service, data, blocking=True)


async def _async_tv_command(
    hass: Any,
    entity_id: str,
    action: str,
    value: Any,
    *,
    mapping: dict[str, Any] | None = None,
) -> None:
    data = {"entity_id": entity_id}
    fold = str(action or "").casefold().strip()
    if fold in {
        "on", "turn_on", "power_on", "wakeup", "up", "down", "left", "right",
        "select", "menu", "home", "home_hold", "top_menu", "play", "pause",
    }:
        await async_ensure_neo_route(hass, mapping)
    if fold == "volume":
        level = _as_float(value)
        if level is None:
            raise ValueError("bad_action")
        await hass.services.async_call(
            "media_player",
            "volume_set",
            {**data, "volume_level": max(0.0, min(100.0, level)) / 100.0},
            blocking=True,
        )
        return
    if fold == "volume_up":
        await hass.services.async_call("media_player", "volume_up", data, blocking=True)
        return
    if fold == "volume_down":
        await hass.services.async_call("media_player", "volume_down", data, blocking=True)
        return
    if fold == "mute":
        await hass.services.async_call(
            "media_player", "volume_mute", {**data, "is_volume_muted": True}, blocking=True
        )
        return
    if fold == "unmute":
        await hass.services.async_call(
            "media_player", "volume_mute", {**data, "is_volume_muted": False}, blocking=True
        )
        return
    if fold in {"on", "turn_on", "power_on"}:
        await hass.services.async_call("media_player", "turn_on", data, blocking=True)
        return
    if fold in {"off", "turn_off", "power_off"}:
        await hass.services.async_call("media_player", "turn_off", data, blocking=True)
        return
    if fold in {"play", "pause", "stop"}:
        service = {"play": "media_play", "pause": "media_pause", "stop": "media_stop"}[fold]
        await hass.services.async_call("media_player", service, data, blocking=True)
        return
    if is_tv_remote_command(fold):
        remote_id = _linked_remote_entity_id(hass, entity_id)
        if not remote_id:
            raise ValueError("bad_action")
        await hass.services.async_call(
            "remote", "send_command", {"entity_id": remote_id, "command": fold}, blocking=True
        )
        return
    raise ValueError("bad_action")


async def _async_house_command(
    hass: Any,
    runtime: Any,
    entity_id: str,
    kind: str,
    action: str,
    value: Any = None,
    *,
    tv_mapping: dict[str, Any] | None = None,
) -> None:
    domain = entity_id.split(".", 1)[0]
    data: dict[str, Any] = {"entity_id": entity_id}
    if kind in {KIND_LIGHT, KIND_POOL_LIGHT}:
        if action == "brightness":
            pct = _as_float(value)
            if pct is None:
                raise ValueError("bad_action")
            stepped = max(0, min(100, int(round(pct / 10.0) * 10)))
            if stepped <= 0:
                await hass.services.async_call(domain, "turn_off", data, blocking=True)
                return
            data["brightness_pct"] = stepped
            await hass.services.async_call(domain, "turn_on", data, blocking=True)
            return
        if action == "all_off":
            await hass.services.async_call(domain, "turn_off", data, blocking=True)
            return
        if action not in {"on", "off", "toggle"}:
            raise ValueError("bad_action")
        service = {"on": "turn_on", "off": "turn_off", "toggle": "toggle"}[action]
        await hass.services.async_call(domain, service, data, blocking=True)
        return
    if kind == KIND_SCENE:
        if action != "activate":
            raise ValueError("bad_action")
        await hass.services.async_call(domain, "turn_on", data, blocking=True)
        return
    if kind in {KIND_GARAGE, KIND_GATE, KIND_SHUTTER}:
        if domain == "switch":
            if action not in {"open", "close", "toggle"}:
                raise ValueError("bad_action")
            service = {"open": "turn_on", "close": "turn_off", "toggle": "toggle"}[action]
            await hass.services.async_call("switch", service, data, blocking=True)
            return
        if action not in {"open", "close", "stop"}:
            raise ValueError("bad_action")
        service = {"open": "open_cover", "close": "close_cover", "stop": "stop_cover"}[action]
        await hass.services.async_call("cover", service, data, blocking=True)
        return
    if kind == KIND_LOCK:
        if action not in {"lock", "unlock"}:
            raise ValueError("bad_action")
        await hass.services.async_call("lock", action, data, blocking=True)
        return
    if kind == KIND_ALARM:
        code = runtime.alarm_code()
        if action == "arm":
            payload = {"entity_id": entity_id}
            if code:
                payload["code"] = code
            await hass.services.async_call("alarm_control_panel", "alarm_arm_away", payload, blocking=True)
            return
        if action == "disarm":
            payload = {"entity_id": entity_id}
            if code:
                payload["code"] = code
            await hass.services.async_call("alarm_control_panel", "alarm_disarm", payload, blocking=True)
            return
        raise ValueError("bad_action")
    if kind == KIND_SPEAKER:
        await _async_speaker_command(hass, entity_id, action, value)
        return
    if kind == KIND_TV:
        await _async_tv_command(hass, entity_id, action, value, mapping=tv_mapping)
        return
    raise ValueError("bad_action")


class HousePageView(HomeAssistantView):
    """Wall tablet shell — stable token, LAN only."""

    requires_auth = False
    cors_allowed = True
    url = f"/{DOMAIN}/house/{{token}}"
    name = f"api:{DOMAIN}:house_page"

    async def get(self, request: Any, token: str) -> Any:
        from aiohttp import web

        runtime = _runtime(request.app["hass"])
        if runtime is None or not runtime.is_house_token(token):
            return web.Response(status=404, text="missing")
        if not house_lan_allowed(request, runtime):
            return web.Response(
                status=403,
                text="Tablettes: réseau local uniquement",
                content_type="text/plain; charset=utf-8",
            )
        index = _WWW / "index.html"
        if not index.is_file():
            return web.Response(status=404, text="missing")
        html = index.read_text(encoding="utf-8")
        brand = brand_from_options(runtime.entry.options)
        brand_name = str(brand.get("name") or "Maison")
        brand_logo = str(brand.get("logo") or f"/{DOMAIN}/static/logo.png")
        brand_color = str(brand.get("theme_color") or "#F1EBE2")
        ver = "0.1.9"
        from urllib.parse import quote

        start_path = str(request.path or "").strip() or f"/{DOMAIN}/house/{token}"
        manifest_qs = (
            f"token={quote(token, safe='')}"
            f"&start={quote(start_path, safe='')}"
            f"&v={quote(ver, safe='')}"
        )
        brand_boot = json.dumps(brand, ensure_ascii=False)
        html = html.replace("/ha_home_ui/static/app.css", f"/ha_home_ui/static/app.css?v={ver}")
        html = html.replace("/ha_home_ui/static/app.js", f"/ha_home_ui/static/app.js?v={ver}")
        html = html.replace(
            "window.__HA_HOME_UI_BRAND__ = window.__HA_HOME_UI_BRAND__ || null;",
            f"window.__HA_HOME_UI_BRAND__ = {brand_boot};",
        )
        html = html.replace('<html lang="fr">', '<html lang="fr" data-theme="home">')
        html = html.replace("<body>", '<body data-theme="home">')
        html = html.replace(
            'href="/ha_home_ui/static/manifest.webmanifest"',
            f'href="/{DOMAIN}/manifest.webmanifest?{manifest_qs}"',
        )
        html = html.replace('content="Maison"', f'content="{brand_name}"')
        html = html.replace("<title>Maison</title>", f"<title>{brand_name}</title>")
        html = html.replace('content="#F1EBE2"', f'content="{brand_color}"')
        html = html.replace(
            '<link rel="icon" href="/ha_home_ui/static/logo.png" type="image/png" />',
            f'<link rel="icon" href="{brand_logo}?v={ver}" type="image/png" />',
        )
        html = html.replace(
            '<link rel="apple-touch-icon" href="/ha_home_ui/static/logo.png" />',
            f'<link rel="apple-touch-icon" sizes="180x180" href="{brand_logo}?v={ver}" />',
        )
        return web.Response(
            text=html,
            content_type="text/html",
            charset="utf-8",
            headers={"Cache-Control": "no-cache"},
        )


class HouseServiceWorkerView(HomeAssistantView):
    requires_auth = False
    cors_allowed = True
    url = f"/{DOMAIN}/sw.js"
    name = f"api:{DOMAIN}:house_sw"

    async def get(self, request: Any) -> Any:
        from aiohttp import web

        path = _WWW / "sw.js"
        if not path.is_file():
            return web.Response(status=404, text="missing")
        return web.FileResponse(
            path,
            headers={
                "Content-Type": "application/javascript; charset=utf-8",
                "Service-Worker-Allowed": "/",
                "Cache-Control": "no-cache",
            },
        )


class HouseManifestView(HomeAssistantView):
    requires_auth = False
    cors_allowed = True
    url = f"/{DOMAIN}/manifest.webmanifest"
    name = f"api:{DOMAIN}:house_manifest"

    async def get(self, request: Any) -> Any:
        from aiohttp import web

        runtime = _runtime(request.app["hass"])
        brand = brand_from_options(runtime.entry.options if runtime else {})
        token = str(request.rel_url.query.get("token") or "").strip()
        start = safe_manifest_start(str(request.rel_url.query.get("start") or ""), token=token)
        payload = {
            "name": brand.get("name") or "Maison",
            "short_name": brand.get("name") or "Maison",
            "description": "Interface murale Maison",
            "start_url": start,
            "scope": f"/{DOMAIN}/",
            "display": "standalone",
            "orientation": "portrait-primary",
            "background_color": brand.get("theme_color") or "#F1EBE2",
            "theme_color": brand.get("theme_color") or "#F1EBE2",
            "lang": brand.get("locale") or "fr",
            "icons": [
                {"src": f"/{DOMAIN}/static/logo-192.png", "sizes": "192x192", "type": "image/png"},
                {"src": f"/{DOMAIN}/static/logo-512.png", "sizes": "512x512", "type": "image/png"},
            ],
        }
        return web.Response(
            text=json.dumps(payload, ensure_ascii=False),
            content_type="application/manifest+json",
            charset="utf-8",
            headers={"Cache-Control": "no-cache"},
        )


class HouseStateView(HomeAssistantView):
    requires_auth = False
    cors_allowed = True
    url = f"/api/{DOMAIN}/house/state"
    name = f"api:{DOMAIN}:house_state"

    async def get(self, request: Any) -> Any:
        hass, runtime, error = await _bound(request)
        if error:
            return _auth_error(self, error)
        return self.json(_serialize_house_state(hass, runtime))


class HouseStreamView(HomeAssistantView):
    requires_auth = False
    cors_allowed = True
    url = f"/api/{DOMAIN}/house/stream"
    name = f"api:{DOMAIN}:house_stream"

    async def get(self, request: Any) -> Any:
        from aiohttp import web

        hass, runtime, error = await _bound(request)
        if error:
            return _auth_error(self, error)

        response = web.StreamResponse(
            status=200,
            reason="OK",
            headers={
                "Content-Type": "text/event-stream",
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
            },
        )
        await response.prepare(request)

        async def send_state() -> None:
            payload = json.dumps(_serialize_house_state(hass, runtime), ensure_ascii=False)
            await response.write(f"event: state\ndata: {payload}\n\n".encode("utf-8"))

        await send_state()
        try:
            while True:
                await asyncio.sleep(5)
                if request.transport is None or request.transport.is_closing():
                    break
                await send_state()
        except (asyncio.CancelledError, ConnectionResetError):  # noqa: PERF203
            pass
        return response


class HouseClimateView(HomeAssistantView):
    requires_auth = False
    cors_allowed = True
    url = f"/api/{DOMAIN}/house/climate"
    name = f"api:{DOMAIN}:house_climate"

    async def post(self, request: Any) -> Any:
        hass, runtime, error = await _bound(request)
        if error:
            return _auth_error(self, error)
        try:
            body = await request.json()
        except Exception:  # noqa: BLE001
            return _json_error(self, 400, "bad_json")
        entity_id = str(body.get("entity_id") or "")
        allowed = set(runtime.allowed_entity_ids())
        if entity_id not in allowed:
            return _json_error(self, 403, "forbidden")
        forced = runtime.forced_kind_map()
        if _entity_kind(hass, entity_id, forced) != KIND_CLIMATE:
            return _json_error(self, 403, "forbidden")
        brand = runtime.brand()
        allow_fans = brand_climate_fans(brand)
        heat_only = brand_heat_only(brand)
        climates = [entity_id]
        house_mode = HOUSE_HEAT if heat_only else _house_mode(hass, runtime, climates)
        state = hass.states.get(entity_id)
        if state is None:
            return _json_error(self, 404, "missing")
        attrs = state.attributes or {}
        data: dict[str, Any] = {"entity_id": entity_id}
        try:
            if "on" in body and body["on"] is not None:
                if body["on"]:
                    modes = list(attrs.get("hvac_modes") or [])
                    mode = pick_hvac_on(modes, house_mode)
                    await hass.services.async_call(
                        "climate", "set_hvac_mode", {**data, "hvac_mode": mode}, blocking=True
                    )
                else:
                    await hass.services.async_call(
                        "climate", "set_hvac_mode", {**data, "hvac_mode": "off"}, blocking=True
                    )
            if "setpoint" in body and body["setpoint"] is not None:
                await hass.services.async_call(
                    "climate",
                    "set_temperature",
                    {**data, "temperature": float(body["setpoint"])},
                    blocking=True,
                )
            if allow_fans and "fan" in body and body["fan"] is not None:
                fan_modes = list(attrs.get("fan_modes") or [])
                wanted = {1: ("low", "min", "1"), 2: ("medium", "med", "2"), 3: ("high", "max", "3")}.get(
                    int(body["fan"]), ()
                )
                chosen = None
                for mode in fan_modes:
                    fold = str(mode).casefold()
                    if any(token in fold for token in wanted):
                        chosen = mode
                        break
                if chosen:
                    await hass.services.async_call(
                        "climate", "set_fan_mode", {**data, "fan_mode": chosen}, blocking=True
                    )
        except Exception:  # noqa: BLE001
            _LOGGER.exception("House climate command failed")
            return _json_error(self, 502, "command_failed")
        payload = _serialize_climate(hass, entity_id, house_mode=house_mode, allow_fans=allow_fans)
        return self.json(payload or {"entity_id": entity_id})


class HouseCommandView(HomeAssistantView):
    requires_auth = False
    cors_allowed = True
    url = f"/api/{DOMAIN}/house/command"
    name = f"api:{DOMAIN}:house_command"

    async def post(self, request: Any) -> Any:
        hass, runtime, error = await _bound(request)
        if error:
            return _auth_error(self, error)
        try:
            body = await request.json()
        except Exception:  # noqa: BLE001
            return _json_error(self, 400, "bad_json")
        entity_id = str(body.get("entity_id") or "")
        action = str(body.get("action") or "")
        value = body.get("value")
        allowed = set(runtime.allowed_entity_ids())
        if action == "all_off" and not entity_id:
            lights = [
                eid
                for eid in allowed
                if _entity_kind(hass, eid, runtime.forced_kind_map()) in {KIND_LIGHT, KIND_POOL_LIGHT}
            ]
            for light_id in lights:
                await hass.services.async_call("light", "turn_off", {"entity_id": light_id}, blocking=True)
            return self.json({"ok": True, "count": len(lights)})
        if entity_id not in allowed:
            return _json_error(self, 403, "forbidden")
        tv_mapping = mapping_for_atv(runtime.guest_tv_mappings(), entity_id)
        kind = KIND_TV if tv_mapping else _entity_kind(hass, entity_id, runtime.forced_kind_map())
        kind = _cover_command_kind(hass, entity_id, kind) or kind
        if kind not in _COMMAND_KINDS:
            return _json_error(self, 403, "forbidden")
        try:
            await _async_house_command(
                hass, runtime, entity_id, kind, action, value, tv_mapping=tv_mapping
            )
        except ValueError:
            return _json_error(self, 400, "bad_action")
        except Exception:  # noqa: BLE001
            _LOGGER.exception("House command failed")
            return _json_error(self, 502, "command_failed")
        return self.json(_serialize_command_result(hass, entity_id, kind) or {"entity_id": entity_id})


class HouseSnapshotView(HomeAssistantView):
    requires_auth = False
    cors_allowed = True
    url = f"/api/{DOMAIN}/house/snapshot"
    name = f"api:{DOMAIN}:house_snapshot"

    async def get(self, request: Any) -> Any:
        from aiohttp import web

        hass, runtime, error = await _bound(request)
        if error:
            return _auth_error(self, error)
        entity_id = str(request.rel_url.query.get("entity_id") or "")
        if entity_id not in set(runtime.allowed_entity_ids()):
            return _json_error(self, 403, "forbidden")
        if _entity_kind(hass, entity_id, runtime.forced_kind_map()) != KIND_CAMERA:
            return _json_error(self, 403, "forbidden")
        try:
            from homeassistant.components.camera import async_get_image

            image = await async_get_image(hass, entity_id)
            return web.Response(body=image.content, content_type=image.content_type)
        except Exception:  # noqa: BLE001
            _LOGGER.exception("Snapshot failed")
            return _json_error(self, 502, "snapshot_failed")
