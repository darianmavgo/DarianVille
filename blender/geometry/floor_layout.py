"""
geometry/floor_layout.py — Interior room/zone sub-division for the ring.

For each non-parking segment:
  Floor 0  → Commercial: open box bays (shops / offices / meeting rooms)
  Floors 1-4 → Residential: smaller unit cells divided along the arc

Objects are named so material assignment in assign.py picks them up:
  ring_commercial_*  → concrete / glass
  ring_residential_* → brick
"""

import bpy
import math
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import config as C
from utils.mesh_ops import add_box, get_or_create_collection


TWO_PI = 2 * math.pi


def _seg_midpoint(seg_idx, radius):
    """Return the XY centre of a ring segment at the given radius."""
    step = TWO_PI / C.RING_SEGMENTS
    mid  = (seg_idx + 0.5) * step
    return radius * math.cos(mid), radius * math.sin(mid), mid


def _commercial_bay(collection, seg_idx):
    """
    Ground floor: one wide open bay per segment — represents a shop / office.
    Interior partition walls are thin boxes parallel to the arc chord.
    """
    mid_x, mid_y, mid_angle = _seg_midpoint(seg_idx, (C.RING_INNER_RADIUS + C.RING_OUTER_RADIUS) / 2)
    z_floor = C.FLOOR_Z[0]
    height  = C.FLOOR_HEIGHT_COMMERCIAL - 0.3   # floor-to-ceiling clearance

    bay_depth  = C.RING_OUTER_RADIUS - C.RING_INNER_RADIUS - 1.0
    bay_width  = 2 * math.pi * ((C.RING_INNER_RADIUS + C.RING_OUTER_RADIUS) / 2) / C.RING_SEGMENTS * 0.85

    # Main interior volume (air space — represented by a thin floor plate)
    floor_plate = add_box(
        name       = f"ring_commercial_floor_seg{seg_idx:02d}",
        location   = (mid_x, mid_y, z_floor + 0.05),
        dimensions = (bay_depth, bay_width, 0.10),
        collection = collection,
    )
    floor_plate.rotation_euler[2] = mid_angle

    # Dividing partition wall between adjacent bays (one side)
    wall = add_box(
        name       = f"ring_commercial_wall_seg{seg_idx:02d}",
        location   = (mid_x, mid_y, z_floor + height / 2),
        dimensions = (0.2, bay_width * 0.02, height),
        collection = collection,
    )
    wall.rotation_euler[2] = mid_angle


def _residential_units(collection, seg_idx, floor_idx):
    """
    Residential floors: divide each segment into 2 unit cells side-by-side.
    Each unit gets a floor box and a notional internal wall divider.
    """
    step = TWO_PI / C.RING_SEGMENTS
    mid_angle = (seg_idx + 0.5) * step
    z_floor  = C.FLOOR_Z[floor_idx]
    height   = C.FLOOR_HEIGHT_RESIDENTIAL - 0.3

    mid_r     = (C.RING_INNER_RADIUS + C.RING_OUTER_RADIUS) / 2
    arc_width = 2 * math.pi * mid_r / C.RING_SEGMENTS
    unit_w    = arc_width / 2 * 0.9
    unit_d    = (C.RING_OUTER_RADIUS - C.RING_INNER_RADIUS) - 1.0

    for unit_i, offset in enumerate([-0.25, 0.25]):
        angle   = mid_angle + offset * (step / arc_width) * arc_width
        ux      = mid_r * math.cos(angle)
        uy      = mid_r * math.sin(angle)

        # Unit floor plate
        add_box(
            name       = f"ring_residential_floor_seg{seg_idx:02d}_fl{floor_idx}_u{unit_i}",
            location   = (ux, uy, z_floor + 0.05),
            dimensions = (unit_d, unit_w, 0.10),
            collection = collection,
        ).rotation_euler[2] = mid_angle

        # Exterior wall stub (between units)
        add_box(
            name       = f"ring_residential_wall_seg{seg_idx:02d}_fl{floor_idx}_u{unit_i}",
            location   = (ux, uy, z_floor + height / 2),
            dimensions = (unit_d * 0.9, 0.2, height),
            collection = collection,
        ).rotation_euler[2] = mid_angle


def build_floor_layouts():
    """
    Iterate all non-parking segments and all floors, adding interior geometry.
    """
    col = get_or_create_collection("FloorLayouts")
    skipped = set(range(C.PARKING_CHUNK_START, C.PARKING_CHUNK_END + 1))
    count   = 0

    for seg_idx in range(C.RING_SEGMENTS):
        if seg_idx in skipped:
            continue

        # Commercial ground floor
        _commercial_bay(col, seg_idx)
        count += 1

        # Residential upper floors
        for fl in range(1, C.NUM_STORIES):
            _residential_units(col, seg_idx, fl)
            count += 1

    print(f"[floor_layout] Created {count} interior layout groups.")
