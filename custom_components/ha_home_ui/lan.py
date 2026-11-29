"""LAN helpers for the wall tablet."""

from __future__ import annotations

import ipaddress


def ip_is_lan(raw: str | None) -> bool:
    """True for loopback / private / link-local client addresses."""
    text = str(raw or "").strip()
    if not text:
        return False
    if text.startswith("::ffff:"):
        text = text[7:]
    try:
        addr = ipaddress.ip_address(text)
    except ValueError:
        return False
    return bool(addr.is_private or addr.is_loopback or addr.is_link_local)
