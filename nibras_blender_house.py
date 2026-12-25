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

    # 12. Lawn Grass (lush natural two-tone green)
    m, nt, bsdf, _ = new_mat("Mat_Grass")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 0.65
    noise.inputs["Detail"].default_value = 8.0
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    noise_fine = nt.nodes.new("ShaderNodeTexNoise")
    noise_fine.inputs["Scale"].default_value = 32.0
    noise_fine.inputs["Detail"].default_value = 10.0
    nt.links.new(tc.outputs["Object"], noise_fine.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.06, 0.16, 0.04, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (0.14, 0.28, 0.07, 1.0)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.35
    bump.inputs["Distance"].default_value = 0.04
    nt.links.new(noise_fine.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    set_bsdf_input(bsdf, "Roughness", 0.88)
    mats["grass"] = m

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

    # 14. Tree Bark & Foliage
    m, nt, bsdf, _ = new_mat("Mat_Bark")
    set_bsdf_input(bsdf, "Base Color", (0.15, 0.10, 0.07, 1.0))
    set_bsdf_input(bsdf, "Roughness", 0.90)
    mats["bark"] = m

    m, nt, bsdf, _ = new_mat("Mat_Foliage")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.04, 0.13, 0.03, 1.0)
    ramp.color_ramp.elements[1].color = (0.11, 0.25, 0.06, 1.0)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    set_bsdf_input(bsdf, "Roughness", 0.68)
    mats["foliage"] = m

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

        # Ridge cap beam
        if rx >= ry:
            make_box("Roof_RidgeCap", (ridge_half * 2 + 0.16, 0.24, 0.16), (0, 0, z1 + 0.03), mat=mats["dark_metal"], col=col_roof, bevel=0.02)
        else:
            make_box("Roof_RidgeCap", (0.24, ridge_half * 2 + 0.16, 0.16), (0, 0, z1 + 0.03), mat=mats["dark_metal"], col=col_roof, bevel=0.02)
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
    # 1. Ground Terrain (65m x 65m lush lawn)
    make_box("Ground_Lawn", (70.0, 70.0, 0.20), (0.0, 0.0, -0.10), mat=mats["grass"], col=col_yard)

    # 2. Perimeter Concrete Walkway Apron around the house
    make_box("House_Apron", (L + 2.0, W + 2.0, 0.08), (0.0, 0.0, 0.04), mat=mats["travertine"], col=col_yard, bevel=0.01)

    # 3. Front Driveway & Stone Paver Path (South side, -Y)
    path_len = 9.0
    make_box("Front_Path", (2.4, path_len, 0.06), (0.0, -W * 0.5 - 1.0 - path_len * 0.5, 0.03), mat=mats["paver"], col=col_yard)

    # Architectural pathway bollard lights along the front path!
    for i in range(4):
        by = -W * 0.5 - 2.6 - i * 2.1
        for sx in (-1.45, 1.45):
            make_box(f"Bollard_{i}_{sx}", (0.11, 0.11, 0.68), (sx, by, 0.34), mat=mats["dark_metal"], col=col_yard, bevel=0.01)
            make_box(f"BollardLED_{i}_{sx}", (0.115, 0.115, 0.12), (sx, by, 0.56), mat=mats["warm_led"], col=col_yard)
            if i % 2 == 0:
                ld = bpy.data.lights.new(f"Light_Bollard_{i}_{sx}", type="POINT")
                ld.energy = 28.0
                ld.color = (1.0, 0.72, 0.38)
                ld.shadow_soft_size = 0.15
                lo = bpy.data.objects.new(f"Light_Bollard_{i}_{sx}", ld)
                lo.location = (sx, by, 0.58)
                link_obj(lo, col_yard)
                lights_list.append(("exterior", lo, 28.0))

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
    # Perimeter top beams
    beam_z = deck_z + perg_h
    make_box("Pergola_Beam_W", (0.14, deck_d * 0.94, 0.18), (post_x[0], dy, beam_z), mat=mats["dark_metal"], col=col_yard)
    make_box("Pergola_Beam_E", (0.14, deck_d * 0.94, 0.18), (post_x[1], dy, beam_z), mat=mats["dark_metal"], col=col_yard)
    make_box("Pergola_Beam_S", (deck_w * 0.94, 0.14, 0.18), (dx, post_y[0], beam_z), mat=mats["dark_metal"], col=col_yard)
    make_box("Pergola_Beam_N", (deck_w * 0.94, 0.14, 0.18), (dx, post_y[1], beam_z), mat=mats["dark_metal"], col=col_yard)
    # Warm LED under pergola front/side beams
    make_box("Pergola_LED", (deck_w * 0.84, 0.03, 0.018), (dx, post_y[0], beam_z - 0.10), mat=mats["warm_led"], col=col_yard)
    # Timber louvers across pergola roof
    n_louvers = 14
    for i in range(n_louvers):
        ly = post_y[0] + 0.25 + (post_y[1] - post_y[0] - 0.50) * (i / max(1, n_louvers - 1))
        make_box(f"Pergola_Slat_{i}", (deck_w * 0.86, 0.06, 0.12), (dx, ly, beam_z + 0.02), mat=mats["wood_oak"], col=col_yard)

    # Glass balustrade on East & South edges of deck
    make_box("Deck_Glass_E", (0.022, deck_d * 0.84, 0.88), (dx + deck_w * 0.46, dy, deck_z + 0.46), mat=mats["glass"], col=col_yard)
    make_box("Deck_Rail_E", (0.045, deck_d * 0.88, 0.04), (dx + deck_w * 0.46, dy, deck_z + 0.92), mat=mats["dark_metal"], col=col_yard)

    # 2 Modern Lounge Chairs + Side Table under Pergola
    for sy in (-1.05, 1.05):
        make_box(f"LoungeChair_Base_{sy}", (0.85, 0.82, 0.34), (dx, dy + sy, deck_z + 0.18), mat=mats["wood_oak"], col=col_yard, bevel=0.02)
        make_box(f"LoungeChair_Cush_{sy}", (0.78, 0.76, 0.16), (dx, dy + sy, deck_z + 0.42), mat=mats["linen"], col=col_yard, bevel=0.04)
        make_box(f"LoungeChair_Back_{sy}", (0.20, 0.76, 0.48), (dx + 0.32, dy + sy, deck_z + 0.62), mat=mats["linen"], col=col_yard, bevel=0.04)
    make_cylinder("Pergola_Table", 0.36, 0.46, (dx - 0.35, dy, deck_z + 0.23), mat=mats["travertine"], col=col_yard)

    # Warm pergola area light
    pld = bpy.data.lights.new("Light_Pergola", type="POINT")
    pld.energy = 95.0
    pld.color = (1.0, 0.74, 0.42)
    pld.shadow_soft_size = 0.5
    plo = bpy.data.objects.new("Light_Pergola", pld)
    plo.location = (dx, dy, beam_z - 0.25)
    link_obj(plo, col_yard)
    lights_list.append(("exterior", plo, 95.0))

    # 5. Backyard Infinity-Style Swimming Pool (North side, +Y)
    if include_pool:
        pool_w = min(max(5.5, L * 0.65), 9.0)
        pool_d = 3.8
        px = 0.0
        py = W * 0.5 + 4.4
        # Travertine coping deck
        make_box("Pool_Deck", (pool_w + 2.4, pool_d + 2.4, 0.14), (px, py, 0.07), mat=mats["travertine"], col=col_yard, bevel=0.015)
        # Pool basin & water
        make_box("Pool_Basin", (pool_w, pool_d, 0.12), (px, py, 0.10), mat=mats["pool_tile"], col=col_yard)
        make_box("Pool_Water", (pool_w - 0.06, pool_d - 0.06, 0.08), (px, py, 0.18), mat=mats["pool_water"], col=col_yard)
        # Underwater turquoise LED strips along North & South pool walls
        make_box("Pool_LED_N", (pool_w - 0.2, 0.04, 0.04), (px, py + pool_d * 0.5 - 0.06, 0.15), mat=mats["pool_led"], col=col_yard)
        make_box("Pool_LED_S", (pool_w - 0.2, 0.04, 0.04), (px, py - pool_d * 0.5 + 0.06, 0.15), mat=mats["pool_led"], col=col_yard)

        # Underwater turquoise Area Light for dramatic twilight/night glow!
        uld = bpy.data.lights.new("Light_PoolGlow", type="AREA")
        uld.shape = "RECTANGLE"
        uld.size = pool_w * 0.8
        uld.size_y = pool_d * 0.7
        uld.energy = 260.0
        uld.color = (0.14, 0.90, 0.96)
        ulo = bpy.data.objects.new("Light_PoolGlow", uld)
        ulo.location = (px, py, 0.26)
        ulo.rotation_euler = Euler((math.radians(180.0), 0.0, 0.0), "XYZ")  # shine upward onto house/water
        link_obj(ulo, col_yard)
        lights_list.append(("pool", ulo, 260.0))

        # 2 Poolside Sun Loungers
        for sx in (-1.4, 1.4):
            make_box(f"PoolLounger_{sx}", (0.76, 1.95, 0.26), (px + sx, py + pool_d * 0.5 + 0.78, 0.24), mat=mats["linen"], col=col_yard, bevel=0.04)

    # 6. Sleek Modern Perimeter Fence (Stone base + dark metal slats)
    fx = L * 0.5 + 9.0
    fy_n = W * 0.5 + (9.5 if include_pool else 6.5)
    fy_s = -W * 0.5 - 9.5
    fence_h = 1.45
    # North, West, East fences
    make_box("Fence_N", (fx * 2, 0.22, fence_h), (0, fy_n, fence_h * 0.5), mat=mats["stone_plinth"], col=col_yard)
    make_box("Fence_W", (0.22, fy_n - fy_s, fence_h), (-fx, (fy_n + fy_s) * 0.5, fence_h * 0.5), mat=mats["stone_plinth"], col=col_yard)
    make_box("Fence_E", (0.22, fy_n - fy_s, fence_h), (fx, (fy_n + fy_s) * 0.5, fence_h * 0.5), mat=mats["stone_plinth"], col=col_yard)
    # South fence with driveway gate opening
    gate_half = 2.0
    seg_w = fx - gate_half
    make_box("Fence_SL", (seg_w, 0.22, fence_h * 0.85), (-gate_half - seg_w * 0.5, fy_s, fence_h * 0.425), mat=mats["stone_plinth"], col=col_yard)
    make_box("Fence_SR", (seg_w, 0.22, fence_h * 0.85), (gate_half + seg_w * 0.5, fy_s, fence_h * 0.425), mat=mats["stone_plinth"], col=col_yard)
    # Gate pillars
    for sx in (-gate_half, gate_half):
        make_box(f"GatePillar_{sx}", (0.48, 0.48, fence_h + 0.35), (sx, fy_s, (fence_h + 0.35) * 0.5), mat=mats["stone_plinth"], col=col_yard, bevel=0.02)

    # 7. Procedural Multi-Cluster Architectural Trees & Shrubs (placed outside hero sightlines!)
    rng = random.Random(2027)
    tree_spots = [
        (-L * 0.5 - 5.2, W * 0.5 + 3.8, 1.15),
        (-L * 0.5 - 6.0, -1.2, 1.00),
        (L * 0.5 + 6.8, W * 0.5 + 4.5, 1.25),
        (L * 0.5 + 7.2, -W * 0.5 - 4.8, 0.95),
        (-L * 0.5 - 5.8, -W * 0.5 - 5.5, 1.05),
        (-2.5, fy_n - 1.6, 1.30),
        (4.2, fy_n - 1.8, 1.10),
    ]
    for idx, (tx, ty, sc) in enumerate(tree_spots):
        build_procedural_tree(f"Tree_{idx}", (tx, ty, 0.0), sc, rng, mats, col_yard)

    # Sculpted ornamental bushes along house corners
    shrub_spots = [
        (-L * 0.5 - 1.4, -W * 0.5 - 0.8, 0.55),
        (L * 0.5 + 1.4, -W * 0.5 - 0.8, 0.52),
        (-L * 0.5 - 1.4, W * 0.5 + 0.9, 0.60),
        (L * 0.5 + 1.6, W * 0.5 + 1.1, 0.58),
    ]
    for idx, (sx, sy, sr) in enumerate(shrub_spots):
        mesh = bpy.data.meshes.new(f"Shrub_{idx}")
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=sr)
        for v in bm.verts:
            v.co.x *= 1.25 + rng.uniform(-0.12, 0.12)
            v.co.y *= 1.15 + rng.uniform(-0.12, 0.12)
            v.co.z *= 0.72 + rng.uniform(-0.08, 0.08)
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(f"Shrub_{idx}", mesh)
        obj.location = (sx, sy, sr * 0.52)
        obj.data.materials.append(mats["foliage"])
        for p in obj.data.polygons:
            p.use_smooth = True
        link_obj(obj, col_yard)


def build_procedural_tree(name, loc, scale, rng, mats, col):
    tx, ty, tz = loc
    trunk_h = 2.6 * scale
    make_cylinder(f"{name}_Trunk", 0.16 * scale, trunk_h, (tx, ty, tz + trunk_h * 0.5), mat=mats["bark"], col=col, segments=10)
    # 5 organic foliage clusters
    offsets = [
        (0.0, 0.0, trunk_h + 1.05 * scale, 1.45 * scale),
        (0.85 * scale, 0.45 * scale, trunk_h + 0.55 * scale, 1.05 * scale),
        (-0.80 * scale, 0.55 * scale, trunk_h + 0.60 * scale, 1.10 * scale),
        (0.45 * scale, -0.82 * scale, trunk_h + 0.50 * scale, 1.00 * scale),
        (-0.55 * scale, -0.70 * scale, trunk_h + 0.68 * scale, 0.98 * scale),
    ]
    for ci, (ox, oy, oz, rad) in enumerate(offsets):
        mesh = bpy.data.meshes.new(f"{name}_Crown_{ci}")
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=rad)
        for v in bm.verts:
            v.co.x *= 1.0 + rng.uniform(-0.14, 0.14)
            v.co.y *= 1.0 + rng.uniform(-0.14, 0.14)
            v.co.z *= 0.85 + rng.uniform(-0.12, 0.12)
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(f"{name}_Crown_{ci}", mesh)
        obj.location = (tx + ox, ty + oy, tz + oz)
        obj.data.materials.append(mats["foliage"])
        for p in obj.data.polygons:
            p.use_smooth = True
        link_obj(obj, col)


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
            bg.inputs["Strength"].default_value = 1.05
            scene.view_settings.exposure = -0.15
        elif mode == "sunset":
            bg.inputs["Strength"].default_value = 0.95
            scene.view_settings.exposure = 0.10
        elif mode == "night":
            bg.inputs["Strength"].default_value = 0.24
            scene.view_settings.exposure = 0.55
    else:
        sky = nt.nodes.new("ShaderNodeTexSky")
        sky.sky_type = "NISHITA"
        sky.sun_disc = True
        sky.sun_rotation = math.radians(sun_rot_z_deg)
        nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
        if mode == "day" or mode == "cutaway":
            sky.sun_elevation = math.radians(38.0 if mode == "day" else 52.0)
            sky.air_density = 1.1
            sky.dust_density = 1.0
            bg.inputs["Strength"].default_value = 0.35
            scene.view_settings.exposure = -0.25
        elif mode == "sunset":
            sky.sun_elevation = math.radians(7.0)
            sky.air_density = 1.6
            sky.dust_density = 2.2
            bg.inputs["Strength"].default_value = 0.45
            scene.view_settings.exposure = 0.0
        elif mode == "night":
            sky.sun_elevation = math.radians(-5.0)
            sky.air_density = 1.8
            sky.dust_density = 1.0
            bg.inputs["Strength"].default_value = 0.08
            scene.view_settings.exposure = 0.65


def set_lighting_mood(mode, mats, lights_list):
    """Dynamically scale warm architectural LEDs, interior lamps, and pool glow per mood."""
    if mode in ("day", "cutaway"):
        set_emission_strength(mats["warm_led"], 1.5)
        set_emission_strength(mats["pool_led"], 2.0)
        mult_int, mult_ext, mult_pool = 0.25, 0.10, 0.15
    elif mode == "sunset":
        set_emission_strength(mats["warm_led"], 10.0)
        set_emission_strength(mats["pool_led"], 11.0)
        mult_int, mult_ext, mult_pool = 1.25, 1.10, 1.00
    else:  # night
        set_emission_strength(mats["warm_led"], 18.0)
        set_emission_strength(mats["pool_led"], 16.0)
        mult_int, mult_ext, mult_pool = 2.10, 1.85, 1.65

    for group, lo, base_energy in lights_list:
        m = mult_int if group == "interior" else (mult_pool if group == "pool" else mult_ext)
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

    # 2. Golden Hour Opposite 3/4 Angle (South-West warm sunset)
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

    # 4. 3D Cutaway Floor Plan (Hide Roof & Ceiling collection!)
    col_roof.hide_render = True
    cam_cutaway = create_camera(
        "Cam_Cutaway3D",
        (-radius * 0.85, -radius * 1.05, plinth_h + H + max(L, W) * 1.08),
        (0.0, 0.0, plinth_h + 0.6),
        ortho_scale=max(L, W) * 1.55
    )
    render_shot("04_cutaway_3d.png", cam_cutaway, "cutaway", "", 40.0, preset["cutaway_samples"])
    col_roof.hide_render = False

    # 5. Aerial Drone Yard View (Shows full house, roof, pergola, trees, path & pool)
    cam_aerial = create_camera(
        "Cam_AerialYard",
        (radius * 1.35, -radius * 1.25, roof_peak + max(L, W) * 0.82),
        (0.6, 1.2 if include_pool else 0.0, plinth_h + 0.8),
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
