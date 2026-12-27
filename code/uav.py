"""
MODULE 1 - Target UAV simulator.

A kinematic multirotor model with:
  * sensing    : GNSS fixes + IMU-based dead reckoning (with bias)
  * navigation : complementary filter with innovation gate and reset logic
  * control    : waypoint guidance -> velocity command -> first-order, accel-limited response
  * comms      : heartbeat-based link-loss failsafe, command acceptance logic
  * mission    : ingress waypoint -> hover over target for a dwell time
The model is deliberately simple and abstract; it is not a model of any real product.
"""
import numpy as np

from comms import Message, verify, sign
import config as C

MISSION, RTL, LAND, LANDED = "MISSION", "RTL", "LAND", "LANDED"


class TargetUAV:
    def __init__(self, setup: dict, profile: C.UAVProfile, key: bytes, rng):
        self.rng = rng
        self.profile = profile
        self.key = key
        self.home = setup["home"].copy()
        self.waypoints = [w.copy() for w in setup["waypoints"]]   # [ingress, target]
        self.target = self.waypoints[-1]
        self.v_max = setup["v_max"]
        self.cruise_alt = setup["cruise_alt"]
        self.imu_bias = setup["imu_bias"]

        # true state
        self.p = self.home.copy()
        self.v = np.zeros(2)
        self.alt = self.cruise_alt          # assume already climbed at t=0
        self.gust = np.zeros(2)
        self.accel = 0.0
        # navigation estimate
        self.est = self.p.copy()
        self.imu_pos = self.p.copy()        # pure inertial dead-reckoning position (for the consistency monitor)
        self.gnss_distrusted = False
        self.t_gnss_distrusted = None
        self.reject_timer = 0.0
        self.nav_resets = 0
        self.last_reset_jump = 0.0
        # autopilot
        self.mode = MISSION
        self.wp_idx = 0
        self.land_site = self.home.copy()
        self.dwell_belief = 0.0
        self.mission_believed_done = False
        # communications
        self.last_hb = 0.0
        self.hb_times: list[float] = []
        self.last_seq = -1
        self.link_lost = False
        self.failsafe_triggered = False
        self.telem_seq = 0
        # counters for evaluation (ground truth)
        self.accepted_injected = 0
        self.rejected_auth = 0
        self.rejected_fresh = 0
        self.mode_history: list[tuple[float, str, str]] = []   # (t, mode, cause)

    # ------------------------------------------------------------------ commands
    def receive(self, msg: Message, t: float) -> str:
        # implementation gap (impl_flaw): the MAC check is not applied on the LAND_AT command path,
        # and the freshness check is not applied to SET_WP messages
        auth_gap = self.profile.impl_flaw and msg.kind == "LAND_AT"
        fresh_gap = self.profile.impl_flaw and msg.kind == "SET_WP"
        if self.profile.require_auth and not auth_gap and not verify(msg, self.key):
            self.rejected_auth += 1
            return "REJECTED_AUTH"
        if self.profile.freshness_check and not fresh_gap and (msg.seq <= self.last_seq or t - msg.ts > 1.0):
            self.rejected_fresh += 1
            return "REJECTED_STALE"
        self.last_seq = max(self.last_seq, msg.seq)
        if msg.injected:
            self.accepted_injected += 1

        if msg.kind == "HEARTBEAT":
            self.last_hb = t
            self.hb_times.append(t)
            if self.link_lost:
                self.link_lost = False
        elif self.mode == LANDED:
            return "IGNORED_LANDED"
        elif msg.kind == "SET_MODE":
            self._set_mode(msg.payload[0], t, "command")
        elif msg.kind == "SET_WP":
            self.wp_idx = int(msg.payload[0])
            self.dwell_belief = 0.0
        elif msg.kind == "LAND_AT":
            self.land_site = np.array(msg.payload, dtype=float)
            self._set_mode(LAND, t, "command")
        return "ACCEPTED"

    def _set_mode(self, mode: str, t: float, cause: str):
        if mode != self.mode:
            self.mode = mode
            self.mode_history.append((t, mode, cause))

    def telemetry(self, t: float) -> Message:
        self.telem_seq += 1
        m = Message("UAV", "TELEM", self.telem_seq, t,
                    (float(self.est[0]), float(self.est[1]), float(self.alt), self.mode, self.wp_idx))
        return sign(m, self.key)

    # ------------------------------------------------------------------ physics + autopilot
    def step(self, t: float, dt: float, gnss_fix):
        prof = self.profile
        # ---- link-loss failsafe
        if t - self.last_hb > prof.link_timeout and not self.link_lost:
            self.link_lost = True
            if prof.failsafe == "RTL" and self.mode == MISSION:
                self.failsafe_triggered = True
                self._set_mode(RTL, t, "link-loss failsafe")
        # secondary failsafe that the operator cannot disable (only some UAVs have it)
        if prof.failsafe != "RTL" and prof.secondary_failsafe > 0 and self.hb_times:
            w = prof.secondary_failsafe
            while self.hb_times and self.hb_times[0] < t - w:
                self.hb_times.pop(0)
        if (prof.failsafe != "RTL" and prof.secondary_failsafe > 0 and self.mode == MISSION and t > 30.0
                and len(self.hb_times) < 0.2 * prof.secondary_failsafe / C.HEARTBEAT_PERIOD):
            self.failsafe_triggered = True
            self.land_site = self.est.copy()
            self._set_mode(LAND, t, "secondary link-loss failsafe")

        # ---- navigation: IMU dead reckoning
        meas_v = self.v + self.gust + self.imu_bias + self.rng.normal(0, 0.05, 2)
        if self.mode != LANDED:
            self.est = self.est + meas_v * dt
            self.imu_pos = self.imu_pos + meas_v * dt
        # ---- navigation: GNSS-vs-inertial consistency monitor (only some UAVs)
        self.last_reset_jump = 0.0
        if (gnss_fix is not None and prof.nav_monitor and not self.gnss_distrusted
                and np.hypot(*(gnss_fix - self.imu_pos)) > prof.nav_monitor_thr):
            self.gnss_distrusted = True          # from now on navigate on inertial only
            self.t_gnss_distrusted = t
            self.est = self.imu_pos.copy()
            self.dwell_belief = 0.0
            self.mode_history.append((t, self.mode, "GNSS distrusted by consistency monitor"))
        if self.gnss_distrusted:
            self.imu_pos = self.est.copy()
            gnss_fix = None
        # ---- navigation: GNSS correction with innovation gate
        if gnss_fix is not None:
            innov = gnss_fix - self.est
            if np.hypot(*innov) < prof.gnss_gate:
                self.est = self.est + prof.gnss_gain * innov
                self.reject_timer = 0.0
            else:
                self.reject_timer += C.GNSS_PERIOD
                if self.reject_timer >= prof.gnss_reset_after:
                    self.last_reset_jump = float(np.hypot(*innov))
                    self.est = gnss_fix.copy()
                    self.nav_resets += 1
                    self.reject_timer = 0.0

        # ---- guidance
        v_cmd = np.zeros(2)
        alt_cmd = self.cruise_alt
        if self.mode == MISSION and not self.mission_believed_done:
            idx = min(self.wp_idx, len(self.waypoints) - 1)
            goal = self.waypoints[idx]
            d = goal - self.est
            dist = np.hypot(*d)
            if idx < len(self.waypoints) - 1:
                if dist < C.WP_TOL:
                    self.wp_idx = idx + 1
            elif dist < C.WP_TOL:
                self.dwell_belief += dt
                if self.dwell_belief >= C.DWELL_PLANNED:
                    self.mission_believed_done = True
            v_cmd = self._goto(d, dist)
        elif self.mode == RTL:
            d = self.home - self.est
            dist = np.hypot(*d)
            v_cmd = self._goto(d, dist)
            if dist < 10.0:
                self.land_site = self.home.copy()
                self._set_mode(LAND, t, "RTL complete")
        elif self.mode == LAND:
            d = self.land_site - self.est
            dist = np.hypot(*d)
            v_cmd = self._goto(d, dist)
            if dist < 10.0:
                alt_cmd = 0.0
        # ---- vertical channel
        if self.mode != LANDED:
            climb = np.clip(alt_cmd - self.alt, -1.5, 3.0)
            self.alt = max(0.0, self.alt + climb * dt)
            if self.mode == LAND and self.alt <= 0.2:
                self.alt = 0.0
                self._set_mode(LANDED, t, "touchdown")
        if self.mode == LANDED:
            v_cmd = np.zeros(2)

        # ---- horizontal dynamics (first-order, acceleration limited) + gusts
        a = (v_cmd - self.v) / C.VEL_TAU
        an = np.hypot(*a)
        if an > C.A_MAX:
            a = a * (C.A_MAX / an)
        self.accel = float(min(an, C.A_MAX))
        self.v = self.v + a * dt
        if self.mode != LANDED:
            self.gust += -self.gust / 5.0 * dt + C.GUST_SIGMA * np.sqrt(dt) * self.rng.normal(0, 1, 2)
            self.p = self.p + (self.v + self.gust) * dt
        else:
            self.v[:] = 0.0

    def _goto(self, d, dist):
        if dist < 1e-6:
            return np.zeros(2)
        speed = min(self.v_max, 0.6 * dist)
        return d / dist * speed
