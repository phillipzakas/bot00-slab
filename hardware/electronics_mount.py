"""electronics_mount.png: how packs, switches and boards sit on the tray. The printed parts are the real ones; board and switch are drawn from the owner's caliper readings and photos."""
import os
import gen_gears as t
from gen_gears import g
from PIL import Image, ImageDraw, ImageFont

Z = 2                                                    # drawn twice as large, then made smaller: smooth edges
INK, SOFT, PAPER = "#1d1d1f", "#66666b", "#f4f3f0"
TRAY, SIDE, PACK, PCB, SWITCH, SCREW, TIE, TAPE = "#e08a4c", "#5b5d62", "#3f6fae", "#26282c", "#3b3d42", "#a9adb3", "#16a05d", "#d63a7a"
F = lambda n, bold=False: ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", int(n * Z), index=1 if bold else 0)
A = t.old()
TOP, RIB = g.TRAY + g.TRAY_T, g.TRAY + g.TRAY_T + g.RIBS[0]
BX0, BX1, BY, BW = -83.5, -53.6, 18.5, 28.95             # board: back edge, front edge, middle (2 mm outward), width
PCB_Z = 65.0                                             # the board's underside, chip below it: estimated
SWX = (-42.0, -27.0)
ABOVE = ((0, -1, 0, 0), (1, 0, 0, 0), (0, 0, 1, 0))      # seen from above, front at the top
BESIDE = ((-1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0))     # seen from the left, front at the left
BEHIND = ((0, -1, 0, 0), (0, 0, 1, 0), (-1, 0, 0, 0))    # seen from behind


class Panel:
    def __init__(self, w, h, sc, mid, title, sub):
        self.im = Image.new("RGB", (w * Z, h * Z), PAPER); self.d = ImageDraw.Draw(self.im)
        self.w, self.h, self.sc, self.mid = w, h, sc, mid
        self.d.text((28 * Z, 20 * Z), title, font=F(30, True), fill=INK); self.d.text((28 * Z, 58 * Z), sub, font=F(21), fill=SOFT)

    def p(self, u, v):
        return (self.w * Z / 2 + (u - self.mid[0]) * self.sc * Z, self.h * Z * .54 - (v - self.mid[1]) * self.sc * Z)

    def part(self, m, view, col, cut=None, edge="#00000055"):
        m = m.transform(view); s = m.project() if cut is None else m.slice(cut)
        for hole in (False, True):
            for poly in s.to_polygons():
                area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, [*poly[1:], poly[0]]))
                if (area < 0) == hole:
                    q = [self.p(*a) for a in poly]; self.d.polygon(q, fill=PAPER if hole else col); self.d.line(q + [q[0]], fill="#7a4a26" if col == TRAY else INK, width=Z)

    def box(self, u0, u1, v0, v1, col, r=0, edge=INK, w=1):
        a, b = self.p(min(u0, u1), max(v0, v1)), self.p(max(u0, u1), min(v0, v1))
        self.d.rounded_rectangle([*a, *b], r * self.sc * Z, fill=col, outline=edge, width=int(w * Z))

    def dot(self, u, v, r, col, edge=INK):
        x, y = self.p(u, v); r *= self.sc * Z; self.d.ellipse([x - r, y - r, x + r, y + r], fill=col, outline=edge, width=Z)

    def line(self, pts, col, w):
        self.d.line([self.p(*a) for a in pts], fill=col, width=int(w * self.sc * Z), joint="curve")

    def tag(self, n, u, v, col):
        x, y = self.p(u, v); r = 15 * Z; self.d.ellipse([x - r, y - r, x + r, y + r], fill=col, outline="white", width=2 * Z)
        self.d.text((x, y), n, font=F(19, True), fill="white", anchor="mm")

    def note(self, s, x, y, to=None, anchor="la", col=INK, bold=False):
        if to:
            q = self.p(*to); w = self.d.textlength(s, F(20, bold)); sx = x * Z + (w + 8 * Z if q[0] > x * Z + w else -8 * Z if q[0] < x * Z else w / 2); inside = x * Z <= q[0] <= x * Z + w
            self.d.line([(sx, (y + (12 if not inside else -3 if q[1] < y * Z else 27)) * Z), q], fill=INK, width=int(1.5 * Z)); self.d.ellipse([q[0] - 3 * Z, q[1] - 3 * Z, q[0] + 3 * Z, q[1] + 3 * Z], fill=INK)
        self.d.text((x * Z, y * Z), s, font=F(20, bold), fill=col, anchor=anchor)


def above():
    a = Panel(1000, 1480, 7.0, (0, -8), "From above, front at the top", "Phone, cradle, gears, servos and wheels left out")
    for s in ("side L", "side R"):
        a.part(A[s], ABOVE, "#c9c9c6")
    for x in g.PACK_X:
        a.box(-7.65, 7.65, x - 25.5, x + 25.5, PACK, 1)
    a.part(A["tray"], ABOVE, TRAY)
    for x in g.PACK_X:                                   # the packs again, as a dashed outline: they hang below
        for k in range(17):
            for u in (-7.65, 7.65):
                a.line([(u, x - 25.5 + 3 * k), (u, x - 24 + 3 * k)], "#1f4f8f", .5)
        a.d.text(a.p(0, x + (14 if x > 0 else 18)), "pack below", font=F(17, True), fill="#1f4f8f", anchor="mm")
    for x in g.BLOCKS:
        for y in (-28.5, 28.5):
            a.dot(y, x, 2.8, SCREW); a.dot(y, x, 1.2, INK)
    for x in SWX:
        a.box(-18, 18, x - 7, x + 7, SWITCH, 1)
        for u in (-13.5, 13.5): a.box(u - 4.5, u + 4.5, x - 4.5, x + 4.5, "#e9e2cf", .6)
        a.box(-4, 4, x - 2.6, x + 2.6, "#c9c9cc", .5); a.box(-3.4, -.4, x - 2, x + 2, INK, .4)
        for u in (-9, 9): a.box(u - 1.5, u + 1.5, x - 2.5, x + 2.5, "#ffffff00", .6, TAPE, 2)
    for s in (-1, 1):
        a.box(s * BY - BW / 2, s * BY + BW / 2, BX0, BX1, PCB, 1.6, "#c9a55a", 1.5)
        for u in (-11.5, 11.5):
            for v in (BX0 + 3.4, BX1 - 3.4): a.dot(s * BY + u, v, 2.6, "#c9a55a"); a.dot(s * BY + u, v, 1.2, PAPER)
        a.box(s * BY - 4.8, s * BY + 4.8, -61, -50.6, "#e9e2cf", .5)
        for u in (-12.3, 12.3): a.box(s * BY + u - 2.2, s * BY + u + 2.2, -66.4, -61.7, "#e9e2cf", .4)
        a.box(s * BY - 9, s * BY + 9, -72.5, -66.8, "#777a80", .5)
        a.d.text(a.p(s * BY, -64.2), "RIGHT" if s > 0 else "LEFT", font=F(17, True), fill="white", anchor="mm")
        a.line([(s * .9, -76.6), (s * 34.4, -76.6)], TIE, 2.3)
        x, y = a.p(s * 33.6, -60); k = 9 * Z
        for e in (-1, 1): a.d.line([(x - k, y - e * k), (x + k, y + e * k)], fill="#d21f1f", width=4 * Z)
    for x in g.TIES:
        a.line([(-9.6, x), (9.6, x)], TIE, 2.3) if not -50 < x < -19 else None
    a.line([(-9.6, -50.8), (9.6, -50.8)], TIE, 2.3); a.line([(-9.6, -18.4), (9.6, -18.4)], TIE, 2.3)
    a.tag("1", 28.5, 56, "#6c7077"); a.tag("1", -28.5, -10, "#6c7077"); a.tag("2", 14, 40, TIE); a.tag("2", 14, 6, TIE); a.tag("3", 23.5, -27, TAPE); a.tag("3", 23.5, -42, TAPE); a.tag("4", 41, -76.6, TIE)
    a.note("front switch,", 40, 890, (-17, -27)); a.note("for the LEFT board", 40, 916); a.note("rear switch,", 40, 1000, (-17, -42)); a.note("for the RIGHT board", 40, 1026); a.note("slot blocked", 40, 1150, (-35, -59)); a.note("by the side plate", 40, 1176)
    a.note("tray screw", 60, 330, (-28.5, 56)); a.note("Two more tray screws sit under the boards", 500, 1440, anchor="ma", col=SOFT)
    return a.im


def cut(x, title, sub, sc=9.5, mid=(0, 48), sides=True):
    a = Panel(980, 480, sc, mid, title, sub)
    if sides:
        for s in ("side L", "side R"):
            a.part(A[s], BEHIND, SIDE, -x)
    a.part(A["tray"], BEHIND, TRAY, -x)
    return a


def pack():
    a = cut(6.0, "2. A pack, cut across", "One tie at each end of each pack: four ties", 8.6, (0, 41), False)
    a.box(-7.65, 7.65, g.TRAY - 28.4, g.TRAY - .1, PACK, 3.5)
    a.line([(-9.4, 55), (-9.4, 23), (9.4, 23), (9.4, 55), (-9.4, 55), (-9.4, 53)], TIE, 1.2)
    a.note("tray", 90, 160, (-11.5, 53)); a.note("pack, standing on edge", 90, 330, (-5, 36)); a.note("zip tie: up through one slot,", 640, 300, (9.5, 32)); a.note("over the tray, down the other", 640, 326)
    a.note("lock on top, over the slot", 640, 160, (11, 57))
    a.box(8.2, 12.2, 54.9, 58, TIE, .4)
    return a.im


def switches():
    a = Panel(980, 480, 11.5, (30, 57), "3. The switches, cut lengthwise", "Seen from the left, front at the left. My slots are in the wrong place: use tape")
    a.part(A["tray"].trim_by_plane([0, 1, 0], 7.9).trim_by_plane([0, -1, 0], -8.1), BESIDE, TRAY)
    for x in SWX:
        a.box(-x - 7, -x + 7, TOP, TOP + 1.1, TAPE, 0, TAPE)
        a.box(-x - 7, -x + 7, TOP + 1.1, TOP + 2.7, SWITCH); a.box(-x - 4, -x + 4, TOP + 2.7, TOP + 9, "#c9c9cc", .5); a.box(-x - 1.5, -x + 1.5, TOP + 9, TOP + 11, INK, .3)
    a.note("front switch", 300, 130, (25, 62)); a.note("rear switch", 660, 130, (44, 62))
    a.note("double-sided foam tape, about 1 mm", 60, 395, (23, TOP + .5)); a.note("slot, covered by the switch", 690, 395, (42, 53))
    return a.im


def boards():
    a = cut(-76.0, "4. The boards, cut across at the tie", "Seen from behind. One tie over each board, foam tape under each chip", 9.6, (0, 59.5), False)
    a.box(-33.1, 33.1, TOP, RIB, "#c97638", 0, "#7a4a26")
    for s in (-1, 1):
        a.box(s * BY - 10, s * BY + 10, RIB, RIB + .9, TAPE, 0, TAPE)
        a.box(s * BY - 10, s * BY + 10, RIB + .9, PCB_Z, "#8b8f96", .6); a.box(s * BY - BW / 2, s * BY + BW / 2, PCB_Z, PCB_Z + 1.6, PCB)
        o, i = s * 34.0, s * .9
        a.line([(i, 51.4), (i, PCB_Z + 2.2), (o, PCB_Z + 2.2), (o, 51.4), (i, 51.4), (i, 53)], TIE, 1.1)
    a.note("LEFT board", 312, 118, None, "ma", bold=True); a.note("RIGHT board", 668, 118, None, "ma", bold=True)
    a.note("foam tape", 60, 420, (-22, RIB + .4)); a.note("chip, below its board", 230, 420, (-13, 61.5)); a.note("a rib of the tray", 520, 420, (6, 56.5)); a.note("zip tie", 760, 420, (27, 51.4))
    return a.im


one, rest = above(), [pack(), switches(), boards()]
G = 14 * Z
o = Image.new("RGB", (one.width + rest[0].width + G, one.height + 96 * Z), "white"); d = ImageDraw.Draw(o)
d.text((28 * Z, 24 * Z), "bot00: packs, switches and boards", font=F(38, True), fill=INK)
x = 720 * Z
for col, s in ((SCREW, "1 six M3 x 10 tray screws"), (TIE, "2 and 4: six zip ties"), (TAPE, "foam tape"), ("#c9a55a", "board holes, not used")):
    d.ellipse([x, 38 * Z, x + 20 * Z, 58 * Z], fill=col); d.text((x + 28 * Z, 36 * Z), s, font=F(21), fill=INK); x += 60 * Z + d.textlength(s, F(21))
o.paste(one, (0, 96 * Z)); y = 96 * Z
for im in rest:
    o.paste(im, (one.width + G, y)); y += im.height + (one.height - 3 * im.height) // 2
o.resize((o.width // Z, o.height // Z), Image.LANCZOS).save(os.path.join(g.HERE, "electronics_mount.png"))
