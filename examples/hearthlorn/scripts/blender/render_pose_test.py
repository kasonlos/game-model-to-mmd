"""Render a non-persistent rig-test pose from the final .blend (never saves the pose)."""
from __future__ import annotations

import math
import os
import sys
import time

import bpy
from mathutils import Quaternion, Vector


def pose_world_rotation(arm, bone_name, world_axis, angle_deg):
    pb = arm.pose.bones[bone_name]
    pb.rotation_mode = "QUATERNION"
    arm_axis = arm.matrix_world.to_quaternion().inverted() @ Vector(world_axis)
    local_axis = pb.bone.matrix_local.to_quaternion().inverted() @ arm_axis
    pb.rotation_quaternion = Quaternion(local_axis, math.radians(angle_deg))


def main():
    args = sys.argv[sys.argv.index("--") + 1 :]
    out_path, width, height, samples = args[:4]
    scene = bpy.context.scene
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    # Friendly three-quarter view, recentered around the pose silhouette.
    cam = scene.camera
    cam.location = (2.30, -3.82, 1.34)
    target = Vector((0.06, 0.03, 0.97))
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = 77.0
    # Wave with the right arm; small torso and head lean makes the deformation
    # visible in the coat, hair locks, face and eyes rather than only one sleeve.
    pose_world_rotation(arm, "Shoulder_R", (0, 1, 0), -78.0)
    pose_world_rotation(arm, "Elbow_R", (0, 1, 0), -38.0)
    pose_world_rotation(arm, "Wrist_R", (0, 1, 0), 22.0)
    pose_world_rotation(arm, "Spine2_M", (0, 0, 1), -6.0)
    pose_world_rotation(arm, "Head_M", (0, 0, 1), 10.0)
    pose_world_rotation(arm, "Shoulder_L", (0, 1, 0), -14.0)
    bpy.context.view_layer.update()

    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "CUDA"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = d.type == "CUDA"
    scene.cycles.device = "GPU"
    scene.cycles.samples = int(samples)
    scene.cycles.use_denoising = True
    scene.render.resolution_x = int(width)
    scene.render.resolution_y = int(height)
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.use_border = False
    scene.render.filepath = out_path
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print("RENDER_POSE_DONE", out_path, f"{time.time()-t0:.1f}s")


if __name__ == "__main__":
    main()
