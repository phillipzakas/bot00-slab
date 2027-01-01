"""Lets bot00's brain steer this body: the chip dials out to the brain's server and carries out its orders.
A small chip has no memory left for https, so both sides prove they know BODY_KEY without sending it, and then hide and sign
every message. How it works is written down in server/bodylink.mjs in bot00-brain. Plain asyncio, so it runs on the chip and on a computer."""
try:
    import asyncio
except ImportError:                    # older MicroPython
    import uasyncio as asyncio
import hashlib
import json
import os
import time

SIG, LATE = 16, 700                    # bytes of signature; orders to move that come this many ms late are ignored


def ticks():
    return time.ticks_ms() if hasattr(time, "ticks_ms") else int(time.monotonic() * 1000)


def u32(n):
    return (n & 0xFFFFFFFF).to_bytes(4, "big")


def same(a, b):
    """Compares without telling by its speed where the first difference is."""
    x = len(a) ^ len(b)
    for p, q in zip(a, b):
        x |= p ^ q
    return x == 0


class Mac:
    """HMAC-SHA256."""

    def __init__(self, key):
        key = hashlib.sha256(key).digest() if len(key) > 64 else key
        key = key + bytes(64 - len(key))
        self.i, self.o = bytes([b ^ 0x36 for b in key]), bytes([b ^ 0x5C for b in key])

    def __call__(self, *parts):
        h = hashlib.sha256(self.i)
        for p in parts:
            h.update(p)
        o = hashlib.sha256(self.o)
        o.update(h.digest())
        return o.digest()


class Way:
    """One direction of a connection."""

    def __init__(self, mac, name, both):
        self.sign, self.hide, self.n = Mac(mac(name + b" sign", both)), mac(name + b" hide", both), 0

    def mask(self, b):
        out = bytearray(b)
        for i in range(0, len(b), 32):
            h = hashlib.sha256(self.hide)
            h.update(u32(self.n))
            h.update(u32(i // 32))
            for j, k in enumerate(h.digest()[:len(b) - i]):
                out[i + j] ^= k
        return bytes(out)

    def seal(self, text):
        c = self.mask(text)
        s = self.sign(u32(self.n), c)[:SIG]
        self.n += 1
        return c + s

    def open(self, b):
        c = b[:-SIG]
        if len(b) < SIG + 4 or not same(self.sign(u32(self.n), c)[:SIG], b[-SIG:]):
            raise OSError("a message was not genuine")
        t = self.mask(c)
        self.n += 1
        return t


class Late:
    """Tells how late a message is, next to the quickest one so far. The two clocks need not agree."""

    def __init__(self):
        self.best = None

    def __call__(self, theirs, mine):
        d = (mine - theirs) & 0xFFFFFFFF
        if self.best is None:
            self.best, self.at = d, mine
        slack = ((mine - self.at) & 0x3FFFFFFF) // 2000             # no two clocks run equally fast; the chip's starts over after 12 days
        self.at, self.best = self.at + slack * 2000, (self.best + slack) & 0xFFFFFFFF
        late = ((d - self.best + 0x80000000) & 0xFFFFFFFF) - 0x80000000
        if late < 0:
            self.best, late = d, 0
        return late


async def read(r, most=1024):
    n = int.from_bytes(await r.readexactly(2), "big")
    if n > most:
        raise OSError("bad message")
    return await r.readexactly(n)


def frame(b):
    return len(b).to_bytes(2, "big") + b


def path_of(m):
    """The brain's order as an order of the demo's own web page, so both share one set of limits."""
    d = m.get("do")
    if d == "go":
        return "/go", {k: float(m.get(k, 0)) for k in "frw"}
    if d == "flip":
        return "/flip", {"a": float(m["a"])}
    if d == "scan":
        return "/scan", {"on": "1" if m.get("on") else "0"}
    return ("/" + d, {}) if d in ("stop", "state") else (None, {})


async def talk(web, s, worked):
    steered = None                     # when the brain last moved the robot
    r, w = await asyncio.wait_for(asyncio.open_connection(s.BRAIN_HOST, s.BRAIN_PORT), 15)
    try:
        mac, name, mine = Mac(s.BODY_KEY.encode()), getattr(s, "BODY_NAME", "bot00").encode()[:24], os.urandom(16)
        w.write(frame(mine + name))
        await w.drain()
        b = await asyncio.wait_for(read(r), 10)
        both = mine + b[:16] + name
        if not same(b[16:], mac(b"brain", both)):
            raise OSError("this is not our brain, or the key is different")
        w.write(frame(mac(b"body", both)))
        await w.drain()
        up, down, late, born = Way(mac, b"up", both), Way(mac, b"down", both), Late(), ticks()

        async def tell():
            while True:
                text = json.dumps({"state": {k: v for k, v in web.state().items() if k != "set"}}).encode()
                w.write(frame(up.seal(u32(ticks() - born) + text)))
                await w.drain()
                await asyncio.sleep(.3 if web.m.scan and web.m.scan.on else 1)

        t, linked = None, False
        try:
            while True:
                text = down.open(await asyncio.wait_for(read(r), 10))          # the brain says something every 3 seconds
                if not linked:
                    linked = worked[0] = True
                    print("brain linked:", s.BRAIN_HOST)
                behind = late(int.from_bytes(text[:4], "big"), ticks())
                if t is None:
                    t = asyncio.create_task(tell())
                if len(text) == 4:
                    continue
                try:
                    path, a = path_of(json.loads(text[4:]))
                    if path in ("/go", "/flip") and behind > LATE:
                        print("order: %d ms late, ignored" % behind)
                    elif path:
                        web.order(path, a)
                        if path in ("/go", "/flip"):
                            steered = ticks()
                except (ValueError, KeyError, TypeError, AttributeError) as e:
                    print("order:", repr(e))
        finally:
            if t:
                t.cancel()
    finally:
        if steered is not None and (ticks() - steered) & 0x3FFFFFFF < 10000:
            web.m.stop()               # the brain was moving it and is gone. Orders from the robot's own page go on.
        w.close()


async def run(web, s, online=lambda: True):
    """For ever: dial in, stay linked, dial again. online() says if the home Wi-Fi is up."""
    wait = 2
    while True:
        if online():
            worked = [False]
            try:
                await talk(web, s, worked)
            except Exception as e:     # any network trouble: say it and try again
                print("brain:", repr(e))
            wait = 2 if worked[0] else min(30, wait * 2)      # slower only while the brain cannot be reached or refuses
        await asyncio.sleep(wait)
