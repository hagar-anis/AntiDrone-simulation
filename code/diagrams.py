"""Architecture block diagram + one flowchart per modelled attack scenario (matplotlib only)."""
import os
import textwrap

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Polygon

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results", "diagrams")

INK, INK2, SURF = "#0b0b0b", "#52514e", "#fcfcfb"
FILL = {"uav": "#dbe8fa", "anti": "#d6f0e5", "fx": "#fbe0d5", "safety": "#fdf0c8",
        "box": "#eef1f5", "dec": "#fdf0c8", "term": "#e5e1fa", "bad": "#f8d6d6", "good": "#d6f0e5"}


def _box(ax, x, y, w, h, text, kind="box", fs=8, wrap=28):
    txt = "\n".join(textwrap.fill(line, wrap) for line in text.split("\n"))
    if kind == "dec":
        ax.add_patch(Polygon([(x, y + h / 2), (x + w / 2, y), (x, y - h / 2), (x - w / 2, y)],
                             closed=True, fc=FILL["dec"], ec=INK2, lw=1.2))
    else:
        style = "round,pad=0.02,rounding_size=0.25" if kind in ("term", "good", "bad") else "round,pad=0.02,rounding_size=0.06"
        ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle=style,
                                    fc=FILL.get(kind, FILL["box"]), ec=INK2, lw=1.2))
    ax.text(x, y, txt, ha="center", va="center", fontsize=fs, color=INK)


def _arrow(ax, a, b, label=None, rad=0.0, lpos=0.5, color=INK2):
    ax.annotate("", xy=b, xytext=a, arrowprops=dict(arrowstyle="-|>", color=color, lw=1.3,
                                                    shrinkA=0, shrinkB=0,
                                                    connectionstyle=f"arc3,rad={rad}"))
    if label:
        mx, my = a[0] + (b[0] - a[0]) * lpos, a[1] + (b[1] - a[1]) * lpos
        ax.text(mx, my, label, fontsize=7, color=INK, ha="center", va="center",
                bbox=dict(fc=SURF, ec="none", pad=1))


def _save(fig, name):
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, name)
    fig.savefig(p, dpi=170, bbox_inches="tight", facecolor=SURF)
    plt.close(fig)
    return p


# ------------------------------------------------------------------ architecture
def architecture():
    fig, ax = plt.subplots(figsize=(12, 7.2))
    ax.set_xlim(0, 24); ax.set_ylim(0, 14.2); ax.axis("off")
    ax.set_title("System architecture - offline cyberattack-based anti-drone simulation",
                 fontweight="bold", fontsize=12)

    # hostile UAV CPS (left)
    ax.add_patch(FancyBboxPatch((0.3, 0.6), 8.6, 12.6, boxstyle="round,pad=0.05,rounding_size=0.3",
                                fc="#f3f7fd", ec="#2a78d6", lw=1.5, ls="--"))
    ax.text(4.6, 12.75, "MODULE 1 - Target UAV simulator (hostile UAV as a CPS)", ha="center",
            fontsize=9, fontweight="bold", color="#1c5cab")
    def poly(pts, label=None, lxy=None, rot=0, color=INK2):
        xs, ys = zip(*pts)
        ax.plot(xs[:-1], ys[:-1], color=color, lw=1.3, solid_capstyle="butt")
        _arrow(ax, pts[-2], pts[-1], color=color)
        if label:
            ax.text(*lxy, label, fontsize=7, color=INK, ha="center", va="center", rotation=rot,
                    bbox=dict(fc=SURF, ec="none", pad=1))

    _box(ax, 2.5, 11.3, 3.6, 1.2, "COMMUNICATION\nC2 uplink + telemetry downlink, heartbeat, auth logic", "uav", wrap=26)
    _box(ax, 6.7, 11.3, 3.6, 1.2, "SENSING\nGNSS receiver, IMU / dead reckoning", "uav", wrap=26)
    _box(ax, 2.5, 8.6, 3.6, 1.3, "MISSION / AUTOPILOT\nWaypoints, modes MISSION / RTL / LAND, link-loss failsafe", "uav", wrap=26)
    _box(ax, 6.7, 8.6, 3.6, 1.3, "NAVIGATION\nComplementary filter, innovation gate (25 m), reset", "uav", wrap=26)
    _box(ax, 4.6, 5.9, 5.0, 1.2, "CONTROL\nGuidance -> velocity cmd -> first-order, accel-limited response", "uav", wrap=40)
    _box(ax, 4.6, 3.7, 5.0, 1.1, "ACTUATION / PHYSICS\nMultirotor kinematics, wind gusts", "uav", wrap=40)
    _box(ax, 4.6, 1.5, 5.0, 1.0, "Hostile GCS (operator) - may contest / resume", "box", wrap=46)
    _arrow(ax, (2.5, 10.7), (2.5, 9.25))                       # comm -> mission (commands)
    _arrow(ax, (6.7, 10.7), (6.7, 9.25))                       # sensing -> navigation
    _arrow(ax, (4.9, 8.6), (4.3, 8.6))                         # navigation -> mission (state estimate)
    _arrow(ax, (2.5, 7.95), (3.6, 6.5))                        # mission -> control
    _arrow(ax, (6.7, 7.95), (5.6, 6.5))                        # navigation -> control
    _arrow(ax, (4.6, 5.3), (4.6, 4.25))                        # control -> physics
    poly([(7.1, 3.9), (8.65, 3.9), (8.65, 11.0), (8.5, 11.0)], "physical state", (8.65, 7.4), 90)
    poly([(2.1, 1.5), (0.5, 1.5), (0.5, 11.3), (0.7, 11.3)], "C2 messages", (0.5, 5.0), 90)

    # effect simulator (middle)
    _box(ax, 12.0, 10.4, 4.8, 3.4,
         "MODULE 3 - Cyberattack-effect simulator\n(software only, no RF)\n\n"
         "integrity: GNSS offset (-> SENSING)\navailability: drop/delay msgs\nfreshness: replay recorded msg\n"
         "authenticity: forged msg", "fx", fs=7.5, wrap=34)
    _arrow(ax, (9.6, 11.6), (8.5, 11.6))
    poly([(10.4, 12.1), (10.4, 12.35), (2.5, 12.35), (2.5, 11.9)], "drop / replay / inject messages", (5.6, 12.35))
    # observation of the UAV by the anti-drone side (over the top)
    poly([(8.4, 13.2), (8.4, 13.65), (16.3, 13.65), (16.3, 11.8)],
         "observed track (simulated sensor) + decoded telemetry", (12.4, 13.65))

    # anti-drone side (right)
    ax.add_patch(FancyBboxPatch((15.0, 0.6), 8.7, 12.6, boxstyle="round,pad=0.05,rounding_size=0.3",
                                fc="#f2faf6", ec="#1baf7a", lw=1.5, ls="--"))
    ax.text(19.35, 12.75, "Anti-drone security system", ha="center", fontsize=9, fontweight="bold", color="#127a55")
    _box(ax, 19.35, 10.9, 7.4, 1.8, "MODULE 2 - Monitoring\nindependent surveillance track (radar-like), telemetry decode, "
         "range / closing speed / CPA, e(k)=|p_rep - p_ref|, link status", "anti", wrap=58)
    _box(ax, 19.35, 7.6, 7.4, 2.2, "MODULE 4 - Counter-UAV decision\nthreat ID -> authorisation & safety check -> "
         "select pre-approved effect -> measure response -> outcome -> event log", "anti", wrap=50)
    _box(ax, 19.35, 4.3, 7.4, 2.0, "MODULE 5 - Safety & evaluation\nresidential incursion, geofence, low altitude, "
         "nav-filter jumps, friendly exposure, metrics", "safety", wrap=50)
    _box(ax, 19.35, 1.6, 7.4, 1.1, "Outputs: event logs (JSONL), trials.csv, summary, figures", "term", wrap=60)
    _arrow(ax, (19.35, 10.0), (19.35, 8.7))
    _arrow(ax, (20.6, 6.5), (20.6, 5.3))
    ax.text(20.75, 5.9, "proposed effect", fontsize=7, ha="left", va="center", color=INK)
    _arrow(ax, (18.1, 5.3), (18.1, 6.5))
    ax.text(17.95, 5.9, "allow / hold", fontsize=7, ha="right", va="center", color=INK)
    _arrow(ax, (19.35, 3.3), (19.35, 2.15))
    _arrow(ax, (15.65, 8.0), (13.6, 8.7))
    ax.text(14.6, 7.8, "activate / cease", fontsize=7, ha="center", va="top", color=INK)
    _arrow(ax, (7.1, 3.4), (15.65, 3.8), color="#a3a29d")
    ax.text(11.4, 3.35, "ground truth (evaluation only)", fontsize=7, ha="center", va="top", color=INK2)
    return _save(fig, "architecture.png")


# ------------------------------------------------------------------ generic vertical flowchart
def flowchart(fname, title, steps, side=None):
    """steps: list of (text, kind). side: dict index -> (text, kind, label_from_decision, label_down)."""
    side = side or {}
    n = len(steps)
    h = 1.6
    fig, ax = plt.subplots(figsize=(8.4, 0.95 * n + 1.3))
    ax.set_xlim(0, 12); ax.set_ylim(-0.5, n * h + 0.6); ax.axis("off")
    ax.set_title(title, fontweight="bold", fontsize=11)
    ys = [n * h - i * h for i in range(n)]
    for i, (txt, kind) in enumerate(steps):
        w = 4.6 if kind == "dec" else 5.4
        hh = 1.25 if kind == "dec" else 1.0
        _box(ax, 4.2, ys[i], w, hh, txt, kind, fs=8, wrap=36 if kind != "dec" else 30)
        if i < n - 1:
            nxt_kind = steps[i + 1][1]
            top = ys[i + 1] + (0.63 if nxt_kind == "dec" else 0.5)
            bot = ys[i] - (0.63 if kind == "dec" else 0.5)
            _arrow(ax, (4.2, bot), (4.2, top), side[i][3] if i in side else None, lpos=0.45)
        if i in side:
            stxt, skind, lab, _ = side[i]
            _box(ax, 9.6, ys[i], 4.0, 1.0, stxt, skind, fs=7.5, wrap=34)
            _arrow(ax, (4.2 + (2.3 if kind == "dec" else 2.7), ys[i]), (7.6, ys[i]), lab)
    return _save(fig, fname)


def all_flowcharts():
    paths = []
    paths.append(flowchart("flow_decision_workflow.png", "Counter-UAV decision workflow (all scenarios)", [
        ("Surveillance track + telemetry (Monitoring module)", "term"),
        ("Track inside 800 m warning zone? (log ANOMALY)", "dec"),
        ("Closing > 1 m/s AND CPA < 200 m for >= 3 s?", "dec"),
        ("THREAT_IDENTIFIED (log)", "box"),
        ("Scenario has an effect?", "dec"),
        ("Authorisation + safety check: pre-approved? UAV not over residential? predicted outcome safe?", "dec"),
        ("Select pre-approved modelled effect; log intended effect; ACTIVATE", "box"),
        ("Measure response: range opening / e(k) > 30 m / mode change / descent", "box"),
        ("UAV landed or outbound > 1000 m?", "dec"),
        ("Cease effect, re-arm; final mission-outcome assessment + event log", "term"),
    ], side={1: ("Keep monitoring", "box", "no", "yes"),
             2: ("Keep monitoring (reset persistence timer)", "box", "no", "yes"),
             4: ("NO-ACTION BASELINE: observe & log only", "good", "no", "yes"),
             5: ("SAFETY_HOLD: log reasons, re-check next sample", "bad", "no", "yes"),
             8: ("Keep effect active, keep measuring", "box", "no", "yes")}))

    paths.append(flowchart("flow_gnss_spoof.png", "Scenario 1 - Simulated GNSS spoofing (integrity)", [
        ("Threat identified and authorised", "term"),
        ("Safety check picks push direction (0, +/-30, +/-60, +/-90 deg) whose displaced hover point and path avoid residential zone", "box"),
        ("Effect simulator adds offset to GNSS fix: drift 2 m/s up to 450 m (or 450 m step)", "box"),
        ("UAV nav filter: innovation < 25 m gate?", "dec"),
        ("Estimate follows spoofed fix; UAV steers to believed target = displaced real point", "box"),
        ("Monitor: e(k) = |p_reported - p_track| > 30 m -> EFFECT_OBSERVED", "box"),
        ("UAV hovers 15 s at believed target, true distance >> 25 m", "box"),
        ("Outcome: DIVERTED (mission not completed); safety module checks jumps / zones", "term"),
    ], side={3: ("Fix rejected; after 5 s filter RESETS -> position jump -> aggressive manoeuvre (safety flag)", "bad", "no", "yes")}))

    paths.append(flowchart("flow_comm_dos.png", "Scenario 2 - Simulated link denial (availability)", [
        ("Threat identified and authorised (predicted failsafe path checked)", "term"),
        ("Effect simulator drops simulated uplink/downlink messages (100% or 60% + 0.4 s latency)", "box"),
        ("No heartbeat for > 3 s?", "dec"),
        ("Failsafe configured = RTL?", "dec"),
        ("UAV enters RTL: flies toward launch point", "box"),
        ("Monitor: telemetry lost + range opening -> EFFECT_OBSERVED", "box"),
        ("UAV beyond 1000 m and outbound -> effect ceased; operator may resume -> re-engage cycle", "box"),
        ("Outcome: INTERRUPTED (or COMPLETED if failsafe disabled / partial loss)", "term"),
    ], side={2: ("Partial loss: link survives, mission continues (delay only)", "bad", "no", "yes"),
             3: ("Failsafe disabled: UAV continues mission autonomously -> COMPLETED", "bad", "no", "yes")}))

    paths.append(flowchart("flow_replay.png", "Scenario 3 - Simulated command replay (freshness)", [
        ("Effect simulator passively records simulated uplink (incl. genuine 'SET_WP 0' at t=0)", "term"),
        ("Threat identified and authorised", "box"),
        ("Re-deliver the recorded genuine message every 20 s (valid MAC, old seq / timestamp)", "box"),
        ("UAV checks MAC: valid (message is genuine)", "box"),
        ("UAV checks freshness (seq / timestamp)?", "dec"),
        ("UAV resets to waypoint 0: re-flies ingress leg", "box"),
        ("Monitor: range opening -> EFFECT_OBSERVED; repeated every 20 s", "box"),
        ("Outcome: endurance exhausted before dwell -> INTERRUPTED (or DELAYED)", "term"),
    ], side={4: ("Anti-replay UAV: REJECTED_STALE -> mission COMPLETED", "bad", "stale", "no check")}))

    paths.append(flowchart("flow_unauth_cmd.png", "Scenario 4 - Simulated unauthorised command (authenticity)", [
        ("Threat identified", "term"),
        ("Safety check: path to approved landing zone avoids residential & keeps 100 m from protected area? else presumed launch area", "box"),
        ("Effect simulator inserts forged 'LAND_AT site' message every 2 s (no valid MAC)", "box"),
        ("UAV verifies MAC?", "dec"),
        ("Command ACCEPTED: UAV mode LAND, flies to approved site", "box"),
        ("Monitor: telemetry mode LAND / range opening -> EFFECT_OBSERVED", "box"),
        ("Operator may contest (re-sends MISSION) -> UAV held near safe zone", "box"),
        ("Outcome: INTERRUPTED; safety module checks landing location", "term"),
    ], side={3: ("Authenticated UAV: REJECTED_AUTH -> mission COMPLETED", "bad", "MAC invalid", "no auth")}))
    return paths
