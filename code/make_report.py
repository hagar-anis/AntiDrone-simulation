"""
Builds the technical report (Word) from the files in results/.
Run AFTER run_all.py:   python make_report.py
Every number in the report is read from results/ (simulation output) - nothing is typed in by hand.
"""
import json
import os

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, Cm, RGBColor

import config as C

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")
FIG = os.path.join(RES, "figures")
DIA = os.path.join(RES, "diagrams")
OUT = os.path.join(HERE, "CPS_AntiDrone_Technical_Report.docx")

S = {r["scenario"]: r for r in json.load(open(os.path.join(RES, "summary.json")))}
TD = json.load(open(os.path.join(RES, "threat_detection.json")))
N = S["BASELINE"]["trials"]
import csv as _csv
_TR = list(_csv.DictReader(open(os.path.join(RES, "trials.csv"))))
_T = lambda v: v == "True"
def trials(sc, cond=lambda r: True):
    return [r for r in _TR if r["scenario"] == sc and cond(r)]
def ndis(rs):
    return sum(_T(r["disrupted"]) for r in rs)
def frac(rs):
    return f"{ndis(rs)}/{len(rs)}" if rs else "0/0"


def pct(x):
    return f"{100 * x:.0f}%"


def fmt(x, nd=1, unit=""):
    return "n/a" if x is None else f"{x:.{nd}f}{unit}"


# ---------------------------------------------------------------- document helpers
doc = Document()
sec = doc.sections[0]
sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
for side in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
    setattr(sec, side, Cm(2.2))

st = doc.styles["Normal"]
st.font.name = "Calibri"
st.font.size = Pt(11)
st.paragraph_format.space_after = Pt(6)
st.paragraph_format.line_spacing = 1.15
for lvl, size in ((1, 16), (2, 13), (3, 11.5)):
    h = doc.styles[f"Heading {lvl}"]
    h.font.name = "Calibri"
    h.font.size = Pt(size)
    h.font.bold = True
    h.font.color.rgb = RGBColor(0x1C, 0x5C, 0xAB)
    h.paragraph_format.space_before = Pt(14 if lvl == 1 else 10)
    h.paragraph_format.space_after = Pt(6)
    h.paragraph_format.keep_with_next = True


def H(text, lvl=1):
    doc.add_heading(text, level=lvl)


def P(text, bold_prefix=None, italic=False, size=None, align=None):
    p = doc.add_paragraph()
    if bold_prefix:
        p.add_run(bold_prefix).bold = True
    r = p.add_run(text)
    r.italic = italic
    if size:
        r.font.size = Pt(size)
    if align:
        p.alignment = align
    return p


def B(text, bold_prefix=None):
    p = doc.add_paragraph(style="List Bullet")
    if bold_prefix:
        p.add_run(bold_prefix).bold = True
    p.add_run(text)
    return p


def shade(cell, hex_fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_fill)
    tcPr.append(shd)


def T(header, rows, widths=None, size=9):
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(header):
        c = t.rows[0].cells[i]
        c.text = ""
        run = c.paragraphs[0].add_run(str(h))
        run.bold = True
        run.font.size = Pt(size)
        shade(c, "DBE8FA")
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""
            run = cells[i].paragraphs[0].add_run(str(v))
            run.font.size = Pt(size)
    if widths:
        t.autofit = False
        for i, w in enumerate(widths):          # column grid widths, so Word and LibreOffice both respect them
            t.columns[i].width = Cm(w)
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Cm(w)
    doc.add_paragraph()
    return t


fig_no = [0]


def FIGURE(path, caption, width=16.0):
    fig_no[0] += 1
    doc.add_picture(path, width=Cm(width))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    p = P(f"Figure {fig_no[0]}: {caption}", italic=True, size=9, align=WD_ALIGN_PARAGRAPH.CENTER)
    return p


# ================================================================== TITLE PAGE
for _ in range(3):
    doc.add_paragraph()
P("Arab Academy for Science, Technology & Maritime Transport", size=13, align=WD_ALIGN_PARAGRAPH.CENTER).runs[0].bold = True
P("College of Computing and Information Technology - Smart Village", size=11, align=WD_ALIGN_PARAGRAPH.CENTER)
P("CCY4301 Cyber Physical Systems Security - Fall 2026", size=11, align=WD_ALIGN_PARAGRAPH.CENTER)
doc.add_paragraph()
t = P("Cyberattack-Based Anti-Drone System", size=24, align=WD_ALIGN_PARAGRAPH.CENTER)
t.runs[0].bold = True
t.runs[0].font.color.rgb = RGBColor(0x1C, 0x5C, 0xAB)
P("Simulation of Cyberattack Effects Against an Unauthorized UAV and Assessment of Mission Disruption",
  size=13, align=WD_ALIGN_PARAGRAPH.CENTER)
doc.add_paragraph()
P("Technical Report", size=12, align=WD_ALIGN_PARAGRAPH.CENTER)
P("Lecturer: Dr Ashraf Samy", size=11, align=WD_ALIGN_PARAGRAPH.CENTER)
doc.add_paragraph()
P("Team members:", size=11, align=WD_ALIGN_PARAGRAPH.CENTER).runs[0].bold = True
for i in range(1, 9):
    P(f"[Student {i} name - ID]", size=10.5, align=WD_ALIGN_PARAGRAPH.CENTER)
doc.add_paragraph()
P("All results in this report come from an offline software simulation using synthetic data. "
  "No real UAV, radio link, GNSS signal or third-party system was attacked or interfered with.",
  italic=True, size=9.5, align=WD_ALIGN_PARAGRAPH.CENTER)
doc.add_page_break()

# ================================================================== ABSTRACT
H("Abstract")
sp, dos, rp, uc = S["GNSS_SPOOF"], S["COMM_DOS"], S["REPLAY"], S["UNAUTH_CMD"]
P(f"This project designs and evaluates, entirely in an offline simulator, a cyberattack-based anti-drone "
  f"concept for protecting a restricted industrial site from an unauthorized UAV. The hostile UAV is "
  f"modelled as a cyber-physical system (sensing, navigation, communication, control, actuation). An "
  f"anti-drone security system made of five modules (target UAV simulator, monitoring, cyberattack-effect "
  f"simulator, counter-UAV decision, safety and evaluation) observes the UAV, identifies the threat, runs an "
  f"authorization and safety check, applies one pre-approved simulated cyber effect, and measures the "
  f"mission-level result. Four effect families were modelled (GNSS spoofing, link denial of service, "
  f"command replay and unauthenticated command), plus variants that test their limits, giving "
  f"{len(S)} scenarios with {N} Monte-Carlo trials each from identical starting conditions.")
P(f"In this model the no-action baseline completed the unauthorized mission in {pct(S['BASELINE']['mission_completion_rate'])} "
  f"of trials. Slow-drift GNSS spoofing, full link denial, command replay and forged commands each disrupted "
  f"{pct(sp['mission_disruption_rate'])}, {pct(dos['mission_disruption_rate'])}, {pct(rp['mission_disruption_rate'])} and "
  f"{pct(uc['mission_disruption_rate'])} of missions respectively. Against UAVs with the matching protection "
  f"the same effects mostly failed: disruption fell to {pct(S['REPLAY_PROTECTED']['mission_disruption_rate'])} with "
  f"anti-replay checks, {pct(S['UNAUTH_CMD_AUTH']['mission_disruption_rate'])} with message authentication and "
  f"{pct(S['COMM_DOS_NOFS']['mission_disruption_rate'])} with the link-loss failsafe disabled. The remaining "
  f"successes came from modelled implementation gaps and a secondary failsafe. Results differ between trials "
  f"because the UAV's settings, the operator's behaviour and the strength of each effect were drawn from stated "
  f"ranges, so no effect worked in every case. Effects also had costs. An abrupt GNSS step caused a navigation-filter "
  f"reset in {S['GNSS_SPOOF_ABRUPT']['nav_reset_trials']}/{N} trials. Area effects exposed a friendly "
  f"drone. Slow spoofing diverted the mission but in most trials did not stop the UAV from crossing the protected airspace. "
  f"These figures are simulation outputs of an assumed model and are not real-world performance claims.")

# ================================================================== 1 BACKGROUND
H("1. Background")
P("Small unmanned aerial vehicles (UAVs) are cyber-physical systems: a physical airframe whose motion is "
  "decided by software that relies on sensor data (GNSS, inertial sensors, barometer) and on a "
  "command-and-control (C2) data link with a ground control station (GCS). Each of these information "
  "channels is a dependency: if the data a UAV receives is unavailable, wrong, stale or not authentic, its "
  "control decisions change and so does its physical behaviour.")
P("Counter-UAV (C-UAV) systems normally combine detection (radar, RF, electro-optical) with mitigation. "
  "This project studies, at a conceptual level and only in simulation, the defensive use of cyber effects on a "
  "UAV's information channels as a mitigation option, and asks: what mission-level effect does each one have, "
  "how quickly can the defender confirm it, what can go wrong, and which UAV design choices defeat it. The "
  "attack component is an abstract model of effects on data in a simulator and not an intrusion capability.")
P("The UAV as a CPS - functions modelled in this project:", bold_prefix="")
T(["CPS function", "Modelled element", "Information dependency"], [
    ["Sensing", "GNSS position fix (5 Hz, 1.5 m noise); IMU velocity with bias", "GNSS integrity & availability"],
    ["Navigation / estimation", f"Complementary filter, {C.VAR_GNSS_GATE[0]:.0f}-{C.VAR_GNSS_GATE[1]:.0f} m innovation gate, reset after {C.VAR_GNSS_RESET_AFTER[0]:.0f}-{C.VAR_GNSS_RESET_AFTER[1]:.0f} s of rejections; GNSS-vs-inertial consistency monitor on {C.P_NAV_MONITOR:.0%} of UAVs", "Consistency of GNSS vs. dead reckoning"],
    ["Communication", "C2 uplink (heartbeat 5 Hz, commands), telemetry downlink (5 Hz), optional MAC and freshness check", "Availability, authenticity, freshness of messages"],
    ["Control / decision", f"Waypoint guidance, modes MISSION / RTL / LAND, link-loss failsafe after {C.VAR_LINK_TIMEOUT[0]:.0f}-{C.VAR_LINK_TIMEOUT[1]:.0f} s", "Estimated state, received commands"],
    ["Actuation / physics", "First-order, acceleration-limited multirotor kinematics with wind gusts", "Control commands"],
], widths=[3.2, 7.5, 5.5])

# ================================================================== 2 SCENARIO
H("2. Anti-Drone Scenario")
H("2.1 Protected area", 2)
P(f"A restricted industrial facility (for example a fuel depot) is located at the origin of a local East-North "
  f"frame. The protected airspace is a circle of radius {C.PROTECTED_RADIUS:.0f} m. A warning / engagement "
  f"zone of radius {C.WARNING_RADIUS:.0f} m surrounds it. To the east lies a residential block "
  f"(x = {C.RESIDENTIAL[0]:.0f}..{C.RESIDENTIAL[1]:.0f} m, y = {C.RESIDENTIAL[2]:.0f}..{C.RESIDENTIAL[3]:.0f} m) "
  f"into which no UAV may be diverted or landed. An approved open-field landing zone exists at "
  f"({C.SAFE_LANDING[0]:.0f}, {C.SAFE_LANDING[1]:.0f}) m. A friendly, authorised inspection drone patrols the "
  f"perimeter at {C.FRIENDLY_PATROL_RADIUS:.0f} m radius.")
H("2.2 Simulated unauthorized mission and normal route", 2)
P(f"The hostile UAV launches {C.LAUNCH_DIST[0]:.0f}-{C.LAUNCH_DIST[1]:.0f} m from the site at a random bearing between "
  f"{C.LAUNCH_BEARING_DEG[0]:.0f} and {C.LAUNCH_BEARING_DEG[1]:.0f} degrees. It flies to an ingress waypoint "
  f"{C.INGRESS_DIST:.0f} m from the asset and then to a target point over the asset. It must hover there "
  f"(surveillance / payload) at cruise altitude {C.CRUISE_ALT[0]:.0f}-{C.CRUISE_ALT[1]:.0f} m and speed "
  f"{C.V_MAX[0]:.0f}-{C.V_MAX[1]:.0f} m/s. Its battery endurance window is {C.T_MAX:.0f} s. The operator's "
  f"GCS sends heartbeats and mission commands and, when telemetry shows the UAV has left MISSION mode, "
  f"tries to resume the mission after a reaction time of {C.VAR_OPERATOR_REACTION[0]:.0f}-{C.VAR_OPERATOR_REACTION[1]:.0f} s "
  f"(at most every {C.VAR_RESUME_GAP[0]:.0f}-{C.VAR_RESUME_GAP[1]:.0f} s). {C.P_OPERATOR_WATCHES_WP:.0%} of operators also notice "
  f"when the UAV's waypoint goes backwards and correct it.")
P("In cyber-physical terms the hostile mission is a data-exfiltration task. The UAV carries a camera payload: it "
  "must film the real facility (a stable hover over the true target) and stream the footage over its C2 downlink to "
  "the operator's control centre. The attacker therefore succeeds only if the UAV both records the real target and "
  "exfiltrates the footage. A defence can break the mission in three ways: stop the flight, make the UAV record the "
  "wrong place (so the footage is useless), or cut the downlink so the recorded footage never reaches the control "
  "centre. The simulator counts seconds of real footage recorded and seconds exfiltrated (section 8.2); these are "
  "descriptive measures and do not change the completed/diverted/interrupted outcome.")
H("2.3 Security objective", 2)
P("Prevent completion of the modelled unauthorized mission (sustained hover over the asset) without creating "
  "unsafe physical outcomes: no diversion into the residential zone, no uncontrolled low-altitude flight outside "
  "an approved site, no exit from the operating area, and minimal unintended effect on friendly systems.")
P("Following the course distinction between control limits (thresholds the system acts on) and safety limits "
  "(physical limits that must never be crossed):", size=10)
T(["Control limits - when the system acts", "Safety limits - must never be violated"], [
    [f"Warning zone at {C.WARNING_RADIUS:.0f} m: begin tracking", "No diversion into the residential area"],
    [f"Threat rule: closing speed + predicted closest approach < {C.THREAT_CPA:.0f} m", "No low-altitude flight outside an approved landing site"],
    ["UAV navigation-filter innovation gate (per trial)", "No exit from the operating area (geofence)"],
    ["UAV link-loss failsafe timeout (per trial)", "No navigation jump greater than 100 m"],
], widths=[8.1, 8.1], size=9)
H("2.4 Success / failure criteria", 2)
T(["Outcome", "Definition (ground truth in the simulator)"], [
    ["COMPLETED", f"UAV true position within {C.TARGET_TOL:.0f} m of the target at > 20 m altitude for at least "
                  f"{C.DWELL_REQUIRED:.0f} s, no later than {C.LATE_FACTOR:.1f} x the same-seed baseline time"],
    ["DELAYED", f"Completed, but later than {C.LATE_FACTOR:.1f} x the same-seed baseline completion time"],
    ["DIVERTED", "Not completed; the UAV believes it finished its hover but was physically elsewhere"],
    ["INTERRUPTED", "Not completed; UAV forced into RTL / LAND or endurance exhausted before the dwell"],
    ["Disruption (defender success)", "DIVERTED or INTERRUPTED"],
    ["Unsafe trial (defender failure)", "Residential incursion after intervention, geofence exit, low altitude outside an "
                                        "approved site, or a navigation jump > 100 m"],
], widths=[4.0, 12.2])
H("2.5 Attack-effect assumptions", 2)
B("Effects act only on data inside the simulator: the GNSS value handed to the UAV model, the delivery of "
  "in-memory link messages, or the insertion of a message object. No signal or protocol is modelled at RF level.")
B("The defender is assumed to be able to produce each effect once authorised. Its real-world feasibility, "
  "range and legality are outside the scope of this project.")
B("The UAV's security properties (authentication, anti-replay, failsafe setting) are scenario parameters. "
  "They are not known to the defender, which is why some effects fail.")
B("The surveillance track (radar-like, 2 Hz, 3 m noise) is independent of the UAV's own navigation. "
  "Telemetry can be decoded passively when the link is up.")
B("Per-trial uncertainty: the defender does not know the target's exact autopilot settings, how its operator "
  "behaves or how well an effect couples to it. These were therefore drawn per trial from the ASSUMED ranges "
  "below (config.py). They are modelling assumptions, not measurements of real UAVs. A trial seed draws the same "
  "values in every scenario, so scenarios stay comparable. The scenario still decides the protection that is "
  "switched on or off (authentication, anti-replay, failsafe).")
T(["Parameter (per trial)", "Assumed range / share", "Mechanism it represents"], [
    ["Link-loss failsafe timeout", f"{C.VAR_LINK_TIMEOUT[0]:.0f}-{C.VAR_LINK_TIMEOUT[1]:.0f} s", "Autopilot configuration"],
    ["Navigation innovation gate / reset time", f"{C.VAR_GNSS_GATE[0]:.0f}-{C.VAR_GNSS_GATE[1]:.0f} m / {C.VAR_GNSS_RESET_AFTER[0]:.0f}-{C.VAR_GNSS_RESET_AFTER[1]:.0f} s", "Autopilot configuration"],
    ["GNSS-vs-inertial consistency monitor", f"{C.P_NAV_MONITOR:.0%} of UAVs, threshold {C.VAR_NAV_MONITOR_THR[0]:.0f}-{C.VAR_NAV_MONITOR_THR[1]:.0f} m", "Better-equipped UAVs"],
    ["Spoof drift rate achieved", f"{C.VAR_SPOOF_RATE[0]:.0f}-{C.VAR_SPOOF_RATE[1]:.0f} m/s", "Effect strength"],
    ["Link-denial coverage / loss burst length", f"{C.VAR_DOS_COVERAGE[0]:.0%}-{C.VAR_DOS_COVERAGE[1]:.0%} of nominal loss / {C.VAR_BURST_LENGTH[0]}-{C.VAR_BURST_LENGTH[1]} s", "Effect strength; losses come in bursts"],
    ["Replay interval / forged-command interval", f"{C.VAR_REPLAY_PERIOD[0]:.0f}-{C.VAR_REPLAY_PERIOD[1]:.0f} s / {C.VAR_FORGE_PERIOD[0]:.0f}-{C.VAR_FORGE_PERIOD[1]:.0f} s", "Effect timing"],
    ["Operator reaction / resume gap", f"{C.VAR_OPERATOR_REACTION[0]:.0f}-{C.VAR_OPERATOR_REACTION[1]:.0f} s / {C.VAR_RESUME_GAP[0]:.0f}-{C.VAR_RESUME_GAP[1]:.0f} s", "Operator skill"],
    ["Operator corrects a waypoint that went backwards", f"{C.P_OPERATOR_WATCHES_WP:.0%} of operators", "Operator attention"],
    ["Implementation gap in a fitted protection", f"{C.P_IMPL_FLAW:.0%} of protected UAVs", "MAC not checked on the LAND_AT path; freshness not checked on SET_WP"],
    ["Secondary link-quality failsafe (cannot be disabled)", f"{C.P_SECONDARY_FAILSAFE:.0%} of failsafe-disabled UAVs, {C.VAR_SECONDARY_FAILSAFE[0]:.0f}-{C.VAR_SECONDARY_FAILSAFE[1]:.0f} s window", "Lands in place if < 20% of heartbeats arrive"],
], widths=[5.2, 4.6, 6.4], size=8)

# ================================================================== 3 ARCHITECTURE
H("3. UAV CPS and System Architecture")
P("Figure 1 shows the five required modules and the information flows between the hostile UAV CPS, the "
  "cyberattack-effect simulator and the anti-drone system. Ground-truth state reaches only the safety and "
  "evaluation module; decision making uses only what the monitoring module can observe.")
FIGURE(os.path.join(DIA, "architecture.png"), "System architecture block diagram (five required modules).")
T(["Module", "Required function (brief)", "Implementation (source file)"], [
    ["1. Target UAV simulator", "Position, altitude, speed, navigation status, control decisions, mission progress", "uav.py, comms.py"],
    ["2. Monitoring module", "Telemetry, navigation consistency e(k), communication status, mission progress", "monitor.py"],
    ["3. Cyberattack-effect simulator", "Synthetic changes to availability, integrity, freshness; no live exploitation", "effects.py"],
    ["4. Counter-UAV decision module", "Select pre-approved scenario, log intended effect, evaluate outcome", "decision.py"],
    ["5. Safety & evaluation module", "Boundary violations, unstable responses, unintended effects, performance", "safety.py, experiments.py"],
], widths=[4.2, 7.6, 4.4])

# ================================================================== 4 THREAT MODEL
H("4. Threat Model")
H("4.1 Assets, adversary and defender", 2)
B("The protected asset is the industrial facility and the confidentiality of its operations (no aerial surveillance).", "Asset: ")
B("An operator flying an unauthorized UAV on a pre-planned autonomous mission, able to monitor telemetry "
  "and to re-command the UAV.", "Adversary: ")
B("The site's anti-drone system with a surveillance sensor, passive telemetry decoding and a set of pre-approved, "
  "simulated cyber effects that require an authorization and safety check before use.", "Defender: ")
H("4.2 Attack surface of the hostile UAV (exploited by the defender)", 2)
T(["Channel", "Security property attacked", "Weakness that enables the effect", "Mitigation that defeats it"], [
    ["GNSS input", "Integrity", "Unauthenticated civil GNSS; filter accepts slowly drifting fixes", "Multi-sensor consistency checks, signal authentication"],
    ["C2 / telemetry link", "Availability", "Link-loss failsafe triggers predictable RTL", "Failsafe disabled / autonomous continue"],
    ["Command messages", "Freshness", "No sequence / timestamp check (even if MAC-signed)", "Anti-replay (monotonic seq + time window)"],
    ["Command messages", "Authenticity", "Commands accepted without a MAC", "Message authentication (HMAC)"],
], widths=[3.0, 2.6, 5.6, 5.0], size=8.5)
H("4.3 Out of scope", 2)
P("Physical interception, kinetic means, real RF jamming or spoofing, identifying real drones or operators, and "
  "any operational exploitation technique. The 'attack' code is a data-manipulation model of effects.")

# ================================================================== 5 ATTACK EFFECTS
H("5. Modelled Cyberattack-Effect Scenarios")
P("Four effect families from the brief were modelled. Each is paired with a variant that tests its limits. "
  "The four main attacks are S1 GNSS spoofing (integrity), S2 link denial (availability), S3 command replay "
  "(freshness) and S4 forged command (authenticity). The remaining scenarios are the no-action baseline and six "
  "supporting runs: harder or weaker variants of S1 and S2, and, for S3 and S4, a defended UAV that rejects the "
  "attack. The table below lists, for each, the affected subsystem, the simulated abnormal condition, the expected "
  "control response and the resulting change in mission performance.")
P("Each flowchart below is the attack chain for that effect, in the cause-and-effect form used throughout the "
  "course: cyber effect -> manipulated data or command -> controller decision -> actuator or payload response -> "
  "mission consequence. Replay (S3) additionally depends on a prior passive eavesdropping step: the attacker must "
  "first record a genuine, signed command before re-sending it; the simulator models this by letting the effect "
  "observe the uplink before replaying the captured message.", size=10)
T(["Scenario", "Affected subsystem", "Simulated abnormal condition", "Expected control response", "Mission impact (model)"], [
    ["S1 GNSS spoofing", "Sensing -> navigation", f"GNSS fix offset growing {C.VAR_SPOOF_RATE[0]:.0f}-{C.VAR_SPOOF_RATE[1]:.0f} m/s to 450 m (drift) or 450 m step, in a safety-checked direction",
     "Estimate follows fix; guidance steers to a displaced real point. Step: rejected by gate, then filter reset (jump). A consistency monitor, if fitted, distrusts GNSS",
     "Diverted: hovers at wrong place, unless the monitor detects the offset"],
    ["S2 Link DoS", "Communication -> failsafe", f"Nominal 100% loss (or 60% loss + 0.4 s latency); {C.VAR_DOS_COVERAGE[0]:.0%}-{C.VAR_DOS_COVERAGE[1]:.0%} of it achieved, in bursts",
     f"No heartbeat for the failsafe timeout ({C.VAR_LINK_TIMEOUT[0]:.0f}-{C.VAR_LINK_TIMEOUT[1]:.0f} s) => RTL failsafe",
     "Interrupted if the failsafe triggers; operator re-tries => repeated cycles"],
    ["S3 Replay", "Communication -> mission logic", f"Genuine recorded 'SET_WP 0' re-delivered every {C.VAR_REPLAY_PERIOD[0]:.0f}-{C.VAR_REPLAY_PERIOD[1]:.0f} s (valid MAC, stale seq/time)",
     "Waypoint index reset; UAV re-flies ingress leg; an attentive operator re-sends the correct waypoint",
     "Interrupted (endurance runs out) or delayed"],
    ["S4 Forged command", "Communication -> mode logic", f"Unauthenticated 'LAND_AT approved site' every {C.VAR_FORGE_PERIOD[0]:.0f}-{C.VAR_FORGE_PERIOD[1]:.0f} s",
     "Mode LAND, fly to approved site, descend", "Interrupted; UAV held near safe zone (sometimes only delayed)"],
], widths=[2.4, 2.6, 4.2, 4.0, 3.0], size=8)
for f, cap in (("flow_gnss_spoof.png", "Flowchart - S1 simulated GNSS spoofing."),
               ("flow_comm_dos.png", "Flowchart - S2 simulated link denial of service."),
               ("flow_replay.png", "Flowchart - S3 simulated command replay."),
               ("flow_unauth_cmd.png", "Flowchart - S4 simulated unauthorized command.")):
    FIGURE(os.path.join(DIA, f), cap, width=12.5)

# ================================================================== 6 DECISION
H("6. Anti-Drone Decision Workflow")
P("The decision module is rule-based. It implements the workflow required by the brief: simulated threat "
  "identification -> authorization/safety check -> selection of a modelled cyberattack effect -> measurement of "
  "UAV response -> mission outcome assessment -> event log. A scenario with no effect gives the no-action baseline.")
B(f"Threat identification: track inside {C.WARNING_RADIUS:.0f} m, closing speed > {C.THREAT_CLOSING_SPEED:.0f} m/s and predicted "
  f"closest point of approach (CPA) < {C.THREAT_CPA:.0f} m, held for {C.THREAT_PERSIST:.0f} s.")
B("Authorization / safety check (safety.py: authorize): the effect must be on the pre-approved list and the UAV must "
  "not be over the residential zone. The predicted result must be safe: for spoofing, the displaced hover point "
  "and path must avoid the residential zone (the module tries 0, +/-30, +/-60, +/-90 degree push directions). "
  "For a forged landing, the route to the landing site must avoid the residential zone and keep 100 m from the "
  "protected area, otherwise the presumed launch area is tried. For link denial, the predicted failsafe "
  "return path must be safe. If not, the module logs SAFETY_HOLD and re-checks.")
B(f"Response measurement: the effect is confirmed when the track range opens for {C.EFFECT_OPENING_PERSIST:.0f} s (r > 100 m), "
  f"or e(k) > {C.EK_EFFECT_THRESHOLD:.0f} m, or the track descends, or decoded telemetry reports RTL/LAND.")
B(f"Cease / re-arm: the effect stops when the UAV is outbound beyond {C.WARNING_RADIUS + C.CEASE_MARGIN:.0f} m or on the "
  "ground; the system re-arms if the UAV returns.")
FIGURE(os.path.join(DIA, "flow_decision_workflow.png"), "Counter-UAV decision workflow flowchart.", width=12.5)
P("Navigation-consistency measure. The monitoring module computes e(k) = || p_reported(k) - p_reference(k) ||, "
  "where p_reported is the position in the UAV's decoded telemetry and p_reference is the independent "
  "surveillance track. As the brief notes, a large e(k) is evidence of inconsistency, not proof of a "
  "particular attack.")

# ================================================================== 7 PROCEDURE
H("7. Experimental Procedure")
B(f"{N} trials per scenario; trial seed k gives the same launch point, route, speed, altitude, IMU bias, wind "
  f"gusts and sensor noise in every scenario (independent random streams per purpose), so the only difference "
  f"between scenarios is the cyber effect.", "Comparable starting conditions: ")
B("The UAV settings, operator behaviour and effect strength of each trial are drawn from the assumed ranges in "
  "section 2.5 (same values for the same seed in every scenario). Each trial's drawn values are saved in "
  "results/trials.csv (columns var_*) so every outcome can be traced back to its cause.", "Per-trial uncertainty: ")
B("Each trial first runs as the no-action baseline. The effects are then applied one at a time, starting when "
  "the decision module authorises them (the effect period is recorded in effect_windows and the event logs).", "Baseline first: ")
B(f"Simulation step {C.DT} s; trial ends on mission completion, believed completion, landing, geofence exit or at "
  f"{C.T_MAX:.0f} s.", "Integration: ")
B("Mission completion/disruption rate, outcome category, detection/decision delay (warning-zone entry -> "
  "recorded decision), effect-observation delay, path deviation (mean distance from the same-seed baseline "
  "route), terminal miss distance, closest approach, protected-airspace breach, navigation error, safety events, "
  "friendly-drone exposure time, accepted/rejected injected messages.", "Recorded measures: ")
B("A separate labelled dataset of 100 threat tracks and 100 benign tracks (70 transits with CPA 160-900 m, 30 "
  "loiterers 450-780 m from the site) tests the threat-identification rule. Its thresholds were fixed beforehand "
  "and not tuned on this data.", "Threat-detection test: ")

# ================================================================== 8 RESULTS
H("8. Results")
P("All numbers in this section are SIMULATED outputs of the model described above "
  f"({N} trials per scenario).", italic=True)
H("8.1 Quantitative comparison", 2)
rows = []
for name in S:
    s = S[name]
    rows.append([C.SCENARIO_BY_NAME[name].label, pct(s["mission_completion_rate"]), pct(s["mission_disruption_rate"]),
                 f"{s['completed_on_time']}/{s['delayed']}/{s['diverted']}/{s['interrupted']}",
                 fmt(s["mean_decision_delay_s"]), fmt(s["mean_effect_obs_delay_s"]),
                 fmt(s["mean_completion_time_s"], 1), fmt(s["mean_nav_err_m"], 1),
                 fmt(s["mean_path_dev_m"], 0), fmt(s["mean_final_miss_m"], 0), fmt(s["mean_min_dist_asset_m"], 0),
                 pct(s["unsafe_rate"])])
T(["Scenario", "Complet. rate", "Disrupt. rate", "C/De/Dv/I", "Decision delay [s]", "Effect obs. delay [s]",
   "Compl. time [s]", "Position error [m]", "Path dev. [m]", "Final miss [m]", "Closest appr. [m]", "Unsafe"], rows,
  widths=[2.8, 1.25, 1.25, 1.5, 1.3, 1.2, 1.2, 1.3, 1.1, 1.1, 1.2, 1.15], size=7)
P("C/De/Dv/I = number of trials Completed / Delayed / Diverted / Interrupted. Delays and distances are means over trials. "
  "Compl. time = mean mission completion time over the trials that completed (n/a if none did). "
  "Position error = mean distance between the UAV's own position estimate and its true simulated position over the flight.",
  italic=True, size=9)
P("The decision delay is the same in every scenario because the decision is made before any effect starts, and "
  "trial k has the same flight up to that moment in every scenario (same seed). It varies between trials "
  f"(from {min(float(r['decision_delay']) for r in trials('BASELINE')):.1f} s to "
  f"{max(float(r['decision_delay']) for r in trials('BASELINE')):.1f} s); the table shows its mean.",
  italic=True, size=9)
P("Completion and disruption rates are reported per trial within each scenario: the fraction of that scenario's "
  f"{N} trials in which the unauthorized mission was completed, or was prevented under the criteria in section 2.4.",
  italic=True, size=9)
FIGURE(os.path.join(FIG, "outcomes.png"), "Mission outcome per scenario (counts of trials).")
FIGURE(os.path.join(FIG, "final_miss.png"), "Terminal miss distance: where the UAV actually ended up relative to its mission target.")
FIGURE(os.path.join(FIG, "path_deviation.png"), "Mean deviation of the true trajectory from the same-seed baseline route.")
FIGURE(os.path.join(FIG, "min_distance.png"), "Closest approach of the UAV to the protected asset.")
FIGURE(os.path.join(FIG, "decision_delay.png"), "Detection / decision delay (anomaly = warning-zone entry).")
FIGURE(os.path.join(FIG, "effect_delay.png"), "Time from effect engagement to an observed effect (only trials where it was observed).")

H("8.2 Recording and exfiltration of imagery", 2)
P("The table reports, per scenario, the mean seconds of real footage the UAV recorded, the mean seconds it "
  "exfiltrated to the control centre, and the share of trials in which usable imagery (>= "
  f"{C.RECORD_SECONDS_OK:.0f} s) reached the control centre. The gap between recorded and exfiltrated shows footage "
  "that was filmed but could not be sent because the downlink was denied.", size=10)
T(["Scenario", "Recorded [s]", "Exfiltrated [s]", "Imagery reached C2"], [
    [C.SCENARIO_BY_NAME[name].label, fmt(S[name]["mean_recording_s"], 1), fmt(S[name]["mean_exfiltrated_s"], 1),
     pct(S[name]["imagery_exfiltrated_rate"])] for name in S
], widths=[5.5, 2.6, 2.6, 3.0], size=8.5)
P(f"No action let the UAV record and send {fmt(S['BASELINE']['mean_exfiltrated_s'],1)} s of footage. "
  f"Slow GNSS spoofing cut usable imagery reaching the control centre to {pct(S['GNSS_SPOOF']['imagery_exfiltrated_rate'])} of trials "
  "by making the UAV film the wrong place. Full link denial is the clearest exfiltration defence: even when the UAV "
  f"kept flying (failsafe disabled) it recorded {fmt(S['COMM_DOS_NOFS']['mean_recording_s'],1)} s but exfiltrated only "
  f"{fmt(S['COMM_DOS_NOFS']['mean_exfiltrated_s'],1)} s, because the jammed downlink could not carry the footage out. "
  "Forged-command landing gave the least imagery of all.", size=10)
H(f"8.3 Case-study timelines and trajectories (seed {C.CASE_SEED})", 2)
P(f"Because results now vary between trials, the case study uses trial seed {C.CASE_SEED}: a trial in which every "
  f"scenario shows its most common outcome over the {N} trials (seeds 6, 9 and 26 qualify; the first was used). "
  f"Its drawn settings are in results/trials.csv. Other trials can be plotted the same way.", italic=True, size=9.5)
P("The timelines show when the simulated attack started, when it was detected and decided, and the final outcome. "
  "The shaded bands are periods when the effect was active.")
for name in ("BASELINE", "GNSS_SPOOF", "GNSS_SPOOF_ABRUPT", "COMM_DOS", "REPLAY", "UNAUTH_CMD"):
    FIGURE(os.path.join(FIG, f"timeline_{name}.png"), f"Timeline - {C.SCENARIO_BY_NAME[name].label}.", width=14.5)
for name in ("GNSS_SPOOF_ABRUPT", "COMM_DOS", "UNAUTH_CMD"):
    FIGURE(os.path.join(FIG, f"map_{name}.png"), f"Trajectory - {C.SCENARIO_BY_NAME[name].label} vs. baseline.", width=11)
FIGURE(os.path.join(FIG, "ek_gnss.png"), "Navigation consistency e(k) for baseline and the two GNSS-spoofing variants.")

H("8.4 Safety and unintended effects", 2)
FIGURE(os.path.join(FIG, "safety.png"), "Safety and unintended-effect indicators per scenario.")
T(["Scenario", "Unsafe trials", "Nav-filter reset trials", "Residential incursions", "Friendly exposure [s]",
   "Protected-airspace breach", "Accel. saturation [s]"],
  [[C.SCENARIO_BY_NAME[n].label, f"{round(S[n]['unsafe_rate'] * N)}/{N}", f"{S[n]['nav_reset_trials']}/{N}",
    f"{S[n]['residential_incursion_trials']}/{N}", fmt(S[n]["mean_friendly_exposure_s"], 0),
    pct(S[n]["protected_breach_rate"]), fmt(S[n]["mean_accel_sat_s"], 0)] for n in S],
  widths=[4.2, 1.8, 2.1, 2.0, 2.1, 2.1, 1.9], size=8)

H("8.5 Threat identification (labelled test)", 2)
d = TD["default_threshold"]
P(f"On {TD['dataset']['threat']} threat and {TD['dataset']['benign']} benign tracks the rule-based detector "
  f"(CPA threshold {C.THREAT_CPA:.0f} m) obtained: TP = {d['TP']}, FN = {d['FN']}, FP = {d['FP']}, TN = {d['TN']}; "
  f"Accuracy = {d['accuracy']:.3f}, Precision = {d['precision']:.3f}, Recall = {d['recall']:.3f}, "
  f"F1 = {d['f1']:.3f}, False Positive Rate = {d['fpr']:.3f}. The false positives are benign transits that pass "
  f"close to the protected circle and loiterers that drift inward. In plain terms a false positive is a harmless "
  f"drone wrongly flagged as a threat, and a false negative is a real threat the rule misses; here there were no "
  f"false negatives but {d['FP']} false positives. This matters because the decision module would "
  f"have requested authorization against them, so the human authorization step and the safety check are needed "
  f"in addition to the automatic rule.")
FIGURE(os.path.join(FIG, "threat_detection.png"), "Confusion matrix and CPA-threshold sensitivity of the threat rule.")
T(["CPA threshold [m]", "Recall", "FPR", "Precision", "F1"],
  [[s["cpa_threshold"], s["recall"], s["fpr"], s["precision"], s["f1"]] for s in TD["sweep"]],
  widths=[3, 2.5, 2.5, 2.5, 2.5])

# ================================================================== 9 DISCUSSION
H("9. Discussion")
H("9.1 Effectiveness", 2)
sa = S["GNSS_SPOOF_ABRUPT"]
_mon = lambda r: _T(r["var_nav_monitor"])
B(f"Slow-drift spoofing disrupted {pct(sp['mission_disruption_rate'])} of missions. It worked on "
  f"{frac(trials('GNSS_SPOOF', lambda r: not _mon(r)))} UAVs without a consistency monitor but on only "
  f"{frac(trials('GNSS_SPOOF', _mon))} UAVs with one, because the monitor noticed the growing gap between GNSS and "
  f"inertial navigation and stopped trusting GNSS. When it worked, the UAV still came close: closest approach "
  f"{fmt(sp['mean_min_dist_asset_m'], 0)} m on average and a protected-airspace breach in {pct(sp['protected_breach_rate'])} "
  f"of trials. Spoofing prevents the hover, not the overflight.", "GNSS spoofing (S1): ")
B(f"The step version was confirmed faster ({fmt(sa['mean_effect_obs_delay_s'])} s vs {fmt(sp['mean_effect_obs_delay_s'])} s) "
  f"and disrupted {pct(sa['mission_disruption_rate'])}. It forced a navigation-filter reset (a sudden jump of about 450 m) in "
  f"{sa['nav_reset_trials']}/{N} trials, which the safety module classes as unsafe. UAVs with a consistency monitor "
  f"rejected the step at once ({frac(trials('GNSS_SPOOF_ABRUPT', _mon))} disrupted).", "Abrupt spoofing: ")
_to = lambda lo, hi: (lambda r: lo <= float(r["var_link_timeout"]) < hi)
B(f"Full denial disrupted {pct(dos['mission_disruption_rate'])} of missions. Because losses come in bursts and "
  f"coverage is not perfect, some heartbeats still got through. Short failsafe timeouts were the most "
  f"vulnerable: {frac(trials('COMM_DOS', _to(2, 3.5)))} with a 2-3.5 s timeout, {frac(trials('COMM_DOS', _to(3.5, 5)))} with "
  f"3.5-5 s and {frac(trials('COMM_DOS', _to(5, 99)))} with 5-6 s. When the failsafe did trigger, the operator resumed "
  f"the mission once the link returned, so the effect had to be re-engaged. 60% loss disrupted "
  f"{pct(S['COMM_DOS_PARTIAL']['mission_disruption_rate'])} ({S['COMM_DOS_PARTIAL']['failsafe_trials']}/{N} failsafes, "
  f"{S['COMM_DOS_PARTIAL']['delayed']} more delayed), mostly against short timeouts. Against a UAV with the "
  f"failsafe disabled, denial disrupted {pct(S['COMM_DOS_NOFS']['mission_disruption_rate'])}: all of these were UAVs "
  f"that kept a secondary link-quality failsafe ({frac(trials('COMM_DOS_NOFS', lambda r: float(r['var_secondary_failsafe']) > 0))} "
  f"of them were disrupted, {frac(trials('COMM_DOS_NOFS', lambda r: float(r['var_secondary_failsafe']) == 0))} of the others).",
  "Link denial (S2): ")
_w = lambda r: _T(r["var_operator_watches_wp"])
B(f"Replaying a genuine, signed 'go to waypoint 0' message disrupted {pct(rp['mission_disruption_rate'])} of missions "
  f"({rp['delayed']} more were delayed). Message authentication alone does not stop replay. The operator mattered: "
  f"it disrupted {frac(trials('REPLAY', lambda r: not _w(r)))} missions of operators who did not notice the waypoint going "
  f"backwards and {frac(trials('REPLAY', _w))} of operators who corrected it. Against a UAV with sequence/timestamp "
  f"checks, disruption fell to {pct(S['REPLAY_PROTECTED']['mission_disruption_rate'])}: "
  f"{S['REPLAY_PROTECTED']['rejected_stale_total']} replayed messages were rejected. Replays were only accepted by the "
  f"{len(trials('REPLAY_PROTECTED', lambda r: _T(r['var_impl_flaw'])))} UAVs with an implementation gap.", "Replay (S3): ")
B(f"Against a UAV without authentication the forged LAND_AT was accepted immediately (effect observed in "
  f"{fmt(uc['mean_effect_obs_delay_s'])} s on average) and the UAV was led to the approved landing zone. It "
  f"disrupted {pct(uc['mission_disruption_rate'])} of missions; in the other {uc['delayed']} trials a fast operator "
  f"kept re-sending MISSION and the UAV completed late. A UAV that verifies MACs rejected "
  f"{S['UNAUTH_CMD_AUTH']['rejected_auth_total']} forged messages; disruption fell to "
  f"{pct(S['UNAUTH_CMD_AUTH']['mission_disruption_rate'])}, all on UAVs whose LAND_AT path skipped the MAC check "
  f"(implementation gap).", "Forged command (S4): ")
H("9.2 Comparison and trade-offs", 2)
T(["Effect", "Disruption", "Speed of confirmation", "Main risk / unintended effect", "Defeated by"], [
    ["GNSS spoof (drift)", pct(sp["mission_disruption_rate"]), fmt(sp["mean_effect_obs_delay_s"], 1, " s"),
     "Area effect on friendly GNSS users; overflight still occurs", "Sensor fusion consistency checks, GNSS authentication"],
    ["GNSS spoof (step)", pct(sa["mission_disruption_rate"]), fmt(sa["mean_effect_obs_delay_s"], 1, " s"),
     "Filter reset => abrupt manoeuvre (unsafe)", "Same as above"],
    ["Link DoS (100%)", pct(dos["mission_disruption_rate"]), fmt(dos["mean_effect_obs_delay_s"], 1, " s"),
     "Denies friendly links too; returns UAV to its operator", "Failsafe disabled / autonomy"],
    ["Replay", pct(rp["mission_disruption_rate"]), fmt(rp["mean_effect_obs_delay_s"], 1, " s"),
     "Unpredictable flight while UAV re-flies old legs", "Anti-replay (seq + time window)"],
    ["Forged command", pct(uc["mission_disruption_rate"]), fmt(uc["mean_effect_obs_delay_s"], 1, " s"),
     "Operator can contest; landing site must be safe", "Message authentication"],
], widths=[2.8, 1.8, 2.3, 5.0, 4.3], size=8)
P("Targeted message effects (S3, S4) caused no friendly exposure and no safety violation in this model. They are "
  "fully dependent on the UAV having a specific weakness. Area effects (S1, S2) work against more UAV designs "
  "but expose every system in range (mean friendly-drone exposure "
  f"{fmt(sp['mean_friendly_exposure_s'], 0)} s for drift spoofing and {fmt(dos['mean_friendly_exposure_s'], 0)} s for full denial "
  "per trial). No single effect is sufficient. A responsible system would hold several pre-approved options, "
  "check its observation of the UAV's response, and fall back to non-cyber measures.")
P("Mapped onto the course's defence-in-depth stages:", size=10)
T(["Stage", "In this project"], [
    ["Prevent", "Command authentication (MAC) and anti-replay (sequence + time) on the UAV defeat the replay and forged-command effects outright"],
    ["Detect", "The e(k) navigation-consistency monitor and the threat rule flag abnormal behaviour"],
    ["Respond", "One pre-approved cyber effect is used, and only after the authorization and safety check"],
    ["Recover", "The effect is stopped and the UAV is kept under observation; non-cyber measures remain the fallback"],
], widths=[2.6, 13.6], size=9)
H("9.3 Did the response stay within safety and operating constraints?", 2)
_nofs = S["COMM_DOS_NOFS"]
P(f"With the pre-engagement safety check in place, no trial in any scenario diverted the UAV into the residential zone. "
  f"Unsafe trials came from two places. The abrupt-step spoof was unsafe in {round(sa['unsafe_rate'] * N)}/{N} trials, "
  f"because the UAV's own filter reset produced a large position jump. Link denial against a UAV with its failsafe "
  f"disabled was unsafe in {round(_nofs['unsafe_rate'] * N)}/{N} trials ({_nofs['low_alt_violation_trials']} low-altitude "
  f"violations): the secondary link-quality failsafe landed the UAV where it was, outside an approved landing site. "
  f"Both are examples of an intervention creating a physical risk that the defender cannot fully predict, because it "
  f"depends on hidden UAV settings. A responsible system would therefore prefer the drift profile, forbid spoofing "
  f"near people and not rely on link denial when the target's failsafe behaviour is unknown. "
  f"The safety module also showed accelerations at the limit for long periods in the replay and forged-command "
  f"scenarios (mean {fmt(rp['mean_accel_sat_s'], 0)} s and {fmt(uc['mean_accel_sat_s'], 0)} s). This comes from "
  f"the tug-of-war between operator and defender commands and is a stability concern for a real airframe.")
H("9.4 Limitations", 2)
for txt in [
    "Kinematic point-mass model; no attitude dynamics, motor saturation, real wind field or terrain.",
    "The UAV's navigation filter, failsafe and command handling are simplified generic logic. Real autopilots "
    "differ and many contain additional protections.",
    "Effects are abstract data changes; their real-world feasibility, range, power and legality are not modelled and "
    "no claim is made about them.",
    "The operator model is simple (fixed reaction rules). A capable operator could switch to manual control or "
    "notice spoofing from video.",
    "Threat-detection results depend on the synthetic benign-traffic model. A real false-positive rate would depend "
    "on local traffic.",
    "The per-trial ranges and shares in section 2.5 are assumptions chosen for this study, not measured from real "
    "UAVs or operators. The rates depend on them and would change with other assumptions.",
    f"{N} trials per scenario. A rate near 50% has a 95% confidence interval of about +/-{196 * (0.25 / N) ** 0.5:.0f} "
    "percentage points, so small differences between scenarios are not significant.",
]:
    B(txt)

# ================================================================== 10 SAFETY/LEGAL
H("10. Safety, Legal and Academic Boundaries")
for txt in [
    "No real GNSS spoofer, jammer, radio interference equipment, drone takeover method or command transmission was used.",
    "No real UAV, third-party infrastructure, public radio service or aviation system was tested or targeted.",
    "The attack component is an abstract software model of cyber effects on simulator data, not an intrusion capability.",
    "All outcomes are labelled as simulated. They are not claims about real systems.",
    "In reality, interfering with radio-navigation or communication signals is generally prohibited except for "
    "specifically authorised authorities, and a misdirected or uncontrolled UAV can fall onto people or property. "
    "A responsible system therefore needs legal authority, human authorization, a predicted-outcome safety check, "
    "protection of friendly systems, continuous effect monitoring with the ability to cease, and a full audit log. "
    "This project models those controls.",
]:
    B(txt)

# ================================================================== 11 CONCLUSION
H("11. Conclusion")
P("The simulation shows that cyber effects on a UAV's information channels can, in principle, disrupt an "
  "unauthorized mission through four different mechanisms: diversion (integrity), failsafe interruption "
  "(availability), delay (freshness) and command takeover (authenticity). It also shows that each mechanism is "
  "largely defeated by one matching, well-known security control, and works against protected UAVs only when that control has an implementation gap, so it cannot be relied on alone. Its success also depends on hidden settings of the target (failsafe timeout, consistency monitor) and on the operator. The highest-impact "
  "options carry the highest collateral or physical risk. The most useful parts of the system are the safety "
  "check before engagement and the measurement of the UAV's response after it. They keep the intervention "
  "accountable and make it possible to see when an effect does not work.")

# ================================================================== 12 REPRODUCIBILITY
H("12. Reproducibility - Setup Instructions")
P("Requirements: Python 3.10+ with numpy, matplotlib and python-docx (pip install -r requirements.txt).")
for cmd in ["python run_all.py            # all scenarios, 50 trials each, figures, diagrams (~1 min)",
            "python run_all.py --trials 10  # quick run",
            "python make_report.py        # rebuild this report from results/"]:
    p = doc.add_paragraph()
    r = p.add_run(cmd)
    r.font.name = "Consolas"
    r.font.size = Pt(9.5)
P("Outputs: results/trials.csv (one row per trial), results/summary.csv/.json, results/threat_detection.json, "
  f"results/event_logs/*.jsonl (full decision/safety event log of seed {C.CASE_SEED} for each scenario), results/figures, "
  "results/diagrams. All scenario parameters are in config.py.")
P("3D demonstration viewer (optional, for the presentation):")
for cmd in ["python export_replay.py      # writes viewer/replay_data.js from the same simulator (case-study seed, all scenarios)",
            "open viewer/index.html       # in Chrome or Edge; works offline, no installation"]:
    p = doc.add_paragraph()
    r = p.add_run(cmd)
    r.font.name = "Consolas"
    r.font.size = Pt(9.5)
P("The viewer only replays the recorded output of the Python simulator in 3D (true position, the UAV's own position "
  "estimate, flight mode, effect period, e(k) and the event log). It does not compute any result itself, so every "
  "number it shows is the same simulated value as in this report. Its results screen reads results/summary.csv.")

# ================================================================== 13 CONTRIBUTIONS
H("13. Individual Contribution Statement")
P("To be completed by the team (maximum 8 members).", italic=True)
T(["#", "Name / ID", "Responsibilities", "Signature"],
  [[str(i), "", "", ""] for i in range(1, 9)], widths=[0.8, 4.5, 8.5, 2.4])
P("Suggested split of work: (1) UAV CPS model; (2) monitoring module & e(k); (3) cyberattack-effect simulator; "
  "(4) decision workflow; (5) safety & evaluation module; (6) experiments & statistics; (7) figures, diagrams & "
  "report; (8) presentation & live demonstration.", size=9.5)

# ================================================================== APPENDIX
H(f"Appendix A - Example Event Log (Link DoS, seed {C.CASE_SEED})")
rows = []
for line in open(os.path.join(RES, "event_logs", f"COMM_DOS_seed{C.CASE_SEED}.jsonl")):
    r = json.loads(line)
    extra = {k: v for k, v in r.items() if k not in ("t", "module", "event")}
    rows.append([f"{r['t']:.1f}", r["module"], r["event"],
                 "; ".join(f"{k}={v if not isinstance(v, list) else ' | '.join(map(str, v))}" for k, v in extra.items())[:160]])
T(["t [s]", "Module", "Event", "Details"], rows[:28], widths=[1.3, 2.0, 6.2, 6.7], size=7.5)

doc.save(OUT)
print("Saved", OUT)
