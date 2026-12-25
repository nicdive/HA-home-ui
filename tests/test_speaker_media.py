from custom_components.ha_home_ui.speaker_media import (
    speaker_now_playing,
    speaker_seek_position,
    speaker_view_state,
)


def test_speaker_view_state():
    assert speaker_view_state("playing") == "playing"
    assert speaker_view_state("buffering") == "playing"
    assert speaker_view_state("paused") == "paused"
    assert speaker_view_state("idle") == "idle"
    assert speaker_view_state("off") == "idle"


def test_now_playing_hides_when_idle():
    payload = speaker_now_playing(
        "idle",
        {
            "media_title": "Song",
            "media_artist": "Artist",
            "entity_picture": "/api/media_player_proxy/media_player.echo?token=secret",
            "supported_features": 2,
            "media_duration": 180,
        },
    )
    assert payload["media_title"] is None
    assert payload["has_artwork"] is False
    assert payload["can_seek"] is False


def test_now_playing_live_and_seek():
    payload = speaker_now_playing(
        "playing",
        {
            "media_title": "Song",
            "media_artist": "Artist",
            "entity_picture": "/api/media_player_proxy/x?token=abc&cache=cover-1",
            "supported_features": 2,
            "media_duration": 200,
            "media_position": 40,
        },
    )
    assert payload["media_title"] == "Song"
    assert payload["media_artist"] == "Artist"
    assert payload["has_artwork"] is True
    assert payload["artwork_id"] == "cover-1"
    assert payload["can_seek"] is True
    assert payload["media_position"] == 40


def test_seek_clamp():
    assert speaker_seek_position(12, 100) == 12
    assert speaker_seek_position(140, 100) == 100
    assert speaker_seek_position(-1, 100) is None
    assert speaker_seek_position(10, 0) is None
