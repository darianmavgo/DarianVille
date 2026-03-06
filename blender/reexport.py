"""
reexport.py — Re-export darianville.glb with correct material settings for Chrome/model-viewer.
Run with: blender --background darianville.blend --python reexport.py
"""

import bpy
import os

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_GLB = os.path.join(SCRIPT_DIR, "darianville.glb")

# Fix blend mode for glass materials — model-viewer needs BLEND for transparent mats
for mat in bpy.data.materials:
    if mat is None:
        continue

    if "glass" in mat.name.lower():
        mat.blend_method = 'BLEND'
        mat.use_backface_culling = False
    else:
        mat.blend_method = 'OPAQUE'

    # Ensure Principled BSDF is connected to Material Output
    nt = mat.node_tree
    if nt is None:
        continue
    bsdf = nt.nodes.get("Principled BSDF")
    out  = nt.nodes.get("Material Output")
    if bsdf and out:
        linked = any(
            lnk.from_node == bsdf and lnk.to_node == out
            for lnk in nt.links
        )
        if not linked:
            nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

print(f"[reexport] Exporting GLB to {OUT_GLB} ...")

bpy.ops.export_scene.gltf(
    filepath                = OUT_GLB,
    export_format           = 'GLB',

    # Geometry
    use_selection           = False,
    export_apply            = True,          # apply modifiers

    # Materials
    export_materials        = 'EXPORT',      # include all materials
    export_vertex_color     = 'MATERIAL',    # correct param name in Blender 5.0
    export_normals          = True,
    export_texcoords        = True,

    # No lights/cameras — model-viewer supplies its own
    export_lights           = False,
    export_cameras          = False,

    # Orientation
    export_yup              = True,          # glTF is Y-up

    # No animation
    export_animations       = False,
)

print(f"[reexport] Done → {OUT_GLB}")
