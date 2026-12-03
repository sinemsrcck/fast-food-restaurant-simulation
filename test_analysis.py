import math

import pandas as pd
import pytest

from analysis import (
    TOTAL_RATE,
    confidence_interval,
    make_params,
    replication_study,
    run_experiments,
    run_replications,
    theoretical_utilization,
    validation_table,
)
from model import DEFAULT_PARAMS


def test_make_params_default_is_copy():
    p = make_params()
    assert p == DEFAULT_PARAMS
    p["order_time"]["low"] = 99
    assert DEFAULT_PARAMS["order_time"]["low"] == 1


@pytest.mark.parametrize("ratio", [0.25, 0.5])
def test_make_params_drive_ratio(ratio):
    p = make_params(n_order_takers=4, drive_ratio=ratio)
    lam_w, lam_d = 1 / p["walkin_mean_iat"], 1 / p["drive_mean_iat"]
    assert p["n_order_takers"] == 4
    assert lam_w + lam_d == pytest.approx(TOTAL_RATE)
    assert lam_d / (lam_w + lam_d) == pytest.approx(ratio)


def test_theoretical_utilization_base():
    rho = theoretical_utilization(make_params())
    assert rho["order"] == pytest.approx(0.489, abs=1e-3)
    assert rho["walkin_fulfill"] == pytest.approx(1.0)
    assert rho["drive_fulfill"] == pytest.approx(0.833, abs=1e-3)


def test_confidence_interval_known_values():
    # x = [1,2,3,4,5]: mean 3, s = sqrt(2.5), t_{0.975,4} = 2.776445
    mean, hw = confidence_interval([1, 2, 3, 4, 5])
    assert mean == pytest.approx(3.0)
    assert hw == pytest.approx(2.776445 * math.sqrt(2.5) / math.sqrt(5), rel=1e-5)


def test_run_replications_shape_and_reproducible():
    params = make_params()
    params["sim_time"] = 60
    a = run_replications(params, 3, seed_start=7)
    b = run_replications(params, 3, seed_start=7)
    assert len(a) == 3
    assert list(a["seed"]) == [7, 8, 9]
    assert {"end_time", "avg_delay.order", "utilization.drive_fulfill"} <= set(a.columns)
    pd.testing.assert_frame_equal(a, b)


@pytest.mark.parametrize("ratio", [0, 1, -0.1, 1.5])
def test_make_params_bad_ratio(ratio):
    with pytest.raises(ValueError):
        make_params(drive_ratio=ratio)


def test_replication_study_sequential():
    params = make_params()
    params["sim_time"] = 60
    table, df = replication_study(params, n0=5, rel_beta=0.5, max_n=40)
    assert {"iterations", "final_n", "rel_error"} <= set(table.columns)
    n = len(df)
    assert 5 <= n <= 40
    assert list(df["seed"]) == list(range(n))          # seeds continue, no restarts
    assert (table["final_n"] == n).all()
    assert (table["iterations"] >= 1).all()
    assert n == 40 or (table["rel_error"] <= 0.5).all()


def test_validation_table_adjusted_rho():
    params = make_params()
    df = pd.DataFrame({
        "end_time": [500.0, 460.0],                    # mean 480 -> scale = sim_time / 480
        "utilization.order": [0.4, 0.5],
        "utilization.walkin_fulfill": [0.9, 1.0],
        "utilization.drive_fulfill": [0.8, 0.8],
    })
    params["sim_time"] = 240                           # scale = 0.5
    vt = validation_table(df, params).set_index("station")
    rho = theoretical_utilization(params)
    for s in rho:
        assert vt.loc[s, "adjusted_rho"] == pytest.approx(rho[s] * 0.5)
        assert vt.loc[s, "adj_abs_diff"] == pytest.approx(vt.loc[s, "sim_mean"] - rho[s] * 0.5)


def test_run_experiments_small(tmp_path):
    table = run_experiments(n0=2, sequential=False, csv_path=str(tmp_path / "exp.csv"))
    assert len(table) == 9
    for col in ("scenario", "n_order_takers", "drive_ratio",
                "avg_delay.order.mean", "avg_delay.order.hw", "avg_delay.order.rel_error",
                "avg_time_in_system.drive.mean", "utilization.walkin_fulfill.hw",
                "avg_q.drive_fulfill.mean", "end_time.mean"):
        assert col in table.columns
    assert sorted(table["drive_ratio"].round(3).unique()) == [0.25, 0.455, 0.5]
    assert table["scenario"].str.contains("(base)", regex=False).sum() == 1
    assert (tmp_path / "exp.csv").exists()
    assert (table["n"] == 2).all()


def test_run_experiments_sequential_bounds():
    table = run_experiments(n0=3, rel_beta=0.5, max_n=6, csv_path=None, verbose=False)
    assert len(table) == 9
    assert table["n"].nunique() == 1                   # common n for all scenarios
    assert 3 <= table["n"].iloc[0] <= 6
