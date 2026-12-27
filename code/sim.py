"""
Runs ONE simulated trial: hostile UAV mission + anti-drone system + one scenario.

Random streams are split per purpose and seeded from the trial seed so that the
SAME seed gives the SAME starting conditions (launch point, route, wind, sensor
noise) in every scenario - only the cyber-effect differs.
"""
import dataclasses

import numpy as np

import config as C
from comms import SimLink
from uav import TargetUAV, LANDED
from effects import CyberEffectSimulator, HostileGCS
from monitor import MonitoringModule
from decision import CounterUAVDecision, EventLog
from safety import SafetyEvaluator


def make_setup(seed: int) -> dict:
    rng = np.random.default_rng([seed, 1])
    brg = np.radians(rng.uniform(*C.LAUNCH_BEARING_DEG))
    dist = rng.uniform(*C.LAUNCH_DIST)
    home = C.ASSET + dist * np.array([np.cos(brg), np.sin(brg)])
    ib = brg + np.radians(rng.uniform(-C.INGRESS_JITTER_DEG, C.INGRESS_JITTER_DEG))
    ingress = C.ASSET + C.INGRESS_DIST * np.array([np.cos(ib), np.sin(ib)])
    target = C.ASSET + rng.uniform(-C.TARGET_JITTER, C.TARGET_JITTER, 2)
    bias_dir = rng.uniform(0, 2 * np.pi)
    return {
        "seed": seed,
        "home": home,
        "waypoints": [ingress, target],
        "v_max": rng.uniform(*C.V_MAX),
        "cruise_alt": rng.uniform(*C.CRUISE_ALT),
        "imu_bias": rng.uniform(*C.IMU_BIAS) * np.array([np.cos(bias_dir), np.sin(bias_dir)]),
        "key": bytes(rng.integers(0, 256, 16, dtype=np.uint8)),
        "friendly_phase": rng.uniform(0, 2 * np.pi),
        "var": draw_variation(seed),
    }


def draw_variation(seed: int) -> dict:
    """Per-trial uncertainty (see config.py). Own random stream, identical in every scenario."""
    r = np.random.default_rng([seed, 8])
    return {
        "link_timeout": r.uniform(*C.VAR_LINK_TIMEOUT),
        "gnss_gate": r.uniform(*C.VAR_GNSS_GATE),
        "gnss_reset_after": r.uniform(*C.VAR_GNSS_RESET_AFTER),
        "nav_monitor": bool(r.random() < C.P_NAV_MONITOR),
        "nav_monitor_thr": r.uniform(*C.VAR_NAV_MONITOR_THR),
        "spoof_rate": r.uniform(*C.VAR_SPOOF_RATE),
        "dos_coverage": r.uniform(*C.VAR_DOS_COVERAGE),
        "replay_period": r.uniform(*C.VAR_REPLAY_PERIOD),
        "forge_period": r.uniform(*C.VAR_FORGE_PERIOD),
        "reaction": r.uniform(*C.VAR_OPERATOR_REACTION),
        "resume_gap": r.uniform(*C.VAR_RESUME_GAP),
        "impl_flaw": bool(r.random() < C.P_IMPL_FLAW),
        "burst_length": r.uniform(*C.VAR_BURST_LENGTH),
        "operator_watches_wp": bool(r.random() < C.P_OPERATOR_WATCHES_WP),
        "secondary_failsafe": r.uniform(*C.VAR_SECONDARY_FAILSAFE) if r.random() < C.P_SECONDARY_FAILSAFE else 0.0,
    }


def apply_variation(scenario: C.Scenario, v: dict) -> C.Scenario:
    """Return a per-trial copy of the scenario with the trial's UAV settings and effect strength."""
    p0 = scenario.profile
    prof = dataclasses.replace(
        p0, link_timeout=v["link_timeout"], gnss_gate=v["gnss_gate"], gnss_reset_after=v["gnss_reset_after"],
        nav_monitor=v["nav_monitor"], nav_monitor_thr=v["nav_monitor_thr"],
        impl_flaw=v["impl_flaw"] and (p0.require_auth or p0.freshness_check),
        secondary_failsafe=v["secondary_failsafe"] if p0.failsafe != "RTL" else 0.0)
    params = dict(scenario.params)
    if scenario.effect == "GNSS_SPOOF" and params.get("mode") == "drift":
        params["rate"] = v["spoof_rate"]
    elif scenario.effect == "COMM_DOS":
        params["loss"] = params["loss"] * v["dos_coverage"]
        params["burst"] = v["burst_length"]
    elif scenario.effect == "REPLAY":
        params["period"] = v["replay_period"]
    elif scenario.effect == "UNAUTH_CMD":
        params["period"] = v["forge_period"]
    return dataclasses.replace(scenario, profile=prof, params=params)


def run_trial(scenario: C.Scenario, seed: int, keep_trace: bool = False) -> dict:
    setup = make_setup(seed)
    scenario = apply_variation(scenario, setup["var"])
    rng_nav = np.random.default_rng([seed, 2])
    rng_radar = np.random.default_rng([seed, 3])
    rng_up = np.random.default_rng([seed, 4])
    rng_down = np.random.default_rng([seed, 5])
    rng_fx = np.random.default_rng([seed, 6])
    rng_gnss = np.random.default_rng([seed, 7])

    uav = TargetUAV(setup, scenario.profile, setup["key"], rng_nav)
    fx = CyberEffectSimulator(scenario, rng_fx)
    gcs = HostileGCS(setup["key"], setup["var"]["reaction"], setup["var"]["resume_gap"], setup["var"]["operator_watches_wp"])
    uplink, downlink = SimLink("uplink", rng_up), SimLink("downlink", rng_down)
    mon = MonitoringModule(rng_radar)
    log = EventLog()
    dec = CounterUAVDecision(scenario, fx, log)
    safe = SafetyEvaluator(setup["home"])
    log.add(0.0, "scenario", f"START {scenario.name}", seed=seed,
            launch=[round(float(v), 1) for v in setup["home"]])

    t, k = 0.0, 0
    next_gnss = next_telem = 0.0
    true_dwell = 0.0
    completed, t_complete = False, None
    end_reason = "endurance exhausted"
    effect_ever = False
    nav_err = []
    traj = []          # 1 Hz true positions for path deviation
    cam_frames = exfil_frames = 0     # ticks spent filming the real target / filming while the downlink is up
    trace = {key: [] for key in ("t", "x", "y", "ex", "ey", "alt", "mode", "active", "dist", "hb_age", "cap", "tx")} if keep_trace else None

    while t <= C.T_MAX + 1e-9:
        # ---- hostile GCS -> uplink (passively recorded by the effect simulator for replay)
        for m in gcs.outgoing(t):
            fx.observe_uplink(m)
            uplink.send(m, t, fx)
        for m in fx.messages_to_inject(t):
            uplink.inject(m, t)
        for m in uplink.deliver(t):
            res = uav.receive(m, t)
            if m.injected and keep_trace:
                log.add(t, "uav", f"injected {m.kind} -> {res}")

        # ---- GNSS (integrity effect applied here)
        fix = None
        if t + 1e-9 >= next_gnss:
            next_gnss = t + C.GNSS_PERIOD
            fix = fx.gnss(uav.p, rng_gnss.normal(0, C.GNSS_SIGMA, 2), t)

        uav.step(t, C.DT, fix)

        # ---- telemetry downlink (availability effect applies)
        if t + 1e-9 >= next_telem:
            next_telem = t + C.TELEM_PERIOD
            downlink.send(uav.telemetry(t), t, fx)
        for m in downlink.deliver(t):
            gcs.on_telemetry(m, t)
            mon.on_telemetry(m, t)

        # ---- anti-drone side
        mon.update(t, uav.p, uav.alt)
        dec.update(t, mon)
        effect_ever = effect_ever or fx.active

        # ---- friendly perimeter drone (for unintended-effect accounting)
        ang = setup["friendly_phase"] + C.FRIENDLY_PATROL_SPEED / C.FRIENDLY_PATROL_RADIUS * t
        friendly = C.FRIENDLY_PATROL_RADIUS * np.array([np.cos(ang), np.sin(ang)])
        safe.step(t, C.DT, uav, fx.active, effect_ever, fx.is_area_effect(), friendly)

        # ---- mission success (ground truth)
        d_target = float(np.hypot(*(uav.p - uav.target)))
        if d_target < C.TARGET_TOL and uav.alt > 20 and uav.mode != LANDED:
            true_dwell += C.DT
            if true_dwell >= C.DWELL_REQUIRED and not completed:
                completed, t_complete = True, t
        # ---- hostile recording mission (descriptive only; no effect on outcome/RNG)
        link_up = (t - uav.last_hb) < C.LINK_FRESH_FOR_TX
        recording = d_target < C.CAPTURE_RADIUS and uav.alt > C.CAPTURE_MIN_ALT and uav.mode != LANDED
        transmitting = recording and link_up
        if recording:
            cam_frames += 1
            if link_up:
                exfil_frames += 1
        nav_err.append(float(np.hypot(*(uav.est - uav.p))))
        if k % 10 == 0:
            traj.append(uav.p.copy())
        if keep_trace:
            trace["t"].append(t); trace["x"].append(uav.p[0]); trace["y"].append(uav.p[1])
            trace["ex"].append(uav.est[0]); trace["ey"].append(uav.est[1]); trace["alt"].append(uav.alt)
            trace["mode"].append(uav.mode); trace["active"].append(fx.active)
            trace["dist"].append(float(np.hypot(*(uav.p - C.ASSET))))
            trace["hb_age"].append(float(t - uav.last_hb))
            trace["cap"].append(recording); trace["tx"].append(transmitting)

        # ---- termination
        if completed:
            end_reason = "mission completed"; break
        if uav.mission_believed_done:
            end_reason = "UAV believes mission done (not over true target)"; break
        if uav.mode == LANDED:
            end_reason = "UAV landed"; break
        if safe.geofence_exit:
            end_reason = "left operating area"; break
        t = round(t + C.DT, 10)
        k += 1

    fx.deactivate(t)
    for (te, msg) in safe.events:
        log.add(te, "safety", msg)
    log.rows.sort(key=lambda r: r["t"])

    # ---- outcome category (DELAYED is assigned later, against the same-seed baseline)
    if completed:
        outcome = "COMPLETED"
    elif uav.mission_believed_done:
        outcome = "DIVERTED"
    else:
        outcome = "INTERRUPTED"
    log.add(t, "evaluation", f"MISSION_OUTCOME (pre-baseline): {outcome}", end_reason=end_reason)

    res = {
        "scenario": scenario.name, "seed": seed, "completed": completed,
        "completion_time": t_complete, "outcome": outcome, "end_reason": end_reason, "t_end": t,
        "believed_done": uav.mission_believed_done, "failsafe": uav.failsafe_triggered,
        "final_mode": uav.mode, "engagements": dec.engagements,
        "t_anomaly": dec.t_anomaly, "t_threat": dec.t_threat, "t_decision": dec.t_decision,
        "t_effect_obs": dec.t_effect_obs,
        "decision_delay": (dec.t_decision - dec.t_anomaly) if (dec.t_decision is not None and dec.t_anomaly is not None) else None,
        "effect_delay": (dec.t_effect_obs - dec.t_decision) if (dec.t_effect_obs is not None and dec.t_decision is not None and scenario.effect) else None,
        "final_miss_m": float(np.hypot(*(uav.p - uav.target))),
        "min_dist_asset": safe.min_dist_asset, "protected_breach_s": safe.protected_breach_s,
        "nav_err_mean": float(np.mean(nav_err)), "nav_err_max": float(np.max(nav_err)),
        "e_k_max": float(np.nanmax(mon.hist["e_k"])) if np.any(np.isfinite(mon.hist["e_k"])) else None,
        "residential_s_after_effect": safe.residential_s_after_effect,
        "geofence_exit": safe.geofence_exit, "low_alt_violation": safe.low_alt_violation,
        "nav_resets": safe.nav_resets, "max_nav_jump": safe.max_nav_jump,
        "accel_sat_s": safe.accel_sat_s, "friendly_exposure_s": safe.friendly_exposure_s,
        "accepted_injected": uav.accepted_injected, "rejected_auth": uav.rejected_auth,
        "rejected_stale": uav.rejected_fresh, "operator_resumes": gcs.resume_commands,
        "unsafe": safe.unsafe, "effect_windows": fx.windows,
        "recording_s": round(cam_frames * C.DT, 2), "exfiltrated_s": round(exfil_frames * C.DT, 2),
        "imagery_captured": cam_frames * C.DT >= C.RECORD_SECONDS_OK,
        "imagery_exfiltrated": exfil_frames * C.DT >= C.RECORD_SECONDS_OK,
        "gnss_distrusted": uav.gnss_distrusted, "var": {k: (round(float(x), 2) if not isinstance(x, bool) else x) for k, x in setup["var"].items()},
        "_traj": np.array(traj),
    }
    if keep_trace:
        res["_trace"] = {k2: np.array(v) for k2, v in trace.items()}
        res["_mon"] = {k2: np.array(v) for k2, v in mon.hist.items()}
        res["_log"] = log.rows
        res["_setup"] = setup
    return res
