#!/usr/bin/env python3
"""Offline evaluation of the playlist strategies (`make eval`; not part of `make ci`).

tests/test_curation_quality.py checks constraints: length, caps, nothing owned. It cannot say whether
a weight change made recommendations *better*. This does, on the same synthetic catalog:

  * Each synthetic listener has a hidden "true taste": a set of artists and a genre distribution.
  * Leave-out: 20% of the true artists are hidden from the profile the strategies see.
  * Each strategy runs on that profile (several RNG seeds) and the lists are scored on:

      hit_rate       share of tracks by artists the listener truly likes (hidden or not)
      artist_recall  share of the hidden artists the strategy found again
      novelty        share of the list's artists that are not in the profile
      diversity      mean pairwise genre distance inside a list
      serendipity    share of tracks that are relevant and by an artist outside the profile
      opener         mean taste fit of tracks 1-3 (listeners judge a list by its start)
      coverage       share of the catalog reached across all listeners

The table is compared with eval_baseline.json. Only a large drop (> TOLERANCE) in a quality metric
fails the run; novelty and coverage are shown but not gated, since moving either way can be right.

Usage:
  python3 .github/scripts/eval_strategies.py                    # table, compare with the baseline
  python3 .github/scripts/eval_strategies.py --update-baseline  # accept the current numbers
  python3 .github/scripts/eval_strategies.py --json             # machine-readable results
"""

import argparse
import contextlib
import io
import json
import random
import statistics
import sys
from collections.abc import Callable
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

import pytest  # noqa: E402  (only for MonkeyPatch, which patches the API the way the tests do)

import strategy_engine as se  # noqa: E402
from _common import best_genre_match, taste_affinity, user_filters  # noqa: E402
from tests import test_curation_quality as cq  # noqa: E402

BASELINE_PATH = Path(__file__).with_name("eval_baseline.json")
RUNS = 5               # RNG seeds per listener
HOLD_OUT = 0.2         # share of a listener's true artists hidden from the profile
LIST_SIZE = 25
TOLERANCE = 0.10       # absolute drop in a gated metric that counts as a regression
GATED = ("hit_rate", "artist_recall", "serendipity", "opener", "diversity")
METRICS = ("hit_rate", "artist_recall", "novelty", "diversity", "serendipity", "opener", "coverage")
RELEVANT_AFFINITY = 0.7  # a track whose genres fit the true taste this well counts as relevant

# name -> (true artist indices into cq.ARTISTS, true genre weights); the same listeners as the quality tests
LISTENERS: dict[str, tuple[list[int], dict[str, float]]] = {
    "rock": ([0, 1, 2, 3, 4, 5, 6, 13],
             {"Alternative": 0.35, "Rock": 0.25, "Indie Rock": 0.15, "Electronic": 0.1, "Synth Pop": 0.05}),
    "jazz": ([10, 11, 9, 8, 15, 16, 0],
             {"Jazz": 0.4, "New Age": 0.2, "Ambient": 0.15, "Classical": 0.1, "Alternative": 0.05}),
    "electro": ([6, 7, 13, 12, 0, 2, 8],
                {"Electronic": 0.3, "Dance": 0.2, "Synth Pop": 0.15, "Alternative": 0.15, "Pop": 0.1}),
}

Strategy = Callable[[dict, dict, random.Random], list[dict]]  # (profile, other listener's profile, rng) -> tracks
STRATEGIES: dict[str, Strategy] = {
    "deep-cuts": lambda p, other, rng: se.strategy_deep_cuts(p, "us", LIST_SIZE, rng=rng),
    "mood-workout": lambda p, other, rng: se.strategy_mood(p, "us", "workout", LIST_SIZE, rng=rng),
    "trend": lambda p, other, rng: se.strategy_trend(p, "us", LIST_SIZE, rng=rng),
    "constellation": lambda p, other, rng: se.strategy_constellation(p, "us", LIST_SIZE, rng=rng),
    "similar": lambda p, other, rng: se.strategy_seed(p, "us", p["top_artists"][0]["name"], "artist", LIST_SIZE, rng=rng),
    "era": lambda p, other, rng: se.strategy_era(p, "us", "1990s", LIST_SIZE, rng=rng),
    "blend": lambda p, other, rng: se.strategy_blend(p, other, "us", LIST_SIZE, rng=rng),
}


def visible_profile(name: str, hidden: set[int]) -> dict:
    """The listener's profile with the hidden artists (and their loved songs) left out."""
    top, genres = LISTENERS[name]
    profile = cq.listener([i for i in top if i not in hidden], genres)
    hidden_prefixes = tuple(f"s{i}-" for i in hidden)
    profile["loved_track_ids"] = [t for t in profile["loved_track_ids"] if not t.startswith(hidden_prefixes)]
    return profile


def hidden_artists(name: str, seed: int) -> set[int]:
    top = LISTENERS[name][0]
    count = max(1, round(HOLD_OUT * len(top)))
    return set(random.Random(f"{name}-{seed}").sample(top, count))


def score_list(tracks: list[dict], name: str, hidden: set[int]) -> dict[str, float]:
    """The per-list metrics (coverage is computed across lists)."""
    top, genres = LISTENERS[name]
    true_genres = [{"genre": g, "weight": w} for g, w in genres.items()]
    true_names = {cq.ARTISTS[i][0] for i in top}
    hidden_names = {cq.ARTISTS[i][0] for i in hidden}
    visible_names = true_names - hidden_names
    if not tracks:
        return dict.fromkeys(METRICS, 0.0)

    artists = {t["artist"] for t in tracks}
    novel = [t["artist"] not in visible_names for t in tracks]
    relevant = [t["artist"] in hidden_names or taste_affinity(t.get("genre", []), true_genres) >= RELEVANT_AFFINITY
                for t in tracks]
    pairs = [(a, b) for n, a in enumerate(tracks) for b in tracks[n + 1:]]
    return {
        "hit_rate": sum(t["artist"] in true_names for t in tracks) / len(tracks),
        "artist_recall": len(artists & hidden_names) / len(hidden_names),
        "novelty": len(artists - visible_names) / len(artists),
        "diversity": (statistics.fmean(1 - best_genre_match(a.get("genre", []), b.get("genre", [])) for a, b in pairs)
                      if pairs else 0.0),
        "serendipity": sum(n and r for n, r in zip(novel, relevant, strict=True)) / len(tracks),
        "opener": statistics.fmean(taste_affinity(t.get("genre", []), true_genres) for t in tracks[:3]),
    }


def evaluate(strategies: dict[str, Strategy] | None = None, runs: int = RUNS) -> dict[str, dict[str, float]]:
    """Mean metrics per strategy over every listener and seed."""
    strategies = strategies or STRATEGIES
    catalog_size = len(cq.ARTISTS) * cq.ALBUMS_PER_ARTIST * cq.TRACKS_PER_ALBUM
    results: dict[str, dict[str, float]] = {}
    with pytest.MonkeyPatch.context() as patch:
        from tests.strategy_helpers import patch_everywhere
        patch_everywhere(patch, "call_api", cq.fake_api)
        patch_everywhere(patch, "get_album_tracks", cq.fake_album_tracks)
        patch_everywhere(patch, "search_artist", cq.fake_search_artist)
        for strategy, run in strategies.items():
            rows: list[dict[str, float]] = []
            reached: set[str] = set()
            for name in LISTENERS:
                other = next(n for n in LISTENERS if n != name)
                for seed in range(runs):
                    hidden = hidden_artists(name, seed)
                    se.USER_FILTERS.clear()
                    se.USER_FILTERS.update(user_filters({"excluded_artists": [cq.EXCLUDED_ARTIST]}, cq.HEARD_LAST_WEEK))
                    tracks = run(visible_profile(name, hidden), visible_profile(other, set()), random.Random(seed))
                    reached.update(t["id"] for t in tracks)
                    rows.append(score_list(tracks, name, hidden))
            se.USER_FILTERS.clear()
            means = {m: statistics.fmean(r[m] for r in rows) for m in METRICS if m != "coverage"}
            means["coverage"] = len(reached) / catalog_size
            results[strategy] = {m: round(v, 3) for m, v in means.items()}
    return results


def regressions(current: dict, baseline: dict, tolerance: float = TOLERANCE) -> list[str]:
    """Gated metrics that dropped by more than `tolerance` against the baseline."""
    found = []
    for strategy, base in baseline.items():
        for metric in GATED:
            before, now = base.get(metric), current.get(strategy, {}).get(metric)
            if before is not None and now is not None and before - now > tolerance:
                found.append(f"{strategy}.{metric}: {before:.3f} -> {now:.3f} (down {before - now:.3f})")
    return found


def render(current: dict, baseline: dict | None) -> str:
    width = max(len(s) for s in current)
    lines = [f"{'strategy':<{width}}  " + "  ".join(f"{m:>13}" for m in METRICS)]
    for strategy, values in current.items():
        cells = []
        for metric in METRICS:
            now, before = values[metric], (baseline or {}).get(strategy, {}).get(metric)
            cells.append(f"{now:>6.3f} ({now - before:+.2f})" if before is not None else f"{now:>6.3f}        ")
        lines.append(f"{strategy:<{width}}  " + "  ".join(cells))
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Offline evaluation of the playlist strategies.")
    parser.add_argument("--update-baseline", action="store_true", help="Write the current numbers as the baseline")
    parser.add_argument("--json", action="store_true", help="Print the results as JSON instead of a table")
    args = parser.parse_args(argv)

    with contextlib.redirect_stderr(io.StringIO()):  # the strategies narrate their progress on stderr
        current = evaluate()
    baseline = json.loads(BASELINE_PATH.read_text()) if BASELINE_PATH.exists() else None
    if args.json:
        print(json.dumps(current, indent=2))
    else:
        print(f"{len(LISTENERS)} listeners x {RUNS} seeds, {int(HOLD_OUT * 100)}% of true artists hidden, "
              f"lists of {LIST_SIZE}. Change vs baseline in brackets.\n")
        print(render(current, baseline))
    if args.update_baseline:
        BASELINE_PATH.write_text(json.dumps(current, indent=2) + "\n")
        print(f"\nBaseline written to {BASELINE_PATH}", file=sys.stderr)
        return 0
    if baseline is None:
        print("\nNo baseline yet: run with --update-baseline to record one.", file=sys.stderr)
        return 0
    bad = regressions(current, baseline)
    if bad:
        print(f"\nREGRESSION (more than {TOLERANCE} below the baseline):", file=sys.stderr)
        print("\n".join(f"  {line}" for line in bad), file=sys.stderr)
        return 1
    print(f"\nNo gated metric dropped more than {TOLERANCE} below the baseline.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
