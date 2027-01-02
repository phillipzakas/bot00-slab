#!/usr/bin/env python3
"""The pictures of the build guide for the metal chassis. Run: python front_pictures.py [name ...]"""
import math, os, sys
from PIL import Image, ImageDraw
import draw3d as d, gen_front as g, kit
from kit import box, cyl_x, cyl_y, cyl_z, union
from draw3d import label, arrow, COL, INK

OUT = os.path.join(g.HERE, "chassis"); os.makedirs(OUT, exist_ok=True)
W, H = 1600, 1150
at = lambda m, x=0, y=0, z=0: m.translate([x, y, z])
lift = lambda s, x=0, y=0, z=0: [(at(m, x, y, z), c) for m, c in s]
up = lambda s: [(g.world(m), c) for m, c in s]


def wonder(eyes=True):
    t = g.GAP + 22
    r = [(g.wonder(), "black"), (box(t, t + .4, -28.5, 28.5, -20, 20), "glass"), (cyl_x(0, 26.5, t, t + 1.2, 8), "steel"), (cyl_x(0, 26.5, t + .5, t + 1.6, 5), "glass")]
    if eyes:
        r += [(kit.slab(10, 15, 4.9, 0, .8).rotate([90, 0, 90]).translate([t + .2, y, 0]), "eye") for y in (-9, 9)]
    for z in (-9.3, 9.3):
        r.append((at(kit.slab(3.2, 9, 1.59, 0, 1).rotate([90, 0, 0]), g.GAP + 10.8, -29.4, z), "steel"))
    r.append((box(g.GAP + 6.5, g.GAP + 12.5, 29.6, 30.3, -6, 6), "white"))
    return r


def radar():
    f = g.RB + .1 + g.RD["t"]; r = [(g.radar(), "navy")]
    for y, z in ((-3.5, 15), (3.5, 15), (-3.5, 8), (3.5, 8), (-3, -8), (-3, -15)):
        r.append((box(f, f + .3, g.RY + y - 2, g.RY + y + 2, z - 1.9, z + 1.9), "gold"))
    return r + [(box(f, f + .8, g.RY + 1, g.RY + 5, -3, 1), "black"), (box(g.RB - 4, g.RB, g.RY - 5, g.RY + 5, 15, 21), "white")]


def sensor():
    m = g.extras()["sensor"]; lo, hi = kit._bounds(m)
    b = lambda q: q.rotate([0, 10, 0]).translate([20.5 + 2.6 + 13 * math.tan(math.radians(10)) + .15, g.TYM, 0])
    return [(b(box(0, 1.6, -8.85, 8.85, -12.7, 12.7)), "sensor"), (b(box(1.6, 3.2, -2, 2, -3.2, 3.2)), "glass"), (b(box(1.6, 4.4, -3, 3, -12.5, -8)), "black"), (b(box(1.6, 4.4, -3, 3, 8, 12.5)), "black")]


def screw(x, y, z, l, head=-1, c="steel"):
    """An M3 screw along x, its head at x; head = -1: it points forward."""
    return (union([cyl_x(y, z, *sorted((x, x - head * l)), 3, 20), cyl_x(y, z, *sorted((x, x + head * 2.2)), 5.7, 28) - cyl_x(y, z, *sorted((x + head * 1, x + head * 3)), 2.3, 6)]), c)


def chassis(top=False, n=99):
    D, P = g.chassis(); col = dict(tyre="tyre", hub="hub", motor="grey")
    r = [(D, "metal")] + [(m, col[k.split()[0]]) for k, m in P.items()]
    if top:
        t = kit.slab(188, 112, 6, 0, 2)
        for x in (-50, 50):
            for y in (-44, 44): t -= kit.slab(70, 4, 1.99, -1, 9, x, y)
        for x in (-30, 0, 30): t -= kit.slab(10, 40, 4, -1, 9, x, 0)
        r += [(at(t, 0, 0, 150), "metal")]
        r += [(cyl_z(sx * 64, sy * 30, 112, 142, 5.8, 6), "brass") for sx in (-1, 1) for sy in (-1, 1)]
    return r


BX = -34.0                                                                     # the board's middle on the deck


def maker():
    z = g.DECK + 5.05; b = lambda x0, x1, y0, y1, a, c: box(BX + x0, BX + x1, y0, y1, z + a, z + c)
    r = [(kit.slab(80, 57, 4, z, z + 1.6, BX, 0), "board"), (b(12, 38, 4, 22, 1.6, 4.6), "steel"), (b(-41, -28, -18, -6, 1.6, 12.5), "glass"), (b(-41, -35, 12, 19, 1.6, 4.4), "steel"), (b(-34, -22, 2, 9, 1.6, 8), "glass")]
    r += [(b(x, x + 21, -28, -20, 1.6, 11), "blue") for x in (-21, 15)] + [(b(x, x + 6, -20, -14.5, 1.6, 7), "white") for x in (-20, -9, 16, 27)]
    r += [(b(-9 + 4 * i, -7.5 + 4 * i, 17 + 3 * j, 18.5 + 3 * j, 1.6, 10), ("glass", "red", "gold")[2 - j]) for i in range(5) for j in range(3)] + [(b(x, x + 4, -27, -23, 11, 11.3), "steel") for x in (-20, -15, -9, -4, 16, 21, 27, 32)]
    return r + [(b(x, x + .1 + 9, -4, 5, 1.6, 13), "white") for x in (-20,)]


def pack():
    r = [(cyl_x(y, g.DECK + 7.7, 9, 60, 14.6, 48), "blue") for y in (-7.2, 7.2)]
    return r + [(box(-94, -79, -18, 18, g.DECK, g.DECK + 13), "white"), (box(-90, -83, -3, 3, g.DECK + 13, g.DECK + 15), "red")]


tray = lambda: [(at(g.tray(), BX, 0, g.DECK + .05), "red")]
front = lambda: up([(g.plate(), "red"), (g.bridge(), "red")] + wonder() + radar() + sensor()) + [(g.bracket(), "red")]
clamps = lambda z=0: [(at(g.clamp(), g.DX - 32 + 2, e * 30, g.DECK + 5 + z), "orange") for e in (-1, 1)]
def deck_screws(z=0):
    s = screw(0, 0, 0, 16)[0].rotate([0, 90, 0])
    return [(at(s, g.DX - 30, e * 30, g.DECK + 8 + z), "steel") for e in (-1, 1)]


def start(scene, az, el, pad=(0, 0, 0, 0), floor=None, title="", sub="", size=(W, H)):
    v = d.fit(scene, az, el, *size, pad=(pad[0], pad[1] + 130, pad[2], pad[3])); im = d.render(scene, v, floor=floor)
    q = ImageDraw.Draw(im); q.text((46, 34), title, font=d.font(46, True), fill=INK); q.text((46, 92), sub, font=d.font(28), fill=(110, 105, 98))
    return im, v


def p_finished():
    s = chassis() + tray() + maker() + pack() + front() + clamps() + deck_screws()
    im, v = start(s, 42, 24, (60, 110, 40, 70), 0, "The finished front", "Without its leads, and before the low cover", (W, 1150)); w = lambda *p: kit._bounds(g.world(cyl_z(p[1], p[2] * 0, 0, .02, .02).translate([p[0] - p[1], p[1], p[2]])))[0]
    label(im, v, w(25.5, 0, 26), (60, 190), "WonderLLM", sub="face, eyes, ears, voice")
    label(im, v, w(24.8, g.RY, 12), (430, 1060), "Person radar", sub="LD2450, upright")
    label(im, v, w(27, g.TYM, 0), (40, 400), "Distance sensor", sub="looks ahead")
    label(im, v, (BX + 25, 13, g.DECK + 11), (760, 190), "Maker-ESP32")
    label(im, v, (35, 7, g.DECK + 15), (470, 190), "7.4 V pack")
    return im


def p_back():
    s = chassis() + tray() + maker() + pack() + front() + clamps() + deck_screws()
    im, v = start(s, 205, 30, (300, 90, 40, 40), 0, "From behind", "Switch, USB and round socket stay within reach")
    label(im, v, (-86, 0, g.DECK + 15), (40, 720), "Pack switch"); label(im, v, (BX - 38, 15, g.DECK + 9), (40, 540), "Micro-USB", sub="to load the program"); label(im, v, (BX - 38, -12, g.DECK + 15), (40, 360), "Round socket", sub="from the pack switch")
    label(im, v, (62, 30, g.DECK + 9), (400, 190), "Clamp plate", sub="one on each arm")
    return im


def p_parts():
    f = g.flat(); turn = lambda m, a: at(m.rotate([0, 0, a]), *(-float(c) for c in (kit._bounds(m.rotate([0, 0, a]))[0] + kit._bounds(m.rotate([0, 0, a]))[1])[:2] / 2))
    br = turn(f["bracket"], 90)
    rows = [("1  Face plate", "chassis_1_face_plate_R1, 24 g", [(at(turn(f["plate"], 90), -75, 62), "red")]),
            ("2  Deck bracket, two clamp plates", "chassis_2_deck_bracket_R1, 20 g", [(at(br, 68, 62), "red"), (at(f["clamp"], 122, 62), "orange"), (at(f["clamp"], 122, 38), "orange")]),
            ("3  Sensor bridge", "chassis_3_sensor_bridge_R1, 11 g", [(at(turn(f["bridge"], 90), -75, -62), "red")]),
            ("4  Board tray", "chassis_4_board_tray_R1, 9 g", [(at(turn(f["tray"], 0), 75, -62), "red")])]
    im, v = start([p for r in rows for p in r[2]], -75, 50, (40, 10, 40, 110), 0, "Print these four files", "Each lies as it prints. No supports")
    q = ImageDraw.Draw(im)
    for a, b, p in rows:
        y = max(float(v(kit.to_trimesh(m).vertices)[:, 1].max()) for m, _ in p); x = float(v(sum(kit._bounds(p[0][0])) / 2)[0, 0])
        for i, (t, k) in enumerate(((a, d.font(32, True)), (b, d.font(26)))):
            q.text((x - q.textlength(t, font=k) / 2, y + 18 + 38 * i), t, font=k, fill=INK if i == 0 else (110, 105, 98))
    return im


def p_step1():
    im, v = start(chassis(True), 35, 24, (40, 30, 40, 60), 0, "1  Strip the chassis", "Keep the lower deck, motors and wheels. The top plate and its four brass spacers come off")
    label(im, v, (20, 50, 152), (1180, 230), "Top plate", sub="comes off"); label(im, v, (64, 30, 126), (1250, 480), "4 brass spacers", sub="come off; their two front\nholes are used in step 6")
    label(im, v, (20, 0, g.DECK), (60, 480), "Lower deck", sub="stays"); arrow(im, v, (-64, -30, 76), (-64, -30, 106))
    return im


def p_step2():
    s = chassis() + tray() + lift(maker(), 0, 0, 38) + pack()
    im, v = start(s, 215, 34, (40, 30, 40, 40), 0, "2  Board, pack and switch", "The tray keeps the board's solder joints off the metal")
    arrow(im, v, (BX, 0, g.DECK + 37), (BX, 0, g.DECK + 14)); label(im, v, (BX - 30, 29, g.DECK + 2), (40, 400), "Board tray (file 4)", sub="two ties round board,\ntray and deck")
    label(im, v, (BX + 25, 24, g.DECK + 44), (40, 210), "Maker-ESP32", sub="USB and round socket to the back"); label(im, v, (50, 7, g.DECK + 15), (1230, 210), "7.4 V pack", sub="in the middle, one tie"); label(im, v, (-86, 10, g.DECK + 15), (60, 880), "Pack switch", sub="foam tape")
    return im


def p_step3():
    P = [(g.plate(), "red")]; B = lift([(g.local(g.bracket()), "red")], -34)
    s = list(P) + B; S = []
    for a, z in g.JOIN:
        for y in (-a, a):
            s.append((at(cyl_x(y, z, 0, 2.4, 6.35, 6) - cyl_x(y, z, -1, 4, 3, 20), 26), "steel")); s.append(screw(-62, y, z, 10)); S.append((y, z))
    im, v = start(s, -38, 24, (30, 40, 30, 90), None, "3  Plate and bracket", "Four M3 x 10 screws from behind, four nuts in front. Not longer: they would touch the WonderLLM")
    for y, z in S:
        arrow(im, v, (25, y, z), (7, y, z)); arrow(im, v, (-50, y, z), (-42, y, z), width=5)
    label(im, v, (28.4, g.JOIN[0][0], g.JOIN[0][1]), (1130, 950), "4 nuts M3", sub="press them into the six-sided pockets"); label(im, v, (-64, -9.5, -9), (60, 1010), "4 screws M3 x 10"); label(im, v, (-38, 0, 25), (250, 210), "Deck bracket (file 2)"); label(im, v, (0, 45, 20), (1150, 210), "Face plate (file 1)")
    return im


def p_step4():
    s = [(g.plate(), "red"), (g.local(g.bracket()), "red")] + lift(wonder(), 42) + lift(radar(), 0, 0, 52) + lift([(g.bridge(), "red")], 26, -14) + lift(sensor(), 46, -14)
    im, v = start(s, 32, 20, (60, 30, 60, 60), None, "4  Face, radar and distance sensor", "Radar first, then its lead, then the WonderLLM")
    arrow(im, v, (24, g.RY, 27), (24, g.RY, 12)); arrow(im, v, (44, -55, -4), (38, -55, -4), width=5)
    label(im, v, (25, g.RY + 2, 67), (1230, 180), "Person radar", sub="four gold squares up,\nslides in from above"); label(im, v, (68, 14, -18), (1100, 1050), "WonderLLM", sub="four M3 x 10 from behind"); label(im, v, (26 + 25.6, g.TYM - 14, -18), (60, 1010), "Sensor bridge (file 3)", sub="two M3 x 10 from behind"); label(im, v, (74, g.TYM - 14, 6), (60, 230), "Distance sensor", sub="four M2.5 x 6, or foam tape")
    return im


def p_step5():
    s = [(g.plate(), "red"), (g.local(g.bracket()), "red"), (g.bridge(), "red")] + wonder(False) + radar()
    for y in (-25, 25):
        for z in (-17, 17): s.append(screw(-24, y, z, 10, c="gold"))
    for a, b in g.LEGS: s.append(screw(-24, g.TYM, (a + b) / 2, 10, c="white"))
    s += [(cyl_x(g.RY, 2, -26, 0, 5, 20), "green")]
    im, v = start(s, 212, 22, (60, 30, 60, 60), None, "5  The same, from behind", "All six screws are M3 x 10. Slide the WonderLLM sideways until it stands free of the radar, then tighten")
    for y in (-25, 25):
        for z in (-17, 17): arrow(im, v, (-13, y, z), (-5, y, z), width=5)
    label(im, v, (-26, 25, -17), (60, 1020), "4 screws, gold", sub="into the WonderLLM's brass threads"); label(im, v, (-26, g.TYM, 19.5), (1160, 220), "2 screws, white", sub="into the sensor bridge"); label(im, v, (-26, g.RY, 2), (40, 230), "Leads go back here", sub="radar and WonderLLM")
    return im


def p_step6():
    s = chassis() + tray() + maker() + pack() + lift(front(), 30, 0, 34) + lift(clamps(), 30, 0, 52) + lift(deck_screws(), 30, 0, 66)
    im, v = start(s, 148, 30, (40, 30, 40, 40), 0, "6  Onto the deck", "Through the two holes where the front spacers stood. The slots let you move it forward, back and sideways")
    for e in (-1, 1): arrow(im, v, (90, e * 30, g.DECK + 32), (72, e * 30, g.DECK + 8))
    label(im, v, (94, 30, g.DECK + 76), (1080, 180), "M3 x 16, clamp plate", sub="nut under the deck"); label(im, v, (64, 30, g.DECK), (40, 660), "Front spacer's hole")
    return im


def sheet():
    """A page to print at 100%: lay the real parts on it before printing plastic."""
    import subprocess, tempfile
    o = []; mm = lambda x, y, w, h, r=0, c="#222", f="none": '<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" rx="%.2f" fill="%s" stroke="%s" stroke-width=".25"/>' % (x, y, w, h, r, f, c)
    t = lambda x, y, s, z=3.6, b=400, c="#222": '<text x="%.1f" y="%.1f" font-size="%.1f" font-weight="%d" fill="%s">%s</text>' % (x, y, z, b, c, s)
    hole = lambda x, y, r: '<circle cx="%.2f" cy="%.2f" r="%.2f" fill="none" stroke="#c8102e" stroke-width=".25"/><path d="M%.2f %.2fh3M%.2f %.2fv3" stroke="#c8102e" stroke-width=".15"/>' % (x, y, r, x - 1.5, y, x, y - 1.5)
    o += [t(15, 20, "bot00: check the sizes before you print plastic", 6, 700), t(15, 27, "Print this page at 100% (not “fit to page”). The line below must measure exactly 100 mm."), '<path d="M15 33h100M15 31v4M115 31v4" stroke="#222" stroke-width=".3"/>', t(118, 34.3, "100 mm")]
    x, y = 15, 46; o += [t(x, y - 3, "WonderLLM, its back", 4, 700), mm(x, y + 11, 60, 43, 2), '<path d="M%f %fv-9q0-2 2-2h20q2 0 2 2v9" fill="none" stroke="#222" stroke-width=".25"/>' % (x + 18, y + 11)] + [hole(x + 30 + a, y + 32.5 + b, 1.6) for a in (-25, 25) for b in (-17, 17)] + [t(x, y + 59, "Red: its four brass threads, 50 x 34 mm."), t(x, y + 64, "Off by up to 1.3 mm sideways is fine.")]
    x = 95; o += [t(x, y - 3, "Radar", 4, 700), mm(x, y + 10, 15, 44, 1.5), t(x, y + 59, "15 x 44 mm")]
    x = 130; o += [t(x, y - 3, "Distance sensor", 4, 700), mm(x, y + 10, 17.7, 25.4, 1)] + [hole(x + 8.85 + a, y + 22.7 + b, 1.25) for a in (-6.35, 6.35) for b in (-10.16, 10.16)] + [t(x, y + 41, "17.7 x 25.4 mm")]
    x, y = 15, 125; o += [t(x, y - 3, "Deck bracket, seen from above", 4, 700), '<path d="M%f %fh96" stroke="#c8102e" stroke-width=".4"/>' % (x - 3, y + 2), t(x + 78, y + 7.5, "Lay this red line on the", 3.6, 400, "#c8102e"), t(x + 78, y + 12.5, "deck’s front edge.", 3.6, 400, "#c8102e")]
    P = [(0, -19), (0, 19), (19, 38), (49, 38), (49, 22), (26, 22), (20, 16), (20, -16), (26, -22), (49, -22), (49, -38), (19, -38)]
    o += ['<path d="M%sZ" fill="none" stroke="#222" stroke-width=".25"/>' % "L".join("%.2f %.2f" % (x + 38 + b, y + 2 + a) for a, b in P)] + [mm(x + 38 + e * 30 - 4, y + 2 + 19, 8, 26, 4, "#c8102e") for e in (-1, 1)]
    o += [t(x + 78, y + 24, "The holes of the two front"), t(x + 78, y + 29, "spacers must lie inside"), t(x + 78, y + 34, "the two red slots.")]
    x, y = 15, 192; o += [t(x, y - 3, "Maker-ESP32", 4, 700), mm(x, y, 80, 57, 3), t(x + 84, y + 8, "80 x 57 mm. The tray leaves"), t(x + 84, y + 13, "0.4 mm free on every side.")]
    p = os.path.join(tempfile.mkdtemp(), "sheet.html")
    open(p, "w").write('<!doctype html><meta charset=utf-8><style>@page{size:215.9mm 279.4mm;margin:0}*{margin:0}svg{display:block;font-family:"Helvetica Neue",Helvetica,Arial,sans-serif}</style><svg width="215.9mm" height="279mm" viewBox="0 0 215.9 279">%s</svg>' % "".join(o))
    subprocess.run(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "--headless", "--disable-gpu", "--no-pdf-header-footer", "--user-data-dir=" + tempfile.mkdtemp(), "--print-to-pdf=" + os.path.join(OUT, "check_sizes.pdf"), "file://" + p], timeout=40, capture_output=True)


PIC = {k[2:]: f for k, f in list(globals().items()) if k.startswith("p_")}
if __name__ == "__main__":
    if "sheet" in sys.argv:
        sheet(); sys.exit()
    for n in sys.argv[1:] or PIC:
        PIC[n]().save(os.path.join(OUT, n + ".png"), optimize=True); print(n)
