"""
materials/palette.py — Material definitions for DarianVille.

All materials use Principled BSDF for physically-based rendering.
"""

import bpy
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import config as C


def _principled(name, base_color, roughness=0.8, metallic=0.0,
                 specular=0.1, transmission=0.0, alpha=1.0):
    """
    Create (or retrieve) a Principled BSDF material by name.
    """
    if name in bpy.data.materials:
        return bpy.data.materials[name]

    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.blend_method = 'OPAQUE' if alpha >= 1.0 else 'BLEND'

    nt   = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF") or nt.nodes.new("ShaderNodeBsdfPrincipled")

    bsdf.inputs["Base Color"].default_value  = (*base_color, alpha)
    bsdf.inputs["Roughness"].default_value   = roughness
    bsdf.inputs["Metallic"].default_value    = metallic
    bsdf.inputs["Specular IOR Level"].default_value = specular
    # transmission
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = transmission
    elif "Transmission" in bsdf.inputs:
        bsdf.inputs["Transmission"].default_value = transmission

    out = nt.nodes.get("Material Output") or nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_all_materials():
    """
    Create the full material palette and store in bpy.data.materials.
    Returns a dict of name → material.
    """
    mats = {}

    # Concrete — façade walls, slabs, columns
    mats[C.MAT_CONCRETE] = _principled(
        C.MAT_CONCRETE,
        base_color=(0.72, 0.70, 0.68),
        roughness=0.92,
    )

    # Commercial glass — large ground-floor windows, inner-ring glazing
    mats[C.MAT_GLASS] = _principled(
        C.MAT_GLASS,
        base_color=(0.55, 0.75, 0.90),
        roughness=0.04,
        metallic=0.0,
        specular=0.8,
        transmission=0.90,
        alpha=0.15,
    )
    mats[C.MAT_GLASS].blend_method = 'BLEND'

    # Brick — residential floors 2-5 outer skin
    mats[C.MAT_BRICK] = _principled(
        C.MAT_BRICK,
        base_color=(0.62, 0.32, 0.23),
        roughness=0.88,
    )

    # Asphalt — parking surfaces, roads
    mats[C.MAT_ASPHALT] = _principled(
        C.MAT_ASPHALT,
        base_color=(0.12, 0.12, 0.12),
        roughness=0.97,
    )

    # Metal — railings, structural columns, RV garage frame
    mats[C.MAT_METAL] = _principled(
        C.MAT_METAL,
        base_color=(0.55, 0.56, 0.60),
        roughness=0.25,
        metallic=1.0,
        specular=0.9,
    )

    # Soil — farm ground plane and raised bed fill
    mats[C.MAT_SOIL] = _principled(
        C.MAT_SOIL,
        base_color=(0.30, 0.18, 0.08),
        roughness=1.0,
    )

    # Greenery — grass ground cover, leaves, tree canopy
    mats[C.MAT_GREENERY] = _principled(
        C.MAT_GREENERY,
        base_color=(0.10, 0.42, 0.12),
        roughness=1.0,
    )

    # Greenhouse glass — the central dome
    mats[C.MAT_GREENHOUSE] = _principled(
        C.MAT_GREENHOUSE,
        base_color=(0.80, 0.95, 0.85),
        roughness=0.02,
        specular=0.9,
        transmission=0.85,
        alpha=0.20,
    )
    mats[C.MAT_GREENHOUSE].blend_method = 'BLEND'

    # Wood — raised bed walls, interior finishes
    mats[C.MAT_WOOD] = _principled(
        C.MAT_WOOD,
        base_color=(0.55, 0.37, 0.18),
        roughness=0.82,
    )

    print(f"[materials] Created {len(mats)} materials.")
    return mats
