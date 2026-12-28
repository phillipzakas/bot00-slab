"""The wire-free link between the two CyberBrick boards: short messages over their own Wi-Fi. No hardware imports."""
import socket

LEADER = "192.168.4.1"


def _sock(port, host="0.0.0.0"):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(socket.getaddrinfo(host, port)[0][-1])
    s.setblocking(False)
    return s


def pack(a, b, us, n, ms):
    """Two wheel speeds (-1 to 1), the servo's pulse in microseconds (None: let go), a running number and the leading board's clock."""
    us = us or 0
    return bytes([0xB1, int(round(a * 100)) + 100, int(round(b * 100)) + 100, us >> 8, us & 255, n & 255, ms >> 8 & 255, ms & 255])


def unpack(m):
    if len(m) != 8 or m[0] != 0xB1 or m[1] > 200 or m[2] > 200:
        return None
    us = m[3] << 8 | m[4]
    return (m[1] - 100) / 100, (m[2] - 100) / 100, us if 500 <= us <= 2500 else None, m[5], m[6] << 8 | m[7]


def ahead(a, b):
    """How far clock a is past clock b; both count to 65535 and start over."""
    return ((a - b + 32768) & 65535) - 32768


class Player:
    """Plays a servo's movement a fixed moment late. Both boards do, so late messages are there in time and both servos move as one."""

    def __init__(self, delay):
        self.delay, self.path = delay, []            # path: (time in ms, pulse), oldest first

    def add(self, ms, us):
        if not self.path or ms > self.path[-1][0]:
            self.path.append((ms, us))
            if len(self.path) > 40:
                self.path.pop(0)

    def drop(self):
        """Forget the movement that has not been played yet."""
        del self.path[1:]

    def at(self, ms):
        p, ms = self.path, ms - self.delay
        while len(p) > 1 and p[1][0] <= ms:
            p.pop(0)
        if not p or ms < p[0][0]:                    # just (re)connected: hold where the first message says, never let go meanwhile
            return p[0][1] if p else None
        a, b = p[0], p[1] if len(p) > 1 else p[0]
        if a[1] is None or b[1] is None or b[0] == a[0]:
            return a[1]
        return int(a[1] + (b[1] - a[1]) * (ms - a[0]) / (b[0] - a[0]))


class Link:
    def __init__(self, port, follower, leader=None):
        """follower = which board follows, "back" or "left"; leader = the other board's address (on the following board only)."""
        self.s = _sock(port if leader is None else 0)
        self.to = socket.getaddrinfo(leader, port)[0][-1] if leader else None
        self.hello = b"\xb2" + follower.encode()[:1]
        self.heard = None
        self.n = 0
        self.echo = None                     # the newest message that the other board says it has carried out
        self.last = (0.0, 0.0, None, 0, 0)
        self.clock = None                    # the leading board's clock minus this one's, from the message that took the least time
        self.best = None
        self.since = 0
        self.play = None                     # on the following board: a Player

    def _read(self):
        got = []
        for _ in range(12):
            try:
                got.append(self.s.recvfrom(16))
            except OSError:
                break
        return got

    def _send(self, b):
        if self.to:
            try:
                self.s.sendto(b, self.to)
            except OSError:                  # Wi-Fi not up yet, or its buffer is full
                pass

    def lead(self, a, b, us, t, ms):
        """Leading board, every 20 ms: sends the other board's wheel speeds and servo pulse, listens for its hello. Returns this message's number."""
        for b1, who in self._read():
            if len(b1) == 3 and b1[:2] == self.hello:
                if b1[2] != self.echo or who != self.to:      # the same number again: it hears nothing new from us
                    self.heard = t
                self.to, self.echo = who, b1[2]
        self.n = (self.n + 1) & 255
        self._send(pack(a, b, us, self.n, ms))
        return self.n

    def follow(self, t, ticks):
        """Following board, every 20 ms: returns the newest two speeds, hands the servo's pulses to the Player, and says hello.
        ticks() is this board's clock in ms, read after the messages: read before, a short pause would put the two clocks apart."""
        got, ms = self._read(), ticks()
        for g, _ in got:
            v = unpack(g)
            if v:
                self.last, self.heard = v, t
                self._time(v[4], ms)
                self.play.add(ms + ahead(v[4], ms + self.clock), v[2])       # on this board's clock
        self._send(self.hello + bytes([self.last[3]]))
        return self.last[:2]

    def _time(self, theirs, ms):
        """The two clocks: the quickest message of the last seconds tells how they differ."""
        d = ahead(theirs, ms)
        if self.clock is None or abs(ahead(d, self.clock)) > 1000:           # first message, or the leading board started again
            self.clock, self.best, self.since, self.play.path = d, d, ms, []
        if ahead(d, self.best) > 0:
            self.best = d
        if ahead(self.best, self.clock) > 0:
            self.clock = self.best
        if ms - self.since > 5000:                                           # start over now and then: no two clocks run equally fast
            self.clock, self.best, self.since = self.best, d, ms

    def alive(self, t, ms):
        return self.heard is not None and t - self.heard <= ms / 1000
