"""North wall library. All positions are metres, front faces south (-Y)."""

from math import cos, sin, pi
from random import Random

import bpy
from mathutils import Euler, Vector


def _material(name, color, roughness=0.45, metal=0.0, grain=None, emission=0.0):
    m = bpy.data.materials.new("Library | " + name)
    m.use_nodes = True
    linear = tuple(((int(color[i : i + 2], 16) / 255 + 0.055) / 1.055) ** 2.4 for i in (0, 2, 4))
    m.diffuse_color = (*linear, 1.0)
    nodes, links = m.node_tree.nodes, m.node_tree.links
    p = nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = m.diffuse_color
    p.inputs["Roughness"].default_value = roughness
    p.inputs["Metallic"].default_value = metal
    if emission:
        p.inputs["Emission Color"].default_value = m.diffuse_color
        p.inputs["Emission Strength"].default_value = emission
    if grain:
        coord = nodes.new("ShaderNodeTexCoord")
        stretch = nodes.new("ShaderNodeVectorMath")
        stretch.operation = "MULTIPLY"
        stretch.inputs[1].default_value = grain
        links.new(coord.outputs["Object"], stretch.inputs[0])
        tex = nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = 1.0
        tex.inputs["Detail"].default_value = 4.0
        tex.inputs["Distortion"].default_value = 0.28
        links.new(stretch.outputs[0], tex.inputs[0])
        ramp = nodes.new("ShaderNodeValToRGB")
        cloth = grain[0] > 500
        for stop, factor, level in zip(
            ramp.color_ramp.elements, (0.7, 1.28) if cloth else (0.42, 1.65), (0.3, 0.73)
        ):
            stop.position = level
            stop.color = (*[v * factor for v in linear], 1.0)
        links.new(tex.outputs["Fac"], ramp.inputs[0])
        links.new(ramp.outputs[0], p.inputs["Base Color"])
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.24
        bump.inputs["Distance"].default_value = 0.00009 if cloth else 0.0003
        links.new(tex.outputs["Fac"], bump.inputs["Height"])
        links.new(bump.outputs[0], p.inputs["Normal"])
    return m


# Closed components, outward winding. Do not weld adjoining leaves.
_BOX = ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))


def _block(verts, faces, x, y, z, w, d, h):
    start = len(verts)
    verts.extend(
        (a, b, c) for c in (z, z + h) for a, b in ((x, y), (x + w, y), (x + w, y + d), (x, y + d))
    )
    faces.extend(tuple(start + i for i in f) for f in _BOX)


def build():
    rng = Random(574)
    pieces = []
    walnut = _material("Smoked walnut / stiles", "724935", 0.39, grain=(67, 55, 4))
    shelf = _material("Smoked walnut / rails", "80543b", 0.39, grain=(4, 62, 71))
    back = _material("Walnut backing", "4d3429", 0.53, grain=(76, 38, 4))
    teal = _material("Deep petrol lacquer", "194449", 0.32)
    trim = _material("Petrol moulding", "285456", 0.31)
    shadow = _material("Shadow gap", "161e20", 0.62)
    brass = _material("Satin brass", "ce9956", 0.29, 0.78)
    foil = _material("Champagne foil", "f5d697", 0.36, 0.44)
    lamp = _material("Warm opal glass", "ffbc74", 0.38, emission=5.0)
    stock = [_material("Stock " + c, c, 0.78) for c in ("e4d4b6", "f4ead2", "d6c7ac", "ebddc6")]
    bindings = [
        _material("Buckram " + c, c, 0.57, grain=(820, 890, 730))
        for c in (
            "32485a",
            "336363",
            "65403e",
            "af6b3d",
            "baa887",
            "424246",
            "4a5743",
            "6e3031",
            "874c39",
            "243238",
            "92775c",
            "788781",
        )
    ]

    def place(name, mesh, loc, rotation=(0.0, 0.0, 0.0)):
        ob = bpy.data.objects.new("Library | " + name, mesh)
        bpy.context.collection.objects.link(ob)
        ob.location = loc
        ob.rotation_euler = rotation
        pieces.append(ob)
        return ob

    def geom(name, verts, faces, material):
        mesh = bpy.data.meshes.new("Library | " + name)
        mesh.from_pydata(verts, [], faces)
        mesh.materials.append(material)
        mesh.update()
        return mesh

    # Small bevels are actual geometry so the cabinet can be joined or baked.
    import bmesh

    def box(name, x, y, z, w, d, h, material, radius=0.001):
        v, f = [], []
        _block(v, f, 0, 0, 0, w, d, h)
        mesh = geom(name, v, f, material)
        if radius:
            bm = bmesh.new()
            bm.from_mesh(mesh)
            bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(radius, min(w, d, h) * 0.42), segments=2)
            bm.to_mesh(mesh)
            bm.free()
        return place(name, mesh, (x, y, z))

    # Four inset panel doors over a recessed toe kick.
    box("Plinth", -3.115, 2.304, 0, 1.83, 0.368, 0.085, shadow)
    box("Lower case", -3.14, 2.25, 0.085, 1.88, 0.424, 0.551, teal, 0.005)
    box("Lower shadow line", -3.14, 2.235, 0.636, 1.88, 0.44, 0.009, shadow)
    box("Counter", -3.15, 2.195, 0.645, 1.9, 0.485, 0.035, shelf, 0.004)
    box("Counter inlay", -3.144, 2.194, 0.656, 1.888, 0.0012, 0.0025, brass, 0)
    for i in range(4):
        x = -3.135 + i * 0.468
        box("Lacquered door", x, 2.224, 0.093, 0.463, 0.026, 0.536, teal, 0.002)
        for dx in (0.025, 0.431):
            box("Raised stile", x + dx, 2.217, 0.12, 0.007, 0.007, 0.482, trim, 0.002)
        for z in (0.12, 0.595):
            box("Raised rail", x + 0.032, 2.217, z, 0.399, 0.007, 0.007, trim, 0.002)
        handle = x + (0.055 if i % 2 else 0.408)
        for z in (0.411, 0.535):
            box("Pull stud", handle - 0.006, 2.198, z, 0.012, 0.026, 0.012, brass, 0.002)
        box("Pull", handle - 0.005, 2.188, 0.396, 0.01, 0.012, 0.166, brass, 0.003)

    box("Back", -3.14, 2.648, 0.68, 1.88, 0.032, 1.91, back)
    for x in (-3.14, -2.268, -1.296):
        box("Upright", x, 2.258, 0.68, 0.036, 0.39, 1.91, walnut, 0.002)
        box("Brass stringing", x + 0.016, 2.257, 0.685, 0.004, 0.001, 1.9, brass, 0)
    box("Crown", -3.15, 2.231, 2.59, 1.90, 0.449, 0.04, shelf, 0.004)
    box("Crown inlay", -3.142, 2.23, 2.603, 1.884, 0.001, 0.003, brass, 0)
    levels = [0.68, 1.068, 1.456, 1.844, 2.232]
    for left, right in ((-3.104, -2.268), (-2.232, -1.296)):
        for top in levels[1:] + [2.619]:
            bottom = top - 0.029
            if top < 2.59:
                box("Shelf", left, 2.272, bottom, right - left, 0.376, 0.029, shelf, 0.002)
            box(
                "Light housing",
                left + 0.012,
                2.305,
                bottom - 0.009,
                right - left - 0.024,
                0.032,
                0.009,
                brass,
            )
            box(
                "Diffuser",
                left + 0.018,
                2.309,
                bottom - 0.011,
                right - left - 0.036,
                0.023,
                0.002,
                lamp,
                0,
            )

    # Blender's bundled typeface. Convert once per title and share the meshes.
    titles = (
        "FIELD NOTES",
        "PERSPECTIVE",
        "IDEAS",
        "FORM",
        "THE STUDIO",
        "ATLAS",
        "DESIGN",
        "LEARNING",
        "PRACTICE",
        "OBSERVATIONS",
        "LIGHT",
        "PATTERNS",
        "ESSAYS",
        "LOGIC",
        "RESEARCH",
        "SPACES",
        "COLOUR",
        "ARCHIVE",
        "METHOD",
    )
    letters = {}

    def typeset(title, ink):
        if (title, ink) not in letters:
            font = bpy.data.curves.new("Letterpress", "FONT")
            font.body = title
            font.size = 1.0
            font.space_character = 1.1
            font.align_x = "CENTER"
            font.align_y = "CENTER"
            font.resolution_u = 2
            temp = bpy.data.objects.new("Type", font)
            mesh = bpy.data.meshes.new_from_object(temp)
            mesh.name = "Spine | " + title
            mesh.materials.append(ink)
            bpy.data.objects.remove(temp)
            bpy.data.curves.remove(font)
            letters[title, ink] = mesh
        return letters[title, ink]

    def volume(origin, flat=False, series=None):
        # Origin at lower left of the spine or lower right for a flat book.
        count, depth, height, cover, title = series or (
            rng.randrange(112, 233, 8),
            rng.uniform(0.162, 0.228),
            rng.uniform(0.215, 0.313),
            rng.choice(bindings),
            rng.choice(titles),
        )
        pitch = 0.000145
        board = 0.0026
        width = count * pitch + 2 * board
        rotation = Euler((0, -pi / 2 if flat else 0, 0))
        origin = Vector(origin)
        ink = shadow if cover in (bindings[4], bindings[10], bindings[11]) else foil
        v, f = [], []
        for index in range(count):
            # Individual cut edges with a narrow gap between paper surfaces.
            _block(
                v,
                f,
                board + index * pitch,
                0.006,
                0.003 + rng.uniform(-0.00016, 0.00016),
                pitch * 0.966,
                depth - 0.009 + rng.uniform(-0.0004, 0.0004),
                height - 0.006 + rng.uniform(-0.00017, 0.00017),
            )
        pages = geom("Paper", v, f, stock[0])
        for paper in stock[1:]:
            pages.materials.append(paper)
        indices = [rng.randrange(len(stock)) for _ in range(count)]
        pages.polygons.foreach_set("material_index", [m for m in indices for _ in range(6)])
        block = place(title + " / leaves", pages, origin, rotation)
        block["sheet_count"] = count

        # A continuous curved spine profile with recessed board hinges.
        v, f = [], []
        for x in (0.0, width - board):
            _block(v, f, x, 0.006, 0, board, depth - 0.006, height)
        profile = [(width * i / 10, 0.0004 + 0.004 * (2 * i / 10 - 1) ** 2) for i in range(11)]
        profile.extend([(width, 0.006), (0.0, 0.006)])
        start, n = len(v), len(profile)
        v.extend((x, y, z) for z in (0.0, height) for x, y in profile)
        f.extend([tuple(range(start + n - 1, start - 1, -1)), tuple(range(start + n, start + 2 * n))])
        for i in range(n):
            j = (i + 1) % n
            f.append((start + i, start + j, start + j + n, start + i + n))
        # Foil bands follow the curved spine; a small foil stamp sits below the title.
        first_band = len(f)
        for z in (0.063, 0.086, 0.825, 0.93):
            start = len(v)
            v.extend((x, y - 0.00013, z * height + dz) for dz in (0.0, 0.00145) for x, y in profile[:11])
            f.extend((start + i, start + i + 1, start + i + 12, start + i + 11) for i in range(10))
        _block(v, f, width * 0.38, 0.00004, height * 0.151, width * 0.24, 0.00068, width * 0.24)
        binding = geom("Cased binding", v, f, cover)
        binding.materials.append(ink)
        binding.polygons.foreach_set("material_index", [0] * first_band + [1] * (len(f) - first_band))
        place(title + " / boards", binding, origin, rotation)
        label = place(
            title + " / foil",
            typeset(title, ink),
            origin + rotation.to_matrix() @ Vector((width * 0.5, 0.00021, height * 0.533)),
        )
        # Type baseline along the long axis of the spine, front normal -Y.
        label.rotation_euler = (
            rotation.to_matrix() @ Euler((pi / 2, pi / 2 if flat else -pi / 2, 0)).to_matrix()
        ).to_euler()
        scale = min(width * 0.53, height * 0.50 / (len(title) * 0.85))
        label.scale = (scale, scale, scale)
        return width if not flat else (width, height)

    def hoop(name, center, radius, gauge, turn, material):
        v, f = [], []
        for i in range(48):
            a = 2 * pi * i / 48
            for j in range(8):
                b = 2 * pi * j / 8
                r = radius + gauge * cos(b)
                v.append((r * cos(a), gauge * sin(b), r * sin(a)))
                k, q = i * 8, ((i + 1) % 48) * 8
                u = (j + 1) % 8
                f.append((k + j, k + u, q + u, q + j))
        mesh = geom(name, v, f, material)
        mesh.polygons.foreach_set("use_smooth", [True] * len(f))
        place(name, mesh, center, turn)

    def bookend(x, z, sign):
        box("Bookend foot", x + min(-0.002, 0.070 * sign), 2.36, z, 0.072, 0.145, 0.004, brass)
        box("Bookend back", x - 0.002, 2.36, z + 0.004, 0.004, 0.145, 0.155, brass)
        hoop("Bookend loop", (x + sign * 0.035, 2.427, z + 0.038), 0.031, 0.003, (0, 0, 0), brass)

    def row(x, z, number, series=None):
        for i in range(number):
            x += volume((x, rng.uniform(2.325, 2.366), z), series=series) + rng.uniform(0.0006, 0.002)
        return x

    def stack(x, z, number):
        for i in range(number):
            width, height = volume(
                (x + rng.uniform(-0.008, 0.008), 2.342 + rng.uniform(-0.009, 0.009), z), True
            )
            z += width

    def set_of_books(color, title):
        return (184, 0.197, 0.274, bindings[color], title)

    # Compose from left and right, leaving air above and between groups.
    for index, z in enumerate(levels):
        for bay, (left, right) in enumerate(((-3.104, -2.268), (-2.232, -1.296))):
            x = left + 0.014
            if (index, bay) in ((0, 0), (2, 1), (4, 1)):
                end = row(x, z, 9 if index != 4 else 7)
                bookend(end + 0.002, z, 1)
                stack(right - 0.026, z, 4 if index != 2 else 5)
            elif (index, bay) in ((1, 0), (3, 1)):
                stack(left + 0.344, z, 3)
                n = 9 if bay else 7
                start = right - 0.018 - n * 0.041
                bookend(start - 0.003, z, -1)
                row(start, z, n)
            elif (index, bay) == (1, 1):
                end = row(x, z, 8, set_of_books(1, "ARCHIVE"))
                bookend(end + 0.002, z, 1)
                # Open armillary study on a solid, stepped walnut base.
                cx = right - 0.265
                box("Study plinth", cx - 0.115, 2.355, z, 0.23, 0.195, 0.021, walnut, 0.003)
                box("Study reveal", cx - 0.102, 2.37, z + 0.021, 0.204, 0.165, 0.006, brass)
                box("Study stem", cx - 0.011, 2.441, z + 0.027, 0.022, 0.022, 0.049, brass)
                for r, angles, material in (
                    (0.13, (0.0, 0.28, 0.0), brass),
                    (0.117, (0.47, 0.0, 1.37), brass),
                    (0.107, (1.21, 0.34, 0.21), trim),
                    (0.079, (-0.58, 0.0, 0.22), brass),
                ):
                    hoop("Meridian", (cx, 2.452, z + 0.187), r, 0.004, angles, material)
                box("Polar axis", cx - 0.003, 2.449, z + 0.064, 0.006, 0.006, 0.251, brass)
            else:
                n = 8 if bay else 7
                suite = set_of_books((0, 2, 9, 7, 4)[index], titles[index + 4])
                end = row(x, z, n, suite if index % 2 else None)
                bookend(end + 0.002, z, 1)
                start = right - 0.018 - n * 0.041
                bookend(start - 0.003, z, -1)
                row(start, z, n, None if index % 2 else suite)
    return pieces
