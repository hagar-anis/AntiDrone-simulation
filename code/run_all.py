"""
Reproduce every result of the project:
    python run_all.py              # full run (50 trials x 10 scenarios + threat-detection test)
    python run_all.py --trials 10  # quick run
Outputs go to ./results/
"""
import argparse
import json
import os
import time

import config as C
import experiments
import plots
import diagrams
import threat_eval


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trials", type=int, default=C.N_TRIALS)
    args = ap.parse_args()
    t0 = time.time()

    print(f"[1/5] Monte-Carlo: {args.trials} trials x {len(C.SCENARIOS)} scenarios ...")
    results, summary = experiments.run_all(args.trials)

    print(f"[2/5] Representative runs (seed {C.CASE_SEED}) + event logs ...")
    rep = experiments.save_representative(C.CASE_SEED)

    print("[3/5] Labelled threat-identification test ...")
    data = threat_eval.build_dataset()
    default, sweep = threat_eval.evaluate(data)
    with open(os.path.join(experiments.RES, "threat_detection.json"), "w") as f:
        json.dump({"dataset": {"threat": sum(d[0] for d in data), "benign": sum(1 - d[0] for d in data)},
                   "default_threshold": default, "sweep": sweep}, f, indent=2)

    print("[4/5] Figures ...")
    for s in C.SCENARIOS:
        plots.map_figure(rep, s.name)
        plots.timeline_figure(rep, s.name)
    plots.outcome_figure(summary)
    plots.box_figure(results, "path_dev_mean", "Mean deviation from baseline route [m]",
                     "Position / path deviation vs same-seed baseline", "path_deviation.png")
    plots.box_figure(results, "final_miss_m", "UAV distance from mission target at end [m]",
                     "Terminal miss distance (where the UAV actually ended up)", "final_miss.png",
                     hline=C.TARGET_TOL, hlabel="success radius 25 m")
    plots.box_figure(results, "min_dist_asset", "Closest approach to asset [m]",
                     "Closest approach of the UAV to the protected asset", "min_distance.png",
                     hline=C.PROTECTED_RADIUS, hlabel="protected radius 150 m")
    plots.box_figure(results, "decision_delay", "Delay [s]",
                     "Detection/decision delay (warning-zone entry -> recorded decision)", "decision_delay.png")
    plots.box_figure(results, "effect_delay", "Delay [s]",
                     "Time from engagement to observed effect", "effect_delay.png", skip_baseline=True)
    plots.safety_figure(summary)
    plots.ek_figure(rep)
    plots.confusion_figure(default, sweep)

    print("[5/5] Diagrams ...")
    diagrams.architecture()
    diagrams.all_flowcharts()

    print(f"\nDone in {time.time() - t0:.0f} s. Summary:")
    print(f"{'scenario':20s} {'complete':>8s} {'disrupt':>8s} {'decDelay':>8s} {'effDelay':>8s} {'pathDev':>8s} {'unsafe':>7s}")
    for s in summary:
        print(f"{s['scenario']:20s} {s['mission_completion_rate']:8.2f} {s['mission_disruption_rate']:8.2f} "
              f"{str(s['mean_decision_delay_s']):>8s} {str(s['mean_effect_obs_delay_s']):>8s} "
              f"{str(s['mean_path_dev_m']):>8s} {s['unsafe_rate']:7.2f}")
    print("Threat detection @ default threshold:", default)


if __name__ == "__main__":
    main()
