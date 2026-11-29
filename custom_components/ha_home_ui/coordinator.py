"""Runtime state for ha_home_ui."""

from __future__ import annotations

import logging
import secrets
from typing import Any

from .branding import brand_from_options
from .const import (
    CONF_ALARM_CODE,
    CONF_ALLOWED_ENTITIES,
    CONF_CAMERAS,
    CONF_CHARGERS,
    CONF_CLIMATES,
    CONF_DOORBELLS,
    CONF_GARAGES,
    CONF_GATES,
    CONF_HOUSE_MODE_ENTITY,
    CONF_HOUSE_NAME,
    CONF_LIGHTS,
    CONF_LOCKS,
    CONF_OPENINGS,
    CONF_OUTDOOR_TEMPERATURE,
    CONF_POOL_LIGHTS,
    CONF_POOL_PH,
    CONF_POOL_TEMPERATURE,
    CONF_PUBLIC_HOSTNAMES,
    CONF_SCENES,
    CONF_SHUTTERS,
    CONF_ALARMS,
    DEFAULT_HOUSE_NAME,
    DOMAIN,
    STORAGE_KEY,
    STORAGE_VERSION,
    TOKEN_MIN_LENGTH,
)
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
    KIND_POOL_LIGHT,
    KIND_POOL_PH,
    KIND_POOL_TEMP,
    KIND_OUTDOOR,
    KIND_SCENE,
    KIND_SHUTTER,
    KIND_SPEAKER,
    KIND_TV,
)
from .guest_sound import parse_guest_sound_mappings
from .guest_tv import parse_guest_tv_mappings

_LOGGER = logging.getLogger(__name__)

_OPTION_KIND_MAP = {
    CONF_CLIMATES: KIND_CLIMATE,
    CONF_LIGHTS: KIND_LIGHT,
    CONF_SCENES: KIND_SCENE,
    CONF_LOCKS: KIND_LOCK,
    CONF_GATES: KIND_GATE,
    CONF_GARAGES: KIND_GARAGE,
    CONF_SHUTTERS: KIND_SHUTTER,
    CONF_ALARMS: KIND_ALARM,
    CONF_DOORBELLS: KIND_DOORBELL,
    CONF_CAMERAS: KIND_CAMERA,
    CONF_POOL_LIGHTS: KIND_POOL_LIGHT,
    CONF_CHARGERS: KIND_CHARGER,
    CONF_OPENINGS: KIND_OPENING,
}


def generate_house_token() -> str:
    return secrets.token_urlsafe(24)


class HomeUiRuntime:
    """Single config-entry runtime for the wall tablet."""

    def __init__(self, hass: Any, entry: Any, store: Any) -> None:
        self.hass = hass
        self.entry = entry
        self.store = store
        self._house_token = ""

    async def async_load(self) -> None:
        raw = await self.store.async_load() or {}
        token = str(raw.get("house_token") or "").strip()
        if len(token) >= TOKEN_MIN_LENGTH:
            self._house_token = token
        if not self._house_token:
            await self.async_ensure_house_token()

    async def async_save(self) -> None:
        await self.store.async_save({"house_token": self._house_token})

    async def async_ensure_house_token(self, *, rotate: bool = False) -> str:
        if self._house_token and not rotate:
            return self._house_token
        self._house_token = generate_house_token()
        await self.async_save()
        return self._house_token

    def is_house_token(self, token: str) -> bool:
        cleaned = str(token or "").strip()
        return bool(self._house_token and cleaned and cleaned == self._house_token)

    def house_token(self) -> str:
        return self._house_token

    def brand(self) -> dict[str, str]:
        return brand_from_options(self.entry.options)

    def house_name(self) -> str:
        return str(self.entry.options.get(CONF_HOUSE_NAME) or DEFAULT_HOUSE_NAME)

    def alarm_code(self) -> str | None:
        code = str(self.entry.options.get(CONF_ALARM_CODE) or "").strip()
        return code or None

    def house_mode_entity_id(self) -> str | None:
        entity_id = str(self.entry.options.get(CONF_HOUSE_MODE_ENTITY) or "").strip()
        return entity_id or None

    def public_hostnames(self) -> set[str]:
        raw = self.entry.options.get(CONF_PUBLIC_HOSTNAMES) or []
        if isinstance(raw, str):
            values = [part.strip() for part in raw.split(",")]
        else:
            values = [str(item).strip() for item in raw]
        hosts = {value.casefold() for value in values if value}
        external = str(getattr(self.hass.config, "external_url", None) or "").strip()
        if external:
            from urllib.parse import urlparse

            if "://" not in external:
                external = f"https://{external}"
            host = (urlparse(external).hostname or "").casefold()
            if host:
                hosts.add(host)
        return hosts

    def guest_tv_mappings(self) -> list[dict[str, Any]]:
        return parse_guest_tv_mappings(self.entry.options)

    def guest_sound_mappings(self) -> list[dict[str, Any]]:
        return parse_guest_sound_mappings(self.entry.options)

    def forced_kind_map(self) -> dict[str, str]:
        forced: dict[str, str] = {}
        options = self.entry.options
        for key, kind in _OPTION_KIND_MAP.items():
            for entity_id in _as_list(options.get(key)):
                forced[entity_id] = kind
        outdoor = str(options.get(CONF_OUTDOOR_TEMPERATURE) or "").strip()
        if outdoor:
            forced[outdoor] = KIND_OUTDOOR
        pool_temp = str(options.get(CONF_POOL_TEMPERATURE) or "").strip()
        if pool_temp:
            forced[pool_temp] = KIND_POOL_TEMP
        pool_ph = str(options.get(CONF_POOL_PH) or "").strip()
        if pool_ph:
            forced[pool_ph] = KIND_POOL_PH
        for mapping in self.guest_tv_mappings():
            entity_id = str(mapping.get("atv_entity_id") or "").strip()
            if entity_id:
                forced[entity_id] = KIND_TV
        for mapping in self.guest_sound_mappings():
            entity_id = str(mapping.get("entity_id") or "").strip()
            if entity_id:
                forced[entity_id] = KIND_SPEAKER
        return forced

    def allowed_entity_ids(self) -> list[str]:
        options = self.entry.options
        entities: list[str] = []
        seen: set[str] = set()

        def add(entity_id: str) -> None:
            entity_id = str(entity_id or "").strip()
            if entity_id and entity_id not in seen:
                seen.add(entity_id)
                entities.append(entity_id)

        for key in _OPTION_KIND_MAP:
            for entity_id in _as_list(options.get(key)):
                add(entity_id)
        for key in (
            CONF_OUTDOOR_TEMPERATURE,
            CONF_POOL_TEMPERATURE,
            CONF_POOL_PH,
            CONF_HOUSE_MODE_ENTITY,
        ):
            add(str(options.get(key) or ""))
        for mapping in self.guest_tv_mappings():
            add(str(mapping.get("atv_entity_id") or ""))
            add(str(mapping.get("neo_output") or ""))
            add(str(mapping.get("neo_input") or ""))
        for mapping in self.guest_sound_mappings():
            add(str(mapping.get("entity_id") or ""))
        for entity_id in _as_list(options.get(CONF_ALLOWED_ENTITIES)):
            add(entity_id)
        return entities

    def house_path(self) -> str:
        return f"/{DOMAIN}/house/{self._house_token}"

    def _base_urls(self) -> list[str]:
        """Candidate LAN bases for the tablet (internal URL, then IP fallbacks)."""
        bases: list[str] = []
        seen: set[str] = set()

        def add(raw: str | None) -> None:
            value = str(raw or "").strip().rstrip("/")
            if not value or value in seen:
                return
            seen.add(value)
            bases.append(value)

        add(getattr(self.hass.config, "internal_url", None))
        try:
            from homeassistant.helpers.network import get_url

            add(
                get_url(
                    self.hass,
                    prefer_external=False,
                    allow_cloud=False,
                    allow_external=False,
                    allow_ip=True,
                )
            )
        except Exception:  # noqa: BLE001 — best-effort URL discovery
            pass

        # Last resort: common supervisor / local hostnames.
        for host in ("homeassistant.local", "homeassistant.local:8123"):
            if ":" in host:
                add(f"http://{host}")
            else:
                add(f"http://{host}:8123")
        return bases

    def house_link(self) -> dict[str, str]:
        token = self._house_token
        path = self.house_path() if token else ""
        bases = self._base_urls() if path else []
        urls = [f"{base}{path}" for base in bases] if path else []
        url = urls[0] if urls else path
        return {
            "token": token,
            "path": path,
            "url": url,
            "urls": urls,
            "guest": self.house_name(),
        }


def _as_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [value] if value.strip() else []
    if isinstance(value, (list, tuple, set)):
        return [str(item).strip() for item in value if str(item).strip()]
    return []


def store_key(entry_id: str) -> str:
    return f"{STORAGE_KEY}_{entry_id}"
