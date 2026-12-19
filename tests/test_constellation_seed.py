"""Constellation anchors "familiar" to the seed artist on the normal path, and skips owned artists (#149)."""

import strategy_engine as se
from tests.strategy_helpers import patch_everywhere
from tests.test_strategy_engine import _artist, _song, _top

# The user mostly listens to Rock, but the seed artist is a jazz musician.
PROFILE = {"top_artists": [{"name": "Seed", "id": "seed"}],
           "genre_distribution": [{"genre": "Rock", "weight": 1.0}]}


def _api(similar: list[dict], seed_genres=("Jazz",), seen: list | None = None):
    def api(cmd, *args, **kwargs):
        if seen is not None:
            seen.append(cmd)
        if cmd == "similar-artists":
            return {"data": similar}
        if cmd == "artist-detail":
            return {"data": [_artist("seed", "Seed", genres=seed_genres)]}
        if cmd == "artist-top":
            return _top([_song(f"{args[1]}-1", "S", args[1])])
        return None
    return api


def _zones(monkeypatch, similar: list[dict], profile: dict = PROFILE, **kwargs) -> dict[str, str]:
    patch_everywhere(monkeypatch, "call_api", _api(similar, **kwargs))
    return {t["id"].removesuffix("-1"): t["zone"] for t in se.strategy_constellation(profile, "us", target_size=10)}


def test_zone_follows_the_seed_not_the_users_top_genre(monkeypatch):
    zones = _zones(monkeypatch, [_artist("j", "Jazz Neighbour", genres=("Jazz",)),
                                 _artist("r", "Rock Neighbour", genres=("Rock",))])
    assert zones["j"] == "familiar"      # sounds like the seed
    assert zones["r"] == "expansion"     # matches the user's genre but not the seed: one hop, different sound


def test_unknown_seed_genres_fall_back_to_the_users_genres(monkeypatch):
    zones = _zones(monkeypatch, [_artist("r", "Rock Neighbour", genres=("Rock",))], seed_genres=())
    assert zones["r"] == "familiar"


def test_seed_without_an_id_makes_no_detail_call(monkeypatch):
    seen: list[str] = []
    patch_everywhere(monkeypatch, "call_api", _api([], seen=seen))
    patch_everywhere(monkeypatch, "search_artist", lambda *a: None)
    se.strategy_constellation({"top_artists": [{"name": "Seed", "id": None}],
                               "genre_distribution": PROFILE["genre_distribution"]}, "us", target_size=5)
    assert "artist-detail" not in seen


def test_library_artists_outside_the_top_list_are_not_discoveries(monkeypatch):
    profile = {**PROFILE, "library_artist_names": ["Owned Neighbour"]}
    zones = _zones(monkeypatch, [_artist("o", "owned neighbour", genres=("Jazz",)),
                                 _artist("n", "New Neighbour", genres=("Jazz",))], profile=profile)
    assert set(zones) == {"n"}
