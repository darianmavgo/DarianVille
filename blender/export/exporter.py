"""
export/exporter.py — Export the generated scene to GLTF (.glb) format.
"""

import bpy
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import config as C


def export_glb(filepath=None):
    """Export entire scene to GLB."""
    path = filepath or C.EXPORT_FILE
    bpy.ops.export_scene.gltf(
        filepath       = path,
        export_format  = 'GLB',
        use_selection  = False,
        export_apply   = True,
        export_lights  = True,
        export_cameras = True,
    )
    print(f"[export] Exported GLB → {path}")


def export_fbx(filepath=None):
    """Export entire scene to FBX."""
    path = filepath or C.EXPORT_FILE.replace(".glb", ".fbx")
    bpy.ops.export_scene.fbx(
        filepath       = path,
        use_selection  = False,
        apply_unit_scale = True,
        apply_scale_options = 'FBX_SCALE_ALL',
        mesh_smooth_type = 'FACE',
    )
    print(f"[export] Exported FBX → {path}")


def save_blend(filepath=None):
    """Save the .blend project file."""
    path = filepath or C.BLEND_FILE
    bpy.ops.wm.save_as_mainfile(filepath=path)
    print(f"[export] Saved .blend → {path}")
