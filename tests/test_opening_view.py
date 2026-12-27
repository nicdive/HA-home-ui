from custom_components.ha_home_ui.opening_view import (
    infer_opening_type,
    is_shutter_opening,
    opening_cover_kind,
    opening_image,
    pair_openings_with_shutters,
    parse_opening_state,
)


def test_infer_types_from_names():
    assert infer_opening_type(name="Baie salon") == "baie_vitree"
    assert infer_opening_type(name="Porte d'entrée") == "porte_entree"
    assert infer_opening_type(kind="gate") == "portail_coulissant"
    assert infer_opening_type(device_class="window") == "fenetre_simple"
    assert infer_opening_type(opening_type="garage_sectionnelle") == "garage_sectionnelle"


def test_parse_binary_and_combined_states():
    assert parse_opening_state("on") == (True, None)
    assert parse_opening_state("off") == (False, None)
    assert parse_opening_state("ouverte_volets_fermes") == (True, False)
    assert parse_opening_state("playing", {"is_open": True, "shutter_open": True}) == (True, True)


def test_images_follow_contact_and_shutters():
    assert opening_image("baie_vitree", False, True) == "baie_fermee_volets_ouverts.svg"
    assert opening_image("baie_vitree", True, False) == "baie_ouverte_volets_fermes.svg"
    assert opening_image("porte_entree", True, None) == "porte_entree_ouverte.svg"


def test_only_gate_and_garage_covers_are_commandable():
    assert opening_cover_kind("cover.portail", kind="gate") == "gate"
    assert opening_cover_kind("cover.garage", name="Garage") == "garage"
    assert opening_cover_kind("switch.portail_impulsion", name="Portail") == "gate"
    assert opening_cover_kind("binary_sensor.portail", name="Portail") is None
    assert opening_cover_kind("cover.volet_salon", name="Volet salon") is None
    assert opening_cover_kind("cover.baie", kind="opening", name="Baie salon") is None


def test_pair_baie_with_named_shutter():
    assert is_shutter_opening("cover.volet_sud", name="Volet Sud")
    assert not is_shutter_opening("binary_sensor.baie_sud", name="Baie vitrée Sud")
    tiles = pair_openings_with_shutters(
        [
            {
                "entity_id": "binary_sensor.baie_sud",
                "name": "Baie vitrée Sud",
                "area": "Suite parentale",
                "opening_type": "baie_vitree",
                "open": False,
                "shutter_open": None,
                "is_shutter": False,
            },
            {
                "entity_id": "cover.volet_sud",
                "name": "Volet Sud",
                "area": "Suite parentale",
                "opening_type": "fenetre_simple",
                "open": False,
                "is_shutter": True,
            },
        ]
    )
    assert len(tiles) == 1
    assert tiles[0]["name"] == "Baie vitrée Sud"
    assert tiles[0]["shutter_open"] is False
    assert tiles[0]["image"] == "baie_fermee_volets_fermes.svg"
    assert tiles[0]["label"] == "Baie fermée · Volets fermés"


def test_pair_does_not_cross_unrelated_rooms():
    tiles = pair_openings_with_shutters(
        [
            {
                "entity_id": "binary_sensor.baie_sud",
                "name": "Baie vitrée Sud",
                "area": "Suite parentale",
                "opening_type": "baie_vitree",
                "open": False,
                "shutter_open": None,
                "is_shutter": False,
            },
            {
                "entity_id": "cover.volet_salon",
                "name": "Volet salon",
                "area": "Salon",
                "opening_type": "fenetre_simple",
                "open": True,
                "is_shutter": True,
            },
        ]
    )
    assert len(tiles) == 1
    assert tiles[0]["shutter_open"] is None
    assert tiles[0].get("shutter_entity_id") is None
