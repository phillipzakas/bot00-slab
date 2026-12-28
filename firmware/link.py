"""The wire-free link between the two CyberBrick boards: short messages over their own Wi-Fi. No hardware imports."""
import socket

LEADER = "192.168.4.1"


def _sock(port, host="0.0.0.0"):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(socket.getaddrinfo(host, port)[0][-1])
    s.setblocking(False)
    return s


def pack(a, b, us, n):
    """Two wheel speeds (-1 to 1), the servo's pulse in microseconds (None: let go) and a running number."""
    us = us or 0
    return bytes([0xB1, int(round(a * 100)) + 100, int(round(b * 100)) + 100, us >> 8, us & 255, n & 255])


def unpack(m):
    if len(m) != 6 or m[0] != 0xB1 or m[1] > 200 or m[2] > 200:
        return None
    us = m[3] << 8 | m[4]
    return (m[1] - 100) / 100, (m[2] - 100) / 100, us if 500 <= us <= 2500 else None, m[5]


class Link:
    def __init__(self, port, follower, leader=None):
        """follower = which board follows, "back" or "left"; leader = the other board's address (on the following board only)."""
        self.s = _sock(port if leader is None else 0)
        self.to = socket.getaddrinfo(leader, port)[0][-1] if leader else None
        self.hello = b"\xb2" + follower.encode()[:1]
        self.heard = None
        self.n = 0
        self.echo = None                     # the newest message that the other board says it has carried out
        self.last = (0.0, 0.0, None, 0)

    def _read(self):
        got = None
        for _ in range(8):
            try:
                b, a = self.s.recvfrom(16)
            except OSError:
                break
            got = (b, a)
        return got

    def _send(self, b):
        if self.to:
            try:
                self.s.sendto(b, self.to)
            except OSError:                  # Wi-Fi not up yet, or its buffer is full
                pass

    def lead(self, a, b, us, t):
        """Leading board, every 20 ms: sends the other board's wheel speeds and servo pulse, listens for its hello. Returns this message's number."""
        g = self._read()
        if g and len(g[0]) == 3 and g[0][:2] == self.hello:
            self.to, self.heard, self.echo = g[1], t, g[0][2]
        self.n = (self.n + 1) & 255
        self._send(pack(a, b, us, self.n))
        return self.n

    def follow(self, t):
        """Following board, every 20 ms: returns the newest two speeds and pulse, and says hello with that message's number."""
        g = self._read()
        v = unpack(g[0]) if g else None
        if v:
            self.last, self.heard = v, t
        self.n += 1
        if self.n % 2 == 0:
            self._send(self.hello + bytes([self.last[3]]))
        return self.last[:3]

    def alive(self, t, ms):
        return self.heard is not None and t - self.heard <= ms / 1000
