"""
geometry/farm.py — Central agricultural core inside the ring.

Layout (from centre outward):
  Zone A — Greenhouse dome   (r < GREENHOUSE_RADIUS)
  Zone B — Raised bed plots  (grid, GREENHOUSE_RADIUS < r < ORCHARD_INNER_RADIUS)
  Zone C — Orchard strip     (ORCHARD_INNER_RADIUS < r < ORCHARD_OUTER_RADIUS)
  Zone D — Pathways          (radial + ring paths winding through the above)
  Ground plane               (green disc covering the whole farm floor)
"""

import bpy
import bmesh
import math
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import config as C
from utils.mesh_ops import add_box, add_cylinder, get_or_create_collection
from mathutils import Vector


TWO_PI = 2 * math.pi


# ── Ground plane ──────────────────────────────────────────────────────────────

def _ground_disc(collection):
    """Flat green disc covering the entire farm interior."""
    bpy.ops.mesh.primitive_circle_add(
        vertices   = 64,
        radius     = C.FARM_RADIUS,
        fill_type  = 'NGON',
        location   = (0, 0, 0.01),
    )
    obj = bpy.context.active_object
    obj.name = "farm_ground_disc"
    for col in obj.users_collection:
        col.objects.unlink(obj)
    collection.objects.link(obj)
    return obj


# ── Greenhouse dome ───────────────────────────────────────────────────────────

def _greenhouse_dome(collection):
    """
    Geodesic-style hemisphere representing a central greenhouse.
    Built from a UV sphere, cut to a half-sphere with a boolean/manual approach.
    """
    # UV sphere for the dome
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments   = 24,
        ring_count = 12,
        radius     = C.GREENHOUSE_RADIUS,
        location   = (0, 0, 0),
    )
    dome = bpy.context.active_object
    dome.name = "farm_greenhouse_dome"

    # Remove the lower hemisphere by scaling Z to 0..1 only
    # We'll use edit mode — select lower half verts and delete
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='DESELECT')
    bpy.ops.object.mode_set(mode='OBJECT')

    mesh = dome.data
    for v in mesh.vertices:
        if v.co.z < 0:
            v.select = True

    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.delete(type='VERT')
    bpy.ops.object.mode_set(mode='OBJECT')

    for col in dome.users_collection:
        col.objects.unlink(dome)
    collection.objects.link(dome)

    # Concrete base ring for the greenhouse
    bpy.ops.mesh.primitive_torus_add(
        major_radius       = C.GREENHOUSE_RADIUS,
        minor_radius       = 0.4,
        major_segments     = 48,
        minor_segments     = 8,
        location           = (0, 0, 0),
    )
    base = bpy.context.active_object
    base.name = "farm_greenhouse_base"
    for col in base.users_collection:
        col.objects.unlink(base)
    collection.objects.link(base)

    return dome


# ── Raised beds ───────────────────────────────────────────────────────────────

def _raised_beds(collection):
    """
    Grid of raised vegetable beds between greenhouse and orchard.
    Only place beds whose centre is within the allowed radial band.
    """
    bw  = C.RAISED_BED_WIDTH
    bl  = C.RAISED_BED_LENGTH
    bh  = C.RAISED_BED_HEIGHT
    sp  = C.RAISED_BED_SPACING
    r_in  = C.GREENHOUSE_RADIUS + 3.0
    r_out = C.ORCHARD_INNER_RADIUS - 2.0

    step  = bw + sp
    count = 0

    x = -r_out
    while x <= r_out:
        y = -r_out
        while y <= r_out:
            r = math.sqrt(x*x + y*y)
            if r_in < r < r_out:
                # Bed frame (wood sides)
                bed_wall = add_box(
                    name       = f"farm_bed_wall_{count:04d}",
                    location   = (x, y, bh / 2),
                    dimensions = (bl, bw, bh),
                    collection = collection,
                )
                # Soil fill inside
                add_box(
                    name       = f"farm_bed_soil_{count:04d}",
                    location   = (x, y, bh - 0.05),
                    dimensions = (bl - 0.1, bw - 0.1, 0.10),
                    collection = collection,
                )
                count += 1
            y += step
        x += bl + sp

    print(f"[farm] Placed {count} raised beds.")
    return count


# ── Orchard strip ─────────────────────────────────────────────────────────────

def _orchard(collection):
    """Ring of fruit trees in the orchard band."""
    r_avg     = (C.ORCHARD_INNER_RADIUS + C.ORCHARD_OUTER_RADIUS) / 2
    n_trees   = C.NUM_ORCHARD_TREES
    tree_h    = 4.0
    canopy_r  = 2.0
    trunk_r   = 0.18

    for i in range(n_trees):
        angle = TWO_PI * i / n_trees
        tx = r_avg * math.cos(angle)
        ty = r_avg * math.sin(angle)

        # Trunk
        add_cylinder(
            name       = f"farm_trunk_{i:02d}",
            location   = (tx, ty, tree_h * 0.4),
            radius     = trunk_r,
            depth      = tree_h * 0.8,
            vertices   = 8,
            collection = collection,
        )

        # Canopy (simple sphere)
        bpy.ops.mesh.primitive_uv_sphere_add(
            segments   = 8,
            ring_count = 6,
            radius     = canopy_r,
            location   = (tx, ty, tree_h),
        )
        canopy = bpy.context.active_object
        canopy.name = f"farm_tree_canopy_{i:02d}"
        for col in canopy.users_collection:
            col.objects.unlink(canopy)
        collection.objects.link(canopy)

    print(f"[farm] Planted {n_trees} orchard trees.")


# ── Radial pathways ───────────────────────────────────────────────────────────

def _pathways(collection):
    """
    8 radial pathways + 1 ring path connecting the farm zones.
    Paths are very thin flat boxes.
    """
    n_paths   = 8
    path_w    = 1.5   # meters wide
    path_t    = 0.05  # very thin

    for i in range(n_paths):
        angle  = TWO_PI * i / n_paths
        length = C.FARM_RADIUS - C.GREENHOUSE_RADIUS
        cx     = math.cos(angle) * (C.GREENHOUSE_RADIUS + length / 2)
        cy     = math.sin(angle) * (C.GREENHOUSE_RADIUS + length / 2)

        path = add_box(
            name       = f"farm_path_radial_{i:02d}",
            location   = (cx, cy, path_t / 2),
            dimensions = (length, path_w, path_t),
            collection = collection,
        )
        path.rotation_euler[2] = angle

    # Ring path at mid-orchard radius
    ring_r = (C.ORCHARD_INNER_RADIUS + C.ORCHARD_OUTER_RADIUS) / 2
    bpy.ops.mesh.primitive_torus_add(
        major_radius   = ring_r,
        minor_radius   = path_w / 2,
        major_segments = 64,
        minor_segments = 4,
        location       = (0, 0, path_t),
    )
    ring_path = bpy.context.active_object
    ring_path.name = "farm_path_ring"
    ring_path.scale[2] = path_t / (path_w / 2)
    bpy.ops.object.transform_apply(scale=True)
    for col in ring_path.users_collection:
        col.objects.unlink(ring_path)
    collection.objects.link(ring_path)
    ring_path.name = "farm_path_ring"  # rename after ops

    print(f"[farm] Added {n_paths} radial paths + 1 ring path.")


# ── Main entry ────────────────────────────────────────────────────────────────

def build_farm():
    """Build the full central farm layout."""
    col = get_or_create_collection("Farm")

    _ground_disc(col)
    _greenhouse_dome(col)
    _raised_beds(col)
    _orchard(col)
    _pathways(col)

    print("[farm] Farm build complete.")
