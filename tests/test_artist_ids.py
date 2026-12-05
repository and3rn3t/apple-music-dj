"""Top artists need catalog IDs for the strategies to start from them (#148)."""

import json
import stat

import _common
import taste_profiler as tp
from demo import MockAppleMusic, SMALL_CATALOG


def _hit(artist_id: str, name: str) -> dict:
    return {"id": artist_id, "attributes": {"name": name}}


def test_library_artist_ids_are_dropped():
    track = {"attributes": {"artistName": "Radiohead"},
             "relationships": {"artists": {"data": [{"id": "r.abc"}]}}}
    assert tp.extract_artists([track])[0]["id"] is None


def test_catalog_artist_ids_are_kept():
    track = {"attributes": {"artistName": "Radiohead"},
             "relationships": {"artists": {"data": [{"id": "657515"}]}}}
    assert tp.extract_artists([track])[0]["id"] == "657515"


def test_resolves_missing_ids_by_exact_name_only():
    artists = [{"name": "Radiohead", "id": None}, {"name": "Queen", "id": None}, {"name": "Kept", "id": "9"}]
    hits = {"Radiohead": _hit("1", "Radiohead"), "Queen": _hit("2", "Queen Latifah")}
    found = _common.resolve_artist_ids(artists, "us", search=lambda sf, name: hits[name])
    assert found == 1
    assert [a["id"] for a in artists] == ["1", None, "9"]


def test_only_the_top_artists_are_resolved():
    artists = [{"name": f"A{i}", "id": None} for i in range(5)]
    calls: list[str] = []
    _common.resolve_artist_ids(artists, "us", limit=2, search=lambda sf, n: calls.append(n))
    assert calls == ["A0", "A1"]


def test_cache_avoids_a_second_search_and_is_private(tmp_path):
    cache = tmp_path / "artist_ids.json"
    first = [{"name": "Radiohead", "id": None}]
    _common.resolve_artist_ids(first, "us", search=lambda sf, n: _hit("1", "Radiohead"), cache_path=cache)
    assert json.loads(cache.read_text()) == {"radiohead": "1"}
    assert stat.S_IMODE(cache.stat().st_mode) == 0o600

    second = [{"name": "RADIOHEAD", "id": None}]
    found = _common.resolve_artist_ids(second, "us", search=lambda sf, n: 1 / 0, cache_path=cache)
    assert found == 1 and second[0]["id"] == "1"


def test_corrupt_cache_is_ignored(tmp_path):
    cache = tmp_path / "artist_ids.json"
    cache.write_text("not json")
    artists = [{"name": "Radiohead", "id": None}]
    assert _common.resolve_artist_ids(artists, "us", search=lambda sf, n: _hit("1", "Radiohead"),
                                      cache_path=cache) == 1


def test_mock_me_songs_carry_no_artist_ids_but_catalog_songs_do():
    mock = MockAppleMusic()
    _, recent = mock.route("GET", "/v1/me/recent/played/tracks", {}, None)
    _, library = mock.route("GET", "/v1/me/library/songs", {}, None)
    _, catalog = mock.route("GET", f"/v1/catalog/us/songs/{SMALL_CATALOG.recent_tracks[0]}", {}, None)
    assert all("artists" not in s["relationships"] for s in recent["data"] + library["data"])
    assert "artists" in catalog["data"][0]["relationships"]
