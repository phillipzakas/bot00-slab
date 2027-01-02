#!/usr/bin/env python3
"""The front of bot00 on the metal chassis: a closed mask for the WonderLLM, the LD2450 radar and a VL53L5CX distance sensor, the bracket that
closes its back and stands on the deck, and a tray for the Maker-ESP32.
Open in front: only the screen, the camera and the distance sensor. The radar looks through the plastic.
Two kinds of sizes: from the makers' papers (marked P) and read off photos (marked ~).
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
# ---- the front's own axes: x = forward from the WonderLLM's back, y = the robot's left, z = up along its back
LEAN, LOW = 15.0, 25.8                            # leans back; its flat underside above the floor
WL = dict(w=60.0, h=43.0, t=22.0, sx=50.0, sy=34.0)       # P: 60 x 54 x 22 with the camera, M3 at 50 x 34; 43 ~
SCREEN = (-22.6, 22.6, -17.0, 16.3)               # ~ the lit part of the glass, half a millimetre larger
CAM = (0.0, 25.4)                                 # ~ the camera
RD = dict(w=15.0, h=44.0, t=1.6)                  # P: the radar board; thickness ~
TOF = dict(w=17.8, h=12.7, t=1.02, up=5.1, tall=1.6)      # P: Pololu 3417 on its side; its sensor sits 5.1 below the upper edge
ESP = (80.0, 57.0)                                # P: Maker-ESP32
W, FI, FO = 1.6, 22.6, 24.2                       # walls; the front wall from ... to
SKIN, AIR = .8, 6.0                               # P: in front of the radar an eighth of a wavelength or less of plastic, half a wavelength (6.2 +- 1.2) of air
RY = 39.9                                         # the radar's middle
RF = FO - SKIN - AIR                              # the radar's front
RZ = -3.0                                         # it sits this much below the middle of the screen, so the corner above it can be round
IN = (-30.5, RY + 7.9, -36.6, 22.1)               # the room inside: right, left, bottom, top
LID, BOSS = 3.5, 3.0                              # the bracket's wall, which closes the back; thicker under the heads of the WonderLLM's screws
RW = 19.0                                         # half the width of its foot
POST = ((-24.0, -26.1), (23.0, -26.1))            # mask and bracket are screwed together here
FACE = ((-25.0, -17.0), (25.0, -17.0))            # and the WonderLLM here
TONGUE = ((-27.0, -20.0), (30.0, 42.0))           # at the top two tongues snap over the bracket's edge
TILT = 10.0                                       # the distance sensor looks this much lower than the screen
TTOP = (-21.9, 1.9)                               # its upper edge: height, room in front
X0 = DX + 5.9
SL = math.tan(math.radians(LEAN))                 # the underside rises towards the back of the mask by this much, so it is level above the floor
Z0 = LOW - (IN[2] - W) * math.cos(math.radians(LEAN)) - FI * math.sin(math.radians(LEAN))
world = lambda m: m.rotate([0, -LEAN, 0]).translate([X0, 0, Z0])
local = lambda m: m.translate([-X0, 0, -Z0]).rotate([0, LEAN, 0])


EDGE = 4.0                                        # depth of the soft front edge; on the bed it starts at 45 degrees


def ring(x, d=0.0, soft=0.0):
    """The outline at x, d outside the room: points in (y, z), all corners round. The underside rises towards the back.
    soft = how much an edge has drawn the outline in."""
    a, b, lo, hi = IN; lo = lo + (FI - x) * SL; out = d + soft > .01; w = d
    P = [(a, lo, 3.0, 5.2), (b, lo, 8.0, 9.6), (b, hi, 4.0, 6.0), (14.6, hi, -7.6, -6.0), (11.8, 33.0, 3.0, 5.0), (-11.8, 33.0, 3.0, 5.0), (-14.6, hi, -7.6, -6.0), (a, hi, 2.6, 4.9)]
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


def frustum(x0, r0, x1, r1, k=1.3):
    """An opening that widens: r = (y0, y1, z0, z1) at x0 and at x1."""
    return hull(rect(x0, r0, k) + rect(x1, r1, k + 1.2))


def mask():
    q = EDGE * math.sqrt(2)
    pull = lambda x: q - math.sqrt(q * q - max(0.0, x - (FO - EDGE)) ** 2)                       # a quarter-round that meets the face at 45 degrees
    m = loft([(0, ring(0, W))] + [(x, ring(x, W - pull(x), pull(x))) for x in np.linspace(FO - EDGE, FO, 21)])
    m -= loft([(x, ring(x)) for x in (-1, FI)])
    # what must be open
    y0, y1, z0, z1 = SCREEN
    m -= frustum(FI - .5, (y0, y1, z0, z1), FO + .01, (y0 - 1.3, y1 + 1.3, z0 - 1.3, z1 + 1.3))
    m -= hull([tuple(v) for q in (cyl_x(*CAM, FI - .5, FI, 8, 48), cyl_x(*CAM, FO, FO + .01, 11, 48)) for v in kit.to_trimesh(q).vertices])
    zs = TTOP[0] - TOF["up"]
    m -= frustum(FI - .01, (-2.1, 2.1, zs - 4.6, zs + 2.9), FO + .01, (-3.0, 3.0, zs - 6.3, zs + 3.6))
    # the radar: thin plastic in front, two rails that keep it away from it, catches behind it
    m -= box(FI - 1, FO - SKIN, RY - 6.4, RY + 6.4, RZ - 20.8, RZ + 20.8)
    back = RF - RD["t"] - .15
    for e in (-1, 1):
        m += box(RF, FI + .1, *sorted((RY + e * 6.5, RY + e * 7.9)), RZ - 21, RZ + 21)
    for z in (RZ - 15.5, RZ + 15.5):
        m += hull([(x, y, zz) for zz in (z - 4, z + 4) for x, y in ((back, RY + 7.9), (back, RY + 6.9), (back - .6, RY + 6.9), (back - 1.8, RY + 7.9))])
        m += box(back - 1.8, FI + .1, RY - 8.95, RY - 7.75, z - 4, z + 4)
        m += hull([(x, y, zz) for zz in (z - 4, z + 4) for x, y in ((back, RY - 7.8), (back, RY - 6.9), (back - .4, RY - 6.9), (back - 1.8, RY - 7.8))])
    m += box(RF - 2.5, FI + .1, RY - 6, RY + 6, RZ + 22.05, RZ + 23)                                # it cannot slide up
    for e in (-1, 1):                                                                           # nor down; its lead passes between
        m += box(RF - 2.5, FI + .1, *sorted((RY + e * 5.9, RY + e * 7.9)), RZ - 23.3, RZ - 22.2)
    # the distance sensor: two sloping rails, two catches
    t = math.tan(math.radians(TILT)); top, room = TTOP; low = top - TOF["h"] * math.cos(math.radians(TILT)); w = TOF["w"] / 2
    g = lambda z: FI - room - (top - z) * t
    for e in (-1, 1):
        y = sorted((e * (w - 1.0), e * (w + 1.3)))
        m += hull([(x, yy, z) for yy in y for z in (top - .3, top - 9.0) for x in (g(z), FI + .1)])
        y = sorted((e * (w + .15), e * (w + 1.25)))
        for z0 in (top - 6.0,):
            m += hull([(x, yy, z) for yy in y for z in (z0 - 3, z0 + 3) for x in (g(z) - TOF["t"] - 1.5, FI + .1)])
            m += hull([(x, yy, z) for z in (z0 - 3, z0 + 3) for x, yy in ((g(z) - TOF["t"] - .1, e * (w + .2)), (g(z) - TOF["t"] - .1, e * (w - .45)), (g(z) - TOF["t"] - .4, e * (w - .45)), (g(z) - TOF["t"] - 1.5, e * (w + .2)))])
    # posts for the two screws, tongues at the top
    for y, z in POST:
        m += cyl_x(y, z, .1, FI + .1, 7.0, 40)
        m -= cyl_x(y, z, -1, 12, 2.6, 24)
    for a, b in TONGUE:
        z = IN[3]
        m += box(-LID - 1.9, 1, a, b, z, z + W)
        m += hull([(x, y, zz) for y in (a, b) for x, zz in ((-LID - .2, z + .1), (-LID - .2, z - .8), (-LID - .7, z - .8), (-LID - 1.9, z + .1))])
    for z in (-9.3, 9.3):                                                                       # the two USB-C plugs, from the robot's right
        m -= kit.slab(8.6, 13.2, 1.5, 0, 9).rotate([90, 0, 0]).translate([10.8, IN[0] + 4, z])
    return m


def foot():
    """The bracket's floor on the deck, from above (x, y)."""
    L = 49.0
    pts = [(0, -RW), (0, RW), (17, 41), (L, 41), (L, 19), (26, 19), (20, 14), (20, -14), (26, -19), (L, -19), (L, -41), (17, -41)]
    f = CrossSection([[(DX - a_, y) for a_, y in pts]])
    f = f if f.area() > 0 else CrossSection([[(DX - a_, y) for a_, y in pts[::-1]]])
    return f.offset(-4, quality=48).offset(7, quality=48).offset(-3, quality=48)


def bracket():
    a, b, lo, hi = IN
    wall = loft([(-LID, ring(-LID, W - 1, 1)), (-LID + .4, ring(-LID + .4, W - .5, .5)), (-LID + 1, ring(-LID + 1, W)), (0, ring(0, W))])
    wall -= box(-9, 9, -20.5, 18.5, 20.6, 40)                                                   # the back of the camera stays open
    for y0, y1 in TONGUE:
        wall -= box(-9, 9, y0 - .3, y1 + .3, hi - .15, 40)
    wall -= kit.slab(21, 14, 3, 0, 20).rotate([0, 90, 0]).translate([-10, 11.5, -4.3])          # the loudspeaker
    wall -= cyl_x(-23.2, .2, -9, 9, 5)                                                          # ~ a small hole in the WonderLLM's back
    wall -= kit.slab(7, 12, 3, 0, 20).rotate([0, 90, 0]).translate([-10, RY + .6, 16.2])        # the leads
    for y, z in FACE:
        wall += cyl_x(y, z, -LID - BOSS, -LID + .1, 9.6, 40)                                     # so that an M3 x 10 goes 3.5 mm into the WonderLLM, as far as its threads surely reach
    for y, z in POST + FACE:
        wall -= cyl_x(y, z, -9, 9, 3.5 if (y, z) in POST else 4.0)
    behind = world(box(-300, -LID / 2, -300, 300, -300, 300))
    m = world(wall) + ((foot().extrude(5).translate([0, 0, DECK]) + box(DX - 9, DX + 20, -RW, RW, DECK, DECK + 5)) ^ behind)
    for y in (-RW, -3, RW - 6):                                                               # three gussets
        m += hull([(x, yy, z) for yy in (y, y + 6) for x, z in ((DX - 18, DECK + 4), (DX + 9, DECK + 4), (DX - 1.0, DECK + 15))]) ^ behind ^ world(box(-99, 99, -99, 99, -99, 20.6))
    for y in (-16.5, 0.2, 33.0):                                                                # three ribs down the back, below the deck
        m += world(hull([(x, yy, z) for yy in (y - 4, y + 4) for x, z in ((-LID + .1, 3.0), (-LID + .1, -21.5), (-LID - 4.5, -15.0), (-LID - 4.5, -1.6))])) ^ behind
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
def wonder():
    """As published, with the camera's hump read off photos."""
    m = (CrossSection.square([WL["w"] - 4, WL["h"] - 4], True).offset(2, quality=32)).extrude(WL["t"]).rotate([90, 0, 90])
    c = [(y, z) for e in (-1, 1) for y, z in [(e * 14, 19), (e * 14, 21.5)] + [(e * (8.1 + 2.5 * math.cos(t)), 30 + 2.5 * math.sin(t)) for t in np.linspace(0, math.pi / 2, 9)]]
    return m + hull([(x, y, z) for x in (0, WL["t"]) for y, z in c])


def radar():
    return box(RF - RD["t"], RF, RY - 7.5, RY + 7.5, RZ - 22, RZ + 22)


def on_sensor(m):
    """From the distance sensor's own axes (front of its board at x = 0, middle of the sensor at y = z = 0) into the mask."""
    t = math.radians(TILT); return m.rotate([0, TILT, 0]).translate([FI - TTOP[1] - TOF["up"] * math.sin(t), 0, TTOP[0] - TOF["up"] * math.cos(t)])


def sensor():
    return on_sensor(box(-TOF["t"], 0, -8.9, 8.9, TOF["up"] - 12.7, TOF["up"]))


def extras():
    """Plugs, leads and what the sensors must see, in the front's axes."""
    b = RF - RD["t"]
    r = {"radar chips": box(b - 1.5, b, RY - 5.5, RY + 5.5, RZ - 14, RZ + 20), "radar plug": box(b - 4.6, b, RY - 5.6, RY + 5.6, RZ - 21, RZ - 15), "radar lead": box(b - 4.6, b - .5, RY - 4, RY + 4, RZ - 29.5, RZ - 21),
         "WonderLLM plug": box(7, 13, 30.1, 40, -6.5, 6.5), "leads out": cyl_x(RY + .6, 16.2, -12, 6, 6), "sensor chip": on_sensor(box(0, 1.6, -2.3, 2.3, -3.2, 3.2)), "sensor solder": on_sensor(box(-3.5, 1.2, -7.6, 8.5, -7.6, -5.2)),
         "glass": box(21, 30, SCREEN[0] + .4, SCREEN[1] - .4, SCREEN[2] + .4, SCREEN[3] - .4)}
    a, c = math.tan(math.radians(27.75)), math.tan(math.radians(30.5))                          # P: 55.5 x 61 degrees must stay free
    for n, z in (("sender", 1.7), ("receiver", -2.3)):
        r["view of the " + n] = on_sensor(hull([(1.6, y, z + k) for y in (-.3, .3) for k in (-.3, .3)] + [(9, sy * (.3 + 7.4 * a), z + sz * (.3 + 7.4 * c)) for sy in (-1, 1) for sz in (-1, 1)]))
    for i, z in enumerate((-9.3, 9.3)):                                                         # ~
        r["USB plug %d" % i] = box(7.0, 14.6, -70, -30.1, z - 6.2, z + 6.2)
    return r


def screws():
    r = {}
    for i, (y, z) in enumerate(POST):
        r["mask screw %d" % i] = cyl_x(y, z, -LID - 2.2, -LID, 5.7) + cyl_x(y, z, -LID, 0, 3)
    for i, (y, z) in enumerate(FACE):
        r["face screw %d" % i] = cyl_x(y, z, -LID - BOSS - 2.2, -LID - BOSS, 5.7) + cyl_x(y, z, -LID - BOSS, 3.5, 3)
    return r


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


def strength():
    """The weakest places when someone pushes the face with 100 N (10 kg), in MPa. PETG gives way at about 25 across its layers, 45 along them."""
    push = 100.0
    def section(parts):                                  # parts: (width, from, to) across the bending
        A = sum(w * (b - a) for w, a, b in parts); c = sum(w * (b - a) * (a + b) / 2 for w, a, b in parts) / A
        return sum(w * (b - a) ** 3 / 12 + w * (b - a) * ((a + b) / 2 - c) ** 2 for w, a, b in parts) / max(c - min(a for _, a, _ in parts), max(b for _, _, b in parts) - c)
    r = {"bracket where floor and wall meet": push * 40 / section([(2 * RW, 0, 5), (18, 5, 11)]),            # pushed at the very bottom of the mask
         "bracket's wall under the floor, beside the loudspeaker": push * 40 / section([(80 - 14, 0, LID), (24, LID, LID + 4.5)]), "arms, if the clamps hold only at their ends": push * 40 * .3 / section([(28.0, 0, 5)])}
    for n, v in r.items():
        print("  %-56s %.1f MPa" % (n, v))
    return all(v < (18 if "wall under" in n else 12) for n, v in r.items())      # that wall lies flat on the bed, so it bends along its layers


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
    M, B, T = mask(), bracket(), tray(); ok = True
    for n, m in (("mask", M), ("bracket", B), ("tray", T), ("clamp", clamp())):
        k = len(m.decompose()); t = kit.to_trimesh(m)
        print("%-8s %5.1f g, pieces %d, watertight %s" % (n, m.volume() * kit.PETG / 1000, k, t.is_watertight)); ok &= k == 1 and t.is_watertight
    def none(what, a, b, most=.02):
        nonlocal ok
        v = (a ^ b).volume()
        if v > most:
            ok = False; lo, hi = kit._bounds(a ^ b); print("  HIT %s: %.2f mm3 at %s %s" % (what, v, lo.round(1), hi.round(1)))
    D, Wh = chassis(); ex, sc = extras(), screws(); w, r, q = wonder(), radar(), sensor(); BL = local(B)
    all_ = {"WonderLLM": w, "radar": r, "sensor": q, **ex}
    for n, m in all_.items():
        none(n + " / mask", m, M); none(n + " / bracket", m, BL)
        if n not in ("WonderLLM", "glass"): none(n + " / WonderLLM", m, w)
    for a, b in (("radar lead", "WonderLLM plug"), ("radar chips", "WonderLLM plug"), ("sensor solder", "radar lead")): none(a + " / " + b, ex[a], ex[b])
    none("mask / bracket", M, BL, .1)
    for y, z in ((IN[1] + W / 2, -10), (IN[0] - W / 2, 0), (0, IN[2] + FI * SL - W / 2)):        # the seam between them is closed
        gap = .2 * .2 * 2 - ((M + BL) ^ box(-1, 1, y - .1, y + .1, z - .1, z + .1)).volume()
        if gap > .002: ok = False; print("  OPEN SEAM at", y, z)
    for n, m in sc.items():
        none(n + " / bracket", m, BL); none(n + " / floor of the deck", world(m), D)
    for n, m in {"deck": D, **Wh}.items():
        none("bracket / " + n, B, m); none("mask / " + n, world(M), m)
    for dx in (-8.5, 8.5):
        for e in (-1, 1):
            none("deck screw", cyl_z(DX - 32 + dx, e * HOLE[1], DECK - 5, DECK + 12, 3), B)
    lo, hi = kit._bounds(world(M) + B); lm, hm = kit._bounds(M)
    cut = box(FO - .3, FO - .1, -99, 99, -99, 99); whole = (loft([(0, ring(FO, W - 1.6, 1.6)), (30, ring(FO, W - 1.6, 1.6))]) ^ cut).volume(); openf = whole - (M ^ cut).volume()
    print("front: %.0f mm wide, %.0f deep, top %.1f, bottom %.1f above the floor, %.1f ahead of the deck; %.0f%% of it closed" % (hm[1] - lm[1], FO + LID, hi[2], lo[2], hi[0] - DX, 100 * (1 - openf / whole)))
    body = [world(M), B] + [m for n, m in Wh.items() if n.startswith("motor")]
    for h in (12.7, 19.0):
        gap = bump(body[:2], h); both = bump(body, h); print("  step of %.1f mm: the front clears it by %.1f mm, motors included %.1f" % (h, gap, both)); ok &= both > 3
    for n, m in flat().items():
        overhang(n, m)
    ok &= strength()
    print("ALL CLEAR" if ok else "NOT CLEAR")
    return ok


def flat():
    """As they lie on the bed."""
    dn = lambda m: m.translate([-kit._bounds(m)[0][0], -kit._bounds(m)[0][1], -kit._bounds(m)[0][2]])
    return {"mask": dn(mask().rotate([0, 90, 0])), "bracket": dn(local(bracket()).rotate([0, 90, 0])), "tray": dn(tray()), "clamp": dn(clamp())}


def overhang(n, m):
    t = kit.to_trimesh(m); nz = t.face_normals[:, 2]; z = t.triangles_center[:, 2]
    bad = (nz < -math.cos(math.radians(40))) & (z > .05)
    print("  %-8s prints %5.1f mm tall; faces that hang over more than 50 degrees: %.0f mm2" % (n, t.extents[2], t.area_faces[bad].sum()))


if __name__ == "__main__":
    ok = check()
    if ok:
        f = flat()
        save("chassis_1_front_mask", f["mask"])
        save("chassis_2_front_bracket", f["bracket"] + f["clamp"].translate([-22, 0, 0]) + f["clamp"].translate([-22, 20, 0]))
        save("chassis_4_board_tray", f["tray"])
