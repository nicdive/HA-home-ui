"""HA Home UI — wall-tablet Maison interface for a personal home."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse
from homeassistant.helpers import config_validation as cv

from .const import DOMAIN, PLATFORMS, STORAGE_VERSION
from .coordinator import HomeUiRuntime, store_key

_LOGGER = logging.getLogger(__name__)
_NOTIFY_ID = f"{DOMAIN}_tablet_link"

SERVICE_HOUSE_LINK_SCHEMA = vol.Schema(
    {
        vol.Optional("rotate", default=False): cv.boolean,
    }
)


async def async_setup(hass: Any, config: dict[str, Any]) -> bool:
    return True


async def async_setup_entry(hass: HomeAssistant, entry: Any) -> bool:
    from homeassistant.helpers.storage import Store

    from .http import async_setup_http

    store = Store(hass, STORAGE_VERSION, store_key(entry.entry_id), private=True)
    runtime = HomeUiRuntime(hass, entry, store)
    await runtime.async_load()
    hass.data[DOMAIN] = runtime
    async_setup_http(hass)

    async def _handle_house_link(call: ServiceCall) -> ServiceResponse:
        rotate = bool(call.data.get("rotate"))
        await runtime.async_ensure_house_token(rotate=rotate)
        link = runtime.house_link()
        url = str(link.get("url") or link.get("path") or "")
        _LOGGER.warning("HA Home UI tablet link: %s", url)
        hass.bus.async_fire(f"{DOMAIN}_house_link", link)
        await _async_notify_tablet_link(hass, link)
        # Dev Tools → Services shows this JSON response when "Return response" is on.
        return {
            "url": url,
            "path": str(link.get("path") or ""),
            "token": str(link.get("token") or ""),
            "urls": list(link.get("urls") or []),
            "guest": str(link.get("guest") or ""),
            "hint": (
                "Copie le champ url et ouvre-le sur l’iPad (Wi‑Fi maison). "
                "Aussi : notification HA + capteurs Lien/Chemin/Token tablette."
            ),
        }

    hass.services.async_register(
        DOMAIN,
        "house_link",
        _handle_house_link,
        schema=SERVICE_HOUSE_LINK_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    await _async_notify_tablet_link(hass, runtime.house_link())
    return True


async def _async_notify_tablet_link(hass: HomeAssistant, link: dict[str, Any]) -> None:
    url = str(link.get("url") or link.get("path") or "").strip()
    token = str(link.get("token") or "").strip()
    path = str(link.get("path") or "").strip()
    if not url and not path:
        return
    extras = ""
    urls = [str(item) for item in (link.get("urls") or []) if str(item).strip()]
    if len(urls) > 1:
        extras = "\n\nAutres bases possibles :\n" + "\n".join(f"- `{item}`" for item in urls[1:4])
    message = (
        f"**Lien tablette Maison**\n\n"
        f"`{url or path}`\n\n"
        f"Token : `{token}`\n"
        f"Chemin : `{path}`\n"
        f"{extras}\n\n"
        "Sur l’iPad (même Wi‑Fi) : ouvrir ce lien → Partager → Sur l’écran d’accueil.\n\n"
        "Aussi disponible : capteur **Lien tablette** "
        "(Paramètres → Appareils & services → HA Home UI)."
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


async def _async_update_listener(hass: HomeAssistant, entry: Any) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: Any) -> bool:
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
