"""Small helpers for solids, on top of manifold3d. Millimetres; +x forward, +y left, +z up, floor at z = 0."""
import numpy as np
import trimesh
from manifold3d import CrossSection, JoinType, Manifold, OpType

PETG = 1.27            # g per cm3
SHRINK_XY = 0.9962     # measured in PETG: parts are saved this much larger along the bed
PHONE_17PM = dict(w=78.0, h=163.4, t=8.75, bump_from=163.4 - 40.0, bump=4.5, grams=233.0)   # iPhone 17 Pro Max, no case


def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def cyl_z(x, y, z0, z1, d, seg=32):
    return Manifold.cylinder(z1 - z0, d / 2.0, d / 2.0, seg).translate([x, y, z0])


def cyl_y(x, z, y0, y1, d, seg=32):
    return Manifold.cylinder(y1 - y0, d / 2.0, d / 2.0, seg).rotate([-90, 0, 0]).translate([x, y0, z])


def cyl_x(y, z, x0, x1, d, seg=32):
    return Manifold.cylinder(x1 - x0, d / 2.0, d / 2.0, seg).rotate([0, 90, 0]).translate([x0, y, z])


def rounded_rect(lx, ly, r):
    """Outline centred on the origin, for .extrude(height)."""
    if r <= 0:
        return CrossSection.square([lx, ly], True)
    return CrossSection.square([lx - 2 * r, ly - 2 * r], True).offset(r, JoinType.Round, 2.0, 48)


def slab(lx, ly, r, z0, z1, cx=0.0, cy=0.0):
    return rounded_rect(lx, ly, r).extrude(z1 - z0).translate([cx, cy, z0])


def union(parts):
    return Manifold.batch_boolean(list(parts), OpType.Add)


def hull(points):
    return Manifold.hull_points([tuple(p) for p in points])


PHONE_CORNER = 12.0      # corner radius of a real phone seen from the front; typical, not measured


def phone_solid(spec, rounded=False):
    """Phone in its own axes: back face on x = 0, screen on x = +t, bottom edge on z = 0, centred on y.
    The camera bump sticks out of the back (toward -x) above bump_from."""
    w, h, t = spec["w"], spec["h"], spec["t"]
    body = rounded_rect(t, w, min(3.0, t / 2 - 0.5)).extrude(h).translate([t / 2, 0, 0])
    bump = box(-spec["bump"], 0.5, -w / 2 + 4, w / 2 - 4, spec["bump_from"], h - 4)
    if rounded:            # real corners: a small claw that catches a square corner can miss this one
        body = body ^ rounded_rect(w, h, PHONE_CORNER).extrude(t + 2).rotate([90, 0, 90]).translate([-1, 0, h / 2])
    return body + bump


def to_trimesh(m):
    mesh = m.to_mesh()
    return trimesh.Trimesh(vertices=np.asarray(mesh.vert_properties)[:, :3], faces=np.asarray(mesh.tri_verts), process=True)


def _bounds(m):
    b = m.bounding_box()
    return np.array(b[:3]), np.array(b[3:])


def _centroid(m):
    tm = to_trimesh(m)
    return np.asarray(tm.center_mass if tm.is_watertight else tm.centroid)


WR, WWID, AZ = 32.5, 31.5, 32.5          # a mecanum wheel: radius, width, axle height


def mecanum(x, y, hand):
    """Hub and ten rollers at 45 degrees, axle along y."""
    hub = cyl_y(0, 0, -WWID / 2, WWID / 2, 45, 48) - cyl_y(0, 0, WWID / 2 - 5, WWID / 2 + 1, 33, 40) - cyl_y(0, 0, -WWID / 2 - 1, -WWID / 2 + 5, 33, 40)
    hub += union([box(-1.6, 1.6, -WWID / 2 + 1.5, WWID / 2 - 1.5, -18, 18).rotate([0, a, 0]) for a in range(0, 180, 30)]) + cyl_y(0, 0, -WWID / 2 + 1, WWID / 2 - 1, 11, 24)
    L = 34.0
    pts = [(0, -L / 2)] + [(max(3.2, 7.0 - 3.6 * (2 * k / 12 - 1) ** 2), -L / 2 + L * k / 12) for k in range(13)] + [(0, L / 2)]
    roll = CrossSection([pts]).revolve(20).rotate([90, 0, 0]).rotate([0, 0, 45 * hand]).translate([0, 0, WR - 7.0])
    rolls = union([roll.rotate([0, 36 * k, 0]) for k in range(10)]) ^ cyl_y(0, 0, -WWID / 2, WWID / 2, 2 * WR, 72)
    return [m.translate([x, y, AZ]) for m in (hub, rolls)]
