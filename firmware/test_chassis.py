"""Run on a computer: python3 test_chassis.py. Runs main.py as the one Maker-ESP32 on the metal chassis, with pretend pins."""
import json, os, signal, subprocess, sys, threading, time, urllib.request

PORT = 8775
here = os.path.dirname(os.path.abspath(__file__))
board = subprocess.Popen([sys.executable, os.path.join(here, "test_boards.py"), "maker"], stdout=subprocess.PIPE, text=True, env=dict(os.environ, TEST_PORT=str(PORT)))
pin = {}
M1, M2, M3, M4 = (27, 13), (4, 2), (17, 12), (14, 15)          # the sockets, as printed on the board
RIGHT, LEFT = (M1, M3), (M2, M4)


def listen():
    for l in board.stdout:
        if l.startswith("["):
            _, n, v = json.loads(l)
            pin[n] = v


def ask(p):
    return json.loads(urllib.request.urlopen("http://127.0.0.1:%d%s" % (PORT, p), timeout=3).read())


def drive(q, sec=.8):
    e = time.time() + sec
    while time.time() < e:
        ask("/go?" + q)
        time.sleep(.1)
    return {m: pin.get(m[0], 0) - pin.get(m[1], 0) for m in (M1, M2, M3, M4)}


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
    assert ask("/state")["angle"] == 0 and set(pin) <= {n for m in (M1, M2, M3, M4) for n in m}, pin
    print("  ok  a flip order moves nothing and touches no other pin")
    for k, m in (("br", M1), ("bl", M2), ("fr", M3), ("fl", M4)):
        ask("/wheel?k=%s&v=.5" % k)
        time.sleep(.35)
        assert pin.get(m[0]) and not any(pin.get(n) for q in (M1, M2, M3, M4) if q != m for n in q), (k, pin)
        ask("/stop")
        time.sleep(.05)
    print("  ok  each wheel sits on its own socket")
    drive("f=1", .5)
    time.sleep(1.0)
    assert not any(pin.values()), pin
    print("  ok  half a second without orders: stop")
    for p in ("/", "/setup"):
        assert b"<title>bot00" in urllib.request.urlopen("http://127.0.0.1:%d%s" % (PORT, p), timeout=3).read()
    print("all good")
finally:
    board.kill()
