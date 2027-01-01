"""Run on a computer: python3 test_radar.py. Checks the person radar's reading and its pings with pretend messages."""
import types

from radar import Radar, Scan, Tune, targets

EXAMPLE = bytes.fromhex("AAFF03000E03B186100040010000000000000000000000000000000055CC")       # from the maker's manual
assert targets(EXAMPLE) == [(-782, 1713, -16)]


def message(*ts):
    b = b"\xaa\xff\x03\x00"
    for k in range(3):
        b += b"".join((abs(n) | (0x8000 if n >= 0 else 0)).to_bytes(2, "little") for n in ts[k]) + b"\x68\x01" if k < len(ts) else bytes(8)
    return b + b"\x55\xcc"


r = Radar()
noise = b"\x01\xaa\xff" + EXAMPLE[:11] + message((500, 2000, 0), (-300, 900, 5)) + b"\xaa"       # a broken one first, then a whole one
for i in range(0, len(noise), 7):
    r.feed(noise[i:i + 7], 1.0)
assert r.seen == [(500, 2000, 0), (-300, 900, 5)] and len(r.rest) < 30
r.feed(message(), 1.1)
assert r.seen == []
print("  ok  messages: the manual's example, broken ones, several people, nobody")

cfg = types.SimpleNamespace(RADAR_NEAR=5000, RADAR_MIRROR=False)
s, t = Scan(cfg), 0.0


def run(sec, *ts, moving=False, radar=True):
    """Plays some seconds; returns when it pinged and how."""
    global t
    out = []
    for i in range(int(sec * 50)):
        t += .02
        if radar and i % 5 == 0:
            s.radar.feed(message(*ts), t)
        n = s.tick(t, moving)
        if n:
            out.append((t, n))
    return out


assert s.state(0) is None, "no radar, no button"
assert run(5, (0, 1000, 0)) == [] and s.state(t) == {"on": False, "why": "", "near": None}, "off: silent, and says nothing about people"
s.switch(True, t)
p = run(10)
assert len(p) == 4 and {len(n) for _, n in p} == {1}, p
p = run(10, (0, 5600, 10))
assert {len(n) for _, n in p} == {1} and s.near is None, "further than 5 metres: still searching"
start = t
far = [q for q in run(6, (0, 4500, 10)) if len(q[1]) == 3]      # a search ping may still fall into the first moment
assert len(far[0][1]) == 3 and far[0][0] - start < .5, "a person within 5 metres: the other ping, at once"
assert s.state(t)["near"] == {"m": 4.5, "deg": 0}
close = run(6, (-500, 800, 10), (0, 3000, 0))
assert len(close) > 1.8 * len(far) and close[-1][1][0][0] > far[-1][1][0][0], "closer: quicker and higher"
assert s.state(t)["near"] == {"m": .9, "deg": -32}, s.state(t)
run(.5)
assert s.near, "a short gap changes nothing"
p = run(5)
assert s.near is None and len(p[-1][1]) == 1, "gone: the slow ping again"
run(1, (0, 1000, 0)); run(1, (0, 1000, 0), moving=True)
assert s.near is None and s.state(t)["why"] == "moving", "its own movement would look like people"
run(2, (0, 1000, 0))
assert s.near
run(4, radar=False)
assert s.near is None and s.state(t)["why"] == "no radar" and run(3, radar=False) == []
s.switch(False, t)
assert run(5, (0, 1000, 0)) == []
print("  ok  scan: off until asked, slow ping, other ping within 5 m, quicker and higher when closer, waits while driving")

said, u = [], Tune(lambda hz: said.append(hz))
u.play([(1000, .05), (0, .03), (1500, .07)])
for i in range(20):
    u.tick(5 + i * .02)
assert said == [1000, 0, 1500, 0]
print("all good")
