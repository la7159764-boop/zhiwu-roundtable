"""Cycles camera rig and deterministic still export."""

import os
from pathlib import Path
import bpy

if os.getenv("BLEND"):
    # Re-rendering the packed file must also work in a fresh checkout without source scans.
    out = Path(__file__).resolve().parents[1] / "artifacts/studio"
    out.mkdir(parents=True, exist_ok=True)
else:
    from studio import (
        scene,
        group,
        area,
        rgb,
        V,
        pi,
        link,
        shell,
        campus,
        library,
        meeting,
        desktop,
        field_guide,
        interior,
        out,
    )


def setup():
    group("10 · Practical lighting")
    sc = scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.use_denoising = True
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.024
    sc.cycles.max_bounces = 7
    sc.cycles.diffuse_bounces = 4
    sc.cycles.glossy_bounces = 3
    sc.cycles.sample_clamp_indirect = 6
    sc.cycles.caustics_reflective = False
    sc.cycles.caustics_refractive = False
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = -0.88
    sc.world = bpy.data.worlds.new("Daylight")
    sc.world.color = (0.23, 0.38, 0.57)
    area("Sky fill", (0.19, 2.395, 1.69), (0, -0.5, 0.73), 142, "adcaff", 2.18, 2.04)
    area("Pendant pool", (0, 0, 2.509), (0, 0, 0), 22, "fff1d2", 1.04, 1.04).data.shape = "DISK"
    area("Bounce", (-0.42, -3.47, 2.55), (0, 1.72, 0.94), 23, "d8e9ff", 3, 1.2)
    for side in [-1, 1]:
        area(
            "Wall washer",
            (2.58 * side, -0.56, 2.925),
            (3.15 * side, -0.51, 1.32),
            19,
            "ffefd9",
            0.35,
            3.9,
        )
    data = bpy.data.lights.new("Afternoon", "SUN")
    data.energy = 12.5
    data.angle = 0.035
    data.color = rgb("ffe6bd")[:3]
    sun = link("Afternoon", data, (3, 6, 6))
    sun.rotation_euler = V((-0.405, -1, -0.443)).to_track_quat("-Z", "Y").to_euler()
    group("11 · Photography")
    views = [
        ("guide", (-0.685, 0.663, 1.119), (-0.347, 0.347, 0.797), 57, 9),
        ("room", (-0.853, -4.006, 1.534), (0.03, 0.48, 1.15), 23.6, 8),
        ("library", (-1.077, 0.914, 1.435), (-1.944, 2.396, 1.376), 49, 6.3),
        ("detail", (-1.91, 2.316, 1.382), (-1.997, 2.391, 1.339), 100, 16),
        ("paper", (-1.766, 2.216, 1.407), (-2.027, 2.384, 1.339), 64, 14),
        ("tea", (2.466, 1.022, 1.515), (2.361, 2.409, 1.132), 44, 6.3),
        ("table", (0.65, -1.61, 1.65), (-0.085, -0.055, 0.79), 53, 4.8),
        ("corner", (-3.044, -2.069, 1.418), (1.45, 0.768, 1.12), 26, 7.1),
        ("entry", (0.22, 2.341, 1.64), (-0.40, -1.36, 1.145), 22.5, 8),
    ]
    cameras = {}
    for name, pos, target, lens, stop in views:
        d = bpy.data.cameras.new(name)
        d.lens = lens
        d.clip_start = 0.012
        d.dof.use_dof = True
        d.dof.focus_distance = (V(target) - V(pos)).length
        d.dof.aperture_fstop = stop
        d.dof.aperture_blades = 9
        o = link(name, d, pos)
        o.rotation_euler = (V(target) - V(pos)).to_track_quat("-Z", "Y").to_euler()
        cameras[name] = o
    pano = bpy.data.cameras.new("panorama")
    pano.type = "PANO"
    pano.panorama_type = "EQUIRECTANGULAR"
    cameras["panorama"] = link("panorama", pano, (-0.45, -2.486, 1.542))
    cameras["panorama"].rotation_euler = (pi / 2, 0, 0)
    sc.camera = cameras["room"]
    return cameras


def build():
    shell()
    campus()
    library()
    meeting()
    desktop()
    field_guide()
    interior()
    cams = setup()
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1200
    scene.cycles.samples = 96
    bpy.context.view_layer.update()
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "studio.blend"), compress=True)
    return cams


if __name__ == "__main__":
    if os.getenv("BLEND"):
        bpy.ops.wm.open_mainfile(filepath=str(Path(os.environ["BLEND"]).resolve()), load_ui=False)
        scene = bpy.context.scene
        cams = {o.name: o for o in scene.objects if o.type == "CAMERA"}
    else:
        cams = build()
    for shot in os.getenv("SHOTS", "room").split(","):
        name, *params = shot.split(":")
        if not name:
            continue
        scene.camera = cams[name]
        scene.render.resolution_x = w = int(params[0] if params else os.getenv("WIDTH", "800"))
        scene.render.resolution_y = w // 2 if name == "panorama" else round(w * 0.625)
        scene.cycles.samples = int(params[1] if len(params) > 1 else os.getenv("SPP", "6"))
        scene.render.filepath = str(out / (os.getenv("TAG", "test-") + name + ".png"))
        print("Rendering", scene.render.filepath, flush=True)
        bpy.ops.render.render(write_still=True)
