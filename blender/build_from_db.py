"""
build_from_db.py — Blender script: read SQLite → rebuild scene → export GLB.

Run with:
    blender --background --python build_from_db.py

Or triggered automatically by watcher.py on DB changes.
"""

import bpy
import sqlite3
import math
import os
import sys
import time

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH    = os.path.join(SCRIPT_DIR, "db", "darianville.db")
OUT_GLB    = os.path.join(SCRIPT_DIR, "darianville.glb")
OUT_BLEND  = os.path.join(SCRIPT_DIR, "darianville.blend")

if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)


# ── Helpers ───────────────────────────────────────────────────────────────────

def clear_scene():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    for block in list(bpy.data.meshes) + list(bpy.data.materials) + \
                 list(bpy.data.lights) + list(bpy.data.cameras):
        try:
            type(block).remove(block)
        except Exception:
            pass


def load_materials(conn) -> dict:
    """Read materials table → create Blender PBR materials. Returns name→mat dict."""
    mats = {}
    for row in conn.execute("SELECT * FROM materials"):
        name, r, g, b, roughness, metallic, specular, transmission, alpha = row

        if name in bpy.data.materials:
            mats[name] = bpy.data.materials[name]
            continue

        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        mat.blend_method = 'BLEND' if alpha < 1.0 else 'OPAQUE'

        nt   = mat.node_tree
        bsdf = nt.nodes.get("Principled BSDF") or nt.nodes.new("ShaderNodeBsdfPrincipled")
        out  = nt.nodes.get("Material Output") or nt.nodes.new("ShaderNodeOutputMaterial")

        bsdf.inputs["Base Color"].default_value  = (r, g, b, alpha)
        bsdf.inputs["Roughness"].default_value   = roughness
        bsdf.inputs["Metallic"].default_value    = metallic
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = specular
        if "Transmission Weight" in bsdf.inputs:
            bsdf.inputs["Transmission Weight"].default_value = transmission
        elif "Transmission" in bsdf.inputs:
            bsdf.inputs["Transmission"].default_value = transmission

        if not any(lnk.from_node == bsdf and lnk.to_node == out for lnk in nt.links):
            nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

        mats[name] = mat
        print(f"  [mat] {name}")

    return mats


def make_mesh_object(name: str, mesh_type: str) -> bpy.types.Object:
    """Create a primitive mesh object and return it."""
    mesh_type = mesh_type.lower()
    if mesh_type == "cylinder":
        bpy.ops.mesh.primitive_cylinder_add()
    elif mesh_type == "sphere":
        bpy.ops.mesh.primitive_uv_sphere_add()
    elif mesh_type == "torus":
        bpy.ops.mesh.primitive_torus_add()
    else:
        bpy.ops.mesh.primitive_cube_add()

    obj = bpy.context.active_object
    obj.name = name
    return obj


def build_scene_from_db(conn, mats: dict):
    """Read objects table and create Blender mesh objects."""
    query = """
        SELECT name, mesh, pos_x, pos_y, pos_z,
               rot_x, rot_y, rot_z,
               scale_x, scale_y, scale_z,
               material, visible
        FROM objects
        WHERE visible = 1
        ORDER BY id
    """
    count = 0
    for row in conn.execute(query):
        (name, mesh, px, py, pz,
         rx, ry, rz,
         sx, sy, sz,
         mat_name, _visible) = row

        obj = make_mesh_object(name, mesh)
        obj.location       = (px, py, pz)
        obj.rotation_euler = (math.radians(rx), math.radians(ry), math.radians(rz))
        obj.scale          = (sx, sy, sz)

        if mat_name and mat_name in mats:
            obj.data.materials.clear()
            obj.data.materials.append(mats[mat_name])

        count += 1

    print(f"[build_from_db] Created {count} objects.")
    return count


def setup_world_lighting(conn):
    """Simple world setup using scene_config values."""
    def cfg(key, default):
        row = conn.execute("SELECT value FROM scene_config WHERE key=?", (key,)).fetchone()
        return float(row[0]) if row else default

    sun_energy    = cfg("sun_energy",    3.0)
    camera_dist   = cfg("camera_dist",   250.0)
    camera_height = cfg("camera_height", 120.0)

    # Sun
    bpy.ops.object.light_add(type='SUN', location=(0, 0, 50))
    sun = bpy.context.active_object
    sun.name = "Sun"
    sun.data.energy = sun_energy
    sun.rotation_euler = (math.radians(45), 0, math.radians(45))

    # Camera
    bpy.ops.object.camera_add()
    cam = bpy.context.active_object
    cam.name = "Camera_Overview"
    angle = math.radians(45)
    cam.location = (
        camera_dist * math.cos(angle),
        camera_dist * math.sin(angle),
        camera_height,
    )
    dx, dy, dz = -cam.location
    pitch = math.atan2(-dz, math.sqrt(dx*dx + dy*dy))
    yaw   = math.atan2(dy, dx)
    cam.rotation_euler = (math.pi/2 + pitch, 0, yaw + math.pi/2)
    cam.data.lens = 35
    bpy.context.scene.camera = cam

    # World sky
    world = bpy.data.worlds.get("World") or bpy.data.worlds.new("World")
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    bg  = nt.nodes.new("ShaderNodeBackground")
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type     = 'MULTIPLE_SCATTERING'
    sky.sun_elevation = math.radians(30)
    sky.sun_rotation  = math.radians(45)
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def export_glb(conn, glb_path: str):
    bpy.ops.export_scene.gltf(
        filepath            = glb_path,
        export_format       = 'GLB',
        use_selection       = False,
        export_apply        = True,
        export_materials    = 'EXPORT',
        export_normals      = True,
        export_texcoords    = True,
        export_vertex_color = 'MATERIAL',
        export_lights       = False,
        export_cameras      = False,
        export_yup          = True,
        export_animations   = False,
    )
    print(f"[build_from_db] Exported → {glb_path}")

    # Log success
    now = time.time()
    conn.execute(
        "INSERT INTO rebuild_log (triggered_at, completed_at, status, message) VALUES (?,?,?,?)",
        (now, now, "success", f"Exported {glb_path}")
    )
    conn.commit()


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    print("\n" + "="*60)
    print("  DarianVille — Build from SQLite")
    print("="*60)

    if not os.path.exists(DB_PATH):
        print(f"[ERROR] DB not found at {DB_PATH}")
        print("  Run:  python3 db/init_db.py  first.")
        return

    conn = sqlite3.connect(DB_PATH)

    print("\n[1/4] Clearing scene ...")
    clear_scene()

    print("\n[2/4] Loading materials ...")
    mats = load_materials(conn)
    print(f"  → {len(mats)} materials loaded")

    print("\n[3/4] Building objects from DB ...")
    n = build_scene_from_db(conn, mats)

    print("\n[3.5/4] Setting up world / lighting / camera ...")
    setup_world_lighting(conn)

    print("\n[4/4] Exporting GLB ...")
    export_glb(conn, OUT_GLB)

    conn.close()
    print("\n" + "="*60)
    print(f"  Done! GLB → {OUT_GLB}")
    print("="*60)


main()
