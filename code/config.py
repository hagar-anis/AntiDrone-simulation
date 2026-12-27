"""
Global configuration for the OFFLINE cyberattack-based anti-drone simulation.

IMPORTANT: every number in this file is an ASSUMED / SIMULATED modelling
parameter chosen for a classroom study. None of them is a measured property of
a real UAV, radio link, GNSS receiver or counter-UAV product.

Coordinate frame: local East-North plane in metres, origin = protected asset.
"""
from dataclasses import dataclass, field
import numpy as np

# --------------------------------------------------------------------------
# Simulation timing
# --------------------------------------------------------------------------
DT = 0.1                 # integration step [s]
T_MAX = 360.0            # hostile UAV endurance window (battery) [s]
# Case-study trial shown in the timelines, maps, event logs and 3D viewer. Chosen as a trial in which every
# scenario shows its MOST COMMON outcome over the 50 trials (seeds 6, 9 and 26 qualify; the first is used).
CASE_SEED = 6
N_TRIALS = 50            # Monte-Carlo trials per scenario (same seeds for all)
LATE_FACTOR = 1.20       # completion > 1.2 x same-seed baseline time => "DELAYED"

# --------------------------------------------------------------------------
# Protected site (restricted industrial facility, e.g. a fuel depot)
# --------------------------------------------------------------------------
ASSET = np.array([0.0, 0.0])
PROTECTED_RADIUS = 150.0          # restricted airspace around the asset [m]
WARNING_RADIUS = 800.0            # anti-drone warning / engagement zone [m]
SENSOR_RANGE = 2500.0             # simulated surveillance sensor coverage [m]
GEOFENCE_HALF = 3000.0            # simulated operating-area limit (square) [m]
# Residential block east of the site: no diversion / landing allowed here
RESIDENTIAL = (250.0, 1100.0, -350.0, 700.0)    # xmin, xmax, ymin, ymax
SAFE_LANDING = np.array([-650.0, 650.0])        # approved open-field landing zone
SAFE_LANDING_RADIUS = 80.0
# Friendly (authorised) site-inspection drone that patrols the perimeter
FRIENDLY_PATROL_RADIUS = 250.0
FRIENDLY_PATROL_SPEED = 5.0
# Coverage of AREA effects (GNSS-spoof / link-denial) around the site emitter.
# Targeted message effects (replay, forged command) have no area coverage.
AREA_EFFECT_RADIUS = 900.0

# --------------------------------------------------------------------------
# Sensors and links (simulated)
# --------------------------------------------------------------------------
RADAR_PERIOD = 0.5      # surveillance track update [s]
RADAR_SIGMA = 3.0       # track position noise (1-sigma) [m]
GNSS_PERIOD = 0.2       # UAV GNSS fix period [s]
GNSS_SIGMA = 1.5        # GNSS noise (1-sigma) [m]
TELEM_PERIOD = 0.2      # UAV telemetry downlink period [s]
HEARTBEAT_PERIOD = 0.2  # hostile GCS heartbeat period [s]
LINK_LATENCY = 0.05     # nominal one-way latency [s]

# --------------------------------------------------------------------------
# Hostile UAV mission (randomised per trial inside these ranges)
# --------------------------------------------------------------------------
LAUNCH_BEARING_DEG = (150.0, 270.0)   # bearing of launch point from asset
LAUNCH_DIST = (1500.0, 1900.0)
INGRESS_DIST = 600.0                  # ingress waypoint distance from asset
INGRESS_JITTER_DEG = 25.0
TARGET_JITTER = 20.0
CRUISE_ALT = (50.0, 80.0)
V_MAX = (10.0, 14.0)
A_MAX = 4.0
VEL_TAU = 1.0
DWELL_REQUIRED = 10.0     # true time over target needed for mission success [s]
DWELL_PLANNED = 15.0      # time the UAV *believes* it must hover [s]
TARGET_TOL = 25.0         # "over target" radius [m]
WP_TOL = 20.0
GUST_SIGMA = 0.4
IMU_BIAS = (0.03, 0.12)   # dead-reckoning velocity bias magnitude [m/s]

# --------------------------------------------------------------------------
# Threat-identification rule (fixed a priori, not tuned on test data)
# --------------------------------------------------------------------------
THREAT_CLOSING_SPEED = 1.0    # m/s
THREAT_CPA = 200.0            # predicted closest approach to asset [m]
THREAT_PERSIST = 3.0          # s
EFFECT_OPENING_PERSIST = 3.0  # s of opening range => effect observed
EK_EFFECT_THRESHOLD = 30.0    # m position disagreement => effect observed
CEASE_MARGIN = 200.0          # stop effect when UAV outbound beyond WARNING+margin


# --------------------------------------------------------------------------
# Per-trial variation (ASSUMED ranges). Drawn once per trial seed, so the SAME
# values are used in every scenario for that seed. They represent the fact that
# the defender does not know the exact autopilot settings, the operator's
# behaviour or how well each simulated effect couples to the target.
# --------------------------------------------------------------------------
VAR_LINK_TIMEOUT = (2.0, 6.0)        # link-loss failsafe timeout of the UAV [s]
VAR_GNSS_GATE = (15.0, 40.0)         # navigation-filter innovation gate [m]
VAR_GNSS_RESET_AFTER = (3.0, 8.0)    # continuous rejections before filter reset [s]
P_NAV_MONITOR = 0.20                 # share of UAVs with a GNSS-vs-inertial consistency monitor
VAR_NAV_MONITOR_THR = (40.0, 120.0)  # disagreement that makes the monitor distrust GNSS [m]
VAR_SPOOF_RATE = (1.0, 3.0)          # drift rate the effect achieves on this UAV [m/s]
VAR_DOS_COVERAGE = (0.80, 1.0)       # fraction of the nominal message loss actually achieved
VAR_REPLAY_PERIOD = (12.0, 30.0)     # interval between replayed messages [s]
VAR_FORGE_PERIOD = (1.0, 4.0)        # interval between forged commands [s]
VAR_OPERATOR_REACTION = (3.0, 10.0)  # time for the hostile operator to notice a mode change [s]
VAR_RESUME_GAP = (5.0, 12.0)         # minimum time between operator resume attempts [s]
P_IMPL_FLAW = 0.10                   # share of "protected" UAVs whose protection has an implementation gap
P_SECONDARY_FAILSAFE = 0.20          # share of failsafe-disabled UAVs with a non-disableable link-quality failsafe
VAR_SECONDARY_FAILSAFE = (20.0, 40.0)  # its averaging window [s]; lands if < 20% of heartbeats arrive in it
VAR_BURST_LENGTH = (0.5, 2.5)        # mean length of a loss burst under link denial [s] (losses come in bursts)
P_OPERATOR_WATCHES_WP = 0.50         # share of operators who notice the waypoint going backwards and correct it

# --------------------------------------------------------------------------
# Hostile payload / recording mission (descriptive layer).
# The hostile UAV's real goal is to FILM the facility and stream the footage to
# its own control centre. These constants only COUNT recording/exfiltration for
# reporting and the 3D view - they consume no randomness and never change the
# completed/diverted/interrupted outcome, which is decided exactly as before.
# --------------------------------------------------------------------------
CAPTURE_RADIUS = 60.0      # [m] camera can usefully image the facility from within this range of the true target
CAPTURE_MIN_ALT = 20.0     # [m] must be airborne to film
RECORD_SECONDS_OK = 3.0    # [s] of stable real footage counted as "usable imagery"
LINK_FRESH_FOR_TX = 1.0    # [s] heartbeat age below which the downlink can still carry footage


@dataclass(frozen=True)
class UAVProfile:
    """Security / behaviour properties of the modelled hostile UAV."""
    require_auth: bool = False      # commands must carry a valid MAC
    freshness_check: bool = False   # reject stale timestamps / repeated seq numbers
    failsafe: str = "RTL"           # action on link loss: "RTL" or "CONTINUE"
    link_timeout: float = 3.0       # s without heartbeat => link lost
    gnss_gate: float = 25.0         # innovation gate of the nav filter [m]
    gnss_reset_after: float = 5.0   # s of continuous rejection => filter reset to GNSS
    gnss_gain: float = 0.3
    # per-trial properties (filled in by sim.run_trial from the trial's variation draw)
    nav_monitor: bool = False          # GNSS-vs-inertial consistency monitor fitted
    nav_monitor_thr: float = 80.0      # [m]
    impl_flaw: bool = False            # protection present but with an implementation gap
    secondary_failsafe: float = 0.0    # >0: land after this many s without link even if failsafe disabled


@dataclass(frozen=True)
class Scenario:
    name: str
    label: str
    effect: str | None                      # None | GNSS_SPOOF | COMM_DOS | REPLAY | UNAUTH_CMD
    params: dict = field(default_factory=dict)
    profile: UAVProfile = UAVProfile()
    description: str = ""


SCENARIOS = [
    Scenario("BASELINE", "No action (baseline)", None,
             description="Unauthorised mission flown with normal navigation and communication; "
                         "the anti-drone system only observes."),
    Scenario("GNSS_SPOOF", "GNSS spoof (slow drift)", "GNSS_SPOOF",
             {"mode": "drift", "rate": 2.0, "max_offset": 450.0},
             description="Synthetic GNSS offset grows at 2 m/s (below the 25 m innovation gate) "
                         "to a maximum of 450 m in a safety-checked direction."),
    Scenario("GNSS_SPOOF_ABRUPT", "GNSS spoof (abrupt step)", "GNSS_SPOOF",
             {"mode": "step", "rate": 0.0, "max_offset": 450.0},
             description="Same 450 m offset applied as a step: tests the UAV innovation gate and "
                         "the safety impact of a filter reset."),
    Scenario("COMM_DOS", "Link denial (100% loss)", "COMM_DOS",
             {"loss": 1.0, "latency": 0.0},
             description="All command/telemetry messages dropped inside the simulator; UAV "
                         "link-loss failsafe = RTL."),
    Scenario("COMM_DOS_PARTIAL", "Link denial (60% loss)", "COMM_DOS",
             {"loss": 0.6, "latency": 0.4},
             description="Partial degradation: 60% packet loss and +0.4 s latency."),
    Scenario("COMM_DOS_NOFS", "Link denial vs. failsafe disabled", "COMM_DOS",
             {"loss": 1.0, "latency": 0.0}, UAVProfile(failsafe="CONTINUE"),
             description="100% loss against a UAV whose operator disabled the link-loss failsafe."),
    Scenario("REPLAY", "Command replay (signed link, no anti-replay)", "REPLAY",
             {"period": 20.0}, UAVProfile(require_auth=True, freshness_check=False),
             description="A recorded genuine 'SET_WP 0' command is re-sent every 20 s. MACs are "
                         "valid because the message is genuine; the UAV has no freshness check."),
    Scenario("REPLAY_PROTECTED", "Command replay vs. anti-replay UAV", "REPLAY",
             {"period": 20.0}, UAVProfile(require_auth=True, freshness_check=True),
             description="Same replay against a UAV that checks sequence numbers and timestamps."),
    Scenario("UNAUTH_CMD", "Forged LAND_AT command (no auth)", "UNAUTH_CMD",
             {"period": 2.0}, UAVProfile(require_auth=False),
             description="Unauthenticated 'LAND_AT safe zone' command; the UAV accepts any "
                         "well-formed command."),
    Scenario("UNAUTH_CMD_AUTH", "Forged command vs. authenticated UAV", "UNAUTH_CMD",
             {"period": 2.0}, UAVProfile(require_auth=True),
             description="Same forged command against a UAV that verifies message MACs."),
]

SCENARIO_BY_NAME = {s.name: s for s in SCENARIOS}
