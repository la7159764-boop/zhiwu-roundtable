"""Extract one physical shelf volume for the WebGL viewer, in local micrometres."""

from pathlib import Path
import bpy, json, os

root = Path(__file__).resolve().parents[1]
bpy.ops.wm.open_mainfile(
    filepath=str(Path(os.getenv("BLEND", root / "blender/studio.blend")).resolve()), load_ui=False
)
objects = bpy.context.scene.objects
book = next(
    o
    for o in objects
    if o.name.startswith("Library | ARCHIVE / leaves")
    and o.get("sheet_count") == 184
    and abs(o.location.z - 1.068) < 0.001
)
world_to_local = book.matrix_world.inverted()
palette = []
data = {"source": book.name, "sheets": book["sheet_count"], "parts": {}, "palette": palette}
for part in ("leaves", "boards", "foil"):
    o = objects[book.name.replace("leaves", part)]
    m = o.data
    coords = []
    for v in m.vertices:
        pos = world_to_local @ (o.matrix_world @ v.co)
        coords.extend(round(c * 1e6) for c in pos)
    faces = []
    for t in m.loop_triangles:
        c = list(m.materials[t.material_index].diffuse_color[:3])
        if c not in palette:
            palette.append(c)
        faces.extend([*t.vertices, palette.index(c)])
    data["parts"][part] = [coords, faces]
verts, faces = data["parts"]["leaves"]
assert len(verts) == 24 * data["sheets"] and len(faces) == 48 * data["sheets"]
data["sheetMicrons"] = verts[3] - verts[0]
assert data["sheetMicrons"] == 140
(root / "deliverables/studio/archive.js").write_text(
    "window.studioBook=" + json.dumps(data, separators=(",", ":")) + ";\n", encoding="utf8"
)
print(data["source"], data["sheets"], data["sheetMicrons"])
