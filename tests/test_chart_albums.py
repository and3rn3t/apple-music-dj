"""The charts endpoint returns songs *and* albums; album IDs must never reach a playlist (#146)."""

import daily_pick
import strategy_engine as se
from _common import song_charts
from tests.strategy_helpers import patch_everywhere

PROFILE = {
    "top_artists": [{"name": "Radiohead", "id": "a1"}],
    "genre_distribution": [{"genre": "Alternative", "weight": 0.6}, {"genre": "Rock", "weight": 0.4}],
}


def _resource(rid: str, kind: str, genre: str = "Alternative") -> dict:
    return {"id": rid, "type": kind, "attributes": {
        "name": rid, "artistName": "Radiohead", "genreNames": [genre], "releaseDate": "2024-01-01"}}


CHARTS = {"results": {
    "songs": [{"name": "Top Songs", "data": [_resource("song1", "songs"), _resource("song2", "songs")]}],
    "albums": [{"name": "Top Albums", "data": [_resource("album1", "albums"), _resource("album2", "albums")]}],
}}


def _only_charts(cmd: str, *args, **kwargs):
    return CHARTS if cmd == "charts" else None


def _ids(tracks: list[dict]) -> set[str]:
    return {t["id"] for t in tracks}


def test_song_charts_drops_albums_and_non_list_sections():
    charts = {"results": {**CHARTS["results"], "odd": {"data": []}}}
    kept = [item["id"] for chart in song_charts(charts) for item in chart["data"]]
    assert kept == ["song1", "song2"]
    assert song_charts(None) == []


def test_trend_never_returns_album_ids(monkeypatch):
    patch_everywhere(monkeypatch, "call_api", _only_charts)
    ids = _ids(se.strategy_trend(PROFILE, "us", target_size=10))
    assert ids and not {i for i in ids if i.startswith("album")}


def test_mood_never_returns_album_ids(monkeypatch):
    patch_everywhere(monkeypatch, "call_api", _only_charts)
    ids = _ids(se.strategy_mood(PROFILE, "us", "workout", target_size=10))
    assert not {i for i in ids if i.startswith("album")}


def test_refresh_never_proposes_album_ids(monkeypatch):
    def api(cmd, *args, **kwargs):
        if cmd == "playlist-tracks":
            return {"data": [{"id": "old", "attributes": {"name": "Old", "artistName": "X",
                                                           "genreNames": ["Alternative"]}}]}
        return _only_charts(cmd)
    patch_everywhere(monkeypatch, "call_api", api)
    ids = _ids(se.strategy_refresh(PROFILE, "us", "pl.1", target_add=10))
    assert ids and not {i for i in ids if i.startswith("album")}


def test_era_never_returns_album_ids(monkeypatch):
    patch_everywhere(monkeypatch, "call_api", _only_charts)
    ids = _ids(se.strategy_era(PROFILE, "us", decade="2020s", target_size=10))
    assert not {i for i in ids if i.startswith("album")}


def test_daily_pick_never_picks_an_album(monkeypatch):
    monkeypatch.setattr(daily_pick, "call_api", _only_charts)
    candidates = daily_pick.get_candidates(PROFILE, "us")
    assert candidates and not {c["id"] for c in candidates if c["id"].startswith("album")}
