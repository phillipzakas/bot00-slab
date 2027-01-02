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


def face():
    f, g_ = g.FI, g
    r = [(g.board(), "board"), (at(kit.slab(30.4, 36.6, 5, 0, 1.58).rotate([90, 0, 90]), f - 1.6, 0, .3), "glass"), (g.camera(), "black"), (cyl_x(*g.CAM, g.FO - .1, g.FO + .05, 6.4, 40), "steel"), (cyl_x(*g.CAM, g.FO - .1, g.FO + .15, 4.6, 32), "glass"), (g.sensor(), "sensor")]
    zs = g.TTOP - g.TOF["up"]
    r += [(box(f - 1.6, f + .1, -2.2, 2.2, zs - 2.6, zs + 2.6), "glass")]
    return r + [(kit.slab(8, 13, 3.99, 0, .5).rotate([90, 0, 90]).translate([f - .1, y, 2]), "eye") for y in (-6.8, 6.8)]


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
front = lambda: up([(g.mask(), "red")] + face()) + [(g.bracket(), "red")]
speaker = lambda: [(g.speaker(), "black"), (kit.slab(17, 26, 8, 0, .4, g.DX - 2.5 - g.SPK[1] / 2, 0).translate([0, 0, g.DECK + 5.1 + g.SPK[2]]), "glass")]
clamps = lambda: [(at(g.clamp(), g.DX - 32 + 2, e * 30, g.DECK + 5), "orange") for e in (-1, 1)]
P = lambda *p: kit._bounds(g.world(box(p[0], p[0] + .02, p[1], p[1] + .02, p[2], p[2] + .02)))[0]


def start(scene, az, el, pad=(0, 0, 0, 0), floor=None, title="", sub="", size=(W, H)):
    v = d.fit(scene, az, el, *size, pad=(pad[0], pad[1] + 130, pad[2], pad[3])); im = d.render(scene, v, floor=floor)
    q = ImageDraw.Draw(im); q.text((46, 34), title, font=d.font(46, True), fill=INK); q.text((46, 92), sub, font=d.font(28), fill=(110, 105, 98))
    return im, v


def p_finished():
    s = chassis() + tray() + maker() + pack() + front() + speaker() + clamps()
    im, v = start(s, 42, 20, (60, 150, 40, 90), 0, "A smaller front, in development", "37 mm wide and 16 mm deep. Display, camera and speaker at their measured sizes. Without leads, before the low cover")
    label(im, v, P(g.FO, 3, 26), (440, 190), "Camera"); label(im, v, P(g.FO, 0, -28), (560, 1040), "Distance sensor", sub="VL53L5CX"); label(im, v, (BX + 25, 13, g.DECK + 11), (1230, 190), "Maker-ESP32", sub="wheels and sensors")
    label(im, v, (g.DX - 20, 12, g.DECK + 11.7), (700, 190), "Speaker", sub="flat, plays upwards")
    label(im, v, P(g.FO, -10, 8), (40, 300), "LB009", sub="face, eyes, ears, voice")
    return im


def p_front():
    """The front alone, and what sits in it."""
    s = [(at(m, 0, -34), c) for m, c in [(g.mask(), "red")] + face()[:-2] + face()[-2:]] + [(at(m, 0, 34), c) for m, c in face()]
    im, v = start(s, 24, 12, (190, 20, 400, 50), None, "The front, and what sits in it", "Open are only the screen, the camera and the distance sensor")
    label(im, v, (g.FI, 34, 26), (1215, 200), "Camera", sub="OV2640 on a 75 mm ribbon"); label(im, v, (g.FI, 48, 6), (1265, 560), "LB009", sub="31 x 38 mm"); label(im, v, (g.FI, 42, -27), (1215, 960), "Distance sensor", sub="VL53L5CX, 13 x 18 mm"); label(im, v, (g.FO, -50, -12), (40, 1010), "Closed mask", sub="37 mm wide")
    return im


def p_bump():
    """Seen from the side: the front over a step 19 mm high."""
    from PIL import Image as I
    step = [(box(g.AXLE + g.TYRE / 2 - 8, 220, -75, 75, 0, 19), "tan")]
    s = chassis() + front() + speaker() + clamps()
    im, v = start(s + step, 90, 2, (60, 60, 60, 40), 0, "Over a 3/4 inch step", "The step is drawn 19 mm high. The closed front passes over it before the wheels climb")
    label(im, v, (150, 75, 10), (1180, 1010), "19 mm step"); label(im, v, (106, 17, 25.8), (560, 1010), "Flat underside", sub="%.0f mm above the floor" % g.LOW)
    return im


def p_step1():
    im, v = start(chassis(True), 35, 24, (40, 30, 40, 60), 0, "1  Strip the chassis", "Keep the lower deck, motors and wheels. The top plate and its four brass spacers come off")
    label(im, v, (20, 50, 152), (1180, 230), "Top plate", sub="comes off"); label(im, v, (64, 30, 126), (1250, 480), "4 brass spacers", sub="come off; their two front\nholes will carry the front")
    label(im, v, (20, 0, g.DECK), (60, 480), "Lower deck", sub="stays"); arrow(im, v, (-64, -30, 76), (-64, -30, 106))
    return im


def p_step2():
    s = chassis() + tray() + lift(maker(), 0, 0, 38) + pack()
    im, v = start(s, 215, 34, (40, 30, 40, 40), 0, "2  Board, pack and switch", "The tray keeps the board's solder joints off the metal")
    arrow(im, v, (BX, 0, g.DECK + 37), (BX, 0, g.DECK + 14)); label(im, v, (BX - 30, 29, g.DECK + 2), (40, 400), "Board tray (file 4)", sub="two ties round board,\ntray and deck")
    label(im, v, (BX + 25, 24, g.DECK + 44), (40, 210), "Maker-ESP32", sub="USB and round socket to the back"); label(im, v, (50, 7, g.DECK + 15), (1230, 210), "7.4 V pack", sub="in the middle, one tie"); label(im, v, (-86, 10, g.DECK + 15), (60, 880), "Pack switch", sub="foam tape")
    return im


def sheet():
    """A page to print at 100%: lay the real parts on it before printing plastic."""
    import subprocess, tempfile
    o = []; mm = lambda x, y, w, h, r=0, c="#222", f="none": '<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" rx="%.2f" fill="%s" stroke="%s" stroke-width=".25"/>' % (x, y, w, h, r, f, c)
    t = lambda x, y, s, z=3.6, b=400, c="#222": '<text x="%.1f" y="%.1f" font-size="%.1f" font-weight="%d" fill="%s">%s</text>' % (x, y, z, b, c, s)
    hole = lambda x, y, r: '<circle cx="%.2f" cy="%.2f" r="%.2f" fill="none" stroke="#c8102e" stroke-width=".25"/><path d="M%.2f %.2fh3M%.2f %.2fv3" stroke="#c8102e" stroke-width=".15"/>' % (x, y, r, x - 1.5, y, x, y - 1.5)
    o += [t(15, 20, "bot00: check the sizes before you print plastic", 6, 700), t(15, 27, "Print this page at 100% (not “fit to page”). The line below must measure exactly 100 mm."), '<path d="M15 33h100M15 31v4M115 31v4" stroke="#222" stroke-width=".3"/>', t(118, 34.3, "100 mm")]
    x, y = 15, 50; o += [t(x, y - 3, "LB009, from the front", 4, 700), mm(x, y, 30.7, 38.15, 4.5), mm(x + 1.5, y + 1.4, 28, 32.6, 5.5, "#c8102e"), t(x, y + 44, "30.7 x 38.2 mm. Red: the lit part of the screen")]
    x = 110; o += [t(x, y - 3, "Distance sensor", 4, 700), mm(x, y, 17.8, 12.7, 1)] + [hole(x + a, y + 2.5, 1.09) for a in (2.5, 15.3)] + [t(x, y + 19, "17.8 x 12.7 mm (Pololu 3417)")]
    x, y = 15, 112; o += [t(x, y - 3, "Maker-ESP32", 4, 700), mm(x, y, 80, 57, 3), t(x + 84, y + 8, "80 x 57 mm. The tray leaves"), t(x + 84, y + 13, "0.4 mm free on every side.")]
    p = os.path.join(tempfile.mkdtemp(), "sheet.html")
    open(p, "w").write('<!doctype html><meta charset=utf-8><style>@page{size:215.9mm 279.4mm;margin:0}*{margin:0}svg{display:block;font-family:"Helvetica Neue",Helvetica,Arial,sans-serif}</style><svg width="215.9mm" height="279mm" viewBox="0 0 215.9 279">%s</svg>' % "".join(o))
    subprocess.run(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "--headless", "--disable-gpu", "--no-pdf-header-footer", "--user-data-dir=" + tempfile.mkdtemp(), "--print-to-pdf=" + os.path.join(OUT, "check_sizes.pdf"), "file://" + p], timeout=40, capture_output=True)


PIC = {k[2:]: f for k, f in list(globals().items()) if k.startswith("p_")}
if __name__ == "__main__":
    if "sheet" in sys.argv:
        sheet(); sys.exit()
    for n in sys.argv[1:] or PIC:
        PIC[n]().save(os.path.join(OUT, n + ".png"), optimize=True); print(n)
