from custom_components.ha_home_ui.branding import brand_from_options, safe_manifest_start
from custom_components.ha_home_ui.entity_kinds import (
    KIND_LIGHT,
    KIND_POOL_LIGHT,
    KIND_SPEAKER,
    KIND_TV,
    classify_entity,
)
from custom_components.ha_home_ui.lan import ip_is_lan


def test_classify_media_and_pool_light():
    assert classify_entity("media_player.salon", device_class="speaker") == KIND_SPEAKER
    assert classify_entity("media_player.apple_tv_salon", device_class="tv") == KIND_TV
    assert classify_entity("light.piscine", name="Lumière piscine") == KIND_POOL_LIGHT
    assert classify_entity("light.salon", name="Salon") == KIND_LIGHT


def test_ip_is_lan():
    assert ip_is_lan("192.168.1.20")
    assert ip_is_lan("10.0.0.5")
    assert ip_is_lan("127.0.0.1")
    assert not ip_is_lan("8.8.8.8")


def test_brand_and_manifest():
    brand = brand_from_options({"house_name": "Maison Test", "climate_fans": False})
    assert brand["name"] == "Maison Test"
    assert brand["climate_fans"] == "0"
    assert brand["lights_dimmable"] == "1"
    assert brand_from_options({"lights_dimmable": False})["lights_dimmable"] == "0"
    token = "tablet-token-abcdefghijklmnopqrst"
    assert (
        safe_manifest_start(f"/ha_home_ui/house/{token}", token=token)
        == f"/ha_home_ui/house/{token}"
    )
