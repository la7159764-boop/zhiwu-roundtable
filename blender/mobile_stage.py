"""Render camera-ready seat layers, a tabletop and lighting variants for the phone stage.

Blender 5.3: blender -b --factory-startup --python-exit-code 1 -P blender/mobile_stage.py
Append -- <portrait keys...> to rebuild only certain seats or -- room for the set.
"""
from pathlib import Path
import sys
import math
import random

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'public' / 'stage'
OUT.mkdir(parents=True, exist_ok=True)


def palette(code):
    srgb = [v / 255 for v in bytes.fromhex(code)]
    return (*[v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4 for v in srgb], 1)


def material(name, tint, glow=0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = palette(tint)
    shader.inputs['Roughness'].default_value = .56
    if glow:
        shader.inputs['Emission Color'].default_value = palette(tint)
        shader.inputs['Emission Strength'].default_value = glow
    return mat


def box(name, loc, size, mat, radius=0):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    ob = bpy.context.object
    ob.name = name
    ob.dimensions = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    ob.data.materials.append(mat)
    if radius:
        bevel = ob.modifiers.new('Round edges', 'BEVEL')
        bevel.width = radius
        bevel.segments = 5
        bevel.harden_normals = True
    return ob


def render_settings(w, h):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.resolution_percentage = 100
    scene.cycles.samples = 18
    scene.cycles.max_bounces = 4
    scene.cycles.use_denoising = True
    scene.render.film_transparent = True
    settings = scene.render.image_settings
    settings.file_format = 'WEBP'
    settings.color_mode = 'RGBA'
    settings.quality = 90
    scene.view_settings.view_transform = 'Khronos PBR Neutral'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    if 'OPTIX' in [item[0] for item in prefs.get_device_types(bpy.context)]:
        prefs.compute_device_type = 'OPTIX'
        prefs.refresh_devices()
        if any(d.type == 'OPTIX' for d in prefs.devices):
            scene.cycles.device = 'GPU'
            for device in prefs.devices:
                device.use = device.type == 'OPTIX'
    return scene


def render(name):
    scene = bpy.context.scene
    scene.render.filepath = str(OUT / (name + '.webp'))
    bpy.ops.render.render(write_still=True)
    print('STAGE', name, flush=True)


def render_person(key):
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/'blender'/'portraits'/(key+'.blend')), load_ui=False)
    scene = render_settings(608, 480)
    rig = next(obj for obj in scene.objects if obj.type == 'ARMATURE')
    for obj in list(scene.objects):
        if obj.type == 'MESH' and obj.parent != rig:
            bpy.data.objects.remove(obj, do_unlink=True)
    chair = material('Leather', '354255')
    seat = box('Chair back', (0, .256, .835), (.51, .089, .425), chair, .044)
    seat.parent = rig
    # Orthographic views share a table line and a turn axis. No pose changes in the browser.
    scene.camera.data.ortho_scale = .855
    scene.camera.location = (0, -2.4, 1.1)
    scene.camera.rotation_euler = (math.pi/2, 0, 0)
    matte = bpy.data.materials.new('Desk mask')
    matte.use_nodes = True
    tree = matte.node_tree
    tree.links.new(tree.nodes.new('ShaderNodeHoldout').outputs[0], tree.nodes['Material Output'].inputs[0])
    mask = box('Desk height', (0, 0, .46), (2, 1.46, .636), matte)
    mask.visible_shadow = False
    for view, yaw in [('front', 0), ('left', -42), ('right', 42)]:
        rig.rotation_euler.z = math.radians(yaw)
        render(f'{key}-{view}')


def area(name, xyz, aim, watts, size, color):
    data = bpy.data.lights.new(name, 'AREA')
    data.energy, data.shape, data.size, data.color = watts, 'DISK', size, palette(color)[:3]
    light = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(light)
    light.location = xyz
    light.rotation_euler = (Vector(aim)-light.location).to_track_quat('-Z', 'Y').to_euler()
    return data


def set_camera(xyz, aim):
    bpy.ops.object.camera_add(location=xyz)
    cam = bpy.context.object
    bpy.context.scene.camera = cam
    cam.rotation_euler = (Vector(aim)-cam.location).to_track_quat('-Z', 'Y').to_euler()
    return cam.data


def render_desk():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = render_settings(1200, 440)
    scene.world = bpy.data.worlds.new('Soft studio')
    scene.world.color = (.48, .5, .54)
    cam = set_camera((0, -3.15, 1.65), (0, 0, .78))
    cam.type = 'ORTHO'
    cam.ortho_scale = 2.48
    area('Ceiling', (1.25, -.3, 2.89), (0, 0, .76), 68, 2.3, 'ffe9cd')
    area('Window', (-1.5, 1.32, 2.4), (0, 0, .76), 76, 2.2, 'eaf7ff')

    def disc(name, radius, z, height, mat, bevel=.006):
        bpy.ops.mesh.primitive_cylinder_add(vertices=196, radius=radius, depth=height, location=(0, 0, z))
        ob = bpy.context.object
        ob.name = name
        ob.data.materials.append(mat)
        edge = ob.modifiers.new('Edge', 'BEVEL')
        edge.width, edge.segments = bevel, 5
        return ob

    wood = material('Maple', 'daa36a')
    nodes = wood.node_tree.nodes
    link = wood.node_tree.links.new
    noise = nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 7
    noise.inputs['Detail'].default_value = 3
    grain = nodes.new('ShaderNodeVectorMath')
    grain.operation = 'MULTIPLY'
    grain.inputs[1].default_value = (2, 31, .2)
    link(nodes.new('ShaderNodeTexCoord').outputs['Generated'], grain.inputs[0])
    link(grain.outputs[0], noise.inputs['Vector'])
    ramp = nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = palette('ab6741')
    ramp.color_ramp.elements[1].color = palette('ffe1b0')
    link(noise.outputs['Fac'], ramp.inputs['Fac'])
    link(ramp.outputs['Color'], nodes['Principled BSDF'].inputs['Base Color'])
    brass = material('Brass', 'deac60')
    disc('Top', 1.31, .758, .055, wood, .012)
    disc('Edge', 1.299, .727, .012, brass)
    disc('Trim', 1.294, .688, .07, material('Edge band', '8b5133'))
    disc('Medallion', .405, .786, .004, brass, .001)
    disc('Felt', .39, .788, .003, material('Felt', '355562'), .001)
    disc('Inner ring', .313, .79, .002, brass, .0005)
    disc('Felt inset', .304, .792, .002, material('Felt', '355562'), .0005)
    for side in [-1, 1]:
        pad = box('Journal', (.68*side, .16, .8), (.34, .42, .025), material('Binding', '394760'), .012)
        pad.rotation_euler.z = side*.46
        sheets = box('Sheets', (.68*side, .16, .817), (.315, .395, .012), material('Ivory', 'fff7de'), .005)
        sheets.rotation_euler.z = side*.46
        pen = box('Pen', (.61*side, .16, .831), (.016, .31, .016), material('Pen', '263d52'), .007)
        pen.rotation_euler.z = side*.35
    render('desk')


def render_room():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = render_settings(1664, 896)
    scene.world = bpy.data.worlds.new('Studio')
    scene.world.color = (.52, .58, .7)
    cam = set_camera((0, -4.6, 1.42), (0, 0, 1.37))
    cam.lens = 39
    cam.dof.use_dof = True
    cam.dof.focus_distance, cam.dof.aperture_fstop = 4.6, .56
    panel = material('Ash', 'ac734c')
    ivory = material('Plaster', 'eee5d7')
    trim = material('Metal', '293848')
    dark = material('Walnut', '613d2a')
    warm = material('Glow', 'ffe2a7', 3.5)
    white = material('Porcelain', 'fff8ed')
    leaf = material('Olive', '53815e')
    books = [material('Book'+c, c) for c in ['483e4d','edf0e5','943e29','5f8195','d19646','3a6965','9f9478']]
    box('Floor', (0, 0, -.06), (12, 8, .12), panel)
    box('Ceiling', (0, 0, 3.22), (12, 8, .12), ivory)
    box('Apron', (0, 2.56, .33), (12, .23, .66), ivory)
    box('Window sill', (0, 2.45, .67), (8, .45, .05), panel)
    box('Transom', (0, 2.58, 3.04), (10, .31, .35), panel)
    for x in [-2.3, -1.11, 1.11, 2.3]:
        box('Glazing bars', (x, 2.6, 1.78), (.055, .12, 2.26), trim)
    box('Cross rail', (0, 2.6, 2.55), (5, .1, .045), trim)
    for i in range(-29, 30):
        box('Batten', (i*.15, 1, 3.1), (.123, 7, .12), panel)
    for x in [-2, 0, 2]:
        box('Ceiling light', (x, 1, 3.023), (.042, 5, .015), warm)
    rng = random.Random(9)
    for side in [-1, 1]:
        x = side * 3.14
        box('Back wall', (x, 2.47, 1.6), (1.9, .18, 3.2), dark)
        for pos in [2.21, 3.23, 4.1]:
            box('Shelving', (pos*side, 2.25, 1.6), (.105, .54, 3.2), panel, .012)
        for row in range(7):
            y = row * .43+.08
            box('Shelf', (x, 2.24, y), (1.9, .52, .065), panel, .008)
            box('Strip light', (x, 2.18, y-.039), (1.8, .04, .018), warm)
            offset = 2.29
            for j in range(17):
                width, height = rng.uniform(.04, .084), rng.uniform(.2, .335)
                if j in (6, 13):
                    offset += .21
                if offset + width >= 3.98:
                    break
                box('Volume', ((offset+width/2)*side, 2.24, y+.03+height/2),
                    (width, .285, height), rng.choice(books), .004)
                offset += width+.006
        # Reading lamps beside the shelves.
        x = 1.84 * side
        box('Drop', (x, 1.3, 2.79), (.012, .012, .74), trim)
        bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=.215, radius2=.085, depth=.165, location=(x, 1.3, 2.375))
        bpy.context.object.data.materials.append(trim)
        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=.192, depth=.04, location=(x, 1.3, 2.29))
        bpy.context.object.data.materials.append(warm)
        area('Reading lamp', (x, 1.3, 2.26), (x, 2.2, .88), 26, .34, 'ffd89f')
        x = side * 1.94
        bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=.23, radius2=.3, depth=.46, location=(x, 1.53, .23))
        bpy.context.object.data.materials.append(white)
        for i in range(19):
            az = i*2.4
            distance = .09 + i*.024
            loc = (x + distance*math.cos(az), 1.53 + distance*math.sin(az), 1.03-i*.023)
            bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, location=loc)
            ob = bpy.context.object
            ob.scale = (.052, .115, .32+.09*rng.random())
            ob.rotation_euler = (0, .19+i*.063, az)
            ob.data.materials.append(leaf)

    # Keep the existing campus photograph in its original 2:1 proportions.
    bpy.ops.mesh.primitive_plane_add(size=2, location=(0, 4.2, 1.72), rotation=(math.pi/2, 0, 0))
    photo = bpy.context.object
    photo.scale = (3.7, 1.85, 1)
    campus = material('Campus', 'ffffff')
    photo.data.materials.append(campus)
    tree = campus.node_tree
    tex = tree.nodes.new('ShaderNodeTexImage')
    tex.image = bpy.data.images.load(str(ROOT/'src'/'assets'/'seminar'/'hunnan.png'))
    tint = tree.nodes.new('ShaderNodeMixRGB')
    tint.blend_type = 'MULTIPLY'
    tint.inputs[0].default_value = 1.
    tint.inputs[2].default_value = (1, 1, 1, 1)
    emission = tree.nodes.new('ShaderNodeEmission')
    tree.links.new(tex.outputs['Color'], tint.inputs[1])
    tree.links.new(tint.outputs['Color'], emission.inputs[0])
    tree.links.new(emission.outputs[0], tree.nodes['Material Output'].inputs[0])
    daylight = area('Sky', (0, 2.8, 2.13), (0, 0, .9), 85, 3, 'fff4ed')
    render('campus-day')
    scene.world.color = (.068, .095, .18)
    daylight.energy = 9
    tint.inputs[2].default_value = palette('4d6799')
    render('campus-night')


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    if not args or 'room' in args:
        render_room()
    if not args or 'desk' in args:
        render_desk()
    keys = [key for key in args if key not in ('room', 'desk')] if args else sorted(p.stem for p in (ROOT/'blender'/'portraits').glob('*.blend'))
    for key in keys:
        render_person(key)
