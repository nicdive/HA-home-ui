"""Config flow for ha_home_ui."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    BooleanSelector,
    EntitySelector,
    EntitySelectorConfig,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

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

_TEXT = TextSelector(TextSelectorConfig(type=TextSelectorType.TEXT))
_BOOL = BooleanSelector()
_LOCALE = SelectSelector(
    SelectSelectorConfig(
        options=[
            {"label": "Français", "value": "fr"},
            {"label": "English", "value": "en"},
        ],
        mode=SelectSelectorMode.DROPDOWN,
    )
)


def _multi(domain: str | list[str]) -> EntitySelector:
    return EntitySelector(EntitySelectorConfig(domain=domain, multiple=True))


def _optional_entity_field(
    key: str,
    defaults: Mapping[str, Any],
    domains: str | list[str],
) -> dict[Any, Any]:
    selector = EntitySelector(EntitySelectorConfig(domain=domains, multiple=False))
    current = defaults.get(key)
    if current:
        return {vol.Optional(key, default=current): selector}
    return {vol.Optional(key): selector}


def _optional_multi_field(
    key: str,
    defaults: Mapping[str, Any],
    domains: str | list[str],
) -> dict[Any, Any]:
    current = defaults.get(key) or []
    return {vol.Optional(key, default=list(current)): _multi(domains)}


def _clean_options(data: Mapping[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in data.items() if value not in (None, "")}


def basics_schema(opts: Mapping[str, Any]) -> vol.Schema:
    """House name / locale / theme only."""
    return vol.Schema(
        {
            vol.Required(
                CONF_HOUSE_NAME,
                default=str(opts.get(CONF_HOUSE_NAME) or DEFAULT_HOUSE_NAME),
            ): _TEXT,
            vol.Required(
                CONF_LOCALE,
                default=str(opts.get(CONF_LOCALE) or DEFAULT_LOCALE),
            ): _LOCALE,
            vol.Optional(
                CONF_THEME_COLOR,
                default=str(opts.get(CONF_THEME_COLOR) or DEFAULT_THEME_COLOR),
            ): _TEXT,
            vol.Optional(
                CONF_CLIMATE_FANS,
                default=bool(opts.get(CONF_CLIMATE_FANS, True)),
            ): _BOOL,
            vol.Optional(
                CONF_HEAT_ONLY,
                default=bool(opts.get(CONF_HEAT_ONLY, False)),
            ): _BOOL,
        }
    )


def entities_schema(opts: Mapping[str, Any]) -> vol.Schema:
    """All day-to-day entity pickers on one screen (visible immediately)."""
    fields: dict[Any, Any] = {}
    fields.update(
        _optional_entity_field(
            CONF_HOUSE_MODE_ENTITY,
            opts,
            ["input_boolean", "input_select", "switch", "select"],
        )
    )
    fields.update(_optional_multi_field(CONF_CLIMATES, opts, "climate"))
    fields.update(_optional_multi_field(CONF_LIGHTS, opts, "light"))
    fields.update(_optional_multi_field(CONF_SCENES, opts, "scene"))
    fields.update(_optional_multi_field(CONF_POOL_LIGHTS, opts, "light"))
    fields.update(_optional_multi_field(CONF_LOCKS, opts, "lock"))
    fields.update(_optional_multi_field(CONF_GATES, opts, ["cover", "switch"]))
    fields.update(_optional_multi_field(CONF_GARAGES, opts, ["cover", "switch"]))
    fields.update(_optional_multi_field(CONF_SHUTTERS, opts, "cover"))
    fields.update(_optional_multi_field(CONF_ALARMS, opts, "alarm_control_panel"))
    fields[
        vol.Optional(CONF_ALARM_CODE, default=str(opts.get(CONF_ALARM_CODE) or ""))
    ] = _TEXT
    fields.update(
        _optional_multi_field(
            CONF_DOORBELLS, opts, ["binary_sensor", "sensor", "switch"]
        )
    )
    fields.update(_optional_multi_field(CONF_CAMERAS, opts, "camera"))
    fields.update(
        _optional_multi_field(
            CONF_CHARGERS, opts, ["sensor", "binary_sensor", "switch"]
        )
    )
    fields.update(_optional_entity_field(CONF_OUTDOOR_TEMPERATURE, opts, "sensor"))
    fields.update(_optional_entity_field(CONF_POOL_TEMPERATURE, opts, "sensor"))
    fields.update(_optional_entity_field(CONF_POOL_PH, opts, "sensor"))
    fields[
        vol.Optional(
            CONF_PUBLIC_HOSTNAMES,
            default=str(opts.get(CONF_PUBLIC_HOSTNAMES) or ""),
        )
    ] = _TEXT
    return vol.Schema(fields)


def media_schema(opts: Mapping[str, Any]) -> vol.Schema:
    fields: dict[Any, Any] = {}
    for slot in range(1, HOUSE_TV_SLOTS + 1):
        name_key = guest_tv_name_key(slot)
        fields[vol.Optional(name_key, default=str(opts.get(name_key) or ""))] = _TEXT
        fields.update(_optional_entity_field(guest_tv_atv_key(slot), opts, "media_player"))
        fields.update(
            _optional_entity_field(guest_tv_neo_output_key(slot), opts, "media_player")
        )
        fields.update(
            _optional_entity_field(
                guest_tv_neo_input_key(slot),
                opts,
                ["media_player", "input_select", "select"],
            )
        )
    for slot in range(1, HOUSE_SOUND_SLOTS + 1):
        name_key = guest_sound_name_key(slot)
        fields[vol.Optional(name_key, default=str(opts.get(name_key) or ""))] = _TEXT
        fields.update(
            _optional_entity_field(guest_sound_entity_key(slot), opts, "media_player")
        )
    return vol.Schema(fields)


def configure_schema(opts: Mapping[str, Any]) -> vol.Schema:
    """Single Configure screen: basics + entity pickers."""
    fields: dict[Any, Any] = {}
    fields.update(basics_schema(opts).schema)
    fields.update(entities_schema(opts).schema)
    return vol.Schema(fields)


class HaHomeUiConfigFlow(ConfigFlow, domain=DOMAIN):
    """Initial setup — basics, then entities, then TV/sound."""

    VERSION = 1

    def __init__(self) -> None:
        self._data: dict[str, Any] = {}

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        if user_input is not None:
            self._data.update(user_input)
            return await self.async_step_entities()
        return self.async_show_form(
            step_id="user",
            data_schema=basics_schema(self._data),
        )

    async def async_step_entities(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            self._data.update(user_input)
            return await self.async_step_media()
        return self.async_show_form(
            step_id="entities",
            data_schema=entities_schema(self._data),
        )

    async def async_step_media(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            self._data.update(user_input)
            cleaned = _clean_options(self._data)
            title = str(cleaned.get(CONF_HOUSE_NAME) or DEFAULT_HOUSE_NAME)
            return self.async_create_entry(title=title, data={}, options=cleaned)
        return self.async_show_form(
            step_id="media",
            data_schema=media_schema(self._data),
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> HaHomeUiOptionsFlow:
        return HaHomeUiOptionsFlow()


class HaHomeUiOptionsFlow(OptionsFlow):
    """Configure button: entities visible on the first screen, then TV/sound."""

    def __init__(self) -> None:
        self._data: dict[str, Any] = {}
        self._loaded = False

    def _opts(self) -> dict[str, Any]:
        if not self._loaded:
            self._data = dict(self.config_entry.options)
            self._loaded = True
        return self._data

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """First Configure screen — house settings + all entity multi-pickers."""
        self._opts()
        if user_input is not None:
            self._data.update(user_input)
            return await self.async_step_media()
        return self.async_show_form(
            step_id="init",
            data_schema=configure_schema(self._data),
        )

    async def async_step_media(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        self._opts()
        if user_input is not None:
            self._data.update(user_input)
            return self.async_create_entry(title="", data=_clean_options(self._data))
        return self.async_show_form(
            step_id="media",
            data_schema=media_schema(self._data),
        )
