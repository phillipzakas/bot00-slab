#!/usr/bin/env python3
"""The metal chassis of bot00: the tray for the Maker-ESP32, ready to print, and a DRAFT of the front for the LB009 display board.
The draft is there to show size and shape. It is not saved as a print file until the real power plug has been measured.
Open in front: only the screen, the camera and the distance sensor.
Four kinds of sizes: from the makers' papers (marked P), measured with a caliper (M), read off photos (~), and guesses (?).
Run: python gen_front.py [--release]"""
import math, os, sys
import numpy as np
import kit
from kit import box, cyl_x, cyl_y, cyl_z, hull, union
from manifold3d import CrossSection, Manifold, Mesh, triangulate
from gen_slab import save

HERE = os.path.dirname(os.path.abspath(__file__))
# ---- the chassis, x forward, y to the robot's left, z up from the floor
DECK, DX, DY, DT = 62.0, 94.0, 41.0, 2.0          # ~ top of the lower deck, its front edge, half its width, its thickness
AXLE, TYRE, TW, TY = 62.0, 65.0, 28.0, 59.0       # ~ front axle, tyre size and width, middle of a tyre
HOLE = (30.0, 30.0)                               # ~ the front spacers' holes: from the front edge, from the middle
# ---- the front's own axes: x = forward from the inside of its back wall, y = the robot's left, z = up from the middle of the board
LEAN, LOW = 15.0, 25.8                            # leans back; its flat underside above the floor
LB = dict(w=30.69, h=38.15, t=3.2, usb=3.3, all=9.33)     # M: width, height, all = glass to the heatsink's top; ~ display and board together, the USB-C socket's height
# ~ what stands on the board's back: y0, y1, z0, z1, height above the board
PARTS = dict(usb=(-4.1, 4.8, -21.5, -14.0, 3.3), ribbon_socket=(-8.1, 9.0, -10.8, -5.3, 2.0), heatsink=(-4.4, 6.2, 3.9, 14.9, 6.13), speaker_socket=(12.1, 16.5, -8.9, -3.7, 6.0),
             battery_socket=(12.1, 16.5, 10.5, 16.3, 6.0), rst=(-16.6, -12.5, -3.6, 4.6, 3.5), boot=(-16.6, -12.5, 7.0, 15.2, 3.5), switch=(6.4, 11.3, 15.5, 20.2, 2.0), light=(6.4, 11.6, -19.0, -13.7, 2.0))
LIT = (14.0, -15.0, 17.6)                         # ~ the lit part of the screen: half its width, bottom, top
CAM = (0.0, 25.2)                                 # the camera's middle, above the board
OV = dict(sq=8.5, d=10.13, l=10.14, foot=3.0, ribbon=75.0)       # M: OV2640: square foot, lens, whole length, ribbon; ~ how much of the length is the foot
SOCKET = -5.0                                     # ~ where the ribbon leaves its socket on the board's back
TOF = dict(w=17.8, h=12.7, t=1.02, up=5.1, tall=1.6)      # P: Pololu 3417 on its side; its sensor sits 5.1 below the upper edge
SPK = (34.29, 24.93, 6.63)                        # M: the loudspeaker; 36.0 long with the nub where its lead comes out
ESP = (80.0, 57.0)                                # P: Maker-ESP32
W, FI, FO = 1.6, 11.0, 12.6                       # walls; the front wall from ... to
IN = (-17.1, 17.1, -35.5, 32.3)                   # the room inside: right, left, bottom, top
LID, RW = 3.5, 17.0                               # the back wall; half the width of the bracket's foot
TTOP = -21.5                                      # the distance sensor's upper edge
TILT = 10.0                                       # it looks this much lower than the screen
X0 = DX + 5.9
SL = math.tan(math.radians(LEAN))                 # the underside rises towards the back by this much, so it is level above the floor
Z0 = LOW - (IN[2] - W) * math.cos(math.radians(LEAN)) - FI * math.sin(math.radians(LEAN))
world = lambda m: m.rotate([0, -LEAN, 0]).translate([X0, 0, Z0])

EDGE = 4.0                                        # depth of the soft front edge


def ring(x, d=0.0, soft=0.0):
    """The outline at x, d outside the room: points in (y, z), all corners round. The underside rises towards the back.
    soft = how much an edge has drawn the outline in."""
    a, b, lo, hi = IN; lo = lo + (FI - x) * SL; out = d + soft > .01; w = d
    P = [(a, lo, 10.0, 11.6), (b, lo, 10.0, 11.6), (b, hi, 12.0, 13.6), (a, hi, 12.0, 13.6)]
    p = np.array([q[:2] for q in P], float); n = len(p); r = [q[3] - math.copysign(soft, q[3]) if out else q[2] for q in P]
    u = np.array([(p[(i + 1) % n] - p[i]) / np.linalg.norm(p[(i + 1) % n] - p[i]) for i in range(n)]); o = np.stack([u[:, 1], -u[:, 0]], 1); L = []
    for i in range(n):                                                                          # every side moved out by w, then the corners again
        A = np.array([o[i - 1], o[i]]); L.append(np.linalg.solve(A, [o[i - 1] @ p[i - 1] + w, o[i] @ p[i] + w]))
    R = []
    for i in range(n):
        t = math.atan2(u[i - 1][0] * u[i][1] - u[i - 1][1] * u[i][0], u[i - 1] @ u[i]); k = abs(r[i]); sg = 1 if t > 0 else -1
        c = L[i] - u[i - 1] * k * math.tan(abs(t) / 2) - o[i - 1] * k * sg; f = math.atan2(*(o[i - 1] * sg)[::-1])
        R += [c + k * np.array([math.cos(f + t * j / 12), math.sin(f + t * j / 12)]) for j in range(13)]
    return np.array(R)


def loft(rows):
    """A solid through the outlines (x, points), x rising."""
    n = len(rows[0][1]); V = np.concatenate([np.column_stack([np.full(n, x), q]) for x, q in rows]); T = []
    for k in range(len(rows) - 1):
        for i in range(n):
            a, b = k * n + i, k * n + (i + 1) % n; T += [(a, b, b + n), (a, b + n, a + n)]
    f = np.array(triangulate([rows[0][1]])); m = (len(rows) - 1) * n
    T = np.concatenate([np.array(T), f[:, ::-1], np.array(triangulate([rows[-1][1]])) + m])
    r = Manifold(Mesh(V.astype(np.float32), T.astype(np.uint32)))
    return r if r.volume() > 0 else Manifold(Mesh(V.astype(np.float32), T[:, ::-1].astype(np.uint32)))


def rect(x, r, k):
    """A rectangle (y0, y1, z0, z1) with round corners, as points at x."""
    return [(x, y + k * math.cos(t), z + k * math.sin(t)) for y in (r[0] + k, r[1] - k) for z in (r[2] + k, r[3] - k) for t in np.linspace(0, 2 * math.pi, 48, endpoint=False)]


def frustum(x0, r0, x1, r1, k=5.0):
    """An opening that widens: r = (y0, y1, z0, z1) at x0 and at x1."""
    return hull(rect(x0, r0, k) + rect(x1, r1, k + 1.0))


def mask():
    q = EDGE * math.sqrt(2)
    pull = lambda x: q - math.sqrt(q * q - max(0.0, x - (FO - EDGE)) ** 2)                       # a quarter-round that meets the face at 45 degrees
    m = loft([(0, ring(0, W))] + [(x, ring(x, W - pull(x), pull(x))) for x in np.linspace(FO - EDGE, FO, 21)])
    m -= loft([(x, ring(x)) for x in (-1, FI)])
    y, z0, z1 = LIT; y, z0, z1 = y + .5, z0 - .5, z1 + .5
    m -= frustum(FI - .5, (-y, y, z0, z1), FO + .01, (-y - 1, y + 1, z0 - 1, z1 + .2))
    m -= cyl_x(*CAM, FI - .5, FO + 1, OV["d"] + .5, 72)                                          # the lens fills this opening, flush with the face
    zs = TTOP - TOF["up"]
    return m - frustum(FI - .01, (-2.1, 2.1, zs - 4.6, zs + 2.9), FO + .01, (-3.0, 3.0, zs - 6.3, zs + 3.6), 1.3)


def foot():
    """The bracket's floor on the deck, from above (x, y)."""
    L = 49.0
    pts = [(0, -RW), (0, RW), (17, 41), (L, 41), (L, 19), (26, 19), (20, 14), (20, -14), (26, -19), (L, -19), (L, -41), (17, -41)]
    f = CrossSection([[(DX - a_, y) for a_, y in pts]])
    f = f if f.area() > 0 else CrossSection([[(DX - a_, y) for a_, y in pts[::-1]]])
    return f.offset(-4, quality=48).offset(7, quality=48).offset(-3, quality=48)


def bracket():
    wall = loft([(-LID, ring(-LID, W - 1, 1)), (-LID + .4, ring(-LID + .4, W - .5, .5)), (-LID + 1, ring(-LID + 1, W)), (0, ring(0, W))])
    wall -= kit.slab(9, 13, 3, 0, 20).rotate([0, 90, 0]).translate([-10, 0, -25.5])              # power and leads, out under the deck
    for z in (-3, 0, 3):
        wall -= cyl_x(-9, z, -9, 9, 1.8)                                                        # ~ the microphone, on the back of the board
    wall -= kit.slab(14, 11, 3, 0, 20).rotate([0, 90, 0]).translate([-10, 0, 17.5])               # warm air out; the ribbon's spare length loops through here
    behind = world(box(-300, -LID / 2, -300, 300, -300, 300))
    m = world(wall) + ((foot().extrude(5).translate([0, 0, DECK]) + box(DX - 9, DX + 20, -RW, RW, DECK, DECK + 5)) ^ behind)
    for y in (-11.0, 11.0):                                                                     # two ribs down the back, below the deck
        m += world(hull([(x, yy, z) for yy in (y - 4, y + 4) for x, z in ((-LID + .1, 3.0), (-LID + .1, -20.5), (-LID - 4.5, -15.0), (-LID - 4.5, -1.6))])) ^ behind
    for e in (-1, 1):
        m -= kit.slab(26, 8, 3.99, 0, 99, DX - 32, e * HOLE[1])
    return m


def clamp():
    return kit.slab(15, 15, 2, 0, 3) - cyl_z(0, 0, -1, 9, 3.4)


def tray():
    """Keeps the board's solder joints off the metal deck. Ties go round board, tray and deck."""
    l, w = ESP[0] + .8, ESP[1] + .8
    m = kit.slab(l + 4, w + 4, 3, 0, 1.6)
    for dx, lx in ((-20, 22), (20, 22)):
        m -= kit.slab(lx, w - 22, 4, -1, 9, dx, 0)
    for e in (-1, 1):
        for f in (-1, 1):
            x, y = e * l / 2, f * w / 2
            m += box(*sorted((x + e * 2, x - e * 7)), *sorted((y + f * 2, y - f * 7)), 0, 7.2) ^ kit.slab(l + 4, w + 4, 3, 0, 20)
            m -= box(*sorted((x, x - e * 30)), *sorted((y, y - f * 30)), 5, 20)
        for x in (-26, 26):
            m -= box(x - 2.2, x + 2.2, *sorted((e * (w / 2 - 1.2), e * (w / 2 - 3.0))), -1, 9)
    return m


# ---------------------------------------------------------------- what they carry
def board():
    b = FI - LB["t"]
    m = (CrossSection.square([LB["w"] - 9, LB["h"] - 9], True).offset(4.5, quality=48)).extrude(LB["t"]).rotate([90, 0, 90]).translate([b, 0, 0])
    return m + union([box(b - h, b + .01, y0, y1, z0, z1) for y0, y1, z0, z1, h in PARTS.values()])


def camera():
    b, h = FO - OV["l"], OV["sq"] / 2
    return box(b, b + OV["foot"], -h, h, CAM[1] - h, CAM[1] + h) + cyl_x(*CAM, b + OV["foot"] - .01, FO, OV["d"], 72)


def ribbon():
    """Up the board's back, over behind the camera, down into its foot: the room it needs, and the length that is left over."""
    back, top = FO - OV["l"], CAM[1] + OV["sq"] / 2
    return box(.2, FI - LB["all"] - .1, -4.5, 4.5, SOCKET, top + 1.5), OV["ribbon"] - (top + 1.5 - SOCKET) - 4.0


def sensor():
    return box(-TOF["t"], 0, -8.9, 8.9, TOF["up"] - 12.7, TOF["up"]).rotate([0, TILT, 0]).translate([FI - 1.6, 0, TTOP - TOF["up"]])


def speaker():
    """Flat on the deck behind the face, on the bracket's foot, and it plays upwards. Already in the robot's own axes."""
    return kit.slab(SPK[1], SPK[0], 4, DECK + 5.1, DECK + 5.1 + SPK[2], DX - 2.5 - SPK[1] / 2, 0)


def chassis():
    d = box(-DX, DX, -DY, DY, DECK - DT, DECK) + box(-66, 66, -DY, -DY + 2, DECK - 22, DECK) + box(-66, 66, DY - 2, DY, DECK - 22, DECK)
    for x in (DX - HOLE[0], HOLE[0] - DX):
        for e in (-1, 1):
            d -= kit.slab(9, 4.2, 2.09, 0, 99, x, e * HOLE[1])
    w = {}
    for i, (x, e) in enumerate([(x, e) for x in (-AXLE, AXLE) for e in (-1, 1)]):
        y = e * TY
        t = cyl_y(x, TYRE / 2, y - TW / 2, y + TW / 2, TYRE, 72)
        tr = union([box(-2, 2, -TW / 2 + 1 + 9 * k, -TW / 2 + 7 + 9 * k, -TYRE / 2 - .1, -TYRE / 2 + 1.3).rotate([0, 12 * j + 6 * (k % 2), 0]) for j in range(30) for k in range(3)]).translate([x, y, TYRE / 2])
        o = e * (TW / 2)
        rim = cyl_y(x, TYRE / 2, *sorted((y + o - e * 6, y + o + e)), 47, 60)
        spokes = union([box(-3.6, 3.6, *sorted((y + o - e * 4, y + o - e * 1)), 0, 24).translate([0, 0, 0]).rotate([0, 72 * k, 0]) for k in range(5)]).translate([x, 0, TYRE / 2]) + cyl_y(x, TYRE / 2, *sorted((y + o - e * 5, y + o - e * .4)), 13, 40)
        w["tyre %d" % i] = t - rim + tr
        w["hub %d" % i] = spokes + cyl_y(x, TYRE / 2, *sorted((y - o + e * 2, y + o - e * 8)), 48, 60)
        w["motor %d" % i] = box(x - 11, x + 11, *sorted((e * 20, e * 38.5)), TYRE / 2 - 11, TYRE / 2 + 11) + cyl_x(e * 29, TYRE / 2, *sorted((x, x - math.copysign(48, x))), 20, 40)
    return d, w


def bump(solids, high):
    """Drives over a step this high, up and down, and gives the smallest gap between it and everything in `solids` (wheels not among them)."""
    V = np.concatenate([kit.to_trimesh(m).vertices for m in solids])[:, [0, 2]]; best = 1e9; R = TYRE / 2
    for way in (1, -1):                                  # 1: the step lies ahead, -1: the robot drives off it
        for s in np.arange(-160, 240, 1.0):
            floor = lambda x: np.where((x - s) * way >= 0, high, 0.0)
            def hub(x):                                  # how high the wheel's middle stands
                d = np.linspace(-R, R, 261); return float(np.max(floor(x + d) + np.sqrt(np.maximum(R * R - d * d, 0))))
            a, b = hub(AXLE), hub(-AXLE); t = math.atan2(a - b, 2 * AXLE); mid = (a + b) / 2
            x, z = V[:, 0], V[:, 1] - R
            X, Z = x * math.cos(t) - z * math.sin(t), x * math.sin(t) + z * math.cos(t) + mid
            best = min(best, float((Z - floor(X)).min()))
    return best


def check():
    """Everything about the tray; of the draft only what its outside already shows."""
    M, B, T = mask(), bracket(), tray(); ok = True
    for n, m in (("tray", T), ("clamp", clamp()), ("mask, draft", M), ("bracket, draft", B)):
        k = len(m.decompose()); t = kit.to_trimesh(m)
        print("%-14s %5.1f g, pieces %d, watertight %s" % (n, m.volume() * kit.PETG / 1000, k, t.is_watertight)); ok &= k == 1 and t.is_watertight
    def none(what, a, b, most=.02):
        nonlocal ok
        v = (a ^ b).volume()
        if v > most:
            ok = False; lo, hi = kit._bounds(a ^ b); print("  HIT %s: %.2f mm3 at %s %s" % (what, v, lo.round(1), hi.round(1)))
    D, Wh = chassis(); dev = {"board": board(), "camera": camera(), "sensor": sensor(), "ribbon": ribbon()[0]}
    for n, m in dev.items():
        none(n + " / mask", m, M); none(n + " / bracket", world(m), B)
    sp = speaker(); none("speaker / mask", sp, world(M)); none("speaker / bracket", sp, B)
    for e in (-1, 1): none("speaker / clamp", sp, clamp().translate([DX - 30, e * HOLE[1], DECK + 5]))
    for n, m in {"deck": D, **Wh}.items():
        none("bracket / " + n, B, m); none("mask / " + n, world(M), m); none("speaker / " + n, sp, m)
    none("mask / bracket", world(M), B, .1); none("camera / board", dev["camera"], dev["board"]); none("ribbon / board", dev["ribbon"], dev["board"]); none("ribbon / camera", dev["ribbon"], dev["camera"])
    cut = lambda z: (M ^ box(FO - .3, FO - .1, -.1, .1, *z)).volume() / .04
    print("  bridge between screen and camera %.1f mm, rim above the camera %.1f mm, ribbon left over %.0f mm" % (cut((17, CAM[1])), cut((CAM[1], 40)), ribbon()[1]))
    ok &= min(cut((17, CAM[1])), cut((CAM[1], 40))) > 1.2 and ribbon()[1] > 0
    lo, hi = kit._bounds(world(M) + B); lm, hm = kit._bounds(M)
    print("draft front: %.1f mm wide, %.1f deep, top %.1f, bottom %.1f above the floor, %.1f ahead of the deck" % (hm[1] - lm[1], FO + LID, hi[2], lo[2], hi[0] - DX))
    for h in (12.7, 19.0):
        gap = bump([world(M), B], h); print("  step of %.1f mm: the front clears it by %.1f mm" % (h, gap)); ok &= gap > 3
    overhang("tray", T)
    print("ALL CLEAR" if ok else "NOT CLEAR")
    return ok


def overhang(n, m):
    t = kit.to_trimesh(m); nz = t.face_normals[:, 2]; z = t.triangles_center[:, 2]
    bad = (nz < -math.cos(math.radians(40))) & (z > .05)
    print("  %-8s prints %5.1f mm tall; faces that hang over more than 50 degrees: %.0f mm2" % (n, t.extents[2], t.area_faces[bad].sum()))


if __name__ == "__main__":
    if check():
        t = tray(); save("chassis_4_board_tray", t.translate([-c for c in t.bounding_box()[:3]]))
