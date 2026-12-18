"""Blender 5.3. Run from the project root with --python blender/campus_cast.py -- ZIP_DIRECTORY."""
from pathlib import Path
import sys
import zipfile

import bpy


SOURCES = {"0d6cdd": "student-f", "152fff": "teacher-f", "1a51d2": "student-m", "263ff6": "teacher-m"}
OUT = Path("public/models").resolve()
STAGING = Path("artifacts/seat").resolve()


def weld(obj):
    # UV boundaries come in as separate vertices. Join them before simplifying
    # to avoid visible pinholes in the hair and across the fabric.
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.remove_doubles(threshold=.00001)
    bpy.ops.object.mode_set(mode='OBJECT')
    obj.data.validate(verbose=True, clean_customdata=False)


def simplify(obj, count):
    bpy.context.view_layer.objects.active = obj
    modifier = obj.modifiers.new("Screen resolution", "DECIMATE")
    modifier.ratio = min(1., count / len(obj.data.loop_triangles))
    modifier.use_collapse_triangulate = True
    bpy.ops.object.modifier_move_to_index(modifier=modifier.name, index=0)
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    obj.data.validate(verbose=True, clean_customdata=False)


def surface(obj, name, color_size, normal_size=0):
    original = obj.data.materials[0]
    shader = next(n for n in original.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    source = shader.inputs["Base Color"].links
    color = (source[0].from_node.image if source else
             next(node.image for node in original.node_tree.nodes if node.type == "TEX_IMAGE"))
    normal = next((n for n in original.node_tree.nodes if n.type == 'NORMAL_MAP'), None)
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    principled = nodes.get("Principled BSDF")
    principled.inputs["Roughness"].default_value = .68
    principled.inputs["Specular IOR Level"].default_value = .24

    def tex(image, size, kind):
        if image.size[0] > size:
            image.scale(size, size)
        # Blender's importer keeps packed source bytes even after a resize.
        # Load the resized buffer separately so the exporter sees the new dimensions.
        space = image.colorspace_settings.name
        scratch = STAGING / (name + kind + str(size) + ".png")
        image.filepath_raw = str(scratch)
        image.file_format = "PNG"
        image.save()
        node = nodes.new("ShaderNodeTexImage")
        node.image = bpy.data.images.load(str(scratch), check_existing=False)
        node.image.colorspace_settings.name = space
        node.image.name = name + kind
        return node.outputs["Color"]

    links.new(tex(color, color_size, "_color"), principled.inputs["Base Color"])
    if normal and normal_size:
        image = normal.inputs["Color"].links[0].from_node.image
        nm = nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = .55
        links.new(tex(image, normal_size, "_normal"), nm.inputs["Color"])
        links.new(nm.outputs[0], principled.inputs["Normal"])
    obj.data.materials[0] = mat


def export(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(path), use_selection=True, export_format='GLB',
        export_image_format='JPEG', export_image_quality=89, export_jpeg_quality=89,
        export_skins=True, export_rest_position_armature=True,
        export_animations=False, export_influence_nb=4, export_all_influences=False,
        export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6,
        export_draco_position_quantization=14, export_draco_normal_quantization=11,
        export_draco_texcoord_quantization=13)
    print("EXPORTED", path.name, path.stat().st_size, flush=True)


def convert(key, folder):
    name = SOURCES[key]
    staging = STAGING / (key + ".glb")
    if folder:
        archive, = Path(folder).glob(key + "*.zip")
        STAGING.mkdir(exist_ok=True, parents=True)
        with zipfile.ZipFile(archive) as src:
            staging.write_bytes(src.read("base_basic_pbr.glb"))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    # Weld glTF's split UV seams before decimation to keep hair and cloth closed.
    bpy.ops.import_scene.gltf(filepath=str(staging), import_shading='NORMALS', merge_vertices=True)
    rig = next(o for o in bpy.context.scene.objects if o.type == "ARMATURE")
    body = next(o for o in rig.children if o.type == "MESH")
    rig.animation_data_clear()
    rig.data.pose_position = "REST"
    for bone in rig.pose.bones:
        bone.matrix_basis.identity()
    body.name = body.data.name = name
    weld(body)
    if name == "student-m":
        # This scan has eight detached fragments, each smaller than one mm.
        # Keep the connected body before decimation collapses them to double faces.
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_mode(type="VERT")
        bpy.ops.mesh.select_all(action="DESELECT")
        bpy.ops.object.mode_set(mode="OBJECT")
        max(body.data.vertices, key=lambda v: v.co.z).select = True
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_linked(delimit=set())
        bpy.ops.mesh.select_all(action="INVERT")
        bpy.ops.mesh.delete(type="VERT")
        bpy.ops.object.mode_set(mode="OBJECT")
        if len(body.data.vertices) < 499000:
            raise ValueError("Unexpected disconnected source mesh")
    rig.select_set(True)
    for detail, limit, pixels, normal in [("", 122000, 2048, 1024), ("mobile", 35000, 1024, 0)]:
        simplify(body, limit)
        surface(body, name, pixels, normal)
        print(name, detail, len(body.data.loop_triangles), flush=True)
        export(OUT / detail / (name + ".glb"))


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    for key in args[1:] or SOURCES:
        convert(key, args[0] if args and args[0] != "-" else None)
