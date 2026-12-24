"""Build the final, self-contained Clockmaker / Hearthlorn character .blend.

Run with Blender 3.0:
  blender.exe -b --factory-startup -P build_clockmaker_blend.py -- <fbx> <textures> <out.blend>

The raw FBX already contains the 327-bone skeleton, skin weights and four mesh
parts. AnimeStudio's FBX writer could not resolve the material PPtrs in this
version of Star Rail, so the materials are rebuilt here from the exported
AnimeStudio Texture2D files and the material definitions exported alongside it.
"""
from __future__ import annotations

import math
import os
import sys
import collections
from pathlib import Path

import bpy
from mathutils import Vector


def argv_after_dashes():
    return sys.argv[sys.argv.index("--") + 1 :]


def restore_eye_materials(face_obj, mat_face, mat_shadow, mat_spec, mat_sclera):
    """Restore the source Face submesh materials without moving or deleting geometry.

    The FBX export lost the material table of the raw SkinnedMeshRenderer. The
    raw Mesh Face is three contiguous submeshes (4692 / 48 / 400 triangles):
    Watchmaker_00_Mat_Face, Mat_EyeShadow_01 and Watchmaker_00_Mat_EyeSpecular.
    FBX import preserves that polygon order.

    A fourth material is assigned only to the two original disconnected sclera
    components inside submesh 0 (161 + 191 = 352 triangles; UV island around
    x 962..1018, y 688..732 in the 1024 atlas). A mild 0.20 emission lift keeps
    their original texture and recessed shading but raises the eye-white read
    from dark grey to the calibrated grey-white seen in the references.
    """
    me = face_obj.data
    if len(me.vertices) != 4176 or len(me.polygons) != 5140:
        raise RuntimeError("Unexpected original Mesh Face topology")
    parent = list(range(len(me.vertices)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def union(a, b):
        a = find(a)
        b = find(b)
        if a != b:
            parent[b] = a

    for p in me.polygons[:4692]:
        vv = list(p.vertices)
        for v in vv[1:]:
            union(vv[0], v)
    groups = collections.defaultdict(list)
    for p in me.polygons[:4692]:
        groups[find(p.vertices[0])].append(p.index)
    uv = me.uv_layers.active.data
    sclera_polys = []
    sclera_sizes = []
    for polys in groups.values():
        us = [uv[i].uv.x * 1024.0 for pi in polys for i in me.polygons[pi].loop_indices]
        vs = [(1.0 - uv[i].uv.y) * 1024.0 for pi in polys for i in me.polygons[pi].loop_indices]
        if min(us) > 960 and max(us) < 1019 and min(vs) > 686 and max(vs) < 734 and len(polys) > 100:
            sclera_sizes.append(len(polys))
            sclera_polys.extend(polys)
    if sorted(sclera_sizes) != [161, 191] or len(sclera_polys) != 352:
        raise RuntimeError(f"Unexpected sclera components: {sclera_sizes}")

    me.materials.clear()
    for mat in (mat_face, mat_shadow, mat_spec, mat_sclera):
        me.materials.append(mat)
    for p in me.polygons:
        p.material_index = 0 if p.index < 4692 else (1 if p.index < 4740 else 2)
    for i in sclera_polys:
        me.polygons[i].material_index = 3
    face_obj["source_submesh_materials"] = (
        "Mat_Face=0..4691; Mat_EyeShadow_01=4692..4739; "
        "Mat_EyeSpecular=4740..5139; original sclera components=352 tris in slot 3"
    )
    face_obj["source_mesh"] = "Mesh Face: 4692/48/400 tris; original FBX polygon order retained"
    face_obj["sclera_material_polys"] = 352
    face_obj["sclera_emission_strength"] = 0.20
    face_obj["vertex_geometry"] = "original source vertex positions; no iris shift, no face deletion"
    counts = collections.Counter(p.material_index for p in me.polygons)
    print("EYE_MATERIALS_RESTORED", dict(sorted(counts.items())))
    return sclera_polys


def set_input(node, name, value):
    if name in node.inputs:
        node.inputs[name].default_value = value
        return True
    return False


def load_image(tex_dir: Path, name: str, colorspace: str = "sRGB") -> bpy.types.Image:
    path = tex_dir / name
    if not path.exists():
        raise FileNotFoundError(path)
    img = bpy.data.images.load(str(path), check_existing=True)
    img.colorspace_settings.name = colorspace
    img.name = Path(name).stem
    img.use_fake_user = True
    return img


def image_node(nt, image, label=None, loc=(-500, 250)):
    node = nt.nodes.new("ShaderNodeTexImage")
    node.image = image
    node.interpolation = "Linear"
    node.extension = "REPEAT"
    if label:
        node.label = label
        node.name = label
    node.location = loc
    return node


def new_material(name: str):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (450, 100)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (100, 100)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf


def make_body_material(tex_dir: Path):
    color_img = load_image(tex_dir, "Avatar_Watchmaker_00_Body_Color_A_L.png")
    light_img = load_image(tex_dir, "Avatar_Watchmaker_00_Body_LightMap_L.png", "Non-Color")
    mat, nt, bsdf = new_material("MAT_钟表匠_身体_Body")

    color = image_node(nt, color_img, "BaseColor • Body_Color_A_L", (-620, 260))
    # Very light saturation lift: the source diffuse is painted for a cel shader
    # and the Cycles/Filmic/Standard skin response is otherwise slightly muted.
    hs = nt.nodes.new("ShaderNodeHueSaturation")
    hs.label = "Color grade • saturation 1.18"
    hs.location = (-310, 300)
    hs.inputs["Saturation"].default_value = 1.18
    nt.links.new(color.outputs["Color"], hs.inputs["Color"])
    nt.links.new(hs.outputs["Color"], bsdf.inputs["Base Color"])

    # Star Rail's LightMap blue channel is the painted specular/shine weight.
    # Use it to vary roughness; RGB painted lighting itself stays untouched.
    lm = image_node(nt, light_img, "LightMap • roughness source (B)", (-620, -120))
    sep = nt.nodes.new("ShaderNodeSeparateRGB")
    sep.location = (-320, -120)
    nt.links.new(lm.outputs["Color"], sep.inputs["Image"])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.label = "Shine (blue) → Roughness"
    mr.location = (-100, -140)
    mr.clamp = True
    mr.inputs["From Min"].default_value = 0.0
    mr.inputs["From Max"].default_value = 1.0
    mr.inputs["To Min"].default_value = 0.78
    mr.inputs["To Max"].default_value = 0.30
    nt.links.new(sep.outputs["B"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
    set_input(bsdf, "Metallic", 0.0)
    set_input(bsdf, "Specular", 0.38)
    set_input(bsdf, "Sheen", 0.04)
    # Keep alpha disconnected: this body diffuse is effectively opaque and its
    # alpha is a glow mask in Star Rail, not cut-out transparency.
    mat["texture_diffuse"] = color_img.name
    mat["texture_lightmap"] = light_img.name
    return mat


def make_face_material(tex_dir: Path):
    # Blender stores straight-alpha PNGs premultiplied internally. The source
    # Face_Color alpha is a nearly-zero runtime glow mask, so sampling the raw
    # RGBA image would turn the RGB face almost black. Use the buttoned RGB-only
    # copy made with Pillow for the Blender material.
    color_img = load_image(tex_dir, "Blender_Ready/Avatar_Watchmaker_00_Face_Color_RGB.png")
    mat, nt, bsdf = new_material("MAT_钟表匠_面部_Face")
    color = image_node(nt, color_img, "BaseColor • Face_Color RGB", (-560, 240))
    # Small warm grade compensates for the cool studio fill and the source's
    # rosy/lavender painted skin, which otherwise reads grey under PBR lights.
    hs = nt.nodes.new("ShaderNodeHueSaturation")
    hs.label = "Skin color grade • saturation 1.12"
    hs.location = (-340, 280)
    hs.inputs["Saturation"].default_value = 1.12
    nt.links.new(color.outputs["Color"], hs.inputs["Color"])
    tint = nt.nodes.new("ShaderNodeMixRGB")
    tint.blend_type = "MULTIPLY"
    tint.label = "Warm skin calibration"
    tint.location = (-70, 280)
    tint.inputs["Fac"].default_value = 1.0
    tint.inputs["Color2"].default_value = (1.0, 0.93, 0.86, 1.0)
    nt.links.new(hs.outputs["Color"], tint.inputs["Color1"])
    nt.links.new(tint.outputs["Color"], bsdf.inputs["Base Color"])
    # IMPORTANT: Face_Color.png has an almost entirely zero alpha channel in the
    # source. Its RGB channels are the actual face; only Color is connected.
    set_input(bsdf, "Roughness", 0.52)
    set_input(bsdf, "Specular", 0.24)
    set_input(bsdf, "Sheen", 0.015)
    set_input(bsdf, "Subsurface", 0.02)
    set_input(bsdf, "Subsurface Radius", (0.9, 0.36, 0.22))
    mat["texture_diffuse"] = color_img.name
    mat["texture_source"] = "Avatar_Watchmaker_00_Face_Color.png (RGB channels only)"
    mat["note"] = "RGB diffuse only; source alpha (glow mask) intentionally ignored"
    return mat


def make_hair_material(tex_dir: Path):
    color_img = load_image(tex_dir, "Avatar_Watchmaker_00_Hair_Color.png")
    mat, nt, bsdf = new_material("MAT_钟表匠_头发_Hair")
    color = image_node(nt, color_img, "BaseColor • Hair_Color", (-560, 240))
    hs = nt.nodes.new("ShaderNodeHueSaturation")
    hs.label = "Hair saturation 1.08"
    hs.location = (-310, 280)
    hs.inputs["Saturation"].default_value = 1.08
    nt.links.new(color.outputs["Color"], hs.inputs["Color"])
    nt.links.new(hs.outputs["Color"], bsdf.inputs["Base Color"])
    set_input(bsdf, "Roughness", 0.36)
    set_input(bsdf, "Specular", 0.34)
    set_input(bsdf, "Sheen", 0.06)
    mat["texture_diffuse"] = color_img.name
    return mat


def make_eye_overlay_material(tex_dir: Path):
    img = load_image(tex_dir, "Avatar_Watchmaker_00_Mat_EyeSpecular.png")
    mat, nt, bsdf = new_material("MAT_钟表匠_眼部高光_EyeSpecular")
    tex = image_node(nt, img, "EyeSpecular • RGBA", (-560, 240))
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission"])
    set_input(bsdf, "Emission Strength", 0.35)
    set_input(bsdf, "Roughness", 0.22)
    set_input(bsdf, "Specular", 0.45)
    mat.blend_method = "BLEND"
    if hasattr(mat, "shadow_method"):
        mat.shadow_method = "NONE"
    mat.show_transparent_back = False
    mat.use_backface_culling = False
    mat["texture_diffuse"] = img.name
    return mat


def make_eye_shadow_material():
    """Original Mat_EyeShadow_01: a texture-less multiplicative tint overlay."""
    mat = bpy.data.materials.new("MAT_钟表匠_眼影_Mat_EyeShadow_01")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (250, 0)
    transparent = nt.nodes.new("ShaderNodeBsdfTransparent")
    transparent.location = (0, 0)
    # Source Mat_EyeShadow_01._EyeShadowColor.
    transparent.inputs["Color"].default_value = (0.8404662, 0.7903168, 0.9056604, 1.0)
    nt.links.new(transparent.outputs[0], out.inputs["Surface"])
    mat.blend_method = "BLEND"
    mat.use_backface_culling = False
    mat["source_material"] = (
        "assets/asbres/characters/avatar/00_common/materials/mat_eyeshadow_01.mat; "
        "texture-less RGBA 0.8405,0.7903,0.9057,0.7647"
    )
    return mat


def make_sclera_material(tex_dir: Path):
    """Dedicated calibrated material for the original 352-triangle sclera parts."""
    img = load_image(tex_dir, "Blender_Ready/Avatar_Watchmaker_00_Face_Color_RGB.png")
    mat, nt, bsdf = new_material("MAT_钟表匠_眼白_Sclera")
    tex = image_node(nt, img, "Sclera • original Face_Color RGB", (-560, 240))
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission"])
    set_input(bsdf, "Roughness", 0.48)
    set_input(bsdf, "Specular", 0.26)
    set_input(bsdf, "Metallic", 0.0)
    set_input(bsdf, "Emission Strength", 0.20)
    mat["purpose"] = "Original eye-white components only; calibrated against local HSR MMD PMX references"
    mat["calibration"] = "Base Color and Emission from original sclera texture; Emission Strength 0.20; soft grey-white with retained eyelid shadow"
    mat["texture_diffuse"] = img.name
    return mat


def make_studio_material(name, color, roughness=0.7, metallic=0.0, emission=None, strength=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if emission is not None:
        bsdf.inputs["Emission"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = strength
    return mat


def add_area_light(collection, name, location, target, energy, color, size, shape="DISK"):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = energy
    data.color = color
    data.shape = shape
    data.size = size
    obj = bpy.data.objects.new(name, data)
    collection.objects.link(obj)
    obj.location = location
    direction = Vector(target) - Vector(location)
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return obj


def add_camera(collection, name, location, target, lens=85.0, ortho=False):
    data = bpy.data.cameras.new(name)
    data.lens = lens
    data.sensor_width = 36.0
    data.clip_start = 0.01
    data.clip_end = 200.0
    if ortho:
        data.type = "ORTHO"
        data.ortho_scale = 2.25
    obj = bpy.data.objects.new(name, data)
    collection.objects.link(obj)
    obj.location = location
    obj.rotation_euler = (Vector(target) - Vector(location)).to_track_quat("-Z", "Y").to_euler()
    return obj


def create_studio(scene):
    coll = bpy.data.collections.new("摄影棚_Studio")
    scene.collection.children.link(coll)

    # Backdrop wall: gentle blue-grey gradient from charcoal teal to slate.
    mesh = bpy.data.meshes.new("Studio_Backdrop_Mesh")
    verts = [(-10, 3.2, 0), (10, 3.2, 0), (10, 3.2, 10), (-10, 3.2, 10)]
    mesh.from_pydata(verts, [], [(0, 1, 2, 3)])
    mesh.update()
    wall = bpy.data.objects.new("摄影棚_渐变背景_Backdrop", mesh)
    coll.objects.link(wall)
    wall_mat = bpy.data.materials.new("MAT_Studio_Backdrop_Gradient")
    wall_mat.use_nodes = True
    nt = wall_mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (450, 0)
    emission = nt.nodes.new("ShaderNodeEmission")
    emission.location = (200, 0)
    nt.links.new(emission.outputs[0], out.inputs["Surface"])
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-700, 0)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-500, 0)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-260, 0)
    cr = ramp.color_ramp
    cr.interpolation = "EASE"
    cr.elements[0].position = 0.0
    cr.elements[0].color = (0.006, 0.012, 0.025, 1.0)
    cr.elements[1].position = 1.0
    cr.elements[1].color = (0.018, 0.042, 0.082, 1.0)
    e = cr.elements.new(0.34)
    e.color = (0.012, 0.028, 0.055, 1.0)
    nt.links.new(sep.outputs["Y"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], emission.inputs["Color"])
    emission.inputs["Strength"].default_value = 1.0
    wall.data.materials.append(wall_mat)

    # Floor disc catches soft contact shadows.
    bpy.ops.mesh.primitive_circle_add(vertices=128, radius=11, fill_type="NGON", location=(0, 0, 0))
    floor = bpy.context.object
    floor.name = "摄影棚_地面_Floor"
    for c in list(floor.users_collection):
        c.objects.unlink(floor)
    coll.objects.link(floor)
    floor_mat = make_studio_material(
        "MAT_Studio_Floor",
        (0.022, 0.034, 0.060),
        roughness=0.42,
        metallic=0.10,
    )
    floor.data.materials.append(floor_mat)

    # Lighting rig: warm key, cool fill, cool rim and a white top kicker.
    add_area_light(coll, "灯光_主光_Key", (2.4, -3.2, 3.3), (0, 0, 1.15), 262, (1.0, 0.86, 0.75), 2.6)
    add_area_light(coll, "灯光_辅光_Fill", (-2.8, -2.0, 1.9), (0, 0, 1.05), 108, (0.84, 0.90, 1.0), 3.0)
    add_area_light(coll, "灯光_轮廓_Rim", (1.2, 2.25, 2.85), (0, 0, 1.28), 380, (0.62, 0.82, 1.0), 2.1)
    add_area_light(coll, "灯光_顶光_Top", (-0.4, 0.5, 3.9), (0, 0, 1.3), 96, (0.96, 0.96, 1.0), 2.4)

    cam = add_camera(coll, "相机_主视角_Hero", (2.15, -3.75, 1.28), (0, 0.04, 0.93), lens=80.0)
    scene.camera = cam

    world = bpy.data.worlds.new("World_Studio_BlueHour")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.036, 0.041, 0.058, 1.0)
    bg.inputs["Strength"].default_value = 0.28
    scene.world = world
    return coll, cam


def main():
    fbx_path, tex_dir, blend_path = argv_after_dashes()[:3]
    tex_dir = Path(tex_dir)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = "钟表匠_失乡客_Hearthlorn"
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.render.fps = 24

    bpy.ops.import_scene.fbx(filepath=fbx_path, use_custom_normals=True)
    arms = [o for o in bpy.context.selected_objects if o.type == "ARMATURE"]
    if len(arms) != 1:
        raise RuntimeError(f"Expected one armature, got {len(arms)}: {[o.name for o in arms]}")
    arm = arms[0]

    # The AnimeStudio FBX gets a 0.01 object scale on import, which turns the
    # authored ~1.83 m character into 1.83 cm. Restore the authored metric size.
    arm.scale = (1.0, 1.0, 1.0)
    bpy.context.view_layer.update()
    arm.name = "RIG_钟表匠_失乡客_327Bones"
    arm.data.name = "Armature_Watchmaker_00_327Bones"
    arm.show_in_front = True
    arm.data.display_type = "OCTAHEDRAL"
    arm["说明"] = "源 Animator: Avatar_Watchmaker_00_Model_Chara；共327根变形骨骼，保留原始骨名。"
    arm["source_animator"] = "Avatar_Watchmaker_00_Model_Chara"
    arm["character"] = "钟表匠 / 失乡客 / Hearthlorn (Mikhail Char Legwork)"
    arm["asset_game"] = "崩坏：星穹铁道 SR 4.8"

    char_coll = bpy.data.collections.new("角色_钟表匠_失乡客")
    scene.collection.children.link(char_coll)
    # Move the armature out of the FBX importer's default collection.
    for c in list(arm.users_collection):
        c.objects.unlink(arm)
    char_coll.objects.link(arm)

    # Remove unrelated helper empties exported as spare nodes by AnimeStudio.
    for o in list(bpy.data.objects):
        if o.type == "EMPTY":
            bpy.data.objects.remove(o, do_unlink=True)

    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    expected = {"Body", "Face", "Hair", "Face_Mask"}
    found = {o.name for o in meshes}
    if found != expected:
        raise RuntimeError(f"Unexpected imported meshes: {found}")

    mat_body = make_body_material(tex_dir)
    mat_face = make_face_material(tex_dir)
    mat_hair = make_hair_material(tex_dir)
    mat_eye = make_eye_overlay_material(tex_dir)
    mat_eye_shadow = make_eye_shadow_material()
    mat_sclera = make_sclera_material(tex_dir)
    mats = {"Body": mat_body, "Face": mat_face, "Hair": mat_hair, "Face_Mask": mat_eye}
    labels = {"Body": "钟表匠_身体_Body", "Face": "钟表匠_面部_Face", "Hair": "钟表匠_头发_Hair", "Face_Mask": "钟表匠_眼部高光_EyeSpecular"}

    for o in meshes:
        key = o.name
        for c in list(o.users_collection):
            c.objects.unlink(o)
        char_coll.objects.link(o)
        o.name = labels[key]
        o.data.name = labels[key] + "_Mesh"
        o.data.materials.clear()
        o.data.materials.append(mats[key])
        for p in o.data.polygons:
            p.material_index = 0
            p.use_smooth = True
        for m in o.modifiers:
            if m.type == "ARMATURE":
                m.object = arm
                m.use_vertex_groups = True
                m.name = "骨架蒙皮_Armature"
        # Keep the imported normal/UV layers and skin weights intact.
        if not o.modifiers:
            mod = o.modifiers.new("骨架蒙皮_Armature", "ARMATURE")
            mod.object = arm
            mod.use_vertex_groups = True
        o["source_mesh"] = key
        o["skin"] = "327-bone FBX skin; original weights preserved"

    # Restore the multi-material eye stack lost by the FBX material table, then
    # lightly lift only the original eye-white components (candidate 3).
    face_obj = bpy.data.objects["钟表匠_面部_Face"]
    restore_eye_materials(face_obj, mat_face, mat_eye_shadow, mat_eye, mat_sclera)
    aux_mask = bpy.data.objects["钟表匠_眼部高光_EyeSpecular"]
    aux_mask.hide_render = True
    aux_mask.hide_set(True)
    aux_mask["source_note"] = "Auxiliary Face_Mask mesh with null source material; hidden. Real EyeSpecular is Face submesh 2."

    # Drop the now-empty importer collection(s).
    for c in list(bpy.data.collections):
        if c.name not in {char_coll.name} and not c.objects and not c.children:
            bpy.data.collections.remove(c)

    # Pack all used source PNGs inside the .blend. They remain available even
    # if the delivery folder is moved to another machine.
    for img in bpy.data.images:
        if img.source == "FILE" and img.users > 0 and not img.packed_file:
            img.pack()
            img.use_fake_user = True

    studio, cam = create_studio(scene)

    # Cycles settings saved into the project.
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 64
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.cycles.transparent_max_bounces = 8
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.render.resolution_x = 1200
    scene.render.resolution_y = 1680
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.render.use_file_extension = True
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = -0.15
    scene.render.filepath = "//04_preview/hero.png"

    # Store the inventory summary as an internal text datablock.
    text = bpy.data.texts.new("使用说明_README")
    text.write(
        "钟表匠 / 失乡客 / Hearthlorn — Blender 工程\\n"
        "=========================================\\n"
        "来源：崩坏：星穹铁道 4.8 的 StarRail_Data/StreamingAssets/Asb/Windows。\\n"
        "内部资产：Avatar_Watchmaker_00_Model_Chara（角色模型；文本检索确认其外观为钟表匠/失乡客）。\\n"
        "网格：身体、面部、头发，以及隐藏的原始辅助 Face_Mask（共4个网格）。\\n"
        "骨架：327根骨骼，原始骨名保留；4个网格均有 Armature 修改器与顶点权重。\\n"
        "贴图：颜色、光照图等已内嵌打包；面部 Color 的 RGB 是有效颜色，源 Alpha 被忽略。\\n"
        "眼部：原始 Face 子网格材质已恢复；352 个原始眼白面使用独立灰白中间调材质，所有顶点保持原位置、无删面。\\n"
        "姿势：Alt+A 取消选择，选骨架后 Ctrl+Tab 进入 Pose Mode；Alt+G/Alt+R/Alt+S 重置姿势。\\n"
        "摄影棚：摄影棚_Studio 集合中有主相机、四盏面光源、渐变背景和地面，可整体隐藏。\\n"
    )
    text.use_fake_user = True

    # Deselect all, select armature so the user lands on the rig.
    for o in bpy.context.selected_objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = arm
    arm.select_set(True)
    # A readable solid-mode viewport in a neutral material tint; material
    # previews show the actual textures.
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                space = area.spaces.active
                space.shading.type = "MATERIAL"
                space.shading.use_scene_world = True
                space.shading.use_scene_lights = True
                space.overlay.show_floor = False
                space.overlay.show_axis_x = False
                space.overlay.show_axis_y = False
                r3d = space.region_3d
                r3d.view_location = (0.0, 0.05, 0.95)
                r3d.view_distance = 4.1
                r3d.view_rotation = cam.rotation_euler.to_quaternion()
                r3d.view_perspective = "PERSP"

    bpy.context.view_layer.update()
    # Report world bounds into the log for the build record.
    for o in meshes:
        corners = [o.matrix_world @ Vector(c) for c in o.bound_box]
        print(
            "BUILD_BOUNDS", o.name,
            "min", [round(min(c[i] for c in corners), 4) for i in range(3)],
            "max", [round(max(c[i] for c in corners), 4) for i in range(3)],
        )
    print("BUILD_ARMATURE", arm.name, "bones", len(arm.data.bones), "scale", tuple(arm.scale))
    print("BUILD_IMAGES", [(i.name, list(i.size), bool(i.packed_file)) for i in bpy.data.images if i.source == "FILE"])

    os.makedirs(os.path.dirname(blend_path), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=blend_path, compress=True, relative_remap=True)
    print("BUILD_SAVED", blend_path, os.path.getsize(blend_path))


if __name__ == "__main__":
    main()
