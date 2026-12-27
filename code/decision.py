"""
MODULE 4 - Counter-UAV decision module (rule-based).

Workflow (Section 7 of the brief):
  simulated threat identification -> authorisation / safety check ->
  selection of a modelled cyberattack effect -> measurement of UAV response ->
  mission-outcome assessment -> event log
A scenario with effect=None is the NO-ACTION BASELINE: the workflow runs up to
threat identification and then only observes.
"""
import config as C
from monitor import threat_indicator
from safety import authorize

INTENDED_EFFECT = {
    "GNSS_SPOOF": "Bias the UAV position estimate so it hovers at a displaced, safe point "
                  "instead of over the asset (diversion).",
    "COMM_DOS": "Deny command/telemetry link so the UAV triggers its link-loss failsafe "
                "(return-to-launch) (interruption).",
    "REPLAY": "Re-deliver an old genuine 'go to waypoint 0' command so the UAV keeps "
              "re-flying the ingress leg (delay / denial).",
    "UNAUTH_CMD": "Deliver a forged 'land at approved site' command (interruption + recovery "
                  "at a safe location).",
}


class EventLog:
    def __init__(self):
        self.rows: list[dict] = []

    def add(self, t, module, event, **details):
        self.rows.append({"t": round(float(t), 2), "module": module, "event": event, **details})


class CounterUAVDecision:
    def __init__(self, scenario: C.Scenario, effects, log: EventLog):
        self.sc = scenario
        self.effects = effects
        self.log = log
        self.state = "MONITOR"
        self.threat_since = None
        self.open_since = None
        self.t_anomaly = None
        self.t_threat = None
        self.t_decision = None
        self.t_effect_obs = None
        self.engagements = 0
        self.next_hold_log = 0.0
        self.engaged_at = None
        self.not_observed_logged = False
        self.cruise_alt_seen = None

    def update(self, t: float, mon):
        if not mon.new_sample:
            return
        if self.cruise_alt_seen is None and mon.alt is not None:
            self.cruise_alt_seen = mon.alt

        # ------------------------------------------------ anomaly + threat identification
        if self.t_anomaly is None and mon.r < C.WARNING_RADIUS:
            self.t_anomaly = t
            self.log.add(t, "monitor", "ANOMALY: unauthorised track inside warning zone",
                         range_m=round(mon.r, 1))

        if self.state == "MONITOR":
            if threat_indicator(mon.r, mon.closing, mon.cpa):
                self.threat_since = t if self.threat_since is None else self.threat_since
                if t - self.threat_since >= C.THREAT_PERSIST:
                    self.state = "THREAT"
                    if self.t_threat is None:
                        self.t_threat = t
                    self.log.add(t, "decision", "THREAT_IDENTIFIED", range_m=round(mon.r, 1),
                                 closing_mps=round(mon.closing, 2), cpa_m=round(mon.cpa, 1))
            else:
                self.threat_since = None

        # ------------------------------------------------ authorisation / safety + selection
        if self.state == "THREAT":
            if self.sc.effect is None:
                self.state = "OBSERVE_ONLY"
                self.t_decision = t
                self.log.add(t, "decision", "DECISION: NO ACTION (baseline run)")
                return
            ok, params, reasons = authorize(self.sc.effect, self.sc.params, mon.x, mon.first_track_point)
            if ok:
                self.effects.activate(t, params)
                self.engagements += 1
                self.engaged_at = t
                self.not_observed_logged = False
                self.open_since = None
                if self.t_decision is None:
                    self.t_decision = t
                self.state = "ACTIVE"
                self.log.add(t, "safety", "AUTHORISATION/SAFETY CHECK PASSED", reasons=reasons)
                self.log.add(t, "decision", f"EFFECT_ENGAGED: {self.sc.effect}",
                             intended_effect=INTENDED_EFFECT[self.sc.effect],
                             engagement=self.engagements)
            elif t >= self.next_hold_log:
                self.log.add(t, "safety", "SAFETY_HOLD", reasons=reasons)
                self.next_hold_log = t + 5.0
            return

        # ------------------------------------------------ measurement of UAV response
        if self.state == "ACTIVE":
            observed, why = False, ""
            # range rate is meaningless very close to the asset (noise dominates), so require r > 100 m
            if mon.closing < -1.0 and mon.r > 100.0:
                self.open_since = t if self.open_since is None else self.open_since
                if t - self.open_since >= C.EFFECT_OPENING_PERSIST:
                    observed, why = True, "track range opening (UAV moving away)"
            else:
                self.open_since = None
            if mon.e_k is not None and mon.e_k > C.EK_EFFECT_THRESHOLD:
                observed, why = True, f"position disagreement e(k)={mon.e_k:.0f} m"
            if self.cruise_alt_seen and mon.alt < self.cruise_alt_seen - 20:
                observed, why = True, "UAV descending (landing)"
            if mon.telem_mode in ("RTL", "LAND") and mon.telem_age(t) < 1.0:
                observed, why = True, f"telemetry reports mode {mon.telem_mode}"
            if observed and self.t_effect_obs is None:
                self.t_effect_obs = t
                self.log.add(t, "monitor", "EFFECT_OBSERVED", evidence=why)
            if (not observed and self.t_effect_obs is None and not self.not_observed_logged
                    and t - self.engaged_at > 30.0):
                self.not_observed_logged = True
                self.log.add(t, "monitor", "EFFECT_NOT_OBSERVED after 30 s")

            # cease conditions
            if mon.alt is not None and mon.alt < 1.0:
                self.effects.deactivate(t)
                self.state = "DONE"
                self.log.add(t, "decision", "EFFECT_CEASED: UAV on ground")
            elif mon.r > C.WARNING_RADIUS + C.CEASE_MARGIN and mon.closing < 0:
                self.effects.deactivate(t)
                self.state = "MONITOR"
                self.threat_since = None
                self.log.add(t, "decision", "EFFECT_CEASED: UAV outbound beyond engagement zone; re-armed")
