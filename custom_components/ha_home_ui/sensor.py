"""Sensors exposing the wall-tablet link."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN

EVENT_LINK = f"{DOMAIN}_house_link"


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    runtime = hass.data[DOMAIN]
    async_add_entities(
        [
            HouseTabletUrlSensor(runtime, entry),
            HouseTabletPathSensor(runtime, entry),
            HouseTabletTokenSensor(runtime, entry),
        ]
    )


class _HouseLinkSensor(SensorEntity):
    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, runtime: Any, entry: ConfigEntry, *, key: str, name: str) -> None:
        self._runtime = runtime
        self._entry = entry
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_name = name
        self._attr_translation_key = key

    async def async_added_to_hass(self) -> None:
        @callback
        def _on_link(_event: Any) -> None:
            self.async_write_ha_state()

        self.async_on_remove(self.hass.bus.async_listen(EVENT_LINK, _on_link))
        # Publish initial state immediately after setup.
        self.async_write_ha_state()

    @property
    def device_info(self) -> dict[str, Any]:
        return {
            "identifiers": {(DOMAIN, self._entry.entry_id)},
            "name": self._runtime.house_name(),
            "manufacturer": "HA Home UI",
            "model": "Wall tablet",
        }

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        link = self._runtime.house_link()
        return {
            "url": link.get("url"),
            "path": link.get("path"),
            "token": link.get("token"),
            "urls": link.get("urls") or [],
        }


class HouseTabletUrlSensor(_HouseLinkSensor):
    """Full LAN URL for the Maison wall tablet."""

    def __init__(self, runtime: Any, entry: ConfigEntry) -> None:
        super().__init__(runtime, entry, key="tablet_url", name="Lien tablette")
        self._attr_icon = "mdi:tablet-dashboard"

    @property
    def native_value(self) -> str:
        link = self._runtime.house_link()
        return str(link.get("url") or link.get("path") or "")


class HouseTabletPathSensor(_HouseLinkSensor):
    """Path-only link."""

    def __init__(self, runtime: Any, entry: ConfigEntry) -> None:
        super().__init__(runtime, entry, key="tablet_path", name="Chemin tablette")
        self._attr_icon = "mdi:link-variant"

    @property
    def native_value(self) -> str:
        return str(self._runtime.house_link().get("path") or "")


class HouseTabletTokenSensor(_HouseLinkSensor):
    """Raw tablet token (for building the URL manually)."""

    def __init__(self, runtime: Any, entry: ConfigEntry) -> None:
        super().__init__(runtime, entry, key="tablet_token", name="Token tablette")
        self._attr_icon = "mdi:key-variant"

    @property
    def native_value(self) -> str:
        return str(self._runtime.house_link().get("token") or "")
