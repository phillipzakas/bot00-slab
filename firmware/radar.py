"""The person radar (HLK-LD2450) and its pings. No hardware imports, so it runs on the chip and on a computer.
It stays quiet until it is switched on. Then it pings slowly while it searches; a person within RADAR_NEAR gives a different ping,
higher and quicker the closer they are. The radar sees what moves, so it only counts while the robot itself stands still."""
import math

HEAD, TAIL, SIZE = b"\xaa\xff\x03\x00", b"\x55\xcc", 30


def signed(lo, hi):
    """The radar's own way: the highest bit set means plus."""
    v = lo | (hi & 0x7F) << 8
    return v if hi & 0x80 else -v


def targets(frame):
    """One message of 30 bytes as [(millimetres to the radar's right, millimetres ahead, speed in cm/s)], up to three."""
    out = []
    for i in (4, 12, 20):
        if any(frame[i:i + 8]):
            out.append(tuple(signed(frame[i + k], frame[i + k + 1]) for k in (0, 2, 4)))
    return out


class Radar:
    """Feed it bytes as they come; it finds the messages in them."""

    def __init__(self):
        self.rest, self.heard, self.seen = b"", None, []

    def feed(self, b, t):
        b = self.rest + b
        while True:
            i = b.find(HEAD)
            if i < 0:
                b = b[-3:]
                break
            b = b[i:]
            if len(b) < SIZE:
                break
            if b[SIZE - 2:SIZE] == TAIL:
                self.seen, self.heard = targets(b), t
                b = b[SIZE:]
            else:
                b = b[1:]
        self.rest = b


class Scan:
    def __init__(self, cfg):
        self.cfg, self.radar = cfg, Radar()
        self.on, self.near, self.why = False, None, ""
        self.first = self.last = self.still = None       # when a person came, was last seen, and when the robot stopped
        self.next = 0.0

    def switch(self, on, t):
        if on and not self.on:
            self.next = t
        self.on, self.near, self.first = on, None, None

    def there(self, t):
        """Is a radar plugged in? It talks ten times a second, whether it sees someone or not."""
        return self.radar.heard is not None and t - self.radar.heard < 2

    def tick(self, t, moving):
        """Every 20 ms. Returns the notes to play now, [(hertz, seconds)], or None."""
        if moving or self.still is None:
            self.still = t
        if not self.on:
            return None
        if not self.there(t):
            self.why, self.near, self.first = "no radar", None, None
            return None
        self.why = "moving" if t - self.still < 1 else ""
        best = None
        if not self.why and t - self.radar.heard < .3:
            for x, y, _ in self.radar.seen:
                mm = math.sqrt(x * x + y * y)
                if y > 0 and mm < self.cfg.RADAR_NEAR and (best is None or mm < best[0]):
                    best = mm, x, y
        if best:
            self.last = t
            if self.first is None:
                self.first = t
            if t - self.first >= .3:                     # not for a single flicker
                if self.near is None:
                    self.next = t
                deg = math.degrees(math.atan2(best[1], best[2])) if hasattr(math, "degrees") else math.atan2(best[1], best[2]) * 57.2958
                self.near = best[0] / 1000, -deg if self.cfg.RADAR_MIRROR else deg
        elif self.why or self.first is not None and t - self.last > 1:
            self.near = self.first = None
        if t < self.next:
            return None
        if self.near is None:
            self.next = t + 2.5
            return [(740, .12)]
        m = self.near[0]
        self.next = t + .35 + .25 * m
        hz = int(1000 + 250 * (5 - min(5, m)))
        return [(hz, .05), (0, .03), (hz * 3 // 2, .07)]

    def state(self, t):
        if not self.there(t) and not self.on:
            return None
        return {"on": self.on, "why": self.why if self.on else "", "near": {"m": round(self.near[0], 1), "deg": round(self.near[1])} if self.on and self.near else None}


class Tune:
    """Plays notes one after another on a small buzzer, without making the wheels wait. tone(hertz), 0 for silence."""

    def __init__(self, tone):
        self.tone, self.notes, self.until = tone, [], None

    def play(self, notes):
        self.notes, self.until = list(notes), 0

    def tick(self, t):
        if self.until is None or t < self.until:
            return
        if self.notes:
            hz, s = self.notes.pop(0)
            self.until = t + s
            self.tone(hz)
        else:
            self.until = None
            self.tone(0)
