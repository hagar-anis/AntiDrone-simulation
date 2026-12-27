# False Horizon: 3D viewer for the CPS anti-drone simulation

A 3D replay of the simulation. Everything shown comes from the Python model.

## How to open it
1. Double-click `viewer/index.html` (Chrome or Edge). No install and no internet needed.
2. Pick a scenario at the top, press Play (or space). Keys 0 to 9 switch scenario.

## How to refresh the data after changing the model
    python run_all.py          (Monte-Carlo results, feeds the "Compare all" wall)
    python export_replay.py    (records seed 0 of every scenario for the 3D view)
Then reload the page.

## How it works (for the discussion)
- `sim.py` runs one trial and records the true position, the position the UAV believes,
  flight mode, whether the cyber effect is active, e(k) and telemetry age every 0.1 s.
- `export_replay.py` saves those recordings (every 0.2 s) plus the event log and the
  results into `viewer/replay_data.js`.
- `viewer/index.html` only plays the recording back with Three.js. It does no physics.

## What each visual means
- Red drone = true position. Cyan wireframe drone = where the UAV believes it is (GNSS spoof).
  The dashed line between them is e(k).
- Grey drone = the no-action baseline at the same moment (same seed, same start).
- Green dashed line + packets = hostile operator command link. Packets falling = dropped (link denial).
- Amber/violet packets from the anti-drone station = replayed or forged commands.
  Green burst + shield = the UAV rejected it. Amber burst = the UAV accepted it.
- Violet dome = area effect coverage (GNSS spoof / link denial) while active.
- Left panel = the required decision workflow, lit up from the real event log.
- "Compare all" = Monte-Carlo summary from results/summary.csv.

All data is simulated. No real UAV, radio link or GNSS signal is involved.
