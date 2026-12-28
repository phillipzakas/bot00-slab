"""arm_positions.png: where the servo arms point, awake and asleep. Seen from the robot's left side, drawn from the real parts."""
import math, os
import gen_gears as t
from gen_gears import g, place, spin, pill, cyl_y, HX, HZ
from PIL import Image, ImageDraw, ImageFont

Z = 3                                                    # drawn three times as large, then made smaller: smooth edges
W, H = 1000 * Z, 640 * Z                                 # one picture
INK, SOFT, PAPER = "#1d1d1f", "#6b6b70", "#f4f3f0"
F = lambda n, bold=False: ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", n * Z, index=1 if bold else 0)
A, (FIX, LIFT) = t.old(), t.new()


def horn(a):
    y = t.ARM_OUT
    h = pill([cyl_y(0, 0, y - 2, y, 7.4, 64), cyl_y(16.3, 0, y - 2, y, 4.4, 48)])
    for d in (4.9, 6.8, 8.8, 10.8, 12.8, 14.7, 16.7):
        h -= cyl_y(d, 0, 0, 99, 1.0, 16)
    return spin(h, t.LOBE + a * t.NG / t.NP).translate([HX, 0, HZ])


def panel(a, gears, title, sub):
    im = Image.new("RGB", (W, H), PAPER); d = ImageDraw.Draw(im)
    x0, z0, SC = (16, 98, 4.0 * Z) if gears else (-3, 69, 7.4 * Z)       # middle of the picture, pixels per mm
    P = lambda x, z: (W * .5 - (x - x0) * SC, H * .56 - (z - z0) * SC)      # the front of the robot is on the left

    def draw(m, col, edge="#00000000", w=2):
        for sign in (1, -1):                              # outlines first, then holes
            for poly in m.rotate([-90, 0, 0]).project().to_polygons():
                area = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(poly, [*poly[1:], poly[0]]))
                if (area > 0) == (sign > 0):
                    pts = [P(p[0], p[1]) for p in poly]
                    d.polygon(pts, fill=col if sign > 0 else PAPER)
                    d.line(pts + [pts[0]], fill=edge, width=w * Z)

    draw(A["side L"], "#d9d8d4", "#c3c2bd")
    if gears:
        draw(place(t.phone(), a), "#141416", "#141416")
        draw(place(LIFT["cradle"], a), "#4a4c50", "#2d2e31")
    draw(FIX["post L"], "#e3dac4", "#b8ad92")
    if gears:
        draw(place(LIFT["gear L"], a), "#8d2635", "#5d1620")
        draw(t.servo_gear(a), "#bfc2c7", "#85888d")
        draw(FIX["cap L"], "#d5d7da", "#85888d")
    h = horn(a)
    draw(h, "#111113", "#ffffff" if gears else "#111113", 1)
    cx, cz = P(HX, HZ); d.ellipse([cx - 9 * Z, cz - 9 * Z, cx + 9 * Z, cz + 9 * Z], fill="#f4c542", outline=INK, width=2 * Z)

    ang = math.radians(t.LOBE + a * t.NG / t.NP); ux, uz = math.cos(ang), math.sin(ang)
    tip, end = P(HX + 21 * ux, HZ + 21 * uz), P(HX + 33 * ux, HZ + 33 * uz)
    d.line([tip, end], fill="#d2491f", width=7 * Z)
    q = math.atan2(end[1] - tip[1], end[0] - tip[0])
    d.polygon([(end[0] + 16 * Z * math.cos(q), end[1] + 16 * Z * math.sin(q))] + [(end[0] + 15 * Z * math.cos(q + s), end[1] + 15 * Z * math.sin(q + s)) for s in (2.2, -2.2)], fill="#d2491f")
    d.text((36 * Z, 26 * Z), title, font=F(34, True), fill=INK); d.text((36 * Z, 70 * Z), sub, font=F(23), fill=SOFT)
    d.text((36 * Z, H * .5), "<  front of the robot", font=F(22), fill=SOFT)
    s = "back  >"; d.text((W - 36 * Z - d.textlength(s, F(22)), H * .5), s, font=F(22), fill=SOFT)
    def name(text, at, to, right=False):
        x, y = at[0] * Z, at[1] * Z
        w = d.textlength(text, F(21)); d.line([(x - 8 * Z if right else x + w + 8 * Z, y + 13 * Z), P(*to)], fill=INK, width=2 * Z); d.text((x, y), text, font=F(21), fill=INK)

    if gears:
        name("servo arm, inside the silver gear", (640, 565) if a else (640, 545), (HX - 1, HZ - 13) if a else (HX - 12, HZ + 1), True)
        name("red half gear", (150, 520) if a else (70, 440), (t.PX - 7, t.PZ - 15) if a else (t.PX + 8, t.PZ - 9))
        name("phone, screen to the front", (560, 190), place(t.g.box(7, 8, 0, 1, 50, 51), a).bounding_box()[0:3:2], True) if a else name("phone, screen up", (560, 200), (0, t.PZ + 21), True)
    return im


four = [panel(76, False, "AWAKE: arm straight down", "Your test now, with the gears off"), panel(0, False, "ASLEEP: arm points to the back", "It swings a quarter turn, down to back"),
        panel(76, True, "AWAKE: phone stands up", "The arm sits inside the silver gear"), panel(0, True, "ASLEEP: phone lies flat", "Same arm, now pointing back")]
G, TOP = 12 * Z, 92 * Z
o = Image.new("RGB", (2 * W + G, TOP + 2 * H + G), "white"); d = ImageDraw.Draw(o)
d.text((36 * Z, 26 * Z), "bot00's servo arms, seen from its LEFT side.  The right side is the mirror image: its arm also points down, then back.", font=F(29), fill=INK)
for i, im in enumerate(four):
    o.paste(im, ((i % 2) * (W + G), TOP + (i // 2) * (H + G)))
o.resize((o.width // Z, o.height // Z), Image.LANCZOS).save(os.path.join(g.HERE, "arm_positions.png"))
