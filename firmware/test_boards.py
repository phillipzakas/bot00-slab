"""Run on a computer: python3 test_boards.py. Runs main.py twice, as the RIGHT and the LEFT board, with pretend pins and a real network link,
and checks that wheels and servos do the same thing on both, also when the boards lose each other."""
import json, os, signal, socket, subprocess, sys, time, urllib.request

PORT = int(os.environ.get("TEST_PORT", 8765))
if len(sys.argv) > 1:                                   # one pretend board
    import asyncio, threading, types
    role = sys.argv[1]
    out = {}

    class Pin:
        OUT = 1
        def __init__(self, n, mode=None, value=0): self.n = n

    class PWM:
        def __init__(self, pin, freq=0, duty_u16=0): self.n, self.f = pin.n, freq; self.duty_u16(duty_u16)
        def duty_u16(self, d):
            v = round(d * 20000 / 65535) if self.f == 50 else round(d / 65535, 2)
            if out.get(self.n) != v:
                out[self.n] = v
                print(json.dumps([time.time(), self.n, v]), flush=True)
        def deinit(self): self.duty_u16(0)

    class UART:                                         # a pretend radar: says what the file RADAR_FILE holds, ten times a second
        def __init__(self, n, baud, rx, tx, rxbuf=0): self.t = 0; print(json.dumps([time.time(), "uart", [rx, tx]]), flush=True)
        def read(self):
            f = os.environ.get("RADAR_FILE")
            if not f or time.time() - self.t < .1 or not os.path.exists(f): return None
            self.t = time.time()
            return bytes.fromhex(open(f).read())

    class Timer:
        PERIODIC = 1
        def __init__(self, n=0): pass
        def init(self, period=0, mode=0, callback=None):
            def tick():
                while True:
                    time.sleep(period / 1000); callback(self)
            threading.Thread(target=tick, daemon=True).start()
        def deinit(self): pass

    class WLAN:
        PM_NONE = 0
        def __init__(self, k): pass
        def active(self, on=None): return True
        def config(self, **k): pass
        joined = role == "left"
        def isconnected(self): return WLAN.joined
        def connect(self, *a):
            WLAN.joined = True
            raise OSError("Wifi Internal Error")         # it happens, and must not stop the robot
        def disconnect(self): pass
        def ifconfig(self): return ("127.0.0.1",)

    sys.modules["machine"] = types.SimpleNamespace(Pin=Pin, PWM=PWM, Timer=Timer, UART=UART)
    sys.modules["network"] = types.SimpleNamespace(WLAN=WLAN, AP_IF=1, STA_IF=0, AUTH_WPA2_PSK=3)
    sys.modules["board_role"] = types.SimpleNamespace(ROLE=role if role != "maker" else None)
    # never the real settings; this brain hangs up on every call, once a second, and that must not disturb anything
    sys.modules["brain_settings"] = types.SimpleNamespace(HOME_WIFI="x", HOME_PASSWORD="x", BRAIN_HOST="127.0.0.1", BRAIN_PORT=PORT + 1, BODY_KEY="x")
    import brain_link
    brain_link.min = lambda *a: 1
    fast = 1.0002 if role == "left" else 1.0             # two clocks: one far ahead of the other and a little faster
    time.ticks_ms = lambda: int(time.monotonic() * 1000 * fast) + (54321 if role == "left" else 0)
    time.ticks_diff = lambda a, b: a - b
    time.sleep_ms = lambda n: time.sleep(n / 1000)
    asyncio.sleep_ms = lambda n: asyncio.sleep(n / 1000)
    start = asyncio.start_server
    asyncio.start_server = lambda f, h, p: start(f, "127.0.0.1", PORT)
    real, sys.platform = sys.platform, "esp32"
    uname = os.uname
    if role == "maker":                                 # started by test_chassis.py
        os.uname = lambda: types.SimpleNamespace(machine="Generic ESP32 module with ESP32")
    import demo_config
    os.uname = uname
    if role == "maker":
        print(json.dumps([time.time(), "standard", demo_config.RADAR]), flush=True)
        demo_config.RADAR, demo_config.BUZZER = demo_config.RADAR_PINS      # set aside in this version, but still tested
    sys.platform = real
    import link
    link.LEADER = "127.0.0.1"
    import random                                       # as measured between two real boards: messages come in bunches, up to 90 ms late
    read, until, cut = link.Link._read, [0.0], [False]
    signal.signal(signal.SIGUSR1, lambda *_: cut.__setitem__(0, not cut[0]))     # radio off, radio on

    def late(self):
        if random.random() < .04:                       # and now and then a board is busy for a moment
            time.sleep(.05)
        now = time.monotonic()
        if cut[0]:
            read(self)
            return []
        if now < until[0]:
            return []
        if random.random() < .15:
            until[0] = now + random.uniform(.03, .09)
        return read(self)

    link.Link._read = late
    here = os.path.dirname(os.path.abspath(__file__))
    os.chdir(here)
    src = open("main.py").read().replace('"slab_setup.json"', '"/dev/null"')
    exec(compile(src, "main.py", "exec"), {"__name__": "main"})
    sys.exit()

boards = {r: subprocess.Popen([sys.executable, __file__, r], stdout=subprocess.PIPE, text=True) for r in ("right", "left")}
import threading
calls, busy = socket.create_server(("127.0.0.1", PORT + 1)), []


def hang_up():
    while True:
        c, _ = calls.accept(); busy.append(time.time()); time.sleep(.05); c.close()


threading.Thread(target=hang_up, daemon=True).start()
log = {r: [] for r in boards}


def listen(r):
    for l in boards[r].stdout:
        if l.startswith("["):
            log[r].append(json.loads(l))


for r in boards:
    threading.Thread(target=listen, args=(r,), daemon=True).start()


def ask(p):
    return json.loads(urllib.request.urlopen("http://127.0.0.1:%d%s" % (PORT, p), timeout=3).read())


def pins(r):
    d = {}
    for _, n, v in list(log[r]):
        d[n] = v
    return d


def at(r, t, pin=3):                                    # what a pin did at time t
    v = 0
    for q, n, x in log[r]:
        if q <= t and n == pin:
            v = x
    return v


def drive(q, sec):
    e = time.time() + sec
    while time.time() < e:
        ask("/go?" + q); time.sleep(.1)


try:
    for _ in range(50):
        time.sleep(.1)
        try:
            if ask("/state")["whole"]: break
        except OSError: pass
    assert ask("/state")["whole"], "the boards find each other"
    drive("f=1", 1.0)
    for r in boards:
        p = pins(r); assert p[4] > .6 and p[6] > .6 and not p.get(5) and not p.get(7), (r, p)
    drive("r=1", 1.0)                                   # sideways to the right: front left and back right forward
    a, b = pins("left"), pins("right")
    assert a[4] > .6 and a[7] > .6 and b[5] > .6 and b[6] > .6, (a, b)
    time.sleep(1.0)
    assert not any(pins(r).get(k) for r in boards for k in (4, 5, 6, 7)), "no orders: all four stop"
    print("  ok  wheels: both boards, forward, sideways, stop")

    t0 = time.time(); ask("/flip?a=76"); time.sleep(5)
    assert ask("/state")["angle"] == 76
    off = [abs(at("right", t0 + i / 50) + at("left", t0 + i / 50) - 3000) / 11.1 / 1.25 for i in range(20, 240)]
    assert max(off) < 3 and off[-1] < .3, (max(off), off[-1])
    step = {r: max(abs(b - a) for (_, a), (_, b) in zip(v, v[1:]) if a and b) / 11.1 / 1.25 for r in boards for v in [[(q, x) for q, n, x in log[r] if n == 3]]}
    assert max(step.values()) < 7, step
    assert pins("right")[1] == pins("right")[3], "S1 and S3 carry the same signal"
    print("  ok  flip: both servos together, never more than %.1f degrees of phone apart; largest single step right %.1f, left %.1f" % (max(off), step["right"], step["left"]))

    assert any(t0 < t < t0 + 1.2 for t in busy), "the pretend brain hung up during the flip"
    print("  ok  a home Wi-Fi that fails and a brain that hangs up, %d times so far, disturb nothing" % len(busy))

    before = pins("left")[3]
    assert ask("/low?s=0&d=3")["set"]["low"] == [3, 0]; time.sleep(.6)
    assert abs(pins("left")[3] - before) <= 1, "the setting for lying down changes nothing awake"
    assert ask("/low?s=0&d=-3")["set"]["low"] == [0, 0]
    assert ask("/low?s=2&d=-5")["set"]["low"] == [-5, -5] and ask("/low?s=2&d=5")["set"]["low"] == [0, 0]
    print("  ok  the setting for lying down arrives from the page")

    ask("/flip?a=0"); time.sleep(.6)
    for r in boards: boards[r].send_signal(signal.SIGUSR1)                 # the radio drops out in the middle of a flip
    time.sleep(1.5)
    s = ask("/state"); gone = abs(pins("right")[3] + pins("left")[3] - 3000) / 11.1 / 1.25
    assert not s["whole"] and 20 < s["angle"] < 76 and gone < 10, (s, gone)         # a confirmation can be 90 + 50 + 20 ms old: 9.6 at 60 degrees per second
    t0 = time.time()
    for r in boards: boards[r].send_signal(signal.SIGUSR1)
    time.sleep(1.5)
    assert ask("/state")["whole"]
    assert all(x for q, n, x in log["left"] if n == 3 and q > t0 - 2), "the left servo never lets go while the phone is up"
    print("  ok  the radio drops out in mid-flip: both servos wait within %.1f degrees of each other and keep holding" % gone)
    ask("/flip?a=76"); time.sleep(3)

    ask("/flip?a=0"); time.sleep(.6)
    boards["left"].send_signal(signal.SIGSTOP); time.sleep(1.5)            # the left board freezes solid in the middle of a flip
    s = ask("/state"); stuck = abs(pins("right")[3] + pins("left")[3] - 3000) / 11.1 / 1.25
    assert not s["whole"] and 20 < s["angle"] < 76 and stuck < 17, (s, stuck)        # it cannot play what it already had: up to PLAY_MS of movement
    ask("/go?f=1"); time.sleep(.3)
    assert not pins("right").get(4) and not pins("right").get(6), "no wheels with one board missing"
    boards["left"].send_signal(signal.SIGCONT); time.sleep(1.5)
    assert ask("/state")["whole"]
    ask("/flip?a=0"); time.sleep(7)
    assert ask("/state")["angle"] == 0 and pins("right")[3] == 0 and pins("left")[3] == 0
    print("  ok  a board frozen solid in mid-flip: the other waits within %.1f degrees of it, then both go on and let go lying down" % stuck)

    ask("/flip?a=76"); drive("f=1", 3.5)
    boards["right"].send_signal(signal.SIGSTOP); time.sleep(1.0)           # the leading board freezes
    p = pins("left"); assert not p.get(4) and not p.get(6) and 500 < p[3] < 2500, p
    print("  ok  the leading board lost: the left wheels stop and the left servo holds the phone")
    print("all good")
finally:
    for b in boards.values():
        b.kill()
