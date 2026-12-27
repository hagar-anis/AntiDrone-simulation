# Cyberattack-Based Anti-Drone System — Offline CPS Simulation

A cyber-physical system that detects and neutralizes unauthorized UAVs approaching a restricted site using simulated cyberattacks — GNSS spoofing, communication denial-of-service, replay attacks, and unauthorized command injection.

> **All data is simulated.** No real drone, radio link, or GNSS signal is used. The "attacks" only change values and message objects inside the simulator.

![Architecture](code/results/diagrams/architecture.png)

## Highlights

- **10 threat scenarios** covering 4 cyber-effect categories with protected/unprotected variants
- **50 Monte Carlo trials per scenario** with reproducible seeded randomness
- **Full decision pipeline** — surveillance → threat identification → safety check → cyber-effect → outcome
- **Safety-first design** — pre-engagement checks, run-time safety indicators, and no-fly zone enforcement
- **Threat detection evaluation** — confusion matrix, ROC-style threshold sweep, Accuracy / Precision / Recall / F1
- **3D replay viewer** — interactive Three.js visualization of intercept trajectories (works offline)
- **Automated report generation** — produces a complete technical report from simulation results

## Scenarios

| Category | Scenario | Description |
|----------|----------|-------------|
| Baseline | `BASELINE` | No countermeasure — UAV completes its mission |
| GNSS Spoofing | `GNSS_SPOOF` | Gradual position drift via spoofed GNSS signals |
| | `GNSS_SPOOF_ABRUPT` | Sudden large position offset |
| Comm DoS | `COMM_DOS` | 100% communication jamming |
| | `COMM_DOS_PARTIAL` | 60% packet loss |
| | `COMM_DOS_NOFS` | Full jamming, failsafe disabled |
| Replay Attack | `REPLAY` | Command replay on signed link (no anti-replay) |
| | `REPLAY_PROTECTED` | Same attack against anti-replay protection |
| Unauthorized Cmd | `UNAUTH_CMD` | Direct command injection (no authentication) |
| | `UNAUTH_CMD_AUTH` | Same attack against authenticated link |

## Project Structure

```
├── code/
│   ├── uav.py              # Target UAV simulator (navigation, autopilot, failsafe)
│   ├── comms.py             # Communication link model (integrity, auth, replay)
│   ├── monitor.py           # Surveillance & telemetry monitoring module
│   ├── effects.py           # Cyberattack-effect simulator + hostile GCS
│   ├── decision.py          # Counter-UAV decision engine & event logging
│   ├── safety.py            # Safety evaluation (pre-engagement + run-time)
│   ├── config.py            # All parameters and scenario definitions
│   ├── experiments.py       # Monte Carlo experiment runner
│   ├── threat_eval.py       # Threat detection test (confusion matrix, sweep)
│   ├── plots.py             # Figure generation
│   ├── diagrams.py          # Architecture & flowchart generation
│   ├── run_all.py           # Single entry point to run everything
│   ├── viewer/              # 3D replay viewer (Three.js, works offline)
│   └── results/             # Generated outputs (figures, logs, data)
├── report/                  # Technical report
└── brief/                   # Course project description
```

## Quick Start

```bash
cd code
pip install -r requirements.txt
python run_all.py                # 10 scenarios x 50 trials (~1 min)
```

To explore the 3D viewer, open `code/viewer/index.html` in Chrome or Edge.

## Sample Results

<p align="center">
  <img src="code/results/figures/outcomes.png" width="45%" />
  <img src="code/results/figures/safety.png" width="45%" />
</p>
<p align="center">
  <img src="code/results/figures/map_GNSS_SPOOF.png" width="45%" />
  <img src="code/results/figures/timeline_GNSS_SPOOF.png" width="45%" />
</p>

## Requirements

- Python 3.10+
- NumPy, Matplotlib, python-docx

## License

Academic project — CCY4301 Cyber-Physical Systems, Fall 2026.
