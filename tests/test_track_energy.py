"""Track energy is the genre prior nudged by title markers and length (#159, first slice)."""

import pytest

import _common
import strategy_engine as se
from strategies.sequencing import sequence_tracks
from tests.strategy_helpers import patch_everywhere
from tests.test_strategy_engine import _song, _top

ROCK = ["Rock"]  # genre prior 0.7


class TestTrackEnergy:
    def test_without_a_title_or_length_it_is_the_genre_prior(self):
        assert _common.track_energy(ROCK) == _common.genre_energy_prior(ROCK) == 0.7
        assert _common.track_energy_detail(ROCK) == (0.7, {})

    @pytest.mark.parametrize("title", ["Song (Acoustic)", "Song - Piano Version", "Song [Unplugged]", "Song (Stripped)",
                                       "Intro", "Interlude", "Interlude 2", "Outro (Reprise)", "Song (Lullaby Version)"])
    def test_quiet_markers_lower_it(self, title):
        energy, shifts = _common.track_energy_detail(ROCK, title)
        assert energy == pytest.approx(0.45) and shifts == {"title": -0.25}

    @pytest.mark.parametrize("title", ["Song (Remix)", "Song - Extended Mix", "Song (VIP Mix)", "Song (Club Mix)"])
    def test_loud_markers_raise_it(self, title):
        assert _common.track_energy(ROCK, title) == pytest.approx(0.85)

    @pytest.mark.parametrize("title", ["Piano Man", "Acoustic Kitty", "Intro to Love", "Strings of Life",
                                       "Remixed Feelings", "Live Forever"])
    def test_a_marker_word_in_an_ordinary_title_is_ignored(self, title):
        assert _common.track_energy(ROCK, title) == 0.7

    def test_markers_that_cancel_leave_a_small_net_shift(self):
        assert _common.track_energy(ROCK, "Song (Acoustic Remix)") == pytest.approx(0.6)

    def test_long_tracks_build_slowly_and_short_hot_ones_run_hotter(self):
        assert _common.track_energy(ROCK, "S", 500_000) == pytest.approx(0.62)
        assert _common.track_energy(ROCK, "S", 120_000) == pytest.approx(0.75)
        assert _common.track_energy(["Ambient"], "S", 120_000) == 0.1  # short does not heat a quiet genre
        assert _common.track_energy(ROCK, "S", 200_000) == 0.7

    def test_it_stays_within_zero_and_one(self):
        assert _common.track_energy(["Ambient"], "Song (Piano)", 600_000) == 0.0
        assert _common.track_energy(["Hardstyle"], "Song (Remix)", 100_000) == 1.0

    def test_a_missing_name_or_duration_is_fine(self):
        assert _common.track_energy(ROCK, "", None) == 0.7


def test_a_single_genre_set_spreads_when_titles_differ():
    titles = ["Song (Acoustic)", "Other", "Third (Remix)", "Fourth - Piano Version"]
    energies = [_common.track_energy(ROCK, t) for t in titles]
    assert max(energies) - min(energies) > 0.15


class TestSequencing:
    def test_the_wave_uses_title_energy_inside_one_genre(self):
        tracks = [{"id": f"t{i}", "name": n, "artist": f"A{i}", "album": f"Al{i}", "genre": ROCK}
                  for i, n in enumerate(["Loud (Remix)", "Plain", "Soft (Acoustic)", "Plain Two", "Intro", "Peak (Extended Mix)"])]
        ordered = sequence_tracks(tracks)
        energies = [t["energy"] for t in ordered]
        assert len(set(energies)) > 1
        assert ordered[energies.index(max(energies))]["name"] in {"Loud (Remix)", "Peak (Extended Mix)"}
        assert ordered[-1]["energy"] == min(energies)  # a quiet track closes

    def test_shifts_are_kept_for_debugging_only_when_something_moved_the_energy(self):
        ordered = {t["name"]: t for t in sequence_tracks(
            [{"id": f"t{i}", "name": n, "artist": f"A{i}", "album": f"Al{i}", "genre": ROCK}
             for i, n in enumerate(["Plain", "Soft (Acoustic)", "Other", "Another"])])}
        assert ordered["Soft (Acoustic)"]["energy_shifts"] == {"title": -0.25}
        assert "energy_shifts" not in ordered["Plain"]


class TestSleepMixFromARockLibrary:
    def test_prefers_the_acoustic_and_ballad_tracks(self, monkeypatch):
        profile = {"genre_distribution": [{"genre": "Rock", "weight": 1.0}]}
        songs = [_song("loud", "Loud One", "Band", ["Rock"]), _song("loud2", "Loud Two", "Band", ["Rock"]),
                 _song("ac", "Quiet One (Acoustic)", "Band", ["Rock"]),
                 _song("pi", "Quiet Two - Piano Version", "Band", ["Rock"]),
                 _song("int", "Interlude", "Band", ["Rock"])]
        for s in songs:
            s["attributes"]["albumName"] = f"Album {s['id']}"
        patch_everywhere(monkeypatch, "call_api", lambda cmd, *a, **k: {"results": {"songs": [{"data": songs}]}}
                         if cmd == "charts" else _top([]) if cmd == "artist-top" else None)
        picked = {t["id"] for t in se.strategy_mood(profile, "us", "sleep", target_size=10)}
        assert picked == {"ac", "pi", "int"}  # rock at 0.7 is too loud for sleep; the quiet versions are not
