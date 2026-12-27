"""
Abstract message and link model (pure software - no radio, no real protocol).

Messages are Python objects passed through an in-memory queue. A MAC is
computed with HMAC-SHA256 over the message fields so that the simulated UAV's
authentication logic can be tested; the key is random per trial.
"""
from dataclasses import dataclass
import hmac
import hashlib

from config import LINK_LATENCY


@dataclass
class Message:
    src: str            # "GCS" | "UAV" | "ANTI_DRONE"
    kind: str           # HEARTBEAT | SET_MODE | SET_WP | LAND_AT | TELEM
    seq: int
    ts: float           # sender timestamp [s]
    payload: tuple
    mac: bytes = b""
    injected: bool = False   # ground-truth label (never visible to the UAV logic)

    def body(self) -> bytes:
        return repr((self.kind, self.seq, round(self.ts, 3), self.payload)).encode()


def sign(msg: Message, key: bytes) -> Message:
    msg.mac = hmac.new(key, msg.body(), hashlib.sha256).digest()[:8]
    return msg


def verify(msg: Message, key: bytes) -> bool:
    expected = hmac.new(key, msg.body(), hashlib.sha256).digest()[:8]
    return hmac.compare_digest(expected, msg.mac)


class SimLink:
    """One direction of the simulated data link (in-memory queue)."""

    def __init__(self, name: str, rng):
        self.name = name
        self.rng = rng
        self.queue: list[tuple[float, Message]] = []
        self.sent = 0
        self.dropped = 0
        self.bad = False          # burst-loss state (only used while a denial effect is active)
        self.last_t = None

    def send(self, msg: Message, now: float, effects) -> None:
        self.sent += 1
        loss, extra_latency = effects.link_condition(now)
        burst = getattr(effects, "p", {}).get("burst", 0.0) if loss > 0.0 else 0.0
        if loss >= 1.0:
            drop = True
        elif loss > 0.0 and burst > 0.0:
            # two-state burst model: messages are lost in runs, not one by one
            dt = 0.2 if self.last_t is None else max(1e-3, now - self.last_t)
            p_leave_bad = min(1.0, dt / burst)
            p_enter_bad = min(1.0, p_leave_bad * loss / (1.0 - loss))
            if self.bad and self.rng.random() < p_leave_bad:
                self.bad = False
            elif not self.bad and self.rng.random() < p_enter_bad:
                self.bad = True
            drop = self.bad
        else:
            drop = loss > 0.0 and self.rng.random() < loss
        self.last_t = now
        if drop:
            self.dropped += 1
            return
        self.queue.append((now + LINK_LATENCY + extra_latency, msg))

    def inject(self, msg: Message, now: float) -> None:
        """Simulated injection: the message simply appears in the receive queue."""
        self.queue.append((now + LINK_LATENCY, msg))

    def deliver(self, now: float) -> list[Message]:
        ready = [m for (t, m) in self.queue if t <= now]
        self.queue = [(t, m) for (t, m) in self.queue if t > now]
        return ready
