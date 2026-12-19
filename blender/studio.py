"""Build the fully editable consultation set. Run from the project root with Blender Python."""

import bpy, sys, os, math, random, json
from pathlib import Path
from math import sin, cos, pi, radians, copysign, sqrt
from mathutils import Vector, Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
from office_materials import surface

root = Path(__file__).resolve().parents[1]
out = root / "artifacts/studio"
out.mkdir(exist_ok=True, parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
scene = bpy.context.scene
rng = random.Random(201209)
tau = pi * 2
V = Vector


def group(name):
    global coll
    coll = bpy.data.collections.new(name)
    scene.collection.children.link(coll)


def link(name, data, pos):
    o = bpy.data.objects.new(name, data)
    coll.objects.link(o)
    o.location = pos
    return o


def rgb(h):
    return tuple((v / 255) ** 2.2 for v in bytes.fromhex(h)) + (1,)


def mat(name, color, rough=0.48, emit=0, **kwargs):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.diffuse_color = rgb(color)
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = m.diffuse_color
    p.inputs["Roughness"].default_value = rough
    if kwargs:
        surface(m, rough, **kwargs)
    if emit:
        p.inputs["Emission Color"].default_value = m.diffuse_color
        p.inputs["Emission Strength"].default_value = emit
    return m


def wood(name, c, kind="oak", repeat=0.78):
    m = mat(
        name, c, 0.42, scan=kind + "_veneer_02", strength=0.67, repeat=repeat, coat=0.14, relief=0.00065
    )
    ramp = next(n.color_ramp for n in m.node_tree.nodes if n.type == "VALTORGB")
    ramp.elements[0].position = 0.13 if kind == "oak" else 0.035
    ramp.elements[1].position = 0.575 if kind == "oak" else 0.37
    return m


nut = wood("Oiled walnut", "704737", "walnut")
oak = wood("Tea oak", "b48157")
honey = wood("Radial oak", "b98d60", repeat=0.82)
dark = wood("Smoked ash", "50342a", "walnut")
wall = mat("Shell lime", "e4e2d6", 0.86, scan="plastered_wall", strength=0.19)
green = mat("Pine lacquer", "315652", 0.39, coat=0.17, strength=0.10)
cel = mat("Jade satin", "89a89b", 0.26, coat=0.4, strength=0.14)
ink = mat("Sumi", "203131", 0.48)
brass = mat("Patinated brass", "c48c49", 0.28, metal=0.81, strength=0.19, scale=460)
bronze = mat("Bronzed steel", "49382d", 0.32, metal=0.67, strength=0.14)
gold = mat("Gilt", "edc883", 0.26, metal=0.72, strength=0.1)
ivory = mat("Porcelain", "f7eacb", 0.22, coat=0.48, strength=0.09)
paper = mat("Cream laid", "f6ebd6", 0.87, scale=600, strength=0.09)
rust = mat("Persimmon", "c5613d", 0.53)
linen = mat("Washed flax", "d8c297", 0.82, scan="rough_linen", repeat=2.6, sheen=0.27)
shade = mat("Light through linen", "ffdfa3", 0.74, emit=2.8, scan="rough_linen", repeat=4)
led = mat("Cove diffuser", "ffe1b3", emit=1.85)


def cloth(name, c):
    return mat(name, c, 0.82, scan="wool_boucle", repeat=3.8, strength=0.4, sheen=0.28, relief=0.00065)


sage = cloth("Juniper", "5e7e71")
oat = cloth("Oat boucle", "dfcba8")
terra = cloth("Russet", "ad5131")
rug = cloth("Peacock weave", "406461")


def mesh(name, verts, faces, m, pos=(0, 0, 0), smooth=False):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    if m:
        data.materials.append(m)
    if smooth:
        data.polygons.foreach_set("use_smooth", [True] * len(faces))
    return link(name, data, pos)


def bevel(o, b, steps=3):
    if b:
        f = o.modifiers.new("Edge radius", "BEVEL")
        f.width = b
        f.segments = steps
        f.harden_normals = True
        o.modifiers.new("Weighted faces", "WEIGHTED_NORMAL")
    return o


def box(name, p, d, m, b=0.002, rot=(0, 0, 0)):
    v = [
        (x * d[0] * 0.5, y * d[1] * 0.5, z * d[2] * 0.5)
        for z in (-1, 1)
        for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))
    ]
    f = [(3, 2, 1, 0), (4, 5, 6, 7)] + [(i, (i + 1) % 4, (i + 1) % 4 + 4, i + 4) for i in range(4)]
    o = mesh(name, v, f, m, p)
    o.rotation_euler = rot
    return bevel(o, b)


def grid(name, n, k, fn, m, p=(0, 0, 0), wrap=False):
    v = [fn(i / n, j / k) for j in range(k + 1) for i in range(n + 1 - int(wrap))]
    row = n + 1 - int(wrap)
    f = [
        (a, b, b + row, a + row)
        for j in range(k)
        for i in range(n)
        for a, b in [(j * row + i, j * row + (i + 1) % row)]
    ]
    return mesh(name, v, f, m, p, True)


def lathe(name, p, profile, m, n=64):
    def point(t, s):
        r, z = profile[round(s * (len(profile) - 1))]
        return max(0.000001, r) * cos(tau * t), max(0.000001, r) * sin(tau * t), z

    return grid(name, n, len(profile) - 1, point, m, p, True)


def cyl(name, p, r, h, m, b=0.001, n=48, top=None):
    v = [
        (rad * cos(tau * i / n), rad * sin(tau * i / n), z)
        for rad, z in [(r, -h / 2), (r if top is None else top, h / 2)]
        for i in range(n)
    ]
    f = [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)] + [
        tuple(reversed(range(n))),
        tuple(range(n, 2 * n)),
    ]
    o = mesh(name, v, f, m, p)
    for i in range(n):
        o.data.polygons[i].use_smooth = True
    return bevel(o, b)


def rod(name, a, b, r, m, tip=None):
    delta = V(b) - V(a)
    o = cyl(name, (V(b) + V(a)) / 2, r, delta.length, m, 0, 16, tip)
    o.rotation_euler = delta.to_track_quat("Z", "Y").to_euler()
    return o


def wire(name, points, r, m, closed=False, soft=False):
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.resolution_u = 8
    curve.bevel_depth = r
    curve.bevel_resolution = 3
    curve.use_fill_caps = True
    sp = curve.splines.new("BEZIER" if soft else "POLY")
    arr = sp.bezier_points if soft else sp.points
    arr.add(len(points) - 1)
    for pt, p in zip(arr, points):
        if soft:
            pt.co = p
            pt.handle_left_type = pt.handle_right_type = "AUTO"
        else:
            pt.co = (*p, 1)
    sp.use_cyclic_u = closed
    curve.materials.append(m)
    return link(name, curve, (0, 0, 0))


def ring(name, p, r, t, m, n=96):
    o = wire(name, [(r * cos(tau * i / n), r * sin(tau * i / n), 0) for i in range(n)], t, m, True)
    o.location = p
    return o


def softbox(name, p, d, m, exp=0.32, rot=(0, 0, 0), trim=None):
    def power(x):
        return copysign(abs(x) ** exp, x)

    def point(t, s):
        th, ph = t * tau, (s - 0.5) * pi
        return (
            d[0] * 0.5 * power(cos(th) * cos(ph)),
            d[1] * 0.5 * power(sin(th) * cos(ph)),
            d[2] * 0.5 * power(sin(ph)),
        )

    o = grid(name, 64, 32, point, m, p, True)
    o.rotation_euler = rot
    if trim:
        a = wire(name + " | welt", [point(j / 128, 0.5) for j in range(128)], 0.0025, trim, True)
        a.location = p
        a.rotation_euler = rot
    return o


def area(name, pos, target, watts, c, w, h):
    data = bpy.data.lights.new(name, "AREA")
    data.shape = "RECTANGLE"
    data.size = w
    data.size_y = h
    data.color = rgb(c)[:3]
    data.energy = watts
    o = link(name, data, pos)
    o.rotation_euler = (V(target) - V(pos)).to_track_quat("-Z", "Y").to_euler()
    return o


def bank(start, center, angle):
    T = Matrix.Translation(center) @ Matrix.Rotation(angle, 4, "Z")
    for o in list(coll.objects)[start:]:
        o.matrix_world = T @ Matrix.LocRotScale(o.location, o.rotation_euler, o.scale)


def shell():
    group("01 · Envelope | 6600 × 6800")
    box("Subfloor", (0, -0.7, -0.064), (6.8, 7, 0.098), dark)
    boards = [
        wood("Quarter cut %d" % i, c, "oak", 0.65 + 0.04 * i)
        for i, c in enumerate(["987655", "967455", "9e7957", "917052", "9d7652"])
    ]
    for i in range(34):
        start = -3.3
        end = start + [0.85, 1.58, 0.39, 1.19][i % 4]
        while start < 3.3:
            end = min(end, 3.3)
            box(
                "Parquet | staggered",
                ((start + end) / 2, 2.6 - 0.2 * i, -0.0075),
                (end - start - 0.001, 0.199, 0.015),
                rng.choice(boards),
                0.0008,
            )
            start = end
            end += 1.68
    box("Ceiling", (0, -0.7, 3.24), (6.84, 7.04, 0.14), wall)
    for x, w in [(-2.18, 2.24), (2.365, 1.87)]:
        box("Reveal", (x, 2.79, 1.59), (w + 0.004, 0.18, 3.18), wall, 0)
    for z, h in [(0.34, 0.68), (2.975, 0.39)]:
        box("Lintel", (0.185, 2.79, z), (2.49, 0.18, h), wall)
    for x, w in [(-2.975, 0.65), (0.825, 4.95)]:
        box("Entrance return", (x, -4.18, 1.58), (w, 0.16, 3.18), wall)
    box("Entrance header", (-2.15, -4.18, 2.68), (1, 0.16, 1), wall)
    box("Door leaf", (-2.15, -4.131, 1.09), (0.994, 0.064, 2.174), oak, 0.009)
    for i in [-1, 1]:
        box("Door jamb", (-2.15 + 0.515 * i, -4.078, 1.1), (0.07, 0.065, 2.2), nut, 0.006)
        for z in (0.28, 1.12, 1.97):
            if i == -1:
                cyl("Hinge", (-2.634, -4.08, z), 0.012, 0.096, brass)
    box("Architrave", (-2.15, -4.078, 2.2), (1.10, 0.065, 0.08), nut, 0.005)
    box("Lock plate", (-1.756, -4.09, 1.02), (0.055, 0.027, 0.184), bronze, 0.01)
    rod("Handle rose", (-1.756, -4.098, 1.064), (-1.756, -4.016, 1.064), 0.017, brass)
    rod("Lever", (-1.756, -4.016, 1.064), (-1.89, -4.016, 1.064), 0.015, brass)
    box("Switch", (-1.42, -4.087, 1.22), (0.104, 0.026, 0.104), ivory, 0.006)
    box("Kick plate", (-2.15, -4.092, 0.134), (0.926, 0.009, 0.194), bronze, 0.004)
    for x, w in [(-2.94, 0.574), (0.826, 4.86)]:
        box("Skirting", (x, -4.074, 0.071), (w, 0.054, 0.142), nut)
        box("Skirting bead", (x, -4.04, 0.136), (w, 0.014, 0.009), brass)
    for k in range(4):
        x = 2.053 + 0.256 * k
        box("Wall peg mount", (x, -4.066, 1.609), (0.08, 0.057, 0.23), nut, 0.024)
        wire(
            "Coat hook",
            [(x, -4.032, 1.598), (x, -3.98, 1.58), (x, -3.931, 1.647)],
            0.009,
            brass,
            False,
            True,
        )
        softbox("Hook cap", (x, -3.931, 1.647), (0.036, 0.036, 0.036), oak, 0.94)
    for j in range(2):
        box("Rocker", (-1.443 + 0.046 * j, -4.071, 1.22), (0.043, 0.009, 0.078), paper, 0.003)
    for side in [-1, 1]:
        box("Plaster", (3.38 * side, -0.7, 1.585), (0.16, 6.88, 3.17), wall, 0)
        box("Panel", (3.28 * side, -0.7, 0.46), (0.04, 6.8, 0.92), green)
        for z, w, h, m in [
            (0.064, 0.09, 0.128, nut),
            (0.145, 0.068, 0.012, brass),
            (0.914, 0.085, 0.048, nut),
            (0.959, 0.057, 0.009, brass),
            (2.98, 0.08, 0.033, oak),
            (3.09, 0.28, 0.16, nut),
            (3.004, 0.24, 0.016, led),
        ]:
            box("Dado & crown", ((3.30 - w / 2) * side, -0.7, z), (w, 6.80, h), m)
        for j in range(10):
            for k in [-1, 1]:
                y = 2.36 - 0.68 * j
                box("Raised stile", (3.248 * side, y + 0.303 * k, 0.524), (0.024, 0.018, 0.61), green)
                box("Raised rail", (3.248 * side, y, 0.524 + 0.30 * k), (0.024, 0.61, 0.018), green)
    for y in [2.58, -3.98]:
        box("Timber cornice", (0, y, 3.09), (6.61, 0.24, 0.16), nut)
        box("Reveal strip", (0, y, 3.002), (6.05, 0.145, 0.012), led)
    for x in [-1.03, 1.4, -0.466, 0.836]:
        box("Glazing stile", (x, 2.764, 1.732), (0.048, 0.115, 2.09), nut, 0.004)
        box("Brass bead", (x, 2.701, 1.732), (0.009, 0.008, 2.09), brass)
    for z in [0.71, 2.29, 2.75]:
        box("Glazing rail", (0.185, 2.766, z), (2.49, 0.117, 0.052), nut)
    for x in [-0.439, 0.809]:
        box("Window latch", (x, 2.683, 1.42), (0.022, 0.04, 0.119), brass)
        rod("Espagnolette", (x, 2.652, 1.46), (x, 2.652, 1.364), 0.009, bronze)
    glass = mat("Optical window", "e2f5fa", 0.06)
    nd = glass.node_tree.nodes
    ls = glass.node_tree.links
    mix = nd.new("ShaderNodeMixShader")
    mix.inputs[0].default_value = 0.075
    ls.new(nd.new("ShaderNodeBsdfTransparent").outputs[0], mix.inputs[1])
    ls.new(nd.get("Principled BSDF").outputs[0], mix.inputs[2])
    ls.new(mix.outputs[0], nd.get("Material Output").inputs[0])
    box("Glass", (0.185, 2.828, 1.73), (2.49, 0.006, 2.1), glass, 0).visible_shadow = False
    box("Deep sill", (0.185, 2.612, 0.674), (2.68, 0.418, 0.062), oak, 0.012)
    box("Apron", (0.185, 2.678, 0.321), (2.53, 0.044, 0.642), green)
    for j in range(41):
        box("Fluting", (-1.015 + 0.06 * j, 2.64, 0.321), (0.026, 0.042, 0.64), green, 0.009)
    rod("Drapery rod", (-1.19, 2.457, 2.874), (1.56, 2.457, 2.874), 0.016, brass)
    for side in [-1, 1]:

        def fold(t, v):
            w = 0.36 + 0.098 * (1 - v) ** 3
            return (
                0.185 + side * (1.36 - t * w),
                2.466 + 0.049 * sin(12 * pi * t + 0.45 * v) + 0.009 * cos(22 * pi * t),
                0.715 + 2.125 * v + 0.008 * sin(t * 34) * (1 - v),
            )

        o = grid("Box pleated flax", 112, 42, fold, linen)
        o.modifiers.new("Woven thickness", "SOLIDIFY").thickness = 0.001
        for j in range(7):
            ring(
                "Curtain runner", (fold(j / 6, 1)[0], 2.457, 2.863), 0.033, 0.003, brass, 32
            ).rotation_euler.y = (pi / 2)
        for j in [0.015, 0.975]:
            wire("Turned hem", [fold(t / 144, j) for t in range(145)], 0.0025, linen)
    for i in range(12):
        o = box("Adjustable louvre", (0.185, 2.57, 2.749 - i * 0.044), (2.44, 0.073, 0.006), oak, 0.001)
        o.rotation_euler.x = -0.36
    for x in (-0.72, 0.185, 1.09):
        for y in (2.53, 2.61):
            rod("Blind cord", (x, y, 2.24), (x, y, 2.80), 0.0016, linen)
    for x in [-1.91, 1.91]:
        for y in [-2.84, -0.7, 1.68]:
            cyl("Recessed trim", (x, y, 3.163), 0.091, 0.014, bronze)
            cyl("Lens", (x, y, 3.155), 0.068, 0.008, shade)
    for x in [-0.35, 0.35]:
        rod("Pendant wire", (x, 0, 2.53), (x, 0, 3.17), 0.003, bronze)
    for z, r, m in [(2.54, 0.547, brass), (2.572, 0.546, led), (2.58, 0.545, brass)]:
        ring("Halo pendant", (0, 0, z), r, 0.016, m, 164)
    for x in [-0.35, 0.35]:
        rod("Bridge", (x, -0.42, 2.552), (x, 0.42, 2.552), 0.009, bronze)
        cyl("Canopy", (x, 0, 3.149), 0.047, 0.042, bronze)


def campus():
    group("02 · Campus | depth layers")
    m = mat("Hunnan | original campus", "ffffff")
    nodes = m.node_tree.nodes
    l = m.node_tree.links
    img = nodes.new("ShaderNodeTexImage")
    img.extension = "MIRROR"
    img.image = bpy.data.images.load(str(root / "src/assets/seminar/hunnan.png"))
    em = nodes.new("ShaderNodeEmission")
    em.inputs[1].default_value = 5.7
    l.new(img.outputs[0], em.inputs[0])
    l.new(em.outputs[0], nodes.get("Material Output").inputs[0])
    o = mesh(
        "Campus vista",
        [(x, y, z) for z in (-6.6, 10.4) for x, y in [(-24, -9), (-17, 24), (17, 24), (24, -9)]],
        [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6)],
        m,
    )
    uv = o.data.uv_layers.new()
    for loop in o.data.loops:
        i = loop.vertex_index
        uv.data[loop.index].uv = (i % 4 - 1, i // 4)
    o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
    for j, col in enumerate(["516e31", "99b94d", "b7c965", "618b47"]):
        m = mat("Canopy %d" % j, col, 0.65, emit=0.25)
        verts = []
        faces = []
        for i in range(570):
            x = rng.choice([-1, 1]) * rng.uniform(0.9, 4.7)
            y = rng.uniform(4.6, 7.2)
            z = rng.uniform(0.12, 2.33) + 0.6 * abs(x)
            if abs(x) < 1.59 and z < 2.76:
                continue
            a = rng.uniform(0, tau)
            u = V((cos(a), rng.uniform(-0.9, 0.9), sin(a))) * rng.uniform(0.055, 0.139)
            v = V((-sin(a), rng.uniform(-0.5, 0.5), cos(a))) * 0.044
            c = V((x, y, z))
            n = len(verts)
            verts.extend([c - u, c + v, c + u, c - v, c + V((0, -0.024, 0.018))])
            faces.extend([(n + k, n + (k + 1) % 4, n + 4) for k in range(4)])
        mesh("Foliage | parallax", verts, faces, m)


def library():
    import studio_library

    group("03 · Library | individual leaves")
    for ob in studio_library.build():
        for c in list(ob.users_collection):
            c.objects.unlink(ob)
        coll.objects.link(ob)
    for level in range(5):
        z = 1.02 + level * 0.388
        for x in (-2.684, -1.766):
            area("Under shelf", (x, 2.292, z), (x, 2.432, z - 0.20), 2.7, "ffcb88", 0.75, 0.026)


def meeting():
    group("04 · Roundtable | brass & oak")
    cyl("Woven rug", (0, 0, 0.005), 1.47, 0.010, rug, 0.004, 224)
    for i, r in enumerate([1.35, 1.366, 1.412, 1.46]):
        ring(
            "Bound edge",
            (0, 0, 0.0102),
            r,
            0.003 if i != 2 else 0.006,
            linen if i % 2 == 0 else sage,
            320,
        )
    for i in range(96):
        a = i * tau / 96
        wire(
            "Laurel stitch",
            [
                (r * cos(a + t), r * sin(a + t), 0.011)
                for r, t in [(1.375, -0.008), (1.399, 0), (1.375, 0.008)]
            ],
            0.0014,
            linen,
        )
    lathe(
        "Cast pedestal",
        (0, 0, 0.01),
        [
            (0, 0),
            (0.377, 0),
            (0.384, 0.005),
            (0.384, 0.019),
            (0.379, 0.024),
            (0.257, 0.045),
            (0.23, 0.048),
            (0.217, 0.061),
            (0.212, 0.082),
            (0.13, 0.646),
            (0.137, 0.685),
            (0.157, 0.703),
            (0.32, 0.713),
            (0.32, 0.733),
            (0, 0.733),
        ],
        bronze,
        144,
    )
    for r, z in [(0.383, 0.032), (0.211, 0.109), (0.138, 0.674), (0.32, 0.739)]:
        ring("Ferrule", (0, 0, z), r, 0.004, brass, 168)
    for i in range(48):
        a = i * tau / 48
        rod(
            "Flute",
            (0.207 * cos(a), 0.207 * sin(a), 0.115),
            (0.13 * cos(a), 0.13 * sin(a), 0.659),
            0.005,
            bronze,
        )
    cyl("Table | 1480 × 38", (0, 0, 0.764), 0.73, 0.038, honey, 0.005, 256, 0.74)
    for r, z, w, m in [
        (0.736, 0.765, 0.0025, brass),
        (0.714, 0.783, 0.0013, nut),
        (0.184, 0.783, 0.0022, gold),
    ]:
        ring("Marquetry", (0, 0, z), r, w, m, 288)
    cyl("Stone medallion", (0, 0, 0.7834), 0.182, 0.001, rug, 0, 132)
    for i in range(8):
        a = pi * i / 4
        mesh(
            "Compass inlay",
            [
                (r * cos(a + t), r * sin(a + t), 0.7841)
                for r, t in [
                    (0, 0),
                    (0.047, -pi / 8),
                    (0.161 if i % 2 == 0 else 0.095, 0),
                    (0.047, pi / 8),
                ]
            ],
            [(0, 1, 2, 3)],
            brass if i % 2 == 0 else sage,
        )
    cyl("Cable port", (0.204, -0.198, 0.785), 0.049, 0.004, brass)
    cyl("Grommet", (0.204, -0.198, 0.787), 0.04, 0.003, bronze)
    for i in range(4):
        box("Brush", (0.204 + (i - 1.5) * 0.009, -0.198, 0.7886), (0.003, 0.049, 0.0006), ink, 0.0002)
    for i in range(4):
        group("05.%d · Bent ash chair" % (i + 1))
        # Local +Y points away from the table.
        a = (i + 0.5) * pi / 2
        for x in [-1, 1]:
            for y in [-1, 1]:
                rod(
                    "Splayed leg",
                    (0.225 * x, 0.225 * y, 0.018),
                    (0.172 * x, 0.161 * y, 0.447),
                    0.015,
                    nut,
                    0.026,
                )
                rod(
                    "Brass sock",
                    (0.225 * x, 0.225 * y, 0.010),
                    (0.221 * x, 0.22 * y, 0.05),
                    0.016,
                    brass,
                    0.017,
                )
            wire(
                "Continuous upright",
                [(0.173 * x, 0.16, 0.37), (0.175 * x, 0.17, 0.56), (0.188 * x, 0.158, 0.747)],
                0.022,
                nut,
                False,
                True,
            )
            rod("Elbow strut", (0.215 * x, -0.117, 0.411), (0.235 * x, -0.076, 0.674), 0.017, nut, 0.021)
        softbox("Seat frame", (0, 0, 0.421), (0.528, 0.485, 0.068), nut, 0.48)
        softbox(
            "Upholstery",
            (0, -0.006, 0.468),
            (0.508, 0.453, 0.088),
            oat if i % 2 == 0 else sage,
            0.53,
            trim=linen,
        )

        def sweep(t, s):
            th = (t - 0.5) * 3.84
            width = 0.251 + 0.023 * cos(tau * s)
            return (
                width * sin(th),
                width * cos(th),
                0.704 + 0.078 * cos(th) + (0.038 + 0.038 * cos(th)) * sin(tau * s),
            )

        rail = grid("Steam bent back", 128, 24, sweep, nut)
        for side in [-1, 1]:
            x, y, z = sweep((side + 1) / 2, 0.25)
            softbox(
                "End grain",
                (0.251 * sin(side * 1.92), 0.251 * cos(1.92), 0.677),
                (0.048, 0.034, 0.053),
                nut,
                0.82,
            )
            rod("Dowel", (0.22 * side, 0.177, 0.72), (0.205 * side, 0.158, 0.72), 0.009, brass)
        for s in [0.07, 0.44]:
            wire("Laminated edge", [sweep(k / 110, s) for k in range(111)], 0.0014, oak)
        bank(0, (-1.015 * sin(a), 1.015 * cos(a), 0), a)


def vessel(pos, r, h, m, handle=False):
    z = pos[2]
    prof = [
        (0, 0),
        (0.68, 0),
        (0.72, 0.024),
        (0.72, 0.06),
        (0.89, 0.095),
        (0.96, 0.18),
        (1, 0.84),
        (1, 0.97),
        (0.98, 1),
        (0.93, 1),
        (0.91, 0.978),
        (0.898, 0.25),
        (0.872, 0.19),
        (0.73, 0.147),
        (0.44, 0.139),
        (0, 0.139),
    ]
    lathe("Wheel thrown cup", pos, [(x * r, y * h) for x, y in prof], m, 72)
    ring("Glazed lip", (pos[0], pos[1], z + h), 0.955 * r, 0.001, brass, 72)
    if handle:
        wire(
            "Pulled handle",
            [
                (pos[0] + r * x, pos[1], z + h * v)
                for x, v in [(0.94, 0.79), (1.48, 0.81), (1.58, 0.53), (1.37, 0.336), (0.91, 0.217)]
            ],
            0.0048,
            m,
            False,
            True,
        )


def desktop():
    group("06 · Writing | personal effects")
    for i in range(4):
        a = pi / 4 + i * pi / 2
        start = len(coll.objects)
        cyl("Cork coaster", (0.209, -0.475, 0.7855), 0.057, 0.005, nut)
        ring("Cork rim", (0.209, -0.475, 0.788), 0.053, 0.0014, oak)
        vessel((0.209, -0.475, 0.788), 0.041, 0.087, [cel, ivory, ivory, cel][i], True)
        cyl("Tea", (0.209, -0.475, 0.849), 0.0369, 0.003, mat("Oolong", "723215", 0.12))
        if i != 2:
            book = [green, nut, ink, terra][i]
            box("Writing pad", (-0.035, -0.51, 0.7845), (0.252, 0.184, 0.003), book, 0.001)
            from studio_library import _block

            verts = []
            faces = []
            for j in range(76):
                _block(
                    verts,
                    faces,
                    -0.157,
                    -0.599,
                    0.786 + j * 0.000134,
                    0.245 + rng.uniform(-0.0003, 0.0003),
                    0.177,
                    0.000131,
                )
            stack = mesh("76 individual sheets", verts, faces, paper)
            stack["pad_sheets"] = 76
            for j in range(11):
                o = ring("Twin loop", (-0.155, -0.589 + j * 0.0156, 0.792), 0.009, 0.001, bronze, 28)
                o.rotation_euler.x = pi / 2
            for j in range(17):
                box("Ruling", (-0.033, -0.59 + j * 0.009, 0.79620), (0.224, 0.00026, 0.00003), sage, 0)
            box("Margin", (-0.121, -0.513, 0.79621), (0.00038, 0.163, 0.00002), rust, 0)
            for j in range(3 + i):
                y = -0.465 - j * 0.009
                wire(
                    "Ink on paper",
                    [
                        (
                            -0.112 + k * 0.0012,
                            y + 0.001 * sin(2 * k) + 0.0014 * sin(k * 0.39) + 0.0006 * rng.random(),
                            0.79626,
                        )
                        for k in range(49 + j * 8)
                    ],
                    0.00019,
                    ink,
                )
            for x, w, r, m in [
                (-0.057, 0.0132, 0.004, brass),
                (-0.011, 0.0792, 0.005, book),
                (0.031, 0.0063, 0.0052, brass),
                (0.055, 0.0422, 0.0054, book),
                (0.077, 0.003, 0.005, brass),
            ]:
                rod(
                    "Rollerball",
                    (x - w * 0.5, -0.55 + (x - w * 0.5) * 0.38, 0.802),
                    (x + w * 0.5, -0.55 + (x + w * 0.5) * 0.38, 0.802),
                    r,
                    m,
                )
            rod("Pen clip", (0.076, -0.52, 0.807), (0.042, -0.533, 0.809), 0.001, brass)
        bank(start, (0, 0, 0), a)
    box("Slotted tissue case", (0.014, 0.268, 0.827), (0.192, 0.101, 0.087), oak, 0.009)
    box("Lid", (0.014, 0.268, 0.871), (0.193, 0.102, 0.008), nut, 0.003)
    softbox("Slot", (0.014, 0.268, 0.875), (0.124, 0.028, 0.004), ink, 0.64)

    def tissue(t, s):
        return (
            0.014 + (0.09 + s * 0.048) * (t - 0.5),
            0.268 + 0.014 * sin(t * 16 + s) * (0.72 + s) + s * s * 0.024,
            0.874 + s * (0.069 + 0.012 * sin(6 * t) + 0.011 * cos(t * 14)),
        )

    grid("Folded tissue", 48, 18, tissue, paper)


loam = mat("Soil", "412c1a", 0.9, strength=0.89, relief=0.003)
leaves = [
    mat("Leaf %02d" % i, c, 0.46, leaf=True, coat=0.08, strength=0.66, relief=0.00044)
    for i, c in enumerate(["224831", "497447", "739847", "849d52", "355e32"])
]


def plant(x, y, z, size, count=29):
    def at(a, r, h):
        return (x + size * r * cos(a), y + size * r * sin(a), z + size * h)

    lathe(
        "Planter",
        (x, y, z),
        [
            (r * size, h * size)
            for r, h in [
                (0, 0),
                (0.094, 0),
                (0.099, 0.009),
                (0.104, 0.033),
                (0.132, 0.14),
                (0.135, 0.214),
                (0.139, 0.223),
                (0.139, 0.231),
                (0.135, 0.234),
                (0.124, 0.234),
                (0.122, 0.199),
                (0.089, 0.015),
                (0, 0.015),
            ]
        ],
        ivory,
    )
    for h, r in [(0.026, 0.103), (0.223, 0.139)]:
        ring("Slip line", (x, y, z + size * h), r * size, size * 0.0015, brass)
    cyl("Potting mix", (x, y, z + size * 0.211), size * 0.122, 0.013, loam)
    for i in range(count):
        a = i * 2.4 + rng.uniform(-0.33, 0.33)
        f = (i + 0.5) / count
        h = 0.22 + (0.67 - 0.30 * f) * rng.uniform(0.8, 1.12)
        reach = 0.07 + 0.22 * f
        r = 0.012 + 0.064 * f
        wire(
            "Petiole",
            [at(a, r * 0.36, 0.21), at(a, r, 0.32), at(a, r * 1.36, h * 0.86), at(a, r * 1.61, h)],
            size * 0.0029,
            leaves[1],
            False,
            True,
        )
        width = rng.uniform(0.037, 0.078)

        def blade(t, v):
            u = t * 2 - 1
            mid = (0.32 - 0.38 * f) * v + 0.084 * sin(pi * v)
            w = width * u * max(0.0005, sin(v * pi) ** 0.66) * (1 + 0.032 * sin(36 * v))
            pos = V(
                at(
                    a,
                    r * 1.61 + reach * v,
                    h + mid + abs(w) * 0.39 + 0.005 * u * sin(v * 14) + 0.019 * u * v,
                )
            )
            return pos + V((-sin(a) * w, cos(a) * w, 0)) * size

        o = grid("Folded blade", 10, 30, blade, leaves[rng.randrange(5)])
        uv = o.data.attributes.new("LeafUV", "FLOAT_VECTOR", "POINT")
        for j, p in enumerate(uv.data):
            p.vector = ((j % 11) / 5 - 1, (j // 11) / 30, 0)
        wire("Midrib", [blade(0.5, k / 20) for k in range(20)], size * 0.00078, leaves[2])


def art(x, y, z, w, h, side=0):
    start = len(coll.objects)
    box("Picture frame", (0, 0, 0), (w, 0.049, h), dark, 0.007)
    box("Slip", (0, -0.027, 0), (w - 0.036, 0.011, h - 0.036), brass)
    box("Mat board", (0, -0.036, 0), (w - 0.05, 0.009, h - 0.05), paper)
    W, H = w * 0.81, h * 0.8
    box("Wash", (0, -0.042, 0), (W, 0.005, H), linen)
    for j, m in enumerate([rust, gold]):
        o = cyl(
            "Low sun",
            (0.136 * W, -0.047 - j * 0.004, 0.184 * H),
            0.113 * min(W, H) if j == 0 else 0.105 * min(W, H),
            0.005,
            m,
            0.0009,
            128,
        )
        o.rotation_euler.x = pi / 2
    for j, m in enumerate([oat, cel, sage, green, nut, ink]):
        v = []
        f = []
        for k in range(221):
            t = k / 220
            u = (t - 0.5) * W
            ridge = (
                0.176
                - j * 0.10
                + 0.09 * cos(t * 5 + j * 1.7)
                + 0.055 * sin(t * 9 + j * 2)
                + 0.016 * cos(t * 31 + j)
                + 0.007 * sin(t * 88)
                + rng.uniform(-0.005, 0.005)
            )
            v.extend([(u, -0.054 - 0.004 * j, H * val) for val in (-0.5, max(-0.499, ridge))])
            if k:
                f.append((k * 2 - 2, k * 2, k * 2 + 1, k * 2 - 1))
        mesh("Layered ridgeline", v, f, m)
        if j in [1, 4]:
            wire("Gilt ridge", v[1::2], 0.0013, brass)
    for j in range(6):
        xx, zz = W * (-0.306 + 0.039 * j), H * (0.29 + 0.04 * sin(j))
        wire(
            "Swift",
            [
                (xx + W * t, -0.055, zz + H * v)
                for t, v in [(-0.017, 0.007), (-0.01, 0.007), (0, 0), (0.007, 0.009), (0.017, 0.012)]
            ],
            0.00165,
            ink,
            False,
            True,
        )
    bank(start, (x, y, z), side)


def cabinet(x, y, w, reverse=False):
    start = len(coll.objects)
    box("Recessed plinth", (0, 0.012, 0.052), (w - 0.13, 0.396, 0.104), dark, 0.008)
    box("Case", (0, 0, 0.45), (w - 0.04, 0.443, 0.703), nut, 0.005)
    box("Stone lip", (0, -0.016, 0.818), (w, 0.498, 0.046), oak, 0.009)
    box("Gilt apron", (0, -0.259, 0.807), (w - 0.022, 0.014, 0.005), brass)
    n = 4 if reverse else 3
    d = (w - 0.05) / n
    for j in range(n):
        xx = d * (j - (n - 1) / 2)
        box("Recessed cabinet door", (xx, -0.229, 0.373), (d - 0.007, 0.029, 0.521), green, 0.004)
        box("Drawer", (xx, -0.229, 0.717), (d - 0.007, 0.029, 0.143), nut, 0.004)
        for k in [-1, 1]:
            box("Rail", (xx, -0.246, 0.373 + k * 0.221), (d - 0.082, 0.013, 0.014), green)
            box("Stile", (xx + k * (d - 0.082) / 2, -0.246, 0.373), (0.014, 0.013, 0.456), green)
            rod(
                "Pull stud",
                (xx + k * 0.065, -0.24, 0.718),
                (xx + k * 0.065, -0.276, 0.718),
                0.006,
                brass,
            )
        rod("Drawer pull", (xx - 0.081, -0.276, 0.718), (xx + 0.081, -0.276, 0.718), 0.008, brass)
        rod("Door knob", (xx, -0.241, 0.545), (xx, -0.272, 0.545), 0.014, brass)
        if reverse:
            rod("Lock barrel", (xx, -0.246, 0.429), (xx, -0.253, 0.429), 0.017, brass)
            box("Key slot", (xx, -0.254, 0.429), (0.004, 0.002, 0.018), bronze)
    bank(start, (x, y, 0), pi if reverse else 0)


def lamp(x, y, z):
    for r, h, v, m in [
        (0.13, 0.025, 0.0125, nut),
        (0.102, 0.018, 0.033, brass),
        (0.055, 0.03, 0.054, bronze),
        (0.012, 0.474, 0.305, brass),
        (0.024, 0.055, 0.53, bronze),
    ]:
        cyl("Lamp base", (x, y, z + v), r, h, m, 0.003, 72)

    def pleat(t, s):
        a = tau * t
        r = 0.205 - 0.070 * s + 0.0042 * cos(72 * a)
        return x + r * cos(a), y + r * sin(a), z + 0.329 + 0.261 * s

    grid("Knife pleated silk", 432, 7, pleat, shade, wrap=True)
    for v, r in [(0.328, 0.205), (0.59, 0.137)]:
        ring("Piped shade", (x, y, z + v), r, 0.005, brass, 144)
    for a in (0, tau / 3, tau * 2 / 3):
        rod(
            "Spider",
            (x, y, z + 0.484),
            (x + 0.135 * cos(a), y + 0.135 * sin(a), z + 0.588),
            0.002,
            bronze,
        )
    wire(
        "Braided lead",
        [
            (x, y, z + 0.01),
            (x + 0.105, y + 0.106, z + 0.006),
            (x + 0.083, y + 0.244, z + 0.006),
            (x + 0.074, y + 0.273, z - 0.12),
        ],
        0.0025,
        dark,
        False,
        True,
    )
    area("Reading lamp", (x, y, z + 0.32), (x, y, z), 7, "ffbc69", 0.285, 0.285)
    area("Lamp bounce", (x, y, z + 0.595), (x, y + 0.3, z + 1), 6, "ffc784", 0.178, 0.178)


def tea():
    group("07 · Tea service")
    cabinet(2.40, 2.438, 1.5)
    art(2.344, 2.675, 1.962, 1.07, 0.945)
    lamp(2.795, 2.412, 0.841)
    box("Tea tray", (2.037, 2.378, 0.852), (0.505, 0.306, 0.022), nut, 0.011)
    for k in [-1, 1]:
        box("Tray rail", (2.037, 2.378 + k * 0.143, 0.872), (0.504, 0.019, 0.027), oak, 0.005)
        box("Tray end", (2.037 + k * 0.243, 2.378, 0.872), (0.018, 0.285, 0.027), oak, 0.005)
    for j in range(15):
        box("Bamboo slat", (1.82 + j * 0.031, 2.378, 0.866), (0.026, 0.257, 0.006), oak)
    for x in [1.9, 2.007]:
        vessel((x, 2.331, 0.869), 0.041, 0.062, ivory)
    lathe(
        "Tea pot",
        (2.128, 2.414, 0.869),
        [
            (0, 0),
            (0.053, 0),
            (0.061, 0.008),
            (0.088, 0.021),
            (0.097, 0.048),
            (0.099, 0.071),
            (0.091, 0.093),
            (0.069, 0.12),
            (0.058, 0.126),
            (0.055, 0.138),
            (0.045, 0.141),
            (0.045, 0.127),
        ],
        cel,
        96,
    )
    lathe(
        "Tea pot lid",
        (2.128, 2.414, 0.869),
        [
            (0, 0.136),
            (0.057, 0.14),
            (0.059, 0.145),
            (0.05, 0.15),
            (0.011, 0.157),
            (0.009, 0.168),
            (0.019, 0.172),
            (0.019, 0.178),
            (0, 0.181),
        ],
        cel,
    )
    wire(
        "Bamboo handle",
        [(2.128 + 0.086 * cos(pi * k / 36), 2.414, 0.952 + 0.16 * sin(pi * k / 36)) for k in range(37)],
        0.006,
        brass,
    )

    def spout(t, v):
        angle = t * tau
        a = math.atan2(0.086 - 0.011 * tau * cos(tau * v), 0.093)
        center = V((2.061 - 0.093 * v, 2.406 - 0.023 * v, 0.916 + 0.086 * v - 0.011 * sin(tau * v)))
        r = 0.026 - 0.017 * v + 0.008 * v**8
        return (
            center
            + (V((sin(a), 0, cos(a))) * sin(angle) + V((-0.023, 0.093, 0)).normalized() * cos(angle)) * r
        )

    nozzle = grid("Hollow spout", 48, 36, spout, cel, wrap=True)
    nozzle.modifiers.new("Porcelain wall", "SOLIDIFY").thickness = 0.0023
    wire("Spout lip", [spout(i / 48, 1) for i in range(48)], 0.0015, cel, True)
    for j in range(19):
        theta = 0.82 + j * 0.085
        ring(
            "Handle binding",
            (2.128 + 0.086 * cos(theta), 2.414, 0.952 + 0.16 * sin(theta)),
            0.0066,
            0.0011,
            nut,
            24,
        ).rotation_euler.y = math.atan2(-0.086 * sin(theta), 0.16 * cos(theta))
    plant(1.196, 2.076, 0, 1.38, 34)
    plant(-0.579, 2.548, 0.705, 0.61, 19)


def lounge():
    group("08 · Lounge | welted cushions")
    for i in (-1, 1):
        for j in (-1, 1):
            rod(
                "Settee foot",
                (2.862 + i * 0.289, -0.05 + j * 0.79, 0.003),
                (2.862 + i * 0.255, -0.05 + j * 0.758, 0.24),
                0.031,
                nut,
                0.044,
            )
    box("Settee frame", (2.862, -0.05, 0.231), (0.758, 1.786, 0.162), nut, 0.046)
    softbox("Settee back", (3.141, -0.05, 0.582), (0.194, 1.813, 0.759), sage, 0.34, (0, 0.066, 0), sage)
    for sign in [-1, 1]:
        y = -0.05 + sign * 0.395
        softbox("Down seat", (2.782, y, 0.396), (0.659, 0.782, 0.212), sage, 0.37, trim=linen)
        softbox(
            "Back cushion", (3.003, y, 0.724), (0.221, 0.784, 0.534), sage, 0.42, (0, 0.161, 0), sage
        )
        softbox(
            "Soft arm", (2.843, -0.05 + sign * 0.844, 0.486), (0.757, 0.148, 0.48), sage, 0.35, trim=sage
        )
        softbox(
            "Scatter cushion",
            (2.773, -0.05 + sign * 0.546, 0.701),
            (0.223, 0.414, 0.466),
            terra if sign < 0 else oat,
            0.55,
            (0.21 * sign, 0.28, 0.28 * sign),
            linen,
        )
    x, y = 2.80, 1.379
    cyl("Side table", (x, y, 0.56), 0.28, 0.039, oak, 0.01, 112)
    cyl("Stem", (x, y, 0.29), 0.047, 0.52, brass, 0.006, 64, 0.024)
    cyl("Foot", (x, y, 0.021), 0.211, 0.042, nut, 0.009, 96)
    lathe(
        "Celadon vase",
        (x, y, 0.58),
        [
            (0, 0),
            (0.062, 0),
            (0.067, 0.009),
            (0.088, 0.055),
            (0.086, 0.087),
            (0.071, 0.13),
            (0.04, 0.16),
            (0.033, 0.178),
            (0.028, 0.229),
            (0.035, 0.237),
            (0.034, 0.245),
            (0.029, 0.245),
            (0.022, 0.23),
            (0.024, 0.184),
        ],
        cel,
    )
    for i in range(7):
        a = i * 2.4
        pos = V((x + 0.17 * cos(a), y + 0.149 * sin(a), 1.03 + 0.18 * rng.random()))
        wire(
            "Sprig",
            [(x, y, 0.686), (x + 0.014 * cos(a), y + 0.014 * sin(a), 0.818), pos],
            0.002,
            dark,
            False,
            True,
        )
        for j in range(7):
            t = 0.29 + j * 0.116
            p = V((x + 0.014 * cos(a), y + 0.014 * sin(a), 0.818)).lerp(pos, t)
            theta = a + j * 2.4
            softbox(
                "Seed head",
                p + V((0.014 * cos(theta), 0.014 * sin(theta), 0.013)),
                (0.043, 0.026, 0.03),
                [terra, linen, oak][i % 3],
                0.85,
                (0, -0.77, theta),
            )
    plant(2.68, -1.535, 0, 1.44, 36)
    botanical()
    for y in [-1.15, 1.05]:
        box("Sconce plate", (3.264, y, 1.923), (0.056, 0.118, 0.441), nut, 0.007)
        cyl("Opal sconce", (3.168, y, 1.923), 0.071, 0.364, shade)
        for k in (-1, 1):
            cyl("Sconce ferrule", (3.168, y, 1.923 + 0.189 * k), 0.075, 0.017, brass)
            area(
                "Sconce",
                (3.168, y, 1.923 + 0.21 * k),
                (3.31, y, 1.923 + 0.53 * k),
                3.5,
                "ffd092",
                0.14,
                0.12,
            )


def entry():
    group("09 · Archive | campus workshop")
    cabinet(0.5, -3.831, 2.2, True)
    # Reuse the campus workshop models at display scale.
    bpy.ops.import_scene.gltf(
        filepath=str(root / "public/models/rodin-studio.glb"), import_shading="NORMALS"
    )
    for ob in list(bpy.context.selected_objects):
        if ob.name not in ["Biplane", "Camera"]:
            bpy.data.objects.remove(ob, do_unlink=True)
            continue
        for c in list(ob.users_collection):
            c.objects.unlink(ob)
        coll.objects.link(ob)
        ob.scale *= 0.398 if ob.name == "Biplane" else 0.435
        ob.rotation_euler.z += pi
        ob.location = (0.866 if ob.name == "Biplane" else 0.126, -3.816, 0.87)
        bpy.context.view_layer.update()
        ob.location.z += 0.872 - min((ob.matrix_world @ V(v)).z for v in ob.bound_box)
        box("Museum plinth", (*ob.location[:2], 0.856), (0.456, 0.376, 0.03), nut, 0.006)
        box("Exhibit plate", (ob.location.x, -3.626, 0.856), (0.115, 0.004, 0.02), brass)
    plant(1.35, -3.825, 0.841, 0.61, 22)
    lamp(-0.32, -3.84, 0.841)
    for j in range(19):
        box("Acoustic slat", (-0.57 + j * 0.119, -4.06, 1.842), (0.061, 0.08, 1.96), oak, 0.013)
    for r, h, depth, m in [
        (0.341, 0.072, -3.971, nut),
        (0.316, 0.021, -3.927, brass),
        (0.297, 0.015, -3.915, paper),
    ]:
        o = cyl("Silent clock", (0.5, depth, 1.877), r, h, m, 0.003, 144)
        o.rotation_euler.x = pi / 2
    for j in range(60):
        a = j * pi / 30
        box(
            "Minute index",
            (0.5 + 0.26 * sin(a), -3.902, 1.877 + 0.26 * cos(a)),
            (0.012 if j % 5 == 0 else 0.004, 0.008, 0.038 if j % 5 == 0 else 0.012),
            bronze,
            0.001,
            (0, a, 0),
        )
    for a, length, y in [(-0.972, 0.166, -3.894), (1.277, 0.233, -3.881)]:
        rod(
            "Hand",
            (0.5, y, 1.877),
            (0.5 + length * sin(a), y, 1.877 + length * cos(a)),
            0.011,
            ink,
            0.006,
        )
    rod("Axis", (0.5, -3.9, 1.877), (0.5, -3.866, 1.877), 0.019, brass)
    for i in range(5):
        y = 0.982 - i * 0.474
        softbox(
            "Acoustic felt",
            (-3.24, y, 1.935),
            (0.092, 0.431, 1.395),
            [oat, sage, linen, sage, oat][i],
            0.16,
        )
        for j in range(9):
            zz = 1.925 + 0.194 * sin((i * 9 + j) * 0.31) + 0.071 * sin(j * 0.32)
            rod(
                "Waveform",
                (-3.187, y + 0.044 * (4 - j), zz - 0.112),
                (-3.187, y + 0.044 * (4 - j), zz + 0.112),
                0.006,
                brass,
            )
    for i in range(4):
        box(
            "Enamel sign" if not i else "Enamel border",
            (-2.15, -4.083 + i * 0.005, 1.472),
            (0.334 - i * 0.013, 0.005, 0.117 - i * 0.012),
            [nut, green, brass, green][i],
        )
    font = bpy.data.curves.new("Enamel lettering", "FONT")
    font.align_x = font.align_y = "CENTER"
    font.body = "C  /  207"
    font.size = 0.047
    font.extrude = 0.001
    font.materials.append(gold)
    sign = link("Consultation suite", font, (-2.15, -4.061, 1.472))
    sign.rotation_euler = (pi / 2, 0, pi)


def interior():
    tea()
    lounge()
    entry()


def botanical():
    start = len(coll.objects)
    for j, m in enumerate([green, paper, green]):
        x = (j - 1) * 0.536
        box("Herbarium frame", (x, 0, 0), (0.49, 0.051, 0.986), nut, 0.006)
        box("Brass slip", (x, -0.028, 0), (0.462, 0.014, 0.958), brass)
        box("Pressed linen", (x, -0.038, 0), (0.447, 0.014, 0.943), m)
        flip = 1 if j != 1 else -1
        y = -0.056

        def stem(t):
            return V((x + flip * (0.022 * sin(7 * t) + 0.076 * t - 0.041), y, -0.342 + 0.66 * t))

        wire("Twig", [stem(k / 40) for k in range(41)], 0.003, brass)
        for k in range(13):
            a = k / 16 + 0.096
            side = 1 if k % 2 else -1
            origin = stem(a)
            length = (0.111 + 0.036 * sin(k * 4)) * (1.20 - a * 0.34)
            rise = 0.15 - 0.04 * cos(k * 1.55)

            def leaf(t, s):
                u = 2 * t - 1
                width = sin(pi * s) ** 0.86 * 0.039 * u
                return origin + V(
                    (
                        side * (length * s + width * 0.72),
                        -0.02 * sin(s * pi) + abs(width) * 0.29,
                        rise * s - width * 0.41 + 0.013 * sin(pi * s),
                    )
                )

            grid("Botanical study", 10, 28, leaf, [cel, brass, sage, oak, linen][(k + j) % 5])
            wire("Brass vein", [leaf(0.5, i / 28) for i in range(28)], 0.0015, brass)
    bank(start, (3.269, -0.05, 1.94), -pi / 2)


def field_guide():
    """Sewn sketchbook. Each sheet is a capped bent strip with four long edges."""
    group("06.1 · Campus field guide | 96 leaves")
    count = 48
    pitch = 0.000139
    verts = []
    faces = []
    indices = []
    stock = [
        mat("Guide stock %d" % i, c, 0.87, scale=690, strength=0.08)
        for i, c in enumerate(("e8d5af", "f3e5c5", "e2cda6", "f4e7cd"))
    ]

    def height(x, f):
        u = min(1, abs(x) / 0.132)
        bend = 0.012 * math.exp(-u * 4.54) * max(0, sin(pi * u * 2.3)) + 0.0015 * (1 - u) ** 2
        return 0.78645 + pitch * f + bend * f / count

    for side in (-1, 1):
        box("Hand bound cloth", (side * 0.069, 0, 0.78475), (0.137, 0.205, 0.0034), green, 0.0016)
        for i in range(count):
            length = 0.131 + 0.000034 * i + rng.uniform(-0.00020, 0.00020)
            depth = 0.097 + rng.uniform(-0.00017, 0.00017)
            start = len(verts)
            for j in range(33):
                x = (0.00064 + (0.131 * j / 32 if j < 32 else length)) * side
                z = height(x, i)
                verts.extend(
                    [(x, -depth, z), (x, depth, z), (x, depth, z + 0.000136), (x, -depth, z + 0.000136)]
                )
            faces.extend(
                [
                    (start + 3, start + 2, start + 1, start),
                    (start + 128, start + 129, start + 130, start + 131),
                ]
            )
            for j in range(32):
                a = start + j * 4
                for k in range(4):
                    b = (k + 1) % 4
                    faces.append((a + k, a + b, a + b + 4, a + k + 4))
            if side < 0:
                faces[-130:] = [tuple(reversed(f)) for f in faces[-130:]]
            indices.extend([3 if i == 47 else rng.randrange(4)] * 130)
    o = mesh("Field guide | sewn leaves", verts, faces, stock[0])
    for m in stock[1:]:
        o.data.materials.append(m)
    o.data.polygons.foreach_set("material_index", indices)
    o["guide_sheets"] = 2 * count
    for j in range(9):
        y = -0.085 + j * 0.021
        wire("Saddle stitch", [(-0.003, y, 0.7964), (0, y, 0.7956), (0.003, y, 0.7964)], 0.00037, linen)
    for s in (-1, 1):
        rod("Headband", (-0.009, s * 0.098, 0.790), (0.009, s * 0.098, 0.790), 0.003, rust)

    def page(x, y):
        return x, y, height(x, 47) + 0.000233

    def line(pts, m=ink, r=0.00012):
        wire("Printed line", [page(x, y) for x, y in pts], r, m)

    # Raster-free page typography. Keep glyph outlines only, no system font file in the blend.
    font_path = Path(os.getenv("GUIDE_FONT", "C:/Windows/Fonts/simfang.ttf"))
    font = bpy.data.fonts.load(str(font_path)) if font_path.exists() else None

    def type_line(x, y, size, chars, alt, m=ink):
        c = bpy.data.curves.new("Book type", "FONT")
        if font:
            c.font = font
        c.body = chars if font else alt
        c.size = size
        c.space_character = 1.09
        c.resolution_u = 4
        tmp = bpy.data.objects.new("Type", c)
        data = bpy.data.meshes.new_from_object(tmp)
        bpy.data.objects.remove(tmp)
        bpy.data.curves.remove(c)
        for v in data.vertices:
            v.co = page(x + v.co.x, y + v.co.y)
        data.materials.append(m)
        link("Ink | " + chars, data, (0, 0, 0))

    for s in [-1, 1]:
        line([(s * (0.014 + i * 0.001), 0.078) for i in range(106)], green, 0.00023)
        line([(s * (0.014 + i * 0.001), -0.079) for i in range(106)], green)
        type_line(0.062 * s, -0.089, 0.0045, "086" if s < 0 else "087", "86" if s < 0 else "87")
    type_line(-0.117, 0.083, 0.0056, "智晤圆桌    /    校园手记", "CAMPUS FIELD NOTES")
    type_line(0.016, 0.083, 0.0056, "观察与记录    /    03", "OBSERVATION    /   03")
    type_line(-0.116, 0.054, 0.012, "林间散步", "A WALK", green)
    type_line(-0.116, 0.041, 0.005, "GINKGO   /   03", "GINKGO   /   03", rust)
    type_line(0.016, 0.056, 0.008, "一片叶子的旅行", "A SINGLE LEAF", green)
    for i, (text, en) in enumerate(
        [
            ("从教学楼向西走，穿过一条小径。", "Walk west from the studio."),
            ("树冠隔开了午后的阳光。", "Sunlight filters through the trees."),
            ("找一片落叶，沿着叶脉慢慢看。", "Follow the veins of a fallen leaf."),
            ("它的形状让你想起了什么？", "What shape comes to mind?"),
        ]
    ):
        type_line(0.016, 0.038 - 0.009 * i, 0.00615, text, en)
    type_line(0.016, -0.013, 0.0055, "随手记", "NOTES", rust)
    for j in range(6):
        line([(0.016 + i * 0.001, -0.022 - 0.009 * j) for i in range(103)], sage)
    for i in range(54):
        theta = (i / 53 - 0.5) * 2.54
        length = (
            0.058
            + 0.003 * sin(theta * 14)
            + 0.0012 * cos(theta * 31)
            - 0.013 * math.exp(-abs(theta) * 13)
        )
        line(
            [
                (-0.067 + sin(theta) * length * t / 32, -0.038 + cos(theta) * length * t / 32)
                for t in range(33)
            ],
            green if i % 4 else rust,
            0.00022,
        )
    line(
        [(-0.067 - 0.018 * (i / 32) ** 1.7, -0.038 - 0.033 * i / 32) for i in range(33)], green, 0.00046
    )
    if font:
        bpy.data.fonts.remove(font)

    def ribbon(t, v):
        return (
            0.003 + 0.008 * t + 0.026 * v * v,
            -0.09 - 0.063 * v,
            0.796 - 0.0123 * (1 - math.exp(-5 * v)) + 0.00016 * t,
        )

    grid("Silk page marker", 5, 42, ribbon, rust)
    bank(0, (-0.347, 0.347, 0), pi * 1.25)
