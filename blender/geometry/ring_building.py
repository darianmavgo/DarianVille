"""
geometry/ring_building.py — Build the ring-shaped mixed-use building.

Architecture:
  - 32 angular segments around a hollow ring
  - Segments 0-4 → deferred to parking_chunk.py (skipped here)
  - Floor 0  (z=0)   → Commercial  (shops, offices, meeting rooms)  h=5.0m
  - Floors 1-4 (z=5+) → Residential                                 h=3.2m
  - Inner façade of floor 0 is all glass facing the farm
  - Outer façade uses brick on residential floors, concrete on commercial
"""

import bpy
import bmesh
import math
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import config as C
from utils.mesh_ops import (
    arc_verts_2d, get_or_create_collection, new_object, add_box
)
from mathutils import Vector


TWO_PI = 2 * math.pi


def _seg_angles(seg_idx):
    """Return (angle_start, angle_end) for a given segment index."""
    step = TWO_PI / C.RING_SEGMENTS
    return seg_idx * step, (seg_idx + 1) * step


def _build_floor_shell(collection, seg_idx, floor_idx, z_bottom, floor_height,
                        inner_r, outer_r, arc_subdivs=6):
    """
    Build one floor's worth of ring shell for one segment.
    Returns a list of created objects.
    """
    a_start, a_end = _seg_angles(seg_idx)
    objects = []

    # ── Outer / wall shell ────────────────────────────────────────────────────
    bm = bmesh.new()

    outer_pts = arc_verts_2d(outer_r, a_start, a_end, arc_subdivs)
    inner_pts = arc_verts_2d(inner_r, a_start, a_end, arc_subdivs)

    # bottom face
    all_bottom = []
    for x, y in outer_pts:
        all_bottom.append(bm.verts.new(Vector((x, y, z_bottom))))
    for x, y in reversed(inner_pts):
        all_bottom.append(bm.verts.new(Vector((x, y, z_bottom))))

    bottom_face = bm.faces.new(all_bottom)

    # extrude upward
    result    = bmesh.ops.extrude_face_region(bm, geom=[bottom_face])
    new_verts = [g for g in result['geom'] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, vec=Vector((0, 0, floor_height)), verts=new_verts)

    bm.normal_update()

    prefix = "ring_commercial" if floor_idx == 0 else "ring_residential"
    mesh_name = f"{prefix}_seg{seg_idx:02d}_fl{floor_idx}"
    mesh = bpy.data.meshes.new(mesh_name)
    bm.to_mesh(mesh)
    bm.free()

    obj = new_object(mesh_name, mesh, collection)
    objects.append(obj)

    # ── Floor slab (thin box spanning the annular width) ─────────────────────
    mid_angle = (a_start + a_end) / 2
    mid_r     = (inner_r + outer_r) / 2
    slab_loc  = (mid_r * math.cos(mid_angle), mid_r * math.sin(mid_angle), z_bottom - 0.15)
    slab = add_box(
        name       = f"ring_slab_seg{seg_idx:02d}_fl{floor_idx}",
        location   = slab_loc,
        dimensions = (outer_r - inner_r, (outer_r - inner_r) * 0.6, 0.30),
        collection = collection,
    )
    slab.rotation_euler[2] = mid_angle
    objects.append(slab)

    # ── Inner glass curtain wall (commercial floor only) ─────────────────────
    if floor_idx == 0:
        glass_pts_outer = arc_verts_2d(inner_r + 0.3, a_start, a_end, arc_subdivs)
        glass_pts_inner = arc_verts_2d(inner_r,        a_start, a_end, arc_subdivs)

        gbm = bmesh.new()
        gb_verts = []
        for x, y in glass_pts_outer:
            gb_verts.append(gbm.verts.new(Vector((x, y, z_bottom))))
        for x, y in reversed(glass_pts_inner):
            gb_verts.append(gbm.verts.new(Vector((x, y, z_bottom))))
        gface = gbm.faces.new(gb_verts)
        gr = bmesh.ops.extrude_face_region(gbm, geom=[gface])
        gv = [g for g in gr['geom'] if isinstance(g, bmesh.types.BMVert)]
        bmesh.ops.translate(gbm, vec=Vector((0, 0, floor_height * 0.85)), verts=gv)
        gbm.normal_update()

        gmesh_name = f"ring_window_seg{seg_idx:02d}_fl{floor_idx}"
        gmesh = bpy.data.meshes.new(gmesh_name)
        gbm.to_mesh(gmesh)
        gbm.free()
        gobj = new_object(gmesh_name, gmesh, collection)
        objects.append(gobj)

    return objects


def _build_balcony_railings(collection, seg_idx, floor_idx, z_slab, inner_r, arc_subdivs=6):
    """Add thin railing posts along the inner edge of residential floors."""
    a_start, a_end = _seg_angles(seg_idx)
    pts = arc_verts_2d(inner_r + 0.1, a_start, a_end, arc_subdivs)
    for i, (px, py) in enumerate(pts[::2]):  # every other point
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=6, radius=0.05, depth=0.9,
            location=(px, py, z_slab + 0.45)
        )
        post = bpy.context.active_object
        post.name = f"ring_window_railing_seg{seg_idx:02d}_fl{floor_idx}_p{i}"
        for col in post.users_collection:
            col.objects.unlink(post)
        collection.objects.link(post)


def build_ring():
    """
    Main entry point — generates the entire ring building (excluding parking chunk).
    """
    col = get_or_create_collection("RingBuilding")

    skipped_segs = set(range(C.PARKING_CHUNK_START, C.PARKING_CHUNK_END + 1))
    total_objects = 0

    for seg_idx in range(C.RING_SEGMENTS):
        if seg_idx in skipped_segs:
            continue   # parking chunk handled separately

        for floor_idx in range(C.NUM_STORIES):
            if floor_idx == 0:
                z_bottom     = C.FLOOR_Z[0]
                floor_height = C.FLOOR_HEIGHT_COMMERCIAL
            else:
                z_bottom     = C.FLOOR_Z[floor_idx]
                floor_height = C.FLOOR_HEIGHT_RESIDENTIAL

            objs = _build_floor_shell(
                collection   = col,
                seg_idx      = seg_idx,
                floor_idx    = floor_idx,
                z_bottom     = z_bottom,
                floor_height = floor_height,
                inner_r      = C.RING_INNER_RADIUS,
                outer_r      = C.RING_OUTER_RADIUS,
            )
            total_objects += len(objs)

            # Balcony railings on residential inner edge
            if floor_idx > 0:
                _build_balcony_railings(
                    collection = col,
                    seg_idx    = seg_idx,
                    floor_idx  = floor_idx,
                    z_slab     = C.FLOOR_Z[floor_idx],
                    inner_r    = C.RING_INNER_RADIUS,
                )

    print(f"[ring_building] Built {total_objects} objects across "
          f"{C.RING_SEGMENTS - len(skipped_segs)} segments × {C.NUM_STORIES} floors.")
