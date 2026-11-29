"""HA Home UI — wall-tablet Maison interface for a personal home."""

from __future__ import annotations

import logging
from typing import Any

from .const import DOMAIN, PLATFORMS, STORAGE_VERSION
from .coordinator import HomeUiRuntime, store_key

_LOGGER = logging.getLogger(__name__)
_NOTIFY_ID = f"{DOMAIN}_tablet_link"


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
        await _async_notify_tablet_link(hass, link)

    hass.services.async_register(DOMAIN, "house_link", _handle_house_link)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    await _async_notify_tablet_link(hass, runtime.house_link())
    return True


async def _async_notify_tablet_link(hass: Any, link: dict[str, str]) -> None:
    url = str(link.get("url") or link.get("path") or "").strip()
    if not url:
        return
    message = (
        f"Ouvre ce lien sur l’iPad (Wi‑Fi maison) :\n\n`{url}`\n\n"
        "Puis : Partager → Sur l’écran d’accueil.\n\n"
        "Entités : Paramètres → Appareils & services → HA Home UI → **Configurer**.\n"
        "Lien aussi dans le capteur **Lien tablette**."
    )
    await hass.services.async_call(
        "persistent_notification",
        "create",
        {
            "title": "HA Home UI — lien tablette",
            "message": message,
            "notification_id": _NOTIFY_ID,
        },
        blocking=False,
    )


async def _async_update_listener(hass: Any, entry: Any) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: Any, entry: Any) -> bool:
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        hass.data.pop(DOMAIN, None)
        if hass.services.has_service(DOMAIN, "house_link"):
            hass.services.async_remove(DOMAIN, "house_link")
        if hass.services.has_service("persistent_notification", "dismiss"):
            await hass.services.async_call(
                "persistent_notification",
                "dismiss",
                {"notification_id": _NOTIFY_ID},
                blocking=False,
            )
    return unloaded
