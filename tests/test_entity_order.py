from custom_components.ha_home_ui.entity_order import (
    apply_order,
    lights_order_ids,
    openings_order_ids,
    parse_order,
)


def test_parse_order_accepts_lines_and_commas():
    assert parse_order("light.salon\nlight.cuisine, light.bureau") == [
        "light.salon",
        "light.cuisine",
        "light.bureau",
    ]


def test_apply_order_keeps_unknown_ids_after_ranked_ones():
    assert apply_order(
        ["light.bureau", "light.salon", "light.cuisine"],
        ["light.cuisine", "light.salon"],
    ) == ["light.cuisine", "light.salon", "light.bureau"]


def test_saved_order_overrides_picker_order():
    options = {
        "lights": ["light.salon", "light.cuisine"],
        "lights_order": "light.cuisine\nlight.salon",
        "openings": ["binary_sensor.baie"],
        "gates": ["cover.portail"],
        "openings_order": "cover.portail\nbinary_sensor.baie",
    }
    assert lights_order_ids(options) == ["light.cuisine", "light.salon"]
    assert openings_order_ids(options) == ["cover.portail", "binary_sensor.baie"]
