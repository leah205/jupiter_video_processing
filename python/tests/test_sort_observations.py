from datetime import datetime, timedelta

import pytest

from python.sort_observations import sort_obskeys

FILE_ORDER = [
    "889",
    "656",
    "632",
    "620",
    "647",
    "647",
    "620",
    "632",
    "656",
    "685",
    "550",
    "450",
]


def make_obs_tuples(
    start_time, positions, interval=120, as_str=False, filter_order=FILE_ORDER
):
    start = datetime.strptime(start_time, "%Y-%m-%d-%H%M")
    tuples = []
    for pos in positions:
        ts = start + timedelta(seconds=pos * interval)
        ts_val = ts.strftime("%Y-%m-%d-%H%M") if as_str else ts
        tuples.append((ts_val, filter_order[pos]))
    return tuples


def test_empty_input():
    assert sort_obskeys(FILE_ORDER, []) == []


def test_single_tuple():
    obs = make_obs_tuples("2026-03-18-0200", [5])
    assert sort_obskeys(FILE_ORDER, obs) == [obs]


def test_all_filters_present():
    obs = make_obs_tuples("2026-03-18-0200", range(len(FILE_ORDER)))
    result = sort_obskeys(FILE_ORDER, obs)
    assert result == [obs]


@pytest.mark.parametrize(
    "missing",
    [
        [0],
        [11],
        [3],
        [4],
        [5],
        [4, 5],
        [1, 3, 7],
        [0, 5, 11],
        list(range(1, 11)),
    ],
)
def test_missing_filters_single_observation(missing):
    present = [i for i in range(len(FILE_ORDER)) if i not in missing]
    obs = make_obs_tuples("2026-03-18-0200", present)

    result = sort_obskeys(FILE_ORDER, obs)
    assert result == [obs]


def test_ambiguous_start_repeated_filter():
    # Positions 6 ("620") and 7 ("632") are 120s apart.
    # A greedy start at pos 3 ("620") would fail to match pos 7 ("632") at +120s.
    obs = make_obs_tuples("2026-03-18-0200", [6, 7])
    result = sort_obskeys(FILE_ORDER, obs)

    assert result == [obs]


def test_ambiguous_consecutive_duplicate_start():
    # Positions 5 ("647") and 6 ("620") are 120s apart.
    obs = make_obs_tuples("2026-03-18-0200", [5, 6, 7])
    result = sort_obskeys(FILE_ORDER, obs)
    assert result == [obs]


def test_prefers_sequence_match_over_temporal_closeness():
    # From pos 1 ("656") at t=0:
    # - t=410s ("647") could match pos 4 (steps=3, ideal=360, err=50)
    #   or pos 5 (steps=4, ideal=480, err=70), both within [100k, 140k].
    # - t=530s ("620") is 120s later, which ONLY continues from pos 5 -> pos 6!
    t0 = datetime(2026, 3, 18, 2, 0, 0)
    obs = [
        (t0, "656"),
        (t0 + timedelta(seconds=410), "647"),
        (t0 + timedelta(seconds=530), "620"),
    ]
    result = sort_obskeys(FILE_ORDER, obs)
    assert result == [obs]


def test_multiple_observations_with_large_gap():
    obs1 = make_obs_tuples("2026-03-18-0200", [0, 1, 2, 9, 11])
    obs2 = make_obs_tuples("2026-03-18-0400", [1, 4, 5, 10])
    result = sort_obskeys(FILE_ORDER, obs1 + obs2)
    assert result == [obs1, obs2]


def test_back_to_back_observations_wrap_around():
    obs1 = make_obs_tuples("2026-03-18-0200", range(len(FILE_ORDER)))
    # Second observation starts 120s after the last filter of obs1
    obs2 = make_obs_tuples("2026-03-18-0224", range(len(FILE_ORDER)))
    result = sort_obskeys(FILE_ORDER, obs1 + obs2)
    assert result == [obs1, obs2]


@pytest.mark.parametrize(
    "pos_a,pos_b,gap,should_group",
    [
        (0, 1, 100, True),
        (0, 1, 20, True),
        (0, 1, 240, False),
        (0, 1, 140, True),
        (0, 2, 200, True),
        (0, 2, 280, True),
        (4, 5, 100, True),
        (4, 5, 140, True),
        (4, 5, 300, False),
    ],
)
def test_tolerance_boundaries(pos_a, pos_b, gap, should_group):
    t0 = datetime(2026, 3, 18, 2, 0, 0)
    obs = [
        (t0, FILE_ORDER[pos_a]),
        (t0 + timedelta(seconds=gap), FILE_ORDER[pos_b]),
    ]
    result = sort_obskeys(FILE_ORDER, obs, 120, 60)
    if should_group:
        assert result == [obs]
    else:
        assert result == [[obs[0]], [obs[1]]]


def test_string_timestamps_from_parse_png_dir():
    obs = make_obs_tuples("2026-03-18-0236", [1, 2, 4, 5, 11], as_str=True)
    obs2 = make_obs_tuples("2026-03-18-0700", [1, 8, 9], as_str=True)
    result = sort_obskeys(FILE_ORDER, obs + obs2)
    assert result == [obs, obs2]
    # Verify original string tuples are preserved
    assert isinstance(result[0][0][0], str)


def test_unknown_filter_is_preserved_as_single_observation():
    t0 = datetime(2026, 3, 18, 2, 0, 0)
    obs = [
        (t0, "656"),
        (t0 + timedelta(seconds=120), "999"),
        (t0 + timedelta(seconds=240), "632"),
    ]
    result = sort_obskeys(FILE_ORDER, obs)
    assert result == [[obs[0]], [obs[1]], [obs[2]]]
    flattened = [item for group in result for item in group]
    assert flattened == obs


def test_custom_expected_gap_and_tolerance():
    t0 = datetime(2026, 3, 18, 2, 0, 0)
    obs = [
        (t0, "889"),
        (t0 + timedelta(seconds=65), "656"),
        (t0 + timedelta(seconds=195), "620"),
    ]
    result = sort_obskeys(FILE_ORDER, obs, expected_gap=60, tolerance=10)
    assert result == [obs]


def test_single_filter():
    t0 = datetime(2026, 3, 18, 2, 0, 0)
    obs = [
        (t0, "647"),
        (t0 + len(FILE_ORDER) * timedelta(seconds=120), "647"),
        (t0 + 2 * len(FILE_ORDER) * timedelta(seconds=120), "647"),
    ]
    result = sort_obskeys(FILE_ORDER, obs)
    assert result == [[obs[0]], [obs[1]], [obs[2]]]
    flattened = [item for group in result for item in group]
    assert flattened == obs
