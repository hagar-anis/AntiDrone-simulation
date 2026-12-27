"""
Labelled threat-identification evaluation (optional measure in Section 8).

Labelled synthetic dataset:
  * THREAT (positive): unauthorised UAV missions toward the asset (baseline runs, seeds 1000+)
  * BENIGN (negative): (a) transit flights passing the site with closest approach 160-900 m
                       (b) loitering drones 450-780 m from the asset (e.g. photography)
The rule-based detector (monitor.threat_indicator + persistence) uses thresholds fixed
a priori in config.py; it was NOT trained or tuned on this data, so the whole set is a
test set. The CPA-threshold sweep is a sensitivity analysis only.
"""
import numpy as np

import config as C
from monitor import MonitoringModule, threat_indicator
from sim import run_trial


def detect(positions: np.ndarray, dt: float, seed: int, cpa_threshold=C.THREAT_CPA):
    mon = MonitoringModule(np.random.default_rng([seed, 99]))
    since = None
    for i, p in enumerate(positions):
        t = i * dt
        mon.update(t, p, 60.0)
        if not mon.new_sample:
            continue
        if threat_indicator(mon.r, mon.closing, mon.cpa, cpa_threshold):
            since = t if since is None else since
            if t - since >= C.THREAT_PERSIST:
                return True, t
        else:
            since = None
    return False, None


def benign_transit(rng, dt=C.DT):
    brg = rng.uniform(0, 2 * np.pi)
    d = rng.uniform(160, 900)
    cpa_pt = d * np.array([np.cos(brg), np.sin(brg)])
    heading = brg + np.pi / 2 * rng.choice([-1, 1]) + rng.normal(0, np.radians(5))
    u = np.array([np.cos(heading), np.sin(heading)])
    speed = rng.uniform(8, 15)
    s = np.arange(-1500, 1500, speed * dt)
    pts = cpa_pt + s[:, None] * u
    return pts + np.cumsum(rng.normal(0, 0.05, pts.shape), 0)


def benign_loiter(rng, dt=C.DT, duration=300.0):
    brg = rng.uniform(0, 2 * np.pi)
    r = rng.uniform(450, 780)
    p = r * np.array([np.cos(brg), np.sin(brg)])
    v = np.zeros(2)
    out = []
    for _ in range(int(duration / dt)):
        v += -v / 10 * dt + 1.2 * np.sqrt(dt) * rng.normal(0, 1, 2)
        p = p + v * dt
        out.append(p.copy())
    return np.array(out)


def build_dataset(n_threat=100, n_transit=70, n_loiter=30):
    data = []
    for i in range(n_threat):
        seed = 1000 + i
        r = run_trial(C.SCENARIO_BY_NAME["BASELINE"], seed, keep_trace=True)
        tr = r["_trace"]
        data.append((1, np.column_stack([tr["x"], tr["y"]]), seed))
    rng = np.random.default_rng(2026)
    for i in range(n_transit):
        data.append((0, benign_transit(rng), 5000 + i))
    for i in range(n_loiter):
        data.append((0, benign_loiter(rng), 6000 + i))
    return data


def metrics(y, yhat):
    y, yhat = np.array(y), np.array(yhat)
    tp = int(((y == 1) & (yhat == 1)).sum()); tn = int(((y == 0) & (yhat == 0)).sum())
    fp = int(((y == 0) & (yhat == 1)).sum()); fn = int(((y == 1) & (yhat == 0)).sum())
    acc = (tp + tn) / len(y)
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    fpr = fp / (fp + tn) if fp + tn else 0.0
    return {"TP": tp, "TN": tn, "FP": fp, "FN": fn, "accuracy": round(acc, 3), "precision": round(prec, 3),
            "recall": round(rec, 3), "f1": round(f1, 3), "fpr": round(fpr, 3)}


def evaluate(data, thresholds=(100, 150, 200, 250, 300, 400, 500)):
    sweep = []
    default = None
    for th in thresholds:
        y, yhat = [], []
        for label, pts, seed in data:
            hit, _ = detect(pts, C.DT, seed, th)
            y.append(label); yhat.append(int(hit))
        m = metrics(y, yhat)
        m["cpa_threshold"] = th
        sweep.append(m)
        if th == C.THREAT_CPA:
            default = m
    return default, sweep
