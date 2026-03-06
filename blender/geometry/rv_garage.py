"""
geometry/rv_garage.py — Standalone tall RV parking garage adjacent to the ring.

Specs:
  - 2 floors, each 4.8 m clear height (RV-compatible)
  - Wide drive lanes (7.5 m) and deep stalls (12 m × 4.5 m)
  - Ground floor: direct drive-in from exterior
  - Upper floor: accessed via a wide, low-pitch ramp on short end
  - Open long sides — concrete columns + metal railings
  - Concrete core walls on short ends for structural shear
"""

import bpy
import math
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import config as C
from utils.mesh_ops import add_box, add_cylinder, get_or_create_collection


def _floor_slab(collection, name, cx, cy, z, width, depth, thickness=0.35):
    """Horizontal concrete slab."""
    slab = add_box(
        name       = name,
        location   = (cx, cy, z),
        dimensions = (width, depth, thickness),
        collection = collection,
    )
    return slab


def _end_wall(collection, name, cx, cy, z_base, width, height, thickness=0.4):
    """Solid concrete end wall on the short ends of the garage."""
    wall = add_box(
        name       = name,
        location   = (cx, cy, z_base + height / 2),
        dimensions = (thickness, width, height),
        collection = collection,
    )
    return wall


def _columns(collection, floor_idx, z_base, cx, cy, width, depth, height):
    """
    Place a grid of structural columns.
    Columns at corners and along the long sides at ~8 m centres.
    """
    col_r   = 0.35   # column radius
    n_cols  = max(2, int(depth / 8))
    spacing = depth / (n_cols - 1) if n_cols > 1 else depth

    for i in range(n_cols):
        y_pos = cy - depth / 2 + i * spacing
        for x_pos in [cx - width / 2 + 0.6, cx + width / 2 - 0.6]:
            add_cylinder(
                name       = f"rv_garage_column_fl{floor_idx}_c{i}_{'+' if x_pos > cx else '-'}",
                location   = (x_pos, y_pos, z_base + height / 2),
                radius     = col_r,
                depth      = height,
                collection = collection,
            )


def _railings(collection, floor_idx, z_top, cx, cy, width, depth):
    """Metal guardrail strips along the open long sides."""
    railing_h = 1.1
    railing_t = 0.12

    for x_side in [-1, 1]:
        x_pos = cx + x_side * (width / 2 - railing_t / 2)
        rail = add_box(
            name       = f"rv_garage_railing_fl{floor_idx}_side{x_side}",
            location   = (x_pos, cy, z_top + railing_h / 2),
            dimensions = (railing_t, depth, railing_h),
            collection = collection,
        )


def _rv_stalls(collection, floor_idx, z_floor, cx, cy, width, depth):
    """
    Add RV parking stall floor plates.
    Two rows of stalls (one each long side) with a central drive aisle.
    """
    stall_d    = C.RV_STALL_DEPTH
    stall_w    = C.RV_STALL_WIDTH
    aisle_w    = C.RV_LANE_WIDTH
    n_stalls   = max(1, int(depth / stall_w))

    for row, x_sign in enumerate([-1, 1]):
        row_x = cx + x_sign * (aisle_w / 2 + stall_d / 2)
        for i in range(n_stalls):
            sy = cy - depth / 2 + (i + 0.5) * (depth / n_stalls)
            stall = add_box(
                name       = f"rv_stall_fl{floor_idx}_row{row}_s{i}",
                location   = (row_x, sy, z_floor + 0.02),
                dimensions = (stall_d, stall_w - 0.15, 0.04),
                collection = collection,
            )


def _ramp(collection, cx, cy, depth, z_bottom, floor_height):
    """
    Wide, low-pitch drive ramp on the +Y short end of the garage.
    """
    ramp_len   = 20.0
    ramp_w     = C.RV_LANE_WIDTH * 1.5
    rise_angle = math.atan2(floor_height, ramp_len)
    ry         = cy + depth / 2 + ramp_len / 2

    ramp = add_box(
        name       = "rv_garage_ramp",
        location   = (cx, ry, z_bottom + floor_height / 2),
        dimensions = (ramp_w, ramp_len, 0.30),
        collection = collection,
    )
    ramp.rotation_euler = (-rise_angle, 0, 0)   # pitch toward garage


def build_rv_garage():
    """Build the full standalone RV parking garage."""
    col   = get_or_create_collection("RV_Garage")
    cx, cy, cz = C.RV_GARAGE_POSITION
    w     = C.RV_GARAGE_WIDTH
    d     = C.RV_GARAGE_DEPTH
    fh    = C.RV_FLOOR_HEIGHT
    num_f = C.RV_GARAGE_FLOORS

    for floor_idx in range(num_f):
        z_base = cz + floor_idx * fh
        z_top  = z_base + fh

        # Floor slab
        _floor_slab(
            collection = col,
            name       = f"rv_garage_wall_slab_fl{floor_idx}",
            cx=cx, cy=cy,
            z          = z_base,
            width      = w,
            depth      = d,
        )

        # Structural columns
        _columns(col, floor_idx, z_base, cx, cy, w, d, fh)

        # End walls (short ends only — long sides open)
        for y_sign, suffix in [(-1, "south"), (1, "north")]:
            _end_wall(
                collection = col,
                name       = f"rv_garage_wall_end_{suffix}_fl{floor_idx}",
                cx         = cx,
                cy         = cy + y_sign * (d / 2),
                z_base     = z_base,
                width      = w,
                height     = fh,
            )

        # RV Stalls
        _rv_stalls(col, floor_idx, z_base, cx, cy, w, d)

        # Guard railings on open long sides
        _railings(col, floor_idx, z_top, cx, cy, w, d)

    # Roof slab
    _floor_slab(
        collection = col,
        name       = "rv_garage_wall_roof",
        cx=cx, cy=cy,
        z          = cz + num_f * fh,
        width      = w,
        depth      = d,
    )

    # Ramp from ground to upper floor
    _ramp(col, cx, cy, d, cz, fh)

    print(f"[rv_garage] Built {num_f}-floor RV garage at {C.RV_GARAGE_POSITION} "
          f"({w}m × {d}m, {fh}m/floor).")
