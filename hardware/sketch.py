"""Draws solids as pictures, with MuJoCo."""
import math
import os
import mujoco
import numpy as np
from PIL import Image, ImageFont
import kit


def rgb(c):
    if isinstance(c, str):
        c = c.lstrip("#")
        return tuple(int(c[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    return tuple(c)


LOOK = {"now": "plain"}          # "cozy": a warm floor and afternoon light; a concept asks for it with LOOK = "cozy"


def _xml(scene, w, h, floor=True, flat=False):
    xml = _plain_xml(scene, w, h, floor, flat)
    if LOOK["now"] == "cozy" and not flat:
        for a, b in (('rgb1="0.86 0.85 0.83" rgb2="0.86 0.85 0.83"', 'rgb1="0.97 0.90 0.80" rgb2="0.97 0.90 0.80"'), ('haze="0.86 0.85 0.83 1"', 'haze="0.97 0.90 0.80 1"'),
                     ('name="floor" rgba="0.80 0.79 0.77 1"', 'name="floor" rgba="0.72 0.62 0.51 1"'), ('ambient="0.34 0.34 0.36"', 'ambient="0.44 0.41 0.38"'),
                     ('diffuse="0.58 0.56 0.53"', 'diffuse="0.66 0.58 0.47"'), ('diffuse="0.16 0.17 0.2"', 'diffuse="0.20 0.19 0.20"')):
            assert a in xml, a
            xml = xml.replace(a, b)
    return xml


def _plain_xml(scene, w, h, floor=True, flat=False):
    meshes, geoms = [], []
    for i, (s, col, glow) in enumerate(scene):
        me = s.to_mesh()
        v = np.asarray(me.vert_properties)[:, :3] / 100.0
        f = np.asarray(me.tri_verts)
        if len(f) < 4:
            continue
        col = (0.08, 0.08, 0.1) if flat else col
        meshes.append('<mesh name="m%d" inertia="shell" vertex="%s" face="%s"/><material name="c%d" rgba="%.3f %.3f %.3f 1" specular="%.2f" shininess="0.5" emission="%.2f"/>'
                      % (i, " ".join("%.5f" % q for q in v.ravel()), " ".join(map(str, f.ravel())), i, *col, 0.0 if flat else 0.25, 1.0 if glow else 0.0))
        geoms.append((i, '<geom type="mesh" mesh="m%d" material="c%d" contype="0" conaffinity="0"/>' % (i, i)))
    ground = '<geom name="floor" type="plane" size="200 200 1" material="floor" contype="0" conaffinity="0"/>' if floor else ""
    return """<mujoco><visual><global offwidth="%d" offheight="%d" fovy="18"/><quality shadowsize="8192" offsamples="8"/><map znear="0.02" zfar="60" shadowclip="1"/>
<headlight ambient="0.34 0.34 0.36" diffuse="0.16 0.16 0.16" specular="0 0 0"/><rgba haze="0.86 0.85 0.83 1"/></visual><statistic extent="4" center="0 0 0.7"/>
<asset><texture type="skybox" builtin="flat" rgb1="0.86 0.85 0.83" rgb2="0.86 0.85 0.83" width="64" height="64"/><material name="floor" rgba="0.80 0.79 0.77 1" specular="0" reflectance="0"/>%s</asset>
<worldbody><light directional="true" pos="2.8 -3.6 7.2" dir="-0.35 0.45 -0.9" diffuse="0.58 0.56 0.53" specular="0.3 0.3 0.3" castshadow="true"/>
<light directional="true" pos="-4.8 -4 4" dir="0.6 0.5 -0.5" diffuse="0.16 0.17 0.2" specular="0 0 0" castshadow="false"/>%s%s</worldbody></mujoco>""" % (
        w, h, "".join(meshes), ground, "".join(g for _, g in geoms))


def _studio_xml(scene, w, h):
    """White room. One lamp, which _studio moves about; many exposures added up make soft light and soft shadows."""
    xml = _plain_xml(scene, w, h)
    a, b = xml.index("<worldbody>") + len("<worldbody>"), xml.index("<geom ", xml.index("<worldbody>"))
    lamp = '<light directional="true" pos="0 0 9" dir="0 0 -1" ambient="0 0 0" diffuse="0.9 0.9 0.9" specular="0.22 0.22 0.22" castshadow="true"/>'
    xml = xml[:a] + lamp + xml[b:]
    for p, q in (('ambient="0.34 0.34 0.36" diffuse="0.16 0.16 0.16"', 'ambient="0.10 0.10 0.10" diffuse="0.05 0.05 0.05"'), ('shadowsize="8192"', 'shadowsize="4096"'),
                 ('name="floor" rgba="0.80 0.79 0.77 1"', 'name="floor" rgba="0.90 0.90 0.895 1"')):
        assert p in xml, p
        xml = xml.replace(p, q)
    return xml


def _lamps(n_sky, n_key, azim):
    """Directions toward the light and their weights: an even sky, and one large soft window beside the viewer."""
    out = []
    for i in range(n_sky):
        z = math.sqrt((i + 0.5) / n_sky) * 0.97 + 0.02
        a, q = i * 2.399963, math.sqrt(max(0.0, 1 - z * z))
        out.append((np.array([q * math.cos(a), q * math.sin(a), z]), 0.62 / n_sky / 0.72))
    k = math.radians(azim + 38)
    c = np.array([math.cos(k) * 0.62, math.sin(k) * 0.62, 0.78])
    u = np.cross(c, [0, 0, 1.0]); u /= np.linalg.norm(u)
    v = np.cross(u, c)
    for i in range(n_key):
        a, q = i * 2.399963, 0.30 * math.sqrt((i + 0.5) / n_key)
        e = c + u * q * math.cos(a) + v * q * math.sin(a)
        out.append((e / np.linalg.norm(e), 0.50 / n_key))
    return out


SAMPLES = {"sky": 44, "key": 20}


def _studio(m, d, cam, w, h, azim):
    r = mujoco.Renderer(m, h, w)
    acc = np.zeros((h, w, 3))
    for e, k in _lamps(SAMPLES["sky"], SAMPLES["key"], azim):
        m.light_pos[0], m.light_dir[0] = e * 9.0, -e
        mujoco.mj_forward(m, d)
        r.update_scene(d, cam)
        acc += k * r.render().astype(float)
    r.enable_segmentation_rendering()
    r.update_scene(d, cam)
    seg = r.render()
    r.close()
    floor_id = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, "floor")
    ground = seg[..., 0] == floor_id
    lit = np.percentile(acc[ground], 95) if ground.any() else 230.0
    sky = seg[..., 0] < 0
    edge = ground & np.roll(sky, 16, axis=0) & ~np.roll(sky, 6, axis=0)                       # floor just under the horizon: let it run into the wall
    if edge.sum() > 20:
        lit = np.median(acc[edge])
    acc *= 238.0 / lit                                            # expose for the paper
    acc[seg[..., 0] < 0] = 238.0
    acc = np.where(acc > 205, 205 + 50 * (1 - np.exp(-(acc - 205) / 50 * 1.0)), acc)      # roll off, never clip
    acc *= 243.0 / 229.0
    return Image.fromarray(np.clip(acc, 0, 255).astype(np.uint8))


def bounds(scene):
    b = [kit._bounds(s) for s, _, _ in scene]
    return np.min([q[0] for q in b], axis=0), np.max([q[1] for q in b], axis=0)


def render(scene, azim, elev, w, h, box_=None, margin=1.10, flat=False):
    """scene: [(solid, colour, glow)]. azim, elev: where the camera stands. box_: (lo, hi) to frame, default the scene."""
    studio = LOOK["now"] == "studio" and not flat
    m = mujoco.MjModel.from_xml_string(_studio_xml(scene, w, h) if studio else _xml(scene, w, h, floor=not flat, flat=flat))
    d = mujoco.MjData(m)
    mujoco.mj_forward(m, d)
    lo, hi = bounds(scene) if box_ is None else box_
    lo, hi = np.asarray(lo) / 100.0, np.asarray(hi) / 100.0
    mid = (lo + hi) / 2
    a, e = math.radians(azim), math.radians(elev)
    back = np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])
    right = np.array([-math.sin(a), math.cos(a), 0.0])
    up = np.cross(back, right)
    tan_v = math.tan(math.radians(9))
    corners = [np.array([x, y, z]) - mid for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    dist = max(max(abs(c @ up) / tan_v, abs(c @ right) / (tan_v * w / h)) * margin + c @ back for c in corners)
    cam = mujoco.MjvCamera()
    cam.lookat[:] = mid
    cam.distance, cam.azimuth, cam.elevation = dist, azim + 180.0, -elev
    if studio:
        return _studio(m, d, cam, w, h, azim)
    r = mujoco.Renderer(m, h, w)
    r.update_scene(d, cam)
    img = r.render().copy()
    r.close()
    return Image.fromarray(img)


def font(size):
    for f in ("/System/Library/Fonts/Helvetica.ttc", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()
