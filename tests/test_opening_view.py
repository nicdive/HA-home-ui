from custom_components.ha_home_ui.opening_view import (
    infer_opening_type,
    opening_image,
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
