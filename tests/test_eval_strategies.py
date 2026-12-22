"""Tests for .github/scripts/eval_strategies.py (`make eval`)."""

import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location("eval_strategies", ROOT / ".github" / "scripts" / "eval_strategies.py")
ev = importlib.util.module_from_spec(SPEC)
sys.modules["eval_strategies"] = ev
SPEC.loader.exec_module(ev)

# listener "rock": true artists 0-6 and 13 (Static Bloom ... Neon Choir); hide Static Bloom (0) and Glass Harbour (1)
HIDDEN = {0, 1}


def track(artist: str, genre: str) -> dict:
    return {"id": artist + genre, "artist": artist, "genre": [genre]}


class TestScoreList:
    def test_an_empty_list_scores_zero_everywhere(self):
        assert ev.score_list([], "rock", HIDDEN) == dict.fromkeys(ev.METRICS, 0.0)

    def test_recovering_hidden_artists_counts_as_recall_and_novelty(self):
        tracks = [track("Static Bloom", "Alternative"), track("Glass Harbour", "Alternative"),
                  track("Paper Lanterns", "Indie Rock"), track("Sugar Kites", "Pop")]
        scores = ev.score_list(tracks, "rock", HIDDEN)
        assert scores["artist_recall"] == 1.0                 # both hidden artists came back
        assert scores["hit_rate"] == 0.75                     # Sugar Kites is not in the true taste
        assert scores["novelty"] == 0.75                      # only Paper Lanterns is already in the profile
        assert scores["serendipity"] == 0.5                   # two relevant tracks by artists outside the profile

    def test_a_list_of_known_artists_has_no_novelty_or_recall(self):
        scores = ev.score_list([track("Paper Lanterns", "Indie Rock"), track("Iron Meadow", "Rock")], "rock", HIDDEN)
        assert (scores["novelty"], scores["artist_recall"], scores["serendipity"]) == (0.0, 0.0, 0.0)
        assert scores["hit_rate"] == 1.0

    def test_diversity_is_zero_for_one_sound_and_higher_for_a_mix(self):
        same = ev.score_list([track("A", "Rock"), track("B", "Rock")], "rock", HIDDEN)["diversity"]
        mixed = ev.score_list([track("A", "Rock"), track("B", "Jazz")], "rock", HIDDEN)["diversity"]
        assert same == 0.0 < mixed

    def test_opener_looks_only_at_the_first_three_tracks(self):
        loved = [track("A", "Alternative")] * 3
        assert ev.score_list(loved + [track("B", "Classical")] * 5, "rock", HIDDEN)["opener"] \
            > ev.score_list([track("B", "Classical")] * 3 + loved, "rock", HIDDEN)["opener"]


class TestHoldOut:
    def test_hides_about_a_fifth_of_the_true_artists_deterministically(self):
        hidden = ev.hidden_artists("rock", 0)
        assert len(hidden) == 2 and hidden <= set(ev.LISTENERS["rock"][0])
        assert hidden == ev.hidden_artists("rock", 0)

    def test_the_visible_profile_leaves_hidden_artists_and_their_loved_songs_out(self):
        profile = ev.visible_profile("rock", {0})
        assert "Static Bloom" not in [a["name"] for a in profile["top_artists"]]
        assert all(not t.startswith("s0-") for t in profile["loved_track_ids"])


class TestRegressions:
    BASE = {"trend": {"hit_rate": 0.8, "novelty": 0.5, "opener": 0.5}}

    def test_a_small_drop_passes(self):
        assert ev.regressions({"trend": {"hit_rate": 0.75, "opener": 0.5}}, self.BASE) == []

    def test_a_large_drop_in_a_gated_metric_fails(self):
        (line,) = ev.regressions({"trend": {"hit_rate": 0.6, "opener": 0.5}}, self.BASE)
        assert "trend.hit_rate" in line

    def test_ungated_metrics_may_move_freely(self):
        assert ev.regressions({"trend": {"hit_rate": 0.8, "novelty": 0.0, "opener": 0.5}}, self.BASE) == []

    def test_improvements_and_new_strategies_are_fine(self):
        assert ev.regressions({"trend": {"hit_rate": 0.95}, "new": {"hit_rate": 0.0}}, self.BASE) == []

    def test_a_strategy_missing_from_the_run_is_ignored(self):
        assert ev.regressions({}, self.BASE) == []


class TestEvaluate:
    @staticmethod
    def stub(profile, other, rng):
        return [{"id": f"x{i}", "artist": "Static Bloom", "genre": ["Alternative"]} for i in range(3)]

    def test_returns_every_metric_per_strategy(self):
        results = ev.evaluate({"stub": self.stub}, runs=1)
        assert set(results["stub"]) == set(ev.METRICS)
        assert results["stub"]["coverage"] == 0.004  # 3 of the 720 catalog songs

    def test_is_deterministic(self):
        assert ev.evaluate({"stub": self.stub}, runs=2) == ev.evaluate({"stub": self.stub}, runs=2)

    def test_runs_the_real_strategies_without_leaving_filters_behind(self):
        from strategies.candidates import USER_FILTERS
        results = ev.evaluate({"trend": ev.STRATEGIES["trend"]}, runs=1)
        assert results["trend"]["hit_rate"] > 0 and not USER_FILTERS

    def test_every_strategy_is_registered_and_callable(self):
        assert set(ev.STRATEGIES) >= {"deep-cuts", "mood-workout", "trend", "constellation", "similar", "era", "blend"}
        profile, other = ev.visible_profile("rock", set()), ev.visible_profile("jazz", set())
        assert callable(ev.STRATEGIES["blend"]) and profile["top_artists"] and other["top_artists"]


class TestBaselineAndCli:
    def test_the_stored_baseline_covers_every_strategy_and_metric(self):
        baseline = json.loads(ev.BASELINE_PATH.read_text())
        assert set(baseline) == set(ev.STRATEGIES)
        assert all(set(values) == set(ev.METRICS) for values in baseline.values())

    def test_render_shows_the_change_against_the_baseline(self):
        table = ev.render({"trend": dict.fromkeys(ev.METRICS, 0.5)}, {"trend": dict.fromkeys(ev.METRICS, 0.4)})
        assert "0.500 (+0.10)" in table and "trend" in table

    def test_update_baseline_writes_then_a_regression_fails(self, monkeypatch, tmp_path, capsys):
        path = tmp_path / "baseline.json"
        monkeypatch.setattr(ev, "BASELINE_PATH", path)
        monkeypatch.setattr(ev, "STRATEGIES", {"stub": TestEvaluate.stub})
        assert ev.main(["--update-baseline"]) == 0 and "stub" in json.loads(path.read_text())
        assert ev.main([]) == 0
        better = json.loads(path.read_text())
        better["stub"]["hit_rate"] = 1.0
        better["stub"]["opener"] = 1.0
        path.write_text(json.dumps(better))
        assert ev.main([]) == 1 and "REGRESSION" in capsys.readouterr().err

    def test_without_a_baseline_it_says_so_and_passes(self, monkeypatch, tmp_path, capsys):
        monkeypatch.setattr(ev, "BASELINE_PATH", tmp_path / "none.json")
        monkeypatch.setattr(ev, "STRATEGIES", {"stub": TestEvaluate.stub})
        assert ev.main([]) == 0 and "No baseline" in capsys.readouterr().err

    def test_json_output(self, monkeypatch, tmp_path, capsys):
        monkeypatch.setattr(ev, "BASELINE_PATH", tmp_path / "none.json")
        monkeypatch.setattr(ev, "STRATEGIES", {"stub": TestEvaluate.stub})
        ev.main(["--json"])
        assert "stub" in json.loads(capsys.readouterr().out)

