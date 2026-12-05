"""Library reads page past the first 100/500 items (#152, #168)."""

import json
import subprocess

import pytest

from demo import MockAppleMusic
from tests.test_integration_mock_api import SCRIPTS


def _song(i: int) -> dict:
    return {"id": f"i.{i}", "relationships": {"catalog": {"data": [{"id": f"s{i}"}]}}}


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
