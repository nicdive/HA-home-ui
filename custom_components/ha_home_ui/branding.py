"""Brand payload for the Maison wall tablet."""

from __future__ import annotations

from typing import Any, Mapping

from .const import (
    CONF_CLIMATE_FANS,
    CONF_HEAT_ONLY,
    CONF_HOUSE_NAME,
    CONF_LIGHTS_DIMMABLE,
    CONF_LOCALE,
    CONF_THEME_COLOR,
    DEFAULT_HOUSE_NAME,
    DEFAULT_LOCALE,
    DEFAULT_THEME_COLOR,
    DOMAIN,
)


def _flag(value: object, *, default: bool) -> bool:
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    return str(value).strip().casefold() in {"1", "true", "yes", "on"}


def brand_from_options(options: Mapping[str, Any] | None) -> dict[str, str]:
    options = options or {}
    name = str(options.get(CONF_HOUSE_NAME) or DEFAULT_HOUSE_NAME).strip() or DEFAULT_HOUSE_NAME
    locale = str(options.get(CONF_LOCALE) or DEFAULT_LOCALE).strip().casefold()
    locale = "en" if locale.startswith("en") else "fr"
    theme_color = (
        str(options.get(CONF_THEME_COLOR) or DEFAULT_THEME_COLOR).strip()
        or DEFAULT_THEME_COLOR
    )
    fans = _flag(options.get(CONF_CLIMATE_FANS), default=True)
    heat_only = _flag(options.get(CONF_HEAT_ONLY), default=False)
    lights_dimmable = _flag(options.get(CONF_LIGHTS_DIMMABLE), default=True)
    return {
        "id": "home",
        "name": name,
        "tagline": "",
        "place": name,
        "logo": f"/{DOMAIN}/static/logo.png",
        "banner": f"/{DOMAIN}/static/logo-banner.png",
        "theme_color": theme_color,
        "locale": locale,
        "climate_fans": "1" if fans else "0",
        "climate_heat_only": "1" if heat_only else "0",
        "lights_dimmable": "1" if lights_dimmable else "0",
    }


def brand_climate_fans(brand: Mapping[str, Any] | None) -> bool:
    return str((brand or {}).get("climate_fans") or "1") not in {"0", "false", "no"}


def brand_heat_only(brand: Mapping[str, Any] | None) -> bool:
    return str((brand or {}).get("climate_heat_only") or "0") in {"1", "true", "yes"}


def safe_manifest_start(raw: str, *, token: str) -> str:
    start = str(raw or "").strip().split("#", 1)[0]
    token = str(token or "").strip()
    if (
        start.startswith("/")
        and not start.startswith("//")
        and "://" not in start
        and "\\" not in start
        and "\n" not in start
        and "\r" not in start
    ):
        path = start.split("?", 1)[0].rstrip("/") or "/"
        parts = [p for p in path.split("/") if p]
        if token and len(parts) >= 2 and parts[-2] == "house" and parts[-1] == token:
            return path
        if not token:
            return path
    if token:
        return f"/{DOMAIN}/house/{token}"
    return f"/{DOMAIN}/static/"
