"""
SENG 331 - P03: performance metrics computed from a model result.

Public API
----------
    compute_metrics(raw, params) -> dict

`raw` is the dictionary returned by model.run_simulation() / model.fake_result().
Customer-based metrics (delays, time in system) are averages over customers.
Time-based metrics (avg_q, utilization, avg_num_in_system) are time averages
of the step-function timeseries over [0, end_time].
"""

import math

from model import DEFAULT_PARAMS, STATIONS, CUSTOMER_TYPES

SERVER_KEYS = {
    "order": "n_order_takers",
    "walkin_fulfill": "n_walkin_workers",
    "drive_fulfill": "n_drive_workers",
}


def time_average(series, end_time):
    """Time average of a right-continuous step function over [0, end_time].

    Each value holds until the time of the next tuple; the last value holds
    until end_time. Tuples sharing a time contribute zero width, so only the
    last value at an instant counts.
    """
    if end_time <= 0:
        return 0.0
    area = 0.0
    for i, (t, value) in enumerate(series):
        t_next = series[i + 1][0] if i + 1 < len(series) else end_time
        start, stop = max(t, 0.0), min(t_next, end_time)
        if stop > start:
            area += value * (stop - start)
    return area / end_time


def _mean(values):
    return sum(values) / len(values) if values else math.nan


def compute_metrics(raw, params=None):
    """Compute the summary metrics of one simulation run. params is not changed."""
    params = params or {}
    customers = [c for c in raw["customers"] if c["fulfill_end"] is not None]
    end_time = float(raw["end_time"])
    ts = raw["timeseries"]

    if not customers or end_time == 0:
        zero = {s: 0.0 for s in STATIONS}
        return {
            "avg_delay": dict(zero),
            "order_delay_by_type": {t: 0.0 for t in CUSTOMER_TYPES},
            "avg_q": dict(zero),
            "utilization": dict(zero),
            "avg_time_in_system": {"walkin": 0.0, "drive": 0.0, "all": 0.0},
            "avg_num_in_system": 0.0,
            "n_served": {t: 0 for t in CUSTOMER_TYPES},
        }

    by_type = {t: [c for c in customers if c["type"] == t] for t in CUSTOMER_TYPES}

    def order_delay(c):
        return c["order_start"] - c["arrive"]

    def fulfill_delay(c):
        return c["fulfill_start"] - c["order_end"]

    def time_in_system(c):
        return c["fulfill_end"] - c["arrive"]

    avg_q = {s: time_average(ts["Q"][s], end_time) for s in STATIONS}
    avg_b = {s: time_average(ts["B"][s], end_time) for s in STATIONS}
    servers = {s: params.get(key, DEFAULT_PARAMS[key]) for s, key in SERVER_KEYS.items()}

    return {
        "avg_delay": {
            "order": _mean([order_delay(c) for c in customers]),
            "walkin_fulfill": _mean([fulfill_delay(c) for c in by_type["walkin"]]),
            "drive_fulfill": _mean([fulfill_delay(c) for c in by_type["drive"]]),
        },
        "order_delay_by_type": {
            t: _mean([order_delay(c) for c in by_type[t]]) for t in CUSTOMER_TYPES
        },
        "avg_q": avg_q,
        "utilization": {s: avg_b[s] / servers[s] for s in STATIONS},
        "avg_time_in_system": {
            "walkin": _mean([time_in_system(c) for c in by_type["walkin"]]),
            "drive": _mean([time_in_system(c) for c in by_type["drive"]]),
            "all": _mean([time_in_system(c) for c in customers]),
        },
        "avg_num_in_system": time_average(ts["L"], end_time),
        "n_served": {t: len(by_type[t]) for t in CUSTOMER_TYPES},
    }
