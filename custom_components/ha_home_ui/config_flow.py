"""Config flow for ha_home_ui."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.helpers import selector

from .const import (
    CONF_ALARM_CODE,
    CONF_ALARMS,
    CONF_CAMERAS,
    CONF_CHARGERS,
    CONF_CLIMATE_FANS,
    CONF_CLIMATES,
    CONF_DOORBELLS,
    CONF_GARAGES,
    CONF_GATES,
    CONF_HEAT_ONLY,
    CONF_HOUSE_MODE_ENTITY,
    CONF_HOUSE_NAME,
    CONF_LIGHTS,
    CONF_LOCALE,
    CONF_LOCKS,
    CONF_OUTDOOR_TEMPERATURE,
    CONF_POOL_LIGHTS,
    CONF_POOL_PH,
    CONF_POOL_TEMPERATURE,
    CONF_PUBLIC_HOSTNAMES,
    CONF_SCENES,
    CONF_SHUTTERS,
    CONF_THEME_COLOR,
    DEFAULT_HOUSE_NAME,
    DEFAULT_LOCALE,
    DEFAULT_THEME_COLOR,
    DOMAIN,
    HOUSE_SOUND_SLOTS,
    HOUSE_TV_SLOTS,
)
from .guest_sound import guest_sound_entity_key, guest_sound_name_key
from .guest_tv import (
    guest_tv_atv_key,
    guest_tv_name_key,
    guest_tv_neo_input_key,
    guest_tv_neo_output_key,
)

ENTITY_SELECTOR = selector.EntitySelector
ENTITY_SEL_CFG = selector.EntitySelectorConfig


def _multi(domain: str | list[str]) -> Any:
    return ENTITY_SELECTOR(ENTITY_SEL_CFG(domain=domain, multiple=True))


def _single(domain: str | list[str]) -> Any:
    return ENTITY_SELECTOR(ENTITY_SEL_CFG(domain=domain, multiple=False))


class HaHomeUiConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Initial setup — one entry per home."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None):
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        if user_input is not None:
            return self.async_create_entry(
                title=str(user_input.get(CONF_HOUSE_NAME) or DEFAULT_HOUSE_NAME),
                data={},
                options=user_input,
            )
        schema = vol.Schema(
            {
                vol.Required(CONF_HOUSE_NAME, default=DEFAULT_HOUSE_NAME): str,
                vol.Required(CONF_LOCALE, default=DEFAULT_LOCALE): vol.In({"fr": "Français", "en": "English"}),
                vol.Optional(CONF_THEME_COLOR, default=DEFAULT_THEME_COLOR): str,
                vol.Optional(CONF_CLIMATE_FANS, default=True): bool,
                vol.Optional(CONF_HEAT_ONLY, default=False): bool,
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema)

    @staticmethod
    def async_get_options_flow(config_entry):
        return HaHomeUiOptionsFlow(config_entry)


class HaHomeUiOptionsFlow(config_entries.OptionsFlow):
    """Ordered options: house → climate/lights → access → media → sensors."""

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        self.config_entry = config_entry
        self._data = dict(config_entry.options)

    async def async_step_init(self, user_input: dict[str, Any] | None = None):
        return await self.async_step_house(user_input)

    async def async_step_house(self, user_input: dict[str, Any] | None = None):
        if user_input is not None:
            self._data.update(user_input)
            return await self.async_step_climate()
        opts = self._data
        schema = vol.Schema(
            {
                vol.Required(CONF_HOUSE_NAME, default=opts.get(CONF_HOUSE_NAME, DEFAULT_HOUSE_NAME)): str,
                vol.Required(CONF_LOCALE, default=opts.get(CONF_LOCALE, DEFAULT_LOCALE)): vol.In(
                    {"fr": "Français", "en": "English"}
                ),
                vol.Optional(CONF_THEME_COLOR, default=opts.get(CONF_THEME_COLOR, DEFAULT_THEME_COLOR)): str,
                vol.Optional(CONF_CLIMATE_FANS, default=bool(opts.get(CONF_CLIMATE_FANS, True))): bool,
                vol.Optional(CONF_HEAT_ONLY, default=bool(opts.get(CONF_HEAT_ONLY, False))): bool,
                vol.Optional(CONF_HOUSE_MODE_ENTITY, default=opts.get(CONF_HOUSE_MODE_ENTITY)): vol.Any(
                    None, _single(["input_boolean", "input_select", "switch", "select"])
                ),
                vol.Optional(CONF_PUBLIC_HOSTNAMES, default=opts.get(CONF_PUBLIC_HOSTNAMES, "")): str,
            }
        )
        return self.async_show_form(step_id="house", data_schema=schema)

    async def async_step_climate(self, user_input: dict[str, Any] | None = None):
        if user_input is not None:
            self._data.update(user_input)
            return await self.async_step_access()
        opts = self._data
        schema = vol.Schema(
            {
                vol.Optional(CONF_CLIMATES, default=opts.get(CONF_CLIMATES, [])): _multi("climate"),
                vol.Optional(CONF_LIGHTS, default=opts.get(CONF_LIGHTS, [])): _multi("light"),
                vol.Optional(CONF_SCENES, default=opts.get(CONF_SCENES, [])): _multi("scene"),
                vol.Optional(CONF_POOL_LIGHTS, default=opts.get(CONF_POOL_LIGHTS, [])): _multi("light"),
            }
        )
        return self.async_show_form(step_id="climate", data_schema=schema)

    async def async_step_access(self, user_input: dict[str, Any] | None = None):
        if user_input is not None:
            self._data.update(user_input)
            return await self.async_step_media()
        opts = self._data
        schema = vol.Schema(
            {
                vol.Optional(CONF_LOCKS, default=opts.get(CONF_LOCKS, [])): _multi("lock"),
                vol.Optional(CONF_GATES, default=opts.get(CONF_GATES, [])): _multi(["cover", "switch"]),
                vol.Optional(CONF_GARAGES, default=opts.get(CONF_GARAGES, [])): _multi(["cover", "switch"]),
                vol.Optional(CONF_SHUTTERS, default=opts.get(CONF_SHUTTERS, [])): _multi("cover"),
                vol.Optional(CONF_ALARMS, default=opts.get(CONF_ALARMS, [])): _multi("alarm_control_panel"),
                vol.Optional(CONF_ALARM_CODE, default=opts.get(CONF_ALARM_CODE, "")): str,
                vol.Optional(CONF_DOORBELLS, default=opts.get(CONF_DOORBELLS, [])): _multi(
                    ["binary_sensor", "sensor", "switch"]
                ),
                vol.Optional(CONF_CAMERAS, default=opts.get(CONF_CAMERAS, [])): _multi("camera"),
                vol.Optional(CONF_CHARGERS, default=opts.get(CONF_CHARGERS, [])): _multi(
                    ["sensor", "binary_sensor", "switch"]
                ),
            }
        )
        return self.async_show_form(step_id="access", data_schema=schema)

    async def async_step_media(self, user_input: dict[str, Any] | None = None):
        if user_input is not None:
            self._data.update(user_input)
            return await self.async_step_sensors()
        opts = self._data
        fields: dict[Any, Any] = {}
        for slot in range(1, HOUSE_TV_SLOTS + 1):
            fields[vol.Optional(guest_tv_name_key(slot), default=opts.get(guest_tv_name_key(slot), "")) ] = str
            fields[vol.Optional(guest_tv_atv_key(slot), default=opts.get(guest_tv_atv_key(slot)))] = vol.Any(
                None, _single("media_player")
            )
            fields[vol.Optional(guest_tv_neo_output_key(slot), default=opts.get(guest_tv_neo_output_key(slot)))] = vol.Any(
                None, _single("media_player")
            )
            fields[vol.Optional(guest_tv_neo_input_key(slot), default=opts.get(guest_tv_neo_input_key(slot)))] = vol.Any(
                None, _single(["media_player", "input_select", "select"])
            )
        for slot in range(1, HOUSE_SOUND_SLOTS + 1):
            fields[vol.Optional(guest_sound_name_key(slot), default=opts.get(guest_sound_name_key(slot), "")) ] = str
            fields[vol.Optional(guest_sound_entity_key(slot), default=opts.get(guest_sound_entity_key(slot)))] = vol.Any(
                None, _single("media_player")
            )
        return self.async_show_form(step_id="media", data_schema=vol.Schema(fields))

    async def async_step_sensors(self, user_input: dict[str, Any] | None = None):
        if user_input is not None:
            self._data.update(user_input)
            cleaned = {key: value for key, value in self._data.items() if value not in (None, "")}
            return self.async_create_entry(title="", data=cleaned)
        opts = self._data
        schema = vol.Schema(
            {
                vol.Optional(CONF_OUTDOOR_TEMPERATURE, default=opts.get(CONF_OUTDOOR_TEMPERATURE)): vol.Any(
                    None, _single("sensor")
                ),
                vol.Optional(CONF_POOL_TEMPERATURE, default=opts.get(CONF_POOL_TEMPERATURE)): vol.Any(
                    None, _single("sensor")
                ),
                vol.Optional(CONF_POOL_PH, default=opts.get(CONF_POOL_PH)): vol.Any(None, _single("sensor")),
            }
        )
        return self.async_show_form(step_id="sensors", data_schema=schema)
