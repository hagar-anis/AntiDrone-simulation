# Cyberattack-Based Anti-Drone System — Offline Simulation (CCY4301)

This is an offline software simulation of a counter-UAV concept that uses simulated cyber effects against a
modelled unauthorized UAV approaching a restricted industrial site.

> **Safety / academic boundary:** everything here is a software model on synthetic data. No RF, no real
> protocol, no real GNSS, no real drone. The "attacks" only change values and message objects inside the simulator.

## Setup and run

```bash
pip install -r requirements.txt
python run_all.py              # 10 scenarios x 50 trials + threat-detection test + figures + diagrams (~1 min)
python run_all.py --trials 10  # quick run
python make_report.py          # rebuild the report (then move it to ../report/) from results/
```

Results are reproducible: trial seed *k* gives identical starting conditions in every scenario.

## Modules (as required in Section 4 of the brief)

| Module | File |
|---|---|
| 1. Target UAV simulator (sensing, navigation filter, autopilot, failsafe, command logic) | `uav.py`, `comms.py` |
| 2. Monitoring (surveillance track, telemetry decode, CPA, e(k), link status) | `monitor.py` |
| 3. Cyberattack-effect simulator (integrity / availability / freshness / authenticity) + hostile GCS | `effects.py` |
| 4. Counter-UAV decision (threat ID → auth/safety check → effect → measure → outcome → log) | `decision.py` |
| 5. Safety & evaluation (pre-engagement check, run-time safety indicators, metrics) | `safety.py`, `experiments.py` |
| Labelled threat-detection test (confusion matrix, sweep) | `threat_eval.py` |
| Figures / diagrams / report | `plots.py`, `diagrams.py`, `make_report.py` |
| All parameters and the 10 scenario definitions | `config.py` |

## Scenarios

`BASELINE` (no action) · `GNSS_SPOOF` (drift) · `GNSS_SPOOF_ABRUPT` · `COMM_DOS` (100%) · `COMM_DOS_PARTIAL` (60%) ·
`COMM_DOS_NOFS` (failsafe disabled) · `REPLAY` (signed link, no anti-replay) · `REPLAY_PROTECTED` ·
`UNAUTH_CMD` (no auth) · `UNAUTH_CMD_AUTH`

## Outputs (`results/`)

- `trials.csv`: one row per trial (outcome, delays, deviations, safety indicators, …)
- `summary.csv` / `summary.json`: per-scenario performance measures (Section 8 of the brief)
- `threat_detection.json`: confusion matrix, Accuracy / Precision / Recall / F1 / FPR, threshold sweep
- `event_logs/*.jsonl`: full decision + safety event log for seed 0 of every scenario
- `figures/`: outcomes, deviation, miss distance, closest approach, delays, safety, e(k), per-scenario timelines and maps
- `diagrams/`: architecture block diagram, decision-workflow flowchart, one flowchart per attack scenario

## Suggested demo flow (Section 11)

1. Show `diagrams/architecture.png` and `map_BASELINE.png` / `timeline_BASELINE.png` (the unauthorized mission completes).
2. For each effect, show its flowchart, then its timeline (attack start → detection → decision → outcome) and its map.
3. Open the matching `event_logs/<SCENARIO>_seed0.jsonl` to show the safety check and the logged intended effect.
4. Show `outcomes.png`, `safety.png` and the protected-variant results (each effect fails against the matching control).
5. Finish with the limitations and the safety discussion.
