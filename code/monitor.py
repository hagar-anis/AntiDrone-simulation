"""
MODULE 2 - Monitoring module (anti-drone side).

Observes, inside the simulator only:
  * an independent surveillance track of the UAV (simulated radar-like sensor, noisy)
  * the UAV's own downlink telemetry when it can be decoded (reported position, mode)
and derives:
  * range to asset, closing speed, predicted closest point of approach (CPA)
  * navigation consistency  e(k) = || p_reported(k) - p_reference(k) ||
    (reference = independent track). A large e(k) indicates INCONSISTENCY only,
    it is not proof of a particular attack.
  * communication status (telemetry age)
  * mission progress (distance to asset)
"""
import numpy as np

import config as C


def cpa_distance(p: np.ndarray, v: np.ndarray, horizon: float = 120.0) -> float:
    vv = float(v @ v)
    if vv < 1e-6:
        return float(np.hypot(*p))
    tc = float(np.clip(-(p @ v) / vv, 0.0, horizon))
    return float(np.hypot(*(p + v * tc)))


def threat_indicator(r: float, closing: float, cpa: float,
                     cpa_threshold: float = C.THREAT_CPA) -> bool:
    """Rule-based threat indicator (thresholds fixed a priori in config)."""
    return r < C.WARNING_RADIUS and closing > C.THREAT_CLOSING_SPEED and cpa < cpa_threshold


class MonitoringModule:
    def __init__(self, rng, alpha=0.5, beta=0.15):
        self.rng = rng
        self.alpha, self.beta = alpha, beta
        self.next_radar = 0.0
        self.x = None          # track position
        self.vel = np.zeros(2)
        self.alt = None
        self.last_t = None
        self.first_track_point = None
        # telemetry
        self.telem_pos = None
        self.telem_mode = None
        self.telem_t = -1e9
        # derived
        self.r = np.inf
        self.closing = 0.0
        self.cpa = np.inf
        self.e_k = None
        self.new_sample = False
        self.hist = {"t": [], "x": [], "y": [], "alt": [], "r": [], "closing": [],
                     "cpa": [], "e_k": [], "telem_age": []}

    def on_telemetry(self, msg, t):
        self.telem_pos = np.array(msg.payload[:2])
        self.telem_mode = msg.payload[3]
        self.telem_t = t

    def telem_age(self, t):
        return t - self.telem_t

    def update(self, t: float, true_p: np.ndarray, true_alt: float):
        self.new_sample = False
        if t + 1e-9 < self.next_radar:
            return
        self.next_radar = t + C.RADAR_PERIOD
        if np.hypot(*(true_p - C.ASSET)) > C.SENSOR_RANGE:
            return
        z = true_p + self.rng.normal(0, C.RADAR_SIGMA, 2)
        za = true_alt + self.rng.normal(0, 2.0)
        if self.x is None:
            self.x, self.alt, self.last_t = z, za, t
            self.first_track_point = z.copy()
        else:
            dt = t - self.last_t
            pred = self.x + self.vel * dt
            res = z - pred
            self.x = pred + self.alpha * res
            self.vel = self.vel + self.beta * res / dt
            self.alt = self.alt + 0.5 * (za - self.alt)
            self.last_t = t
        rel = self.x - C.ASSET
        self.r = float(np.hypot(*rel))
        self.closing = float(-(rel @ self.vel) / max(self.r, 1e-6))
        self.cpa = cpa_distance(rel, self.vel)
        age = self.telem_age(t)
        self.e_k = float(np.hypot(*(self.telem_pos - self.x))) if (self.telem_pos is not None and age < 1.0) else None
        self.new_sample = True
        h = self.hist
        h["t"].append(t); h["x"].append(self.x[0]); h["y"].append(self.x[1]); h["alt"].append(self.alt)
        h["r"].append(self.r); h["closing"].append(self.closing); h["cpa"].append(self.cpa)
        h["e_k"].append(np.nan if self.e_k is None else self.e_k); h["telem_age"].append(min(age, 99.0))
