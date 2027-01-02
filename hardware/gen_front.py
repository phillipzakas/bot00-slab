#!/usr/bin/env python3
"""The front of bot00 on the metal chassis: holder for the WonderLLM, the LD2450 radar and a distance sensor, and a tray for the Maker-ESP32.
Two kinds of sizes: from the makers' papers (marked P) and read off photos (marked ~). What is uncertain can be adjusted: slots, not holes.
Run: python gen_front.py [--release] [--picture]"""
import math, os, sys
import numpy as np
import kit
from kit import box, cyl_x, cyl_y, cyl_z, hull, union
from manifold3d import CrossSection
from gen_slab import save

HERE = os.path.dirname(os.path.abspath(__file__))
# ---- the chassis, x forward, y to the robot's left, z up from the floor
DECK, DX, DY, DT = 62.0, 94.0, 41.0, 2.0          # ~ top of the lower deck, its front edge, half its width, its thickness
AXLE, TYRE, TW, TY = 62.0, 65.0, 28.0, 59.0       # ~ front axle, tyre size and width, middle of a tyre
HOLE = (30.0, 30.0)                               # ~ the front spacers' holes: from the front edge, from the middle
# ---- the holder's own axes: x = forward from the plate's face, y = the robot's left, z = up along the plate
LEAN, X0, Z0 = 15.0, 105.2, 55.0
world = lambda m: m.rotate([0, -LEAN, 0]).translate([X0, 0, Z0])
local = lambda m: m.translate([-X0, 0, -Z0]).rotate([0, LEAN, 0])
PL, GAP = 3.0, 3.5                                # plate; room behind the WonderLLM for nuts and its loudspeaker
WL = dict(w=60.0, h=43.0, t=22.0, bump=11.0, bw=24.0, sx=50.0, sy=34.0)      # P: 60 x 54 x 22 with the camera, M3 at 50 x 34; 43 ~
RD = dict(w=15.0, h=44.0, t=1.6)                  # P: the radar board; thickness ~
RY = 40.9                                         # the radar's middle
RB, RS, WALL = 22.9, 1.9, 2.0                     # its board lies on this height, in a slot this wide
RISER, RW = 4.5, 19.0                             # the bracket's wall: thickness, half width
JOIN = ((9.5, -9.0), (9.5, 22.0))               # where bracket and plate are screwed together; +- 3.5 up and down
TOF = dict(w=17.7, h=25.4)                        # P: Adafruit's VL53L5CX board, upright
TYM, LEGS = -41.0, ((-22.8, -16.3), (16.3, 22.8)) # the sensor bridge: its middle and its two feet
ESP = (80.0, 57.0)                                # P: Maker-ESP32


def pill(l, w, t):
    """A flat slot, long side along y, for cutting along x."""
    return (CrossSection.square([max(l - w, .01), .01], True).offset(w / 2, quality=40)).extrude(t).rotate([90, 0, 90])


def plate():
    def area(t, off=0):
        c = CrossSection.square([100.8, 47], True).translate([0, -.5]) + CrossSection.square([44, 30]).translate([-22, 0])
        return c.offset(-3 - off, quality=48).offset(3, quality=48).extrude(t).rotate([90, 0, 90])
    m = area(PL).translate([-PL, 0, 0])
    for y in (-WL["sx"] / 2, WL["sx"] / 2):
        for z in (-WL["sy"] / 2, WL["sy"] / 2):
            m += pill(11.5, 9, GAP).translate([0, y, z])
            m -= pill(6.6, 4.0, 20).translate([-10, y, z])                          # 1.3 mm to either side
    for a, z in JOIN:
        for y in (-a, a):
            m += cyl_x(y, z, -.5, GAP - .5, 10.4, 48)
            m -= cyl_x(y, z, 0, 9, 5.75 / math.cos(math.pi / 6), 6) + cyl_x(y, z, -9, 9, 3.4)
    m -= pill(15, 15, 20).rotate([0, 0, 0]).translate([-10, 8.5, 6]) ^ box(-20, 20, -99, 99, -99, 99)     # the loudspeaker looks back through here
    # the radar stands in front of the WonderLLM's plug, level with the glass
    i, o, lo, hi = RD["w"] / 2 + .25, RD["w"] / 2 + .25 + WALL, -RD["h"] / 2 - 1, RD["h"] / 2
    top = RB + RS + 1.2
    t = box(-.5, top, RY - o, RY + o, lo - WALL, hi) - box(-1, 99, RY - i, RY + i, lo, 99)
    for e in (-1, 1):
        a, b = RY + e * (i + .5), RY + e * (i - 1.2)
        t += hull([(x, y, z) for z in (lo, hi) for x, y in ((RB - 2.4, a), (RB, a), (RB, b), (RB - .7, b))])       # the ledge
        t += box(RB + RS, top, *sorted((a, RY + e * (i - .9))), lo, hi)                                             # the lip in front
    hole = hull([(x, y, z) for y in (-60, 60) for x, z in ((0, -11), (15.5, -11), (18.5, -8), (18.5, 8), (15.5, 11), (0, 11))])
    t -= hole.translate([0, 0, 0]) ^ box(0, 99, RY - o - 1, RY + o + 1, -99, 99)
    m += t
    m -= hull([tuple(v) for z in (-5, 5) for v in kit.to_trimesh(cyl_x(RY, z, -10, 10, 13, 40)).vertices])      # both leads go back here
    for y in (RY - 4, RY + 4):                                                                       # a tie holds the radar's lead, and so the radar
        m -= box(-10, 3, y - .9, y + .9, 15.0, 19.0)
    for a, b in LEGS:
        m -= cyl_x(TYM, (a + b) / 2, -10, 10, 3.5)
    for z in (-6, 6):
        m -= pill(13, 7, 20).translate([-10, TYM, z - 2])
    return m


def bracket(slide=0.0):
    """Stands on the deck. The plate slides up and down on its wall, the whole thing slides forward and back on the deck."""
    wall = (CrossSection.square([2 * RW, 46], True).offset(-3).offset(3, quality=48)).extrude(RISER).rotate([90, 0, 90]).translate([-PL - RISER, 0, 7])
    L = 49.0
    pts = [(0, -RW), (0, RW), (19, 38), (L, 38), (L, 22), (26, 22), (20, 16), (20, -16), (26, -22), (L, -22), (L, -38), (19, -38)]
    f = CrossSection([[(DX - a, y) for a, y in pts]])
    f = (f if f.area() > 0 else CrossSection([[(DX - a, y) for a, y in pts[::-1]]]))
    floor = f.extrude(5).translate([0, 0, DECK])
    front = box(DX - 1, DX + 20, -RW, RW, DECK, DECK + 5)
    behind = world(box(-300, -PL - RISER / 2, -300, 300, -300, 300))
    m = world(wall) + (floor + front) ^ behind
    for y in (-RW, -2.5, RW - 5):                                                    # three gussets
        g = hull([(x, yy, z) for yy in (y, y + 5) for x, z in ((DX - 18, DECK + 4), (DX + 9, DECK + 4), (DX - .5, DECK + 24))])
        m += g ^ behind
    for a, z in JOIN:
        for y in (-a, a):
            s = pill(10.4, 3.4, 20).rotate([90, 0, 0]).translate([-20, y, z])
            m -= world(s)
            m -= world(hull([(x, yy, zz) for x in (-13, -PL - RISER) for yy in (y - 3.3, y + 3.3) for zz in (z - 6.7, z + 6.7)]))    # room for the screw heads
    for e in (-1, 1):
        m -= kit.slab(26, 8, 3.99, 0, 99, DX - 32, e * HOLE[1])
    m -= box(-99, 999, -99, 99, DECK - 2.2, DECK) ^ box(0, DX + 1, -99, 99, 0, 99)      # nothing below the deck's top behind its edge
    return m.translate([0, 0, slide])


def clamp():
    return kit.slab(15, 15, 2, 0, 3) - cyl_z(0, 0, -1, 9, 3.4)


def bridge():
    """Carries the distance sensor over the two USB-C sockets, which stay free."""
    s = math.tan(math.radians(10)); (a, b), (c, d) = LEGS; u = 20.5
    face = lambda z: u + 2.6 + (z + 13) * s
    out = [(0, a), (0, b), (u - 3, b), (u, b + 3), (u, c - 3), (u - 3, c), (0, c), (0, d), (face(13.2), d), (face(13.2), 13.2), (face(-13), -13), (face(-13), a)]
    w = TOF["w"] / 2 + .3
    cs = CrossSection([[(x, z) for x, z in out]])
    cs = cs if cs.area() > 0 else CrossSection([[(x, z) for x, z in out[::-1]]])
    m = cs.extrude(2 * w).rotate([90, 0, 0]).translate([0, TYM + w, 0])
    for a, b in LEGS:
        m -= cyl_x(TYM, (a + b) / 2, -1, 11, 2.7)
    for y in (-6.35, 6.35):
        for z in (-10.16, 10.16):
            m -= cyl_x(0, 0, -8, 8, 2.1).rotate([0, 10, 0]).translate([face(z), TYM + y, z])
    return m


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
def wonder(dy=0.0):
    a, t = GAP, GAP + WL["t"]
    m = (CrossSection.square([WL["w"] - 4, WL["h"] - 4], True).offset(2)).extrude(WL["t"]).rotate([90, 0, 90]).translate([a, 0, 0])
    m += hull([(x, y, z) for x in (a, t) for y, z in ((-15, 19), (15, 19), (-12, 23), (12, 23), (-11, 32.5), (11, 32.5))])
    return m.translate([0, dy, 0])


def radar():
    return box(RB + .1, RB + .1 + RD["t"], RY - 7.5, RY + 7.5, -22.9, 21.1)


def strength():
    """The weakest places when someone pushes the face with 100 N (10 kg), in MPa. PETG gives way at about 25 across its layers, 45 along them."""
    push = 100.0
    def section(parts):                                  # parts: (width, from, to) across the bending
        A = sum(w * (b - a) for w, a, b in parts); c = sum(w * (b - a) * (a + b) / 2 for w, a, b in parts) / A
        return sum(w * (b - a) ** 3 / 12 + w * (b - a) * ((a + b) / 2 - c) ** 2 for w, a, b in parts) / max(c - min(a for _, a, _ in parts), max(b for _, _, b in parts) - c)
    foot = section([(2 * RW, 0, 5), (15, 5, 14)])        # floor and three gussets, 9 mm behind the wall
    arm = section([(2 * 8.0, 0, 5)])                     # both arms beside their slots: the floor is pressed on the deck, so only the part ahead of it bends
    r = {"bracket where floor and wall meet": push * 25 / foot, "arms, if the clamps hold only at their ends": push * 25 * .3 / arm, "a nut pulling on the plate": push / 2 / (math.pi * 6 * PL)}
    for n, v in r.items():
        print("  %-45s %.1f MPa" % (n, v))
    return max(r.values())


def extras():
    """Plugs and leads that must have room, in the holder's axes."""
    r = {"radar parts": box(RB - 4.6, RB + .05, RY - 5.6, RY + 5.6, 8, 21), "radar plug": box(RB - 4.6, RB + .05, RY - 5, RY + 5, 21.2, 29),
         "WonderLLM plug": box(GAP + 6, GAP + 13, 30.1, 41, -6.5, 6.5), "leads back": cyl_x(RY, 0, -12, 14, 9),
         "sensor": union([box(0, 1.6, -8.85, 8.85, -12.7, 12.7), box(1.6, 4.6, -6, 6, -12.7, 12.7)]).rotate([0, 10, 0]).translate([20.5 + 2.6 + 13 * math.tan(math.radians(10)) + .15, TYM, 0])}
    for i, z in enumerate((-9.3, 9.3)):                                          # ~
        r["USB plug %d" % i] = box(GAP + 7.0, GAP + 14.6, -70, -30.1, z - 6.2, z + 6.2)
    return r


def screws():
    r = {}
    for i, (y, z) in enumerate([(y, z) for y in (-25, 25) for z in (-17, 17)]):
        r["face screw %d" % i] = cyl_x(y, z, -PL, 7, 3) + cyl_x(y, z, -PL - 2.2, -PL, 5.7)
    for i, (y, z) in enumerate([(s * a, z) for a, z in JOIN for s in (-1, 1)]):
        r["join screw %d" % i] = cyl_x(y, z, -PL - RISER, 2.5, 3) + cyl_x(y, z, -PL - RISER - 2.2, -PL - RISER, 5.7)
        r["nut %d" % i] = cyl_x(y, z, .02, 2.4, 5.5 / math.cos(math.pi / 6), 6)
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


def check():
    P, B, S, T = plate(), bracket(), bridge(), tray()
    ok = True
    for n, m in (("plate", P), ("bracket", B), ("bridge", S), ("tray", T), ("clamp", clamp())):
        k = len(m.decompose()); t = kit.to_trimesh(m)
        print("%-8s %5.1f g, pieces %d, watertight %s, size %s" % (n, m.volume() * kit.PETG / 1000, k, t.is_watertight, np.round(t.extents, 1)))
        ok &= k == 1 and t.is_watertight
    hits = lambda a, b: (a ^ b).volume()
    def none(what, a, b, most=.02):
        nonlocal ok
        v = hits(a, b)
        if v > most:
            ok = False; print("  HIT %s: %.2f mm3" % (what, v))
    D, W = chassis(); ex, sc = extras(), screws()
    w, r = wonder(), radar()
    for n, m in {"WonderLLM": w, "radar": r, **ex}.items():
        none(n + " / plate", m, P); none(n + " / bridge", m, S); none(n + " / bracket", world(m), B)
        if n != "WonderLLM":
            none(n + " / WonderLLM", m, w)
    none("bridge / plate", S, P); none("bridge / WonderLLM", S, w); none("WonderLLM moved left / radar tower", wonder(1.0), P); none("WonderLLM moved right / bridge", wonder(-1.0), S)
    for n, m in sc.items():
        none(n + " / plate", m, P)
        if not n.startswith("face"): none(n + " / WonderLLM", m, w)
    for slide in (-3.5, 0, 3.5):                                                    # the plate high, as drawn, low
        b = bracket().translate([slide * -math.sin(math.radians(LEAN)), 0, slide * math.cos(math.radians(LEAN))])
        none("bracket / plate at %+.1f" % slide, b, world(P), .05)
        for n, m in sc.items():
            none("%s / bracket at %+.1f" % (n, slide), world(m), b)
    for n, m in {"deck": D, **W}.items():
        none("bracket / " + n, B, m)
        for k, q in (("plate", P), ("bridge", S), ("WonderLLM", w)):
            none(k + " / " + n, world(q), m)
    for dx in (-8.5, 8.5):
        for e in (-1, 1):
            none("deck screw", cyl_z(DX - 32 + dx, e * HOLE[1], DECK - 5, DECK + 12, 3), B)
    lo, hi = kit._bounds(world(union([P, S, w, r])))
    print("holder: %.0f mm wide, top %.1f, bottom %.1f above the floor, front %.1f ahead of the deck" % (hi[1] - lo[1], hi[2], lo[2], hi[0] - DX))
    for n, m in flat().items():
        overhang(n, m)
    ok &= strength() < 12
    print("ALL CLEAR" if ok else "NOT CLEAR")
    return ok


def flat():
    """As they lie on the bed."""
    dn = lambda m: m.translate([-kit._bounds(m)[0][0], -kit._bounds(m)[0][1], -kit._bounds(m)[0][2]])
    return {"plate": dn(plate().rotate([0, -90, 0])), "bracket": dn(local(bracket()).rotate([0, 90, 0])), "bridge": dn(bridge().rotate([90, 0, 0])), "tray": dn(tray()), "clamp": dn(clamp())}


def overhang(n, m):
    t = kit.to_trimesh(m); nz = t.face_normals[:, 2]; z = t.triangles_center[:, 2]
    bad = (nz < -math.cos(math.radians(40))) & (z > .05)
    print("  %-8s prints %5.1f mm tall; faces that hang over more than 50 degrees: %.0f mm2" % (n, t.extents[2], t.area_faces[bad].sum()))


if __name__ == "__main__":
    ok = check()
    if ok:
        f = flat()
        save("chassis_1_face_plate", f["plate"])
        save("chassis_2_deck_bracket", f["bracket"] + f["clamp"].translate([-22, 0, 0]) + f["clamp"].translate([-22, 20, 0]))
        save("chassis_3_sensor_bridge", f["bridge"])
        save("chassis_4_board_tray", f["tray"])
