"""Refresh: failed adds are reported, and picks are scored for the listener too (#154)."""

import subprocess
from pathlib import Path

import strategy_engine as se
from tests.strategy_helpers import patch_everywhere
from tests.test_strategy_engine import _song


def _completed(code: int) -> subprocess.CompletedProcess:
    return subprocess.CompletedProcess([], code, stdout="", stderr="boom")


def test_nothing_to_add_is_an_error(capsys):
    assert se.add_tracks_to_playlist([], "p.1") is False
    assert "No tracks" in capsys.readouterr().err


def test_a_failed_add_is_not_logged(monkeypatch, tmp_path):
    seen: list[tuple] = []
    monkeypatch.setattr(se, "run_script", lambda *a, **k: seen.append(a) or _completed(1))
    monkeypatch.setattr("playlist_history.log_playlist", lambda *a: seen.append(("logged",)))
    assert se.add_tracks_to_playlist([{"id": "s1"}], "p.1") is False
    assert [a[0] for a in seen] == ["build_playlist.sh"]  # no history entry


def test_a_timeout_is_reported(monkeypatch, capsys):
    def slow(*a, **k):
        raise subprocess.TimeoutExpired("build_playlist.sh", 60)
    monkeypatch.setattr(se, "run_script", slow)
    assert se.add_tracks_to_playlist([{"id": "s1"}], "p.1") is False
    assert "timed out" in capsys.readouterr().err


def test_the_ids_file_is_removed_afterwards(monkeypatch):
    files: list[str] = []
    monkeypatch.setattr(se, "run_script", lambda script, *args, **k: files.append(args[1]) or _completed(1))
    se.add_tracks_to_playlist([{"id": "s1"}], "p.1")
    assert not Path(files[0]).exists()


def test_playlist_name_falls_back_to_the_id(monkeypatch):
    monkeypatch.setattr(se, "call_api", lambda *a: {"data": [{"id": "p.1", "attributes": {"name": "Road Trip"}}]})
    assert se.playlist_name("p.1") == "Road Trip"
    assert se.playlist_name("p.9") == "p.9"
    monkeypatch.setattr(se, "call_api", lambda *a: None)
    assert se.playlist_name("p.1") == "p.1"


def test_chart_picks_the_listener_likes_outrank_equal_playlist_matches(monkeypatch):
    profile = {"genre_distribution": [{"genre": "Alternative", "weight": 0.8}, {"genre": "Jazz", "weight": 0.01}]}
    charts = {"results": {"songs": [{"data": [
        _song("jazz", "J", "Jazzer", ["Jazz"]), _song("alt", "A", "Alter", ["Alternative"])]}]}}

    def api(cmd, *args, **kwargs):
        if cmd == "playlist-tracks":  # a playlist that is half jazz, half alternative: both match equally
            return {"data": [{"id": "x1", "attributes": {"name": "X", "artistName": "X", "genreNames": ["Jazz"]}},
                             {"id": "x2", "attributes": {"name": "Y", "artistName": "Y", "genreNames": ["Alternative"]}}]}
        return charts if cmd == "charts" else None

    patch_everywhere(monkeypatch, "call_api", api)
    patch_everywhere(monkeypatch, "search_artist", lambda *a: None)
    assert [t["id"] for t in se.strategy_refresh(profile, "us", "pl", target_add=1)] == ["alt"]
