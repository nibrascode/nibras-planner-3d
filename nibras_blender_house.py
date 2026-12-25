#!/usr/bin/env python3
"""
Nibras Planner 3D — Blender 4.2 LTS Cycles GPU (OptiX/CUDA) Architectural Visualizer
Turns a nibras-planner-v1 JSON house plan into 2027-grade architectural renders,
3D cutaway floor plan, silent 360° drone orbit video frames, .glb, and .blend.
"""

import argparse
import json
import math
import os
import random
import subprocess
import sys
import time

import bpy
import bmesh
from mathutils import Vector, Euler

# ---------------------------------------------------------------------------
# 13 Nibras Planner evForm Architectural Styles (exact IDs from mount.ts)
# ---------------------------------------------------------------------------
BUILD_FORMS = {
    "az-brick":   {"country": "Azerbaijan",  "roof": "tile",    "skin": "brick",   "brick_rgb": (0.58, 0.24, 0.14), "roof_rgb": (0.48, 0.16, 0.09)},
    "az-qaz":     {"country": "Azerbaijan",  "roof": "tile",    "skin": "block",   "brick_rgb": (0.86, 0.83, 0.77), "roof_rgb": (0.38, 0.15, 0.10)},
    "tr-karkas":  {"country": "Turkey",      "roof": "tile",    "skin": "brick",   "brick_rgb": (0.88, 0.84, 0.78), "roof_rgb": (0.52, 0.19, 0.10)},
    "de-ziegel":  {"country": "Germany",     "roof": "steep",   "skin": "brick",   "brick_rgb": (0.52, 0.20, 0.14), "roof_rgb": (0.14, 0.14, 0.16)},
    "uk-cavity":  {"country": "UK",          "roof": "tile",    "skin": "brick",   "brick_rgb": (0.46, 0.19, 0.13), "roof_rgb": (0.18, 0.19, 0.22)},
    "us-wood":    {"country": "USA",         "roof": "shingle", "skin": "wood",    "brick_rgb": (0.76, 0.68, 0.56), "roof_rgb": (0.16, 0.17, 0.19)},
    "au-veneer":  {"country": "Australia",   "roof": "tile",    "skin": "brick",   "brick_rgb": (0.68, 0.44, 0.30), "roof_rgb": (0.20, 0.21, 0.23)},
    "fr-parpaing":{"country": "France",      "roof": "tile",    "skin": "plaster", "brick_rgb": (0.90, 0.85, 0.76), "roof_rgb": (0.45, 0.20, 0.12)},
    "in-rcc":     {"country": "India",       "roof": "flat",    "skin": "plaster", "brick_rgb": (0.92, 0.88, 0.81), "roof_rgb": (0.35, 0.35, 0.36)},
    "eg-flat":    {"country": "Egypt",       "roof": "flat",    "skin": "brick",   "brick_rgb": (0.82, 0.72, 0.56), "roof_rgb": (0.48, 0.44, 0.38)},
    "gulf-block": {"country": "UAE & Gulf",  "roof": "flat",    "skin": "block",   "brick_rgb": (0.93, 0.90, 0.84), "roof_rgb": (0.42, 0.40, 0.37)},
    "cn-brick":   {"country": "China",       "roof": "low",     "skin": "brick",   "brick_rgb": (0.42, 0.43, 0.45), "roof_rgb": (0.16, 0.17, 0.20)},
    "ir-brick":   {"country": "Iran",        "roof": "low",     "skin": "brick",   "brick_rgb": (0.76, 0.58, 0.38), "roof_rgb": (0.34, 0.26, 0.20)},
}

QUALITY_PRESETS = {
    "fast": {"res": (1920, 1080), "samples": 64,  "cutaway_samples": 48, "video_res": (1280, 720), "video_samples": 24},
    "pro":  {"res": (2560, 1440), "samples": 128, "cutaway_samples": 96, "video_res": (1280, 720), "video_samples": 32},
    "4k":   {"res": (3840, 2160), "samples": 192, "cutaway_samples": 128,"video_res": (1920, 1080),"video_samples": 40},
}


# ---------------------------------------------------------------------------
# Argument parsing (supports Blender "--" separator)
# ---------------------------------------------------------------------------
def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    p = argparse.ArgumentParser(description="Nibras Planner 3D Blender 4.2 Generator")
    p.add_argument("--input", required=True, help="Path to nibras-planner-v1 JSON file")
    p.add_argument("--outdir", required=True, help="Output directory for renders and models")
    p.add_argument("--quality", default="pro", choices=["fast", "pro", "4k"], help="Render quality preset")
    p.add_argument("--hdri-day", default="", help="Optional path to daylight .hdr/.exr")
    p.add_argument("--hdri-sunset", default="", help="Optional path to golden hour .hdr/.exr")
    p.add_argument("--hdri-night", default="", help="Optional path to blue-hour/night .hdr/.exr")
    p.add_argument("--no-pool", action="store_true", help="Disable backyard swimming pool")
    p.add_argument("--no-video", action="store_true", help="Skip 360-degree drone orbit video")
    p.add_argument("--video-frames", type=int, default=72, help="Number of frames for 360° orbit (24fps)")
    return p.parse_args(argv)


# ---------------------------------------------------------------------------
# Scene & Cycles GPU Setup (Blender 4.2 LTS)
# ---------------------------------------------------------------------------
def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def configure_cycles_gpu(scene):
    scene.render.engine = "CYCLES"
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.015
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 10
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 8
    scene.cycles.transparent_max_bounces = 8
    scene.cycles.sample_clamp_indirect = 8.0

    gpu_used = "CPU"
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for backend in ("OPTIX", "CUDA"):
            try:
                prefs.compute_device_type = backend
                prefs.get_devices()
                gpu_devices = [d for d in prefs.devices if d.type in ("OPTIX", "CUDA")]
                if gpu_devices:
                    for d in prefs.devices:
                        d.use = d.type in ("OPTIX", "CUDA")
                    scene.cycles.device = "GPU"
                    gpu_used = f"{backend} ({', '.join(d.name for d in gpu_devices)})"
                    try:
                        scene.cycles.denoiser = "OPENIMAGEDENOISE"
                        try:
                            scene.cycles.denoising_use_gpu = False
                        except Exception:
                            pass
                    except Exception:
                        scene.cycles.denoiser = "OPENIMAGEDENOISE"
                    break
            except Exception:
                continue
    except Exception:
        pass

    if gpu_used == "CPU":
        scene.cycles.device = "CPU"
        try:
            scene.cycles.denoiser = "OPENIMAGEDENOISE"
        except Exception:
            pass

    # Color management: AgX Medium High Contrast (Blender 4.2 native)
    try:
        scene.view_settings.view_transform = "AgX"
        try:
            scene.view_settings.look = "AgX - Medium High Contrast"
        except Exception:
            try:
                scene.view_settings.look = "Medium High Contrast"
            except Exception:
                scene.view_settings.look = "None"
    except Exception:
        scene.view_settings.view_transform = "Filmic"
        scene.view_settings.look = "None"

    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.color_depth = "8"
    return gpu_used


def setup_compositor(scene):
    """Subtle 2027 ArchViz bloom (FOG_GLOW) for warm LEDs and sunlight speculars."""
    scene.use_nodes = True
    tree = scene.node_tree
    tree.nodes.clear()

    rl = tree.nodes.new("CompositorNodeRLayers")
    rl.location = (-300, 0)

    glare = tree.nodes.new("CompositorNodeGlare")
    glare.location = (0, 0)
    glare.glare_type = "FOG_GLOW"
    glare.quality = "HIGH"
    glare.threshold = 1.15
    glare.size = 7
    glare.mix = -0.78  # subtle bloom, never washes out image

    comp = tree.nodes.new("CompositorNodeComposite")
    comp.location = (300, 0)

    tree.links.new(rl.outputs["Image"], glare.inputs["Image"])
    tree.links.new(glare.outputs["Image"], comp.inputs["Image"])


# ---------------------------------------------------------------------------
# Collection & Mesh Helpers
# ---------------------------------------------------------------------------
def get_collection(name, parent=None):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col


def link_obj(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)
    return obj


def set_bsdf_input(bsdf, names, value):
    if isinstance(names, str):
        names = (names,)
    for n in names:
        if n in bsdf.inputs:
            bsdf.inputs[n].default_value = value
            return


def make_box(name, size, location, mat=None, col=None, rotation=(0.0, 0.0, 0.0), bevel=0.0):
    """Create a clean manifold box mesh with optional architectural bevel."""
    sx, sy, sz = size
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(
            bm,
            geom=list(bm.edges),
            offset=min(bevel, min(sx, sy, sz) * 0.25),
            segments=2,
            affect="EDGES",
            clamp_overlap=True,
        )
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    obj.rotation_euler = Euler(rotation, "XYZ")
    if mat is not None:
        obj.data.materials.append(mat)
    link_obj(obj, col or bpy.context.scene.collection)
    return obj


def make_cylinder(name, radius, depth, location, mat=None, col=None, segments=24, rotation=(0.0, 0.0, 0.0)):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segments,
        radius1=radius,
        radius2=radius,
        depth=depth,
    )
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    obj.rotation_euler = Euler(rotation, "XYZ")
    if mat is not None:
        obj.data.materials.append(mat)
    link_obj(obj, col or bpy.context.scene.collection)
    return obj


# ---------------------------------------------------------------------------
# Procedural 2027 ArchViz PBR Materials (Blender 4.2 compatible)
# ---------------------------------------------------------------------------
def build_materials(form_info, brick_l_m, brick_h_m, mortar_m, use_plaster_finish):
    mats = {}

    def new_mat(name):
        m = bpy.data.materials.new(name=name)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        out.location = (500, 0)
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.location = (180, 0)
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        return m, nt, bsdf, out

    # 1. Exterior Wall Material (Brick / Stucco Plaster / Block / Wood Siding)
    skin = form_info["skin"]
    base_rgb = form_info["brick_rgb"]

    m, nt, bsdf, _ = new_mat("Mat_ExteriorWall")
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    nt.links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

    if skin == "wood":
        # Horizontal architectural timber siding
        wave = nt.nodes.new("ShaderNodeTexWave")
        wave.wave_type = "BANDS"
        wave.bands_direction = "Z"
        wave.inputs["Scale"].default_value = 3.2
        wave.inputs["Distortion"].default_value = 1.8
        wave.inputs["Detail"].default_value = 4.0
        nt.links.new(mapping.outputs["Vector"], wave.inputs["Vector"])

        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.08
        ramp.color_ramp.elements[0].color = (base_rgb[0] * 0.65, base_rgb[1] * 0.62, base_rgb[2] * 0.58, 1.0)
        ramp.color_ramp.elements[1].position = 0.85
        ramp.color_ramp.elements[1].color = (base_rgb[0], base_rgb[1], base_rgb[2], 1.0)
        nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.25
        bump.inputs["Distance"].default_value = 0.015
        nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        set_bsdf_input(bsdf, "Roughness", 0.58)

    elif skin == "plaster" or (use_plaster_finish and skin in ("block",)):
        # Warm architectural smooth stucco plaster
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 35.0
        noise.inputs["Detail"].default_value = 8.0
        noise.inputs["Roughness"].default_value = 0.65
        nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])

        noise_macro = nt.nodes.new("ShaderNodeTexNoise")
        noise_macro.inputs["Scale"].default_value = 1.8
        noise_macro.inputs["Detail"].default_value = 3.0
        nt.links.new(mapping.outputs["Vector"], noise_macro.inputs["Vector"])

        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.25
        ramp.color_ramp.elements[0].color = (base_rgb[0] * 0.90, base_rgb[1] * 0.89, base_rgb[2] * 0.87, 1.0)
        ramp.color_ramp.elements[1].position = 0.75
        ramp.color_ramp.elements[1].color = (min(1.0, base_rgb[0] * 1.04), min(1.0, base_rgb[1] * 1.03), min(1.0, base_rgb[2] * 1.02), 1.0)
        nt.links.new(noise_macro.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.10
        bump.inputs["Distance"].default_value = 0.005
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        set_bsdf_input(bsdf, "Roughness", 0.78)

    else:
        # Procedural Brick / Block Masonry scaled to actual kUzun / kHund / tikis
        # Use Box projection-friendly tri-planar approximation via Object coords
        # Combine X+Y horizontally so both N/S and E/W walls show crisp brick courses!
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(mapping.outputs["Vector"], sep.inputs["Vector"])
        add_xy = nt.nodes.new("ShaderNodeMath")
        add_xy.operation = "ADD"
        nt.links.new(sep.outputs["X"], add_xy.inputs[0])
        nt.links.new(sep.outputs["Y"], add_xy.inputs[1])
        comb = nt.nodes.new("ShaderNodeCombineXYZ")
        nt.links.new(add_xy.outputs["Value"], comb.inputs["X"])
        nt.links.new(sep.outputs["Z"], comb.inputs["Y"])

        brick = nt.nodes.new("ShaderNodeTexBrick")
        brick.offset = 0.5
        brick.inputs["Scale"].default_value = 1.0
        brick.inputs["Brick Width"].default_value = max(0.15, brick_l_m)
        brick.inputs["Row Height"].default_value = max(0.05, brick_h_m)
        brick.inputs["Mortar Size"].default_value = max(0.006, mortar_m)
        brick.inputs["Mortar Smooth"].default_value = 0.15
        brick.inputs["Color1"].default_value = (base_rgb[0], base_rgb[1], base_rgb[2], 1.0)
        brick.inputs["Color2"].default_value = (base_rgb[0] * 0.78, base_rgb[1] * 0.76, base_rgb[2] * 0.74, 1.0)
        brick.inputs["Mortar"].default_value = (0.72, 0.69, 0.63, 1.0)
        nt.links.new(comb.outputs["Vector"], brick.inputs["Vector"])

        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 18.0
        noise.inputs["Detail"].default_value = 6.0
        nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])

        mix_col = nt.nodes.new("ShaderNodeMix")
        mix_col.data_type = "RGBA"
        mix_col.blend_type = "MULTIPLY"
        mix_col.inputs["Factor"].default_value = 0.15
        nt.links.new(brick.outputs["Color"], mix_col.inputs[6])
        nt.links.new(noise.outputs["Color"], mix_col.inputs[7])
        nt.links.new(mix_col.outputs[2], bsdf.inputs["Base Color"])

        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.35
        bump.inputs["Distance"].default_value = 0.012
        nt.links.new(brick.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        set_bsdf_input(bsdf, "Roughness", 0.80)

    mats["ext_wall"] = m

    # 2. Architectural Accent Plaster / Trim (warm ivory)
    m, nt, bsdf, _ = new_mat("Mat_AccentPlaster")
    set_bsdf_input(bsdf, "Base Color", (0.91, 0.88, 0.82, 1.0))
    set_bsdf_input(bsdf, "Roughness", 0.72)
    mats["accent_plaster"] = m

    # 3. Interior Wall Plaster (warm gallery off-white)
    m, nt, bsdf, _ = new_mat("Mat_InteriorWall")
    set_bsdf_input(bsdf, "Base Color", (0.93, 0.91, 0.87, 1.0))
    set_bsdf_input(bsdf, "Roughness", 0.75)
    mats["int_wall"] = m

    # 4. Stone Plinth Cladding
    m, nt, bsdf, _ = new_mat("Mat_StonePlinth")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    add_xy = nt.nodes.new("ShaderNodeMath")
    add_xy.operation = "ADD"
    nt.links.new(sep.outputs["X"], add_xy.inputs[0])
    nt.links.new(sep.outputs["Y"], add_xy.inputs[1])
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(add_xy.outputs["Value"], comb.inputs["X"])
    nt.links.new(sep.outputs["Z"], comb.inputs["Y"])

    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.inputs["Scale"].default_value = 1.0
    brick.inputs["Brick Width"].default_value = 0.42
    brick.inputs["Row Height"].default_value = 0.16
    brick.inputs["Mortar Size"].default_value = 0.010
    brick.inputs["Color1"].default_value = (0.34, 0.33, 0.31, 1.0)
    brick.inputs["Color2"].default_value = (0.24, 0.24, 0.23, 1.0)
    brick.inputs["Mortar"].default_value = (0.16, 0.16, 0.15, 1.0)
    nt.links.new(comb.outputs["Vector"], brick.inputs["Vector"])
    nt.links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.45
    bump.inputs["Distance"].default_value = 0.02
    nt.links.new(brick.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    set_bsdf_input(bsdf, "Roughness", 0.78)
    mats["stone_plinth"] = m

    # 5. Stone Sill / Travertine Coping / Concrete Pavers
    m, nt, bsdf, _ = new_mat("Mat_Travertine")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 6.0
    noise.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.68, 0.64, 0.57, 1.0)
    ramp.color_ramp.elements[1].color = (0.82, 0.78, 0.71, 1.0)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.12
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    set_bsdf_input(bsdf, "Roughness", 0.62)
    mats["travertine"] = m

    # 6. Roof Tiles / Slate / Shingle
    r_rgb = form_info["roof_rgb"]
    m, nt, bsdf, _ = new_mat("Mat_Roof")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.5
    brick.inputs["Scale"].default_value = 1.0
    brick.inputs["Brick Width"].default_value = 0.30
    brick.inputs["Row Height"].default_value = 0.36
    brick.inputs["Mortar Size"].default_value = 0.015
    brick.inputs["Color1"].default_value = (r_rgb[0], r_rgb[1], r_rgb[2], 1.0)
    brick.inputs["Color2"].default_value = (r_rgb[0] * 0.76, r_rgb[1] * 0.76, r_rgb[2] * 0.76, 1.0)
    brick.inputs["Mortar"].default_value = (r_rgb[0] * 0.45, r_rgb[1] * 0.45, r_rgb[2] * 0.45, 1.0)
    nt.links.new(tc.outputs["Object"], brick.inputs["Vector"])
    nt.links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.45
    bump.inputs["Distance"].default_value = 0.025
    nt.links.new(brick.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    set_bsdf_input(bsdf, "Roughness", 0.52)
    set_bsdf_input(bsdf, "Specular IOR Level", 0.55)
    mats["roof"] = m

    # 7. Dark Anodized Aluminum (Frames, Mullions, Gutters, Pergola Steel)
    m, nt, bsdf, _ = new_mat("Mat_DarkAluminum")
    set_bsdf_input(bsdf, "Base Color", (0.06, 0.065, 0.075, 1.0))
    set_bsdf_input(bsdf, "Metallic", 0.88)
    set_bsdf_input(bsdf, "Roughness", 0.28)
    mats["dark_metal"] = m

    # 8. Brushed Brass / Hardware
    m, nt, bsdf, _ = new_mat("Mat_Brass")
    set_bsdf_input(bsdf, "Base Color", (0.82, 0.64, 0.30, 1.0))
    set_bsdf_input(bsdf, "Metallic", 0.95)
    set_bsdf_input(bsdf, "Roughness", 0.22)
    mats["brass"] = m

    # 9. Architectural Thin Glass (Light Path Shadow Ray trick so sunlight enters rooms!)
    m, nt, bsdf, out = new_mat("Mat_Glass")
    set_bsdf_input(bsdf, "Base Color", (0.90, 0.96, 0.98, 1.0))
    set_bsdf_input(bsdf, "Roughness", 0.025)
    set_bsdf_input(bsdf, "IOR", 1.52)
    set_bsdf_input(bsdf, "Specular IOR Level", 0.72)
    set_bsdf_input(bsdf, ("Transmission Weight", "Transmission"), 0.90)

    lp = nt.nodes.new("ShaderNodeLightPath")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (0.96, 0.98, 1.0, 1.0)
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    mix_sh.location = (360, 0)
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    mats["glass"] = m

    # 10. Warm Oak Wood (Doors, Deck, Pergola Slats, Soffits, Floors)
    def make_wood_mat(name, col_a, col_b, rough=0.36, coat=0.15):
        wm, wnt, wbsdf, _ = new_mat(name)
        wtc = wnt.nodes.new("ShaderNodeTexCoord")
        wmap = wnt.nodes.new("ShaderNodeMapping")
        wmap.inputs["Scale"].default_value = (1.0, 6.0, 1.0)
        wnt.links.new(wtc.outputs["Object"], wmap.inputs["Vector"])
        wave = wnt.nodes.new("ShaderNodeTexWave")
        wave.inputs["Scale"].default_value = 4.0
        wave.inputs["Distortion"].default_value = 5.5
        wave.inputs["Detail"].default_value = 6.0
        wnt.links.new(wmap.outputs["Vector"], wave.inputs["Vector"])
        ramp = wnt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = (*col_a, 1.0)
        ramp.color_ramp.elements[1].color = (*col_b, 1.0)
        wnt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
        wnt.links.new(ramp.outputs["Color"], wbsdf.inputs["Base Color"])
        bump = wnt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.08
        wnt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
        wnt.links.new(bump.outputs["Normal"], wbsdf.inputs["Normal"])
        set_bsdf_input(wbsdf, "Roughness", rough)
        set_bsdf_input(wbsdf, ("Coat Weight", "Clearcoat"), coat)
        return wm

    mats["wood_oak"] = make_wood_mat("Mat_WoodOak", (0.28, 0.16, 0.08), (0.46, 0.29, 0.16), rough=0.34, coat=0.22)
    mats["wood_deck"] = make_wood_mat("Mat_WoodDeck", (0.22, 0.13, 0.07), (0.36, 0.22, 0.12), rough=0.48, coat=0.08)
    mats["wood_floor"] = make_wood_mat("Mat_WoodFloor", (0.38, 0.25, 0.14), (0.56, 0.40, 0.24), rough=0.30, coat=0.20)

    # 11. Interior Linen Curtains & Upholstery
    m, nt, bsdf, _ = new_mat("Mat_Curtain")
    set_bsdf_input(bsdf, "Base Color", (0.92, 0.89, 0.83, 1.0))
    set_bsdf_input(bsdf, "Roughness", 0.88)
    mats["curtain"] = m

    m, nt, bsdf, _ = new_mat("Mat_SofaFabric")
    set_bsdf_input(bsdf, "Base Color", (0.26, 0.30, 0.34, 1.0))
    set_bsdf_input(bsdf, "Roughness", 0.86)
    mats["sofa"] = m

    m, nt, bsdf, _ = new_mat("Mat_BedLinen")
    set_bsdf_input(bsdf, "Base Color", (0.88, 0.86, 0.82, 1.0))
    set_bsdf_input(bsdf, "Roughness", 0.85)
    mats["linen"] = m

    m, nt, bsdf, _ = new_mat("Mat_Rug")
    set_bsdf_input(bsdf, "Base Color", (0.72, 0.67, 0.59, 1.0))
    set_bsdf_input(bsdf, "Roughness", 0.94)
    mats["rug"] = m

    # 12. Lawn Grass (2-scale procedural turf: mowing stripes + natural patches + micro-blade bump)
    m, nt, bsdf, _ = new_mat("Mat_Grass")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise_patch = nt.nodes.new("ShaderNodeTexNoise")
    noise_patch.inputs["Scale"].default_value = 0.28
    noise_patch.inputs["Detail"].default_value = 6.0
    noise_patch.inputs["Roughness"].default_value = 0.55
    nt.links.new(tc.outputs["Object"], noise_patch.inputs["Vector"])

    wave_mow = nt.nodes.new("ShaderNodeTexWave")
    wave_mow.wave_type = "BANDS"
    wave_mow.bands_direction = "X"
    wave_mow.inputs["Scale"].default_value = 0.16
    wave_mow.inputs["Distortion"].default_value = 0.35
    nt.links.new(tc.outputs["Object"], wave_mow.inputs["Vector"])

    mix_turf = nt.nodes.new("ShaderNodeMix")
    mix_turf.data_type = "FLOAT"
    mix_turf.inputs["Factor"].default_value = 0.24
    nt.links.new(noise_patch.outputs["Fac"], mix_turf.inputs["A"])
    nt.links.new(wave_mow.outputs["Fac"], mix_turf.inputs["B"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.22
    ramp.color_ramp.elements[0].color = (0.042, 0.128, 0.030, 1.0)
    mid_el = ramp.color_ramp.elements.new(0.55)
    mid_el.color = (0.082, 0.192, 0.046, 1.0)
    ramp.color_ramp.elements[2].position = 0.84
    ramp.color_ramp.elements[2].color = (0.132, 0.242, 0.066, 1.0)
    nt.links.new(mix_turf.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    noise_blade = nt.nodes.new("ShaderNodeTexNoise")
    noise_blade.inputs["Scale"].default_value = 62.0
    noise_blade.inputs["Detail"].default_value = 12.0
    noise_blade.inputs["Roughness"].default_value = 0.78
    nt.links.new(tc.outputs["Object"], noise_blade.inputs["Vector"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.48
    bump.inputs["Distance"].default_value = 0.035
    nt.links.new(noise_blade.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    set_bsdf_input(bsdf, "Roughness", 0.86)
    mats["grass"] = m

    # 12b. Outer Meadow Hills (slightly warmer natural countryside grass)
    m, nt, bsdf, _ = new_mat("Mat_Meadow")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n_m = nt.nodes.new("ShaderNodeTexNoise")
    n_m.inputs["Scale"].default_value = 0.08
    n_m.inputs["Detail"].default_value = 7.0
    nt.links.new(tc.outputs["Object"], n_m.inputs["Vector"])
    r_m = nt.nodes.new("ShaderNodeValToRGB")
    r_m.color_ramp.elements[0].position = 0.25
    r_m.color_ramp.elements[0].color = (0.055, 0.132, 0.036, 1.0)
    r_m.color_ramp.elements[1].position = 0.78
    r_m.color_ramp.elements[1].color = (0.145, 0.215, 0.072, 1.0)
    nt.links.new(n_m.outputs["Fac"], r_m.inputs["Fac"])
    nt.links.new(r_m.outputs["Color"], bsdf.inputs["Base Color"])
    n_mf = nt.nodes.new("ShaderNodeTexNoise")
    n_mf.inputs["Scale"].default_value = 18.0
    n_mf.inputs["Detail"].default_value = 10.0
    nt.links.new(tc.outputs["Object"], n_mf.inputs["Vector"])
    b_m = nt.nodes.new("ShaderNodeBump")
    b_m.inputs["Strength"].default_value = 0.40
    b_m.inputs["Distance"].default_value = 0.06
    nt.links.new(n_mf.outputs["Fac"], b_m.inputs["Height"])
    nt.links.new(b_m.outputs["Normal"], bsdf.inputs["Normal"])
    set_bsdf_input(bsdf, "Roughness", 0.92)
    mats["meadow"] = m

    # 13. Driveway Concrete Pavers
    m, nt, bsdf, _ = new_mat("Mat_Paver")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.inputs["Scale"].default_value = 1.0
    brick.inputs["Brick Width"].default_value = 0.55
    brick.inputs["Row Height"].default_value = 0.35
    brick.inputs["Mortar Size"].default_value = 0.012
    brick.inputs["Color1"].default_value = (0.48, 0.47, 0.45, 1.0)
    brick.inputs["Color2"].default_value = (0.40, 0.39, 0.38, 1.0)
    brick.inputs["Mortar"].default_value = (0.25, 0.25, 0.24, 1.0)
    nt.links.new(tc.outputs["Object"], brick.inputs["Vector"])
    nt.links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.18
    nt.links.new(brick.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    set_bsdf_input(bsdf, "Roughness", 0.72)
    mats["paver"] = m

    # 13b. Neighborhood Asphalt Road, Concrete Sidewalk & White Road Paint
    m, nt, bsdf, _ = new_mat("Mat_Asphalt")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n_asph = nt.nodes.new("ShaderNodeTexNoise")
    n_asph.inputs["Scale"].default_value = 28.0
    n_asph.inputs["Detail"].default_value = 12.0
    n_asph.inputs["Roughness"].default_value = 0.72
    nt.links.new(tc.outputs["Object"], n_asph.inputs["Vector"])
    r_asph = nt.nodes.new("ShaderNodeValToRGB")
    r_asph.color_ramp.elements[0].color = (0.045, 0.048, 0.052, 1.0)
    r_asph.color_ramp.elements[1].color = (0.105, 0.108, 0.114, 1.0)
    nt.links.new(n_asph.outputs["Fac"], r_asph.inputs["Fac"])
    nt.links.new(r_asph.outputs["Color"], bsdf.inputs["Base Color"])
    b_asph = nt.nodes.new("ShaderNodeBump")
    b_asph.inputs["Strength"].default_value = 0.28
    b_asph.inputs["Distance"].default_value = 0.015
    nt.links.new(n_asph.outputs["Fac"], b_asph.inputs["Height"])
    nt.links.new(b_asph.outputs["Normal"], bsdf.inputs["Normal"])
    set_bsdf_input(bsdf, "Roughness", 0.80)
    mats["asphalt"] = m

    m, nt, bsdf, _ = new_mat("Mat_Sidewalk")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n_sw = nt.nodes.new("ShaderNodeTexNoise")
    n_sw.inputs["Scale"].default_value = 4.5
    n_sw.inputs["Detail"].default_value = 8.0
    nt.links.new(tc.outputs["Object"], n_sw.inputs["Vector"])
    r_sw = nt.nodes.new("ShaderNodeValToRGB")
    r_sw.color_ramp.elements[0].color = (0.48, 0.47, 0.45, 1.0)
    r_sw.color_ramp.elements[1].color = (0.60, 0.59, 0.56, 1.0)
    nt.links.new(n_sw.outputs["Fac"], r_sw.inputs["Fac"])
    nt.links.new(r_sw.outputs["Color"], bsdf.inputs["Base Color"])
    b_sw = nt.nodes.new("ShaderNodeBump")
    b_sw.inputs["Strength"].default_value = 0.14
    nt.links.new(n_sw.outputs["Fac"], b_sw.inputs["Height"])
    nt.links.new(b_sw.outputs["Normal"], bsdf.inputs["Normal"])
    set_bsdf_input(bsdf, "Roughness", 0.78)
    mats["sidewalk"] = m

    m, nt, bsdf, _ = new_mat("Mat_RoadPaint")
    set_bsdf_input(bsdf, "Base Color", (0.86, 0.86, 0.84, 1.0))
    set_bsdf_input(bsdf, "Roughness", 0.65)
    mats["road_paint"] = m

    m, nt, bsdf, _ = new_mat("Mat_Soil")
    set_bsdf_input(bsdf, "Base Color", (0.09, 0.06, 0.04, 1.0))
    set_bsdf_input(bsdf, "Roughness", 0.96)
    mats["soil"] = m

    m, nt, bsdf, _ = new_mat("Mat_Umbrella")
    set_bsdf_input(bsdf, "Base Color", (0.88, 0.84, 0.76, 1.0))
    set_bsdf_input(bsdf, "Roughness", 0.82)
    mats["umbrella"] = m

    # 14. Textured Tree Bark & Varied Architectural Foliage (Olive / Emerald / Sage / Cypress)
    m, nt, bsdf, _ = new_mat("Mat_Bark")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (6.0, 6.0, 1.3)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    n_bk = nt.nodes.new("ShaderNodeTexNoise")
    n_bk.inputs["Scale"].default_value = 3.8
    n_bk.inputs["Detail"].default_value = 10.0
    n_bk.inputs["Roughness"].default_value = 0.75
    nt.links.new(mp.outputs["Vector"], n_bk.inputs["Vector"])
    r_bk = nt.nodes.new("ShaderNodeValToRGB")
    r_bk.color_ramp.elements[0].color = (0.08, 0.055, 0.038, 1.0)
    r_bk.color_ramp.elements[1].color = (0.21, 0.155, 0.105, 1.0)
    nt.links.new(n_bk.outputs["Fac"], r_bk.inputs["Fac"])
    nt.links.new(r_bk.outputs["Color"], bsdf.inputs["Base Color"])
    b_bk = nt.nodes.new("ShaderNodeBump")
    b_bk.inputs["Strength"].default_value = 0.58
    b_bk.inputs["Distance"].default_value = 0.03
    nt.links.new(n_bk.outputs["Fac"], b_bk.inputs["Height"])
    nt.links.new(b_bk.outputs["Normal"], bsdf.inputs["Normal"])
    set_bsdf_input(bsdf, "Roughness", 0.91)
    mats["bark"] = m

    def make_foliage_mat(name, col_dark, col_light, vor_scale=28.0, bump_str=0.65, z_stretch=1.0):
        fm, fnt, fbsdf, _ = new_mat(name)
        ftc = fnt.nodes.new("ShaderNodeTexCoord")
        fmp = fnt.nodes.new("ShaderNodeMapping")
        fmp.inputs["Scale"].default_value = (1.0, 1.0, z_stretch)
        fnt.links.new(ftc.outputs["Object"], fmp.inputs["Vector"])

        fn_col = fnt.nodes.new("ShaderNodeTexNoise")
        fn_col.inputs["Scale"].default_value = 3.8
        fn_col.inputs["Detail"].default_value = 8.0
        fnt.links.new(fmp.outputs["Vector"], fn_col.inputs["Vector"])

        framp = fnt.nodes.new("ShaderNodeValToRGB")
        framp.color_ramp.elements[0].position = 0.25
        framp.color_ramp.elements[0].color = (*col_dark, 1.0)
        framp.color_ramp.elements[1].position = 0.78
        framp.color_ramp.elements[1].color = (*col_light, 1.0)
        fnt.links.new(fn_col.outputs["Fac"], framp.inputs["Fac"])
        fnt.links.new(framp.outputs["Color"], fbsdf.inputs["Base Color"])

        fvor = fnt.nodes.new("ShaderNodeTexVoronoi")
        fvor.inputs["Scale"].default_value = vor_scale
        fnt.links.new(fmp.outputs["Vector"], fvor.inputs["Vector"])

        fn_fine = fnt.nodes.new("ShaderNodeTexNoise")
        fn_fine.inputs["Scale"].default_value = vor_scale * 1.6
        fn_fine.inputs["Detail"].default_value = 10.0
        fn_fine.inputs["Roughness"].default_value = 0.75
        fnt.links.new(fmp.outputs["Vector"], fn_fine.inputs["Vector"])

        fmix = fnt.nodes.new("ShaderNodeMix")
        fmix.data_type = "FLOAT"
        fmix.inputs["Factor"].default_value = 0.55
        fnt.links.new(fvor.outputs["Distance"], fmix.inputs["A"])
        fnt.links.new(fn_fine.outputs["Fac"], fmix.inputs["B"])

        fbump = fnt.nodes.new("ShaderNodeBump")
        fbump.inputs["Strength"].default_value = bump_str
        fbump.inputs["Distance"].default_value = 0.045
        fnt.links.new(fmix.outputs["Result"], fbump.inputs["Height"])
        fnt.links.new(fbump.outputs["Normal"], fbsdf.inputs["Normal"])

        set_bsdf_input(fbsdf, "Roughness", 0.62)
        set_bsdf_input(fbsdf, ("Subsurface Weight", "Subsurface"), 0.14)
        set_bsdf_input(fbsdf, "Subsurface Scale", 0.025)
        return fm

    mats["foliage_olive"] = make_foliage_mat("Mat_FoliageOlive", (0.052, 0.112, 0.028), (0.138, 0.218, 0.058), vor_scale=28.0)
    mats["foliage_emerald"] = make_foliage_mat("Mat_FoliageEmerald", (0.026, 0.098, 0.028), (0.088, 0.195, 0.052), vor_scale=32.0)
    mats["foliage_sage"] = make_foliage_mat("Mat_FoliageSage", (0.072, 0.142, 0.055), (0.165, 0.242, 0.092), vor_scale=26.0)
    mats["foliage_cypress"] = make_foliage_mat("Mat_FoliageCypress", (0.018, 0.072, 0.022), (0.055, 0.135, 0.038), vor_scale=34.0, bump_str=0.72, z_stretch=0.45)
    mats["foliage"] = mats["foliage_emerald"]

    # 15. Infinity Pool Tile & Rippled Water
    m, nt, bsdf, _ = new_mat("Mat_PoolTile")
    set_bsdf_input(bsdf, "Base Color", (0.04, 0.34, 0.44, 1.0))
    set_bsdf_input(bsdf, "Roughness", 0.25)
    mats["pool_tile"] = m

    m, nt, bsdf, _ = new_mat("Mat_PoolWater")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 7.5
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.55
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.065
    bump.inputs["Distance"].default_value = 0.02
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    set_bsdf_input(bsdf, "Base Color", (0.65, 0.94, 0.98, 1.0))
    set_bsdf_input(bsdf, "Roughness", 0.03)
    set_bsdf_input(bsdf, "IOR", 1.333)
    set_bsdf_input(bsdf, ("Transmission Weight", "Transmission"), 0.94)
    mats["pool_water"] = m

    # 16. Warm 2700K Architectural LED Strip & Interior Lamp Emission
    m, nt, bsdf, _ = new_mat("Mat_WarmLED")
    set_bsdf_input(bsdf, "Base Color", (1.0, 0.85, 0.62, 1.0))
    set_bsdf_input(bsdf, "Emission Color", (1.0, 0.72, 0.38, 1.0))
    set_bsdf_input(bsdf, "Emission Strength", 8.0)
    mats["warm_led"] = m

    # 17. Pool Turquoise Underwater LED
    m, nt, bsdf, _ = new_mat("Mat_PoolLED")
    set_bsdf_input(bsdf, "Base Color", (0.15, 0.92, 0.95, 1.0))
    set_bsdf_input(bsdf, "Emission Color", (0.12, 0.88, 0.95, 1.0))
    set_bsdf_input(bsdf, "Emission Strength", 10.0)
    mats["pool_led"] = m

    return mats


def set_emission_strength(mat, strength):
    if not mat or not mat.use_nodes:
        return
    for n in mat.node_tree.nodes:
        if n.type == "BSDF_PRINCIPLED" and "Emission Strength" in n.inputs:
            n.inputs["Emission Strength"].default_value = strength


# ---------------------------------------------------------------------------
# Exact Segmented Wall Builder (Zero Booleans, 100% Manifold!)
# ---------------------------------------------------------------------------
def build_segmented_wall(
    name,
    p0,
    p1,
    z_base,
    height,
    thickness,
    openings,
    wall_mat,
    mats,
    col_walls,
    col_details,
    is_exterior=True,
):
    """
    Build a straight wall from 2D point p0=(x0,y0) to p1=(x1,y1) with exact openings.
    openings: list of dicts {type, width, height, isEntrance, offset}
    """
    dx = p1[0] - p0[0]
    dy = p1[1] - p0[1]
    wall_len = math.hypot(dx, dy)
    if wall_len < 0.05:
        return None
    ux, uy = dx / wall_len, dy / wall_len
    angle = math.atan2(dy, dx)
    # Outward normal (for ext-N/S/E/W we compute direction away from origin)
    mid_x = (p0[0] + p1[0]) * 0.5
    mid_y = (p0[1] + p1[1]) * 0.5
    nx, ny = -uy, ux
    if nx * mid_x + ny * mid_y < 0:
        nx, ny = -nx, -ny

    # Normalize & clamp openings so none overlap or exit the wall
    parsed = []
    margin = max(0.30, thickness * 0.9)
    for op in openings:
        kind = op.get("type", "window")
        ow = float(op.get("width", 1.2 if kind == "window" else 0.95))
        oh = float(op.get("height", 1.35 if kind == "window" else 2.15))
        off = float(op.get("offset", 0.5))
        is_ent = bool(op.get("isEntrance", False))
        ow = min(ow, max(0.5, wall_len - 2 * margin))
        oh = min(oh, height - 0.25)
        sill_z = 0.0 if kind == "door" else min(0.90, max(0.50, height - oh - 0.45))
        center_s = max(margin + ow * 0.5, min(wall_len - margin - ow * 0.5, off * wall_len))
        s0 = center_s - ow * 0.5
        s1 = center_s + ow * 0.5
        parsed.append({
            "type": kind, "s0": s0, "s1": s1, "w": ow, "h": oh,
            "sill": sill_z, "top": sill_z + oh, "isEntrance": is_ent, "center_s": center_s,
        })

    parsed.sort(key=lambda o: o["s0"])
    # Filter overlapping openings safely
    clean_ops = []
    for op in parsed:
        if not clean_ops or op["s0"] >= clean_ops[-1]["s1"] + 0.18:
            clean_ops.append(op)

    def place_wall_box(sub_name, s_start, s_end, z0, z1, mat=wall_mat, thick=thickness, offset_n=0.0, target_col=col_walls):
        seg_len = s_end - s_start
        seg_h = z1 - z0
        if seg_len < 0.01 or seg_h < 0.01:
            return None
        sc = (s_start + s_end) * 0.5
        cx = p0[0] + ux * sc + nx * offset_n
        cy = p0[1] + uy * sc + ny * offset_n
        cz = z_base + (z0 + z1) * 0.5
        return make_box(sub_name, (seg_len, thick, seg_h), (cx, cy, cz), mat=mat, col=target_col, rotation=(0.0, 0.0, angle))

    cursor = 0.0
    entrance_info = None
    for idx, op in enumerate(clean_ops):
        # Solid pier before opening
        if op["s0"] > cursor + 0.01:
            place_wall_box(f"{name}_pier_{idx}", cursor, op["s0"], 0.0, height)
        # Sill below window
        if op["sill"] > 0.01:
            place_wall_box(f"{name}_sillwall_{idx}", op["s0"], op["s1"], 0.0, op["sill"])
        # Lintel above opening
        if op["top"] < height - 0.01:
            place_wall_box(f"{name}_lintel_{idx}", op["s0"], op["s1"], op["top"], height)

        # Build detailed window or door assembly
        sc = op["center_s"]
        cx = p0[0] + ux * sc
        cy = p0[1] + uy * sc

        if op["type"] == "window":
            build_window_assembly(
                f"{name}_win_{idx}", (cx, cy), angle, (nx, ny),
                z_base + op["sill"], op["w"], op["h"], thickness,
                mats, col_details, is_exterior=is_exterior
            )
        else:
            build_door_assembly(
                f"{name}_door_{idx}", (cx, cy), angle, (nx, ny),
                z_base, op["w"], op["h"], thickness,
                op["isEntrance"], mats, col_details
            )
            if op["isEntrance"] and is_exterior:
                entrance_info = {
                    "pos": (cx, cy), "normal": (nx, ny), "tangent": (ux, uy),
                    "angle": angle, "width": op["w"], "height": op["h"], "z_base": z_base,
                }
        cursor = op["s1"]

    # Trailing solid pier
    if wall_len - cursor > 0.01:
        place_wall_box(f"{name}_pier_end", cursor, wall_len, 0.0, height)

    # Interior baseboard strip on bottom of wall
    if not is_exterior:
        place_wall_box(f"{name}_baseboard", 0.02, wall_len - 0.02, 0.0, 0.10, mat=mats["wood_oak"], thick=thickness + 0.02, target_col=col_details)

    return entrance_info


def build_window_assembly(name, center_xy, angle, normal_xy, z_sill, w, h, wall_t, mats, col, is_exterior=True):
    """2027 Detailed Window: dark aluminum frame, mullions, stone & wood sills, architectural glass, interior curtains."""
    cx, cy = center_xy
    nx, ny = normal_xy
    frame_d = min(wall_t * 0.55, 0.11)
    frame_w = 0.055

    def box_local(sub, lx, ly, lz, sx, sy, sz, mat, bevel=0.004):
        ca, sa = math.cos(angle), math.sin(angle)
        wx = cx + lx * ca - ly * sa
        wy = cy + lx * sa + ly * ca
        wz = z_sill + lz
        return make_box(sub, (sx, sy, sz), (wx, wy, wz), mat=mat, col=col, rotation=(0.0, 0.0, angle), bevel=bevel)

    # Determine local Y sign that points outward
    ca, sa = math.cos(angle), math.sin(angle)
    # local +Y in world is (-sa, ca)
    out_sign = 1.0 if (-sa * nx + ca * ny) >= 0 else -1.0

    # Outer dark aluminum frame (top, bottom, left, right)
    box_local(f"{name}_fr_top", 0, 0, h - frame_w * 0.5, w, frame_d, frame_w, mats["dark_metal"])
    box_local(f"{name}_fr_bot", 0, 0, frame_w * 0.5, w, frame_d, frame_w, mats["dark_metal"])
    box_local(f"{name}_fr_l", -w * 0.5 + frame_w * 0.5, 0, h * 0.5, frame_w, frame_d, h, mats["dark_metal"])
    box_local(f"{name}_fr_r", w * 0.5 - frame_w * 0.5, 0, h * 0.5, frame_w, frame_d, h, mats["dark_metal"])

    # Vertical mullion(s)
    if w >= 1.1:
        box_local(f"{name}_mull_v", 0, 0, h * 0.5, 0.04, frame_d * 0.78, h - frame_w * 2, mats["dark_metal"])
    if w >= 2.0:
        box_local(f"{name}_mull_v2", -w * 0.25, 0, h * 0.5, 0.032, frame_d * 0.7, h - frame_w * 2, mats["dark_metal"])
        box_local(f"{name}_mull_v3", w * 0.25, 0, h * 0.5, 0.032, frame_d * 0.7, h - frame_w * 2, mats["dark_metal"])

    # Subtle transom bar near top
    if h >= 1.3:
        box_local(f"{name}_mull_h", 0, 0, h * 0.76, w - frame_w * 2, frame_d * 0.72, 0.032, mats["dark_metal"])

    # Architectural glass pane
    box_local(f"{name}_glass", 0, 0, h * 0.5, w - frame_w * 1.8, 0.016, h - frame_w * 1.8, mats["glass"], bevel=0.0)

    # Exterior travertine stone sill & interior wood sill
    if is_exterior:
        box_local(
            f"{name}_ext_sill", 0, out_sign * (wall_t * 0.34), -0.025,
            w + 0.14, wall_t * 0.65 + 0.08, 0.055, mats["travertine"], bevel=0.006
        )
        box_local(
            f"{name}_int_sill", 0, -out_sign * (wall_t * 0.30), -0.015,
            w + 0.08, wall_t * 0.55 + 0.04, 0.035, mats["wood_oak"], bevel=0.004
        )
        # Soft interior linen curtains flanking window inside (visible through glass!)
        curtain_y = -out_sign * (wall_t * 0.5 + 0.09)
        curtain_h = min(h + 0.55, 2.35)
        curtain_z = h * 0.5 - 0.12
        for side_s, tag in ((-1, "L"), (1, "R")):
            for fold in range(3):
                fx = side_s * (w * 0.46 - fold * 0.06)
                fy = curtain_y - out_sign * (0.02 * (fold % 2))
                box_local(
                    f"{name}_curt_{tag}_{fold}", fx, fy, curtain_z,
                    0.075, 0.05, curtain_h, mats["curtain"], bevel=0.015
                )


def build_door_assembly(name, center_xy, angle, normal_xy, z_base, w, h, wall_t, is_entrance, mats, col):
    """Detailed architectural entrance door (with vertical pull handle) or ajar interior wooden door."""
    cx, cy = center_xy
    nx, ny = normal_xy
    ca, sa = math.cos(angle), math.sin(angle)
    out_sign = 1.0 if (-sa * nx + ca * ny) >= 0 else -1.0
    frame_w = 0.065
    frame_d = wall_t + 0.03

    def box_local(sub, lx, ly, lz, sx, sy, sz, mat, extra_rot_z=0.0, bevel=0.004):
        wx = cx + lx * ca - ly * sa
        wy = cy + lx * sa + ly * ca
        wz = z_base + lz
        return make_box(sub, (sx, sy, sz), (wx, wy, wz), mat=mat, col=col, rotation=(0.0, 0.0, angle + extra_rot_z), bevel=bevel)

    frame_mat = mats["dark_metal"] if is_entrance else mats["wood_oak"]
    # Frame
    box_local(f"{name}_fr_top", 0, 0, h - frame_w * 0.5, w + 0.04, frame_d, frame_w, frame_mat)
    box_local(f"{name}_fr_l", -w * 0.5 + frame_w * 0.4, 0, h * 0.5, frame_w, frame_d, h, frame_mat)
    box_local(f"{name}_fr_r", w * 0.5 - frame_w * 0.4, 0, h * 0.5, frame_w, frame_d, h, frame_mat)

    leaf_w = w - frame_w * 1.4
    leaf_h = h - frame_w - 0.015
    if is_entrance:
        # Solid modern oak + dark trim entrance door + brushed brass vertical pull bar
        box_local(f"{name}_leaf", 0, 0, leaf_h * 0.5 + 0.01, leaf_w, 0.065, leaf_h, mats["wood_oak"], bevel=0.006)
        # Architectural decorative grooves / vertical glass slit
        box_local(f"{name}_slit", -leaf_w * 0.22, 0, leaf_h * 0.52, 0.10, 0.072, leaf_h * 0.72, mats["glass"], bevel=0.0)
        # Vertical brushed brass pull handle (exterior + interior)
        for sgn in (-1, 1):
            box_local(f"{name}_handle_{sgn}", leaf_w * 0.30, sgn * 0.07, 1.08, 0.025, 0.025, 0.75, mats["brass"], bevel=0.004)
        # Stone threshold
        box_local(f"{name}_thresh", 0, out_sign * 0.05, 0.015, w + 0.16, wall_t + 0.16, 0.03, mats["travertine"])
    else:
        # Interior wooden door swung slightly ajar (28 deg) so 3D cutaway looks alive!
        ajar = math.radians(28.0)
        hinge_x = -leaf_w * 0.5
        mid_x = hinge_x + math.cos(ajar) * (leaf_w * 0.5)
        mid_y = -out_sign * math.sin(ajar) * (leaf_w * 0.5)
        box_local(f"{name}_leaf", mid_x, mid_y, leaf_h * 0.5 + 0.01, leaf_w, 0.045, leaf_h, mats["wood_oak"], extra_rot_z=-out_sign * ajar, bevel=0.004)


# ---------------------------------------------------------------------------
# Entrance Porch, Canopy, Steps, Glass Railings & Warm Sconces
# ---------------------------------------------------------------------------
def build_entrance_porch(ent, plinth_h, mats, col_ext, lights_list):
    if not ent:
        return
    cx, cy = ent["pos"]
    nx, ny = ent["normal"]
    angle = ent["angle"]
    ca, sa = math.cos(angle), math.sin(angle)
    out_sign = 1.0 if (-sa * nx + ca * ny) >= 0 else -1.0

    porch_w = max(2.4, ent["width"] + 1.4)
    porch_d = 1.75
    z_top = plinth_h

    def place(sub, lx, ly, lz, sx, sy, sz, mat, bevel=0.008):
        wx = cx + lx * ca - ly * sa
        wy = cy + lx * sa + ly * ca
        return make_box(sub, (sx, sy, sz), (wx, wy, lz), mat=mat, col=col_ext, rotation=(0.0, 0.0, angle), bevel=bevel)

    # Main porch deck slab
    place("Porch_Slab", 0, out_sign * (porch_d * 0.5 + 0.12), z_top * 0.5, porch_w, porch_d, z_top, mats["travertine"])

    # 3 wide architectural steps down to lawn with recessed warm step LED strips!
    n_steps = 3
    step_h = z_top / n_steps
    step_d = 0.34
    for i in range(n_steps):
        st_y = out_sign * (porch_d + 0.12 + step_d * (i + 0.5))
        st_z = (n_steps - 1 - i) * step_h + step_h * 0.5
        place(f"Porch_Step_{i}", 0, st_y, st_z * 0.5 + (n_steps - 1 - i) * step_h * 0.5, porch_w * 0.86, step_d, (n_steps - i) * step_h, mats["travertine"])
        # Warm under-tread LED strip
        led_y = out_sign * (porch_d + 0.12 + step_d * (i + 0.96))
        led_z = (n_steps - i) * step_h - 0.025
        place(f"Porch_StepLED_{i}", 0, led_y, led_z, porch_w * 0.78, 0.025, 0.018, mats["warm_led"], bevel=0.0)

    # Tempered glass side railings with dark metal posts
    for side_s, tag in ((-1, "L"), (1, "R")):
        rx = side_s * (porch_w * 0.5 - 0.06)
        place(f"Porch_GlassRail_{tag}", rx, out_sign * (porch_d * 0.5 + 0.12), z_top + 0.52, 0.022, porch_d - 0.15, 0.92, mats["glass"], bevel=0.0)
        place(f"Porch_TopRail_{tag}", rx, out_sign * (porch_d * 0.5 + 0.12), z_top + 1.00, 0.045, porch_d, 0.04, mats["dark_metal"])
        place(f"Porch_Post_{tag}", rx, out_sign * (porch_d + 0.06), z_top + 0.50, 0.055, 0.055, 1.02, mats["dark_metal"])

    # Cantilevered modern canopy above entrance door + recessed soffit LED
    canopy_z = z_top + ent["height"] + 0.24
    place("Porch_Canopy", 0, out_sign * (porch_d * 0.52), canopy_z, porch_w + 0.30, porch_d * 1.05, 0.14, mats["dark_metal"])
    place("Porch_CanopySoffit", 0, out_sign * (porch_d * 0.50), canopy_z - 0.075, porch_w + 0.14, porch_d * 0.92, 0.02, mats["wood_oak"])
    place("Porch_CanopyLED", 0, out_sign * (porch_d * 0.85), canopy_z - 0.09, porch_w * 0.82, 0.035, 0.015, mats["warm_led"], bevel=0.0)

    # Two warm architectural wall sconces flanking the entrance door
    for side_s, tag in ((-1, "L"), (1, "R")):
        sx_l = side_s * (ent["width"] * 0.5 + 0.38)
        sy_l = out_sign * 0.22
        place(f"Porch_Sconce_{tag}", sx_l, sy_l, z_top + 1.65, 0.09, 0.11, 0.28, mats["dark_metal"])
        place(f"Porch_SconceGlow_{tag}", sx_l, sy_l, z_top + 1.65, 0.075, 0.09, 0.30, mats["warm_led"], bevel=0.0)
        wx = cx + sx_l * ca - (sy_l + out_sign * 0.12) * sa
        wy = cy + sx_l * sa + (sy_l + out_sign * 0.12) * ca
        ld = bpy.data.lights.new(f"Light_Porch_{tag}", type="POINT")
        ld.energy = 85.0
        ld.color = (1.0, 0.74, 0.44)
        ld.shadow_soft_size = 0.25
        lo = bpy.data.objects.new(f"Light_Porch_{tag}", ld)
        lo.location = (wx, wy, z_top + 1.65)
        link_obj(lo, col_ext)
        lights_list.append(("exterior", lo, 85.0))


# ---------------------------------------------------------------------------
# Crafted Roof System (Tailored to all 13 evForm styles + Eave LEDs + Chimney)
# ---------------------------------------------------------------------------
def build_roof_system(L, W, H, plinth_h, roof_type, mats, col_roof):
    z_eave = plinth_h + H
    overhang = 0.68 if roof_type != "flat" else 0.55
    rx = L * 0.5 + overhang
    ry = W * 0.5 + overhang

    # Ceiling slab inside house (hidden automatically in cutaway render!)
    make_box("Ceiling_Slab", (L - 0.15, W - 0.15, 0.16), (0.0, 0.0, z_eave - 0.08), mat=mats["int_wall"], col=col_roof)

    # Wood-slat soffit underside + recessed warm eave LED strip all around the perimeter!
    make_box("Roof_Soffit", (rx * 2 - 0.08, ry * 2 - 0.08, 0.05), (0.0, 0.0, z_eave - 0.025), mat=mats["wood_oak"], col=col_roof)

    led_z = z_eave - 0.055
    led_inset = 0.22
    make_box("EaveLED_S", (rx * 2 - led_inset * 2, 0.035, 0.015), (0, -ry + led_inset, led_z), mat=mats["warm_led"], col=col_roof)
    make_box("EaveLED_N", (rx * 2 - led_inset * 2, 0.035, 0.015), (0, ry - led_inset, led_z), mat=mats["warm_led"], col=col_roof)
    make_box("EaveLED_W", (0.035, ry * 2 - led_inset * 2, 0.015), (-rx + led_inset, 0, led_z), mat=mats["warm_led"], col=col_roof)
    make_box("EaveLED_E", (0.035, ry * 2 - led_inset * 2, 0.015), (rx - led_inset, 0, led_z), mat=mats["warm_led"], col=col_roof)

    # Fascia perimeter trim
    fascia_h = 0.22
    make_box("Fascia_S", (rx * 2 + 0.04, 0.06, fascia_h), (0, -ry, z_eave + fascia_h * 0.4), mat=mats["dark_metal"], col=col_roof)
    make_box("Fascia_N", (rx * 2 + 0.04, 0.06, fascia_h), (0, ry, z_eave + fascia_h * 0.4), mat=mats["dark_metal"], col=col_roof)
    make_box("Fascia_W", (0.06, ry * 2 + 0.04, fascia_h), (-rx, 0, z_eave + fascia_h * 0.4), mat=mats["dark_metal"], col=col_roof)
    make_box("Fascia_E", (0.06, ry * 2 + 0.04, fascia_h), (rx, 0, z_eave + fascia_h * 0.4), mat=mats["dark_metal"], col=col_roof)

    if roof_type == "flat":
        # Modern 2027 cantilevered flat roof with parapet & dark metal coping
        make_box("Roof_FlatSlab", (rx * 2, ry * 2, 0.26), (0, 0, z_eave + 0.13), mat=mats["accent_plaster"], col=col_roof)
        par_h = 0.52
        par_t = 0.22
        make_box("Parapet_S", (L, par_t, par_h), (0, -W * 0.5 + par_t * 0.5, z_eave + 0.26 + par_h * 0.5), mat=mats["accent_plaster"], col=col_roof)
        make_box("Parapet_N", (L, par_t, par_h), (0, W * 0.5 - par_t * 0.5, z_eave + 0.26 + par_h * 0.5), mat=mats["accent_plaster"], col=col_roof)
        make_box("Parapet_W", (par_t, W, par_h), (-L * 0.5 + par_t * 0.5, 0, z_eave + 0.26 + par_h * 0.5), mat=mats["accent_plaster"], col=col_roof)
        make_box("Parapet_E", (par_t, W, par_h), (L * 0.5 - par_t * 0.5, 0, z_eave + 0.26 + par_h * 0.5), mat=mats["accent_plaster"], col=col_roof)
        # Dark metal coping cap
        cap_z = z_eave + 0.26 + par_h + 0.03
        make_box("ParapetCap_S", (L + 0.08, par_t + 0.08, 0.06), (0, -W * 0.5 + par_t * 0.5, cap_z), mat=mats["dark_metal"], col=col_roof)
        make_box("ParapetCap_N", (L + 0.08, par_t + 0.08, 0.06), (0, W * 0.5 - par_t * 0.5, cap_z), mat=mats["dark_metal"], col=col_roof)
        make_box("ParapetCap_W", (par_t + 0.08, W + 0.08, 0.06), (-L * 0.5 + par_t * 0.5, 0, cap_z), mat=mats["dark_metal"], col=col_roof)
        make_box("ParapetCap_E", (par_t + 0.08, W + 0.08, 0.06), (L * 0.5 - par_t * 0.5, 0, cap_z), mat=mats["dark_metal"], col=col_roof)
        return z_eave + 0.85

    elif roof_type == "steep":
        # Nordic / German steep gable roof (40 deg)
        pitch_h = min(rx, ry) * math.tan(math.radians(38.0))
        mesh = bpy.data.meshes.new("Roof_Gable")
        bm = bmesh.new()
        z0 = z_eave + 0.06
        z1 = z0 + pitch_h
        # 6 vertices for gable prism along X
        v0 = bm.verts.new((-rx, -ry, z0))
        v1 = bm.verts.new((rx, -ry, z0))
        v2 = bm.verts.new((rx, ry, z0))
        v3 = bm.verts.new((-rx, ry, z0))
        v4 = bm.verts.new((-rx, 0.0, z1))
        v5 = bm.verts.new((rx, 0.0, z1))
        bm.faces.new((v0, v1, v5, v4))
        bm.faces.new((v2, v3, v4, v5))
        bm.faces.new((v3, v0, v4))
        bm.faces.new((v1, v2, v5))
        bm.faces.new((v0, v3, v2, v1))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new("Roof_Gable", mesh)
        obj.data.materials.append(mats["roof"])
        link_obj(obj, col_roof)
        # Ridge cap
        make_box("Roof_RidgeCap", (rx * 2 + 0.08, 0.24, 0.16), (0, 0, z1 + 0.04), mat=mats["dark_metal"], col=col_roof, bevel=0.02)
        roof_peak = z1
    else:
        # Crafted Hipped Roof (tile / low / shingle)
        pitch_deg = 16.0 if roof_type == "low" else 26.0
        pitch_h = min(rx, ry) * math.tan(math.radians(pitch_deg))
        ridge_half = max(0.35, abs(rx - ry))
        mesh = bpy.data.meshes.new("Roof_Hip")
        bm = bmesh.new()
        z0 = z_eave + 0.06
        z1 = z0 + pitch_h
        v0 = bm.verts.new((-rx, -ry, z0))
        v1 = bm.verts.new((rx, -ry, z0))
        v2 = bm.verts.new((rx, ry, z0))
        v3 = bm.verts.new((-rx, ry, z0))
        if rx >= ry:
            v4 = bm.verts.new((-ridge_half, 0.0, z1))
            v5 = bm.verts.new((ridge_half, 0.0, z1))
            bm.faces.new((v0, v1, v5, v4))
            bm.faces.new((v2, v3, v4, v5))
            bm.faces.new((v3, v0, v4))
            bm.faces.new((v1, v2, v5))
        else:
            v4 = bm.verts.new((0.0, -ridge_half, z1))
            v5 = bm.verts.new((0.0, ridge_half, z1))
            bm.faces.new((v0, v1, v4))
            bm.faces.new((v1, v2, v5, v4))
            bm.faces.new((v2, v3, v5))
            bm.faces.new((v3, v0, v4, v5))
        bm.faces.new((v0, v3, v2, v1))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new("Roof_Hip", mesh)
        obj.data.materials.append(mats["roof"])
        link_obj(obj, col_roof)

        # Top ridge cap + 4 dark-metal hip ridge caps along all 4 hip edges
        if rx >= ry:
            make_box("Roof_RidgeCap", (ridge_half * 2 + 0.16, 0.24, 0.16), (0, 0, z1 + 0.03), mat=mats["dark_metal"], col=col_roof, bevel=0.02)
            hip_edges = [
                (Vector((-rx, -ry, z0)), Vector((-ridge_half, 0.0, z1))),
                (Vector((-rx, ry, z0)), Vector((-ridge_half, 0.0, z1))),
                (Vector((rx, -ry, z0)), Vector((ridge_half, 0.0, z1))),
                (Vector((rx, ry, z0)), Vector((ridge_half, 0.0, z1))),
            ]
        else:
            make_box("Roof_RidgeCap", (0.24, ridge_half * 2 + 0.16, 0.16), (0, 0, z1 + 0.03), mat=mats["dark_metal"], col=col_roof, bevel=0.02)
            hip_edges = [
                (Vector((-rx, -ry, z0)), Vector((0.0, -ridge_half, z1))),
                (Vector((rx, -ry, z0)), Vector((0.0, -ridge_half, z1))),
                (Vector((rx, ry, z0)), Vector((0.0, ridge_half, z1))),
                (Vector((-rx, ry, z0)), Vector((0.0, ridge_half, z1))),
            ]
        for hi, (hp0, hp1) in enumerate(hip_edges):
            hvec = hp1 - hp0
            hlen = hvec.length + 0.08
            hmid = (hp0 + hp1) * 0.5 + Vector((0.0, 0.0, 0.035))
            hrot = hvec.normalized().to_track_quat("X", "Z").to_euler()
            make_box(f"Roof_HipCap_{hi}", (hlen, 0.18, 0.12), hmid, mat=mats["dark_metal"], col=col_roof, rotation=hrot, bevel=0.015)
        roof_peak = z1

    # Gutters & 4 corner downspouts
    make_box("Gutter_S", (rx * 2 + 0.12, 0.11, 0.09), (0, -ry - 0.07, z_eave + 0.03), mat=mats["dark_metal"], col=col_roof)
    make_box("Gutter_N", (rx * 2 + 0.12, 0.11, 0.09), (0, ry + 0.07, z_eave + 0.03), mat=mats["dark_metal"], col=col_roof)
    for sx in (-1, 1):
        for sy in (-1, 1):
            make_cylinder(
                f"Downspout_{sx}_{sy}", 0.042, H + plinth_h,
                (sx * (L * 0.5 + 0.08), sy * (W * 0.5 + 0.08), (H + plinth_h) * 0.5),
                mat=mats["dark_metal"], col=col_roof, segments=12
            )

    # Architectural Chimney with metal cap
    ch_x = -L * 0.24
    ch_y = W * 0.18
    ch_h = (roof_peak - z_eave) + 0.95
    make_box("Chimney_Body", (0.68, 0.68, ch_h), (ch_x, ch_y, z_eave + ch_h * 0.5), mat=mats["stone_plinth"], col=col_roof, bevel=0.015)
    make_box("Chimney_Cap", (0.86, 0.86, 0.08), (ch_x, ch_y, z_eave + ch_h + 0.18), mat=mats["dark_metal"], col=col_roof, bevel=0.01)
    for px in (-0.28, 0.28):
        for py in (-0.28, 0.28):
            make_box(f"Chimney_Post_{px}_{py}", (0.04, 0.04, 0.18), (ch_x + px, ch_y + py, z_eave + ch_h + 0.09), mat=mats["dark_metal"], col=col_roof)

    return roof_peak


# ---------------------------------------------------------------------------
# Interior Rooms, Procedural Furniture & Warm Pendant Lights
# ---------------------------------------------------------------------------
def build_interiors(L, W, H, plinth_h, row_fracs, col_fracs_per_row, mats, col_int, lights_list):
    z_fl = plinth_h + 0.01
    room_idx = 0
    rows = len(row_fracs) - 1
    for r in range(rows):
        svg_y0 = row_fracs[r] * W
        svg_y1 = row_fracs[r + 1] * W
        # Blender Y: North is +W/2 (svg_y=0), South is -W/2 (svg_y=W)
        by_n = W * 0.5 - svg_y0
        by_s = W * 0.5 - svg_y1
        cf = col_fracs_per_row[r]
        for c in range(len(cf) - 1):
            bx_w = cf[c] * L - L * 0.5
            bx_e = cf[c + 1] * L - L * 0.5
            rw = bx_e - bx_w
            rd = by_n - by_s
            rcx = (bx_w + bx_e) * 0.5
            rcy = (by_s + by_n) * 0.5

            # Hardwood / travertine room floor slab
            fl_mat = mats["wood_floor"] if room_idx % 3 != 2 else mats["travertine"]
            make_box(f"Floor_Room_{room_idx}", (max(0.5, rw - 0.18), max(0.5, rd - 0.18), 0.03), (rcx, rcy, plinth_h), mat=fl_mat, col=col_int)

            # Warm ceiling pendant lamp + Cycles interior light (glows through windows at dusk & night!)
            lamp_z = plinth_h + H - 0.55
            make_cylinder(f"LampCord_{room_idx}", 0.008, 0.48, (rcx, rcy, lamp_z + 0.24), mat=mats["dark_metal"], col=col_int, segments=8)
            make_cylinder(f"LampShade_{room_idx}", 0.22, 0.16, (rcx, rcy, lamp_z), mat=mats["warm_led"], col=col_int, segments=20)
            ld = bpy.data.lights.new(f"Light_Room_{room_idx}", type="POINT")
            ld.energy = 140.0
            ld.color = (1.0, 0.76, 0.46)
            ld.shadow_soft_size = 0.40
            lo = bpy.data.objects.new(f"Light_Room_{room_idx}", ld)
            lo.location = (rcx, rcy, lamp_z - 0.18)
            link_obj(lo, col_int)
            lights_list.append(("interior", lo, 140.0))

            # Clean modern furniture sized to room dimensions
            if rw >= 2.2 and rd >= 2.2:
                kind = room_idx % 4
                if kind == 0:
                    # Living room: woven rug + modern sofa + coffee table
                    make_box(f"Rug_{room_idx}", (min(rw * 0.62, 2.8), min(rd * 0.55, 2.1), 0.02), (rcx, rcy, z_fl + 0.01), mat=mats["rug"], col=col_int)
                    sofa_w = min(rw * 0.56, 2.3)
                    make_box(f"SofaBase_{room_idx}", (sofa_w, 0.86, 0.36), (rcx, rcy + rd * 0.18, z_fl + 0.22), mat=mats["sofa"], col=col_int, bevel=0.04)
                    make_box(f"SofaBack_{room_idx}", (sofa_w, 0.22, 0.46), (rcx, rcy + rd * 0.18 + 0.34, z_fl + 0.56), mat=mats["sofa"], col=col_int, bevel=0.04)
                    make_box(f"CoffeeTbl_{room_idx}", (1.15, 0.62, 0.06), (rcx, rcy - rd * 0.10, z_fl + 0.38), mat=mats["wood_oak"], col=col_int, bevel=0.01)
                    for lx in (-0.48, 0.48):
                        for ly in (-0.24, 0.24):
                            make_box(f"CoffeeLeg_{room_idx}_{lx}_{ly}", (0.04, 0.04, 0.36), (rcx + lx, rcy - rd * 0.10 + ly, z_fl + 0.18), mat=mats["dark_metal"], col=col_int)
                elif kind == 1:
                    # Bedroom: queen bed + headboard + 2 nightstands
                    bw = min(rw * 0.52, 1.85)
                    bd = min(rd * 0.58, 2.10)
                    make_box(f"BedFrame_{room_idx}", (bw + 0.10, bd + 0.10, 0.26), (rcx, rcy, z_fl + 0.14), mat=mats["wood_oak"], col=col_int, bevel=0.02)
                    make_box(f"BedMatt_{room_idx}", (bw, bd, 0.24), (rcx, rcy, z_fl + 0.38), mat=mats["linen"], col=col_int, bevel=0.04)
                    make_box(f"BedHead_{room_idx}", (bw + 0.16, 0.12, 0.95), (rcx, rcy + bd * 0.5 + 0.04, z_fl + 0.52), mat=mats["wood_oak"], col=col_int, bevel=0.02)
                    for sx in (-1, 1):
                        make_box(f"Nightstand_{room_idx}_{sx}", (0.44, 0.40, 0.46), (rcx + sx * (bw * 0.5 + 0.34), rcy + bd * 0.32, z_fl + 0.23), mat=mats["wood_oak"], col=col_int, bevel=0.01)
                elif kind == 2:
                    # Dining / Kitchen: oak dining table + 4 chairs
                    tw = min(rw * 0.50, 1.85)
                    td = min(rd * 0.36, 0.95)
                    make_box(f"DiningTop_{room_idx}", (tw, td, 0.06), (rcx, rcy, z_fl + 0.74), mat=mats["wood_oak"], col=col_int, bevel=0.012)
                    for lx in (-tw * 0.42, tw * 0.42):
                        for ly in (-td * 0.40, td * 0.40):
                            make_box(f"DiningLeg_{room_idx}_{lx}_{ly}", (0.06, 0.06, 0.72), (rcx + lx, rcy + ly, z_fl + 0.36), mat=mats["dark_metal"], col=col_int)
                    for sx in (-tw * 0.25, tw * 0.25):
                        for sy in (-1, 1):
                            make_box(f"Chair_{room_idx}_{sx}_{sy}", (0.42, 0.42, 0.45), (rcx + sx, rcy + sy * (td * 0.5 + 0.26), z_fl + 0.23), mat=mats["sofa"], col=col_int, bevel=0.02)
                else:
                    # Studio / Lounge: desk + chair + rug
                    make_box(f"StudyRug_{room_idx}", (min(rw * 0.55, 2.2), min(rd * 0.55, 1.8), 0.02), (rcx, rcy, z_fl + 0.01), mat=mats["rug"], col=col_int)
                    make_box(f"DeskTop_{room_idx}", (1.50, 0.72, 0.05), (rcx, rcy + 0.2, z_fl + 0.74), mat=mats["wood_oak"], col=col_int, bevel=0.01)
                    for lx in (-0.68, 0.68):
                        make_box(f"DeskLeg_{room_idx}_{lx}", (0.05, 0.66, 0.72), (rcx + lx, rcy + 0.2, z_fl + 0.36), mat=mats["dark_metal"], col=col_int)
            room_idx += 1


# ---------------------------------------------------------------------------
# Outdoor Wooden Terrace + Modern Pergola + Infinity Pool + Landscaping
# ---------------------------------------------------------------------------
def build_outdoor_living(L, W, plinth_h, include_pool, mats, col_yard, lights_list):
    fx = L * 0.5 + 9.0
    fy_n = W * 0.5 + (9.5 if include_pool else 6.5)
    fy_s = -W * 0.5 - 9.5
    fence_h = 1.45

    # 1. Expanded 240m x 240m Terrain with Subtle Procedural Rolling Hills outside r > 22m
    terrain_mesh = bpy.data.meshes.new("Terrain_240m")
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=72, y_segments=72, size=120.0)
    road_y_min = fy_s - 12.0
    road_y_max = fy_s + 1.5
    for v in bm.verts:
        vx, vy = v.co.x, v.co.y
        r = math.hypot(vx, vy)
        # Keep yard (r <= 22m) and neighborhood road corridor completely flat
        if r > 22.0 and not (road_y_min <= vy <= road_y_max):
            t = min(1.0, (r - 22.0) / 34.0)
            smooth = t * t * (3.0 - 2.0 * t)
            # Also taper smoothly away from road edges
            road_dist = min(abs(vy - road_y_min), abs(vy - road_y_max))
            road_t = min(1.0, road_dist / 10.0)
            road_smooth = road_t * road_t * (3.0 - 2.0 * road_t)
            hill = (
                1.9 * math.sin(vx * 0.045 + 0.6) * math.cos(vy * 0.040 - 0.3)
                + 1.15 * math.sin(vx * 0.085 - vy * 0.065 + 1.1)
                + 0.55 * math.cos(vx * 0.13 + vy * 0.11)
            )
            v.co.z = -0.08 + max(-0.35, hill + 1.35) * smooth * road_smooth
        else:
            v.co.z = -0.08
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(terrain_mesh)
    bm.free()
    terrain_obj = bpy.data.objects.new("Terrain_240m", terrain_mesh)
    terrain_obj.data.materials.append(mats["meadow"])
    for p in terrain_obj.data.polygons:
        p.use_smooth = True
    link_obj(terrain_obj, col_yard)

    # Crisp manicured yard lawn inside and just around the property perimeter
    yard_w = fx * 2.0 + 3.0
    yard_d = (fy_n - fy_s) + 2.5
    make_box("Ground_Lawn", (yard_w, yard_d, 0.12), (0.0, (fy_n + fy_s) * 0.5, -0.06), mat=mats["grass"], col=col_yard)

    # 1b. Neighborhood Concrete Sidewalk, Raised Curb & Asphalt Road with White Dashed Center Line
    sw_w = 1.9
    sw_y = fy_s - 0.15 - sw_w * 0.5
    make_box("Neighborhood_Sidewalk", (240.0, sw_w, 0.12), (0.0, sw_y, 0.02), mat=mats["sidewalk"], col=col_yard)
    make_box("Neighborhood_Curb", (240.0, 0.18, 0.16), (0.0, fy_s - 0.15 - sw_w - 0.09, 0.04), mat=mats["sidewalk"], col=col_yard, bevel=0.015)

    road_w = 7.4
    road_y = fy_s - 0.15 - sw_w - 0.18 - road_w * 0.5
    make_box("Neighborhood_Asphalt", (240.0, road_w, 0.10), (0.0, road_y, -0.03), mat=mats["asphalt"], col=col_yard)
    # Shoulder edge lines
    make_box("Road_Edge_N", (236.0, 0.11, 0.012), (0.0, road_y + road_w * 0.45, 0.022), mat=mats["road_paint"], col=col_yard)
    make_box("Road_Edge_S", (236.0, 0.11, 0.012), (0.0, road_y - road_w * 0.45, 0.022), mat=mats["road_paint"], col=col_yard)
    # White dashed center line
    for dx_line in range(-110, 112, 7):
        make_box(f"Road_Dash_{dx_line}", (3.2, 0.14, 0.012), (float(dx_line), road_y, 0.022), mat=mats["road_paint"], col=col_yard)

    # 2. Perimeter Concrete Walkway Apron around the house
    make_box("House_Apron", (L + 2.0, W + 2.0, 0.08), (0.0, 0.0, 0.04), mat=mats["travertine"], col=col_yard, bevel=0.01)

    # 3. Front Driveway & Stone Paver Path (South side, -Y, extending through gate to sidewalk)
    path_y0 = -W * 0.5 - 1.0
    path_y1 = fy_s - 0.25
    path_len = abs(path_y0 - path_y1)
    make_box("Front_Path", (2.6, path_len, 0.065), (0.0, (path_y0 + path_y1) * 0.5, 0.032), mat=mats["paver"], col=col_yard)
    # Concrete driveway apron over sidewalk to asphalt road
    make_box("Driveway_Apron", (3.6, sw_w + 0.55, 0.09), (0.0, sw_y - 0.05, 0.042), mat=mats["paver"], col=col_yard, bevel=0.01)

    # Architectural pathway bollard lights along the front path
    for i in range(4):
        by = -W * 0.5 - 2.4 - i * 1.95
        for sx in (-1.55, 1.55):
            make_box(f"Bollard_{i}_{sx}", (0.11, 0.11, 0.66), (sx, by, 0.33), mat=mats["dark_metal"], col=col_yard, bevel=0.01)
            make_box(f"BollardLED_{i}_{sx}", (0.115, 0.115, 0.11), (sx, by, 0.54), mat=mats["warm_led"], col=col_yard)
            if i % 2 == 0:
                ld = bpy.data.lights.new(f"Light_Bollard_{i}_{sx}", type="POINT")
                ld.energy = 28.0
                ld.color = (1.0, 0.72, 0.38)
                ld.shadow_soft_size = 0.15
                lo = bpy.data.objects.new(f"Light_Bollard_{i}_{sx}", ld)
                lo.location = (sx, by, 0.56)
                link_obj(lo, col_yard)
                lights_list.append(("exterior", lo, 28.0))

    # Neat Stone Planter Boxes with Ornamental Bushes along Front Walkway (low z < 0.85m, never blocks facade!)
    rng = random.Random(2027)
    planter_ys = [-W * 0.5 - 3.3, -W * 0.5 - 6.8]
    for pi, py_box in enumerate(planter_ys):
        for sx in (-2.25, 2.25):
            make_box(f"Planter_Base_{pi}_{sx}", (0.72, 1.65, 0.38), (sx, py_box, 0.19), mat=mats["stone_plinth"], col=col_yard, bevel=0.015)
            make_box(f"Planter_Cap_{pi}_{sx}", (0.78, 1.72, 0.05), (sx, py_box, 0.40), mat=mats["travertine"], col=col_yard, bevel=0.01)
            make_box(f"Planter_Soil_{pi}_{sx}", (0.60, 1.52, 0.06), (sx, py_box, 0.38), mat=mats["soil"], col=col_yard)
            for bi, by_off in enumerate((-0.44, 0.0, 0.44)):
                build_ornamental_bush(
                    f"Planter_Bush_{pi}_{sx}_{bi}",
                    (sx, py_box + by_off, 0.42),
                    0.26 + rng.uniform(-0.03, 0.04),
                    rng,
                    mats["foliage_sage"] if (pi + bi) % 2 == 0 else mats["foliage_olive"],
                    col_yard,
                )

    # 4. Outdoor Wooden Terrace / Deck + Modern Pergola (East side, +X)
    deck_w = 4.4
    deck_d = min(W * 0.78, 6.2)
    dx = L * 0.5 + deck_w * 0.5 + 0.15
    dy = 0.0
    deck_z = plinth_h * 0.65
    make_box("Terrace_Deck", (deck_w, deck_d, deck_z), (dx, dy, deck_z * 0.5), mat=mats["wood_deck"], col=col_yard, bevel=0.015)

    # Modern dark-steel & timber louvered pergola overhead
    perg_h = 2.85
    post_x = [dx - deck_w * 0.44, dx + deck_w * 0.44]
    post_y = [dy - deck_d * 0.44, dy + deck_d * 0.44]
    for ix, px in enumerate(post_x):
        for iy, py in enumerate(post_y):
            make_box(f"Pergola_Post_{ix}_{iy}", (0.13, 0.13, perg_h), (px, py, deck_z + perg_h * 0.5), mat=mats["dark_metal"], col=col_yard)
    beam_z = deck_z + perg_h
    make_box("Pergola_Beam_W", (0.14, deck_d * 0.94, 0.18), (post_x[0], dy, beam_z), mat=mats["dark_metal"], col=col_yard)
    make_box("Pergola_Beam_E", (0.14, deck_d * 0.94, 0.18), (post_x[1], dy, beam_z), mat=mats["dark_metal"], col=col_yard)
    make_box("Pergola_Beam_S", (deck_w * 0.94, 0.14, 0.18), (dx, post_y[0], beam_z), mat=mats["dark_metal"], col=col_yard)
    make_box("Pergola_Beam_N", (deck_w * 0.94, 0.14, 0.18), (dx, post_y[1], beam_z), mat=mats["dark_metal"], col=col_yard)
    make_box("Pergola_LED", (deck_w * 0.84, 0.03, 0.018), (dx, post_y[0], beam_z - 0.10), mat=mats["warm_led"], col=col_yard)
    n_louvers = 14
    for i in range(n_louvers):
        ly = post_y[0] + 0.25 + (post_y[1] - post_y[0] - 0.50) * (i / max(1, n_louvers - 1))
        make_box(f"Pergola_Slat_{i}", (deck_w * 0.86, 0.06, 0.12), (dx, ly, beam_z + 0.02), mat=mats["wood_oak"], col=col_yard)

    # Glass balustrade on East edge of deck
    make_box("Deck_Glass_E", (0.022, deck_d * 0.84, 0.88), (dx + deck_w * 0.46, dy, deck_z + 0.46), mat=mats["glass"], col=col_yard)
    make_box("Deck_Rail_E", (0.045, deck_d * 0.88, 0.04), (dx + deck_w * 0.46, dy, deck_z + 0.92), mat=mats["dark_metal"], col=col_yard)

    # 2 Modern Lounge Chairs + Side Table under Pergola
    for sy in (-1.05, 1.05):
        make_box(f"LoungeChair_Base_{sy}", (0.85, 0.82, 0.34), (dx, dy + sy, deck_z + 0.18), mat=mats["wood_oak"], col=col_yard, bevel=0.02)
        make_box(f"LoungeChair_Cush_{sy}", (0.78, 0.76, 0.16), (dx, dy + sy, deck_z + 0.42), mat=mats["linen"], col=col_yard, bevel=0.04)
        make_box(f"LoungeChair_Back_{sy}", (0.20, 0.76, 0.48), (dx + 0.32, dy + sy, deck_z + 0.62), mat=mats["linen"], col=col_yard, bevel=0.04)
    make_cylinder("Pergola_Table", 0.36, 0.46, (dx - 0.35, dy, deck_z + 0.23), mat=mats["travertine"], col=col_yard)

    pld = bpy.data.lights.new("Light_Pergola", type="POINT")
    pld.energy = 95.0
    pld.color = (1.0, 0.74, 0.42)
    pld.shadow_soft_size = 0.5
    plo = bpy.data.objects.new("Light_Pergola", pld)
    plo.location = (dx, dy, beam_z - 0.25)
    link_obj(plo, col_yard)
    lights_list.append(("exterior", plo, 95.0))

    # 5. Backyard Infinity-Style Swimming Pool + Sun Loungers & Umbrellas (North side, +Y)
    if include_pool:
        pool_w = min(max(5.8, L * 0.68), 9.2)
        pool_d = 4.0
        px = 0.0
        py = W * 0.5 + 4.5
        make_box("Pool_Deck", (pool_w + 3.0, pool_d + 3.0, 0.14), (px, py, 0.07), mat=mats["travertine"], col=col_yard, bevel=0.015)
        make_box("Pool_Basin", (pool_w, pool_d, 0.12), (px, py, 0.10), mat=mats["pool_tile"], col=col_yard)
        make_box("Pool_Water", (pool_w - 0.06, pool_d - 0.06, 0.08), (px, py, 0.18), mat=mats["pool_water"], col=col_yard)
        make_box("Pool_LED_N", (pool_w - 0.2, 0.05, 0.05), (px, py + pool_d * 0.5 - 0.06, 0.15), mat=mats["pool_led"], col=col_yard)
        make_box("Pool_LED_S", (pool_w - 0.2, 0.05, 0.05), (px, py - pool_d * 0.5 + 0.06, 0.15), mat=mats["pool_led"], col=col_yard)

        uld = bpy.data.lights.new("Light_PoolGlow", type="AREA")
        uld.shape = "RECTANGLE"
        uld.size = pool_w * 0.85
        uld.size_y = pool_d * 0.75
        uld.energy = 300.0
        uld.color = (0.12, 0.90, 0.97)
        ulo = bpy.data.objects.new("Light_PoolGlow", uld)
        ulo.location = (px, py, 0.28)
        ulo.rotation_euler = Euler((math.radians(180.0), 0.0, 0.0), "XYZ")
        link_obj(ulo, col_yard)
        lights_list.append(("pool", ulo, 300.0))

        # 3 Teak & Linen Poolside Sun Loungers along North coping deck
        for li, sx in enumerate((-2.3, 0.0, 2.3)):
            ly_l = py + pool_d * 0.5 + 0.88
            make_box(f"PoolLounger_Frame_{li}", (0.78, 1.98, 0.18), (px + sx, ly_l, 0.23), mat=mats["wood_oak"], col=col_yard, bevel=0.015)
            make_box(f"PoolLounger_Mat_{li}", (0.72, 1.38, 0.09), (px + sx, ly_l - 0.24, 0.36), mat=mats["linen"], col=col_yard, bevel=0.03)
            make_box(
                f"PoolLounger_Back_{li}", (0.72, 0.62, 0.09),
                (px + sx, ly_l + 0.66, 0.51),
                mat=mats["linen"], col=col_yard, rotation=(math.radians(-30.0), 0.0, 0.0), bevel=0.03
            )

        # 2 Architectural Poolside Patio Umbrellas
        for ui, ux in enumerate((-1.15, 1.15)):
            uy = py + pool_d * 0.5 + 1.05
            make_cylinder(f"Umbrella_Base_{ui}", 0.28, 0.08, (px + ux, uy, 0.18), mat=mats["dark_metal"], col=col_yard, segments=16)
            make_cylinder(f"Umbrella_Pole_{ui}", 0.032, 2.45, (px + ux, uy, 1.38), mat=mats["dark_metal"], col=col_yard, segments=12)
            # Octagonal shallow cone canopy
            u_mesh = bpy.data.meshes.new(f"Umbrella_Canopy_{ui}")
            ubm = bmesh.new()
            bmesh.ops.create_cone(ubm, cap_ends=True, cap_tris=False, segments=8, radius1=1.35, radius2=0.05, depth=0.38)
            ubm.to_mesh(u_mesh)
            ubm.free()
            u_obj = bpy.data.objects.new(f"Umbrella_Canopy_{ui}", u_mesh)
            u_obj.location = (px + ux, uy, 2.52)
            u_obj.data.materials.append(mats["umbrella"])
            link_obj(u_obj, col_yard)

    # 6. Sleek Modern Perimeter Fence + Modern Dark-Metal Sliding Gate
    make_box("Fence_N", (fx * 2, 0.22, fence_h), (0, fy_n, fence_h * 0.5), mat=mats["stone_plinth"], col=col_yard)
    make_box("Fence_W", (0.22, fy_n - fy_s, fence_h), (-fx, (fy_n + fy_s) * 0.5, fence_h * 0.5), mat=mats["stone_plinth"], col=col_yard)
    make_box("Fence_E", (0.22, fy_n - fy_s, fence_h), (fx, (fy_n + fy_s) * 0.5, fence_h * 0.5), mat=mats["stone_plinth"], col=col_yard)
    gate_half = 2.05
    seg_w = fx - gate_half
    make_box("Fence_SL", (seg_w, 0.22, fence_h * 0.85), (-gate_half - seg_w * 0.5, fy_s, fence_h * 0.425), mat=mats["stone_plinth"], col=col_yard)
    make_box("Fence_SR", (seg_w, 0.22, fence_h * 0.85), (gate_half + seg_w * 0.5, fy_s, fence_h * 0.425), mat=mats["stone_plinth"], col=col_yard)
    for sx in (-gate_half, gate_half):
        make_box(f"GatePillar_{sx}", (0.48, 0.48, fence_h + 0.35), (sx, fy_s, (fence_h + 0.35) * 0.5), mat=mats["stone_plinth"], col=col_yard, bevel=0.02)
        make_box(f"GatePillarCap_{sx}", (0.54, 0.54, 0.06), (sx, fy_s, fence_h + 0.38), mat=mats["dark_metal"], col=col_yard, bevel=0.01)
        make_box(f"GatePillarLED_{sx}", (0.44, 0.44, 0.03), (sx, fy_s, fence_h + 0.33), mat=mats["warm_led"], col=col_yard)

    # Modern dark-metal horizontal louvered sliding gate aligned with front stone walkway (slid slightly open for welcoming look)
    gate_w = gate_half * 2.0 - 0.16
    gate_h = fence_h * 0.88
    gate_x = -0.65  # slid slightly left on its steel rail
    gate_y = fy_s + 0.16
    make_box("Gate_Track", (gate_w * 1.9, 0.06, 0.03), (-gate_w * 0.35, gate_y, 0.015), mat=mats["dark_metal"], col=col_yard)
    make_box("Gate_Frame_T", (gate_w, 0.07, 0.07), (gate_x, gate_y, gate_h), mat=mats["dark_metal"], col=col_yard)
    make_box("Gate_Frame_B", (gate_w, 0.07, 0.07), (gate_x, gate_y, 0.08), mat=mats["dark_metal"], col=col_yard)
    make_box("Gate_Frame_L", (0.07, 0.07, gate_h), (gate_x - gate_w * 0.5, gate_y, gate_h * 0.5 + 0.04), mat=mats["dark_metal"], col=col_yard)
    make_box("Gate_Frame_R", (0.07, 0.07, gate_h), (gate_x + gate_w * 0.5, gate_y, gate_h * 0.5 + 0.04), mat=mats["dark_metal"], col=col_yard)
    for gi in range(9):
        gz = 0.19 + gi * ((gate_h - 0.28) / 8.0)
        make_box(f"Gate_Slat_{gi}", (gate_w - 0.10, 0.035, 0.075), (gate_x, gate_y, gz), mat=mats["dark_metal"], col=col_yard, bevel=0.005)

    # 7. Detailed Architectural Trees & Mediterranean Cypresses
    # STRICT RULE: Placed ONLY behind house (y > W * 0.45) & far back corners,
    # keeping front SE/SW hero sightlines AND NE aerial pool sightline 100% clear!
    tree_spots = [
        (-L * 0.5 - 6.2, W * 0.5 + 5.2, 1.18),
        (-L * 0.5 - 6.6, W * 0.48, 1.02),
        (-3.6, fy_n - 1.6, 1.15),
        (3.6, fy_n - 1.7, 1.08),
        (L * 0.5 + 7.2, W * 0.48, 1.05),
    ]
    for idx, (tx, ty, sc) in enumerate(tree_spots):
        build_procedural_tree(f"Tree_{idx}", (tx, ty, 0.0), sc, rng, mats, col_yard)

    # Tall Slender Mediterranean Cypresses along North & West fences (keeping NE aerial corridor open!)
    cypress_spots = [
        (-fx + 1.2, fy_n - 1.1, 1.15),
        (-fx + 3.4, fy_n - 1.1, 1.02),
        (-fx + 5.8, fy_n - 1.1, 1.10),
        (0.0, fy_n - 1.1, 1.08),
        (5.6, fy_n - 1.1, 1.00),
        (-fx + 1.1, W * 0.5 + 4.0, 1.05),
        (-fx + 1.1, W * 0.5 + 1.5, 0.96),
        (fx - 1.1, W * 0.5 + 2.8, 1.02),
    ]
    for idx, (cx, cy, csc) in enumerate(cypress_spots):
        build_cypress_tree(f"Cypress_{idx}", (cx, cy, 0.0), csc, rng, mats, col_yard)

    # Low ruffled ornamental corner bushes tucked beside the rear & side house corners
    shrub_spots = [
        (-L * 0.5 - 1.35, -W * 0.5 - 0.75, 0.42),
        (L * 0.5 + 1.35, -W * 0.5 - 0.75, 0.40),
        (-L * 0.5 - 1.35, W * 0.5 + 0.95, 0.48),
        (L * 0.5 + 1.55, W * 0.5 + 1.10, 0.46),
    ]
    for idx, (sx, sy, sr) in enumerate(shrub_spots):
        build_ornamental_bush(
            f"Shrub_{idx}", (sx, sy, 0.0), sr, rng,
            mats["foliage_olive"] if idx % 2 == 0 else mats["foliage_sage"], col_yard
        )


def _add_ruffled_leaf_puff(bm, center, rad, rng):
    """Append a multi-frequency ruffled organic leaf cluster to an existing BMesh."""
    res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=rad)
    verts = res["verts"]
    px, py, pz = rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28)
    for v in verts:
        n = v.co.normalized() if v.co.length > 1e-6 else Vector((0.0, 0.0, 1.0))
        wave = (
            0.16 * math.sin(n.x * 5.5 + px) * math.cos(n.y * 5.2 + py)
            + 0.11 * math.sin(n.z * 6.8 + pz)
            + rng.uniform(-0.12, 0.12)
        )
        v.co.x *= 1.08 + wave
        v.co.y *= 1.08 + wave
        v.co.z *= 0.82 + wave * 0.8
        v.co += Vector(center)


def build_ornamental_bush(name, loc, radius, rng, mat, col):
    """Build a crisp multi-cluster ruffled ornamental shrub (no Play-Doh blobs)."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    n_puffs = 7
    for i in range(n_puffs):
        ang = (2.0 * math.pi * i / max(1, n_puffs - 1)) + rng.uniform(-0.25, 0.25)
        dist = 0.0 if i == 0 else radius * rng.uniform(0.38, 0.65)
        ox = math.cos(ang) * dist
        oy = math.sin(ang) * dist
        oz = radius * (0.68 if i == 0 else rng.uniform(0.38, 0.56))
        pr = radius * (0.62 if i == 0 else rng.uniform(0.42, 0.58))
        _add_ruffled_leaf_puff(bm, (ox, oy, oz), pr, rng)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = True
    link_obj(obj, col)


def build_procedural_tree(name, loc, scale, rng, mats, col):
    """Build a detailed architectural tree: tapered bark trunk, 5 angled secondary branches, and 24 ruffled leaf clusters in 3 natural green shades."""
    tx, ty, tz = loc
    trunk_h = 2.55 * scale

    # 1. Tapered bark trunk with subtle organic curve
    t_mesh = bpy.data.meshes.new(f"{name}_Trunk")
    tbm = bmesh.new()
    bmesh.ops.create_cone(
        tbm, cap_ends=True, cap_tris=False, segments=12,
        radius1=0.20 * scale, radius2=0.075 * scale, depth=trunk_h
    )
    lean_x = rng.uniform(-0.08, 0.08) * scale
    lean_y = rng.uniform(-0.08, 0.08) * scale
    for v in tbm.verts:
        frac = (v.co.z + trunk_h * 0.5) / max(0.01, trunk_h)
        v.co.x += lean_x * frac * frac
        v.co.y += lean_y * frac * frac
    tbm.to_mesh(t_mesh)
    tbm.free()
    t_obj = bpy.data.objects.new(f"{name}_Trunk", t_mesh)
    t_obj.location = (tx, ty, tz + trunk_h * 0.5)
    t_obj.data.materials.append(mats["bark"])
    for p in t_obj.data.polygons:
        p.use_smooth = True
    link_obj(t_obj, col)

    # 2. 5 Angled Secondary Branches radiating from upper trunk
    branch_tips = []
    n_branches = 5
    base_ang = rng.uniform(0.0, 2.0 * math.pi)
    for bi in range(n_branches):
        az = base_ang + (2.0 * math.pi * bi / n_branches) + rng.uniform(-0.28, 0.28)
        elev = math.radians(rng.uniform(32.0, 52.0))
        b_len = rng.uniform(1.15, 1.65) * scale
        z_start = trunk_h * rng.uniform(0.56, 0.86)
        p0 = Vector((lean_x * 0.6, lean_y * 0.6, z_start))
        bdir = Vector((math.cos(az) * math.cos(elev), math.sin(az) * math.cos(elev), math.sin(elev)))
        p1 = p0 + bdir * b_len
        branch_tips.append(p1)

        b_mesh = bpy.data.meshes.new(f"{name}_Branch_{bi}")
        bbm = bmesh.new()
        bmesh.ops.create_cone(
            bbm, cap_ends=True, cap_tris=False, segments=8,
            radius1=0.072 * scale, radius2=0.024 * scale, depth=b_len
        )
        bbm.to_mesh(b_mesh)
        bbm.free()
        b_obj = bpy.data.objects.new(f"{name}_Branch_{bi}", b_mesh)
        b_obj.location = Vector((tx, ty, tz)) + (p0 + p1) * 0.5
        b_obj.rotation_euler = bdir.normalized().to_track_quat("Z", "Y").to_euler()
        b_obj.data.materials.append(mats["bark"])
        for p in b_obj.data.polygons:
            p.use_smooth = True
        link_obj(b_obj, col)

    # 3. 24 Small Subdivided Ruffled Leaf Clusters grouped into 3 natural green shades (olive / emerald / sage)
    shade_keys = ["foliage_olive", "foliage_emerald", "foliage_sage"]
    shade_bms = [bmesh.new(), bmesh.new(), bmesh.new()]
    cluster_idx = 0

    # 3 clusters around each of the 5 branch tips = 15 clusters
    for tip in branch_tips:
        for sub in range(3):
            ox = tip.x + rng.uniform(-0.55, 0.55) * scale
            oy = tip.y + rng.uniform(-0.55, 0.55) * scale
            oz = tip.z + rng.uniform(-0.18, 0.52) * scale
            rad = rng.uniform(0.38, 0.62) * scale
            _add_ruffled_leaf_puff(shade_bms[cluster_idx % 3], (ox, oy, oz), rad, rng)
            cluster_idx += 1

    # 9 upper crown dome clusters for lush architectural silhouette = 24 total clusters
    for ci in range(9):
        az = (2.0 * math.pi * ci / 9.0) + rng.uniform(-0.25, 0.25)
        dist = rng.uniform(0.0, 0.95) * scale if ci > 0 else 0.0
        ox = lean_x + math.cos(az) * dist
        oy = lean_y + math.sin(az) * dist
        oz = trunk_h + rng.uniform(0.55, 1.48) * scale
        rad = rng.uniform(0.42, 0.66) * scale
        _add_ruffled_leaf_puff(shade_bms[cluster_idx % 3], (ox, oy, oz), rad, rng)
        cluster_idx += 1

    for si, skey in enumerate(shade_keys):
        cmesh = bpy.data.meshes.new(f"{name}_Leaves_{si}")
        bmesh.ops.recalc_face_normals(shade_bms[si], faces=shade_bms[si].faces)
        shade_bms[si].to_mesh(cmesh)
        shade_bms[si].free()
        cobj = bpy.data.objects.new(f"{name}_Leaves_{si}", cmesh)
        cobj.location = (tx, ty, tz)
        cobj.data.materials.append(mats[skey])
        for p in cobj.data.polygons:
            p.use_smooth = True
        link_obj(cobj, col)


def build_cypress_tree(name, loc, scale, rng, mats, col):
    """Build a tall slender Mediterranean cypress tree with layered ruffled foliage tiers."""
    tx, ty, tz = loc
    trunk_h = 1.15 * scale
    make_cylinder(f"{name}_Trunk", 0.075 * scale, trunk_h, (tx, ty, tz + trunk_h * 0.5), mat=mats["bark"], col=col, segments=10)

    cmesh = bpy.data.meshes.new(f"{name}_Foliage")
    bm = bmesh.new()
    n_tiers = 11
    total_h = 5.2 * scale
    for ti in range(n_tiers):
        frac = ti / float(n_tiers - 1)
        z_t = 0.85 * scale + frac * total_h
        # Slender flame profile: widest around 25-35%, tapering smoothly to a fine tip
        profile = math.sin(math.pi * (0.14 + 0.84 * frac)) ** 0.72 * (1.0 - 0.55 * frac)
        rad = max(0.14 * scale, 0.58 * scale * profile)
        ox = rng.uniform(-0.06, 0.06) * scale
        oy = rng.uniform(-0.06, 0.06) * scale
        res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=rad)
        for v in res["verts"]:
            v.co.x *= 1.0 + rng.uniform(-0.18, 0.18)
            v.co.y *= 1.0 + rng.uniform(-0.18, 0.18)
            v.co.z *= 1.55 + rng.uniform(-0.15, 0.15)
            v.co += Vector((ox, oy, z_t))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(cmesh)
    bm.free()
    cobj = bpy.data.objects.new(f"{name}_Foliage", cmesh)
    cobj.location = (tx, ty, tz)
    cobj.data.materials.append(mats["foliage_cypress"])
    for p in cobj.data.polygons:
        p.use_smooth = True
    link_obj(cobj, col)


# ---------------------------------------------------------------------------
# World Lighting: Real Poly Haven CC0 HDRI with Automatic Nishita Sky Fallback
# ---------------------------------------------------------------------------
def configure_world(scene, mode, hdri_path="", sun_rot_z_deg=35.0):
    """
    mode: 'day' | 'sunset' | 'night' | 'cutaway'
    Uses Poly Haven CC0 .hdr/.exr if path exists; falls back cleanly to Nishita Sky!
    """
    if scene.world is None:
        scene.world = bpy.data.worlds.new("World")
    w = scene.world
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    out.location = (500, 0)
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.location = (250, 0)
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    use_hdri = bool(hdri_path) and os.path.isfile(hdri_path) and mode != "cutaway"
    if use_hdri:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(sun_rot_z_deg))
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        img = bpy.data.images.load(hdri_path, check_existing=True)
        env.image = img
        nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
        nt.links.new(env.outputs["Color"], bg.inputs["Color"])
        if mode == "day":
            bg.inputs["Strength"].default_value = 0.90
            scene.view_settings.exposure = 0.0
        elif mode == "sunset":
            bg.inputs["Strength"].default_value = 0.78
            scene.view_settings.exposure = 0.0
        elif mode == "night":
            bg.inputs["Strength"].default_value = 0.34
            scene.view_settings.exposure = 0.0
    else:
        sky = nt.nodes.new("ShaderNodeTexSky")
        sky.sky_type = "NISHITA"
        sky.sun_disc = True
        sky.sun_rotation = math.radians(sun_rot_z_deg)
        nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
        if mode == "cutaway":
            sky.sun_elevation = math.radians(52.0)
            sky.air_density = 1.1
            sky.dust_density = 1.0
            bg.inputs["Strength"].default_value = 0.22
            scene.view_settings.exposure = -0.75
        elif mode == "day":
            sky.sun_elevation = math.radians(38.0)
            sky.air_density = 1.1
            sky.dust_density = 1.0
            bg.inputs["Strength"].default_value = 0.30
            scene.view_settings.exposure = 0.0
        elif mode == "sunset":
            sky.sun_elevation = math.radians(11.0)
            sky.air_density = 1.6
            sky.dust_density = 2.2
            bg.inputs["Strength"].default_value = 0.42
            scene.view_settings.exposure = 0.0
        elif mode == "night":
            sky.sun_elevation = math.radians(-5.0)
            sky.air_density = 1.8
            sky.dust_density = 1.0
            bg.inputs["Strength"].default_value = 0.14
            scene.view_settings.exposure = 0.0


def set_lighting_mood(mode, mats, lights_list):
    """Dynamically scale warm architectural LEDs, interior lamps, pool glow, and golden-hour raking sun per mood."""
    if mode == "cutaway":
        set_emission_strength(mats["warm_led"], 1.0)
        set_emission_strength(mats["pool_led"], 3.5)
        mult_int, mult_ext, mult_pool, mult_sun = 0.15, 0.05, 0.30, 0.0
    elif mode == "day":
        set_emission_strength(mats["warm_led"], 1.5)
        set_emission_strength(mats["pool_led"], 5.5)
        mult_int, mult_ext, mult_pool, mult_sun = 0.25, 0.10, 0.45, 0.0
    elif mode == "sunset":
        set_emission_strength(mats["warm_led"], 11.0)
        set_emission_strength(mats["pool_led"], 12.0)
        mult_int, mult_ext, mult_pool, mult_sun = 1.35, 1.15, 1.10, 1.0
    else:  # night
        set_emission_strength(mats["warm_led"], 24.0)
        set_emission_strength(mats["pool_led"], 20.0)
        mult_int, mult_ext, mult_pool, mult_sun = 2.80, 2.50, 2.20, 0.0

    for group, lo, base_energy in lights_list:
        if group == "interior":
            m = mult_int
        elif group == "pool":
            m = mult_pool
        elif group == "sunset_sun":
            m = mult_sun
        else:
            m = mult_ext
        lo.data.energy = base_energy * m


# ---------------------------------------------------------------------------
# Camera Framing Helper (Auto-frames ANY house size cleanly!)
# ---------------------------------------------------------------------------
def create_camera(name, location, target, lens=35.0, use_dof=True, fstop=8.0, ortho_scale=None):
    cam_data = bpy.data.cameras.new(name)
    cam_obj = bpy.data.objects.new(name, cam_data)
    bpy.context.scene.collection.objects.link(cam_obj)
    cam_obj.location = Vector(location)

    direction = Vector(target) - Vector(location)
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

    if ortho_scale is not None:
        cam_data.type = "ORTHO"
        cam_data.ortho_scale = ortho_scale
        cam_data.dof.use_dof = False
    else:
        cam_data.type = "PERSP"
        cam_data.lens = lens
        cam_data.sensor_width = 36.0
        cam_data.dof.use_dof = use_dof
        if use_dof:
            cam_data.dof.focus_distance = direction.length
            cam_data.dof.aperture_fstop = fstop
    cam_data.clip_start = 0.1
    cam_data.clip_end = 500.0
    return cam_obj


# ---------------------------------------------------------------------------
# Main Pipeline
# ---------------------------------------------------------------------------
def main():
    t0 = time.time()
    args = parse_args()
    os.makedirs(args.outdir, exist_ok=True)

    with open(args.input, "r", encoding="utf-8") as f:
        data = json.load(f)

    fields = data.get("fields", {})
    plan = data.get("plan", {})

    L = max(4.0, float(fields.get("uzunluq", 13.0)))
    W = max(4.0, float(fields.get("en", 9.5)))
    H = max(2.4, float(fields.get("hund", 3.2)))
    ev_form = fields.get("evForm", "az-brick")
    form_info = BUILD_FORMS.get(ev_form, BUILD_FORMS["az-brick"])

    divar_q = str(fields.get("divarQalinliq", "250"))
    wall_mm = float(fields.get("qalinliqFerdi", 250)) if divar_q == "ferdi" else float(divar_q)
    ext_t = max(0.15, min(0.60, wall_mm / 1000.0))
    int_t = 0.14

    k_uzun_m = float(fields.get("kUzun", 250)) / 1000.0
    k_hund_m = float(fields.get("kHund", 65)) / 1000.0
    tikis_m = float(fields.get("tikis", 10)) / 1000.0
    stage_slider = int(float(fields.get("stageSlider", 5)))
    use_plaster_finish = (stage_slider >= 4 and form_info["skin"] != "wood") or form_info["skin"] == "plaster"

    row_fracs = plan.get("rowFracs", [0.0, 0.5, 1.0])
    col_fracs_per_row = plan.get("colFracsPerRow", [[0.0, 0.5, 1.0], [0.0, 0.5, 1.0]])
    raw_items = plan.get("items", {})

    def items_for(wall_id, wall_len, is_ext=False):
        val = raw_items.get(wall_id)
        if not val:
            return []
        ops = val if isinstance(val, list) else [val]
        # Match Nibras Planner mount.ts facadeHoles(): if a wide exterior wall has only 1 entrance door,
        # add tasteful symmetrical flanking windows so the facade looks balanced!
        if is_ext and len(ops) == 1 and ops[0].get("type") == "door" and wall_len >= 6.5:
            d_off = float(ops[0].get("offset", 0.5))
            if 0.35 <= d_off <= 0.65:
                return [
                    {"type": "window", "width": 1.6, "height": 1.45, "isEntrance": False, "offset": 0.18},
                    ops[0],
                    {"type": "window", "width": 1.6, "height": 1.45, "isEntrance": False, "offset": 0.82},
                ]
        return ops

    # Reset scene & configure Cycles GPU + Compositor
    reset_scene()
    scene = bpy.context.scene
    gpu_used = configure_cycles_gpu(scene)
    setup_compositor(scene)

    col_house = get_collection("Nibras_House")
    col_walls = get_collection("Walls", col_house)
    col_details = get_collection("Doors_Windows", col_house)
    col_roof = get_collection("Roof_Ceiling", col_house)
    col_int = get_collection("Interiors", col_house)
    col_yard = get_collection("Yard_Landscape")

    mats = build_materials(form_info, k_uzun_m, k_hund_m, tikis_m, use_plaster_finish)
    lights_list = []

    # Foundation Plinth (+0.50m above lawn)
    plinth_h = 0.50
    make_box("Foundation_Plinth", (L + 0.16, W + 0.16, plinth_h), (0.0, 0.0, plinth_h * 0.5), mat=mats["stone_plinth"], col=col_walls, bevel=0.015)
    make_box("Plinth_Cap", (L + 0.24, W + 0.24, 0.06), (0.0, 0.0, plinth_h - 0.02), mat=mats["travertine"], col=col_walls, bevel=0.01)

    # Exterior Walls (exact SVG coordinate mapping: North=+W/2, South=-W/2, West=-L/2, East=+L/2)
    hx, hy = L * 0.5, W * 0.5
    ext_defs = [
        ("ext-N", (-hx, hy - ext_t * 0.5), (hx, hy - ext_t * 0.5), L),
        ("ext-S", (-hx, -hy + ext_t * 0.5), (hx, -hy + ext_t * 0.5), L),
        ("ext-W", (-hx + ext_t * 0.5, hy), (-hx + ext_t * 0.5, -hy), W),
        ("ext-E", (hx - ext_t * 0.5, hy), (hx - ext_t * 0.5, -hy), W),
    ]
    entrance_info = None
    for wid, p0, p1, wlen in ext_defs:
        ent = build_segmented_wall(
            wid, p0, p1, plinth_h, H, ext_t,
            items_for(wid, wlen, is_ext=True),
            mats["ext_wall"], mats, col_walls, col_details, is_exterior=True
        )
        if ent:
            entrance_info = ent

    # Interior Partition Walls (rowdiv-j and coldiv-r-c)
    rows = len(row_fracs) - 1
    for j in range(1, rows):
        by = W * 0.5 - row_fracs[j] * W
        wid = f"rowdiv-{j}"
        build_segmented_wall(
            wid, (-hx + ext_t, by), (hx - ext_t, by),
            plinth_h, H, int_t, items_for(wid, L - 2 * ext_t, is_ext=False),
            mats["int_wall"], mats, col_walls, col_details, is_exterior=False
        )

    for r in range(rows):
        by0 = W * 0.5 - row_fracs[r] * W
        by1 = W * 0.5 - row_fracs[r + 1] * W
        cf = col_fracs_per_row[r]
        for c in range(1, len(cf) - 1):
            bx = cf[c] * L - L * 0.5
            wid = f"coldiv-{r}-{c}"
            y_start = by0 - (ext_t if r == 0 else int_t * 0.5)
            y_end = by1 + (ext_t if r == rows - 1 else int_t * 0.5)
            build_segmented_wall(
                wid, (bx, y_start), (bx, y_end),
                plinth_h, H, int_t, items_for(wid, abs(y_start - y_end), is_ext=False),
                mats["int_wall"], mats, col_walls, col_details, is_exterior=False
            )

    # Entrance Porch, Roof System, Interiors & Outdoor Living
    build_entrance_porch(entrance_info, plinth_h, mats, col_details, lights_list)
    roof_peak = build_roof_system(L, W, H, plinth_h, form_info["roof"], mats, col_roof)
    build_interiors(L, W, H, plinth_h, row_fracs, col_fracs_per_row, mats, col_int, lights_list)
    include_pool = not args.no_pool
    build_outdoor_living(L, W, plinth_h, include_pool, mats, col_yard, lights_list)

    # Save .blend and export .glb before rendering
    blend_path = os.path.join(args.outdir, "nibras_house.blend")
    glb_path = os.path.join(args.outdir, "nibras_house.glb")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    try:
        bpy.ops.export_scene.gltf(filepath=glb_path, export_format="GLB", export_apply=True)
    except Exception as e:
        print(f"[WARN] GLB export warning: {e}")

    # Render Presets & Dynamic Bounding-Box Camera Math
    preset = QUALITY_PRESETS[args.quality]
    res_x, res_y = preset["res"]
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.cycles.samples = preset["samples"]

    radius = math.hypot(L * 0.5 + 3.0, W * 0.5 + 3.0)
    center_z = plinth_h + H * 0.48
    target = (0.8, 0.0, center_z)

    timings = {}

    def render_shot(filename, cam_obj, mode, hdri_path, sun_deg, samples=None):
        ts = time.time()
        scene.camera = cam_obj
        if samples is not None:
            scene.cycles.samples = samples
        configure_world(scene, mode, hdri_path=hdri_path, sun_rot_z_deg=sun_deg)
        set_lighting_mood(mode, mats, lights_list)
        out_path = os.path.join(args.outdir, filename)
        scene.render.filepath = out_path
        bpy.ops.render.render(write_still=True)
        dt = round(time.time() - ts, 2)
        timings[filename] = dt
        print(f"[OK] Rendered {filename} in {dt}s")

    # 1. Hero 3/4 Exterior Daylight (South-East looking at Entrance + Pergola)
    cam_hero = create_camera(
        "Cam_HeroDay",
        (radius * 1.15, -radius * 1.38, plinth_h + H * 0.85),
        target, lens=32.0, use_dof=True, fstop=8.0
    )
    render_shot("01_hero_day.png", cam_hero, "day", args.hdri_day, 35.0, preset["samples"])

    # Dedicated Warm Low-Angle Golden Hour SUN lamp (11° elevation raking across front brick + pergola louvers)
    gh_sun_data = bpy.data.lights.new("Sun_GoldenHour", type="SUN")
    gh_sun_data.energy = 4.2
    gh_sun_data.color = (1.0, 0.68, 0.38)
    gh_sun_data.angle = math.radians(1.6)
    gh_sun_obj = bpy.data.objects.new("Sun_GoldenHour", gh_sun_data)
    sun_from = Vector((0.84, -0.54, math.tan(math.radians(11.0)))).normalized()
    gh_sun_obj.rotation_euler = (-sun_from).to_track_quat("-Z", "Y").to_euler()
    link_obj(gh_sun_obj, col_yard)
    lights_list.append(("sunset_sun", gh_sun_obj, 4.2))

    # 2. Golden Hour Opposite 3/4 Angle (South-West warm sunset with dramatic raking sunlight)
    cam_sunset = create_camera(
        "Cam_GoldenHour",
        (-radius * 1.18, -radius * 1.35, plinth_h + H * 0.78),
        (0.0, 0.2, center_z), lens=32.0, use_dof=True, fstop=8.0
    )
    render_shot("02_golden_hour.png", cam_sunset, "sunset", args.hdri_sunset, 118.0, preset["samples"])

    # 3. Twilight / Night Lit (Warm interior + porch + eave LEDs + pergola + pool glow)
    cam_night = create_camera(
        "Cam_NightLit",
        (radius * 1.22, -radius * 1.28, plinth_h + H * 0.95),
        target, lens=30.0, use_dof=True, fstop=5.6
    )
    render_shot("03_night_lit.png", cam_night, "night", args.hdri_night, 45.0, preset["samples"])

    # 4. 3D Cutaway Floor Plan (Hide Roof & Ceiling collection, crisp balanced exposure!)
    col_roof.hide_render = True
    cam_cutaway = create_camera(
        "Cam_Cutaway3D",
        (-radius * 0.85, -radius * 1.05, plinth_h + H + max(L, W) * 1.08),
        (0.0, 0.0, plinth_h + 0.6),
        ortho_scale=max(L, W) * 1.55
    )
    render_shot("04_cutaway_3d.png", cam_cutaway, "cutaway", "", 40.0, preset["cutaway_samples"])
    col_roof.hide_render = False

    # 5. Aerial Drone Yard View — North-East / Rear-Right elevated 3/4 angle showcasing roof, pergola & glowing pool!
    cam_aerial = create_camera(
        "Cam_AerialYard",
        (radius * 1.45, radius * 1.25, roof_peak + max(L, W) * 0.72),
        (0.5, 0.8, plinth_h + 0.6),
        lens=28.0, use_dof=False
    )
    render_shot("05_aerial_yard.png", cam_aerial, "day", args.hdri_day, 35.0, preset["samples"])

    # 6. Silent 360° Drone Orbit Animation (MP4 with ZERO audio/music!)
    video_path = os.path.join(args.outdir, "06_drone_orbit.mp4")
    if not args.no_video and args.video_frames > 0:
        ts_vid = time.time()
        frames_dir = os.path.join(args.outdir, "orbit_frames")
        os.makedirs(frames_dir, exist_ok=True)
        vx, vy = preset["video_res"]
        scene.render.resolution_x = vx
        scene.render.resolution_y = vy
        scene.cycles.samples = preset["video_samples"]
        configure_world(scene, "sunset", hdri_path=args.hdri_sunset, sun_rot_z_deg=110.0)
        set_lighting_mood("sunset", mats, lights_list)

        cam_orbit = create_camera("Cam_Orbit", (radius * 1.55, 0.0, plinth_h + H * 1.45), (0.0, 0.4, center_z), lens=30.0, use_dof=False)
        scene.camera = cam_orbit

        orbit_r = radius * 1.62
        orbit_z = plinth_h + H * 1.48
        for f_idx in range(args.video_frames):
            theta = -math.pi * 0.35 + (2.0 * math.pi * f_idx / args.video_frames)
            cx_o = math.cos(theta) * orbit_r
            cy_o = math.sin(theta) * orbit_r
            cam_orbit.location = Vector((cx_o, cy_o, orbit_z))
            cam_orbit.rotation_euler = (Vector((0.0, 0.4, center_z)) - cam_orbit.location).to_track_quat("-Z", "Y").to_euler()
            scene.render.filepath = os.path.join(frames_dir, f"frame_{f_idx:04d}.png")
            bpy.ops.render.render(write_still=True)

        # Encode completely silent H.264 MP4 (-an guarantees NO audio stream / NO music)
        try:
            subprocess.run(
                [
                    "ffmpeg", "-y", "-framerate", "24",
                    "-i", os.path.join(frames_dir, "frame_%04d.png"),
                    "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-crf", "18", "-movflags", "+faststart",
                    video_path,
                ],
                check=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            print(f"[OK] Encoded silent 360° video: {video_path}")
        except Exception as e:
            print(f"[WARN] ffmpeg encoding skipped or failed: {e}")
        timings["06_drone_orbit.mp4"] = round(time.time() - ts_vid, 2)

    # Write summary.json
    files_info = {}
    for fn in sorted(os.listdir(args.outdir)):
        fp = os.path.join(args.outdir, fn)
        if os.path.isfile(fp):
            files_info[fn] = {"bytes": os.path.getsize(fp), "mb": round(os.path.getsize(fp) / (1024 * 1024), 2)}

    summary = {
        "schema": "nibras-planner-v1",
        "gpu": gpu_used,
        "quality": args.quality,
        "house": {
            "length_m": L,
            "width_m": W,
            "height_m": H,
            "area_m2": round(L * W, 2),
            "evForm": ev_form,
            "wall_thickness_mm": wall_mm,
            "rooms": plan.get("n", len(row_fracs) - 1),
            "include_pool": include_pool,
        },
        "timings_sec": timings,
        "total_sec": round(time.time() - t0, 2),
        "files": files_info,
    }
    with open(os.path.join(args.outdir, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    print(f"[DONE] Nibras Planner 3D finished in {summary['total_sec']}s on {gpu_used}")


if __name__ == "__main__":
    main()
