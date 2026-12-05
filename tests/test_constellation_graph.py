"""Constellation ranks candidate artists on the similar-artists graph (#157)."""

import random

import pytest

import strategy_engine as se
from strategies.constellation import _names, _rank_weight, _seed_weights
from tests.strategy_helpers import patch_everywhere
from tests.test_strategy_engine import _artist, _song, _top

# Seeds A (heavy), B (medium) and C (light); all Alternative. Similar lists, best match first:
#   A -> X, Y, Z    B -> X, W    C -> Q
# X is named by both A and B (convergent); Y only by A. Two hops out: X -> F1, Y(adjacent), A(a seed);
# Y -> F2, X(adjacent). Jazz Neighbour is a 1-hop artist of A whose genre differs from the seeds'.
GRAPH = {
    "A": ["X", "Y", "JZ", "Z"], "B": ["X", "W"], "C": ["Q"],
    "X": ["F1", "Y", "A"], "Y": ["F2", "X"], "F1": [], "F2": [],
}
NAMES = {"A": "Seed A", "B": "Seed B", "C": "Seed C", "X": "Convergent", "Y": "Single", "Z": "Plain Z", "W": "Plain W",
         "Q": "Light Q", "JZ": "Jazz Neighbour", "F1": "Far One", "F2": "Far Two"}
GENRES = {"JZ": ("Jazz",)}
PROFILE = {
    "top_artists": [{"name": "Seed A", "id": "A", "play_weight": 0.30}, {"name": "Seed B", "id": "B", "play_weight": 0.20},
                    {"name": "Seed C", "id": "C", "play_weight": 0.05}],
    "genre_distribution": [{"genre": "Alternative", "weight": 1.0}],
}


def make_api(graph: dict = GRAPH, calls: list | None = None):
    def api(cmd, *args, **kwargs):
        if calls is not None:
            calls.append((cmd, *args[1:]))
        if cmd == "artist-detail":
            return {"data": [_artist(args[1], NAMES[args[1]], genres=("Alternative",))]}
        if cmd == "similar-artists":
            return {"data": [_artist(n, NAMES[n], genres=GENRES.get(n, ("Alternative",))) for n in graph.get(args[1], [])]}
        if cmd == "artist-top":
            return _top([_song(f"{args[1]}-{k}", f"{NAMES[args[1]]} {k}", NAMES[args[1]],
                               genres=GENRES.get(args[1], ("Alternative",))) for k in range(3)])
        return None
    return api


def run(monkeypatch, profile: dict = PROFILE, size: int = 20, graph: dict = GRAPH, calls: list | None = None):
    patch_everywhere(monkeypatch, "call_api", make_api(graph, calls))
    return se.strategy_constellation(profile, "us", target_size=size, rng=random.Random(1))


def by_zone(tracks: list[dict]) -> dict[str, list[str]]:
    zones: dict[str, list[str]] = {"familiar": [], "expansion": [], "frontier": []}
    for t in tracks:
        if t["artist"] not in zones[t["zone"]]:
            zones[t["zone"]].append(t["artist"])
    return zones


def test_a_convergent_artist_outranks_a_single_seed_artist(monkeypatch):
    familiar = by_zone(run(monkeypatch))["familiar"]
    assert familiar.index("Convergent") < familiar.index("Single")


def test_the_frontier_holds_only_two_hop_artists(monkeypatch):
    zones = by_zone(run(monkeypatch))
    assert set(zones["frontier"]) == {"Far One", "Far Two"}
    one_hop = {"Convergent", "Single", "Plain Z", "Plain W", "Light Q", "Jazz Neighbour"}
    assert not one_hop & set(zones["frontier"])           # adjacent to a seed: never a frontier
    assert "Seed A" not in sum(zones.values(), [])         # a seed is not a discovery


def test_one_hop_of_a_light_seed_or_with_another_sound_is_expansion_not_familiar(monkeypatch):
    zones = by_zone(run(monkeypatch))
    assert "Light Q" in zones["expansion"]                 # only the lightest seed points to it
    assert "Jazz Neighbour" in zones["expansion"]          # a heavy seed's neighbour, but a different genre
    assert {"Convergent", "Single"} <= set(zones["familiar"])


def test_the_playlist_keeps_its_gradient_order(monkeypatch):
    order = {"familiar": 0, "expansion": 1, "frontier": 2}
    zones = [order[t["zone"]] for t in run(monkeypatch)]
    assert zones == sorted(zones)


def test_reasons_name_the_fans_who_agree(monkeypatch):
    tracks = {t["artist"]: t["reason"] for t in run(monkeypatch)}
    assert tracks["Convergent"] == "Liked by fans of Seed A and Seed B — familiar zone."
    assert tracks["Single"] == "Liked by fans of Seed A — familiar zone."
    assert tracks["Far One"].startswith("Two steps out: fans of Convergent also like it")


def test_a_library_artist_is_never_a_discovery_even_two_hops_out(monkeypatch):
    profile = {**PROFILE, "library_artist_names": ["Far One", "Plain W"]}
    names = {t["artist"] for t in run(monkeypatch, profile)}
    assert not names & {"Far One", "Plain W"}


def test_songs_are_fetched_only_for_the_best_artists_of_each_zone(monkeypatch):
    extras = {f"E{i}": f"Extra {i}" for i in range(20)}
    for key, name in extras.items():
        monkeypatch.setitem(NAMES, key, name)
    graph = {**GRAPH, "A": ["X", "Y", "Z", *extras]}
    calls: list = []
    run(monkeypatch, size=6, graph=graph, calls=calls)
    fetched = [c for c in calls if c[0] == "artist-top"]
    assert 0 < len(fetched) < 15                           # 24 one-hop candidates, but only the best few are fetched


def test_a_playlist_without_similar_artists_is_empty_not_an_error(monkeypatch):
    assert run(monkeypatch, graph={}) == []


def test_internal_fields_never_leak(monkeypatch):
    for t in run(monkeypatch):
        assert not {k for k in t if k.startswith("_")}


class TestHelpers:
    def test_rank_weight_falls_down_the_list(self):
        assert _rank_weight(0, 4) == 1.0 and _rank_weight(3, 4) == pytest.approx(0.4)

    def test_names_reads_naturally_and_stops_at_three(self):
        assert _names(["A"]) == "A" and _names(["A", "B"]) == "A and B"
        assert _names(["A", "B", "C", "D"]) == "A, B and C"

    def test_seed_weights_are_relative_to_the_heaviest_with_a_rank_fallback(self):
        assert _seed_weights([{"play_weight": 0.2}, {"play_weight": 0.1}]) == [1.0, 0.5]
        assert _seed_weights([{}, {}, {}]) == [1.0, 0.5, pytest.approx(1 / 3)]
        assert _seed_weights([]) == []
