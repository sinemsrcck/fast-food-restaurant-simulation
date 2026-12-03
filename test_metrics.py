import math

import pytest

from metrics import compute_metrics, time_average
from model import DEFAULT_PARAMS, STATIONS, fake_result, run_simulation

# ---------------------------------------------------------------------------
# 1. Hand-built 3-customer run (1 server at every station)
# ---------------------------------------------------------------------------
#   cid type    arrive order_start order_end fulfill_start fulfill_end
#   0   walkin  0      0           2         2             6
#   1   drive   1      2           3         3             5
#   2   walkin  2      3           4         6             8
# At t=2 four events happen together: C0 order_end, C0 fulfill_start,
# C1 order_start, C2 arrive.  end_time = 8.
#
# Order delays: 0, 1, 1        -> avg 2/3; walkin (0+1)/2 = 0.5; drive 1
# Fulfill delays: walkin 0, 2  -> 1;       drive 0            -> 0
# Time in system: 6, 4, 6      -> walkin 6, drive 4, all 16/3
# Area under Q: order 2, walkin 2, drive 0     -> avg_q 0.25, 0.25, 0
# Area under B: order 4, walkin 6, drive 2     -> util 0.5, 0.75, 0.25
# Area under L: 1*1 + 2*1 + 3*3 + 2*1 + 1*2 = 16 -> avg_num_in_system 2

HAND_RAW = {
    "timeseries": {
        "Q": {
            "order": [(0.0, 0), (0.0, 1), (0.0, 0), (1.0, 1), (2.0, 0), (2.0, 1), (3.0, 0)],
            "walkin_fulfill": [(0.0, 0), (2.0, 1), (2.0, 0), (4.0, 1), (6.0, 0)],
            "drive_fulfill": [(0.0, 0), (3.0, 1), (3.0, 0)],
        },
        "B": {
            "order": [(0.0, 0), (0.0, 1), (2.0, 0), (2.0, 1), (3.0, 0), (3.0, 1), (4.0, 0)],
            "walkin_fulfill": [(0.0, 0), (2.0, 1), (6.0, 0), (6.0, 1), (8.0, 0)],
            "drive_fulfill": [(0.0, 0), (3.0, 1), (5.0, 0)],
        },
        "L": [(0.0, 0), (0.0, 1), (1.0, 2), (2.0, 3), (5.0, 2), (6.0, 1), (8.0, 0)],
    },
    "customers": [
        {"cid": 0, "type": "walkin", "arrive": 0.0, "order_start": 0.0, "order_end": 2.0,
         "fulfill_start": 2.0, "fulfill_end": 6.0},
        {"cid": 1, "type": "drive", "arrive": 1.0, "order_start": 2.0, "order_end": 3.0,
         "fulfill_start": 3.0, "fulfill_end": 5.0},
        {"cid": 2, "type": "walkin", "arrive": 2.0, "order_start": 3.0, "order_end": 4.0,
         "fulfill_start": 6.0, "fulfill_end": 8.0},
    ],
    "event_log": [],
    "end_time": 8.0,
}
ONE_SERVER = {"n_order_takers": 1, "n_walkin_workers": 1, "n_drive_workers": 1}


def test_hand_example():
    m = compute_metrics(HAND_RAW, ONE_SERVER)
    approx = pytest.approx
    assert m["avg_delay"] == approx({"order": 2 / 3, "walkin_fulfill": 1.0, "drive_fulfill": 0.0})
    assert m["order_delay_by_type"] == approx({"walkin": 0.5, "drive": 1.0})
    assert m["avg_q"] == approx({"order": 0.25, "walkin_fulfill": 0.25, "drive_fulfill": 0.0})
    assert m["utilization"] == approx({"order": 0.5, "walkin_fulfill": 0.75, "drive_fulfill": 0.25})
    assert m["avg_time_in_system"] == approx({"walkin": 6.0, "drive": 4.0, "all": 16 / 3})
    assert m["avg_num_in_system"] == approx(2.0)
    assert m["n_served"] == {"walkin": 2, "drive": 1}


def test_params_not_changed_and_defaults_used():
    params = {"n_order_takers": 1}
    m = compute_metrics(HAND_RAW, params)
    assert params == {"n_order_takers": 1}
    # walk-in workers fall back to DEFAULT_PARAMS
    assert m["utilization"]["walkin_fulfill"] == pytest.approx(0.75 / DEFAULT_PARAMS["n_walkin_workers"])


def test_empty_run_and_missing_type():
    empty = {"timeseries": {"Q": {s: [(0.0, 0)] for s in STATIONS},
                            "B": {s: [(0.0, 0)] for s in STATIONS},
                            "L": [(0.0, 0)]},
             "customers": [], "event_log": [], "end_time": 0.0}
    m = compute_metrics(empty, {})
    assert m["avg_num_in_system"] == 0.0
    assert all(v == 0.0 for v in m["avg_q"].values())
    assert m["n_served"] == {"walkin": 0, "drive": 0}

    only_walkin = dict(HAND_RAW, customers=[c for c in HAND_RAW["customers"] if c["type"] == "walkin"])
    m = compute_metrics(only_walkin, ONE_SERVER)
    assert math.isnan(m["avg_delay"]["drive_fulfill"])
    assert math.isnan(m["avg_time_in_system"]["drive"])
    assert m["n_served"]["drive"] == 0


def test_time_average_last_value_holds_to_end():
    assert time_average([(0.0, 0), (2.0, 3)], 4.0) == pytest.approx(1.5)


# ---------------------------------------------------------------------------
# 2. Little's-law style identities on real runs
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("seed", [1, 7, 42])
def test_area_equals_total_customer_time(seed):
    raw = run_simulation(DEFAULT_PARAMS, seed=seed)
    m = compute_metrics(raw, DEFAULT_PARAMS)
    T, cs = raw["end_time"], raw["customers"]

    total_tis = sum(c["fulfill_end"] - c["arrive"] for c in cs)
    assert m["avg_num_in_system"] * T == pytest.approx(total_tis, rel=1e-9)

    total_delay = {
        "order": sum(c["order_start"] - c["arrive"] for c in cs),
        "walkin_fulfill": sum(c["fulfill_start"] - c["order_end"] for c in cs if c["type"] == "walkin"),
        "drive_fulfill": sum(c["fulfill_start"] - c["order_end"] for c in cs if c["type"] == "drive"),
    }
    for s in STATIONS:
        assert m["avg_q"][s] * T == pytest.approx(total_delay[s], rel=1e-9)


# ---------------------------------------------------------------------------
# 3. fake_result: utilization range and server-count division
# ---------------------------------------------------------------------------

def test_fake_result_utilization():
    raw = fake_result(seed=3)
    m = compute_metrics(raw, DEFAULT_PARAMS)
    assert all(0.0 <= u <= 1.0 for u in m["utilization"].values())

    avg_busy = time_average(raw["timeseries"]["B"]["order"], raw["end_time"])
    for n in (2, 4):
        u = compute_metrics(raw, {"n_order_takers": n})["utilization"]["order"]
        assert u == pytest.approx(avg_busy / n)
