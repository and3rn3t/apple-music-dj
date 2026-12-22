"""With tied energies the wave arc keeps the best tracks in the prominent slots (#150)."""

from strategies.sequencing import sequence_tracks


def _tracks(prefix: str, n: int, genre: str = "Alternative") -> list[dict]:
    """Tracks in score order (best first), each on its own album and artist."""
    return [{"id": f"{prefix}{i}", "name": f"{prefix}{i}", "artist": f"{prefix}A{i}", "album": f"{prefix}Al{i}",
             "genre": [genre]} for i in range(n)]


def _names(tracks: list[dict]) -> list[str]:
    return [t["name"] for t in sequence_tracks(tracks)]


def test_flat_energy_opens_with_the_best_track_and_never_closes_with_it():
    names = _names(_tracks("rank", 12))
    assert names[0] == "rank0"
    assert names[5] == "rank1"       # the peak slot goes to the next best
    assert names[-1] == "rank11"     # the weakest pick closes
    assert sorted(names) == sorted(f"rank{i}" for i in range(12))


def test_flat_energy_keeps_the_top_three_out_of_the_wind_down():
    names = _names(_tracks("rank", 12))
    assert not {"rank0", "rank1", "rank2"} & set(names[-3:])


def test_each_energy_level_keeps_its_best_track_in_its_most_prominent_slot():
    ordered = sequence_tracks(_tracks("loud", 3, "Metal") + _tracks("calm", 3, "Ambient"))
    names = [t["name"] for t in ordered]
    assert names == ["calm0", "loud1", "loud0", "loud2", "calm1", "calm2"]
    assert [t["energy"] for t in ordered] == [0.1, 0.95, 0.95, 0.95, 0.1, 0.1]


def test_ascending_and_descending_arcs_keep_input_order_for_ties():
    tracks = _tracks("rank", 6)
    assert [t["name"] for t in sequence_tracks(tracks, arc="ascending")] == [f"rank{i}" for i in range(6)]
    assert [t["name"] for t in sequence_tracks(_tracks("rank", 6), arc="descending")] == [f"rank{i}" for i in range(5, -1, -1)]
