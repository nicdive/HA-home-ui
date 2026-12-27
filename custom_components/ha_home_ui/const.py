"""Constants for ha_home_ui."""
from __future__ import annotations

from typing import Final

DOMAIN: Final = "ha_home_ui"
STORAGE_VERSION: Final = 1
STORAGE_KEY: Final = f"{DOMAIN}.runtime"
PLATFORMS: Final = ["sensor"]

CONF_HOUSE_NAME: Final = "house_name"
CONF_LOCALE: Final = "locale"
CONF_THEME_COLOR: Final = "theme_color"
CONF_HOUSE_MODE_ENTITY: Final = "house_mode_entity"
CONF_OUTDOOR_TEMPERATURE: Final = "outdoor_temperature"
CONF_POOL_TEMPERATURE: Final = "pool_temperature"
CONF_POOL_PH: Final = "pool_ph"
CONF_ALARM_CODE: Final = "alarm_code"
CONF_CLIMATE_FANS: Final = "climate_fans"
CONF_HEAT_ONLY: Final = "heat_only"
CONF_LIGHTS_DIMMABLE: Final = "lights_dimmable"
CONF_ALLOWED_ENTITIES: Final = "allowed_entities"
CONF_PUBLIC_HOSTNAMES: Final = "public_hostnames"

CONF_CLIMATES: Final = "climates"
CONF_LIGHTS: Final = "lights"
CONF_SCENES: Final = "scenes"
CONF_LOCKS: Final = "locks"
CONF_GATES: Final = "gates"
CONF_GARAGES: Final = "garages"
CONF_SHUTTERS: Final = "shutters"
CONF_ALARMS: Final = "alarms"
CONF_DOORBELLS: Final = "doorbells"
CONF_CAMERAS: Final = "cameras"
CONF_POOL_LIGHTS: Final = "pool_lights"
CONF_CHARGERS: Final = "chargers"
CONF_OPENINGS: Final = "openings"
CONF_OPENINGS_ORDER: Final = "openings_order"
CONF_LIGHTS_ORDER: Final = "lights_order"

DEFAULT_HOUSE_NAME: Final = "Maison"
DEFAULT_LOCALE: Final = "fr"
DEFAULT_THEME_COLOR: Final = "#F1EBE2"
TOKEN_MIN_LENGTH: Final = 16

HOUSE_TV_SLOTS: Final = 4
HOUSE_SOUND_SLOTS: Final = 6
