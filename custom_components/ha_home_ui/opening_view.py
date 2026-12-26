"""Map HA contact / cover states onto the Maison openings tiles."""

from __future__ import annotations

from typing import Any, Mapping

TYPE_BAIE = "baie_vitree"
TYPE_FENETRE_SIMPLE = "fenetre_simple"
TYPE_FENETRE_SIMPLE_VOLETS = "fenetre_simple_volets"
TYPE_FENETRE_DOUBLE = "fenetre_double"
TYPE_FENETRE_DOUBLE_VOLETS = "fenetre_double_volets"
TYPE_PORTE_FENETRE_3 = "porte_fenetre_3_battants"
TYPE_PORTE = "porte"
TYPE_PORTE_ENTREE = "porte_entree"
TYPE_PORTAIL = "portail_coulissant"
TYPE_GARAGE = "garage_sectionnelle"
TYPE_PISCINE = "piscine_volet"

KNOWN_TYPES = frozenset(
    {
        TYPE_BAIE,
        TYPE_FENETRE_SIMPLE,
        TYPE_FENETRE_SIMPLE_VOLETS,
        TYPE_FENETRE_DOUBLE,
        TYPE_FENETRE_DOUBLE_VOLETS,
        TYPE_PORTE_FENETRE_3,
        TYPE_PORTE,
        TYPE_PORTE_ENTREE,
        TYPE_PORTAIL,
        TYPE_GARAGE,
        TYPE_PISCINE,
    }
)

TYPES_WITH_SHUTTERS = frozenset(
    {
        TYPE_BAIE,
        TYPE_FENETRE_SIMPLE_VOLETS,
        TYPE_FENETRE_DOUBLE_VOLETS,
        TYPE_PORTE_FENETRE_3,
    }
)

_COMBINED = {
    "fermee_volets_ouverts": (False, True),
    "fermee_volets_fermés": (False, False),
    "fermee_volets_fermes": (False, False),
    "ouverte_volets_ouverts": (True, True),
    "ouverte_volets_fermes": (True, False),
    "fermee_volet_ouvert": (False, True),
    "fermee_volet_ferme": (False, False),
    "ouverte_volet_ouvert": (True, True),
    "ouverte_volet_ferme": (True, False),
}

_OPEN = frozenset({"on", "open", "opening", "opened", "unlocked", "true", "1", "ouvert", "ouverte"})
_CLOSED = frozenset(
    {"off", "closed", "closing", "locked", "false", "0", "ferme", "fermee", "fermé", "fermée"}
)


def _fold(value: Any) -> str:
    return str(value or "").strip().casefold().replace("é", "e").replace("è", "e")


def infer_opening_type(
    *,
    name: str | None = None,
    entity_id: str | None = None,
    device_class: str | None = None,
    opening_type: str | None = None,
    kind: str | None = None,
) -> str:
    raw_type = str(opening_type or "").strip()
    if raw_type in KNOWN_TYPES:
        return raw_type
    if kind == "gate":
        return TYPE_PORTAIL
    if kind == "garage":
        return TYPE_GARAGE
    label = _fold(f"{entity_id or ''} {name or ''}")
    klass = _fold(device_class)
    if "piscine" in label or "volet piscine" in label:
        return TYPE_PISCINE
    if "portail" in label or klass == "gate":
        return TYPE_PORTAIL
    if "garage" in label or klass in {"garage", "garage_door"}:
        return TYPE_GARAGE
    if "baie" in label:
        return TYPE_BAIE
    if "porte-fenetre" in label or "porte fenetre" in label or "3 battant" in label:
        return TYPE_PORTE_FENETRE_3
    if "fenetre double" in label or "double battant" in label:
        return TYPE_FENETRE_DOUBLE
    if "volet" in label and "fenetre" in label:
        return TYPE_FENETRE_SIMPLE_VOLETS
    if "fenetre" in label or klass == "window":
        return TYPE_FENETRE_SIMPLE
    if "entree" in label or "entrée" in str(name or "").casefold():
        return TYPE_PORTE_ENTREE
    if "porte" in label or klass == "door":
        return TYPE_PORTE
    if klass == "opening":
        return TYPE_FENETRE_SIMPLE
    return TYPE_PORTE if klass == "door" else TYPE_FENETRE_SIMPLE


def parse_opening_state(
    state: Any,
    attributes: Mapping[str, Any] | None = None,
) -> tuple[bool | None, bool | None]:
    """Return (is_open, shutter_open). shutter_open is None when unknown."""
    attrs = attributes or {}
    shutter: bool | None = None
    if "shutter_open" in attrs and attrs.get("shutter_open") is not None:
        shutter = bool(attrs.get("shutter_open"))
    if "is_open" in attrs and attrs.get("is_open") is not None:
        return bool(attrs.get("is_open")), shutter

    raw = _fold(state).replace(" ", "_")
    if raw in _COMBINED:
        opened, shut = _COMBINED[raw]
        return opened, shutter if shutter is not None else shut
    if raw in _OPEN:
        return True, shutter
    if raw in _CLOSED:
        return False, shutter
    try:
        number = float(str(state).replace(",", "."))
    except (TypeError, ValueError):
        return None, shutter
    return number > 0.5, shutter


def opening_cover_kind(
    entity_id: str,
    *,
    kind: str | None = None,
    name: str | None = None,
    device_class: str | None = None,
    opening_type: str | None = None,
) -> str | None:
    """Return gate/garage when this entity can be commanded from Maison."""
    domain = entity_id.split(".", 1)[0] if "." in entity_id else ""
    if domain not in {"cover", "switch"}:
        return None
    if kind == "gate":
        return "gate"
    if kind == "garage":
        return "garage"
    inferred = infer_opening_type(
        name=name,
        entity_id=entity_id,
        device_class=device_class,
        opening_type=opening_type,
        kind=kind,
    )
    if inferred == TYPE_PORTAIL:
        return "gate"
    if inferred == TYPE_GARAGE:
        return "garage"
    return None


def opening_image(opening_type: str, is_open: bool | None, shutter_open: bool | None) -> str:
    opened = bool(is_open)
    shutters = opening_type in TYPES_WITH_SHUTTERS
    shutter = True if shutter_open is None else bool(shutter_open)
    if opening_type == TYPE_BAIE:
        if opened and shutter:
            return "baie_ouverte_volets_ouverts.svg"
        if opened:
            return "baie_ouverte_volets_fermes.svg"
        if shutter:
            return "baie_fermee_volets_ouverts.svg"
        return "baie_fermee_volets_fermes.svg"
    if opening_type == TYPE_FENETRE_SIMPLE_VOLETS or (
        opening_type == TYPE_FENETRE_SIMPLE and shutters
    ):
        prefix = "fenetre_simple"
        leaf = "ouverte" if opened else "fermee"
        volets = "ouverts" if shutter else "fermes"
        return f"{prefix}_{leaf}_volets_{volets}.svg"
    if opening_type == TYPE_FENETRE_DOUBLE_VOLETS:
        leaf = "ouverte" if opened else "fermee"
        volets = "ouverts" if shutter else "fermes"
        return f"fenetre_double_{leaf}_volets_{volets}.svg"
    if opening_type == TYPE_PORTE_FENETRE_3:
        leaf = "ouverte" if opened else "fermee"
        volet = "ouvert" if shutter else "ferme"
        return f"porte_fenetre_3_{leaf}_volet_{volet}.svg"
    if opening_type == TYPE_FENETRE_DOUBLE:
        return "fenetre_double_ouverte.svg" if opened else "fenetre_double_fermee.svg"
    if opening_type == TYPE_FENETRE_SIMPLE:
        return "fenetre_simple_ouverte.svg" if opened else "fenetre_simple_fermee.svg"
    if opening_type == TYPE_PORTE_ENTREE:
        return "porte_entree_ouverte.svg" if opened else "porte_entree_fermee.svg"
    if opening_type == TYPE_PORTE:
        return "porte_simple_ouverte.svg" if opened else "porte_simple_fermee.svg"
    if opening_type == TYPE_PORTAIL:
        return "portail_coulissant_ouvert.svg" if opened else "portail_coulissant_ferme.svg"
    if opening_type == TYPE_GARAGE:
        return "garage_sectionnelle_ouvert.svg" if opened else "garage_sectionnelle_ferme.svg"
    if opening_type == TYPE_PISCINE:
        return "piscine_ouverte.svg" if opened else "piscine_fermee.svg"
    return "fenetre_simple_ouverte.svg" if opened else "fenetre_simple_fermee.svg"


def opening_label(opening_type: str, is_open: bool | None, shutter_open: bool | None, *, locale: str = "fr") -> str:
    english = str(locale).startswith("en")
    if is_open is None:
        return "Unknown" if english else "État inconnu"
    nouns = {
        TYPE_BAIE: ("Bay", "Baie"),
        TYPE_FENETRE_SIMPLE: ("Window", "Fenêtre"),
        TYPE_FENETRE_SIMPLE_VOLETS: ("Window", "Fenêtre"),
        TYPE_FENETRE_DOUBLE: ("Window", "Fenêtre"),
        TYPE_FENETRE_DOUBLE_VOLETS: ("Window", "Fenêtre"),
        TYPE_PORTE_FENETRE_3: ("French door", "Porte-fenêtre"),
        TYPE_PORTE: ("Door", "Porte"),
        TYPE_PORTE_ENTREE: ("Door", "Porte"),
        TYPE_PORTAIL: ("Gate", "Portail"),
        TYPE_GARAGE: ("Garage", "Garage"),
        TYPE_PISCINE: ("Cover", "Volet"),
    }
    noun = nouns.get(opening_type, ("Opening", "Ouverture"))[0 if english else 1]
    if english:
        base = f"{noun} open" if is_open else f"{noun} closed"
        if opening_type in TYPES_WITH_SHUTTERS and shutter_open is not None:
            base += " · shutters open" if shutter_open else " · shutters closed"
        return base
    feminine = opening_type not in {TYPE_PORTAIL, TYPE_GARAGE, TYPE_PISCINE}
    if is_open:
        base = f"{noun} ouverte" if feminine else f"{noun} ouvert"
    else:
        base = f"{noun} fermée" if feminine else f"{noun} fermé"
    if opening_type in TYPES_WITH_SHUTTERS and shutter_open is not None:
        if opening_type == TYPE_PORTE_FENETRE_3:
            base += " · Volet ouvert" if shutter_open else " · Volet fermé"
        else:
            base += " · Volets ouverts" if shutter_open else " · Volets fermés"
    return base
