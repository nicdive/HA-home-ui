"""Classify allow-listed Home Assistant entities for the Maison UI."""

from __future__ import annotations

KIND_CLIMATE = "climate"
KIND_LOCK = "lock"
KIND_ALARM = "alarm"
KIND_LIGHT = "light"
KIND_SCENE = "scene"
KIND_GARAGE = "garage"
KIND_GATE = "gate"
KIND_SHUTTER = "shutter"
KIND_OUTDOOR = "outdoor"
KIND_POOL_TEMP = "pool_temp"
KIND_POOL_PH = "pool_ph"
KIND_POOL_LIGHT = "pool_light"
KIND_CHARGER = "charger"
KIND_DOORBELL = "doorbell"
KIND_CAMERA = "camera"
KIND_SPEAKER = "speaker"
KIND_TV = "tv"
KIND_OPENING = "opening"

_OPENING_CLASSES = (
    "door",
    "window",
    "opening",
    "garage_door",
)

_POOL_NEEDLES = ("piscine", "pool", "bassin")
_CHARGER_NEEDLES = ("borne", "evlink", "evse", "wallbox", "recharge", "charger", "ocpp", "véhicule", "vehicule", "voiture")
_DOORBELL_NEEDLES = ("sonnette", "visiophone", "doorbell", "interphone", "portier")
_TV_CLASSES = ("tv", "receiver")
_APPLE_TV_NEEDLES = ("apple_tv", "apple tv", "appletv", "apple-tv", " atv", "atv ", "atv_", "_atv")
_GARAGE_NEEDLES = ("garage",)
_GATE_NEEDLES = ("portail", "portal", "gate", "portillon")
_LIGHT_NEEDLES = ("lumière", "lumiere", "light", "eclairage", "éclairage")
_PH_NEEDLES = ("ph", "p.h")
_OUTDOOR_NEEDLES = ("extérieur", "exterieur", "outdoor", "outside", "jardin", "terrasse", "meteo", "météo", "weather")
_TEMP_UNITS = ("°c", "°f", "c", "f", "celsius", "fahrenheit")
_TV_REMOTE_COMMANDS = frozenset({
    "up", "down", "left", "right", "select", "menu", "home", "home_hold", "top_menu",
    "play", "pause", "stop", "next", "previous", "skip_forward", "skip_backward", "wakeup", "suspend",
})


def _fold(*parts: str | None) -> str:
    return " ".join(str(part or "") for part in parts).casefold()


def _has(haystack: str, needles: tuple[str, ...]) -> bool:
    return any(needle in haystack for needle in needles)


def is_tv_remote_command(action: str) -> bool:
    return str(action or "").casefold().strip() in _TV_REMOTE_COMMANDS


def classify_entity(
    entity_id: str,
    *,
    device_class: str | None = None,
    name: str | None = None,
    unit: str | None = None,
    forced: str | None = None,
) -> str | None:
    if forced:
        return forced
    domain = entity_id.split(".", 1)[0] if "." in entity_id else entity_id
    label = _fold(entity_id, name)
    klass = str(device_class or "").casefold()
    measure = str(unit or "").casefold().replace(" ", "")
    if domain == "climate":
        return KIND_CLIMATE
    if domain == "lock":
        return KIND_LOCK
    if domain == "alarm_control_panel":
        return KIND_ALARM
    if domain == "camera":
        return KIND_CAMERA
    if domain == "media_player":
        if klass in _TV_CLASSES or _has(label, _APPLE_TV_NEEDLES):
            return KIND_TV
        return KIND_SPEAKER
    if domain == "light":
        if _has(label, _POOL_NEEDLES):
            return KIND_POOL_LIGHT
        return KIND_LIGHT
    if domain == "scene":
        return KIND_SCENE
    if domain == "cover":
        if _has(label, _GATE_NEEDLES):
            return KIND_GATE
        if _has(label, _GARAGE_NEEDLES) or klass == "garage":
            return KIND_GARAGE
        return KIND_SHUTTER
    if domain == "switch":
        if _has(label, _GATE_NEEDLES):
            return KIND_GATE
        if _has(label, _GARAGE_NEEDLES):
            return KIND_GARAGE
        if _has(label, _CHARGER_NEEDLES):
            return KIND_CHARGER
        if _has(label, _DOORBELL_NEEDLES):
            return KIND_DOORBELL
        return None
    if domain == "binary_sensor":
        if klass == "occupancy" and _has(label, _DOORBELL_NEEDLES):
            return KIND_DOORBELL
        if _has(label, _DOORBELL_NEEDLES):
            return KIND_DOORBELL
        if _has(label, _CHARGER_NEEDLES):
            return KIND_CHARGER
        if klass in _OPENING_CLASSES or "ouvrant" in label or "ouverture" in label:
            return KIND_OPENING
        return None
    if domain == "sensor":
        if "etat" in label and (
            "ouvrant" in label
            or "ouverture" in label
            or "baie" in label
            or "fenetre" in label
            or "fenetre" in label
            or "porte" in label
            or "portail" in label
        ):
            return KIND_OPENING
        if _has(label, _PH_NEEDLES) and _has(label, _POOL_NEEDLES):
            return KIND_POOL_PH
        if (_has(label, _POOL_NEEDLES) and (measure in _TEMP_UNITS or "temp" in label)):
            return KIND_POOL_TEMP
        if _has(label, _OUTDOOR_NEEDLES) and (measure in _TEMP_UNITS or "temp" in label):
            return KIND_OUTDOOR
        if _has(label, _CHARGER_NEEDLES):
            return KIND_CHARGER
        return None
    return None
