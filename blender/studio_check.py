"""Read back a saved room, test physical paper components and write a scene inventory."""

import bpy
from pathlib import Path
from collections import Counter
import json, os, math
from mathutils import Vector

root = Path(__file__).resolve().parents[1]
studio = Path(os.getenv("BLEND", root / "artifacts/studio/studio.blend")).resolve()
bpy.ops.wm.open_mainfile(filepath=str(studio), load_ui=False)
sc = bpy.context.scene
dg = bpy.context.evaluated_depsgraph_get()
images = [im for im in bpy.data.images if im.source == "FILE" and im.users > 0]
assert images and all(i.packed_file for i in images), [im.name for im in images if not im.packed_file]


def inspect(o, n, vcount, fcount):
    me = o.data
    assert len(me.vertices) == vcount * n and len(me.polygons) == fcount * n, o.name
    # No shared vertices between leaves. Every edge has a reverse within its own leaf.
    for j in range(n):
        edges = Counter()
        for idx in range(j * fcount, (j + 1) * fcount):
            f = list(me.polygons[idx].vertices)
            assert all(a // vcount == j for a in f), o.name
            edges.update(zip(f, f[1:] + f[:1]))
        assert all(edges[a, b] == edges[b, a] == 1 for a, b in edges), o.name
        if vcount == 8:
            p = me.vertices[j * 8].co
            q = me.vertices[j * 8 + 6].co
            assert all(a > b for a, b in zip(q, p)), o.name
            if j:
                dim = 0 if o.get("sheet_count") else 2
                assert p[dim] > me.vertices[j * 8 - 2].co[dim], o.name
        else:
            for u in range(33):
                idx = j * vcount + 4 * u
                assert me.vertices[idx + 3].co.z > me.vertices[idx].co.z
                if j % 48:
                    assert me.vertices[idx].co.z > me.vertices[idx - vcount + 3].co.z


inventory = {}
books = []
pads = guide = 0
for coll in sc.collection.children:
    tris = 0
    for o in coll.objects:
        assert all(math.isfinite(v) for row in o.matrix_world for v in row), o.name
        if o.type in {"CURVE", "FONT", "MESH"}:
            obj = o.evaluated_get(dg)
            m = obj.to_mesh()
            tris += len(m.loop_triangles)
            assert m.materials and all(mat is not None for mat in m.materials), o.name
            obj.to_mesh_clear()
        if "sheet_count" in o:
            n = o["sheet_count"]
            inspect(o, n, 8, 6)
            books.append(n)
        if "pad_sheets" in o:
            n = o["pad_sheets"]
            inspect(o, n, 8, 6)
            pads += n
        if "guide_sheets" in o:
            n = o["guide_sheets"]
            inspect(o, n, 132, 130)
            guide += n
    inventory[coll.name] = {"objects": len(coll.objects), "triangles": tris}
assert len(books) == 126 and sum(books) == 22368 and pads == 228 and guide == 96
assert len([o for o in sc.objects if o.type == "CAMERA"]) == 10
assert sc.camera.name == "room" and all(o.name in sc.objects for o in bpy.data.objects)
assert len([o for o in sc.objects if o.name.startswith("Seat frame")]) == 4
for o in sc.objects:
    if o.name.startswith("Table | "):
        assert abs(max(v.co.x for v in o.data.vertices) - 0.74) < 1e-5
        assert 1.477 < o.dimensions.x <= 1.4801  # 5 mm edge router on tapered rim
    if o.name.startswith("Seat frame"):
        assert abs(math.hypot(o.location.x, o.location.y) - 1.015) < 1e-4
    if o.name.startswith("Brass sock"):
        assert abs(min((o.matrix_world @ Vector(v)).z for v in o.bound_box) - 0.010) < 0.003, o.name
stats = dict(
    blender=bpy.app.version_string,
    objects=len(sc.objects),
    triangles=sum(c["triangles"] for c in inventory.values()),
    cameras=[o.name for o in sc.objects if o.type == "CAMERA"],
    packed_images=len(images),
    books=len(books),
    book_leaves=sum(books),
    leaves_per_book=[min(books), max(books)],
    writing_pads=pads,
    field_guide=guide,
    total_leaves=sum(books) + pads + guide,
    collections=inventory,
)
print(json.dumps(stats, ensure_ascii=False))
(root / "deliverables/studio/inventory.json").write_text(
    json.dumps(stats, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
)
