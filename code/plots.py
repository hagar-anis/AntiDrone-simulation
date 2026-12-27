"""Figures for the report. Every figure is labelled as SIMULATED data."""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle
import numpy as np

import config as C

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "results", "figures")

BLUE, ORANGE, AQUA, YELLOW, MAGENTA, GREEN, VIOLET, RED = (
    "#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948")
INK, INK2, GRID, SURF = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"
OUTCOME_COLORS = {"COMPLETED": BLUE, "DELAYED": YELLOW, "DIVERTED": ORANGE, "INTERRUPTED": AQUA}

plt.rcParams.update({
    "figure.facecolor": SURF, "axes.facecolor": SURF, "savefig.facecolor": SURF,
    "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "axes.spines.top": False,
    "axes.spines.right": False, "font.size": 9, "axes.titlesize": 10, "axes.titleweight": "bold",
    "lines.linewidth": 2, "legend.frameon": False,
})

SHORT = {
    "BASELINE": "Baseline", "GNSS_SPOOF": "GNSS spoof\n(drift)", "GNSS_SPOOF_ABRUPT": "GNSS spoof\n(abrupt)",
    "COMM_DOS": "Link DoS\n(100%)", "COMM_DOS_PARTIAL": "Link DoS\n(60%)", "COMM_DOS_NOFS": "Link DoS\n(no failsafe)",
    "REPLAY": "Replay", "REPLAY_PROTECTED": "Replay vs\nanti-replay", "UNAUTH_CMD": "Forged cmd",
    "UNAUTH_CMD_AUTH": "Forged cmd\nvs auth",
}


def _save(fig, name):
    os.makedirs(FIG, exist_ok=True)
    fig.text(0.995, 0.005, "Simulated data - offline model", ha="right", va="bottom", fontsize=7, color=INK2)
    path = os.path.join(FIG, name)
    fig.savefig(path, dpi=160, bbox_inches="tight")
    plt.close(fig)
    return path


def draw_world(ax):
    x0, x1, y0, y1 = C.RESIDENTIAL
    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc="#f3d9cf", ec=RED, lw=1, ls="--", zorder=0))
    ax.text((x0 + x1) / 2, y1 - 60, "Residential\n(no diversion)", ha="center", va="top", fontsize=7, color=INK2)
    ax.add_patch(Circle(C.ASSET, C.WARNING_RADIUS, fc="none", ec=INK2, lw=1, ls=":", zorder=0))
    ax.add_patch(Circle(C.ASSET, C.PROTECTED_RADIUS, fc="#fde9b0", ec=YELLOW, lw=1.2, zorder=0))
    ax.add_patch(Circle(C.SAFE_LANDING, C.SAFE_LANDING_RADIUS, fc="#d3efe4", ec=AQUA, lw=1, zorder=0))
    ax.text(*(C.SAFE_LANDING + [0, 110]), "Safe landing zone", ha="center", fontsize=7, color=INK2)
    ax.plot(*C.ASSET, marker="*", ms=12, color=INK, zorder=5)
    ax.text(C.ASSET[0] + 30, C.ASSET[1] - 60, "Protected asset", fontsize=7, color=INK)
    ax.text(0, C.WARNING_RADIUS + 25, "Warning zone 800 m", ha="center", fontsize=7, color=INK2)
    ax.set_aspect("equal")
    ax.set_xlabel("East [m]"); ax.set_ylabel("North [m]")


def map_figure(rep, name, base="BASELINE"):
    r, b = rep[name], rep[base]
    fig, ax = plt.subplots(figsize=(6.2, 6.2))
    draw_world(ax)
    tb, tr = b["_trace"], r["_trace"]
    ax.plot(tb["x"], tb["y"], color=INK2, lw=1.5, ls="--", label="Baseline route (same seed)")
    ax.plot(tr["x"], tr["y"], color=BLUE, label="UAV true path")
    if name.startswith("GNSS"):
        ax.plot(tr["ex"], tr["ey"], color=ORANGE, lw=1.5, label="UAV believed path (nav estimate)")
    act = np.where(tr["active"])[0]
    if len(act):
        i = act[0]
        ax.plot(tr["x"][i], tr["y"][i], "o", ms=9, mfc=RED, mec=SURF, mew=2, zorder=6, label="Effect engaged")
    ax.plot(tr["x"][-1], tr["y"][-1], "s", ms=8, mfc=INK, mec=SURF, mew=2, zorder=6, label="End of trial")
    home = r["_setup"]["home"]
    ax.plot(*home, "^", ms=9, mfc=VIOLET, mec=SURF, mew=2, label="Launch (hostile)")
    allx = np.r_[tr["x"], tb["x"], -1000, 1000]; ally = np.r_[tr["y"], tb["y"], -1000, 1000]
    pad = 150
    ax.set_xlim(allx.min() - pad, allx.max() + pad); ax.set_ylim(ally.min() - pad, ally.max() + pad)
    ax.set_title(f"{C.SCENARIO_BY_NAME[name].label} - seed {C.CASE_SEED} ({r['outcome']})")
    ax.legend(loc="lower left", bbox_to_anchor=(0, -0.32), ncol=2, fontsize=7.5)
    return _save(fig, f"map_{name}.png")


def timeline_figure(rep, name):
    r = rep[name]
    tr, mon = r["_trace"], r["_mon"]
    fig, axs = plt.subplots(3, 1, figsize=(7.5, 6), sharex=True,
                            gridspec_kw={"height_ratios": [2.2, 1.4, 1]})
    ax = axs[0]
    ax.plot(tr["t"], tr["dist"], color=BLUE, label="UAV distance to asset (true)")
    ax.axhline(C.PROTECTED_RADIUS, color=YELLOW, lw=1.2, ls="--")
    ax.text(tr["t"][0], C.PROTECTED_RADIUS + 15, "protected radius", fontsize=7, color=INK2)
    ax.axhline(C.WARNING_RADIUS, color=INK2, lw=1, ls=":")
    ax.text(tr["t"][0], C.WARNING_RADIUS + 15, "warning radius", fontsize=7, color=INK2)
    for w in r["effect_windows"]:
        for a in axs:
            a.axvspan(w[0], w[1] if w[1] is not None else tr["t"][-1], color="#f8d6c9", alpha=0.6, lw=0)
    marks = [("t_anomaly", "anomaly", INK2), ("t_threat", "threat ID", VIOLET),
             ("t_decision", "decision", RED), ("t_effect_obs", "effect observed", GREEN)]
    ytop = max(tr["dist"].max(), C.WARNING_RADIUS) * 1.05
    for i, (k, lab, col) in enumerate(marks):
        if r.get(k) is not None:
            for a in axs:
                a.axvline(r[k], color=col, lw=1.2)
            ax.text(r[k], ytop * (0.97 - 0.09 * i), " " + lab, color=INK, fontsize=7.5, va="top")
    ax.set_ylabel("Distance [m]")
    ax.set_title(f"Timeline - {C.SCENARIO_BY_NAME[name].label} (seed {C.CASE_SEED}) -> {r['outcome']}")
    ax.set_ylim(0, ytop)

    ax = axs[1]
    ek = mon["e_k"]
    ax.plot(mon["t"], ek, color=ORANGE, lw=1.5, label="e(k)")
    ax.axhline(C.EK_EFFECT_THRESHOLD, color=INK2, lw=1, ls="--")
    lost = mon["telem_age"] >= 1.0
    if lost.any():
        ax.fill_between(mon["t"], 0, 1, where=lost, transform=ax.get_xaxis_transform(),
                        color=GRID, alpha=0.9, lw=0, label="telemetry unavailable")
    ax.set_ylabel("e(k) [m]")
    ax.legend(loc="upper left", fontsize=7)
    ax.set_yscale("symlog", linthresh=10)

    ax = axs[2]
    modes = ["MISSION", "RTL", "LAND", "LANDED"]
    mi = np.array([modes.index(m) for m in tr["mode"]])
    ax.step(tr["t"], mi, where="post", color=BLUE)
    ax.set_yticks(range(4)); ax.set_yticklabels(modes)
    ax.set_ylabel("UAV mode"); ax.set_xlabel("Time [s]")
    ax.set_ylim(-0.4, 3.4)
    fig.text(0.01, 0.005, "Shaded = simulated effect active", fontsize=7, color=INK2)
    return _save(fig, f"timeline_{name}.png")


def outcome_figure(summary):
    names = [s["scenario"] for s in summary]
    fig, ax = plt.subplots(figsize=(8, 4.6))
    left = np.zeros(len(names))
    y = np.arange(len(names))[::-1]
    for oc, key in (("COMPLETED", "completed_on_time"), ("DELAYED", "delayed"),
                    ("DIVERTED", "diverted"), ("INTERRUPTED", "interrupted")):
        vals = np.array([s[key] for s in summary], float)
        ax.barh(y, vals, left=left, color=OUTCOME_COLORS[oc], height=0.62, label=oc.title(),
                edgecolor=SURF, linewidth=2)
        left += vals
    for yi, s in zip(y, summary):
        ax.text(s["trials"] + 0.8, yi, f"disruption {s['mission_disruption_rate']*100:.0f}%",
                va="center", fontsize=7.5, color=INK)
    ax.set_yticks(y); ax.set_yticklabels([SHORT[n].replace("\n", " ") for n in names])
    ax.set_xlabel(f"Number of trials (of {summary[0]['trials']})")
    ax.set_xlim(0, summary[0]["trials"] * 1.32)
    ax.grid(axis="y", visible=False)
    ax.legend(ncol=4, loc="upper center", bbox_to_anchor=(0.42, 1.12), fontsize=8)
    ax.set_title("Mission outcome per scenario", pad=26)
    return _save(fig, "outcomes.png")


def box_figure(results, key, ylabel, title, fname, hline=None, hlabel=None, skip_baseline=False):
    names = [s.name for s in C.SCENARIOS if not (skip_baseline and s.effect is None)]
    data = [[r[key] for r in results if r["scenario"] == n and r[key] is not None and np.isfinite(r[key])]
            for n in names]
    fig, ax = plt.subplots(figsize=(9, 4))
    pos = np.arange(len(names))
    bp = ax.boxplot([d if d else [np.nan] for d in data], positions=pos, widths=0.5, patch_artist=True,
                    showfliers=False, medianprops={"color": INK, "lw": 1.5})
    for p in bp["boxes"]:
        p.set(facecolor="#cde2fb", edgecolor=BLUE)
    rng = np.random.default_rng(0)
    for i, d in enumerate(data):
        ax.plot(i + rng.uniform(-0.15, 0.15, len(d)), d, "o", ms=3, color=BLUE, alpha=0.55)
        if not d:
            ax.text(i, 0, "n/a", ha="center", fontsize=7, color=INK2)
    if hline is not None:
        ax.axhline(hline, color=YELLOW, ls="--", lw=1.2)
        ax.text(len(names) - 0.5, hline, " " + hlabel, va="bottom", ha="right", fontsize=7, color=INK2)
    ax.set_xticks(pos); ax.set_xticklabels([SHORT[n] for n in names], fontsize=7.5)
    ax.set_ylabel(ylabel); ax.set_title(title)
    ax.grid(axis="x", visible=False)
    return _save(fig, fname)


def safety_figure(summary):
    names = [s["scenario"] for s in summary]
    fig, axs = plt.subplots(1, 3, figsize=(11, 4), sharey=True)
    y = np.arange(len(names))[::-1]
    specs = [("unsafe_rate", "Unsafe-trial rate", 100, "%"),
             ("nav_reset_trials", "Trials with nav-filter reset", 1, ""),
             ("mean_friendly_exposure_s", "Friendly drone exposure [s, mean]", 1, "")]
    for ax, (k, title, mul, unit) in zip(axs, specs):
        v = np.array([(s[k] or 0) * mul for s in summary], float)
        ax.barh(y, v, color=RED if k == "unsafe_rate" else (VIOLET if k == "nav_reset_trials" else ORANGE),
                height=0.6, edgecolor=SURF, linewidth=2)
        for yi, vi in zip(y, v):
            ax.text(vi, yi, f" {vi:.0f}{unit}", va="center", fontsize=7, color=INK)
        ax.set_title(title, fontsize=9)
        ax.grid(axis="y", visible=False)
        ax.set_xlim(0, max(v.max() * 1.3, 1))
    axs[0].set_yticks(y); axs[0].set_yticklabels([SHORT[n].replace("\n", " ") for n in names])
    fig.suptitle("Safety and unintended-effect indicators", fontweight="bold")
    return _save(fig, "safety.png")


def ek_figure(rep):
    fig, ax = plt.subplots(figsize=(7.5, 3.6))
    for n, col in (("BASELINE", INK2), ("GNSS_SPOOF", BLUE), ("GNSS_SPOOF_ABRUPT", ORANGE)):
        m = rep[n]["_mon"]
        ax.plot(m["t"], m["e_k"], color=col, lw=1.6, label=C.SCENARIO_BY_NAME[n].label)
    ax.axhline(C.EK_EFFECT_THRESHOLD, color=INK2, ls="--", lw=1)
    ax.text(1, C.EK_EFFECT_THRESHOLD * 1.1, "effect-observed threshold 30 m", fontsize=7, color=INK2)
    ax.set_yscale("symlog", linthresh=10)
    ax.set_xlabel("Time [s]"); ax.set_ylabel("e(k) = |p_reported - p_track| [m]")
    ax.set_title("Navigation consistency e(k) observed by the monitoring module (seed {C.CASE_SEED})")
    ax.legend(fontsize=8, loc="upper left")
    return _save(fig, "ek_gnss.png")


def confusion_figure(default, sweep):
    fig, axs = plt.subplots(1, 2, figsize=(9.5, 3.9), gridspec_kw={"width_ratios": [1, 1.4]})
    ax = axs[0]
    m = np.array([[default["TN"], default["FP"]], [default["FN"], default["TP"]]])
    ax.imshow(m, cmap=matplotlib.colors.LinearSegmentedColormap.from_list("b", ["#eef4fd", "#1c5cab"]))
    for i in range(2):
        for j in range(2):
            ax.text(j, i, str(m[i, j]), ha="center", va="center", fontsize=13,
                    color="white" if m[i, j] > m.max() / 2 else INK)
    ax.set_xticks([0, 1]); ax.set_xticklabels(["Pred. benign", "Pred. threat"])
    ax.set_yticks([0, 1]); ax.set_yticklabels(["Benign", "Threat"])
    ax.grid(False)
    ax.set_title(f"Confusion matrix (CPA < {C.THREAT_CPA:.0f} m)")
    ax = axs[1]
    th = [s["cpa_threshold"] for s in sweep]
    ax.plot(th, [s["recall"] for s in sweep], "-o", color=BLUE, ms=6, label="Recall (TPR)")
    ax.plot(th, [s["fpr"] for s in sweep], "-o", color=ORANGE, ms=6, label="False positive rate")
    ax.plot(th, [s["f1"] for s in sweep], "-o", color=AQUA, ms=6, label="F1-score")
    ax.axvline(C.THREAT_CPA, color=INK2, ls=":", lw=1)
    ax.set_xlabel("CPA threshold [m]"); ax.set_ylabel("Rate"); ax.set_ylim(-0.03, 1.05)
    ax.set_title("Sensitivity of the threat rule to its CPA threshold")
    ax.legend(fontsize=8, loc="center right")
    return _save(fig, "threat_detection.png")
