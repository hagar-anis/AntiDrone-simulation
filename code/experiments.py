"""
Monte-Carlo experiment runner.

For every seed 0..N_TRIALS-1 all scenarios are run from identical starting
conditions. Results are written to results/ as CSV / JSON. All numbers produced
here are SIMULATION OUTPUTS of the assumed model in config.py.
"""
import csv
import json
import os
from multiprocessing import Pool

import numpy as np

import config as C
from sim import run_trial

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")


def _job(args):
    name, seed = args
    r = run_trial(C.SCENARIO_BY_NAME[name], seed)
    return r


def path_deviation(traj: np.ndarray, ref: np.ndarray):
    """Mean / max distance from each point of traj to the nearest point of the reference path."""
    if len(traj) == 0 or len(ref) == 0:
        return np.nan, np.nan
    # densify the reference polyline
    dense = [ref[0]]
    for a, b in zip(ref[:-1], ref[1:]):
        n = max(1, int(np.hypot(*(b - a)) // 2))
        dense.extend(a + (b - a) * s for s in np.linspace(0, 1, n + 1)[1:])
    dense = np.array(dense)
    d = np.sqrt(((traj[:, None, :] - dense[None, :, :]) ** 2).sum(-1)).min(1)
    return float(d.mean()), float(d.max())


def run_all(n_trials=C.N_TRIALS, workers=None):
    os.makedirs(RES, exist_ok=True)
    jobs = [(s.name, seed) for seed in range(n_trials) for s in C.SCENARIOS]
    with Pool(workers) as pool:
        results = pool.map(_job, jobs, chunksize=4)

    base = {r["seed"]: r for r in results if r["scenario"] == "BASELINE"}
    for r in results:
        b = base[r["seed"]]
        r["baseline_time"] = b["completion_time"]
        if r["completed"] and b["completion_time"] and r["completion_time"] > C.LATE_FACTOR * b["completion_time"]:
            r["outcome"] = "DELAYED"
        r["path_dev_mean"], r["path_dev_max"] = path_deviation(r["_traj"], b["_traj"])
        r["disrupted"] = not r["completed"]

    cols = ["scenario", "seed", "outcome", "completed", "disrupted", "completion_time", "baseline_time",
            "end_reason", "t_end", "failsafe", "final_mode", "engagements",
            "t_anomaly", "t_threat", "t_decision", "t_effect_obs", "decision_delay", "effect_delay",
            "final_miss_m", "min_dist_asset", "protected_breach_s", "path_dev_mean", "path_dev_max",
            "nav_err_mean", "nav_err_max", "e_k_max", "residential_s_after_effect", "geofence_exit",
            "low_alt_violation", "nav_resets", "max_nav_jump", "accel_sat_s", "friendly_exposure_s",
            "accepted_injected", "rejected_auth", "rejected_stale", "operator_resumes", "unsafe", "gnss_distrusted", "recording_s", "exfiltrated_s", "imagery_captured", "imagery_exfiltrated"]
    # per-trial variation values (assumed ranges in config.py), one column each, so results can be explained
    for r in results:
        for k, v in r.get("var", {}).items():
            r["var_" + k] = v
    cols += ["var_" + k for k in results[0].get("var", {})]
    with open(os.path.join(RES, "trials.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in results:
            w.writerow({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items() if k in cols})

    summary = summarise(results, n_trials)
    with open(os.path.join(RES, "summary.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0].keys()))
        w.writeheader()
        w.writerows(summary)
    with open(os.path.join(RES, "summary.json"), "w") as f:
        json.dump(summary, f, indent=2)
    return results, summary


def _stat(vals, fn=np.mean):
    v = [x for x in vals if x is not None and not (isinstance(x, float) and np.isnan(x))]
    return round(float(fn(v)), 2) if v else None


def summarise(results, n_trials):
    rows = []
    for s in C.SCENARIOS:
        rs = [r for r in results if r["scenario"] == s.name]
        n = len(rs)
        cnt = {o: sum(r["outcome"] == o for r in rs) for o in ("COMPLETED", "DELAYED", "DIVERTED", "INTERRUPTED")}
        rows.append({
            "scenario": s.name,
            "label": s.label,
            "trials": n,
            "mission_completion_rate": round(sum(r["completed"] for r in rs) / n, 3),
            "mission_disruption_rate": round(sum(r["disrupted"] for r in rs) / n, 3),
            "completed_on_time": cnt["COMPLETED"], "delayed": cnt["DELAYED"],
            "diverted": cnt["DIVERTED"], "interrupted": cnt["INTERRUPTED"],
            "mean_completion_time_s": _stat([r["completion_time"] for r in rs]),
            "mean_decision_delay_s": _stat([r["decision_delay"] for r in rs]),
            "mean_effect_obs_delay_s": _stat([r["effect_delay"] for r in rs]),
            "effect_observed_rate": round(sum(r["t_effect_obs"] is not None for r in rs) / n, 3) if s.effect else None,
            "mean_path_dev_m": _stat([r["path_dev_mean"] for r in rs]),
            "mean_max_path_dev_m": _stat([r["path_dev_max"] for r in rs]),
            "mean_final_miss_m": _stat([r["final_miss_m"] for r in rs]),
            "mean_min_dist_asset_m": _stat([r["min_dist_asset"] for r in rs]),
            "protected_breach_rate": round(sum(r["protected_breach_s"] > 0 for r in rs) / n, 3),
            "mean_nav_err_m": _stat([r["nav_err_mean"] for r in rs]),
            "mean_max_e_k_m": _stat([r["e_k_max"] for r in rs]),
            "unsafe_rate": round(sum(r["unsafe"] for r in rs) / n, 3),
            "nav_reset_trials": sum(r["nav_resets"] > 0 for r in rs),
            "residential_incursion_trials": sum(r["residential_s_after_effect"] > 0 for r in rs),
            "low_alt_violation_trials": sum(r["low_alt_violation"] for r in rs),
            "mean_friendly_exposure_s": _stat([r["friendly_exposure_s"] for r in rs]),
            "mean_accel_sat_s": _stat([r["accel_sat_s"] for r in rs]),
            "failsafe_trials": sum(r["failsafe"] for r in rs),
            "injected_accepted_total": sum(r["accepted_injected"] for r in rs),
            "rejected_auth_total": sum(r["rejected_auth"] for r in rs),
            "rejected_stale_total": sum(r["rejected_stale"] for r in rs),
            "mean_recording_s": _stat([r["recording_s"] for r in rs]),
            "mean_exfiltrated_s": _stat([r["exfiltrated_s"] for r in rs]),
            "imagery_captured_rate": round(sum(r["imagery_captured"] for r in rs) / n, 3),
            "imagery_exfiltrated_rate": round(sum(r["imagery_exfiltrated"] for r in rs) / n, 3),
        })
    return rows


def save_representative(seed=0):
    """Full traces + event logs of one representative seed for every scenario."""
    out = {}
    os.makedirs(os.path.join(RES, "event_logs"), exist_ok=True)
    for s in C.SCENARIOS:
        r = run_trial(s, seed, keep_trace=True)
        with open(os.path.join(RES, "event_logs", f"{s.name}_seed{seed}.jsonl"), "w") as f:
            for row in r["_log"]:
                f.write(json.dumps(row, default=str) + "\n")
        out[s.name] = r
    return out
