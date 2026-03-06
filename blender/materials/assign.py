"""
materials/assign.py — Apply materials to scene objects by name convention.

Objects are tagged by naming prefix so assignment is data-driven:
  ring_commercial_*  → concrete lower + glass inner
  ring_residential_* → brick outer + concrete slab
  ring_parking_*     → concrete + asphalt + metal railings
  rv_garage_*        → concrete + metal
  farm_*             → soil / greenery / wood / greenhouse glass
"""

import bpy
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import config as C
from materials.palette import create_all_materials


# Prefix → material name mapping
RULES = [
    ("ring_commercial",   C.MAT_CONCRETE),
    ("ring_window",       C.MAT_GLASS),
    ("ring_residential",  C.MAT_BRICK),
    ("ring_slab",         C.MAT_CONCRETE),
    ("ring_parking",      C.MAT_CONCRETE),
    ("parking_stall",     C.MAT_ASPHALT),
    ("parking_railing",   C.MAT_METAL),
    ("parking_ramp",      C.MAT_ASPHALT),
    ("rv_garage_wall",    C.MAT_CONCRETE),
    ("rv_garage_column",  C.MAT_METAL),
    ("rv_garage_railing", C.MAT_METAL),
    ("rv_garage_ramp",    C.MAT_ASPHALT),
    ("rv_stall",          C.MAT_ASPHALT),
    ("farm_ground",       C.MAT_GREENERY),
    ("farm_soil",         C.MAT_SOIL),
    ("farm_path",         C.MAT_ASPHALT),
    ("farm_bed_wall",     C.MAT_WOOD),
    ("farm_bed_soil",     C.MAT_SOIL),
    ("farm_greenhouse",   C.MAT_GREENHOUSE),
    ("farm_tree",         C.MAT_GREENERY),
    ("farm_trunk",        C.MAT_WOOD),
]


def apply_all_materials():
    """
    Create all materials, then walk every object in the scene,
    applying the first matching rule for its name prefix.
    """
    mats = create_all_materials()

    assigned = 0
    skipped  = 0

    for obj in bpy.data.objects:
        if obj.type != 'MESH':
            continue
        matched = False
        for prefix, mat_name in RULES:
            if obj.name.startswith(prefix):
                mat = mats.get(mat_name)
                if mat:
                    obj.data.materials.clear()
                    obj.data.materials.append(mat)
                    assigned += 1
                    matched = True
                    break
        if not matched:
            skipped += 1

    print(f"[materials] Assigned: {assigned}  Skipped (no rule): {skipped}")
