"""
SENG 331 - P03: model validation and replication analysis.

Public API
----------
    make_params(n_order_takers=3, drive_ratio=None) -> dict
    theoretical_utilization(params) -> dict
    run_replications(params, n, seed_start=0) -> pandas.DataFrame
    confidence_interval(x, conf=0.95) -> (mean, half_width)
    required_replications(x, rel_beta=0.10, conf=0.95) -> int
    replication_study(params, n0=20, rel_beta=0.10, conf=0.95, max_n=1000) -> (table, replications)
    validation_table(df, params) -> pandas.DataFrame
"""

import copy
import math

import numpy as np
import pandas as pd
from scipy import stats

from model import DEFAULT_PARAMS, run_simulation
from metrics import compute_metrics

# Total arrival rate of the base scenario (walk-in + drive-thru), customers/min.
TOTAL_RATE = 1 / 2.5 + 1 / 3

QUEUES = ("order", "walkin_fulfill", "drive_fulfill")


def make_params(n_order_takers=3, drive_ratio=None):
    """Copy of DEFAULT_PARAMS with the given order-taker count.

    If drive_ratio p is given, the total arrival rate stays TOTAL_RATE and a
    fraction p of it goes to the drive-thru.
    """
    params = copy.deepcopy(DEFAULT_PARAMS)
    params["n_order_takers"] = n_order_takers
    if drive_ratio is not None:
        p = drive_ratio
        if not 0 < p < 1:
            raise ValueError(f"drive_ratio must be in (0, 1), got {p}")
        params["walkin_mean_iat"] = 1 / (TOTAL_RATE * (1 - p))
        params["drive_mean_iat"] = 1 / (TOTAL_RATE * p)
    return params


def theoretical_utilization(params):
    """Offered load per server, rho = lambda * E[S] / c, for each station."""
    lam_w = 1 / params["walkin_mean_iat"]
    lam_d = 1 / params["drive_mean_iat"]
    ot = params["order_time"]
    e_order = (ot["low"] + ot["mode"] + ot["high"]) / 3    # triangular mean
    e_fulfill = params["fulfill_time"]["mean"]
    return {
        "order": (lam_w + lam_d) * e_order / params["n_order_takers"],
        "walkin_fulfill": lam_w * e_fulfill / params["n_walkin_workers"],
        "drive_fulfill": lam_d * e_fulfill / params["n_drive_workers"],
    }


def _flatten(d, prefix=""):
    """Flatten nested dicts into {"a.b": value}."""
    out = {}
    for k, v in d.items():
        key = f"{prefix}{k}"
        if isinstance(v, dict):
            out.update(_flatten(v, key + "."))
        else:
            out[key] = v
    return out


def run_replications(params, n, seed_start=0):
    """Run n replications (seeds seed_start..seed_start+n-1); one row per run."""
    rows = []
    for i in range(n):
        seed = seed_start + i
        raw = run_simulation(params, seed=seed)
        row = {"seed": seed, "end_time": float(raw["end_time"])}
        row.update(_flatten(compute_metrics(raw, params)))
        rows.append(row)
    return pd.DataFrame(rows)


def confidence_interval(x, conf=0.95):
    """t-based confidence interval: returns (mean, half_width)."""
    x = np.asarray(x, dtype=float)
    n = len(x)
    mean = x.mean()
    if n < 2:
        return mean, math.nan
    t = stats.t.ppf((1 + conf) / 2, n - 1)
    return mean, t * x.std(ddof=1) / math.sqrt(n)


def required_replications(x, rel_beta=0.10, conf=0.95):
    """Replications needed so that half_width <= rel_beta * mean."""
    x = np.asarray(x, dtype=float)
    n0 = len(x)
    mean = x.mean()
    if mean == 0:
        return n0
    t = stats.t.ppf((1 + conf) / 2, n0 - 1)
    return math.ceil((t * x.std(ddof=1) / (rel_beta * mean)) ** 2)


def replication_study(params, n0=20, rel_beta=0.10, conf=0.95, max_n=1000):
    """Sequential replication procedure.

    Start with n0 runs. Each iteration computes required_n for every queue
    from the current sample (t_{n-1}, s, mean), extends to
    max(n, largest required_n) runs by continuing from the next unused seed,
    and stops once every queue has rel_error <= rel_beta (or n reaches max_n).

    Returns (summary table, DataFrame of all final replications).
    """
    cols = {q: f"avg_delay.{q}" for q in QUEUES}
    df = run_replications(params, n0, seed_start=0)
    pilot = df.copy()
    iterations = 0

    while True:
        iterations += 1
        n = len(df)
        rel = {}
        for q, c in cols.items():
            m, h = confidence_interval(df[c], conf)
            rel[q] = h / m if m else math.nan
        if all(r <= rel_beta for r in rel.values()) or n >= max_n:
            break
        required = {q: required_replications(df[c], rel_beta, conf) for q, c in cols.items()}
        # Grow by at least one run so the loop always makes progress.
        n_next = min(max_n, max(n + 1, max(required.values())))
        extra = run_replications(params, n_next - n, seed_start=n)
        df = pd.concat([df, extra], ignore_index=True)

    pilot_required = {q: required_replications(pilot[c], rel_beta, conf) for q, c in cols.items()}
    rows = []
    for q, c in cols.items():
        m0, h0 = confidence_interval(pilot[c], conf)
        m, h = confidence_interval(df[c], conf)
        rows.append({
            "queue": q,
            "n0_mean": m0,
            "n0_half_width": h0,
            "required_n": pilot_required[q],
            "final_n": len(df),
            "iterations": iterations,
            "final_mean": m,
            "final_half_width": h,
            "rel_error": h / m if m else math.nan,
        })
    return pd.DataFrame(rows), df


def validation_table(df, params, conf=0.95):
    """Theoretical and drain-adjusted rho vs. simulated mean utilization (with CI)."""
    rho = theoretical_utilization(params)
    # Utilization is averaged over [0, end_time], but arrivals stop at sim_time,
    # so scale rho by the fraction of the run that has arrivals (drain effect).
    scale = params["sim_time"] / df["end_time"].mean()
    rows = []
    for q in QUEUES:
        m, h = confidence_interval(df[f"utilization.{q}"], conf)
        rows.append({
            "station": q,
            "theoretical_rho": rho[q],
            "sim_mean": m,
            "sim_half_width": h,
            "ci_low": m - h,
            "ci_high": m + h,
            "abs_diff": m - rho[q],
            "adjusted_rho": rho[q] * scale,
            "adj_abs_diff": m - rho[q] * scale,
        })
    return pd.DataFrame(rows)


if __name__ == "__main__":
    pd.set_option("display.width", 200)
    base = make_params()
    table, reps = replication_study(base)
    print(table.round(3).to_string(index=False))
    print()
    print(validation_table(reps, base).round(3).to_string(index=False))
