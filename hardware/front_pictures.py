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
    t = 22.0
    r = [(g.wonder(), "black"), (box(t, t + .4, -28.5, 28.5, -20, 20), "glass"), (cyl_x(*g.CAM, t, t + 1.2, 8), "steel"), (cyl_x(*g.CAM, t + .5, t + 1.6, 5), "glass")]
    if eyes:
        r += [(kit.slab(10, 15, 4.9, 0, .8).rotate([90, 0, 90]).translate([t + .2, y, 0]), "eye") for y in (-9, 9)]
    for z in (-9.3, 9.3):
        r.append((at(kit.slab(3.2, 9, 1.59, 0, 1).rotate([90, 0, 0]), 10.8, -29.4, z), "steel"))
    r.append((box(6.5, 12.5, 29.6, 30.3, -6, 6), "white"))
    return r


def radar():
    f = g.RF; r = [(g.radar(), "navy")]; b = f - g.RD["t"]
    for y, z in ((-3.5, -15), (3.5, -15), (-3.5, -8), (3.5, -8), (3, 8), (3, 15)):
        r.append((box(f, f + .3, g.RY + y - 2, g.RY + y + 2, g.RZ + z - 1.9, g.RZ + z + 1.9), "gold"))
    return r + [(box(b - 4.2, b, g.RY - 5, g.RY + 5, g.RZ - 21, g.RZ - 15), "white"), (box(b - 1.2, b, g.RY - 3, g.RY + 3, g.RZ - 4, g.RZ + 4), "glass")]


def sensor():
    return [(g.sensor(), "sensor"), (g.extras()["sensor chip"], "glass")] + [(g.on_sensor(cyl_x(-7.6 + 2.54 * i, -6.3, -g.TOF["t"] - .25, .2, 1.9, 16)), "gold") for i in range(7)]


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
front = lambda: up([(g.mask(), "red")] + wonder() + radar() + sensor()) + [(g.bracket(), "red")]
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
    im, v = start(s, 42, 20, (60, 150, 40, 90), 0, "One closed front", "Open are only the screen, the camera and the distance sensor. Without leads, and before the low cover"); w = lambda *p: kit._bounds(g.world(box(p[0], p[0] + .02, p[1], p[1] + .02, p[2], p[2] + .02)))[0]
    label(im, v, w(24.2, 4, 25), (700, 190), "Camera"); label(im, v, w(24.2, g.RY, 2), (1080, 1010), "Person radar", sub="LD2450, sees through\nthe thin plastic")
    label(im, v, w(22.5, 0, -28), (560, 1040), "Distance sensor", sub="VL53L5CX"); label(im, v, (BX + 25, 13, g.DECK + 11), (1230, 190), "Maker-ESP32"); label(im, v, w(22, -14, 5), (40, 300), "WonderLLM", sub="face, eyes, ears, voice")
    return im


def p_bump():
    """Seen from the side: the front over a step 19 mm high."""
    from PIL import Image as I
    step = [(box(g.AXLE + g.TYRE / 2 - 8, 220, -75, 75, 0, 19), "tan")]
    s = chassis() + front() + clamps() + deck_screws()
    im, v = start(s + step, 90, 2, (60, 60, 60, 40), 0, "Over a 3/4 inch step", "The step is drawn 19 mm high. The closed front passes over it before the wheels climb")
    label(im, v, (150, 75, 10), (1180, 1010), "19 mm step"); label(im, v, (110, 45, 25.8), (560, 1010), "Flat underside", sub="%.0f mm above the floor" % g.LOW)
    return im


def p_back():
    s = chassis() + tray() + maker() + pack() + front() + clamps() + deck_screws()
    im, v = start(s, 205, 30, (300, 90, 40, 40), 0, "From behind", "Switch, USB and round socket stay within reach")
    label(im, v, (-86, 0, g.DECK + 15), (40, 720), "Pack switch"); label(im, v, (BX - 38, 15, g.DECK + 9), (40, 540), "Micro-USB", sub="to load the program"); label(im, v, (BX - 38, -12, g.DECK + 15), (40, 360), "Round socket", sub="from the pack switch")
    label(im, v, (62, 30, g.DECK + 9), (400, 190), "Clamp plate", sub="one on each arm")
    return im


def p_parts():
    f = g.flat(); turn = lambda m, a: at(m.rotate([0, 0, a]), *(-float(c) for c in (kit._bounds(m.rotate([0, 0, a]))[0] + kit._bounds(m.rotate([0, 0, a]))[1])[:2] / 2))
    rows = [("1  Front mask", "chassis_1_front_mask_R1, 22 g", [(at(turn(f["mask"], 90), -104, 0), "red")]),
            ("2  Bracket, two clamp plates", "chassis_2_front_bracket_R1, 37 g", [(at(turn(f["bracket"], 90), 8, 0), "red"), (at(f["clamp"], 64, 10), "orange"), (at(f["clamp"], 64, -14), "orange")]),
            ("4  Board tray", "chassis_4_board_tray_R1, 9 g", [(at(f["tray"], 126, 0), "red")])]
    im, v = start([p for r in rows for p in r[2]], -75, 50, (40, 10, 40, 110), 0, "Print these three files", "Each lies as it prints. No supports")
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


L = lambda: [(g.local(g.bracket()), "red")]
def head(y, z, out, boss=0):
    return screw(-g.LID - boss - out, y, z, 10)


def p_step3():
    s = [(g.mask(), "red")] + lift(radar(), -52) + lift(sensor(), -46)
    im, v = start(s, 212, 24, (60, 30, 60, 60), None, "3  The two sensors click into the mask", "From behind. Solder four leads to the distance sensor and plug the radar's lead in first")
    arrow(im, v, (-36, g.RY, 0), (-12, g.RY, 0)); arrow(im, v, (-26, 0, -28), (-4, 0, -28))
    label(im, v, (-38, g.RY, 12), (40, 210), "Person radar", sub="gold side to the front,\nthe end with four gold squares DOWN"); label(im, v, (-28, -6, -30), (1130, 1030), "Distance sensor", sub="chip to the front, its row of holes down")
    return im


def p_step4():
    s = L() + lift(wonder(False), 42); S = [head(y, z, 30, g.BOSS) for y, z in g.FACE]
    im, v = start(s + S, 212, 24, (60, 30, 60, 60), None, "4  The WonderLLM onto the bracket", "Two M3 x 10 from behind, into its two lower brass threads")
    for y, z in g.FACE: arrow(im, v, (-22, y, z), (-10, y, z), width=5)
    arrow(im, v, (36, 0, 26), (10, 0, 26)); label(im, v, (-38, 25, -17), (60, 1020), "2 screws M3 x 10"); label(im, v, (58, 6, 32), (1290, 190), "WonderLLM", sub="camera up"); label(im, v, (-3.5, g.RY + 2, 16), (40, 260), "For the leads")
    return im


def p_step5():
    s = L() + wonder(False) + lift([(g.mask(), "red")] + radar() + sensor(), 46); S = [head(y, z, 30) for y, z in g.POST]
    im, v = start(s + S, 212, 24, (60, 30, 60, 60), None, "5  The mask goes over it", "Leads through the opening first, then the two hooks over the top edge, then two M3 x 10 below")
    for y, z in g.POST: arrow(im, v, (-22, y, z), (-7, y, z), width=5)
    arrow(im, v, (40, -32, 10), (22, -32, 10)); label(im, v, (42, 36, 23), (40, 230), "Two hooks", sub="over the bracket's top edge"); label(im, v, (-38, 23, -26), (60, 1030), "2 screws M3 x 10", sub="cut their own thread in the plastic")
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
    x, y = 15, 46; o += [t(x, y - 3, "WonderLLM, its back", 4, 700), mm(x, y + 11, 60, 43, 2), '<path d="M%f %fv-9q0-2 2-2h20q2 0 2 2v9" fill="none" stroke="#222" stroke-width=".25"/>' % (x + 18, y + 11)] + [hole(x + 30 + a, y + 32.5 + b, 1.6) for a in (-25, 25) for b in (-17, 17)] + [t(x, y + 59, "Red: its four brass threads, 50 x 34 mm."), t(x, y + 64, "Off by up to 0.5 mm is fine.")]
    x = 95; o += [t(x, y - 3, "Radar", 4, 700), mm(x, y + 10, 15, 44, 1.5), t(x, y + 59, "15 x 44 mm")]
    x = 130; o += [t(x, y - 3, "Distance sensor", 4, 700), mm(x, y + 10, 17.8, 12.7, 1)] + [hole(x + a, y + 12.5, 1.09) for a in (2.5, 15.3)] + [t(x, y + 28, "17.8 x 12.7 mm (Pololu 3417)")]
    x, y = 15, 125; o += [t(x, y - 3, "Bracket, seen from above", 4, 700), '<path d="M%f %fh96" stroke="#c8102e" stroke-width=".4"/>' % (x - 3, y + 2), t(x + 92, y + 7.5, "Lay this red line on the", 3.6, 400, "#c8102e"), t(x + 92, y + 12.5, "deck's front edge, drawing on the deck.", 3.6, 400, "#c8102e")]
    o += ['<path d="M%sZ" fill="none" stroke="#222" stroke-width=".25"/>' % "L".join("%.2f %.2f" % (x + 44 + b, y + 2 + g.DX - a) for a, b in P) for P in g.foot().to_polygons()] + [mm(x + 44 + e * 30 - 4, y + 2 + 19, 8, 26, 4, "#c8102e") for e in (-1, 1)]
    o += [t(x + 92, y + 24, "The holes of the two front"), t(x + 92, y + 29, "spacers must lie inside"), t(x + 92, y + 34, "the two red slots.")]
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
