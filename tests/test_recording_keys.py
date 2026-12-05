"""One song under several IDs (single, album, deluxe, remaster) counts once (#151)."""

import pytest

import _common
import taste_profiler as tp
from strategies import candidates
from strategies.candidates import _finish


def _cand(cid: str, name: str = "Karma Police", artist: str = "Radiohead", isrc: str | None = None) -> dict:
    return {"id": cid, "name": name, "artist": artist, "genre": [], "_score": 1.0,
            **({"isrc": isrc} if isrc else {})}


@pytest.fixture(autouse=True)
def clean_filters():
    candidates.USER_FILTERS.clear()
    yield
    candidates.USER_FILTERS.clear()


class TestRecordingKeys:
    def test_editions_of_one_song_share_a_key(self):
        keys = [_common.recording_keys("Radiohead", n) for n in
                ("Karma Police", "Karma Police (Remastered 2009)", "Karma Police - Single Version")]
        assert keys[0] == keys[1] == keys[2] != set()

    def test_different_artists_or_titles_differ(self):
        base = _common.recording_keys("Radiohead", "Creep")
        assert not base & _common.recording_keys("Stone Temple Pilots", "Creep")
        assert not base & _common.recording_keys("Radiohead", "Karma Police")

    def test_isrc_matches_even_when_titles_differ(self):
        assert _common.recording_keys("A", "Song", "gb123") & _common.recording_keys("A", "Song (Live)", "GB123")
        assert _common.recording_keys("A", "One", "GB1") & _common.recording_keys("A", "Two", "GB1")

    def test_blank_title_has_no_key(self):
        assert _common.recording_keys("A", "") == set()


class TestFinish:
    def test_single_and_album_versions_collapse_to_one(self):
        picked = _finish([_cand("single"), _cand("album", "Karma Police (Remastered)"), _cand("other", "Creep")], 10)
        assert sorted(t["name"] for t in picked).count("Creep") == 1 and len(picked) == 2

    def test_a_library_song_blocks_every_edition(self):
        profile = {"library_keys": sorted(_common.recording_keys("Radiohead", "Karma Police"))}
        candidates.USER_FILTERS.update(_common.user_filters({}, profile=profile))
        picked = _finish([_cand("single"), _cand("album", "Karma Police (Deluxe)"), _cand("c", "Creep")], 10)
        assert [t["id"] for t in picked] == ["c"]

    def test_include_library_lifts_the_block(self):
        profile = {"library_keys": sorted(_common.recording_keys("Radiohead", "Karma Police"))}
        candidates.USER_FILTERS.update(_common.user_filters({}, profile=profile, include_library=True))
        assert len(_finish([_cand("single")], 10)) == 1

    def test_a_disliked_song_blocks_its_other_editions(self):
        signals = _common.rating_signals_from([("d1", -1, {"name": "Karma Police", "artistName": "Radiohead",
                                                           "genreNames": ["Alternative"]})])
        candidates.USER_FILTERS.update(_common.user_filters({}, profile={"rating_signals": signals}))
        picked = _finish([_cand("d2", "Karma Police (Remastered)"), _cand("c", "Creep")], 10)
        assert [t["id"] for t in picked] == ["c"]

    def test_a_liked_song_is_not_blocked(self):
        signals = _common.rating_signals_from([("l1", 1, {"name": "Karma Police", "artistName": "Radiohead"})])
        candidates.USER_FILTERS.update(_common.user_filters({}, profile={"rating_signals": signals}))
        assert len(_finish([_cand("l2")], 10)) == 1


def test_library_song_keys_ignore_edition_suffixes():
    song = {"id": "i.1", "attributes": {"name": "Karma Police (Remastered)", "artistName": "Radiohead"}}
    assert tp.library_song_keys(song) == _common.recording_keys("Radiohead", "Karma Police")
    assert tp.library_song_keys({}) == set()
