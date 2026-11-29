"""HA Home UI — wall-tablet Maison interface for a personal home."""

from __future__ import annotations

import logging
from typing import Any

from .const import DOMAIN, STORAGE_VERSION
from .coordinator import HomeUiRuntime, store_key

_LOGGER = logging.getLogger(__name__)


async def async_setup(hass: Any, config: dict[str, Any]) -> bool:
    return True


async def async_setup_entry(hass: Any, entry: Any) -> bool:
    from homeassistant.helpers.storage import Store

    from .http import async_setup_http

    store = Store(hass, STORAGE_VERSION, store_key(entry.entry_id), private=True)
    runtime = HomeUiRuntime(hass, entry, store)
    await runtime.async_load()
    hass.data[DOMAIN] = runtime
    async_setup_http(hass)

    async def _handle_house_link(call: Any) -> None:
        rotate = bool(call.data.get("rotate"))
        await runtime.async_ensure_house_token(rotate=rotate)
        link = runtime.house_link()
        _LOGGER.info("House tablet link: %s", link.get("url") or link.get("path"))
        hass.bus.async_fire(f"{DOMAIN}_house_link", link)

    hass.services.async_register(DOMAIN, "house_link", _handle_house_link)
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    return True


async def _async_update_listener(hass: Any, entry: Any) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: Any, entry: Any) -> bool:
    hass.data.pop(DOMAIN, None)
    if hass.services.has_service(DOMAIN, "house_link"):
        hass.services.async_remove(DOMAIN, "house_link")
    return True
