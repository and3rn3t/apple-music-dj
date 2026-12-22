"""Ratings are read by ID: Apple has no "list all my ratings" call (#147)."""

import taste_profiler as tp
from demo import MockAppleMusic


def _rating(rid: str, value: int) -> dict:
    return {"id": rid, "type": "ratings", "attributes": {"value": value}}


def test_rateable_ids_cover_recent_library_heavy_rotation_and_previous_profile():
    recent = [{"id": "s1"}, {"id": "s2"}]
    library = {"data": [{"id": "i.9", "relationships": {"catalog": {"data": [{"id": "s9"}]}}}, {"id": "i.10"}]}
    heavy = {"data": [{"relationships": {"tracks": {"data": [{"id": "s3"}]}}}]}
    previous = {"loved_track_ids": ["s4"], "disliked_song_ids": ["s1"]}
    catalog, lib = tp.rateable_ids(recent, library, heavy, previous)
    assert catalog == ["s1", "s2", "s9", "s3", "s4"]
    assert lib == ["i.9", "i.10"]


def test_rateable_ids_tolerate_missing_data():
    assert tp.rateable_ids([], None, None) == ([], [])


def test_fetch_ratings_batches_and_merges_both_endpoints(monkeypatch):
    calls: list[tuple] = []

    def api(cmd, kind, ids):
        calls.append((kind, ids.split(",")))
        if kind == "songs":
            return {"data": [_rating(i, 1) for i in ids.split(",") if i == "s5"]}
        return {"data": [_rating("i.s5", 1), _rating("i.s6", -1)]}

    monkeypatch.setattr(tp, "call_api", api)
    monkeypatch.setattr(tp, "RATINGS_BATCH", 2)
    library = {"data": [{"id": "i.s5", "relationships": {"catalog": {"data": [{"id": "s5"}]}}}]}
    ratings = tp.fetch_ratings(["s1", "s2", "s5"], ["i.s5", "i.s6"], library)
    assert [(k, len(ids)) for k, ids in calls] == [("songs", 2), ("songs", 1), ("library-songs", 2)]
    assert sorted((r["id"], r["attributes"]["value"]) for r in ratings["data"]) == [("i.s6", -1), ("s5", 1)]
    assert tp.extract_ratings(ratings) == (["s5"], ["i.s6"])


def test_fetch_ratings_survives_a_failed_call(monkeypatch):
    monkeypatch.setattr(tp, "call_api", lambda *a: None)
    assert tp.fetch_ratings(["s1"], ["i.s1"]) == {"data": []}


def test_read_previous_profile(tmp_path):
    good = tmp_path / "p.json"
    good.write_text('{"loved_track_ids": ["s1"]}')
    bad = tmp_path / "bad.json"
    bad.write_text("nope")
    assert tp.read_previous_profile(str(good)) == {"loved_track_ids": ["s1"]}
    assert tp.read_previous_profile(str(bad)) == {}
    assert tp.read_previous_profile(str(tmp_path / "missing.json")) == {}
    assert tp.read_previous_profile(None) == {}


def test_mock_rejects_unkeyed_ratings_like_the_live_api():
    mock = MockAppleMusic()
    assert mock.route("GET", "/v1/me/ratings/songs", {}, None)[0] == 400
    status, body = mock.route("GET", "/v1/me/ratings/songs", {"ids": ["s5,s1"]}, None)
    assert status == 200 and [r["id"] for r in body["data"]] == ["s5"]
    _, library = mock.route("GET", "/v1/me/ratings/library-songs", {"ids": ["i.s5,s5"]}, None)
    assert [r["id"] for r in library["data"]] == ["i.s5"]
