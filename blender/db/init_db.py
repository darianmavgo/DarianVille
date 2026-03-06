"""
db/init_db.py — Create darianville.db (if needed) and seed it with:
  • Material palette (from config.py values)
  • Scene config constants
  • All mesh objects seeded from the running Blender scene

Run as a REGULAR Python script (not inside Blender):
    python3 db/init_db.py

It invokes Blender internally to extract object data.
"""

import sqlite3, os, subprocess, sys, json

DB_PATH     = os.path.join(os.path.dirname(__file__), "darianville.db")
SCHEMA_PATH = os.path.join(os.path.dirname(__file__), "schema.sql")
BLEND_PATH  = os.path.join(os.path.dirname(os.path.dirname(__file__)), "darianville.blend")
SCRIPT_DIR  = os.path.dirname(os.path.dirname(__file__))

# ── Materials ─────────────────────────────────────────────────────────────────
MATERIALS = [
    # name                    R     G     B     rough  metal  spec   trans  alpha
    ("mat_concrete",         0.72, 0.70, 0.68, 0.92,  0.00,  0.10,  0.00,  1.0),
    ("mat_glass",            0.55, 0.75, 0.90, 0.04,  0.00,  0.80,  0.90,  0.15),
    ("mat_brick",            0.62, 0.32, 0.23, 0.88,  0.00,  0.10,  0.00,  1.0),
    ("mat_asphalt",          0.12, 0.12, 0.12, 0.97,  0.00,  0.10,  0.00,  1.0),
    ("mat_metal",            0.55, 0.56, 0.60, 0.25,  1.00,  0.90,  0.00,  1.0),
    ("mat_soil",             0.30, 0.18, 0.08, 1.00,  0.00,  0.10,  0.00,  1.0),
    ("mat_greenery",         0.10, 0.42, 0.12, 1.00,  0.00,  0.10,  0.00,  1.0),
    ("mat_greenhouse_glass", 0.80, 0.95, 0.85, 0.02,  0.00,  0.90,  0.85,  0.20),
    ("mat_wood",             0.55, 0.37, 0.18, 0.82,  0.00,  0.10,  0.00,  1.0),
]

SCENE_CONFIG = {
    "ring_outer_radius":      "80.0",
    "ring_inner_radius":      "55.0",
    "ring_segments":          "32",
    "floor_height_commercial":"5.0",
    "floor_height_residential":"3.2",
    "num_stories":            "5",
    "rv_garage_width":        "40.0",
    "rv_garage_depth":        "60.0",
    "rv_garage_floors":       "2",
    "rv_floor_height":        "4.8",
    "farm_radius":            "53.0",
    "greenhouse_radius":      "10.0",
    "sun_energy":             "3.0",
    "camera_dist":            "250.0",
    "camera_height":          "120.0",
    "render_engine":          "CYCLES",
    "render_samples":         "64",
}


def init(db_path: str):
    conn = sqlite3.connect(db_path)
    c    = conn.cursor()

    with open(SCHEMA_PATH) as f:
        conn.executescript(f.read())

    # Materials
    c.executemany(
        """INSERT OR REPLACE INTO materials
           (name, base_r, base_g, base_b, roughness, metallic, specular, transmission, alpha)
           VALUES (?,?,?,?,?,?,?,?,?)""",
        MATERIALS
    )

    # Scene config
    c.executemany(
        "INSERT OR REPLACE INTO scene_config (key, value) VALUES (?,?)",
        list(SCENE_CONFIG.items())
    )

    conn.commit()
    print(f"[init_db] Schema created + {len(MATERIALS)} materials + {len(SCENE_CONFIG)} config keys seeded.")
    return conn


def seed_objects_from_blend(conn: sqlite3.Connection):
    """Run a Blender sub-process to dump all object data, then insert into DB."""
    dump_script = os.path.join(os.path.dirname(__file__), "_dump_objects.py")
    dump_json   = os.path.join(os.path.dirname(__file__), "_objects_dump.json")

    # Write helper Blender script
    with open(dump_script, "w") as f:
        f.write(f"""
import bpy, json, math

rows = []
for obj in bpy.data.objects:
    if obj.type != 'MESH':
        continue
    mat_name = None
    if obj.data.materials:
        mat_name = obj.data.materials[0].name if obj.data.materials[0] else None
    rows.append({{
        "name":    obj.name,
        "mesh":    "cube",          # approximation — actual mesh shape
        "pos_x":   obj.location.x,
        "pos_y":   obj.location.y,
        "pos_z":   obj.location.z,
        "rot_x":   math.degrees(obj.rotation_euler.x),
        "rot_y":   math.degrees(obj.rotation_euler.y),
        "rot_z":   math.degrees(obj.rotation_euler.z),
        "scale_x": obj.scale.x,
        "scale_y": obj.scale.y,
        "scale_z": obj.scale.z,
        "material": mat_name,
        "visible":  1 if obj.visible_get() else 0,
    }})

with open({repr(dump_json)}, "w") as out:
    json.dump(rows, out)
print(f"[dump] Wrote {{len(rows)}} objects to {dump_json}")
""")

    result = subprocess.run(
        ["blender", "--background", BLEND_PATH, "--python", dump_script],
        capture_output=True, text=True
    )
    if result.returncode != 0:
        print("[init_db] Blender dump failed:", result.stderr[-500:])
        return

    with open(dump_json) as f:
        rows = json.load(f)

    c = conn.cursor()
    c.executemany(
        """INSERT OR REPLACE INTO objects
           (name, mesh, pos_x, pos_y, pos_z, rot_x, rot_y, rot_z,
            scale_x, scale_y, scale_z, material, visible)
           VALUES (:name,:mesh,:pos_x,:pos_y,:pos_z,:rot_x,:rot_y,:rot_z,
                   :scale_x,:scale_y,:scale_z,:material,:visible)""",
        rows
    )
    conn.commit()
    os.unlink(dump_script)
    os.unlink(dump_json)
    print(f"[init_db] Seeded {len(rows)} objects from .blend into SQLite.")


if __name__ == "__main__":
    exists = os.path.exists(DB_PATH)
    conn   = init(DB_PATH)
    if not exists or "--reseed" in sys.argv:
        seed_objects_from_blend(conn)
    else:
        c = conn.cursor()
        c.execute("SELECT COUNT(*) FROM objects")
        n = c.fetchone()[0]
        if n == 0:
            seed_objects_from_blend(conn)
        else:
            print(f"[init_db] DB already has {n} objects — skipping seed. Use --reseed to force.")
    conn.close()
    print(f"[init_db] DB ready at {DB_PATH}")
