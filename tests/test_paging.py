"""Library reads page past the first 100/500 items (#152, #168)."""

import json
import subprocess

import pytest

import taste_profiler as tp
from demo import MockAppleMusic
from tests.test_integration_mock_api import SCRIPTS


def _song(i: int) -> dict:
    return {"id": f"i.{i}", "relationships": {"catalog": {"data": [{"id": f"s{i}"}]}}}


class TestLibraryIds:
    def test_short_first_chunk_means_the_library_is_already_complete(self, monkeypatch):
        monkeypatch.setattr(tp, "call_api", lambda *a: pytest.fail("no more calls expected"))
        assert tp.fetch_more_library_ids({"data": [_song(1)]}) == ([], set())
        assert tp.fetch_more_library_ids(None) == ([], set())

    def test_reads_every_chunk_until_a_short_one(self, monkeypatch):
        monkeypatch.setattr(tp, "LIBRARY_CHUNK", 3)
        library = [_song(i) for i in range(8)]
        offsets: list[int] = []

        def api(cmd, page, offset, chunk):
            offsets.append(int(offset))
            return {"data": library[int(offset):int(offset) + int(chunk)]}

        monkeypatch.setattr(tp, "call_api", api)
        ids, _ = tp.fetch_more_library_ids({"data": library[:3]})
        assert ids == [f"s{i}" for i in range(3, 8)] and offsets == [3, 6]

    def test_stops_at_the_cap_and_says_so(self, monkeypatch, capsys):
        monkeypatch.setattr(tp, "LIBRARY_CHUNK", 2)
        monkeypatch.setattr(tp, "LIBRARY_ID_CAP", 6)
        monkeypatch.setattr(tp, "call_api", lambda cmd, page, offset, chunk: {"data": [_song(1), _song(2)]})
        assert len(tp.fetch_more_library_ids({"data": [_song(0), _song(9)]})[0]) == 4
        assert "stopped" in capsys.readouterr().err

    def test_a_failed_chunk_keeps_what_was_read(self, monkeypatch):
        monkeypatch.setattr(tp, "LIBRARY_CHUNK", 2)
        replies = iter([{"data": [_song(2), _song(3)]}, None])
        monkeypatch.setattr(tp, "call_api", lambda *a: next(replies))
        assert tp.fetch_more_library_ids({"data": [_song(0), _song(1)]})[0] == ["s2", "s3"]


@pytest.fixture
def mock(tmp_path):
    server = MockAppleMusic().start()
    yield server
    server.stop()


def _api(mock, tmp_path, *args: str) -> subprocess.CompletedProcess:
    import os
    env = {**os.environ, "HOME": str(tmp_path), "APPLE_MUSIC_API_BASE": mock.url,
           "APPLE_MUSIC_DEV_TOKEN": "x", "APPLE_MUSIC_USER_TOKEN": "y"}
    return subprocess.run(["bash", str(SCRIPTS / "apple_music_api.sh"), *args],
                          capture_output=True, text=True, env=env, timeout=60)


def _playlists(n: int) -> list[dict]:
    return [{"id": f"p.{i}", "type": "library-playlists", "attributes": {"name": f"List {i}"}} for i in range(n)]


def test_library_playlists_pages_past_100(mock, tmp_path):
    mock.playlists = _playlists(150)
    data = json.loads(_api(mock, tmp_path, "library-playlists", "1000").stdout)["data"]
    assert [p["id"] for p in data] == [f"p.{i}" for i in range(150)]


def test_library_playlists_default_is_still_a_small_page(mock, tmp_path):
    mock.playlists = _playlists(150)
    assert len(json.loads(_api(mock, tmp_path, "library-playlists").stdout)["data"]) == 25


def test_library_playlists_cap_warns(mock, tmp_path):
    mock.playlists = _playlists(250)
    result = _api(mock, tmp_path, "library-playlists", "200")
    assert len(json.loads(result.stdout)["data"]) == 200 and "may be more" in result.stderr


def test_playlist_tracks_page_past_100(mock, tmp_path):
    mock.playlist_tracks["p.1"] = [{"id": f"t{i}", "type": "library-songs"} for i in range(150)]
    data = json.loads(_api(mock, tmp_path, "playlist-tracks", "p.1").stdout)["data"]
    assert len(data) == 150 and data[-1]["id"] == "t149"


def test_library_songs_take_an_offset_and_a_max(mock, tmp_path, monkeypatch):
    monkeypatch.setattr(mock.catalog, "library_songs", ["s1"] * 250)
    chunk = json.loads(_api(mock, tmp_path, "library-songs", "100", "200", "500").stdout)["data"]
    assert len(chunk) == 50
    first = _api(mock, tmp_path, "library-songs", "100")
    assert len(json.loads(first.stdout)["data"]) == 250
