"""Draws solids as shaded pictures with outlines. Only numpy and Pillow, so it needs no graphics card."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import kit

np.seterr(all='ignore')          # some Macs report false division warnings in numpy
INK, PAPER = (28, 27, 26), (244, 239, 230)
COL = dict(tan=(206, 186, 150), red=(155, 28, 46), black=(52, 50, 49), tyre=(40, 39, 38), metal=(70, 67, 64), brass=(190, 150, 70), steel=(176, 178, 182), blue=(36, 99, 201), navy=(31, 61, 110), gold=(214, 170, 80),
           board=(44, 46, 52), glass=(24, 25, 28), grey=(126, 124, 121), white=(236, 232, 224), bone=(238, 232, 215), orange=(217, 115, 26), green=(47, 122, 75), hub=(58, 56, 54), sensor=(43, 95, 158), eye=(255, 240, 214))


def _raster(P, F, w, h, depth, ids, base):
    """Orthographic or already divided points: P = (x, y, depth), smaller depth is nearer."""
    A, B, C = P[F[:, 0]], P[F[:, 1]], P[F[:, 2]]
    x0 = np.clip(np.floor(np.minimum(np.minimum(A[:, 0], B[:, 0]), C[:, 0])), 0, w - 1).astype(int); x1 = np.clip(np.ceil(np.maximum(np.maximum(A[:, 0], B[:, 0]), C[:, 0])), 0, w - 1).astype(int)
    y0 = np.clip(np.floor(np.minimum(np.minimum(A[:, 1], B[:, 1]), C[:, 1])), 0, h - 1).astype(int); y1 = np.clip(np.ceil(np.maximum(np.maximum(A[:, 1], B[:, 1]), C[:, 1])), 0, h - 1).astype(int)
    area = (B[:, 0] - A[:, 0]) * (C[:, 1] - A[:, 1]) - (B[:, 1] - A[:, 1]) * (C[:, 0] - A[:, 0])
    for i in np.nonzero(np.abs(area) > 1e-9)[0]:
        xs, ys = np.arange(x0[i], x1[i] + 1) + .5, np.arange(y0[i], y1[i] + 1)[:, None] + .5
        a, b, c = A[i], B[i], C[i]
        u = ((xs - a[0]) * (c[1] - a[1]) - (ys - a[1]) * (c[0] - a[0])) / area[i]
        v = ((b[0] - a[0]) * (ys - a[1]) - (b[1] - a[1]) * (xs - a[0])) / area[i]
        z = a[2] + u * (b[2] - a[2]) + v * (c[2] - a[2])
        s = (slice(y0[i], y1[i] + 1), slice(x0[i], x1[i] + 1))
        m = (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (z < depth[s])
        if m.any():
            depth[s][m] = z[m]; ids[s][m] = base + i


class View:
    def __init__(self, azim, elev, scale, centre, w, h):
        a, e = math.radians(azim), math.radians(elev)
        self.back = np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])
        self.right = np.array([-math.sin(a), math.cos(a), 0.0]); self.up = np.cross(self.back, self.right)
        self.k, self.c, self.w, self.h = scale, np.asarray(centre, float), w, h

    def __call__(self, p):
        q = np.atleast_2d(p) - self.c
        return np.stack([self.w / 2 + self.k * (q @ self.right), self.h / 2 - self.k * (q @ self.up), -(q @ self.back)], 1)


def fit(scene, azim, elev, w, h, margin=1.08, pad=(0, 0, 0, 0)):
    """A view that holds the whole scene; pad: free pixels left, top, right, bottom for words."""
    V = np.concatenate([kit.to_trimesh(s).vertices for s, _ in scene]); v = View(azim, elev, 1, V.mean(0), 0, 0); q = v(V)
    lo, hi = q[:, :2].min(0), q[:, :2].max(0); W, H = w - pad[0] - pad[2], h - pad[1] - pad[3]
    k = min(W / (hi[0] - lo[0]), H / (hi[1] - lo[1])) / margin; m = (lo + hi) / 2
    c = v.c + v.right * (m[0] - (pad[0] - pad[2]) / 2 / k) - v.up * (m[1] - (pad[1] - pad[3]) / 2 / k)
    return View(azim, elev, k, c, w, h)


def render(scene, view, floor=None, sky=14, ss=2, paper=PAPER):
    """scene: [(solid, colour)]. floor: its height, for a soft shadow."""
    V, F, K, O, n = [], [], [], [], 0
    for o, (s, col) in enumerate(scene):
        t = kit.to_trimesh(s); V.append(t.vertices); F.append(t.faces + n); n += len(t.vertices)
        K += [COL.get(col, col)] * len(t.faces); O += [o] * len(t.faces)
    V, F, K, O = np.concatenate(V), np.concatenate(F), np.array(K, float), np.array(O)
    N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N /= np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]
    mine = len(F)
    if floor is not None:
        r = 900; c = V.mean(0); q = np.array([[c[0] - r, c[1] - r, floor], [c[0] + r, c[1] - r, floor], [c[0] + r, c[1] + r, floor], [c[0] - r, c[1] + r, floor]])
        F = np.concatenate([F, np.array([[0, 1, 2], [0, 2, 3]]) + len(V)]); V = np.concatenate([V, q]); N = np.concatenate([N, [[0, 0, 1]] * 2]); K = np.concatenate([K, [paper] * 2]); O = np.concatenate([O, [-1, -1]])
    w, h = view.w * ss, view.h * ss; big = View(0, 0, 1, view.c, w, h); big.back, big.right, big.up, big.k = view.back, view.right, view.up, view.k * ss
    face = np.ones(len(F), bool); face[:mine] = N[:mine] @ view.back > -1e-6; idx = np.nonzero(face)[0]
    depth, ids = np.full((h, w), np.inf), np.full((h, w), -1); _raster(big(V), F[idx], w, h, depth, ids, 0)
    on = ids >= 0; ids[on] = idx[ids[on]]
    yy, xx = np.nonzero(on); f = ids[on]
    P = big.c + np.outer((xx + .5 - w / 2) / big.k, big.right) + np.outer((h / 2 - yy - .5) / big.k, big.up) - np.outer(depth[on], big.back)
    # light: one window to the side, and a sky of many weak lamps; each with its own shadow
    key = view.right * -.45 + view.back * .75 + np.array([0, 0, 1.0]); key /= np.linalg.norm(key)
    lamps = [(key, .55)] + [(np.array([math.sqrt(1 - z * z) * math.cos(a), math.sqrt(1 - z * z) * math.sin(a), z]), .62 / sky / .6) for z, a in (((i + .5) / sky * .9 + .1, i * 2.39996) for i in range(sky))]
    light = np.full(len(f), .16); own = V[:n]; mid = (own.min(0) + own.max(0)) / 2; rad = np.linalg.norm(own - mid, axis=1).max(); S = 760
    for d, e in lamps:
        c = N[f] @ d; r = np.cross([0, 0, 1.0], d); r /= np.linalg.norm(r); u = np.cross(d, r)
        to = lambda p: np.stack([S / 2 + (p - mid) @ r * S / 2 / rad, S / 2 + (p - mid) @ u * S / 2 / rad, -((p - mid) @ d)], 1)
        D, I = np.full((S, S), np.inf), np.zeros((S, S), int); _raster(to(own), F[:mine], S, S, D, I, 0)
        q = to(P + N[f] * .5); free = np.zeros(len(f))
        for ox, oy in ((-.5, -.5), (.5, -.5), (-.5, .5), (.5, .5)):
            x, y = (q[:, 0] + ox).astype(int), (q[:, 1] + oy).astype(int); ins = (x >= 0) & (y >= 0) & (x < S) & (y < S)
            o = np.ones(len(f)); o[ins] = q[ins, 2] < D[y[ins], x[ins]] + .8; free += o / 4
        light += np.clip(c, 0, 1) * free * e
    img = np.full((h, w, 3), paper, float); lit = np.clip(light, 0, 1.25)
    fl = f >= mine
    if fl.any():
        q = np.clip((lit[fl] / np.percentile(lit[fl], 97) - .1) / .8, 0, 1); lit[fl] = .74 + .26 * q
    img[on] = np.clip(K[f] * lit[:, None] + 14 * (~fl)[:, None], 0, 255)
    # outlines: where another part, another direction or a step in depth begins
    o_, n_ = np.full((h, w), -2), np.zeros((h, w, 3)); o_[on] = O[f]; n_[on] = N[f]; dd = np.where(on, depth, 1e4); line = np.zeros((h, w), bool)
    for ax in (0, 1):
        a, b = (slice(1, None), slice(None)) if ax == 0 else (slice(None), slice(1, None)), (slice(None, -1), slice(None)) if ax == 0 else (slice(None), slice(None, -1))
        e = (o_[a] != o_[b]) | ((n_[a] * n_[b]).sum(-1) < .82) & (o_[a] >= 0) | (np.abs(dd[a] - dd[b]) > 2.5) & (o_[a] >= 0)
        line[a] |= e; line[b] |= e
    dark = img.mean(-1) < 95
    img[line & ~dark] = img[line & ~dark] * .25; img[line & dark] = img[line & dark] * .45 + 62
    return Image.fromarray(img.astype(np.uint8)).resize((view.w, view.h), Image.LANCZOS)


def font(size, bold=False):
    for p, i in (("/System/Library/Fonts/HelveticaNeue.ttc", 1 if bold else 0), ("/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf" % ("-Bold" if bold else ""), 0)):
        try:
            return ImageFont.truetype(p, size, index=i)
        except OSError:
            pass
    return ImageFont.load_default()


def label(img, view, point, at, text, col=INK, size=30, sub=None):
    """A dot on the part, a line, and words at `at`."""
    d = ImageDraw.Draw(img); x, y = view(point)[0, :2]; f = font(size, True); ax, ay = at
    wide = max(d.textlength(text, font=f), *(d.textlength(s, font=font(size - 5)) for s in (sub or "").split("\n")))
    left = ax + wide < x; ex = ax + wide + 12 if left else ax - 12
    if not left and ax <= x <= ax + wide:
        ex = x; ey = ay - 4 if ay > y else ay + size * 1.15 + (sub.count("\n") + 1 if sub else 0) * size * 1.08 + 4
    else:
        ey = ay + size * .6
    d.line([(x, y), (ex, ey)], fill=col, width=3); d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=col, outline=(255, 255, 255), width=2)
    d.text((ax, ay), text, font=f, fill=INK)
    for i, s in enumerate((sub or "").split("\n")):
        d.text((ax, ay + size * 1.2 + i * size * 1.08), s, font=font(size - 5), fill=(110, 105, 98))


def arrow(img, view, a, b, col=COL["orange"], width=7):
    d = ImageDraw.Draw(img); p, q = view(a)[0, :2], view(b)[0, :2]; u = (q - p) / np.linalg.norm(q - p); n = np.array([-u[1], u[0]])
    d.line([tuple(p), tuple(q - u * 14)], fill=col, width=width); d.polygon([tuple(q), tuple(q - u * 26 + n * 13), tuple(q - u * 26 - n * 13)], fill=col)
