"""Run on a computer: python3 test_chassis.py. Runs main.py as the one Maker-ESP32 on the metal chassis, with pretend pins."""
import json, os, signal, subprocess, sys, tempfile, threading, time, urllib.request

PORT = 8775
RADAR = os.path.join(tempfile.mkdtemp(), "radar")           # what the pretend radar says; no file: no radar
here = os.path.dirname(os.path.abspath(__file__))
board = subprocess.Popen([sys.executable, os.path.join(here, "test_boards.py"), "maker"], stdout=subprocess.PIPE, text=True, env=dict(os.environ, TEST_PORT=str(PORT), RADAR_FILE=RADAR))
pin, buzz = {}, []
M1, M2, M3, M4 = (27, 13), (4, 2), (17, 12), (14, 15)          # the sockets, as printed on the board
RIGHT, LEFT = (M1, M3), (M2, M4)


def listen():
    for l in board.stdout:
        if l.startswith("["):
            _, n, v = json.loads(l)
            pin[n] = v
            if n == 25 and v:
                buzz.append(v)


def ask(p):
    return json.loads(urllib.request.urlopen("http://127.0.0.1:%d%s" % (PORT, p), timeout=3).read())


def drive(q, sec=.8):
    e = time.time() + sec
    while time.time() < e:
        ask("/go?" + q)
        time.sleep(.1)
    return {m: pin.get(m[0], 0) - pin.get(m[1], 0) for m in (M1, M2, M3, M4)}


def person(x, y):
    b = b"\xaa\xff\x03\x00" + b"".join((abs(n) | (0x8000 if n >= 0 else 0)).to_bytes(2, "little") for n in (x, y, 0)) + b"\x68\x01" + bytes(16) + b"\x55\xcc"
    with open(RADAR + ".new", "w") as f:
        f.write(b.hex() if y else "aaff0300" + "00" * 24 + "55cc")
    os.replace(RADAR + ".new", RADAR)

threading.Thread(target=listen, daemon=True).start()
try:
    for _ in range(50):
        time.sleep(.1)
        try:
            s = ask("/state")
            break
        except OSError:
            pass
    assert s["whole"] and s["can"] == [], s
    v = drive("f=1")
    assert all(.68 <= x <= .7 for x in v.values()), v
    v = drive("w=1", 1.2)
    assert all(v[m] > .68 for m in LEFT) and all(v[m] < -.68 for m in RIGHT), v
    v = drive("r=1", 1.0)
    assert not any(v.values()), v
    print("  ok  forward, turn right; sideways does nothing; never above 70%")
    ask("/flip?a=76")
    time.sleep(.3)
    assert ask("/state")["angle"] == 0 and set(pin) - {"uart", "standard"} <= {n for m in (M1, M2, M3, M4) for n in m}, pin
    print("  ok  a flip order moves nothing and touches no other pin")
    for k, m in (("br", M1), ("bl", M2), ("fr", M3), ("fl", M4)):
        ask("/wheel?k=%s&v=.5" % k)
        time.sleep(.35)
        assert pin.get(m[0]) and not any(pin.get(n) for q in (M1, M2, M3, M4) if q != m for n in q), (k, pin)
        ask("/stop")
        time.sleep(.05)
    print("  ok  each wheel sits on its own socket")
    assert pin["standard"] is None, "the radar is set aside: PERSON_RADAR"
    assert pin["uart"] == [26, 33] and ask("/state")["scan"] is None, "no radar plugged in: no scan"

    person(600, 1700)
    time.sleep(1.5)
    s = ask("/state")
    assert s["scan"] == {"on": False, "why": "", "near": None} and "scan" in s["can"] and not pin.get(25), (s, pin)
    ask("/scan?on=1")
    time.sleep(.8)
    assert ask("/state")["scan"]["near"] == {"m": 1.8, "deg": -19}, ask("/state")       # mounted on its head: RADAR_MIRROR
    drive("f=1", .5)
    assert ask("/state")["scan"]["why"] == "moving"
    time.sleep(2.5)
    assert ask("/state")["scan"]["near"]
    person(0, 0)
    time.sleep(1.6)
    assert ask("/state")["scan"] == {"on": True, "why": "", "near": None}
    ask("/scan?on=0")
    time.sleep(.5)
    assert buzz and not pin.get(25)
    print("  ok  the radar, set aside for now: off until asked, finds a person at 1.8 m to the right, waits while driving, %d pings on the buzzer" % len(buzz))
    drive("f=1", .5)
    time.sleep(1.0)
    assert not any(v for n, v in pin.items() if n != "uart"), pin
    print("  ok  half a second without orders: stop")
    for p in ("/", "/setup"):
        assert b"<title>bot00" in urllib.request.urlopen("http://127.0.0.1:%d%s" % (PORT, p), timeout=3).read()
    print("all good")
finally:
    board.kill()
