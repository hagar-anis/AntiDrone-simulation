"""
MODULE 3 - Cyberattack-EFFECT simulator.

This is an abstract software model of cyber EFFECTS on data inside the
simulator. It changes:
  * integrity   - the GNSS measurement handed to the simulated UAV (spoofing)
  * availability- whether simulated link messages are delivered (denial of service)
  * freshness   - re-delivery of previously recorded simulated messages (replay)
  * authenticity- insertion of a forged simulated message (unauthorised command)
No signal is generated, no real protocol is spoken and no exploit code exists here.
"""
import numpy as np

from comms import Message
import config as C


class CyberEffectSimulator:
    def __init__(self, scenario: C.Scenario, rng):
        self.scenario = scenario
        self.kind = scenario.effect
        self.p = dict(scenario.params)
        self.rng = rng
        self.active = False
        self.t_on = None
        self.windows: list[list[float]] = []    # [t_on, t_off] activation periods
        self.recorded: list[Message] = []       # passively recorded simulated uplink
        self.last_seen_seq = 0
        self.next_inject = 0.0
        self.spoof_dir = np.zeros(2)
        self.land_site = C.SAFE_LANDING.copy()
        self.injections = 0

    # ---------------------------------------------------------------- control
    def activate(self, t: float, params: dict):
        if self.active or self.kind is None:
            return
        self.p.update(params)
        self.active = True
        self.t_on = t
        self.windows.append([t, None])
        self.next_inject = t
        if "spoof_dir" in params:
            self.spoof_dir = np.asarray(params["spoof_dir"], dtype=float)
        if "land_site" in params:
            self.land_site = np.asarray(params["land_site"], dtype=float)

    def deactivate(self, t: float):
        if self.active:
            self.active = False
            self.windows[-1][1] = t

    def is_area_effect(self) -> bool:
        return self.kind in ("GNSS_SPOOF", "COMM_DOS")

    # ---------------------------------------------------------------- integrity (GNSS)
    def spoof_offset(self, t: float) -> np.ndarray:
        if not (self.active and self.kind == "GNSS_SPOOF"):
            return np.zeros(2)
        if self.p["mode"] == "drift":
            mag = min(self.p["rate"] * (t - self.t_on), self.p["max_offset"])
        else:
            mag = self.p["max_offset"]
        # true position = believed goal - offset  -> offset points opposite to the push direction
        return -self.spoof_dir * mag

    def gnss(self, true_p: np.ndarray, noise: np.ndarray, t: float) -> np.ndarray:
        return true_p + noise + self.spoof_offset(t)

    # ---------------------------------------------------------------- availability (link)
    def link_condition(self, t: float):
        if self.active and self.kind == "COMM_DOS":
            return self.p["loss"], self.p["latency"]
        return 0.0, 0.0

    # ---------------------------------------------------------------- freshness / authenticity
    def observe_uplink(self, msg: Message):
        """Passive record of SIMULATED uplink messages (used only by the replay model)."""
        self.last_seen_seq = max(self.last_seen_seq, msg.seq)
        if msg.kind in ("SET_WP", "SET_MODE") and len(self.recorded) < 50:
            self.recorded.append(msg)

    def messages_to_inject(self, t: float) -> list[Message]:
        if not self.active or t < self.next_inject:
            return []
        out = []
        if self.kind == "REPLAY":
            old = [m for m in self.recorded if m.kind == "SET_WP" and m.payload[0] == 0]
            if old:
                m0 = old[0]
                out.append(Message(m0.src, m0.kind, m0.seq, m0.ts, m0.payload, m0.mac, injected=True))
            self.next_inject = t + self.p["period"]
        elif self.kind == "UNAUTH_CMD":
            forged = Message("GCS", "LAND_AT", self.last_seen_seq + 1, t,
                             (float(self.land_site[0]), float(self.land_site[1])),
                             mac=bytes(self.rng.integers(0, 256, 8, dtype=np.uint8)), injected=True)
            out.append(forged)
            self.next_inject = t + self.p["period"]
        self.injections += len(out)
        return out


class HostileGCS:
    """The unauthorised operator's ground station (simulated behaviour only)."""

    def __init__(self, key: bytes, reaction: float = 6.0, resume_gap: float = 8.0, watches_wp: bool = False):
        from comms import sign
        self.watches_wp = watches_wp
        self.max_wp = 0
        self.wp_fix_at = None
        self.reaction = reaction
        self.resume_gap = resume_gap
        self._sign = sign
        self.key = key
        self.seq = 0
        self.next_hb = 0.0
        self.reported_mode = "MISSION"
        self.reported_wp = 0
        self.last_telem_t = 0.0
        self.next_resume_allowed = 0.0
        self.resume_commands = 0

    def _msg(self, kind, t, payload=()):
        self.seq += 1
        return self._sign(Message("GCS", kind, self.seq, t, payload), self.key)

    def outgoing(self, t: float) -> list[Message]:
        out = []
        if t == 0.0:
            out.append(self._msg("SET_MODE", t, ("MISSION",)))
            out.append(self._msg("SET_WP", t, (0,)))
        if t >= self.next_hb:
            out.append(self._msg("HEARTBEAT", t))
            self.next_hb = t + C.HEARTBEAT_PERIOD
        # operator reaction: if fresh telemetry shows the UAV left MISSION mode, try to resume
        telemetry_fresh = (t - self.last_telem_t) < 1.0
        if (telemetry_fresh and self.reported_mode in ("RTL", "LAND")
                and t >= self.next_resume_allowed):
            out.append(self._msg("SET_MODE", t, ("MISSION",)))
            out.append(self._msg("SET_WP", t, (self.reported_wp,)))
            self.resume_commands += 1
            self.next_resume_allowed = t + self.resume_gap
        # attentive operator: corrects a waypoint index that went backwards
        if self.wp_fix_at is not None and t >= self.wp_fix_at:
            out.append(self._msg("SET_WP", t, (self.max_wp,)))
            self.resume_commands += 1
            self.wp_fix_at = None
        return out

    def on_telemetry(self, msg: Message, t: float):
        self.last_telem_t = t
        mode = msg.payload[3]
        if mode != self.reported_mode and mode in ("RTL", "LAND"):
            # operator needs time to notice and react
            self.next_resume_allowed = max(self.next_resume_allowed, t + self.reaction)
        self.reported_mode = mode
        wp = msg.payload[4]
        if self.watches_wp and wp < self.max_wp and self.wp_fix_at is None and mode == "MISSION":
            self.wp_fix_at = t + self.reaction
        self.max_wp = max(self.max_wp, wp)
        self.reported_wp = wp
