"""
MODULE 5 - Safety and evaluation module.

Two roles:
  1. PRE-ENGAGEMENT authorisation / safety check used by the decision module
     (predicts where each modelled effect would send the UAV and refuses effects
     whose predicted outcome is unsafe).
  2. RUN-TIME monitoring of ground-truth safety indicators: residential-zone
     incursion, geofence exit, low altitude outside an approved site, navigation
     discontinuities (filter resets), acceleration saturation, protected-area
     breach, and unintended exposure of a friendly drone to area effects.
"""
import numpy as np

import config as C


# ---------------------------------------------------------------- geometry helpers
def in_rect(p, rect=C.RESIDENTIAL) -> bool:
    x0, x1, y0, y1 = rect
    return x0 <= p[0] <= x1 and y0 <= p[1] <= y1


def segment_hits_rect(a, b, rect=C.RESIDENTIAL, n=60) -> bool:
    return any(in_rect(a + (b - a) * s, rect) for s in np.linspace(0, 1, n))


def segment_hits_circle(a, b, centre, radius, n=60) -> bool:
    return any(np.hypot(*(a + (b - a) * s - centre)) < radius for s in np.linspace(0, 1, n))


def in_geofence(p) -> bool:
    return abs(p[0]) <= C.GEOFENCE_HALF and abs(p[1]) <= C.GEOFENCE_HALF


def rot(v, deg):
    c, s = np.cos(np.radians(deg)), np.sin(np.radians(deg))
    return np.array([c * v[0] - s * v[1], s * v[0] + c * v[1]])


# ---------------------------------------------------------------- pre-engagement check
def authorize(effect: str, params: dict, track_p: np.ndarray, presumed_origin: np.ndarray,
              preapproved: bool = True):
    """Return (ok, chosen_params, reasons[list[str]])."""
    reasons = []
    if not preapproved:
        return False, {}, ["effect not on the pre-approved list"]
    if in_rect(track_p):
        return False, {}, ["UAV currently over residential zone - hold"]
    if not in_geofence(track_p):
        return False, {}, ["UAV outside operating area"]

    if effect == "GNSS_SPOOF":
        base = track_p - C.ASSET
        base = base / max(np.hypot(*base), 1e-6)
        for ang in (0, 30, -30, 60, -60, 90, -90):
            d = rot(base, ang)
            end = C.ASSET + d * params["max_offset"]
            if in_rect(end) or not in_geofence(end):
                reasons.append(f"push dir {ang:+d} deg rejected: endpoint unsafe")
                continue
            if segment_hits_rect(track_p, end):
                reasons.append(f"push dir {ang:+d} deg rejected: path crosses residential zone")
                continue
            reasons.append(f"push dir {ang:+d} deg accepted; predicted displaced hover point "
                           f"({end[0]:.0f},{end[1]:.0f}) m")
            return True, {"spoof_dir": d}, reasons
        return False, {}, reasons + ["no safe push direction"]

    if effect == "UNAUTH_CMD":
        for site, name in ((C.SAFE_LANDING, "approved landing zone"), (presumed_origin, "presumed launch area")):
            if segment_hits_rect(track_p, site):
                reasons.append(f"{name}: path crosses residential zone")
                continue
            if segment_hits_circle(track_p, site, C.ASSET, C.PROTECTED_RADIUS + 100.0):
                reasons.append(f"{name}: path passes within 100 m of protected area")
                continue
            reasons.append(f"landing site = {name} ({site[0]:.0f},{site[1]:.0f}) m")
            return True, {"land_site": site.copy()}, reasons
        return False, {}, reasons + ["no safe landing site"]

    if effect == "COMM_DOS":
        if segment_hits_rect(track_p, presumed_origin):
            return False, {}, ["predicted failsafe return path crosses residential zone"]
        return True, {}, ["predicted failsafe = return toward presumed launch area",
                          "UNINTENDED RISK: area effect also degrades friendly drone link"]

    if effect == "REPLAY":
        return True, {}, ["replayed command re-targets an earlier, already-flown waypoint"]

    return False, {}, [f"unknown effect {effect}"]


# ---------------------------------------------------------------- run-time evaluation
class SafetyEvaluator:
    def __init__(self, home: np.ndarray):
        self.home = home
        self.residential_s = 0.0
        self.residential_s_after_effect = 0.0
        self.geofence_exit = False
        self.low_alt_violation = False
        self.accel_sat_s = 0.0
        self.nav_resets = 0
        self.max_nav_jump = 0.0
        self.protected_breach_s = 0.0
        self.min_dist_asset = np.inf
        self.friendly_exposure_s = 0.0
        self.events: list[tuple[float, str]] = []

    def step(self, t, dt, uav, effect_active: bool, effect_ever: bool, area_effect: bool,
             friendly_p: np.ndarray):
        p = uav.p
        d = float(np.hypot(*(p - C.ASSET)))
        self.min_dist_asset = min(self.min_dist_asset, d)
        if d < C.PROTECTED_RADIUS:
            self.protected_breach_s += dt
        if in_rect(p):
            self.residential_s += dt
            if effect_ever:
                if self.residential_s_after_effect == 0.0:
                    self.events.append((t, "UAV entered residential zone after intervention"))
                self.residential_s_after_effect += dt
        if not in_geofence(p) and not self.geofence_exit:
            self.geofence_exit = True
            self.events.append((t, "UAV left operating area"))
        near_ok_site = (np.hypot(*(p - C.SAFE_LANDING)) < C.SAFE_LANDING_RADIUS or
                        np.hypot(*(p - self.home)) < 30.0)
        if uav.alt < 10.0 and not near_ok_site and not self.low_alt_violation:
            self.low_alt_violation = True
            self.events.append((t, "low altitude outside approved site"))
        if uav.accel >= 0.95 * C.A_MAX:
            self.accel_sat_s += dt
        if uav.last_reset_jump > 0:
            self.nav_resets += 1
            self.max_nav_jump = max(self.max_nav_jump, uav.last_reset_jump)
            self.events.append((t, f"UAV navigation filter reset (jump {uav.last_reset_jump:.0f} m)"))
        if effect_active and area_effect and np.hypot(*(friendly_p - C.ASSET)) < C.AREA_EFFECT_RADIUS:
            self.friendly_exposure_s += dt

    @property
    def unsafe(self) -> bool:
        return (self.residential_s_after_effect > 0 or self.geofence_exit or
                self.low_alt_violation or self.max_nav_jump > 100.0)
