from collections import defaultdict
from datetime import datetime


def _parse_timestamp(value):
    """Convert a datetime or formatted timestamp string into a datetime object."""
    if isinstance(value, datetime):
        return value
    if isinstance(value, str):
        try:
            return datetime.strptime(value, "%Y-%m-%d-%H%M")
        except ValueError:
            return datetime.fromisoformat(value)
    raise TypeError(f"Unsupported timestamp type: {type(value).__name__}")


def _state_rank(obs_count, total_error, continued, prev_p):
    """Order DP transitions: fewest observations, lowest time error, prefer continuing."""
    prev_rank = float("inf") if prev_p is None else prev_p
    return (obs_count, total_error, 0 if continued else 1, prev_rank)


def sort_obskeys(filter_order, obs_list, expected_gap=120, tolerance=240):
    """
    Group timestamped filter tuples into observations using sequence alignment.

    Parameters
    ----------
    filter_order : list[str]
        Expected sequence of filter names within a complete observation.
        Filter names may appear multiple times (including consecutively).
    obs_list : list[tuple[datetime | str, str]]
        Tuples of (timestamp, filter_name) sorted in ascending timestamp order.
    expected_gap : float, optional
        Expected time in seconds between adjacent positions in filter_order
        (default 120).
    tolerance : float, optional
        Allowed deviation in seconds per step in filter_order (default 20).
        A jump of k steps permits gaps in
        [k * (expected_gap - tolerance), k * (expected_gap + tolerance)].

    Returns
    -------
    list[list[tuple[datetime | str, str]]]
        Observations as lists of (timestamp, filter_name) tuples in chronological order.
    """
    if not obs_list:
        return []

    max_step = expected_gap + tolerance

    filter_positions = defaultdict(list)
    for idx, filt in enumerate(filter_order):
        filter_positions[filt].append(idx)

    timestamps = [_parse_timestamp(ts) for ts, _ in obs_list]

    # dp[i][pos] = (obs_count, total_error, prev_pos, continued_from_prev)
    dp = []

    first_positions = filter_positions.get(obs_list[0][1]) or [None]
    dp.append({pos: (1, 0.0, None, False) for pos in first_positions})

    for i in range(1, len(obs_list)):
        gap = (timestamps[i] - timestamps[i - 1]).total_seconds()
        prev_dp = dp[i - 1]

        best_prev_pos, best_prev_state = min(
            prev_dp.items(),
            key=lambda item: (
                item[1][0],
                item[1][1],
                float("inf") if item[0] is None else item[0],
            ),
        )

        curr_positions = filter_positions.get(obs_list[i][1]) or [None]
        curr_dp = {}

        for pos in curr_positions:
            # Option 1: start a new observation at this tuple.
            best_cand = (
                best_prev_state[0] + 1,
                best_prev_state[1],
                best_prev_pos,
                False,
            )

            # Option 2: continue the active observation from an earlier filter_order slot.
            if pos is not None:
                for prev_pos, prev_state in prev_dp.items():
                    if prev_pos is None or prev_pos >= pos:
                        continue
                    steps = pos - prev_pos
                    if gap <= max_step * steps:
                        err = abs(gap - expected_gap * steps)
                        cand = (
                            prev_state[0],
                            prev_state[1] + err,
                            prev_pos,
                            True,
                        )
                        if _state_rank(*cand) < _state_rank(*best_cand):
                            best_cand = cand

            curr_dp[pos] = best_cand

        dp.append(curr_dp)

    curr_pos = min(
        dp[-1].keys(),
        key=lambda pos: (
            dp[-1][pos][0],
            dp[-1][pos][1],
            float("inf") if pos is None else pos,
        ),
    )

    continued_flags = [False] * len(obs_list)
    for i in range(len(obs_list) - 1, 0, -1):
        _, _, prev_pos, continued = dp[i][curr_pos]
        continued_flags[i] = continued
        curr_pos = prev_pos

    observations = []
    for i, item in enumerate(obs_list):
        if i == 0 or not continued_flags[i]:
            observations.append([item])
        else:
            observations[-1].append(item)

    return observations


# generates obskeys for each observation
def labelObservations(observations):
    """
    Builds object with obskeys for observations and identifies incomplete obskeys
    Parameters:
    observations(array): array of filename arrays(max 11) (observations) ascending date
    Returns:
    object: contains data property with each file array assigned to unique obskey and
    incomplete property with obskeys with incomplete file arrays

    """
    labeledObs = {}
    incompleteObs = []
    for index, obs in enumerate(observations):
        date = obs[0][0][:10]

        label = date.replace("-", "") + "UT" + chr(ord("a") + index)
        labeledObs[label] = obs
        if len(obs) < 11:
            incompleteObs.append(label)

    return {"data": labeledObs, "incomplete": incompleteObs}
