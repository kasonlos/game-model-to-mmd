"""Render saved preview views without modifying the deliverable .blend.

Usage:
  blender.exe -b final.blend -P render_preview.py -- <view> <out.png> <width> <height> <samples> [cpu|gpu]
Views: hero, front, back, side, portrait, closeup, portrait34
"""
from __future__ import annotations

import math
import os
import sys
import time

import bpy
from mathutils import Vector


VIEWS = {
    # name: (camera location, look-at point, lens mm)
    "hero": ((2.15, -3.75, 1.28), (0.0, 0.04, 0.93), 80.0),
    "front": ((0.0, -4.25, 1.08), (0.0, 0.06, 0.95), 72.0),
    "back": ((0.0, 4.25, 1.08), (0.0, 0.05, 0.94), 72.0),
    "side": ((-4.25, 0.06, 1.08), (0.0, 0.08, 0.95), 72.0),
    "portrait": ((0.24, -1.11, 1.69), (0.0, 0.01, 1.655), 85.0),
    "portrait34": ((-0.38, -1.08, 1.71), (0.0, 0.01, 1.655), 85.0),
    "closeup": ((0.36, -1.25, 1.74), (0.0, 0.03, 1.57), 85.0),
    "backstagemood": ((0.50, -1.32, 1.68), (0.0, 0.03, 1.60), 85.0),
}


def setup_gpu(scene, mode):
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 48
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception as exc:
        print("DENOISER_NOTE", exc)
    if mode == "gpu":
        try:
            prefs = bpy.context.preferences.addons["cycles"].preferences
            prefs.compute_device_type = "CUDA"
            prefs.get_devices()
            used = []
            for d in prefs.devices:
                d.use = d.type == "CUDA"
                if d.use:
                    used.append(d.name)
            scene.cycles.device = "GPU"
            print("RENDER_DEVICE", "GPU CUDA", used)
        except Exception as exc:
            print("GPU_SETUP_FAILED", repr(exc))
            scene.cycles.device = "CPU"
            print("RENDER_DEVICE", "CPU fallback")
    else:
        scene.cycles.device = "CPU"
        print("RENDER_DEVICE", "CPU")


def main():
    args = sys.argv[sys.argv.index("--") + 1 :]
    view, out_path, width, height, samples = args[:5]
    mode = args[5] if len(args) > 5 else "gpu"
    scene = bpy.context.scene
    setup_gpu(scene, mode)
    scene.cycles.samples = int(samples)
    scene.render.resolution_x = int(width)
    scene.render.resolution_y = int(height)
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.color_depth = "8"
    scene.render.image_settings.compression = 25
    scene.render.film_transparent = False
    scene.render.use_border = False
    # Optional non-persistent look-dev overrides (used only while tuning previews).
    if os.environ.get("CM_VIEW"):
        scene.view_settings.view_transform = os.environ["CM_VIEW"]
    if os.environ.get("CM_LOOK"):
        scene.view_settings.look = os.environ["CM_LOOK"] or "None"
    if os.environ.get("CM_EXPOSURE"):
        scene.view_settings.exposure = float(os.environ["CM_EXPOSURE"])
    if os.environ.get("CM_LIGHT_SCALE"):
        for obj in bpy.data.objects:
            if obj.type == "LIGHT":
                obj.data.energy *= float(os.environ["CM_LIGHT_SCALE"])
    if os.environ.get("CM_WORLD"):
        for world in bpy.data.worlds:
            if world.use_nodes:
                bg = world.node_tree.nodes.get("Background")
                if bg:
                    bg.inputs["Strength"].default_value = float(os.environ["CM_WORLD"])
    if os.environ.get("CM_HIDE_EYE") == "1":
        for obj in bpy.data.objects:
            if "EyeSpecular" in obj.name:
                obj.hide_render = True
    if os.environ.get("CM_SATURATION"):
        # Non-persistent look-dev: append a saturation node after each base image.
        for mat in bpy.data.materials:
            if not mat.use_nodes or not mat.name.startswith("MAT_钟表匠_"):
                continue
            nt = mat.node_tree
            bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if not bsdf or not bsdf.inputs["Base Color"].links:
                continue
            src = bsdf.inputs["Base Color"].links[0].from_socket
            hs = nt.nodes.new("ShaderNodeHueSaturation")
            hs.inputs["Saturation"].default_value = float(os.environ["CM_SATURATION"])
            nt.links.new(src, hs.inputs["Color"])
            nt.links.new(hs.outputs["Color"], bsdf.inputs["Base Color"])
    cam = scene.camera
    if view == "back":
        # The studio's gradient wall sits on the +Y side for the normal views.
        # For a rear camera, move it to the opposite side so it is behind the
        # character instead of between the camera and the character.
        wall = bpy.data.objects.get("摄影棚_渐变背景_Backdrop")
        if wall:
            wall.location = (0.0, -3.2, 0.0)
            wall.rotation_euler[2] = math.pi
    if view in VIEWS:
        loc, target, lens = VIEWS[view]
        cam.location = loc
        cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = lens
    elif view != "as_saved":
        raise SystemExit(f"Unknown view {view!r}")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    scene.render.filepath = out_path
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print("RENDER_DONE", out_path, f"{time.time()-t0:.1f}s", "samples", samples, "size", [int(width), int(height)])


if __name__ == "__main__":
    main()
