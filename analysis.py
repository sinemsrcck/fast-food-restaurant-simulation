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
    run_experiments(n0=201, rel_beta=0.10, conf=0.95, max_n=1000, sequential=True) -> pandas.DataFrame
    plot_factor_effects(table, outdir="results") -> list of PNG paths
    compact_table(table) -> pandas.DataFrame
"""

import copy
import math
import os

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


# ---------------------------------------------------------------------------
# Factor experiments
# ---------------------------------------------------------------------------

ORDER_TAKERS = (2, 3, 4)
DRIVE_RATIOS = (0.25, None, 0.50)     # None = base scenario (drive share ~45%)
BASE_DRIVE_RATIO = (1 / DEFAULT_PARAMS["drive_mean_iat"]) / TOTAL_RATE

EXPERIMENT_METRICS = (
    [f"avg_delay.{q}" for q in QUEUES]
    + ["avg_time_in_system.walkin", "avg_time_in_system.drive"]
    + [f"utilization.{q}" for q in QUEUES]
    + [f"avg_q.{q}" for q in QUEUES]
    + ["end_time"]
)


def _scenario_label(c, ratio, is_base):
    label = f"c={c}, DT={ratio * 100:.0f}%"
    return label + " (base)" if is_base and c == DEFAULT_PARAMS["n_order_takers"] else label


def run_experiments(n0=201, rel_beta=0.10, conf=0.95, max_n=1000, sequential=True,
                    seed_start=0, csv_path="results/experiments.csv", verbose=True):
    """Run the 3 x 3 factor grid (order takers x drive-thru share).

    Every scenario uses the same seeds (common random numbers) and the same n.
    With sequential=True, n starts at n0 and grows in rounds: each round computes
    required_n for every scenario x queue average delay, sets the common n to
    max(current n + 1, largest required_n) (capped at max_n), and adds the missing
    replications to all scenarios from the next unused seed. It stops once every
    rel_error <= rel_beta or n reaches max_n. With sequential=False, n = n0.

    One row per scenario with mean and CI half width of each metric; delays also
    get rel_error. Saved to csv_path (skipped if csv_path is None).
    """
    scenarios = [(c, ratio) for c in ORDER_TAKERS for ratio in DRIVE_RATIOS]
    params = {s: make_params(n_order_takers=s[0], drive_ratio=s[1]) for s in scenarios}
    reps = {s: run_replications(params[s], n0, seed_start=seed_start) for s in scenarios}
    delay_cols = [f"avg_delay.{q}" for q in QUEUES]
    n, rounds = n0, 1

    def max_rel_error():
        worst = 0.0
        for s in scenarios:
            for col in delay_cols:
                m, h = confidence_interval(reps[s][col], conf)
                worst = max(worst, h / m if m else 0.0)
        return worst

    while sequential and n < max_n and max_rel_error() > rel_beta:
        required = max(required_replications(reps[s][col], rel_beta, conf)
                       for s in scenarios for col in delay_cols)
        n_next = min(max_n, max(n + 1, required))
        for s in scenarios:
            extra = run_replications(params[s], n_next - n, seed_start=seed_start + n)
            reps[s] = pd.concat([reps[s], extra], ignore_index=True)
        n, rounds = n_next, rounds + 1

    rows = []
    for c, ratio in scenarios:
        df = reps[(c, ratio)]
        actual_ratio = BASE_DRIVE_RATIO if ratio is None else ratio
        row = {
            "scenario": _scenario_label(c, actual_ratio, ratio is None),
            "n_order_takers": c,
            "drive_ratio": actual_ratio,
            "n": len(df),
        }
        for col in EXPERIMENT_METRICS:
            m, h = confidence_interval(df[col], conf)
            row[f"{col}.mean"] = m
            row[f"{col}.hw"] = h
            if col.startswith("avg_delay."):
                row[f"{col}.rel_error"] = h / m if m else math.nan
        rows.append(row)
    table = pd.DataFrame(rows)
    if verbose:
        print(f"run_experiments: rounds={rounds}, final common n={n}")
    if csv_path:
        os.makedirs(os.path.dirname(csv_path) or ".", exist_ok=True)
        table.to_csv(csv_path, index=False)
    return table


def plot_factor_effects(table, outdir="results"):
    """Save three error-bar plots (error bar = CI half width); return their paths."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    os.makedirs(outdir, exist_ok=True)
    t = table.sort_values(["n_order_takers", "drive_ratio"])
    paths = []

    def errplot(ax, sub, x, metric, label):
        ax.errorbar(sub[x], sub[f"{metric}.mean"], yerr=sub[f"{metric}.hw"],
                    marker="o", capsize=4, label=label)

    # a) fulfillment delays vs. drive-thru share, one line per order-taker count
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    for ax, q, title in zip(axes, ("walkin_fulfill", "drive_fulfill"),
                            ("Walk-in fulfillment", "Drive-thru fulfillment")):
        for c, sub in t.groupby("n_order_takers"):
            errplot(ax, sub, "drive_ratio", f"avg_delay.{q}", f"{c} order takers")
        ax.set_title(f"{title}: average delay")
        ax.set_xlabel("Drive-thru share of arrivals")
        ax.set_ylabel("Average delay (min)")
        ax.grid(alpha=0.3)
        ax.legend()
    fig.suptitle("Effect of drive-thru share on fulfillment delays (95% CI)")
    fig.tight_layout()
    paths.append(os.path.join(outdir, "factor_fulfill_delay.png"))
    fig.savefig(paths[-1], dpi=120)
    plt.close(fig)

    # b) order delay vs. order takers, one line per drive-thru share
    fig, ax = plt.subplots(figsize=(6.5, 4.5))
    for ratio, sub in t.groupby("drive_ratio"):
        errplot(ax, sub, "n_order_takers", "avg_delay.order", f"DT share {ratio:.0%}")
    ax.set_xticks(ORDER_TAKERS)
    ax.set_title("Effect of order takers on average order delay (95% CI)")
    ax.set_xlabel("Number of order takers")
    ax.set_ylabel("Average order delay (min)")
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    paths.append(os.path.join(outdir, "factor_order_delay.png"))
    fig.savefig(paths[-1], dpi=120)
    plt.close(fig)

    # c) time in system vs. drive-thru share, base order-taker count
    c0 = DEFAULT_PARAMS["n_order_takers"]
    sub = t[t["n_order_takers"] == c0]
    fig, ax = plt.subplots(figsize=(6.5, 4.5))
    errplot(ax, sub, "drive_ratio", "avg_time_in_system.walkin", "Walk-in")
    errplot(ax, sub, "drive_ratio", "avg_time_in_system.drive", "Drive-thru")
    ax.set_title(f"Average time in system vs. drive-thru share ({c0} order takers, 95% CI)")
    ax.set_xlabel("Drive-thru share of arrivals")
    ax.set_ylabel("Average time in system (min)")
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    paths.append(os.path.join(outdir, "factor_time_in_system.png"))
    fig.savefig(paths[-1], dpi=120)
    plt.close(fig)
    return paths


def compact_table(table, digits=2):
    """Short summary: 'mean ± hw' strings for the key metrics of each scenario."""
    cols = {
        "order delay": "avg_delay.order",
        "walkin delay": "avg_delay.walkin_fulfill",
        "drive delay": "avg_delay.drive_fulfill",
        "TIS walkin": "avg_time_in_system.walkin",
        "TIS drive": "avg_time_in_system.drive",
        "util order": "utilization.order",
        "util walkin": "utilization.walkin_fulfill",
        "util drive": "utilization.drive_fulfill",
    }
    out = pd.DataFrame({"scenario": table["scenario"]})
    for name, col in cols.items():
        out[name] = [f"{m:.{digits}f}±{h:.{digits}f}"
                     for m, h in zip(table[f"{col}.mean"], table[f"{col}.hw"])]
    rel_cols = [f"avg_delay.{q}.rel_error" for q in QUEUES]
    out["max delay rel_error"] = table[rel_cols].max(axis=1).round(3)
    return out


if __name__ == "__main__":
    pd.set_option("display.width", 200)
    base = make_params()
    table, reps = replication_study(base)
    print(table.round(3).to_string(index=False))
    print()
    print(validation_table(reps, base).round(3).to_string(index=False))
    print()
    exp = run_experiments()
    plot_factor_effects(exp)
    print(compact_table(exp).to_string(index=False))
